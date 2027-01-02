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
    x = {"mode": mode, "main": main, "主": main.組_合わせ == "主", "形": main.形, "項目一覧": items}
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
    x["D65表"] = d65_table(x)
    k47 = pd.concat([rd("step_dl2_detail.csv.gz"), rd("step_dw6_add4__step_dl2_detail.csv")], ignore_index=True).fillna(""); cols = [c for c in k47.columns if c.startswith("K47_") and c != "K47_再"]
    if not cols: raise SystemExit("K47 の記録の列が無い")
    x["K47_記録"] = k47.drop_duplicates("id").set_index("id").reindex(main.index[x["主"]]).fillna("")[cols]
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

# ---------------- D65: 決まり 1・4・14・25・30・34 の要素 → プログラム・列・行数・無い物 ----------------
def where(name, key):
    for n, line in enumerate((H / "code" / name).read_text(encoding="utf-8").splitlines(), 1):
        if key in line: return f"code/{name}:{n}"
    raise AssertionError(("探す文が無い", name, key))
def d65_table(x):
    main = x["main"][x["主"]]; L_ = main[main.形 == "e2"]; ids = main.id; filled = lambda s: int((s.fillna("") != "").sum())
    rc2 = rd("step_rc2_forms.csv.gz"); rc2 = rc2[rc2.id.isin(ids) & (rc2.入る値段 != "") & (rc2.損切り != "")]; n2 = rc2.形.value_counts().to_dict()
    s6h = rd("step_rc3_s6h.csv.gz"); b4 = rd("step_rc4_both.csv.gz"); bj = rd("step_bj_e2.csv.gz").drop_duplicates("id").set_index("id").reindex(L_.id).fillna("")
    same_t = int((bj.e2_t.str[:16].values == L_.入る時刻_utc.str[:16].values).sum()); ee = rd("step_ee_marks.csv.gz").drop_duplicates("id").set_index("id").reindex(ids)
    dd = pd.concat([pd.read_csv(f, comment="#", usecols=["id"], dtype=str) for f in sorted(T.glob("step_dd_all_after_*.csv.gz"))])
    N = len(main); later = f"本物の行は 0(数えた後に作る。入力の主 {N} 場面)"; R = []
    def add(no, el, at_, col, n, of, lack=""): R.append((no, el, at_, col, str(n), of, lack))
    add(1, "1a 主の損切り(直近の山谷の外)", where("step_ei.py", "def line_stops"), "step_dw7_main 損切り", filled(main.損切り), f"主 {N}")
    add(1, "1b 越えた目印の損切りを置き直す", where("step_ei.py", "def repair"), "step_dw7_main 直した理由", filled(main.直した理由), f"主 {N}(当たった行だけ)")
    add(1, "1c 別の損切り s5・s6b・s6h(比べる形)", where("step_rc_run.py", "def tables_now"), "step_rc2_forms・step_rc3_s6h 損切り", f"s5 {n2.get('s5', 0)}・s6b {n2.get('s6b', 0)}・s6h {filled(s6h[s6h.id.isin(ids)].損切り)}", f"主 {N}")
    add(1, "1d 直す前の損切り s6_old(比べる形)", where("step_rc_run.py", "def old_rows"), "step_dw7_main 損切り_前(実行の時に組む)", filled(main.損切り_前), f"主 {N}")
    add(4, "4a 主は損切りか利確まで持つ xA", where("royal_count.py", '"xA"'), "ROYAL1_TRADES(まだ無い)", 0, later)
    add(4, "4b 形で降りる xB・xC・xD", where("step_rc_forms.py", "SHAPES = "), "ROYAL1_COMPARE_legs(まだ無い)", 0, later)
    add(4, "4c 降りた後の入り直し hold・same", where("step_ed_engine.py", "def trade("), "同上(1 回だけ)", 0, later)
    add(4, "4d 勢いが無ければ降りる", where("step_dd_motion.py", "def motion"), "step_dd_all_after_* miss_since_new_high・push_pips ほか(入った後の記録)", len(dd), f"主の {int(ids.isin(set(dd.id)).sum())}/{N} 場面", "勢いの列で降りる形が無い(記録だけ)")
    add(4, "4e 得のうちに利確する", "無い", "無い(t7・t9 は入る前に置く利確の別の場所)", 0, "", "値動きを見て早く利確する形が無い")
    add(4, "4f 利確・損切りを値動きから確率で決める", "無い", "無い", 0, "", "形も列も無い")
    add(14, "14a 三角の両側の入る値段・損切り・利確", where("step_rc4_both.py", "def plan("), "step_rc4_both up_計画_*・down_計画_*", int(((b4.up_計画_線 != "") & (b4.down_計画_線 != "")).sum()), f"{len(b4)}(抜ける前の計画に使える {int((b4.抜ける前の計画として使える == OK).sum())}・両側 2 倍 {int((b4.両側の計画が2倍以上 == OK).sum())})")
    add(14, "14b 両側に仕掛けた時の結果を出す", "無い", "無い", 0, "", "両側の注文をたどる道具が無い(計画の記録だけ)")
    add(14, "14c 三角以外の 2 本の線", "無い", "無い(step_rc4_both は三角・ウェッジだけ)", 0, "", "平行・水平の両側が無い")
    add(25, "25a 20 本平均線の反対へ出たら降りる xC", where("step_ed_engine.py", "20本平均線との差"), "ROYAL1_COMPARE_legs(まだ無い)", 0, later)
    add(25, "25b 乗り直しを続ける", where("step_ed_engine.py", "def trade("), "入り直し 1 回まで", 0, later, "2 回目以後の乗り直しが無い")
    add(25, "25c 平均線で勢いが無い時を見分ける", "無い", "無い", 0, "", "平均線の勢いの列が無い")
    add(30, "30a 主の線の場面は 1 分足の底→山→押し→越えで入る", where("step_bj_e2.py", "def e2_find"), "step_dw7_main 形=e2 入る時刻", len(L_), f"主の線 {len(L_)}(step_bj_e2 と時刻が同じ {same_t})")
    add(30, "30b 別の入る位置 e0・e1(比べる形)", where("step_rc2_forms.py", '"e0"'), "step_rc2_forms 形=e0・e1", f"e0 {n2.get('e0', 0)}・e1 {n2.get('e1', 0)}", f"主 {N}")
    add(30, "30c 線から入る値段までの離れ", where("step_ee_marks.py", '"線からの離れ_ATR"'), "step_ee_marks 線からの離れ_ATR", filled(ee["線からの離れ_ATR"]), f"主 {N}")
    add(30, "30d 三角の主も 1 分足で位置を選ぶ", "無い", "無い(5 分足の確かめの次の 1 分足)", 0, f"主の三角 {N - len(L_)}", "三角に 1 分足の位置の選びが無い")
    add(34, "34a 負けの 4 つの分けの表", where("step_rv_tables.py", "BUNRUI = "), "BUNRUI_royal1(空欄を人が書く)", 0, later)
    add(34, "34b 入った後 5・15・30 分の進み方", where("step_rv_m1.py", "def measure"), "step_rv_m1 の出力(まだ無い)", 0, later)
    add(34, "34c 入る前の 1 分足の反応と勢い", where("step_bj_table.py", "o.update(j3="), "step_bj_e2 e2_j1〜e2_j6", filled(bj.e2_j3), f"主の線 {len(L_)}")
    add(34, "34d 入る前の反応・勢いを勝ちと負けで比べる", "無い", "無い(step_rv_m1 は入った後、royal_report は 45 項目の ○×)", 0, "", "e2_j* を勝ち負けで並べる道具が無い")
    t = pd.DataFrame(R, columns=["決まり", "要素", "プログラム", "列・形", "値のある行数", "元の行数", "無い物"]); t.to_csv(T / "step_fx_d65.csv", index=False); return t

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
    return [k for k in ("K47", "K48", "K50") if k != "K47" and not ((x[k] == OK).any() and (x[k] == NG).any())], 2
def c_d61_k47(x):
    r = x["K47_記録"]; return list(r.index[r.eq("").any(axis=1) | (x["K47"].reindex(r.index) != OK)]), len(r)
def b_d61k47(x):
    r = x["K47_記録"].copy(); r.iloc[0, 0] = ""; x["K47_記録"] = r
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
def c_d65(x):
    """所有者の決まり 1・4・14・25・30・34 の要素のうち、形か列が無い物。"""
    t = x["D65表"]; return list(t.要素[t.無い物 != ""]), len(t)
def c_d70_same(x):
    m = x["首"] == OK; bad = []
    for i in m.index[m]:
        got = {g[0] for k in ("K33", "K34", "K38", "K39") for g in [re.findall(r"場面の型=(\S+?\(\w+足\).*?首[\d.]+)", x[k + "_首理由"][i])] if g}
        if len(got) != 1: bad.append(i)
    return bad, int(m.sum())
def c_d70_type(x):
    bad = [i for i, t in x["首_型"].items() if x["首"][i] != OK or f"場面の型={t}(" not in x["K38_首理由"][i]]; return bad, len(x["首_型"])

def c_k31_over(x):
    o = x["K31_超え"]; return list(o.index[o > 0.03 + 1e-9]), len(o)          # 設計者の決め: 3 pips 以内のずれは残す(値は円)
def b_k31_over(x):
    o = x["K31_超え"].copy(); o[o.index[o <= 0.03][0]] = 1.0; x["K31_超え"] = o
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
def b_d61e(x): put(x, "K01", next(i for i in x["main"].index if i not in set(c_d61_empty(x)[0])), "")
def b_d61o(x): x["K48"] = pd.Series(NG, index=x["main"].index)
def b_d61k(x): i = first(x, x["K56"] == OK); put(x, "K56", i, NG)
def b_d61m(x): i = x["main"].index[0]; put(x, "K01", i, "わざと")
def b_d64(x): x["K05"] = pd.Series(OK, index=x["main"].index)
def b_d64e(x):
    k = next(iter(x["D64"])); x["D64"] = dict(x["D64"]); x["D64"][k] = x["D64"][k]._replace(表="無い")
def b_d65(x):
    t = x["D65表"].copy(); t.loc[t.index[t.無い物 == ""][0], "無い物"] = "わざと"; x["D65表"] = t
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
 ("D39", "始点と端の間に、端より 3 pips より先の値段が無い", "4 時間足の高値(安値)を始点から端の手前まで見る", c_k31_over, b_k31_over, "K31 の波の直し(BD の step_gb_k31)"),
 ("D50", "始点と端の間に、端より 3 pips より先の値段が無い", "同じ", c_k31_over, b_k31_over, "K31 の波の直し(BD の step_gb_k31)"),
 ("D50", "K31○ は、入る値段が帯の中か、帯に触れて返した", "step_fa_cols の帯と 15 分足 24 本", c_d50_31, b_d50a, "K31 を直す"),
 ("D50", "K29○ は K31 も ○(今の値段の近く)", "K29 と K31", c_d50_29, b_d50b, "K29 を直す"),
 ("D61", "45 項目に空の答えが無い", "45 項目の列", c_d61_empty, b_d61e, "空の行を埋める列"),
 ("D61", "K47 の 8 項目の記録がそろう(欠けた行 0)。K47 は 8 項目を記録する決まりなので、そろえば必ず ○。× は記録が欠けた時だけ=片方しか出ない理由", "K47 の記録の列", c_d61_k47, b_d61k47, "欠けた記録を埋める"),
 ("D61", "K48・K50 に ○ と × の両方がある(K47 は別の行)", "45 項目の列", c_d61_one, b_d61o, "項目の作り直しか、片方しか出ない理由"),
 ("D61", "K56 が入る値段・損切り・利確の 2 倍と合う", "step_dw7_main の値段と K56", c_d61_k56, b_d61k, "K56 を入る値段で付け直す"),
 ("D61", "つないだ表の値が、直した列(材料)と同じ", "45 項目を材料と比べる", c_d61_mat, b_d61m, "つなぎ直し(三角の K24・K41 は step_fp3_tri)"),
 ("D64", "15 項目に ○ と × の両方がある(K13 は理由あり)", "45 項目の列", c_d64, b_d64, "片方だけの理由"),
 ("D64", "要求の要素ごとの列がある", "step_fp2_d64.csv", c_d64_el, b_d64e, "列を作る"),
 ("D65", "決まり 1・4・14・25・30・34 の要素ごとに、形か列がある", "step_fx_d65.csv(数えた後に並べる道具と入る前の列)", c_d65, b_d65, "表の「無い物」の行"),
 ("D70", "首の線の場面は K33・K34・K38・K39 が同じ型の点を見る", "step_fs_cols の理由の文の型と首", c_d70_same, b_d70s, "4 項目の型をそろえる"),
 ("D70", "首の線の場面の型が、場面の線の名前(…の首)と同じで、全部の首の行に当たっている", "場面の線の名前と K38_理由", c_d70_type, b_d70t, "首の行の漏れを足す"),
]

# ---------------- 絵の記録(設計者が書いた表だけを読む。絵が描き替わっていない事は PIC_SEEN の指紋で見る) ----------------
def looks():
    PS = importlib.util.spec_from_file_location("ps", ROOT / "scripts/pic_seen.py"); P = importlib.util.module_from_spec(PS); PS.loader.exec_module(P)
    seen_ = P.load(); t = rd("DEFECT_LOOK_BY_DESIGNER.csv")
    t["今の絵"] = [(ROOT / r.picture).exists() and P.sha(ROOT / r.picture) in seen_.get(r.picture, ()) for r in t.itertuples()]
    return t
def scenes(text):
    m = re.match(r"\s*(\d+)\s*場面", text); return {f"{text}#{i}" for i in range(int(m[1]))} if m else set(text.split())
def tally(t):
    q = t[(t.match == "yes") & t.今の絵]
    return [len(set().union(set(), *({f"{r.picture}:{i}" for i in scenes(v)} for r, v in zip(q.itertuples(), q[c])))) for c in ("scenes_ok", "scenes_ng")]
# 要る ○・× の場面の数。D45・D50・D70 は done_when の数。ほかは done_when に数が無いので設計の仮(D03 は固定 12 枚の代わりに 2+2)
PIC = {"D03": (2, 2), "D14": (1, 1), "D21": (1, 1), "D35": (4, 0), "D36": (0, 1), "D39": (1, 1), "D45": (6, 0), "D48": (1, 1), "D50": (6, 6), "D70": (3, 3)}
ASK = [("D03", "固定の 12 枚の代わり", "FY の最後の組の K14 の絵"), ("D35", "帯から遠い足の ○ の決め方", "今のまま ○。距離の列で比べる"),
       ("D39", "始点の範囲", "今の 250 本。広げた時の答えは比べる列(BD が足す)"), ("D48", "X3530(同じ帯で足が違う)", "足の違いの理由の文があるので今のまま")]
def run(mode):
    x = context(mode); heavy(x); rows = []; tried = 0
    for d, cond, how, f, brk, need in CHECKS:
        bad, n = f(x); y = dict(x); brk(y); bad2, _ = f(y)
        assert len(bad2) > 0 and set(bad2) != set(bad), ("試しが × にならない", d, cond); tried += 1
        rows.append((d, cond, "機械: " + how, OK if not bad else NG, f"{len(bad)}/{n}", " ".join(map(str, bad[:3])), "" if not bad else need))
    LK = looks()
    for d, (no, nn) in PIC.items():
        q = LK[LK.defect == d]; o, g = tally(q); good = o >= no and g >= nn
        notes = [f"{Path(r.picture).name}={r.match}" for r in q.itertuples() if r.match != "yes"] + [f"{Path(r.picture).name}=見た後に描き替え/未読" for r in q[~q.今の絵].itertuples()]
        rows.append((d, f"絵: 設計者が yes と書いた ○ {no}・× {nn} 場面以上", "DEFECT_LOOK_BY_DESIGNER.csv と PIC_SEEN の指紋", OK if good else NG, f"○{o}/{no} ×{g}/{nn}", " ".join(notes), "" if good else "この数の絵の行"))
    N, info = L("fxd15", "step_fx_d15.py").run(x)          # D15 は全部の LOOK の表から(指紋・見た時の答え = 今の答え)
    for r in N.to_dict("records"):
        rows.append(("D15", r["項目"], "絵: step_fx_d15(LOOK の表の全部)", OK if not r["足りない計"] else NG, f"○{r['見た○']} ×{r['見た×']}", "",
                     f"○ {r['足りない○']}・× {r['足りない×']} 足りない" if r["足りない計"] else ""))
    print("見直し: 場面", info["見直しの場面"], "絵", info["見直しの絵"], f"(tables/step_fx_recheck_{mode}.csv) 見た時の答えが分からない", info["見た時の答えが分からない場面"])
    rc = rd(f"step_fx_recheck_{mode}.csv")
    for r in rc.itertuples(): print("  見直しが要る絵", r.id, r.項目, Path(r.絵).name, r.見た時の答え, "→", r.今の答え) if r.Index < 20 else None
    rows.append(("D15", "見た絵の答えが、今の表と同じ", "step_fx_recheck", OK if not len(rc) else NG, f"{len(rc)}", " ".join(f"{r.id}:{r.項目}:{Path(r.絵).name}" for r in rc.head(3).itertuples()), "" if not len(rc) else "見直しが要る絵(全部は step_fx_recheck の表)"))
    for d, q, ans in ASK: rows.append((d, q, "決め(設計者): " + ans, "決め", "", "", ""))
    m = x["K24"] == OK; away = num(x["K24_away_pips"]); w = x["K24_帯幅"].reindex(x["main"].index); w = w.fillna(num(x["K24_帯pips"]))
    thin = m & (away <= 1.5 * w + 0.05)
    rows.append(("D45", "情報: 離れた幅が帯の幅の 1.5 倍以下の K24○(答えは変えない)", "K24_away_pips と帯の幅(1 倍より大きいのは決まり)", "情報", f"{int(thin.sum())}/{int(m.sum())}", " ".join(m.index[thin][:3]), f"帯の幅が出ない行 {int((m & w.isna()).sum())}"))
    o = x["K31_超え"]; tiny = o[(o > 0.001) & (o <= 0.03 + 1e-9)]
    rows.append(("D39", "情報: 端より 3 pips 以内だけ先の値段がある行(決めとして残す)", "同じ", "情報", str(len(tiny)), " ".join(tiny.index), ""))
    X = pd.DataFrame(rows, columns=["不具合", "条件", "調べ方", "結果", "行の数", "例", "足りない物"]).sort_values("不具合", kind="stable")
    X.to_csv(T / "step_fx_defects.csv", index=False)
    print(mode, "機械の条件", len(CHECKS), "試しで×になった", tried)
    for r in X[X.不具合 != "D15"].itertuples():
        if r.結果 == "決め": continue
        print(r.不具合, r.結果, r.行の数, r.条件[:40], "|", str(r.例)[:60] if r.結果 == NG else "")
    q = X[(X.不具合 == "D15") & (X.結果 == NG) & X.条件.str.match("K")]; print("D15 足りない", len(q), "/45", " ".join(f"{r.条件}({r.足りない物})" for r in q.itertuples()))

if __name__ == "__main__":
    run({"--plan": "plan", "--check": "check"}[sys.argv[1]])
