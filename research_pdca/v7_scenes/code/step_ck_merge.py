"""実験。観測専用 / READY通知不可 / 売買未使用。手順CK: 付け直しの結果を表にまとめ、変わった数と、絵で確かめる場面の計画を作る。勝ち負けは計算しない。
python -B step_ck_merge.py DIR"""
import glob
import gzip
import pickle
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from picture_gate import check
OK, NG = "○", "×"
ITEMS = [l.split(",")[0] for l in (TAB / "step_ck_kinds.csv").read_text(encoding="utf-8").splitlines()[1:]]
SEED_PLAN = 20270116
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
BAN = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)))
assert len(BAN) == 20 and len(ITEMS) == 45

sys.path.insert(0, str(HERE / "code"))
import importlib.util
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
cd = rd(B.IN_ROWS)
line = cd[cd["形"] != "c"]
full, price, sa, spr = (B.load_done(sys.argv[1], m) for m in ("all", "price", "sigall", "sigprice"))
stale = [r["id"] for r in line.to_dict("records") if sa.get(r["id"]) != B.sig(r)[:1]]
assert not stale, ("走らせていない行", len(stale), stale[:5])
C_ov = dict(override_mat={k: rd(f).set_index("id")[col] for k, (f, col) in B.OVERRIDE_MAT.items()})
mats, ANS, WHY, ERR = {}, {}, {}, {}
assert all(full[i][0] for i in line.id)
for r in line.to_dict("records"):
    i = r["id"]; A, errs, mat, WY = full[i]; A, WY = dict(A), dict(WY)
    if A.get("_sig") != B.sig(r):                            # 値段・損切りだけ後で変わった行は price の答え
        assert spr.get(i) == B.sig(r), ("price を走らせていない行", i)
        A.update(price[i][0][0]); WY.update(price[i][0][1])
    mats[i] = B.apply_mat(C_ov, i, mat); ANS[i], WHY[i], ERR[i] = A, WY, ";".join(errs)
MT = pd.DataFrame([dict(id=i, **mats[i]) for i in cd.id if i in mats])
(TAB / "step_ck_k2930_materials.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順CK。K29・K30 の式が読む材料(入る時刻まで)。式は step_ck_build.py の k29_of・k30_of。\n" + MT.to_csv(index=False)).encode(), mtime=0))
OVM = {k: rd(f).set_index("id")[col] for k, (f, col) in B.OVERRIDE_MERGE.items()}
assert all(set(cd.id) <= set(v.index) for v in OVM.values())
W25 = rd("step_cx2b_cols.csv.gz").set_index("id")
rows, errs = [], {}
for r in cd.to_dict("records"):
    i = r["id"]; o = dict(id=i, 形=r["形"], 数える組=r["数える組"], CY=r.get("CY", ""), 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], 損切り=r["損切り"], 利確=r["利確"])
    new = {k: r[k] for k in ITEMS}
    if r["形"] != "c":
        new.update({k: str(v) for k, v in ANS[i].items() if k in ITEMS}); errs[i] = ERR[i]
        new["K29"], new["K30"] = B.k29_of(mats[i]), B.k30_of(mats[i])      # 材料の表から作る(差し替えはここで効く)
    else:                     # 三角: 場面の時刻=入る時刻。行の値段で変わる K52・K54・K56・K57 と K47〜K50 の軸は、K56 だけ行の値段で付け直す
        e, s, t = float(r["入る値段"]), float(r["損切り"]), float(r["利確"]); sg = 1 if r["向き"] == "買い" else -1
        new["K56"] = OK if check(sg, e, s, t)[0] else NG; errs[i] = ""
    for k, ser in OVM.items(): new[k] = ser[i]          # 他の手順の列(K02・K03・K25)。三角の行にも当てる
    for k in ITEMS: o[k] = new[k]
    for k in ITEMS: o[f"{k}_scene"] = r[k]
    o["changed"] = " ".join(k for k in ITEMS if new[k] != r[k]); o["errors"] = errs[i]
    rows.append(o)
X = pd.DataFrame(rows); assert len(X) == len(cd) and X.id.is_unique
head = "# 実験。観測専用 / 売買未使用。手順CK。項目=入る時刻までの足と行の値段で付け直した答え。項目_scene=前の答え(場面の時刻)。勝ち負けは計算していない。\n"
(TAB / "step_ck_items.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
main = (X.数える組 == "主") & (X.CY != "落ちた")
S = []
for k in ITEMS:
    a, b = X[f"{k}_scene"], X[k]; d = a != b
    S.append(dict(item=k, changed=int(d.sum()), changed_main=int((d & main).sum()), ok_to_ng=int(((a == OK) & (b == NG)).sum()), ng_to_ok=int(((a == NG) & (b == OK)).sum()), other=int((d & ~(((a == OK) & (b == NG)) | ((a == NG) & (b == OK)))).sum()),
                  ok=int((b == OK).sum()), ng=int((b == NG).sum())))
S = pd.DataFrame(S); S.to_csv(TAB / "step_ck_counts.csv", index=False)
print(S.to_string(index=False))
print("1項目でも変わった行", int((X.changed != "").sum()), "主", int(((X.changed != "") & main).sum()))
print("関数の失敗がある行", int((X.errors != "").sum()), pd.Series([m.split(":")[0] + ":" + m.split(":")[1] for s in X.errors if s for m in s.split(";")]).value_counts().to_dict())
late = dict(zip(cd.id, cd["入る時刻_utc"].str[:16]))
sc = pd.concat([rd(f"items45_{p}.csv.gz")[["id", "time_utc"]] for p in ("halfyear", "2y_extra")]).set_index("id").time_utc
z = X[(X["形"] != "c") & (X.id.map(late) == X.id.map(sc))]
print("ずれ0の行", len(z), {k: int((z[k] != z[f"{k}_scene"]).sum()) for k in ITEMS if (z[k] != z[f"{k}_scene"]).any()})
# ---- 理由の数(入る時刻で測った物)----
RS = []
for r in X.to_dict("records"):
    i = r["id"]
    for k in ITEMS:
        t = WHY[i].get(k, "") if r["形"] != "c" else ""
        if r["形"] == "c" and k == "K56":
            c_ = cd.set_index("id").loc[i]; q = check(1 if c_["向き"] == "買い" else -1, float(c_["入る値段"]), float(c_["損切り"]), float(c_["利確"])); t = f"損切り {q[1]}pips 利確 {q[2]}pips = {q[3]:.2f}倍"
        elif r["形"] == "c": t = "三角の抜けの行: 入る時刻=場面の時刻。前の表(step_bn_items2)の理由のまま"
        if k in B.OVERRIDE_MERGE:
            f, col = B.OVERRIDE_MERGE[k]; t = f"{f} の {col}(入る時刻。code/step_cx2b.py)" + (f" 対象外の理由: {W25.at[i, 'K25_why_na']}" if k == "K25" and W25.at[i, "K25_why_na"] else "")
        RS.append((i, k, r[k], str(t)))
(TAB / "step_ck_reasons.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順CK。答えを出したのと同じ計算の、入る時刻で測った数・文。\n" + pd.DataFrame(RS, columns=["id", "item", "answer", "numbers"]).to_csv(index=False)).encode(), mtime=0))
mada = X.melt(id_vars="id", value_vars=ITEMS); mada = mada[mada.value.isin(["まだ", "分からない", "付けられない"])]
print("まだ・分からない・付けられない"); print(mada.groupby(["variable", "value"]).size().to_string())
old = cd.set_index("id"); oc = X.set_index("id"); print("前の答え(表の列)で まだ の数", int((old[ITEMS] == "まだ").sum().sum()), "→ 新", int((oc[ITEMS] == "まだ").sum().sum()))
# ---- 絵で確かめる計画: ○と×を1つずつ。少ない場面で(貪欲法、同点はくじ)----
need = {(k, v) for k in ITEMS for v in (OK, NG) if (X[k] == v).any()}
cand = X[~X.id.isin(BAN)]; cand = cand.iloc[np.random.RandomState(SEED_PLAN).permutation(len(cand))]
have = [{(k, r[k]) for k in ITEMS if r[k] in (OK, NG)} for r in cand[ITEMS].to_dict("records")]
plan, left, n = [], set(need), 0
while left:
    gain = [len(h & left) for h in have]; j = int(np.argmax(gain))
    if not gain[j]: break
    n += 1
    for k, v in sorted(have[j] & left): plan.append(dict(no=n, id=cand.id.iat[j], item=k, answer=v, note=""))
    left -= have[j]
for k in ITEMS:
    for v in (OK, NG):
        if not (X[k] == v).any() or (k, v) in left: plan.append(dict(no="", id="", item=k, answer=v, note=f"この答えの行が0。今の値: {X[k].value_counts().to_dict()}"))
P = pd.DataFrame(plan)
(TAB / "step_ck_plan.csv").write_text(f"# 手順CK 6。種 {SEED_PLAN}。FINAL32 の最後の20は使わない。絵はまだ描いていない。\n" + P.to_csv(index=False), encoding="utf-8")
print("絵の計画", n, "枚。出ない組", len(P[P.id == ""]), P[P.id == ""][["item", "answer"]].values.tolist())
