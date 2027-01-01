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
ov = B.load_done(sys.argv[1], "ov")                           # K36_kept で K47〜K50 などを作り直した行(step_ck_ov.py)
mats, ANS, WHY, ERR, BEFORE = {}, {}, {}, {}, {}
assert all(full[i][0] for i in line.id)
for r in line.to_dict("records"):
    i = r["id"]; A, errs, mat, WY = full[i]; A, WY = dict(A), dict(WY)
    if A.get("_sig") != B.sig(r):                            # 値段・損切りだけ後で変わった行は price の答え
        assert spr.get(i) == B.sig(r), ("price を走らせていない行", i)
        assert price[i][0], ("price が失敗", i, price[i][1]); A.update(price[i][0]); WY.update(price[i][1])
    if i in ov:
        assert ov[i][1] == B.sig(r), ("ov が古い行", i, ov[i][2])
        BEFORE[i] = {k: A[k] for k in ov[i][0][0]}; A.update(ov[i][0][0]); WY.update(ov[i][0][1])
    mats[i] = B.apply_mat(C_ov, i, mat); ANS[i], WHY[i], ERR[i] = A, WY, ";".join(errs)
MT = pd.DataFrame([dict(id=i, **mats[i]) for i in cd.id if i in mats])
(TAB / "step_ck_k2930_materials.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順CK。K29・K30 の式が読む材料(入る時刻まで)。式は step_ck_build.py の k29_of・k30_of。\n" + MT.to_csv(index=False)).encode(), mtime=0))
MERGE = dict(B.OVERRIDE_MERGE, K23=("step_cz_k23.csv.gz + step_cz_k23_add.csv.gz", "K23_entry"), K24=("step_cz_k24t.csv.gz", "K24_sign2"), K36=("step_cx2_k36.csv.gz", "K36_kept"))
OVM = {k: pd.concat([rd(x) for x in f.split(" + ")]).set_index("id")[col] for k, (f, col) in MERGE.items()}  # 表に無い行は差し替えない(数を出す)
assert all(v.index.is_unique for v in OVM.values())
TRI = pickle.loads((Path(sys.argv[1]) / "tri.pkl").read_bytes()) if (Path(sys.argv[1]) / "tri.pkl").exists() else {}
NEWS = B.N1.news()
def k05_ann(r):                                  # K05 の主 = 発表後版(K05_announced)。入る時刻と入る値段で
    return B.N1.k02_k05(np.datetime64(r["入る時刻_utc"][:16], "ns"), r["向き"], float(r["入る値段"]), NEWS)["K05_announced"]
cz = B._load("ckcz", "step_cz_cols.py")
trinm = rd("step_bm3_items_tri.csv.gz").set_index("id").K41_name.to_dict()
K33TRI = rd("step_cx2_k33tri.csv.gz").set_index("id").K33_tri if (TAB / "step_cx2_k33tri.csv.gz").exists() else None
tri_ids = set(cd[cd["形"] == "c"].id)
for k, v in OVM.items(): print("差し替え", k, MERGE[k], "表に無い行", len(set(cd.id) - set(v.index)))
print("K33_tri", "まだ無い" if K33TRI is None else f"三角 {len(tri_ids & set(K33TRI.index))}/{len(tri_ids)} 行")
W25 = rd("step_cx2b_cols.csv.gz").set_index("id")
names41 = cz.entry_names(cd[cd["形"] != "c"], {(i, "K41"): ("", str(WHY[i].get("K41", ""))) for i in line.id})
old_tp = rd("step_cv_trades.csv.gz").set_index("id")["利確"].to_dict()
old_tp.update(rd("step_cy_added_materials.csv.gz").set_index("id")["利確_old"].to_dict())
PRICE_OLD = "K47 K48 K49 K50 K52 K53 K54 K56 K57".split()
T24 = rd("step_cz_k24t.csv.gz").set_index("id")
NOTYET = "まだ作っていない"
dc2 = rd("step_dc2_cols.csv.gz").set_index("id")
dc3 = rd("step_dc3_cols.csv.gz").set_index("id") if (TAB / "step_dc3_cols.csv.gz").exists() else None
def from_dc(col, ids):                                   # dc2 の列。dc2 に無い行は dc3(出来ていれば)、無ければ「まだ作っていない」(古い○×は残さない)
    out = {}
    for i in ids:
        v = dc2[col].get(i, "")
        if v in ("", "内訳の表が無い"): v = (dc3[col].get(i, "") if dc3 is not None and col in dc3 else "") or NOTYET
        out[i] = v
    return pd.Series(out)
MERGE["K57"] = ("step_dc_cols.csv.gz", "K57_fix"); OVM["K57"] = rd("step_dc_cols.csv.gz").set_index("id").K57_fix.reindex(cd.id).fillna(NOTYET).replace("", NOTYET)   # 表に無い139行(落ちた)も古い○を残さない
MERGE["K48"] = ("step_dc2_cols.csv.gz(無い行は step_dc3_cols)", "K48_fix"); OVM["K48"] = from_dc("K48_fix", cd.id)
MERGE["K30"] = ("step_dc2_cols.csv.gz(無い行は step_dc3_cols)", "K30_fix"); OVM["K30"] = from_dc("K30_fix", cd[cd["形"] != "c"].id)   # 三角は CK のまま
print("dc3", "まだ無い" if dc3 is None else len(dc3), {k: int((OVM[k] == NOTYET).sum()) for k in ("K48", "K30")})
K41E = rd("step_cz_k41_entry.csv.gz").set_index("id").K41_entry; K41DIF = []
t3 = rd("step_cz_k24_tri.csv.gz"); t3 = t3[t3["組"] == "今の形"].set_index("id")
K24T = t3["K24_tri_main" if "K24_tri_main" in t3 else "K24_tri"]
TRI24 = "step_cz_k24_tri の今の形(0.3ATR以上の実体で外へ閉じた足=届いた足)。入る時刻=抜けた足の終わりなのでまだ"
PAIR = pickle.loads((Path(sys.argv[1]) / "k33pair.pkl").read_bytes())     # 三角と同じ組の線の行: 三角の場面の時刻の K33 を写さない(step_ck_k33pair.py)
rows, errs = [], {}
for r in cd.to_dict("records"):
    i = r["id"]; o = dict(id=i, 形=r["形"], 数える組=r["数える組"], CY=r.get("CY", ""), 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], 損切り=r["損切り"], 利確=r["利確"])
    new = {k: r[k] for k in ITEMS}
    if r["形"] != "c":
        new.update({k: str(v) for k, v in ANS[i].items() if k in ITEMS}); errs[i] = ERR[i]
        new["K29"], new["K30"] = B.k29_of(mats[i]), B.k30_of(mats[i])      # 材料の表から作る(差し替えはここで効く)
    else:                     # 三角: 時刻だけの項目は元の表(入る時刻=場面の時刻。違う行は BL0110 の1行)。値段の項目は行の値段で、K09・K47〜K50 は tri.pkl
        e, s, t = float(r["入る値段"]), float(r["損切り"]), float(r["利確"]); sg = 1 if r["向き"] == "買い" else -1
        new["K56"] = OK if check(sg, e, s, t)[0] else NG; errs[i] = ""
        new["K52"] = new["K57"] = new["K54"] = OK              # 損切り・利確の値段がある行だけが表にある(上の float で確かめた)
    keep = {k: new[k] for k in list(MERGE) + ["K33", "K47", "K48", "K49", "K50", "K57", "K30"]}
    keep["K05"], keep["K41"] = new["K05"], new["K41"]
    keep.update({k: str(BEFORE[i][k]) for k in ("K47", "K48", "K49", "K50") if i in BEFORE})
    src = {}
    for k, ser in OVM.items():
        if i in ser.index and not (k == "K24" and r["形"] == "c"): new[k] = ser[i]; src[k] = MERGE[k][0]          # 他の手順の列。三角の行にも当てる
    if K33TRI is not None and r["形"] == "c" and i in K33TRI.index: new["K33"] = K33TRI[i]
    if i in TRI and "new" in TRI[i]: new.update({k: v for k, v in TRI[i]["new"].items() if k != "K48"})   # K48 は K48_fix が主
    if i in PAIR:
        new["K33"] = PAIR[i]["K33"]; new.update({k: PAIR[i]["price"][k] for k in ("K47", "K49", "K50")})   # K48 は K48_fix が主
    new["K05"] = k05_ann(r)
    nm = names41[i] if r["形"] != "c" else trinm.get(i, "")
    new["K41"] = cz.judge(new["K41"], cz.side_of(nm, 1 if r["向き"] == "買い" else -1, B.I.NAME_SIDE))
    if r["形"] != "c":
        if i in K41E.index:                      # 表に無い行(CY で増えた55行)は上の judge の答え
            if new["K41"] != K41E[i]: K41DIF.append((i, new["K41"], K41E[i]))
            new["K41"] = K41E[i]
    if r["形"] == "c": new["K24"] = K24T[i]
    for c in ("sign2_wick_atr", "sign2_range_atr", "sign2_cross"): o[c] = T24[c][i] if i in T24.index and r["形"] != "c" else ""
    o["K24_fix"] = T24.K24_fix[i] if i in T24.index and r["形"] != "c" else ""
    o["K24_sign"] = T24.K24_sign[i] if i in T24.index and r["形"] != "c" else ""
    o["K41_name"] = nm; o["利確_old"] = old_tp.get(i, "");
    for k in PRICE_OLD: o[f"{k}_old"] = r[k]
    for k in ITEMS: o[k] = new[k]
    for k in ITEMS: o[f"{k}_scene"] = r[k]
    for k, v in keep.items(): o["K02_2y" if k == "K02" else "K05_2y" if k == "K05" else f"{k}_ck"] = v   # 差し替える前の CK の値(三角は元の表の値)
    o["差し替え無し"] = " ".join(k for k in MERGE if k not in src)
    o["changed"] = " ".join(k for k in ITEMS if new[k] != r[k]); o["errors"] = errs[i]
    rows.append(o)
X = pd.DataFrame(rows); assert len(X) == len(cd) and X.id.is_unique
head = "# 実験。観測専用 / 売買未使用。手順CK。項目=主に使う答え(入る時刻・行の値段で付け直し+K02/K03/K25/K23/K24/K36は他の手順の列、三角のK33はK33_tri)。項目_ck=差し替える前。項目_scene=付け直す前の表の値。三角の行は多くが元の表の値。勝ち負けは計算していない。\n"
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
        if k == "K33" and K33TRI is not None and r["形"] == "c": t = "step_cx2_k33tri の K33_tri"
        if r["形"] == "c" and i in TRI and k != "K48" and k in TRI[i].get("why", {}): t = TRI[i]["why"][k]
        if k == "K33" and i in PAIR: t = "入る時刻で作り直し(三角の場面の時刻の答えを写さない)。 " + PAIR[i]["why"]
        if k == "K05": t = "K05_announced(発表後版)を入る時刻・入る値段で。K05_2y の答えは列 K05_2y"
        if k == "K24" and r["形"] == "c": t = TRI24
        if k == "K41": t = "逆向きの名前だけなら×(step_cz_cols の judge)。名前は列 K41_name。 " + str(t)
        if k in MERGE and i in OVM[k].index:
            f, col = MERGE[k]; t = f"{f} の {col}" + ("(入る時刻)" if f.startswith("step_cx2b") else "") + (f" 対象外の理由: {W25.at[i, 'K25_why_na']}" if k == "K25" and W25.at[i, "K25_why_na"] else "")
        RS.append((i, k, r[k], str(t)))
(TAB / "step_ck_reasons.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順CK。答えを出したのと同じ計算の、入る時刻で測った数・文。\n" + pd.DataFrame(RS, columns=["id", "item", "answer", "numbers"]).to_csv(index=False)).encode(), mtime=0))
SRC = []
for k in ITEMS:
    line_src, tri_src = "CK 作り直し(step_ck_build・入る時刻)", "元の表 step_cy_trades(場面=入る時刻)"
    if k in "K47 K48 K49 K50".split(): line_src += "。K36_kept が違う行は step_ck_ov"; tri_src = "step_ck_tri(K33_tri・K36_kept・直した利確)"
    if k == "K09": tri_src = "step_ck_tri"
    if k in MERGE: f, col = MERGE[k]; line_src = tri_src = f"{f} の {col}" + ("" if set(cd.id) <= set(OVM[k].index) else f"(表に無い {len(set(cd.id) - set(OVM[k].index))} 行は CK/元の表のまま)")
    if k == "K33" and K33TRI is not None: tri_src = "step_cx2_k33tri の K33_tri"
    if k == "K05": line_src = tri_src = "K05_announced を step_ck_merge で入る時刻・値段から"
    if k == "K41": line_src += " → 同じ向きだけ○(step_cz_cols の judge)"; tri_src += " → 同じ向きだけ○"
    if k in "K52 K54 K56 K57".split(): tri_src = "step_ck_merge が行の損切り・利確(直した利確)で"
    if k == "K24": tri_src = "step_cz_k24_tri の今の形の K24_tri(106行とも まだ)"
    if k == "K41": line_src = "step_cz_k41_entry の K41_entry"
    SRC.append(dict(item=k, 主の列=k, 線の行=line_src, 三角の行=tri_src))
pd.DataFrame(SRC).to_csv(TAB / "step_ck_source.csv", index=False)
print("K41: CK の計算と step_cz_k41_entry の違い", len(K41DIF), K41DIF[:5])
# K56: 行の値段で計算した方だけを使う。BN の点検の表(step_cm_trades)と違う行の一覧
cm = rd("step_cm_trades.csv.gz"); now = X.set_index("id"); D = []
def gate56(x):
    if not (x["損切り"] and x["利確"]): return "置けない", "損切りか利確の値段が無い"
    sg = 1 if x["向き"] == "買い" else -1; e, s, t = float(x["入る値段"]), float(x["損切り"]), float(x["利確"])
    if sg * (e - s) <= 1e-9: return "置けない", f"損切り {s} が入る値段 {e} の反対側に無い"
    q = check(sg, e, s, t); return (OK if q[0] else NG), f"入る {e} 損切り {s}({q[1]}pips) 利確 {t}({q[2]}pips) = {q[3]:.2f}倍"
for x in cm.to_dict("records"):
    a, why = gate56(x)
    if a != x["K56"]:
        y = cd.set_index("id").loc[x["id"]].to_dict(); b, why2 = gate56(y)
        D.append(dict(id=x["id"], 形=x["形"], 数える組=x["数える組"], 前の表のK56=x["K56"], 前の表の行の値段の答え=a, 前の表の行の値段=why, まとめのK56=now.K56[x["id"]], まとめの行の値段=why2))
(TAB / "step_ck_k56_diff.csv").write_text("# 手順CK。前の表(step_cm_trades)の K56 が、その行の値段で計算した答えと違う行。まとめは今の行(step_cy_trades)の値段の答え。\n" + pd.DataFrame(D).to_csv(index=False), encoding="utf-8")
print("K56 違う行", len(D), pd.DataFrame(D).groupby(["前の表のK56", "前の表の行の値段の答え"]).size().to_dict())
bad56 = [r["id"] for r in cd.to_dict("records") if gate56(r)[0] != now.K56[r["id"]]]
print("まとめの K56 と行の値段の答えが違う行", len(bad56), bad56[:5])
for x in D:
    if x["前の表のK56"] == "置けない": print("置けない の行", x)
print("表 step_ck_items.csv.gz 行", len(X), "鍵の重なり", int(X.id.duplicated().sum()))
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
