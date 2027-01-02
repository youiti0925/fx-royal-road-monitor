"""実験・観測専用。手順FP: DEFECTS.csv の open の件を閉じるための証拠を集める。勝ち負けは読まない。DEFECTS.csv は書き換えない。
表: tables/step_ck_items3.csv.gz があればそれ、無ければ step_ck_plan3.csv の元の列(step_ck_join3.build を、行が足りない所は空にして呼ぶ。何も書かせない)。
python3 -B step_fp_defects.py  -> tables/step_fp_defects.csv、tables/step_fp_rows.csv.gz、tables/step_fp_unseen.csv"""
import sys, re, gzip, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
import numpy as np, pandas as pd
OK, NG = "○", "×"
rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
def L(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

J = L("fpj3", H / "code/step_ck_join3.py")

def joined():
    main = rd(T / "step_dw7_main.csv.gz").set_index("id", drop=False)
    if (T / "step_ck_items3.csv.gz").exists():
        t = rd(T / "step_ck_items3.csv.gz").set_index("id"); return main, {c: t[c].reindex(main.index).fillna("") for c in t.columns}, "step_ck_items3"
    orig = J.pick
    def pick(tab, p, need, bad, what, cache):
        t = orig(tab, p, [], bad, what, cache)
        if t is None: return None
        miss = [i for i in need if i not in t.index]
        return t.reindex(t.index.union(miss)).fillna("") if miss else t
    J.pick = pick
    _P, _ids, got = J.build(J.TAB)[:3]
    return main, {c: pd.Series(v, dtype=object).reindex(main.index).fillna("") for c, v in got.items()}, "plan3 の元の列"

main, G, SRC = joined()
N = len(main); F = main.形; 主 = main.組_合わせ == "主"
blank = pd.Series("", index=main.index, dtype=object)
g = lambda k: G.get(k, blank)
def col(table, c): return rd(T / table).set_index("id")[c].reindex(main.index).fillna("")
num = lambda s: pd.to_numeric(s, errors="coerce")
K14 = g("K14"); K24 = g("K24"); K40 = g("K40"); K31 = g("K31"); K43 = g("K43")
fa2 = lambda c: col("step_fa2_cols.csv.gz", c); fd = lambda c: col("step_fd_cols.csv.gz", c); fg = lambda c: col("step_fg_k40.csv.gz", c)
e2 = F == "e2"

D = rd(ROOT / "docs/research/DEFECTS.csv"); OPEN = D[D.status == "open"].set_index("id")
HIST = re.split(r"\n## ", (ROOT / "docs/research/FIX_HISTORY.md").read_text(encoding="utf-8"))
def fixes(d): return " ".join(s.split(".")[0] for s in HIST if re.search(rf"(?<![0-9A-Z]){d}(?![0-9])", s))
out, rows = [], []
def ids(m, n=5): return " ".join(main.index[m][:n])
def add(d, expr, m, look, note="", count=None, unit="行", some=None):
    if d not in OPEN.index: return          # 閉じた(fixed)件の証拠は集めない
    n = int(m.sum()) if count is None else count
    out.append({"番号": d, "done_when": OPEN.at[d, "done_when"], "式": expr, "満たさない数": n, "単位": unit, "うち主": int((m & 主).sum()) if count is None else "",
                "id5つ": ids(m) if some is None else some, "直しのFIX": fixes(d), "絵で見る": look, "注": note})
    if count is None: rows.extend({"番号": d, "id": i} for i in main.index[m])

# ---- D03
foot = fa2("K14_足"); brk5 = fa2("K14_割った足_5分"); mis = (K14 == OK) & (brk5 != "")
add("D03", "K14_足 != 'M5'(主の K14 の押し安値・戻り高値を取った足が 5 分足でない)", foot.ne("M5") & foot.ne(""), "固定の 12 枚(B 番号)は今の表に無い。代わりに見る: " + ids(mis, 12),
    f"別の見方: 同じ値段を 5 分足の終値で見ると割っているのに K14○ = {int(mis.sum())} 行(主 {int((mis & 主).sum())})。15 分足でよいかは決めが要る")
# ---- D14
w = num(fa2("K14_抜けた幅pips"))
add("D14", "K14 == × かつ K14_抜けた幅pips が数字でない", (K14 == NG) & w.isna(), "要らない(列だけ)", f"× の行 {int((K14 == NG).sum())}。幅の数字がある行は全部で {int(w.notna().sum())}")
# ---- 絵の記録(D15 と「直した物の見直し」で使う)
LOOK = []
for p in sorted(T.glob("LOOK*.csv")):
    LOOK.append((p.name, p.stat().st_mtime, p.read_text(encoding="utf-8", errors="replace")))
P = rd(T / "step_ck_plan3.csv")
def srcs(k):
    q = P[(P.項目 == k) & (P.形 == "e2") & P.種類.isin(["答え", "二段", "照合"])]
    return [T / f"{n}{e}" for x in q.元の表 for n in x.split("+") for e in (".csv.gz", ".csv") if (T / f"{n}{e}").exists()]
def seen(k):
    """今の主の列を作った表より新しい LOOK の表に、その項目の番号がある -> 表の名前。"""
    t = max((p.stat().st_mtime for p in srcs(k)), default=None)
    if t is None: return ""
    return " ".join(n for n, m, s in LOOK if m >= t and re.search(rf"{k}(?!\d)", s))
ITEMS = [k for k in rd(T / "step_dk3_cover.csv").項目]; assert len(ITEMS) == 45
unseen_items = [k for k in ITEMS if not seen(k)]
add("D15", "45 項目のうち、今の主の列の表より新しい LOOK の表に番号が出ない項目(ファイルの時刻で見る。固定の 12 枚かは式に出来ない)", e2 & False,
    "項目ごとの絵: " + " ".join(unseen_items), "LOOK に番号があっても『固定の 12 枚で全部』ではない", count=len(unseen_items), unit="項目", some=" ".join(unseen_items[:5]))
# ---- D21
start, away, bar, dec = fd("K24_start_t"), fd("K24_away_pips"), fd("K24_bar_t"), fd("K24_dec_t")
way = col("step_dl2_detail.csv.gz", "K43_入り方")
a = e2 & (K24 == OK) & ((start == "") | (away == "") | (bar == "") | ((dec != "") & (bar <= dec))); b = (K43 == OK) & way.ne("retest") & way.ne("")
add("D21", "(線の行 K24○ で 戻りの始まり/離れた幅/反転の足 が空、か反転の足が確かめの足以前) か (K43○ で K43_入り方 != retest)", a | b,
    "固定の 12 枚の代わり: " + ids((K43 == OK) & e2, 6) + " " + ids((K24 == OK) & e2, 6), f"K24 側 {int(a.sum())}、K43 側 {int(b.sum())}(K43_入り方 は step_dl2_detail)")
# ---- D35
dist = fg("先からの距離_pips"); datr = fg("先からの距離_ATR4h")
add("D35", "K40 == ○ かつ 先からの距離(pips・ATR)が空", (K40 == OK) & ((dist == "") | (datr == "")), "絵の文に距離が出るか・変わった絵: FG_K40_01/02 には距離の文が無い。" + ids((K40 == OK), 6),
    "列はある。絵の文への記載と、所有者に ○ の決め方を聞く所は式に出来ない。比べる形の列は K40_内訳(K40_s2)")
# ---- D36
mk = fa2("K14_割った足"); none = col("step_dl2d_k38.csv.gz", "K38_name") == ""
add("D36", "K14 == × かつ K14_割った足(絵の印の元)が空", (K14 == NG) & (mk == ""), "印が描かれるか・型なしの札が「線」か: " + ids((K14 == NG) & none, 12), "絵の中身は式に出来ない")
# ---- D39
edge = fa2("K31_端")
add("D39", "K31_端 == ○(始点が範囲の端)。広げた範囲の始点を並べる列が今の表に無いので、この行は全部満たさない", edge == OK, "変わった回の絵: " + ids(edge == OK, 12),
    "step_fa_cols・step_fa2_cols に広げた始点の列は無い。この行の K31 は今は全部 × : " + str(K31[edge == OK].value_counts().to_dict()))
# ---- D45
aa = num(fd("K24_away_atr"))
a = e2 & (K24 == OK) & ~(aa > 0); b = (F == "c_cf") & (K24 == OK)
add("D45", "(線の行 K24○ で 離れた幅 ATR が空か 0 以下) か (三角の確かめ後 K24○: 離れた幅の列が無い)", a | b, "○ の 6 枚: " + ids((K24 == OK) & e2 & (aa < aa[(K24 == OK) & e2].quantile(.1)), 6),
    f"線 {int(a.sum())}、三角 {int(b.sum())}。一度離れてから戻ったかは絵で見る(離れた幅が小さい順の 1 割から出した)")
# ---- D48
bt = fg("足の時刻"); w40 = g("K40_理由"); w24 = g("K24_理由"); k41k40 = fd("K41_K40")
diff = e2 & (K24 == OK) & (K40 == OK) & (bt != bar)
silent = e2 & (((K24 == OK) & (K40 == NG) & (w40 == "")) | ((K40 == OK) & (K24 == NG) & (w24 == "")))
stale = k41k40.ne("") & k41k40.ne(K40)
add("D48", "(K24○ と K40○ で選んだ足の時刻が違う) か (片方 ○ 片方 × で × 側の理由の文が空) か (K41 が使った K40 の答えが今の K40 と違う)", diff | silent | stale,
    "固定の 19 場面(B 番号)は今の表に無い。代わり: " + ids(diff, 10), f"足が違う {int(diff.sum())}、理由が空 {int(silent.sum())}、K41 が古い {int(stale.sum())}。K24 は場面の線の帯の 5 分足だけ、K40 は上の足の帯で 5 分と 15 分(決め方が別)")
# ---- D50
lo, hi, cl = (num(col("step_fa_cols.csv.gz", c)) for c in ("K31_帯下", "K31_帯上", "終値"))
px_ = num(main["入る値段"]); buy_ = main.向き == "買い"
outside = (K31 == OK) & ((px_ < lo - 1e-9) | (px_ > hi + 1e-9))          # K31 の決め(step_bd_table)は今の値段=入る値段
A = L("fpa", H / "code/step_cx2_trirows3.py").D.A; _m1, _c, d = A.load()
notouch = pd.Series(False, index=main.index)
for i in main.index[outside]:
    n = d.n_at("M15", np.datetime64(main.at[i, "入る時刻_utc"][:16], "ns")); h, l = d.arr["M15"][1][n - 24:n], d.arr["M15"][2][n - 24:n]
    touched = bool(((l <= hi[i] + 1e-9) & (h >= lo[i] - 1e-9)).any())
    notouch[i] = not (touched and (px_[i] > hi[i] if buy_[i] else px_[i] < lo[i]))        # 返した = 入る向きの側に出ている
k29 = g("K29").where(g("K29") != "", g("K29_fb2")); bad29 = (k29 == OK) & (K31 != OK)
add("D50", "(K31○ で 入る値段が帯の外 かつ「直近の 15 分足 24 本で帯に触れて入る向きの側に返した」でない) か (K29○ で K31 が ○ でない)", notouch | bad29, "K31 の ○6: " + ids(K31 == OK, 6) + " ×6: " + ids(K31 == NG, 6) + " / K29○: " + ids(k29 == OK, 6),
    f"K31○ {int((K31 == OK).sum())}(帯の外 {int(outside.sum())})。K29○ は {int((k29 == OK).sum())} 行(線の行は {int(((k29 == OK) & e2).sum())}。○6×6 は線の行では作れない)")
# ---- D61
ans = {k: g(k) for k in ITEMS}; ans["K41"] = fd("K41_main")
for k in ("K29", "K30"): ans[k] = g(k).where(g(k) != "", g(k + "_fb2"))
A45 = pd.DataFrame(ans); empty = A45.eq(""); m = empty.any(axis=1)
px, st, tp = (num(main[c]) for c in ("入る値段", "損切り", "利確")); sg = np.where(main.向き == "買い", 1, -1)
rr = (sg * (tp - px)) / (sg * (px - st)); k56 = g("K56"); mis56 = k56.isin([OK, NG]) & ((k56 == OK) != (rr >= 2 - 1e-6))
allrow = [k for k in ITEMS if empty[k].all()]; some = {k: int(empty[k].sum()) for k in ITEMS if empty[k].any() and k not in allrow}
always = [k for k in ITEMS if set(A45[k]) - {""} == {OK}]
add("D61", "45 項目のどれかが空の行(つないだ表が無ければ元の列)。別に K56 と実際の入る値段・損切り・利確の 2 倍が合わない行、○ しか無い項目", m, "要らない(表の作り)",
    f"全行が空の項目 {allrow}。一部が空 {some}。K56 の不一致 {int(mis56.sum())} 行。○ しか無い {always}。step_ck_items3 は{'ある' if SRC == 'step_ck_items3' else '無い'}")
# ---- D64
items64 = "K05 K06 K13 K14 K20 K22 K23 K25 K27 K31 K33 K38 K40 K42 K45".split()
one = [f"{k}(○{int((A45[k] == OK).sum())} ×{int((A45[k] == NG).sum())})" for k in items64 if (A45[k] == OK).sum() == 0 or (A45[k] == NG).sum() == 0]
E_ = rd(T / "step_da_elements.csv"); E_ = E_[E_.項目.isin(items64)]; lack = E_[E_.状態 != "有る"]
add("D64", "15 項目で ○ か × が 0 の物 + step_da_elements の状態が「有る」でない要素(古い一覧。今の列では数え直していない)", e2 & False,
    "項目ごとの ○× の絵", f"片方しか出ない: {one or 'なし'}。要素 {len(E_)} 中「有る」でない {len(lack)}: " + " ".join(sorted(set(lack.項目))), count=len(one) + len(lack), unit="項目/要素", some=" ".join(sorted(set(lack.項目))[:5]))
# ---- D65
head = set(main.columns) | set(G) | set(rd(T / "step_ee_marks.csv.gz").columns)
have = [c for c in head if re.search("勢い|降り|1分", c)]
add("D65", "数えるプログラムが読む表(主の表・つないだ列・step_ee_marks)に 勢い・降りる合図・1 分足の位置 の列がある", pd.Series(not have, index=main.index), "列が出来てから",
    f"当たる列: {have or 'なし'}。別の表 step_d65_e0e1 / step_d65_lines はあるが royal_count は読まない")
# ---- D70(作業中に DEFECTS に増えた)
neck = col("step_fc2_cols.csv.gz", "K53_線の種類") == "首の山谷"
N_ = L("fpn", H / "code/step_dn5_k40.py"); src, it = N_.setup_targets()
rep = pd.concat([rd(T / f"items45_{q}.csv.gz") for q in ("halfyear", "2y_extra")]).set_index("id").rep_line_id
typ = pd.Series("", index=main.index, dtype=object)
for i in main.index[neck]:
    o_ = it.loc[i]; q = N_.F.context.targets[src[i]][(o_.time_utc, o_.side)]; q = q[q.line_id == rep[i]]
    typ[i] = str(q["name"].iloc[0]).replace("の首", "") if len(q) else "?"
k38 = col("step_dl2d_k38.csv.gz", "K38_name"); m70 = neck & (k38 != typ)
add("D70", "首の線の場面(K53_線の種類=首の山谷)で、K38_name が場面の線の名前(…の首)の型と違う。K33・K34・K39 が同じ型の点を見たかは点の列が無く式に出来ない", m70,
    "×→○ 3 と × のまま 3(直した後)。今の材料: " + ids(m70 & (g("K38") == NG), 6) + " " + ids(m70 & (g("K38") == OK), 6),
    f"首の場面 {int(neck.sum())}。場面の型 {typ[neck].value_counts().to_dict()}。違う行の K38_name {k38[m70].value_counts().head(6).to_dict()}")
assert {r["番号"] for r in out} == set(OPEN.index), set(OPEN.index) ^ {r["番号"] for r in out}
X = pd.DataFrame(out).sort_values("番号"); X.to_csv(T / "step_fp_defects.csv", index=False)
(T / "step_fp_rows.csv.gz").write_bytes(gzip.compress(("# 実験。手順FP: 満たさない行(番号ごと)。元: " + SRC + "\n" + pd.DataFrame(rows).to_csv(index=False)).encode(), mtime=0))
# ---- 直した物の見直し
U = []
for r in D[D.status.str.startswith(("fixed", "done")) & D.done_when.str.contains("絵|枚")].to_dict("records"):
    ks = sorted(set(re.findall(r"K\d\d", r["what"].split("(")[0])) or set(re.findall(r"K\d\d", r["what"] + r["done_when"])))
    if not ks: U.append({"番号": r["id"], "項目": "", "理由": "項目の番号が無く、LOOK の表と結べない"}); continue
    no = [k for k in ks if not seen(k)]
    if no: U.append({"番号": r["id"], "項目": " ".join(no), "理由": "; ".join(f"{k}: 今の列の表({' '.join(p.name for p in srcs(k)) or '未定'})より新しい LOOK の表に {k} が出ない" for k in no)})
pd.DataFrame(U, columns=["番号", "項目", "理由"]).to_csv(T / "step_fp_unseen.csv", index=False)
print("元:", SRC, "行", N)
for r in X.to_dict("records"): print(r["番号"], r["満たさない数"], r["単位"], "主", r["うち主"], "|", r["注"][:230], "|", r["id5つ"])
print("見直していない", len(U), [(u["番号"], u["項目"]) for u in U])
