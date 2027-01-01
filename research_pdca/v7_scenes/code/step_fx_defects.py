"""実験・観測専用。手順FX: 開いている不具合を、done_when の条件ごとに調べる。勝ち負けは読まない。DEFECTS.csv は書かない。
--plan  今ある材料の列で(plan3 の元の表に、三角の K24・K41 は step_fp3_tri を重ねる)
--check つないだ step_ck_items3.csv.gz で(無ければ止まる)。材料と違う値の行も数える
機械の条件は 1 つずつ「わざと間違えた列で × になる」試しを毎回回す(列=試し)。出力 tables/step_fx_defects.csv"""
import re, sys, glob, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
import numpy as np, pandas as pd
OK, NG = "○", "×"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
rd = lambda p: pd.read_csv(p if Path(p).is_absolute() else T / p, comment="#", dtype=str, keep_default_na=False)
num = lambda s: pd.to_numeric(s, errors="coerce")

def materials():
    src = (H / "code/step_fp_defects.py").read_text(encoding="utf-8"); head = src[:src.index("main, G, SRC = joined()")]
    ns = {"__file__": str(H / "code/step_fp_defects.py")}; exec(compile(head, "fp_head", "exec"), ns)
    J = ns["J"]; orig = J.pick
    def pick(tab, p, need, bad, what, cache):
        t = orig(tab, p, [], bad, what, cache)
        if t is None: return None
        miss = [i for i in need if i not in t.index]; return t.reindex(t.index.union(miss)).fillna("") if miss else t
    J.pick = pick; got = J.build(J.TAB)[2]; J.pick = orig
    return got

def context(mode):
    main = rd("step_dw7_main.csv.gz").set_index("id", drop=False); ix = main.index
    tb = lambda f: rd(f).drop_duplicates("id").set_index("id").reindex(ix).fillna("")
    mat = {c: pd.Series(v, dtype=object).reindex(ix).fillna("") for c, v in materials().items()}
    tri = rd("step_fp3_tri.csv.gz").set_index("id")
    for k, c in (("K24", "K24_main"), ("K41", "K41_main")):
        v = mat.get(k, pd.Series("", index=ix)).copy(); v.loc[tri.index] = tri[c]; mat[k] = v
    if mode == "check":
        p = T / "step_ck_items3.csv.gz"
        if not p.exists(): raise SystemExit("step_ck_items3.csv.gz がまだ無い。--plan を使う")
        t = rd(p).drop_duplicates("id").set_index("id").reindex(ix).fillna(""); G = {c: t[c] for c in t.columns}
    else: G = mat
    items = list(rd("step_dk3_cover.csv").項目); assert len(items) == 45
    blank = pd.Series("", index=ix, dtype=object)
    x = {"main": main, "主": main.組_合わせ == "主", "形": main.形, "項目一覧": items}
    for k in items: x[k] = G.get(k, blank).copy()
    x["材料"] = {k: mat.get(k, blank) for k in items}
    fa2, fd, fg, p2, fs = tb("step_fa2_cols.csv.gz"), tb("step_fd_cols.csv.gz"), tb("step_fg_k40.csv.gz"), tb("step_fp2_cols.csv.gz"), tb("step_fs_cols.csv.gz")
    t3 = tri.reindex(ix).fillna("")
    for n, c in (("K14_抜けた幅", "K14_抜けた幅pips"), ("K14_割った足", "K14_割った足"), ("K31_端", "K31_端"), ("K14_値段", "K14_main_値段")): x[n] = fa2[c].copy()
    for n in ("D39_端_今", "D39_始点_広げた", "D48_理由"): x[n] = p2[n].copy()
    for n in ("K24_start_t", "K24_dec_t", "K24_bar_t", "K24_away_pips"): x[n] = fd[n].where(~ix.isin(tri.index), t3[n]).copy()
    x["K24_帯pips"] = t3["帯の幅_pips"].copy(); x["K41_K40"] = fd.K41_K40.where(~ix.isin(tri.index), t3.K40_side).copy()
    x["K43_入り方"] = tb("step_dl2_detail.csv.gz")["K43_入り方"].copy()
    for n in ("足の時刻", "先からの距離_pips", "先からの距離_ATR4h"): x["K40_" + n] = fg[n].copy()
    x["帯下"], x["帯上"] = (tb("step_fa_cols.csv.gz")[c].copy() for c in ("K31_帯下", "K31_帯上"))
    x["首"] = fs.首の線の場面.copy()
    for k in ("K33", "K34", "K38", "K39"): x[k + "_首理由"] = fs[k + "_理由"].copy()
    x["首_線の種類"] = tb("step_fc2_cols.csv.gz")["K53_線の種類"].copy()
    x["royal_count"] = re.sub(r'"""[\s\S]*?"""|#.*', "", (H / "code/royal_count.py").read_text(encoding="utf-8"))
    gp = T / "step_gb_k31.csv.gz"
    if gp.exists():                                   # BD の波の直し(手順 GB)。帯は直した方。--plan は答えも重ねる
        gb = tb("step_gb_k31.csv.gz"); x["帯下"], x["帯上"] = gb.K31_帯下.copy(), gb.K31_帯上.copy()
        if mode == "plan": x["K31"] = gb.K31_main.copy()
        x["材料"]["K31"] = gb.K31_main.copy()
    d64 = {(r.項目, r.要素): r for r in rd("step_fp2_d64.csv").itertuples()}
    x["D64"] = d64
    return x

# ---------------- 重い材料(足から) ----------------
def heavy(x):
    A = L("fxa", "step_cx2_trirows3.py").D.A; _m1, _c, d = A.load(); main = x["main"]
    d3 = rd("step_fp3_d03.csv"); order = []
    for r in d3.itertuples():
        tf = r.K14_足; e = int(np.searchsorted(d.end[tf], np.datetime64(r.端の足, "ns"), "left")); mins = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}[tf]
        a, z = d.n_at("M1", d.end[tf][e] - np.timedelta64(mins, "m")), d.n_at("M1", d.end[tf][e]); _o, h, l, _cl = d.arr["M1"]
        sg = 1 if main.at[r.id, "向き"] == "買い" else -1
        pull, new = (int(np.argmin(l[a:z])), int(np.argmax(h[a:z]))) if sg > 0 else (int(np.argmax(h[a:z])), int(np.argmin(l[a:z])))
        order.append((r.id, pull, new))
    x["D03_順"] = pd.DataFrame(order, columns=["id", "戻り", "端"]).set_index("id")
    touch = {}
    px = num(main["入る値段"]); lo, hi = num(x["帯下"]), num(x["帯上"])
    for i in main.index[(x["K31"] == OK) & ((px < lo - 1e-9) | (px > hi + 1e-9))]:
        n = d.n_at("M15", np.datetime64(main.at[i, "入る時刻_utc"][:16], "ns")); h, l = d.arr["M15"][1][n - 24:n], d.arr["M15"][2][n - 24:n]
        side = px[i] > hi[i] if main.at[i, "向き"] == "買い" else px[i] < lo[i]
        touch[i] = bool(((l <= hi[i] + 1e-9) & (h >= lo[i] - 1e-9)).any() and side)
    x["帯に触れて返した"] = touch
    BD = L("fxbd", "step_bd_table.py"); H4h, H4l = d.arr["H4"][1], d.arr["H4"][2]; end = d.end["H4"]; over = {}
    gb = T / "step_gb_k31.csv.gz"; G = None
    if gb.exists():
        G = rd(gb).drop_duplicates("id").set_index("id"); cs = [next((c for c in G.columns if re.search(k + r".*(_t|時刻|足)", c)), None) for k in ("始点", "端")]
        if None in cs: raise SystemExit(f"step_gb_k31 の始点・端の時刻の列が分からない: {list(G.columns)}")
    for i in main.index[x["K31"].isin([OK, NG])]:
        t = np.datetime64(main.at[i, "入る時刻_utc"][:16], "ns"); w = BD.read.wave_big(d, "H4", t); sg = w["dir"]; st, et = w["start_t"], w["end_t"]
        if G is not None and i in G.index and G.at[i, cs[0]] and G.at[i, cs[1]]: st, et = G.at[i, cs[0]][:16], G.at[i, cs[1]][:16]
        s = int(np.searchsorted(end, np.datetime64(st, "ns"), "left")); e = int(np.searchsorted(end, np.datetime64(et, "ns"), "left"))
        ext = H4h if sg > 0 else H4l; px_end = float(ext[e])
        over[i] = float(sg * ((ext[s:e].max() if sg > 0 else ext[s:e].min()) - px_end)) if e > s else 0.0
    x["K31_超え"] = pd.Series(over); x["K31_始点の元"] = "step_gb_k31" if G is not None else "read.wave_big(今の作り)"
    J = L("fxfd", "step_fd_cols.py").S.Judge(); wide = {}
    for i in main.index[(x["K24"] == OK) & (main.形 == "e2")]:
        y = J.R[i]["ev"]; tn = np.datetime64(main.at[i, "入る時刻_utc"][:16], "ns"); z = J.B["M5" if y["type"] == "4" else y["tf"]]
        wide[i] = 100 * max(0.25 * float(z["w"][int((z["end"] <= tn).sum()) - 1]), 0.01)
    x["K24_帯幅"] = pd.Series(wide)
    N_ = L("fxn", "step_dn5_k40.py"); src, it = N_.setup_targets()
    rep = pd.concat([rd(f"items45_{q}.csv.gz") for q in ("halfyear", "2y_extra")]).set_index("id").rep_line_id
    typ = {}
    for i in main.index[x["首_線の種類"] == "首の山谷"]:
        o_ = it.loc[i]; q = N_.F.context.targets[src[i]][(o_.time_utc, o_.side)]; q = q[q.line_id == rep[i]]
        typ[i] = str(q["name"].iloc[0]).replace("の首", "") if len(q) else "?"
    x["首_型"] = typ

# ---------------- 機械の条件。-> (満たさない id の一覧, 調べた行の数) ----------------
def c_d03(x):
    o = x["D03_順"]; bad = list(o.index[o.戻り >= o.端]); return bad, len(o)
def c_d14_col(x):
    m = x["K14"] == NG; return list(m.index[m & num(x["K14_抜けた幅"]).isna()]), int(m.sum())
def c_d14_nostop(x):
    """幅で止めていない = 0.2 pips 未満で割った行も × のまま。"""
    w = num(x["K14_抜けた幅"]); m = (w > 0) & (w < .2); return list(m.index[m & (x["K14"] != NG)]), int(m.sum())
def c_d21(x):
    m = x["K24"] == OK
    a = m & ((x["K24_start_t"] == "") | (x["K24_bar_t"] == "") | ((x["K24_dec_t"] != "") & (x["K24_start_t"] <= x["K24_dec_t"])))
    return list(m.index[a]), int(m.sum())
def c_d21_k43(x):
    m = x["K43"] == OK; return list(m.index[m & (x["K43_入り方"] != "retest")]), int(m.sum())
def c_d35(x):
    m = x["K40"] == OK; return list(m.index[m & ((x["K40_先からの距離_pips"] == "") | (x["K40_先からの距離_ATR4h"] == ""))]), int(m.sum())
def c_d36(x):
    m = x["K14"] == NG; return list(m.index[m & (x["K14_割った足"] == "")]), int(m.sum())
def c_d39_mark(x):
    m = (x["K31_端"] == OK) | (x["D39_端_今"] == "端"); return list(m.index[m & ~((x["K31_端"] == OK) & (x["D39_端_今"] == "端"))]), int(m.sum())
def c_d39_wide(x):
    m = x["D39_端_今"] == "端"; return list(m.index[m & (x["D39_始点_広げた"] == "")]), int(m.sum())
def c_d45(x):
    m = x["K24"] == OK; a = num(x["K24_away_pips"]); w = num(x["K24_帯pips"]).fillna(1.0)     # 線の行は帯の幅の下限 1 pips
    return list(m.index[m & ~(a > w - 1e-9)]), int(m.sum())
def c_d48_why(x):
    m = (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_bar_t"] != x["K40_足の時刻"]); return list(m.index[m & (x["D48_理由"] == "")]), int(m.sum())
def c_d48_k41(x):
    m = x["K41_K40"] != ""; return list(m.index[m & (x["K41_K40"] != x["K40"])]), int(m.sum())
def c_d48_same(x):
    why = x["D48_理由"]; m = (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_bar_t"] != x["K40_足の時刻"]); same = m & why.str.contains("。同じ帯"); return list(m.index[same & ~why.str.contains("選び方も違う")]), int(same.sum())
def c_d50_31(x):
    main = x["main"]; px = num(main["入る値段"]); lo, hi = num(x["帯下"]), num(x["帯上"]); m = x["K31"] == OK
    out = m & ~((px >= lo - 1e-9) & (px <= hi + 1e-9)); return [i for i in main.index[out] if not x["帯に触れて返した"].get(i, False)], int(m.sum())
def c_d50_29(x):
    m = x["K29"] == OK; return list(m.index[m & (x["K31"] != OK)]), int(m.sum())
def c_d61_empty(x):
    A = pd.DataFrame({k: x[k] for k in x["項目一覧"]}); return list(A.index[A.eq("").any(axis=1)]), len(A)
def c_d61_one(x):
    return [k for k in ("K47", "K48", "K50") if not ((x[k] == OK).any() and (x[k] == NG).any())], 3
def c_d61_k56(x):
    main = x["main"]; px, st, tp = (num(main[c]) for c in ("入る値段", "損切り", "利確")); sg = np.where(main.向き == "買い", 1, -1); rr = (sg * (tp - px)) / (sg * (px - st))
    m = x["K56"].isin([OK, NG]); return list(m.index[m & ((x["K56"] == OK) != (rr >= 2 - 1e-6))]), int(m.sum())
def c_d61_mat(x):
    """つないだ表の値が、材料の列と違う行(--plan では三角の K24・K41 を重ねた材料そのもの=0)。"""
    bad = set()
    for k in x["項目一覧"]: bad |= set(x[k].index[x[k] != x["材料"][k]])
    return sorted(bad), len(x["main"])
D64_ITEMS = "K05 K06 K13 K14 K20 K22 K23 K25 K27 K31 K33 K38 K40 K42 K45".split()
D64_WHY = {"K13": "足ごとに分類して使った山谷を描くのが要求で、× の条件が資料に無い(AI の読み)"}
def c_d64(x):
    return [k for k in D64_ITEMS if k not in D64_WHY and not ((x[k] == OK).any() and (x[k] == NG).any())], len(D64_ITEMS)
def c_d64_el(x):
    bad = [f"{k}:{e}" for (k, e), r in x["D64"].items() if r.表 == "無い" or "列が無い" in r.列]; return bad, len(x["D64"])
def c_d65(words):
    return lambda x: ([w for w, pat in words if not re.search(pat, x["royal_count"])], len(words))
D65_W = [("降り方 xB xC xD(早く切る・平均線)", r"[\"']x[BCD][\"']"), ("入り直し", r"reenter|reentry\s*="), ("1 分足の位置 e0 e1", r"[\"']e[01][\"']"), ("両側(反対側)", r"両側|反対側"), ("勢い", r"勢い"), ("負けの分け", r"負けの分け")]
def c_d70_same(x):
    m = x["首"] == OK; bad = []
    for i in m.index[m]:
        got = {g[0] for k in ("K33", "K34", "K38", "K39") for g in [re.findall(r"場面の型=(\S+?\(\w+足\).*?首[\d.]+)", x[k + "_首理由"][i])] if g}
        if len(got) != 1: bad.append(i)
    return bad, int(m.sum())
def c_d70_type(x):
    bad = [i for i, t in x["首_型"].items() if x["首"][i] != OK or f"場面の型={t}(" not in x["K38_首理由"][i]]; return bad, len(x["首_型"])

def c_k31_over(x):
    o = x["K31_超え"]; return list(o.index[o > 0.001]), len(o)
def b_k31_over(x):
    o = x["K31_超え"].copy(); o[o.index[o <= 0.001][0]] = 1.0; x["K31_超え"] = o
# ---------------- わざと間違える ----------------
def put(x, key, i, v):
    s = x[key].copy(); s[i] = v; x[key] = s
def first(x, m): return m.index[m][0]
def b_d03(x):
    o = x["D03_順"].copy(); o.iloc[0] = [9, 1]; x["D03_順"] = o
def b_d14c(x): put(x, "K14_抜けた幅", first(x, x["K14"] == NG), "")
def b_d14n(x): w = num(x["K14_抜けた幅"]); put(x, "K14", first(x, (w > 0) & (w < .2)), OK)
def b_d21(x): put(x, "K24_start_t", first(x, x["K24"] == OK), "")
def b_d21k(x): put(x, "K43_入り方", first(x, x["K43"] == OK), "break")
def b_d35(x): put(x, "K40_先からの距離_pips", first(x, x["K40"] == OK), "")
def b_d36(x): put(x, "K14_割った足", first(x, x["K14"] == NG), "")
def b_d39m(x): put(x, "K31_端", first(x, x["K31_端"] == OK), NG)
def b_d39w(x): put(x, "D39_始点_広げた", first(x, x["D39_端_今"] == "端"), "")
def b_d45(x): put(x, "K24_away_pips", first(x, x["K24"] == OK), "0.0")
def b_d48w(x): put(x, "D48_理由", first(x, (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_bar_t"] != x["K40_足の時刻"])), "")
def b_d48k(x): i = first(x, x["K41_K40"] == OK); put(x, "K41_K40", i, NG)
def b_d48s(x): put(x, "D48_理由", first(x, (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_bar_t"] != x["K40_足の時刻"])), "x。同じ帯。")
def b_d50a(x):
    i = first(x, x["K31"] == OK); put(x, "帯下", i, "0"); put(x, "帯上", i, "1"); x["帯に触れて返した"] = dict(x["帯に触れて返した"], **{i: False})
def b_d50b(x): i = first(x, x["K31"] != OK); put(x, "K29", i, OK)
def b_d61e(x): put(x, "K01", x["main"].index[0], "")
def b_d61o(x): x["K48"] = pd.Series(NG, index=x["main"].index)
def b_d61k(x): i = first(x, x["K56"] == OK); put(x, "K56", i, NG)
def b_d61m(x): i = x["main"].index[0]; put(x, "K01", i, "わざと")
def b_d64(x): x["K05"] = pd.Series(OK, index=x["main"].index)
def b_d64e(x):
    k = next(iter(x["D64"])); x["D64"] = dict(x["D64"]); x["D64"][k] = x["D64"][k]._replace(表="無い")
def b_d65(x): x["royal_count"] = "'xB' reenter 'e0' 両側 勢い"          # 6 つのうち「負けの分け」だけが無い文
def b_d70s(x): put(x, "K34_首理由", first(x, x["首"] == OK), "場面の型=二つの底(H9足) 首1.000")
def b_d70t(x): i = next(iter(x["首_型"])); put(x, "K38_首理由", i, "場面の型=でたらめ(")

CHECKS = [  # (不具合, 条件, 調べ方, 関数, 間違える関数, 満たさない時に足りない物)
 ("D03", "端の足から戻り高値を取る行は、1 分足で戻りが先・端が後", "step_fp3_d03 の行の端の足の中の 1 分足", c_d03, b_d03, "戻りを端の足より前から取り直す"),
 ("D14", "K14× の行に越えた幅の数字がある", "step_fa2_cols K14_抜けた幅pips", c_d14_col, b_d14c, "幅の列を埋める"),
 ("D14", "越えた幅で止めていない(0.2pips 未満で割った行も ×)", "同じ列と K14", c_d14_nostop, b_d14n, "止め方を戻す"),
 ("D21", "K24○ は確かめの足より後に戻りがあり、反転の足がある", "K24_start_t・K24_dec_t・K24_bar_t(三角は fp3)", c_d21, b_d21, "K24 を作り直す"),
 ("D21", "K43○ は線まで戻る形(retest)だけ", "step_dl2_detail K43_入り方", c_d21_k43, b_d21k, "K43_入り方が空の行を埋めるか K43 を付け直す"),
 ("D35", "K40○ の行に、帯からの距離(pips・ATR)がある", "step_fg_k40 先からの距離", c_d35, b_d35, "距離の列を埋める"),
 ("D36", "K14× の行に、割った足(絵の印の元)がある", "step_fa2_cols K14_割った足", c_d36, b_d36, "割った足を出す"),
 ("D39", "範囲の端で切れた行は全部「端」と出る(2 つの作りが同じ)", "K31_端 と step_fp2 D39_端_今", c_d39_mark, b_d39m, "端の印を直す"),
 ("D39", "端の行に、広げた始点が並んでいる", "step_fp2 D39_始点_広げた", c_d39_wide, b_d39w, "広げた始点の列"),
 ("D45", "K24○ の離れた幅が帯の幅より大きい", "K24_away_pips(線は 1pips、三角は帯の幅と比べる)", c_d45, b_d45, "離れていない ○ を直す"),
 ("D48", "K24○・K40○ で足が違う行は、理由の文がある", "step_fp2 D48_理由", c_d48_why, b_d48w, "三角の新しい K24 の行の理由の文(step_fp2 の作り直し)"),
 ("D48", "K41 が使った K40 の答えが今の K40 と同じ", "fd_cols K41_K40 / fp3 K40_side", c_d48_k41, b_d48k, "K41 を作り直す"),
 ("D48", "同じ帯で足が違う行は、選び方の違いが理由の文にある(設計者の決め: X3530 は今のまま)", "D48_理由 の「同じ帯」", c_d48_same, b_d48s, "理由の文"),
 ("D39", "始点と端の間に、端より先の値段が無い", "4 時間足の高値(安値)を始点から端の手前まで見る", c_k31_over, b_k31_over, "K31 の波の直し(BD の step_gb_k31)"),
 ("D50", "始点と端の間に、端より先の値段が無い", "同じ", c_k31_over, b_k31_over, "K31 の波の直し(BD の step_gb_k31)"),
 ("D50", "K31○ は、入る値段が帯の中か、帯に触れて返した", "step_fa_cols の帯と 15 分足 24 本", c_d50_31, b_d50a, "K31 を直す"),
 ("D50", "K29○ は K31 も ○(今の値段の近く)", "K29 と K31", c_d50_29, b_d50b, "K29 を直す"),
 ("D61", "45 項目に空の答えが無い", "45 項目の列", c_d61_empty, b_d61e, "空の行を埋める列"),
 ("D61", "K47・K48・K50 に ○ と × の両方がある", "45 項目の列", c_d61_one, b_d61o, "項目の作り直しか、片方しか出ない理由"),
 ("D61", "K56 が入る値段・損切り・利確の 2 倍と合う", "step_dw7_main の値段と K56", c_d61_k56, b_d61k, "K56 を入る値段で付け直す"),
 ("D61", "つないだ表の値が、直した列(材料)と同じ", "45 項目を材料と比べる", c_d61_mat, b_d61m, "つなぎ直し(三角の K24・K41 は step_fp3_tri)"),
 ("D64", "15 項目に ○ と × の両方がある(K13 は理由あり)", "45 項目の列", c_d64, b_d64, "片方だけの理由"),
 ("D64", "要求の要素ごとの列がある", "step_fp2_d64.csv", c_d64_el, b_d64e, "列を作る"),
 ("D65", "数えるプログラムに、降り方・入り直し・1 分足の位置・両側・勢い・負けの分けがある", "royal_count.py の本文(説明文を除く)", c_d65(D65_W), b_d65, "royal_count につなぐ(私は触らない)"),
 ("D70", "首の線の場面は K33・K34・K38・K39 が同じ型の点を見る", "step_fs_cols の理由の文の型と首", c_d70_same, b_d70s, "4 項目の型をそろえる"),
 ("D70", "首の線の場面の型が、場面の線の名前(…の首)と同じで、全部の首の行に当たっている", "場面の線の名前と K38_理由", c_d70_type, b_d70t, "首の行の漏れを足す"),
]

# ---------------- 絵の記録 ----------------
def looks():
    out = []
    for p in sorted(T.glob("LOOK*.csv")) + sorted((H.parent / "v7_reading").glob("LOOK*.csv")):
        try: t = pd.read_csv(p, dtype=str, keep_default_na=False, on_bad_lines="skip")
        except Exception: continue
        if t.shape[1] < 3: continue
        for r in t.values.tolist(): out.append((p.name, p.stat().st_mtime, Path(r[0]).name, r[1].strip().lower(), r[2]))
    return out
def sources(k):
    P = rd("step_ck_plan3.csv"); q = P[(P.項目 == k) & P.種類.isin(["答え", "二段", "照合"])]
    fs = [T / f"{n}{e}" for z in q.元の表 for n in z.split("+") for e in (".csv.gz", ".csv") if (T / f"{n}{e}").exists()]
    if k in ("K24", "K41"): fs.append(T / "step_fp3_tri.csv.gz")
    if k == "K31" and (T / "step_gb_k31.csv.gz").exists(): fs.append(T / "step_gb_k31.csv.gz")
    return max((f.stat().st_mtime for f in fs), default=0.0)
def seen(LK, k, since):
    """今の列の表より新しい LOOK の yes の行で、項目 k の ○ と × をそれぞれ見た絵。"""
    got = {OK: [], NG: []}
    for tab, m, pic, v, text in LK:
        if v != "yes" or m < since: continue
        for mark in (OK, NG):
            hit = (k in pic and mark in text) or re.search(rf"{k}(?!\d)[^。、;/K]{{0,14}}?{mark}", text) or re.search(rf"{k}(?!\d)[^。;K]{{0,10}}?[○×]→{mark}", text)
            if hit: got[mark].append(f"{tab}:{pic}")
    return got
PIC = {"D03": ["K14"], "D14": ["K14"], "D21": ["K24", "K43"], "D35": ["K40"], "D36": ["K14"], "D39": ["K31"], "D45": ["K24"], "D48": ["K24", "K40"], "D50": ["K31", "K29"], "D70": ["K38", "K33"]}
NEED_TEXT = {"D03": "固定の 12 枚(B 番号の古い場面)は今の表に無い。代わりに FX_01_v2(K14 ○2 ×2)を見て書く", "D14": "FX_01_v2 を見て書く(done_when は列だけ)",
             "D35": "絵を見て書く", "D36": "FX_01_v2(割った足の印・型なしの札「線」)を見て書く", "D39": "FX_02・03・04_v2(始点と帯)を見て書く", "D45": "FX_05(線の ○4)+FP_K24TRI_01(三角の ○2)で 6 例",
             "D48": "固定の 19 場面(B 番号)は今の表に無い。代わりの絵を見て書く", "D50": "FX_02(○4)・FX_03(○2 ×2)・FX_04_v2(×4)で K31 の ○6 ×6。K29 の ○ は 1 行だけ", "D70": "FX_06 で 2+2。3+3 には あと 2 場面"}
ASK = [("D03", "固定の 12 枚の代わり", "FY の最後の組の K14 の絵"), ("D35", "帯から遠い足の ○ の決め方", "今のまま ○。距離の列で比べる"),
       ("D39", "始点の範囲", "今の 250 本。広げた時の答えは比べる列(BD が足す)"), ("D48", "X3530(同じ帯で足が違う)", "足の違いの理由の文があるので今のまま")]
def run(mode):
    x = context(mode); heavy(x); rows = []; tried = 0
    for d, cond, how, f, brk, need in CHECKS:
        bad, n = f(x); y = dict(x); brk(y); bad2, _ = f(y)
        assert len(bad2) > 0 and set(bad2) != set(bad), ("試しが × にならない", d, cond); tried += 1
        rows.append((d, cond, "機械: " + how, OK if not bad else NG, f"{len(bad)}/{n}", " ".join(map(str, bad[:3])), "" if not bad else need))
    LK = looks()
    for d, ks in PIC.items():
        got = {OK: [], NG: []}
        for k in ks:
            g = seen(LK, k, sources(k))
            for m in got: got[m] += g[m]
        good = bool(got[OK] and (got[NG] or d == "D45"))          # D45 の done_when は ○ の例だけ
        ex = " / ".join(f"{m} " + " ".join(sorted(set(got[m]))[:2]) for m in got if got[m])
        rows.append((d, f"絵: {'・'.join(ks)} の ○ と × を yes と書いた行", "絵: LOOK の表(今の列の表より新しい行。文から番号と ○× を拾う=中身の判定ではない)", OK if good else NG,
                     f"○{len(set(got[OK]))} ×{len(set(got[NG]))}", ex, NEED_TEXT.get(d, "") if not good else "中身が done_when の通りかは私の絵の見直し"))
    for k in x["項目一覧"]:
        g = seen(LK, k, sources(k)); lack = [m for m in (OK, NG) if not g[m] and (x[k] == m).any()]; none = [m for m in (OK, NG) if not (x[k] == m).any()]
        rows.append(("D15", k, "絵: 項目ごとの固定の絵(今の列の表より新しい LOOK の yes)", OK if not lack else NG, f"○{len(set(g[OK]))} ×{len(set(g[NG]))}",
                     " ".join(f"{m} {g[m][-1]}" for m in g if g[m]), (f"{'・'.join(lack)} の絵" if lack else "") + (f" 列に {'・'.join(none)} が無い" if none else "")))
    for d, q, ans in ASK: rows.append((d, q, "決め(設計者): " + ans, "決め", "", "", ""))
    m = x["K24"] == OK; away = num(x["K24_away_pips"]); w = x["K24_帯幅"].reindex(x["main"].index); w = w.fillna(num(x["K24_帯pips"]))
    thin = m & (away <= 1.5 * w + 0.05)
    rows.append(("D45", "情報: 離れた幅が帯の幅の 1.5 倍以下の K24○(答えは変えない)", "K24_away_pips と帯の幅(1 倍より大きいのは決まり)", "情報", f"{int(thin.sum())}/{int(m.sum())}", " ".join(m.index[thin][:3]), f"帯の幅が出ない行 {int((m & w.isna()).sum())}"))
    rows.append(("D35", "帯からの距離が絵の文に出る", "絵: 絵を作ったコード(step_fg_k40.py の絵)の文", NG, "", "FG_K40_01/02 の文に距離が無い", "距離を題に書いた K40 の絵 1 枚(4 場面)。今回の 6 枚には入れていない"))
    X = pd.DataFrame(rows, columns=["不具合", "条件", "調べ方", "結果", "行の数", "例", "足りない物"]).sort_values("不具合", kind="stable")
    X.to_csv(T / "step_fx_defects.csv", index=False)
    print(mode, "機械の条件", len(CHECKS), "試しで×になった", tried)
    for r in X[X.不具合 != "D15"].itertuples():
        if r.結果 == "決め": continue
        print(r.不具合, r.結果, r.行の数, r.条件[:40], "|", str(r.例)[:60] if r.結果 == NG else "")
    q = X[(X.不具合 == "D15") & (X.結果 == NG)]; print("D15 足りない", len(q), "/45", " ".join(f"{r.条件}{r.足りない物.split(' の')[0]}" for r in q.itertuples()))

if __name__ == "__main__":
    run({"--plan": "plan", "--check": "check"}[sys.argv[1]])
