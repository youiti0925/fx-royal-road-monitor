"""実験。観測専用 / READY通知不可 / 売買未使用。手順DB(1・2): 別の表にある列を step_cy_trades の全行へつなぐだけ。
新しい決め方・数字は足さない。勝ち負けは計算しない。行は減らさない・止める条件は足さない。前の列(cy の K 列)は書き写すだけ。
python -B step_db_join.py -> tables/step_db_join.csv.gz, step_db_k38_list.csv, step_db_counts.csv"""
import gzip
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
T = lambda f: rd(f).drop_duplicates("id").set_index("id")

cy = rd("step_cy_trades.csv.gz").set_index("id")
ids = cy.index; tri = cy["形"] == "c"; ln = ids[~tri]; tr = ids[tri]
out = cy[["形", "向き", "数える組", "K05", "K06", "K22", "K23", "K25", "K27", "K36", "K42", "K45"]].copy()


def join(name, col, ltab, ttab=None, new=None):
    """線の行は ltab、三角の行は ttab(無ければ空)。表に無い行は空。"""
    s = pd.Series("", index=ids, dtype=object)
    s.loc[ln] = ltab[col].reindex(ln).fillna("").values
    if ttab is not None and col in ttab: s.loc[tr] = ttab[col].reindex(tr).fillna("").values
    out[new or name] = s


bi, bi2, bn, bf2, bh = (T(f) for f in ("step_bi_table.csv.gz", "step_bi2_table.csv.gz", "step_bn_items.csv.gz", "step_bf2_table.csv.gz", "step_bh_table.csv.gz"))
for c in "k22_support k22_resistance k22_horizontal k22_slant k22_neck k22_found_n k27_squeeze_10 k27_stops_other K27_strict_10 k42_from_break_1atr k42_from_break_2atr k45_wait k45_macd_zero k45_macd_cross k45_macd_hist".split():
    join(c, c, bi, bn)
for c in "k22_slant_near_2 k22_horizontal_near_2 k22_neck_near_2 k27_squeeze_body_10".split(): join(c, c, bi2, bn)
join("k27_dir_brk", "k27_dir_brk", bi, bn)
join("K25_side", "K25_side", bf2, bn)
bc = pd.concat([rd(f"step_bc5_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
for c, n in zip("bc_a_c1 bc_a_c2 bc_a_c3 bc_a_c4".split(), "K23_f1_上の足 K23_f2_3回 K23_f3_キリ番 K23_f4_抜け3未満".split()): join(n, c, bc)
k23 = [T(f) for f in ("step_cz_k23.csv.gz", "step_cz_k23_add.csv.gz") if (TAB / f).exists()]
out["K23_entry"] = pd.concat(k23).K23_entry.reindex(ids).fillna("")
for f, c in (("step_cx2b_cols.csv.gz", "K25_fix"), ("step_cx2_k36.csv.gz", "K36_kept")):
    out[c] = T(f)[c].reindex(ids).fillna("")
# ---- 2) 列が無かった物。今ある値を分けて書くだけ ----
out["K05_円の組"] = "○"                                   # この表は全部ドル円
join("K06_急落中", "k06_crash_mark", bh, bn)
out["K06_急落中"] = out["K06_急落中"].map({"急落中": "○", "": "×"})
out["K06_通常の判定"] = out["K06_急落中"].map({"○": "無効(急落中)", "×": "有効"})       # 印だけ。行は残す
join("K38_第2波(=K43)", "K43", cy, cy)                  # CORE K43「Retest (second wave)」

# K45 の RSI: 今の K45_why の文に書いてある値と読み方をそのまま列に分けるだけ(場面の時刻)。期間14は AI の仮(missing_items A23)、レンジの読みは A25
why = pd.concat([pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").K45_why.reindex(ln), bn.K45_why.reindex(tr)]).reindex(ids).fillna("")
v = why.str.extract(r"RSI([\d.]+) MACD")[0].astype(float); st = why.str.extract(r"状態=(\S+)")[0]; buy = cy["向き"] == "買い"
unk = why.str.startswith("状態が決まらない"); st[unk] = "決まらない"
vote = pd.Series("", index=ids, dtype=object)
rng = (st == "レンジ") & v.notna(); vote[st.notna() & (st != "レンジ")] = "対象外"; vote[unk] = "分からない"; vote[rng] = "中間"
vote[rng & (((v <= 30) & buy) | ((v >= 70) & ~buy))] = "○"; vote[rng & (((v >= 70) & buy) | ((v <= 30) & ~buy))] = "×"
out["K45_RSI値"] = v.map(lambda z: "" if pd.isna(z) else f"{z:.1f}"); out["K45_状態"] = st.fillna(""); out["K45_RSI逆張り"] = vote
# ---- 列名の終わりに時刻の印。_入=入る時刻 / _場=場面の時刻(CK が出たら置き換える) ----
still = {"形", "向き", "数える組", "K05_円の組"}
out = out.rename(columns={c: (c if c in still else c + "_入" if c.endswith(("_entry", "_kept")) else c + "_場") for c in out.columns})
head = ("# 実験。観測専用。手順DB。別の表の列を step_cy_trades の全行へつないだだけ。勝ち負けは計算していない。"
        "列名の終わり _入=入る時刻 / _場=場面の時刻。空=元の表にその行が無い。AI の仮の数字は step_db_assumptions.csv。\n")
assert len(out) == len(cy) and list(out.index) == list(cy.index)
(TAB / "step_db_join.csv.gz").write_bytes(gzip.compress((head + out.reset_index().to_csv(index=False)).encode(), mtime=0))
m = out[out["数える組"] == "主"]
C = [dict(列=c, 主の行=len(m), 丸=int((m[c] == "○").sum()), ばつ=int((m[c] == "×").sum()), 空=int((m[c] == "").sum()), 三角の空=int(((m[c] == "") & (m["形"] == "c")).sum()))
     for c in out.columns if c not in ("形", "向き", "数える組")]
pd.DataFrame(C).to_csv(TAB / "step_db_counts.csv", index=False)

pd.DataFrame([("K45_RSI値_場・K45_RSI逆張り_場", "RSI の期間 14", "AI の仮(missing_items/code/items.py の A23)。70/30 とレンジだけで使う事は資料"),
    ("K45_状態_場", "レンジ・トレンド・スクイーズの分け方(20本平均・2σ ほか)", "AI の仮(同 A23・A25)"),
    ("K06_急落中_場・K06_通常の判定_場", "24時間の下げが4時間足ATRの3倍", "AI の仮(step_bf2_table の今の決まり)")],
    columns=["列", "数字", "印"]).to_csv(TAB / "step_db_assumptions.csv", index=False)
names = pd.concat([T("step_cl_items.csv.gz").K38_name, T("step_cl_items_tri.csv.gz").K38_name]).reindex(m.index).fillna("")
n = lambda *a: int(names.isin(a).sum())
K33, BRK = "K33(首を終値で抜けた時)", "型の抜け pattern_break(M162)。形がはっきりした時だけ K30・K29 へ。K33 には数えない"
L = [("二つの山・二つの底", "認識する", "v7_reading/code/read.py:528 necks", K33, n("二つの山", "二つの底")),
     ("三つの山・三つの底", "認識する", "code/step_cg_facts.py・step_cg_build.py", K33, n("三つの山", "三つの底")),
     ("三尊・逆三尊", "認識する", "v7_reading/code/read.py:528 necks", K33, n("三尊", "逆三尊")),
     ("上昇・下降フラッグ", "認識する(2本の斜めの線の組だけ)", "v7_reading/code/read.py:513・v6/code/v6h.py:63", BRK, n("上昇フラッグ", "下降フラッグ")),
     ("上昇・下降・対称三角", "認識する(2本の斜めの線の組だけ)", "v7_reading/code/read.py:513・v6/code/v6h.py:63・code/step_bl_scan.py", BRK, n("上昇三角", "下降三角", "対称三角")),
     ("上昇・下降ウェッジ", "認識する(2本の斜めの線の組だけ)", "v7_reading/code/read.py:513・v6/code/v6h.py:63", BRK, n("上昇ウェッジ", "下降ウェッジ")),
     ("抜けて戻る(break-and-return)", "認識する(型の名前ではなく入り方)", "K43 の列 code/step_bm3_build.py", "型ではない。K43 に出る", ""),
     ("第2波の入り", "認識する(CORE K43 が同じ物と書いている)", "K43 の列", "型ではない。K43 に出る", "")]
pd.DataFrame(L, columns=["型(CORE K38 の一覧+三つの山)", "認識", "コード", "軸Bに数えるか", "主の行で型の名前"]).to_csv(TAB / "step_db_k38_list.csv", index=False)
print(pd.DataFrame(C).to_string(index=False)); print(pd.DataFrame(L)[[0, 4]].to_string(index=False))
