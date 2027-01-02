"""実験。観測専用 / READY通知不可 / 売買未使用。手順DC2: K48_fix・K30 の内訳・項目どうしの食い違い。今の列は残す。勝ち負けは計算しない。
python -B step_dc2_cols.py"""
import re
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
OK, NG, UNK, NOREC = "○", "×", "分からない", "内訳の表が無い"
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")

Y = rd("step_cy_trades.csv.gz"); Y = Y[Y["数える組"] != "落ちた(数えない)"].set_index("id")
M = rd("step_cm_trades.csv.gz").set_index("id"); C = rd("step_ck_partial_cv.csv.gz").set_index("id")
W = rd("step_ck_partial_cv_why.csv.gz").set_index(["id", "item"])
cl = pd.concat([rd("step_cl_items.csv.gz"), rd("step_cl_items_tri.csv.gz")]).drop_duplicates("id").set_index("id")
it = pd.concat([rd(f"items45_{n}.csv.gz") for n in ("halfyear", "2y_extra")]).set_index("id")

neck_ok = lambda w: "首を終値で抜けた" in w.split(" / 型の抜け")[0]      # step_bm3_build.py:46-49
pb_ok = lambda w: "型の抜け(M162)=○" in w
verdict = lambda x, u: NG if x else UNK if u else OK
out = []
for i, y in Y.iterrows():
    o = dict(id=i, 形=y["形"], K48_前=y.K48)
    if i in M.index:
        v = {k: M.at[i, f"K47_{k}"] for k in EIGHT}
        x = [k for k in EIGHT if v[k] == NG]; u = [k for k in EIGHT if v[k] == UNK]
        o.update(K48_fix_内訳の表=verdict(x, u), 違う項目="|".join(x), 分からない項目="|".join(u),
                 内訳の時刻="入る時刻" if M.at[i, "K47_50の時刻"][:16] == M.at[i, "入る時刻_utc"][:16] else "場面の時刻")
    else: o.update(K48_fix_内訳の表=NOREC, 違う項目="", 分からない項目="", 内訳の時刻="")
    # 入る時刻の版(線の行は CK の K47 の数、三角は内訳の表=入る時刻)
    if y["形"] == "c": o["K48_fix"] = o["K48_fix_内訳の表"]
    elif (i, "K47") in W.index:
        g = re.search(r"○(\d+) ×(\d+) 分からない(\d+)", W.at[(i, "K47"), "numbers"]); o["K48_fix"] = verdict(int(g[2]), int(g[3]))
    else: o["K48_fix"] = NOREC
    # K30
    o["K30_前"] = y.K30
    o["K30_n_場面"] = cl.k30C_n.get(i, "")
    if i in it.index:
        z = it.at[i, "K30_why"]; g = lambda k: (re.search(rf"根拠{k}=([^\s。)]+)", z) or [0, ""])[1]
        o.update(K30_型_古い文=g("B"), K30_役割_古い文=g("C"))
    if y["形"] != "c" and i in C.index:
        m = C.loc[i]; why = m.m_k33_why_old
        old_b = neck_ok(why) or pb_ok(why)
        new_b = (neck_ok(why) and m.m_neck_clear == OK) or m.m_pb == OK
        role = int(m.m_k30B_n) - (m.m_reach50_B == OK) - old_b
        n = role + new_b + (m.m_reach50_C == OK)
        o.update(K30_型=OK if new_b else NG, K30_役割=OK if role else NG, K30_戻り50=m.m_reach50_C, K30_n=int(n), K30_fix=OK if n >= 2 else NG,
                 K30_型の古新が違う=OK if old_b and not new_b else NG)
    out.append(o)
X = pd.DataFrame(out)
X.to_csv(T / "step_dc2_cols.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
for f, z in X.groupby("形"):
    print(f, len(z))
    for a in ("K48_fix", "K48_fix_内訳の表"): print(a, z.groupby(["K48_前", a]).size().to_dict())
    print("分からない項目(内訳の表。×0の行)", pd.Series([k for s, v in zip(z["分からない項目"], z["K48_fix_内訳の表"]) if v == UNK for k in s.split("|")]).value_counts().to_dict())
    print(z["内訳の時刻"].value_counts().to_dict())
z = X[X.形 == "e2"]
print("K30 入る時刻 fix", z.K30_fix.value_counts().to_dict(), "n", z.K30_n.value_counts().to_dict(), "前→後", z.groupby(["K30_前", "K30_fix"]).size().to_dict(), "型の古新が違う", int((z.K30_型の古新が違う == OK).sum()))
# 場面の時刻(絵の文)の食い違い
s = X[(X.K30_n_場面 != "") & X.K30_型_古い文.notna()]
calc = (s.K30_型_古い文 == OK).astype(int)
print("場面: 文の型○の行", int(calc.sum()), "うち数0", int(((calc == 1) & (s.K30_n_場面 == "0")).sum()))
# 文の型○なのに数に入っていない行: 数 < 型+役割+戻り50
rc = M.reindex(s.id); r50 = it.reindex(s.id)
b3 = pd.concat([rd("step_bi3_table.csv.gz")]).set_index("id") if (T / "step_bi3_table.csv.gz").exists() else None
if b3 is not None and "k31C_reach50_fix" in b3:
    rr = (b3.k31C_reach50_fix.reindex(s.id) == OK).astype(int).values
    exp = calc.values + (s.K30_役割_古い文 == OK).astype(int).values + rr
    print("場面: 文の印の合計≠数", int((exp != s.K30_n_場面.astype(int).values).sum()), "/", len(s), "文の方が多い", int((exp > s.K30_n_場面.astype(int).values).sum()))
# 3) 同じ言葉の食い違い(内訳の表。線と三角)
m = M.reindex(Y.index).dropna(subset=["K47_ダウの形"])
pairs = [("K47_上の足の向き", "K08"), ("K47_ダウの形", "K49_ダウ"), ("K47_ダウの形", "K50_1 ダウの流れは明確"), ("K47_ローソク足", "K49_値動き"),
         ("K47_ローソク足", "K50_5 転換・反転の足が出た"), ("K47_損切りの位置", "K50_6 明確な損切りの点がある"), ("K47_損切りの位置", "K53")]
print("比べた行", len(m))
for a, b in pairs:
    d = m[m[a] != m[b]]; print(a, "vs", b, "違う", len(d), "(場面の時刻の内訳の行", int((X.set_index("id").reindex(d.index)["内訳の時刻"] == "場面の時刻").sum()), ")", (d[a] + "/" + d[b]).value_counts().head(3).to_dict())
