"""実験。観測専用 / READY通知不可 / 売買未使用。手順CK: 45項目を「入る時刻」までに閉じた足と、行の入る値段・損切り・利確で付け直す。
元の手順の関数をそのまま呼ぶ(式は変えない)。行は減らさない。止める条件は足さない。勝ち負け・合計は計算しない。
python -B step_ck_build.py all DIR 並列数 → step_ck_merge.py DIR → step_ck_check.py DIR
表が変わった時(CK_ROWS=…): all をもう一度(入る時刻が変わった行・新しい行だけ走る)→ price(値段・損切り・利確が変わった行だけ走る)。"""
import gzip
import os
import importlib.util
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"

# ---- 入力の表(ここ1か所)。係が直している表は、ここを差し替えて1回で作り直す ----
IN_ROWS = os.environ.get("CK_ROWS", "step_cy_trades.csv.gz")   # 数える表。新しい表(step_cv_trades)は CK_ROWS=… で差し替える
IN_LINE = "step_bm3_items.csv.gz"          # 線の行の今の答え(場面の時刻)
IN_TRI = "step_bm3_items_tri.csv.gz"
# 後で差し替える列: 項目 -> (tables/ の表, 列)。空なら今の関数の答え。K47〜K50・K29・K30 の式の前に当たる。
# CG(K23・K33・K38)、CC(K24)。その表が「場面の時刻」の物なら入れない(入る時刻で作った表だけ)。
OVERRIDE = {}
# K29・K30 の材料(式が読む列。名前は下の materials の m_)の差し替え: 材料 -> (tables/ の表, 列)。式の前に当たる。表に無い行は今の材料のまま。
OVERRIDE_MAT = {}
# まとめ(step_ck_merge.py)で最後に差し替える列: 項目 -> (tables/ の表, 新しい列)。入る時刻で作った他の手順の答え。K47〜K50 の式には入らない項目だけ。
OVERRIDE_MERGE = {"K02": ("step_cx2b_cols.csv.gz", "K02_fix"), "K03": ("step_cx2b_cols.csv.gz", "K03_fix"), "K25": ("step_cx2b_cols.csv.gz", "K25_fix")}


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N2 = _load("ckn2", "step_bn_items2.py")
N1, M, read, np, pd, I = N2.N1, N2.M, N2.read, N2.np, N2.pd, N2.I
BI, BH, F = N1.BI, N1.BH, N1.F
BF2, BF3, BF5, BD = N1.BF2, N1.BF3, N1.BF5, N1.BD
M3 = _load("ckm3", "step_bm3_build.py"); B2, TB = M3.B2, M3.TB
BI2 = _load("ckbi2", "step_bi2_table.py")
BI3 = _load("ckbi3", "step_bi3_table.py")
BT = _load("ckbt", "step_bt_k14.py")
K40 = _load("ckk40", "step_bs_k40.py")
BY = _load("ckby", "step_by_k09.py")
BX = _load("ckbx", "step_bx_check.py")
BU = _load("ckbu", "step_bu_neck.py")
K40.F = F                                   # 場面の線の一覧は同じ物を使う
IN3 = _load("ckin3", "step_bm3_inputs.py")
BB3 = _load("ckbb3", "step_bb3_table.py")
BB6 = _load("ckbb6", "step_bb6_table.py")
BBR = _load("ckbbr", "step_bb_royal_table.py")
BC5 = _load("ckbc5", "step_bc5_table.py")
K29M = _load("ckbm3k", "step_bm3_k29.py")
AU = N2.AU
OK, NG, UNK, NA, WAIT = "○", "×", "分からない", "対象外", "まだ"
ITEMS = ("K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K44 K45 "
         "K47 K48 K49 K50 K52 K53 K54 K56 K57 K59").split()
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def context():
    C = {}
    C["d"] = F.load(BI.CACHE); F.targets_all(); C["c"] = F.context.c
    C["src"] = dict(zip(F.both().id, F.both().src))
    ids = rd(IN_LINE).set_index("id"); C["old"] = ids
    C["it"] = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    C["rows"] = rd(IN_ROWS).set_index("id")
    C["news"] = N1.news()
    C["ev"] = BB3.N.load()
    C["BR"] = IN3.load()
    m = BX.R.minutes(); B = {tf: BX.R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
    C["B"] = B; C["dow"] = {tf: BX.dow_series(B[tf], BX.WING[tf]) for tf in BX.WING}
    C["yB"], C["yP"] = BY.load()[:2]
    C["der"] = rd("step_bm2_derived.csv.gz").set_index("id")
    C["own"] = {r.id: r for r in rd("step_bn3_own.csv.gz").itertuples(index=False)}
    C["ba3"] = pd.concat([rd(f"step_ba3_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    C["ba"] = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    C["t10"] = rd("step_ba5_t10.csv.gz").set_index("id")
    C["override"] = {k: rd(f).set_index("id")[col] for k, (f, col) in OVERRIDE.items()}
    C["override_mat"] = {k: rd(f).set_index("id")[col] for k, (f, col) in OVERRIDE_MAT.items()}
    C["swing"] = {r.id: r.swing_px for r in rd("step_cv_stops.csv.gz").itertuples()} if IN_ROWS.startswith(("step_cv", "step_cy")) else None
    return C


def keyed(pos):
    """F の場面の線の一覧は (時刻, 向き) で引く。入る時刻の鍵を一時的に足し、終わったら元に戻す。"""
    def deco(f):
        def w(*a, **k):
            C, i, T_s = a[0], a[1], a[pos]
            it = C["it"].loc[i]; tg = F.context.targets[C["src"][i]]; key = (T_s, it.side); prev = tg.get(key)
            tg[key] = tg[(it.time_utc, it.side)] if T_s != it.time_utc else prev
            try: return f(*a, **k)
            finally:
                if prev is None: del tg[key]
                else: tg[key] = prev
        return w
    return deco


@keyed(2)
def run_line(C, i, T_s, px, stop, tp, bp_row, d=None):
    """線の行 i を時刻 T_s で、値段 px・損切り stop・利確 tp で付け直す。-> (答え45, 控え)"""
    d = C["d"] if d is None else d
    it = C["it"].loc[i]; side = it.side; sg = 1 if side == "買い" else -1; src = C["src"][i]
    targets = F.context.targets[src]; g = targets[(T_s, side)]
    T = np.datetime64(T_s, "ns")
    A, errs = {}, []

    def add(tag, f):
        try: return f()
        except Exception as ex:
            errs.append(f"{tag}:{type(ex).__name__}:{ex}"[:160]); return None

    # ---- items45(元の関数)----
    r = M.one(d, T_s, side, g); old = M.flat([r]).iloc[0].to_dict()
    base = {k: str(old[k]) for k in M.ORDER}; why = {f"{k}_why": str(old[f"{k}_why"]) for k in M.ORDER}
    for k in ITEMS:
        if k in base: A[k] = base[k]
    tf = old["tf"]
    y = {**{k: str(v) for k, v in old.items()}, "id": i, "time_utc": T_s, "side": side, "tf": tf}
    # ---- K02・K05 ----
    q = N1.k02_k05(T, side, px, C["news"]); A["K02"], A["K05"] = q["K02_2y"], q["K05_2y"]
    # ---- K06(bf2 と、上げの後の急落 = step_br_check の式)----
    rep = M.ranked(d, T, g, sg, M.RANK)[0]
    b2 = BF2.derive(y, BF2.rep_brk(dict(time_utc=T_s, side=side, rep_line_id=rep.line_id), targets), d, C["c"]); y.update({k: str(v) for k, v in b2.items()})
    A["K06"] = b2["K06_now"]
    H1, H4, _m = C["BR"]; n = IN3.BR.n_at(H1, T); last = H1["end"][n - 1]; a = int(np.searchsorted(H1["end"], last - np.timedelta64(24, "h"), "right"))
    Aw = H4["w"][IN3.BR.n_at(H4, last - np.timedelta64(24, "h")) - 1]; hh, ll = H1["h"][a:n], H1["l"][a:n]
    df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll)
    fall, rise = float(df.max()), float(ri.max()); jf, jr = int(df.argmax()), int(ri.argmax())
    state = "なし" if max(fall, rise) < 3 * Aw else "急落" if fall >= rise else "急騰"
    i_f, i_r = int(hh[:jf + 1].argmax()), int(ll[:jr + 1].argmin())
    if state != "なし" and jf == i_f == i_r == jr: state = "急落" if H1["c"][a + jf] < H1["o"][a + jf] else "急騰"
    if sg > 0 and state == "急騰" and fall >= 3 * Aw and jf > jr: A["K06"] = NG
    # ---- K08・K01 ----
    bh = BH.bar_cols(d, T, sg); A["K08"] = bh["K08_strict_fs"]
    t = BH.text_cols(dict(id=i, K01_why=why["K01_why"], K05_2y=A["K05"], K06_now_state=b2["K06_now_state"])); k01a = t["K01_agree"]; A["K01"] = k01a
    # ---- K15・K17・K34(bf3・bf5)----
    e_, _w, _lt = M.row_line(d, T, rep, sg)
    b3 = add("bf3", lambda: BF3.derive(y, d, lambda: dict(e=e_)))
    A["K17"] = b2["K17_both"]
    if b3: A["K15"] = b3["K15_big"]; y.update({k: str(v) for k, v in b3.items()})
    b4 = add("bf4", lambda: N1.BF4.derive(y, d))
    if b4: y.update({k: str(v) for k, v in b4.items()})
    b5 = add("bf5", lambda: BF5.derive(y, d))
    if b5: A["K34"] = b5["K34_body05"]
    # ---- BI ----
    rec = dict(id=i, src=src, time_utc=T_s, side=side, tf=tf)
    s = BI.setup(d, dict(src=src, time_utc=T_s, side=side))
    x, xl, srep = s["x"], s["xl"], s["rep"]
    words = [BI.k13(d, T, f_)[0] for _k, f_ in BI.TF6]
    k13 = B2.convert("k13", "|".join(words))
    if k13 == UNK:
        st = [C["dow"][f_][BX.R.n_at(C["B"][f_], T) - 1] for f_ in BX.WING]
        k13 = OK if all(len(h) == 2 and len(l) == 2 for _v, h, l in st) else UNK
    A["K13"] = k13  # K13
    for k_, f_ in (("m5", "M5"), ("scene", s["tf"]), ("h4", "H4"), ("d", "D")):
        got = BI.pull_tf(d, T, f_, sg)
        rec[f"k14_{k_}_px"] = "" if got is None else str(round(got[0], 3)); rec[f"k14_{k_}_held"] = UNK if got is None else BI.yn(not got[1])
    A["K14"] = BT.row(d, rec)["k14_scene_held_fix"]
    A["K20"] = BI3.k20(d, T, s["tf"], sg, srep.type, g)["k20_no_loss_true"]
    A["K27"] = add("k27", lambda: _k27(d, s, srep, T_s)) or A["K27"]
    A["K42"] = BI.k42_since(xl, srep.time_utc)["k42_from_break_1atr"]
    A["K45"] = B2.convert("k45", BI.k45_cols(x)["k45_state_verdict"]); k45raw = BI.k45_cols(x)["k45_state_verdict"]
    k25a = BI.k25_all(x)["k25a_pattern"]; k25dir = BI.k25_all(x)["k25a_dir"]
    # ---- 型の線・首(bi2・bu・bm3 の部品)----
    q = read.pattern(d, T, s["tf"]); L = read.slants(d, T, s["tf"]); read.add_pattern_lines(d, T, s["tf"], L, q); Nk = read.necks(d, T, s["tf"])
    k22n = BI2.k22(d, T, s["tf"], L, Nk)["k22_slant_near_2"]
    der = C["der"].loc[i]; hit = der.tri_ids.split()
    A["K22"] = OK if srep.type == "1" or hit else k22n
    k38 = BI2.k38(d, T, s["tf"], q, L, k25a)
    ur = dict(id=i, time_utc=T_s, side=side, tf=s["tf"], k38_name_slope=k38["k38_name_slope"], k38_lines=k38["k38_lines"])
    name = add("flat", lambda: BU.flat_name(d, ur) if k38["k38_name_slope"] else "") or ""
    ur["k38_name_flat_height"] = name
    pat = add("line_pattern", lambda: IN3.line_pattern(d, ur, k38["k38_lines"], name) if name else IN3.breaks("", sg, None, None))
    k25x, pb, pb_text = pat if pat else (k25dir, NG, "型の線を作り直せない")
    A["K25"] = C["own"][hit[0]].K25_own if hit else k25x
    oldwhy = why["K33_why"]
    nk = add("neck", lambda: IN3.neck_clear(d, dict(ur, tf=s["tf"]))) if base["K33"] == OK else None
    # K33 = 三角と同じ組なら三角の行の答え、他は bd3 の k33_now、首がはっきりしなければ ×
    new7 = AU.A.read_all(d, T, sg)[0]; au = AU.read_all(d, T, sg)[0]; k8 = au["k36_v8"]
    pxB = ""; pat_ok = base["K33"] == OK or "型の抜け(M162)=○" in oldwhy
    if base["K33"] == OK: pxB = N2.re.search(r"首([\d.]+)", oldwhy)[1]
    elif pat_ok:
        B_ = I._axis_prices(dict(R=read.read_data(d, T), d=d, tf=tf, sg=sg))[1]; pxB = "" if B_ is None else f"{B_:.3f}"
    sv = lambda v: "" if v is None else str(v)
    h4 = BD.a_axis(d, T, sg, "H4")
    row = SimpleNamespace(id=i, src="線", time_utc=T_s, side=side, tf=tf, K31=base["K31"], k29_h="", k31_h=h4["h"], k29_pattern=OK if pat_ok else NG, k29_pxB=pxB, k36_v8=k8,
                          k36v7_lo=sv(new7["k36v7_lo"]), k36v7_hi=sv(new7["k36v7_hi"]), k36v7_tf=sv(new7["k36v7_tf"]), k36v7_brk_t=sv(new7["k36v7_brk_t"])[:16])
    w = SimpleNamespace(**{k: base[k] for k in ("K29", "K30", "K31", "K33", "K36")}, K30_why=why["K30_why"], K33_why=why["K33_why"])
    bdr = BD.row(d, row, w, None); bd3 = N2.BD3.one(d, SimpleNamespace(**bdr))
    A["K36"] = B2.convert("k36", bdr["K36"])
    k33 = C["own"][hit[0]].K33_own if hit else bd3["k33_now"]
    A["K33"] = NG if (not hit and k33 == OK and (nk is None or nk["clear"] != OK)) else k33
    # K38
    bin_ = BI.k38_cols(x)["k38_name"]
    if bin_.split("(")[0] in M3.NECK:
        u = add("neck_cols", lambda: BU.neck_cols(d, dict(ur, k38_name=bin_)))
        A["K38"] = M3.yn(u is not None and u["neck_is_extreme"] == OK and u["neck_head_out"] != NG)
    else: A["K38"] = M3.yn(M3.isline(name))
    # K31・K30
    bb = BI.k31_split(x, x["R"]["wave"]["H4"], "k31B"); ba_ = BI.k31_split(x, I.wave_a(x), "k31A")
    b31 = dict(k31B_depth=str(bb["k31B_depth"]), k31B_state=str(bb.get("k31B_state", "")))
    b2i = BI2.k31(d, T, sg, str(bb["k31B_depth"]))
    b31.update(k31C_depth=str(b2i.get("k31C_depth", "")), k31C_state=str(b2i.get("k31C_state", "")), k31C_start_px=str(b2i["k31C_start_px"]))
    k31 = BI3.k31(d, T, sg, b31)
    A["K31"] = k31["k31C_in_zone_fix"]
    # K30・K29 は材料を作ってから式(差し替えは式の前)
    mat = apply_mat(C, i, materials(C, i, T_s, d))
    A["K30"], A["K29"] = k30_of(mat), k29_of(mat)
    # ---- K40・K41 ----
    h = K40.one(d, dict(id=i, src=src, time_utc=T_s, side=side)); A["K40"] = h["K40_harami"]
    if h["K40_harami"] == OK: A["K41"] = OK if h["K40_harami_candle_name"] else NG
    else: A["K41"] = I.yn(bool(I._last5(dict(d=d, sg=sg, tf="M5", R=dict(T=T_s + ":00")))["names"]))
    # ---- K23 ----
    mv = SimpleNamespace(**{c: N2.pd.read_csv(N2.io.StringIO(N2.pd.DataFrame([{**{c: new7[c] for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t")}, "k36_v8": k8}]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0][c] for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t", "k36_v8")})
    rr = next(pd.DataFrame([dict(C["r23"][i], time_utc=T_s)]).itertuples(index=False))
    o23 = add("k23", lambda: BC5.one(d, rr, mv))
    if o23: A["K23"] = o23["bc5_K23_any4_1_k05"]
    # ---- K24・K43(bb)----
    R_, ev = C["ev"]; br = C["bbr"][i]; key = ev[(br.lk, br.side, br.brk_t)]
    b6 = add("bb6", lambda: BB6.columns(d, key, T_s, tf)[1])
    if b6: A["K24"] = b6["k24_reject3_wick05"]
    bbt = add("bb3", lambda: (BB3.N.columns(d, key, T_s, tf)[0], BB3.columns(d, key, T_s, tf)[0]))
    if bbt:
        ro, dp = bbt[0]["k43_returns_ok"], bbt[1]["k43_depth_ok_movepre_scene"]
        A["K43"] = NG if NG in (ro, dp) else OK if ro == OK and dp == OK else UNK
    A["K44"] = C["old"].at[i, "K44"]      # 指標を外しても同じ場面が出るか = 場面で決まる(付け直さない)
    # ---- 値段・損切り・利確を読む項目と K09・K47〜K50(後で行の値段が変わったら、ここだけ走らせ直せる)----
    price = price_stage(C, i, A, T_s, px, stop, tp, bp_row, d); A.update(price[0])
    WY = {k: why.get(f"{k}_why", "") for k in ITEMS}          # 元の45項目の関数の文(下で別の式に変えた項目は上書き)
    WY.update(
        K02=f"指標・要人の予定: 答え={A['K02']}", K06=f"24時間の下げ {fall / Aw:.2f}ATR・上げ {rise / Aw:.2f}ATR(4時間足ATR {100 * Aw:.1f}pips)。1時間足の急な向き={state}",
        K08=" / ".join(f"{j}{bh[f'k08_{k}_flow']}(形{bh[f'k08_{k}_shape']})" for j, k in (("週", "w"), ("日", "d"), ("4時間", "h4"), ("1時間", "h1"))),
        K13="6つの足の並び: " + "・".join(words), K14=f"場面の足の押し安値/戻り高値 {rec['k14_scene_px']}(崩れていない={rec['k14_scene_held']})",
        K15=why["K13_why"], K17=why["K17_why"], K34=str({k: v for k, v in (b5 or {}).items() if "mid" in k or "wick" in k}),
        K20=f"消えた線(k20)={A['K20']}", K22=f"斜めの線が5分足ATR×2以内={k22n}、場面の線の種類={srep.type}、三角と同じ組={bool(hit)}",
        K23="" if not o23 else str({k: v for k, v in o23.items() if "any4" in k and k.endswith("1_k05") or "lines_1_k05" in k}),
        K24="" if not b6 else str({k: v for k, v in b6.items() if k.startswith("k24_reject3_wick05")}),
        K25=f"型の名前={name or 'なし'}、入る向きの線の抜け={k25x}", K27=f"値幅の縮み・止まり・向き(step_bi k27)。抜けた足={str(srep.time_utc)[:16]}",
        K31=str({k: v for k, v in k31.items() if k.startswith("k31C")}) + f" 4時間の波の戻り={bb['k31B_depth']}", K33=f"{why['K33_why']} / 今の首との比べ={bd3['k33_now_why'] or '前の答えのまま'} / 首がはっきり={'' if nk is None else nk['clear']}",
        K36=f"役割が変わった帯 {row.k36v7_tf} {row.k36v7_lo}〜{row.k36v7_hi}(step_au k36_v8={k8})", K38=f"首の型={bin_}、線の型={name or 'なし'}",
        K40=str({k: v for k, v in h.items() if k.startswith("K40_harami_")}), K41=f"K40の足の名前={h.get('K40_harami_candle_name', '')}", K42=str(A["K42"]) + f"(抜けた足={str(srep.time_utc)[:16]}から)",
        K43="" if not bbt else f"戻って返した={bbt[0]['k43_returns_ok']}、深さ={bbt[1]['k43_depth_ok_movepre_scene']}", K44="場面で決まる(step_be_k44)",
        K52=f"損切り {stop} 利確 {tp}", K54=f"損切り {stop}")  # K52
    for k, v in (("K29", mat), ("K30", mat)):
        WY[k] = " ".join(f"{a}={b}" for a, b in v.items() if a != "m_k33_why_old")
    WY.update(price[1])
    C["last"] = (mat, WY)
    return A, errs


@keyed(2)
def materials(C, i, T_s, d=None):
    """K29・K30 の式が読む材料を、時刻 T_s までの足で作る。"""
    d = C["d"] if d is None else d
    it = C["it"].loc[i]; side = it.side; sg = 1 if side == "買い" else -1; g = F.context.targets[C["src"][i]][(T_s, side)]
    T = np.datetime64(T_s, "ns")
    old = M.flat([M.one(d, T_s, side, g)]).iloc[0].to_dict(); tf = old["tf"]
    base = {k: str(old[k]) for k in ("K29", "K30", "K31", "K33", "K36")}; oldwhy = str(old["K33_why"])
    s = BI.setup(d, dict(src=C["src"][i], time_utc=T_s, side=side)); x = s["x"]
    stf = s["tf"]
    q = read.pattern(d, T, stf); L = read.slants(d, T, stf); read.add_pattern_lines(d, T, stf, L, q)
    k38 = BI2.k38(d, T, stf, q, L, BI.k25_all(x)["k25a_pattern"])
    ur = dict(id=i, time_utc=T_s, side=side, tf=stf, k38_name_slope=k38["k38_name_slope"], k38_lines=k38["k38_lines"])
    try:
        name = BU.flat_name(d, ur) if k38["k38_name_slope"] else ""
        ur["k38_name_flat_height"] = name
        pb = (IN3.line_pattern(d, ur, k38["k38_lines"], name) if name else IN3.breaks("", sg, None, None))[1]
    except Exception: pb = NG
    nk = None
    if base["K33"] == OK:
        try: nk = IN3.neck_clear(d, ur)
        except Exception: nk = None
    bb = BI.k31_split(x, x["R"]["wave"]["H4"], "k31B")
    b2i = BI2.k31(d, T, sg, str(bb["k31B_depth"]))
    k31 = BI3.k31(d, T, sg, dict(k31B_depth=str(bb["k31B_depth"]), k31B_state=str(bb.get("k31B_state", "")), k31C_depth=str(b2i.get("k31C_depth", "")),
                                 k31C_state=str(b2i.get("k31C_state", "")), k31C_start_px=str(b2i["k31C_start_px"])))
    # bd の行と bd3(K29 の A・B・C)
    new7 = AU.A.read_all(d, T, sg)[0]; k8 = AU.read_all(d, T, sg)[0]["k36_v8"]
    pxB = ""; pat_ok = base["K33"] == OK or "型の抜け(M162)=○" in oldwhy
    if base["K33"] == OK: pxB = N2.re.search(r"首([\d.]+)", oldwhy)[1]
    elif pat_ok:
        B_ = I._axis_prices(dict(R=read.read_data(d, T), d=d, tf=tf, sg=sg))[1]; pxB = "" if B_ is None else f"{B_:.3f}"
    sv = lambda v: "" if v is None else str(v)
    row = SimpleNamespace(id=i, src="線", time_utc=T_s, side=side, tf=tf, K31=base["K31"], k29_h="", k31_h=BD.a_axis(d, T, sg, "H4")["h"], k29_pattern=OK if pat_ok else NG,
                          k29_pxB=pxB, k36_v8=k8, k36v7_lo=sv(new7["k36v7_lo"]), k36v7_hi=sv(new7["k36v7_hi"]), k36v7_tf=sv(new7["k36v7_tf"]), k36v7_brk_t=sv(new7["k36v7_brk_t"])[:16])
    w = SimpleNamespace(**base, K30_why=str(old["K30_why"]), K33_why=oldwhy)
    bdr = BD.row(d, row, w, None); bd3 = N2.BD3.one(d, SimpleNamespace(**bdr))
    now = BD.now_px(d, T); a1 = BD.atr(d, "H1", T); lo = hi = ""
    if b2i["k31C_start_px"] != "" and b2i["k31C_end_px"] != "":
        s_, e_ = float(b2i["k31C_start_px"]), float(b2i["k31C_end_px"]); lo, hi = sorted((e_ + .5 * (s_ - e_), e_ + .618 * (s_ - e_)))
    e2, _ = K29M.BM.pattern_line(d, T, sg, tf)
    line_ok = not (e2 is None or sg * (now - e2["now_px"]) < 0 or 100 * abs(now - e2["now_px"]) > a1)
    return dict(m_k33_why_old=oldwhy, m_neck_clear="" if nk is None else nk["clear"], m_pb=pb, m_k30B_n=str(BI.k30_counts(x)["k30B_n"]),
                m_reach50_B=bb["k31B_reach50"], m_reach50_C=k31["k31C_reach50_fix"], m_A=b2i.get("k31C_in_zone", NA), m_band_lo=str(lo), m_band_hi=str(hi),
                m_now=str(now), m_atr_h1=str(a1), m_who=str(bdr["who_h4_h1"]), m_k30_now=str(bd3["k30_now_h4"]), m_line_ok=OK if line_ok else NG)


def apply_mat(C, i, m):
    m = dict(m)
    for k, ser in C["override_mat"].items():
        assert k in m, k
        if i in ser.index: m[k] = ser[i]
    return m


def k30_of(m):
    """step_bm3_build.k30_new の式。"""
    nk = dict(clear=m["m_neck_clear"]) if m["m_neck_clear"] else None
    _bc, c30 = M3.k30_new(m["m_k30B_n"], m["m_reach50_B"], m["m_k33_why_old"], nk, m["m_pb"], m["m_reach50_C"])
    return M3.yn(c30 >= 2)


def k29_of(m):
    """step_bz_check の K29_fix と step_bm3_k29 の首の決まり。"""
    now, a1 = float(m["m_now"]), float(m["m_atr_h1"]); who = set(m["m_who"]) - {"B"}; cn = int("C" in who); bn = int(m["m_k30_now"]) - int("A" in who) - cn
    anear = m["m_A"] == OK and m["m_band_lo"] != "" and 100 * max(float(m["m_band_lo"]) - now, now - float(m["m_band_hi"]), 0) <= a1 + 1e-9
    if not (anear and bn == 1 and cn == 1): return NG
    if m["m_neck_clear"] == NG and m["m_line_ok"] != OK: return NG
    return OK


PRICE_ITEMS = ("K05", "K09", "K10", "K47", "K48", "K49", "K50", "K52", "K53", "K54", "K56", "K57")


@keyed(3)
def price_stage(C, i, A_time, T_s, px, stop, tp, bp_row, d=None):
    """A_time = 時刻だけで決まる項目の答え。-> PRICE_ITEMS の答え。"""
    d = C["d"] if d is None else d
    it = C["it"].loc[i]; side = it.side; sg = 1 if side == "買い" else -1; src = C["src"][i]
    targets = F.context.targets[src]; g = targets[(T_s, side)]
    T = np.datetime64(T_s, "ns"); A = {k: A_time[k] for k in ITEMS if k in A_time}
    old = M.flat([M.one(d, T_s, side, g)]).iloc[0].to_dict()
    base = {k: str(old[k]) for k in M.ORDER}; why = {f"{k}_why": str(old[f"{k}_why"]) for k in M.ORDER}; tf = old["tf"]
    y = {**{k: str(v) for k, v in old.items()}, "id": i, "time_utc": T_s, "side": side, "tf": tf}
    q5 = N1.k02_k05(T, side, px, C["news"]); A["K05"] = q5["K05_2y"]
    rep = M.ranked(d, T, g, sg, M.RANK)[0]
    b2 = BF2.derive(y, BF2.rep_brk(dict(time_utc=T_s, side=side, rep_line_id=rep.line_id), targets), d, C["c"])
    k01a = BH.text_cols(dict(id=i, K01_why=why["K01_why"], K05_2y=A["K05"], K06_now_state=b2["K06_now_state"]))["K01_agree"]
    s = BI.setup(d, dict(src=src, time_utc=T_s, side=side)); x = s["x"]; stf = s["tf"]
    k45raw = BI.k45_cols(x)["k45_state_verdict"]
    q = read.pattern(d, T, stf); L = read.slants(d, T, stf); read.add_pattern_lines(d, T, stf, L, q)
    k38 = BI2.k38(d, T, stf, q, L, BI.k25_all(x)["k25a_pattern"])
    ur = dict(id=i, time_utc=T_s, side=side, tf=stf, k38_name_slope=k38["k38_name_slope"], k38_lines=k38["k38_lines"])
    try:
        name = BU.flat_name(d, ur) if k38["k38_name_slope"] else ""
        ur["k38_name_flat_height"] = name
        _k25, pb, pb_text = IN3.line_pattern(d, ur, k38["k38_lines"], name) if name else IN3.breaks("", sg, None, None)
    except Exception: pb, pb_text = NG, "型の線を作り直せない"
    # K10・K52〜K57
    xx = SimpleNamespace(id=i, time_utc=T_s, side=side, tf=tf, rep_line_id=rep.line_id)
    mm = N2.money(d, C["c"], xx, {(T_s, side, rep.line_id): g[g.line_id == rep.line_id]}, px, stop, tp)
    for k in ("K10", "K53", "K54", "K56", "K57"): A[k] = mm[k]  # K54
    A["K52"] = OK if stop is not None and tp is not None else "置けない"  # K52
    ba3 = C["ba3"].loc[i]
    sw = C["swing"].get(i) if C.get("swing") else (ba3.s6_swing_px if ba3.s6_ok == "置ける" else "")
    if rep.type == "2" and stop is not None and sw:
        A["K53"] = M3.yn(sg * (float(sw) - stop) > 1e-9)
        mm["K53_why"] = f"二つの山・底の首で入る形: 直近の5分足の山谷 {float(sw):.3f} の外に損切り {stop:.3f} があるか"
    for k, ser in C["override"].items():
        if i in ser.index: A[k] = ser[i]
    # K09・K47〜K50
    F_ = N2.facts_of(d, T_s, sg, tf)
    w09 = _k09(C, {i: F_["facts"]}, dict(id=i, time_utc=T_s, side=side, K31=NG if A["K31"] == NA else A["K31"]))
    A["K09"] = w09["K09"]
    tab = {k: base.get(k, "") for k in TB.OTHER}; tab.update({k: why[k] for k in ("K42_why", "K43_why")}); tab["id"] = i
    for k in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53"):
        v = A[k]
        if k in ("K31", "K36") and v == NA: v = NG
        if v != "": tab[k] = v
    tab["K31_why"] = why["K31_why"] if tab["K31"] == base["K31"] else "(別の表の答え)"
    tab["K33_why"] = M3.with_pb(why["K33_why"], pb, pb_text); tab["K53_why"] = "損切り s6"
    risk = B2.risk(i, A["K53"], A["K56"], {i: bp_row} if bp_row else {})
    fx = {i: dict(F_, pattern_break=pb, facts=dict(B2.patched(F_["facts"], k01a, k45raw), risk=risk[:2], k09w=w09))}
    R = M3.recompute(pd.DataFrame([tab]), fx).iloc[0]
    for k in ("K47", "K48", "K49", "K50"): A[k] = R[k]
    why_new = dict(K05=str(q5.get("K05_announced", "")) + f"(値段 {px})", K09=f"届いた線: " + ("、".join(f"{n} {v:.3f}" for n, v in w09["lines"]) or "無し"),
                   K10=mm["K10_why"], K53=mm["K53_why"], K54=mm["K54_why"], K56=mm.get("K56_why", ""), K57=mm["K57_why"], K52=f"損切り {stop} 利確 {tp}",
                   **{k: f"{R.get(k + '_why', '')} / {risk[1]}" for k in ("K47", "K48", "K49", "K50")})
    return {k: A[k] for k in PRICE_ITEMS}, why_new


def _k27(d, s, srep, T_s):
    o = BI.k27_cols(d, s, srep.time_utc); o["k27_dir_bhrow"] = ""
    for N in (10,):
        n = sum(v == OK for v in (o[f"k27_squeeze_{N}"], o["k27_stops_other"], o["k27_dir_brk"]))
    return OK if n == 3 else NG


def _k09(C, FT, r):
    B, P = C["yB"], C["yP"]
    f = {r["id"]: {k: FT[r["id"]].get(k) for k in ("sg", "extreme", "extreme_t", "close", "atr4", "h4_lines", "d_lines", "dwave")}}
    c = BY.context(B, P, f, r); wide = set("acdef") | {"b"}
    v, got = BY.answer(c, wide)
    return dict(K09=v, lines=[(g[0], g[1]) for g in got if g[1] is not None])


def prepare(C):
    r23 = {}
    for name in BC5.B.NAMES:
        A_, _V = BC5.B.rows_of(name)
        for r in A_.to_dict("records"): r23[r["id"]] = r
    C["r23"] = r23
    R_, _ev = C["ev"]; C["bbr"] = {r.id: r for r in R_.itertuples(index=False)}


def sig(row):
    """price の答えを決める入力。part・mat は先頭(入る時刻)だけ。これが変わった行だけ走らせ直す。"""
    return (row["入る時刻_utc"][:16], row["入る値段"], row["損切り"], row["利確"])


def load_done(folder, mode):
    out = {}
    for p in sorted(Path(folder).glob(f"{mode}_*.pkl"), key=lambda p: p.stat().st_mtime): out.update(pickle.loads(p.read_bytes()))
    return out


def num(v):
    return float(v) if v not in ("", None) else None


def all_row(C, i):
    A, errs = one_row(C, i, True); mat, WY = C["last"]; A["_sig"] = sig(C["rows"].loc[i])
    return A, errs, mat, WY


def price_row(C, i, done):
    row = C["rows"].loc[i]
    return price_stage(C, i, done[i][0], row["入る時刻_utc"][:16], float(row["入る値段"]), num(row["損切り"]), num(row["利確"]), row.to_dict() if row["倍率"] else None)


def one_row(C, i, entry_time=True, d=None):
    """数える表の線の行1つ。entry_time=False は場面の時刻・元の値段(s6・t10)で、今の表を作り直せるかの確かめ。"""
    row = C["rows"].loc[i]; it = C["it"].loc[i]
    if entry_time:
        T_s, px, stop, tp = row["入る時刻_utc"][:16], float(row["入る値段"]), num(row["損切り"]), num(row["利確"])
        bp = row.to_dict() if row["倍率"] else None      # K47 の損切りの位置は行の値段(数える表)で読む
    else:
        T_s = it.time_utc; px = float(C["ba"].loc[i].entry); q = C["ba3"].loc[i]
        stop = float(q.s6_px) if q.s6_ok == "置ける" else None; tp = num(C["t10"].loc[i].t10_px); bp = B2.bp_main().get(i)
    return run_line(C, i, T_s, px, stop, tp, bp, d)


if __name__ == "__main__":
    mode, folder = sys.argv[1], Path(sys.argv[2]); folder.mkdir(parents=True, exist_ok=True)
    C = context(); prepare(C)
    lines = [i for i, f in zip(C["rows"].index, C["rows"]["形"]) if f != "c"]
    if mode in ("all", "repro", "price"):
        import multiprocessing as mp, traceback
        nproc = int(sys.argv[3])
        ids = lines if mode in ("all", "price") else [lines[int((j + .5) * len(lines) / 60)] for j in range(60)]
        if len(sys.argv) > 4: ids = ids[:int(sys.argv[4])]

        need = lambda i: sig(C["rows"].loc[i]) if mode == "price" else sig(C["rows"].loc[i])[:1] if mode == "all" else None
        part = load_done(folder, "all") if mode == "price" else None
        have = load_done(folder, mode); SIG = load_done(folder, f"sig{mode}")
        ids = [i for i in ids if not (i in have and SIG.get(i) == need(i))]
        if mode == "price": ids = [i for i in ids if part[i][0].get("_sig") != need(i)]      # 値段・損切り・利確が変わった行だけ
        print("走らせる行", len(ids), "済み", len(have), flush=True)
        run_id = int(time.time())

        def work(k):
            done, sigs = {}, {}; t0 = time.time()

            def save():
                (folder / f"{mode}_{run_id}_{k}.pkl").write_bytes(pickle.dumps(done)); (folder / f"sig{mode}_{run_id}_{k}.pkl").write_bytes(pickle.dumps(sigs))
            for i in ids[k::nproc]:
                try:
                    done[i] = all_row(C, i) if mode == "all" else price_row(C, i, part) if mode == "price" else one_row(C, i, entry_time=False)
                    sigs[i] = need(i)
                except Exception: done[i] = ({}, ["ALL:" + traceback.format_exc()[-700:]])
                if len(done) % 20 == 0: save(); print(k, len(done), f"{time.time() - t0:.0f}秒", flush=True)
            save(); print("終わり", k, len(done), f"{time.time() - t0:.0f}秒", flush=True)
        P = [mp.get_context("fork").Process(target=work, args=(k,)) for k in range(nproc)]
        for x in P: x.start()
        for x in P: x.join()
