"""実験。観測専用 / READY通知不可 / 売買未使用。手順CV: 損切り s6 を「入る時刻まで」の5分足の山谷で作り直し(PREREG_ROYAL1.md 追記10。D67)、数える表を作り直す。
勝ち負けは計算しない・書き出さない。入った後の足は読まない(held_main だけは前の決まりの step_bn_events.holding で「前の分が終わっているか」を見る)。
python -B step_cv_build.py stops / cut / table"""
import copy
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


J = _load("cvbj", "step_bj_table.py")
A3, A, read, np, pd, TAB = J.A3, J.A, J.A.read, J.np, J.pd, J.TAB
gate = _load("cvbn", "step_bn_events.py")
G_ = gate.gate
ENTER = ("入る", "e0 の前にそろっていた")
Path(A.CACHE).mkdir(parents=True, exist_ok=True)        # 足の控え(c.pkl)は無ければ data/ から作り直される
PIP, EPS, OK, NG = .01, 1e-9, "○", "×"
NS = lambda v: np.datetime64(v, "ns")


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def put(df, f, what):
    b = (f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CV: {what}勝ち負けは計算していない。作り方 code/step_cv_build.py。\n" + df.to_csv(index=False)).encode()
    (TAB / f).write_bytes(gzip.compress(b, mtime=0) if f.endswith(".gz") else b)


def scenes():
    """e2 で入る行すべて -> {id: (row x, G, B3)}"""
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); want = set(e2.index[e2.e2_status.isin(ENTER)])
    out = {}
    for name in A.NAMES:
        X, G, _b, _b2, B3 = J.rows_of(name)
        for x in X.itertuples(index=False):
            if x.id in want: out[x.id] = (x, G, B3)
    assert set(out) == want
    return e2, out


def stop_at(d, x, G, B3, T):
    """T までに決まった5分足の山谷(線の損切り側)で一番新しい物の1pip外。-> (損切り or None, 山谷の値段, 山谷の足の番号)"""
    s = J.scene(d, x, G, B3[x.id])
    q = A3.swing_stop(d, T, s["sg"], s["fn"], 2)
    if q is None: return s, None, None, None
    return s, round(q[1] - s["sg"] * PIP, 3), round(q[1], 3), q[0]


def stops():
    m1, c, d = A.load(); e2, S = scenes(); mt = m1.t.values.astype("datetime64[ns]")
    bo, ao = m1.BidOpen.values.astype(float), m1.AskOpen.values.astype(float)
    rows, bad_old = [], 0
    for i, (x, G, B3) in S.items():
        Te = NS(e2.e2_t[i]); E = float(e2.e2_px[i])
        s, px, sw, p = stop_at(d, x, G, B3, Te)
        q0 = A3.swing_stop(d, s["T"], s["sg"], s["fn"], 2)                      # 前の形(場面の時刻まで)が表の値になるか
        old = None if q0 is None else round(q0[1] - s["sg"] * PIP, 3)
        bad_old += old != s["stop"]
        sg = s["sg"]
        ok = px is not None and sg * (E - px) > EPS
        why = "" if ok else ("線より損切り側の山谷が無い" if px is None else "入る値段の反対側")
        k = int(np.searchsorted(mt, Te, "left")); assert mt[k] == Te
        atopen = ok and sg * ((bo if sg > 0 else ao)[k] - px) <= EPS
        rows.append(dict(id=i, e2_t=e2.e2_t[i], stop_s6_old="" if s["stop"] is None else s["stop"], stop_s6="" if not ok else px,
                         stop_none=why, swing_px="" if not ok else sw, swing_t="" if not ok else str(d.end["M5"][p])[:16], stop_at_open=OK if atopen else NG))
    R = pd.DataFrame(rows)
    put(R, "step_cv_stops.csv.gz", "e2 で入る行すべての損切り(前=stop_s6_old、新=stop_s6)。")
    print("行", len(R), "前の形が表の値と違う", bad_old, "置けない", R.stop_none.value_counts().to_dict())


def cut_d(d, T):
    arr, end = {}, {}
    for tf in d.end:
        n = int(np.searchsorted(d.end[tf], T, "right")); end[tf] = d.end[tf][:n]; arr[tf] = tuple(v[:n] for v in d.arr[tf])
    atr = {tf: v[:max(len(end[tf]) - d.off.get(tf, 0), 0)] for tf, v in d.X["atr"].items()}
    out = type(d)(arr, end, atr); out.off = dict(d.off)
    return out


def cut():
    m1, c, d = A.load(); e2, S = scenes(); R = rd("step_cv_stops.csv.gz").set_index("id")
    ids = sorted(S); bad = []
    for j in range(200):
        i = ids[int((j + .5) * len(ids) / 200)]; x, G, B3 = S[i]; Te = NS(e2.e2_t[i])
        dc = cut_d(d, Te); assert dc.end["M5"][-1] <= Te and dc.end["H1"][-1] <= Te
        s, px, sw, p = stop_at(dc, x, G, B3, Te)
        ok = px is not None and s["sg"] * (float(e2.e2_px[i]) - px) > EPS
        got = "" if not ok else px; want = "" if R.stop_s6[i] == "" else float(R.stop_s6[i])
        if got != want: bad.append((i, got, want))
    print("後の足を切って作り直し 200 行で違い", len(bad), bad[:8])


# ---------------- 数える表 ----------------
def tri_check(d):
    """三角の候補(終値で抜けた397)の損切りを入る時刻まで・同じ値も山谷で作り直して step_bl_tri と比べる。-> 違う数, 行数"""
    y = rd("step_bl_tri.csv.gz"); y = y[(y.id == y.c_break_key_first) & (y.c_status == "抜けた")]; bad = []
    e5 = d.end["M5"]
    for q in y.itertuples(index=False):
        sg = 1 if q.c_side == "上" else -1; k = "upper" if sg > 0 else "lower"; end = d.end[q.tf]
        ia, ib = (int(np.searchsorted(end, NS(getattr(q, f"{k}_{x}_t")), "left")) for x in "ab")
        va, vb = float(getattr(q, f"{k}_a_px")), float(getattr(q, f"{k}_b_px"))
        fn = lambda j: va + (vb - va) / (ib - ia) * (int(np.searchsorted(end, e5[j], "left")) - ia)
        s = A3.swing_stop(d, NS(q.c_entry_t), sg, fn, 2)
        got = "" if s is None else round(s[1] - sg * PIP, 3); want = "" if q.c_stop_px == "" else float(q.c_stop_px)
        if got != want: bad.append((q.id, got, want))
    return bad, len(y)


def k53_rule(a, sg, stop):
    """step_bm_build の K53_s6 と同じ式(rep_type 2 は step_bm3_build の上書き=置けたら○)。a = step_ba の行。"""
    line = float(a.line_now); a5 = float(a.atr_m5_pips) / 100; out_line = sg * (line - stop)
    if a.rep_type == "1": k = out_line >= .5 * a5 - 6e-4
    elif a.rep_type == "4": k = out_line > 1e-6
    else: k = sg * (float(a.k53_right_px) - stop) > 1e-6
    return OK if k else NG


def ratio(sg, E, stop, tp):
    risk = round(100 * sg * (E - stop), 1); gain = round(100 * sg * (tp - E), 1)
    return risk, gain, (gain / risk if risk > 0 else np.nan)


def table(t10_new=None):
    """t10_new(手順CY): 新しい利確の表(index=id, t10_px・t10_src)。渡した時は書き出さずに表を返す。"""
    CG = _load("cvcg", "step_cg_build.py"); B2, M3 = CG.B2, CG.M3
    BI = _load("cvin", "step_bm3_inputs.py"); CA = _load("cvca", "step_ca_build.py"); BW = _load("cvbw", "step_bw_rebuild.py")
    CP = _load("cvcp", "step_bp_cards.py"); CF = _load("cvcf", "step_cf_held.py"); CD = _load("cvcd", "step_cd_final.py")
    MT = _load("cvmt", "step_ct_materials.py")                       # 材料は repo の tables/(step_ct_mat_*)から読む
    IN = MT.load_pb(); CG.WK = MT.load_k09()
    N = CF.N
    m1, c, d = A.load(); mt = m1.t.values.astype("datetime64[ns]")
    D = CP.Data.__new__(CP.Data); D.d, D.m = d, CP.B.arrays(m1); t = D.m["t"]
    D.holes = [(t[k], t[k + 1], CP.open_hours(t[k], t[k + 1]) / 24) for k in np.flatnonzero(np.diff(t) >= np.timedelta64(24, "h")) if CP.open_hours(t[k], t[k + 1]) >= 24]
    bad, n = tri_check(d); print("三角の損切り 作り直して違う", len(bad), "/", n, bad[:5])

    old = rd("step_cd_trades.csv.gz"); ITEMS, COMP = CD.ITEMS, CD.COMPARE
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id"); t10 = rd("step_ba5_t10.csv.gz").set_index("id")
    S = rd("step_cv_stops.csv.gz").set_index("id"); ev = rd("step_bn_events.csv.gz").set_index("id")
    PER = ("halfyear", "2y_extra")
    ba = pd.concat([M3.read("step_ba_{p}.csv.gz", p) for p in PER]); ba3 = pd.concat([M3.read("step_ba3_{p}.csv.gz", p) for p in PER])
    items = rd("step_bm3_items.csv.gz"); itx = items.set_index("id"); ids45 = set(itx.index)
    it45 = pd.concat([M3.read("items45_{p}.csv.gz", p) for p in PER])
    brk = dict(zip(ev.index, ev.brk_t))
    t10n = t10 if t10_new is None else t10_new
    used12 = set(rd("step_bj_used_for_check.csv").id)

    # ---- どの行が入るか ----
    def pick(col):
        out = {}
        for i in S.index:
            st = S.at[i, col] if col == "stop_s6" else pre.stop_s6[i]
            tt = t10 if col == "old" else t10n
            if st == "" or tt.t10_px.get(i, "") == "": continue
            sg = 1 if pre.side[i] == "買い" else -1
            risk, gain, rr = ratio(sg, float(e2.e2_px[i]), float(st), float(tt.t10_px[i]))
            if risk > 0 and rr >= 2 - 1e-9: out[i] = (float(st), risk, gain, rr)
        return out
    old_sel, new_sel = pick("old"), pick("stop_s6")
    old_line = set(old.id[old["形"] == "e2"])
    assert set(old_sel) == old_line, (len(old_sel), len(old_line), list(set(old_sel) ^ old_line)[:6])
    kept = [i for i in new_sel if i in old_line]; added = [i for i in new_sel if i not in old_line]; dropped = sorted(i for i in old_line if i not in new_sel)
    line_ids = kept + added + dropped
    print("線: 前から", len(kept), "増えた", len(added), "落ちた", len(dropped))
    assert set(line_ids) <= ids45
    nostop = [i for i in dropped if S.stop_s6[i] == ""]
    print("落ちた行のうち置けない", len(nostop))

    # ---- 行の共通の値 ----
    def basic(i, st=None, tt=None):
        tt = t10n if tt is None else tt
        st = S.stop_s6[i] if st is None else st; sg = 1 if pre.side[i] == "買い" else -1; E = float(e2.e2_px[i]); tp = float(tt.t10_px[i])
        sp = float(e2.e2_spread_pips[i]); te = NS(e2.e2_t[i])
        o = dict(id=i, 形="e2", 向き=pre.side[i], 入る時刻_utc=e2.e2_t[i], 入る値段=e2.e2_px[i], 損切り="" if st == "" else float(st), 利確=tp, スプレッド=e2.e2_spread_pips[i], 線の種類=pre.line_name[i])
        days = CP.hole_days(D, te); o["足の穴_日"] = f"{days:.1f}" if days else ""; o["足の穴"] = OK if days else NG
        o["利確_pips"] = round(100 * sg * (tp - E), 1); o["利確100pips超"] = OK if o["利確_pips"] > 100 else NG
        o["確かめに使った12行"] = OK if i in used12 else NG
        o["e2_status"] = e2.e2_status[i]; o["t10_src"] = tt.t10_src[i]
        o["late"] = (pd.Timestamp(e2.e2_t[i]) - pd.Timestamp(e2.e2_break_t[i])).total_seconds() / 60
        if st == "":
            o.update(倍率="", risk="", rr="", t7_rr="", stop_inside="", stop_in_push="", spread_rr="", spread_K56=NG)
            return o
        st = float(st); risk, gain, rr = ratio(sg, E, st, tp)
        o["倍率"] = round(rr, 2) if risk > 0 else ""; o["risk"] = risk; o["rr"] = float(np.round(rr, 2)) if risk > 0 else ""
        o["t7_rr"] = "" if pre.target_t7[i] == "" or risk <= 0 else float(np.round(sg * (float(pre.target_t7[i]) - E) * 100 / risk, 2))
        o["stop_inside"] = str(sg * (st - float(e2.e2_bottom_px[i])) > 1e-9) if e2.e2_bottom_px[i] != "" else "False"
        o["stop_in_push"] = str(e2.e2_push_px[i] != "" and sg * (st - float(e2.e2_push_px[i])) > 1e-9)
        ok = risk > 0 and gain > 0
        o["spread_rr"] = float(np.round((gain - sp) / (risk + sp), 3)) if ok else ""
        o["spread_K56"] = OK if ok and gain - sp >= 2 * (risk + sp) - 1e-9 else NG
        return o

    def stop_items(i, placed, stop, swing, te, tt=None):
        """損切りで変わる項目。te = 入る時刻。"""
        sg = 1 if pre.side[i] == "買い" else -1; a = ba.loc[i]; tp = (t10n if tt is None else tt).t10_px[i]
        o = dict(K52=OK if placed and tp != "" else "置けない", K54=OK if placed else "置けない")
        o["K57"] = OK if tp != "" else "置けない"
        if not placed: o.update(K53="置けない", K53_second="置けない", K56="置けない", K54_swing_px="")
        else:
            o["K53_second"] = k53_rule(a, sg, stop)
            o["K53"] = (OK if sg * (swing - stop) > 1e-9 else NG) if a.rep_type == "2" else o["K53_second"]
            E0 = float(a.entry)                                   # K56 は前の表と同じ決まり(場面の時刻の値段)。その値段が損切りの反対側なら置けない
            o["K56"] = "利確なし" if tp == "" else "置けない" if sg * (E0 - stop) <= 0 else OK if G_.check(sg, E0, stop, float(tp))[0] else NG
            o["K54_swing_px"] = str(swing)
        x = BI.inside(d, sg, brk[i], te, "" if not placed else stop)
        o["stop_inside_recent"], o["stop_recent_ext"] = x["flag"], str(x["ext"])
        return o

    def bz_spread(b):
        return "" if b["損切り"] == "" else b["spread_K56"]

    # ---- 前の値で同じ式が表の値になるか(式の確かめ) ----
    diff = {}
    def cmp(k, a, b):
        try: same = abs(float(a) - float(b)) < 1e-6
        except (TypeError, ValueError): same = str(a) == str(b)
        if not same: diff.setdefault(k, []).append((a, b))
    oi = old.set_index("id")
    for i in sorted(old_line):
        E = float(e2.e2_px[i]); st = float(pre.stop_s6[i])
        b = basic(i, str(st), t10)
        sw = ba3.s6_swing_px[i] if ba3.s6_ok[i] == "置ける" else ""
        si = stop_items(i, ba3.s6_ok[i] == "置ける", st, float(sw) if sw else None, e2.e2_t[i], t10)
        for k, v in list(b.items()) + [(k, v) for k, v in si.items() if k != "K54_swing_px"]:
            if k in oi.columns: cmp(k, v, oi.at[i, k])
        cmp("K56_spread", bz_spread(b), oi.at[i, "K56_spread"])
    print("式の確かめ(前の損切りで前の表と比べる)違う列:", {k: (len(v), v[:2]) for k, v in diff.items()} or "なし")

    # ---- 45項目の作り直し(K47〜K50) ----
    def k4750(o_items, bp):
        B2.bp_main = lambda: bp
        got = []
        for p in PER:
            o = o_items[o_items.period == p].reset_index(drop=True); ids = list(o.id)
            itp = M3.read("items45_{p}.csv.gz", p).reindex(ids)
            pb = {i: IN[i]["pb"] for i in ids}; why = {i: M3.with_pb(itp.at[i, "K33_why"], IN[i]["pb"], IN[i]["pb_text"]) for i in ids}
            got.append(CG.recompute_lines(o, p, pb, why, dict(zip(o.id, o.K33))))
        return pd.concat(got).set_index("id")
    real_bp = rd("step_bp_main.csv"); bp_old = {r["id"]: r for r in real_bp.to_dict("records")}
    K4 = ["K47", "K48", "K49", "K50"]
    R0 = k4750(items, bp_old)
    print("K47〜K50 前の値で作り直して違う", {k: int((R0.loc[itx.index, k].values != itx[k].values).sum()) for k in K4})

    rows = {}; new_items = items.set_index("id", drop=False).copy(); bp_new = dict(bp_old)
    for i in line_ids:
        b = basic(i); placed = S.stop_s6[i] != ""
        si = stop_items(i, placed, float(S.stop_s6[i]) if placed else None, float(S.swing_px[i]) if placed else None, e2.e2_t[i])
        for k in ("K53", "K56"): new_items.at[i, k] = si[k]
        bp_new[i] = dict(id=i, 形="e2", 倍率=str(b["倍率"]), 入る値段=b["入る値段"], 損切り=str(b["損切り"]), 利確=str(b["利確"]))
        rows[i] = (b, si)
    R1 = k4750(new_items.reset_index(drop=True), bp_new)

    # ---- 勢いの列(増えた行だけ作る。前からある行は step_ca_entry のまま。同じ式になるかも見る) ----
    I = CA.inputs(); m = CA.m1_arrays(m1)
    bwm1, bwm5 = BW.bars()
    mainI = I["main"]
    extra = pd.DataFrame([dict(id=i, 形="e2", side=pre.side[i], 入る時刻_utc=e2.e2_t[i], 入る値段=e2.e2_px[i], 損切り=str(rows[i][0]["損切り"]),
                               利確=str(rows[i][0]["利確"]), 倍率=str(rows[i][0]["倍率"])) for i in added], index=added)
    rows_xr = {}
    for name in A.NAMES:
        X, G, _b, _b2, _B3 = J.rows_of(name)
        for x in X.itertuples(index=False):
            if x.id in rows: rows_xr[x.id] = (x, next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False)))
    fx, rb = I["fx"], I["rb"]

    def ca_for(i):
        q = e2.loc[i]; sg = 1 if pre.side[i] == "買い" else -1; x, r = rows_xr[i]; Te = NS(q.e2_t); jt = int(np.searchsorted(d.end["M5"], NS(r.after_touch_t), "left"))
        j5b = CA.j5_col(d, m, sg, Te, NS(r.time_utc), jt, "j5b")[2]
        pr = BW.pre(bwm1, bwm5, sg, Te, float(q.e2_line_px), NS(brk[i]))
        I["fx"] = pd.DataFrame([dict(j5b_fix_mark=j5b)], index=[i]); I["rb"] = pd.DataFrame([dict(j2_alt_cross=pr["j2_alt_cross"])], index=[i])
        I["main"] = extra if i in extra.index else mainI
        o = CA.row(d, m, I, rows_xr, "e2", i)
        I["fx"], I["rb"], I["main"] = fx, rb, mainI
        if o["j5b_now_repro"] != OK: o["j5b_fix"] = "未確認"          # step_bw_compare と同じ(前の○×が再現できない行)
        return o
    CACOLS = CD.CA
    caf = rd("step_ca_entry.csv.gz").set_index("id"); cadiff = {}
    for i in sorted(old_line)[::8]:
        o = ca_for(i)
        for k in CACOLS + ["line_dist_pips", "line_dist_atr"]:
            if str(o[k]) != caf.at[i, k]:
                try:
                    if abs(float(o[k]) - float(caf.at[i, k])) < 1e-6: continue
                except ValueError: pass
                cadiff.setdefault(k, []).append((i, str(o[k]), caf.at[i, k]))
    print("勢いの列 同じ式の確かめ(前の行 8 行に 1 行)違う:", {k: (len(v), v[:2]) for k, v in cadiff.items()} or "なし")

    # ---- 表にまとめる ----
    out = []; cols = list(old.columns)
    for i in line_ids:
        b, si = rows[i]; mark = "前から" if i in kept else "増えた" if i in added else "落ちた"
        o = {k: "" for k in cols}
        if mark != "増えた":
            o.update(oi.loc[i].to_dict()); o["id"] = i
        else:
            o["event_id"] = ev.event_id[i]; o["held_same_side_with_tri"] = ev.held_same_side_with_tri[i]
            for k in ITEMS + COMP: o[k] = itx.at[i, k]
            ca = ca_for(i)
            for k in CACOLS: o[k] = ca[k]
            o["線からの離れ_pips"], o["線からの離れ_ATR"] = ca["line_dist_pips"], ca["line_dist_atr"]
        o.update(b); o.update(si); o["K56_spread"] = bz_spread(b)
        for k in K4: o[k] = R1.at[i, k]
        o["CV"] = mark; o["損切り_old"] = pre.stop_s6[i]
        o["倍率_old"] = oi.at[i, "倍率"] if i in oi.index else ""
        o["stop_at_open"] = S.stop_at_open[i]; o["stop_none"] = S.stop_none[i]
        out.append(o)
    for i, r in oi[oi["形"] == "c"].iterrows():
        o = r.to_dict(); o["id"] = i; o["CV"] = "前から"; o["損切り_old"] = r["損切り"]; o["倍率_old"] = r["倍率"]; o["stop_none"] = ""
        sg = 1 if r["向き"] == "買い" else -1; k = int(np.searchsorted(mt, NS(r["入る時刻_utc"]), "left"))
        bar = m1.BidOpen.values[k] if sg > 0 else m1.AskOpen.values[k]
        o["stop_at_open"] = OK if sg * (bar - float(r["損切り"])) <= EPS else NG
        out.append(o)
    R = pd.DataFrame(out)

    # ---- 持っているか(残る行だけ) ----
    live = R[R.CV != "落ちた"]
    q = live.merge(ev[["brk_t", "line_tf", "line_key", "entry_t"]], left_on="id", right_index=True, how="left", validate="1:1")
    assert (q["入る時刻_utc"] == q.entry_t).all()
    U = pd.DataFrame(dict(id=q.id, side=q["向き"], t=q.entry_t, e2_t="", tf_rank=q.line_tf.map(N.TFRANK), brk_t=q.brk_t, line_key=q.line_key, src="行",
                          e2_status="入る", e2_px=q["入る値段"], stop=q["損切り"].astype(str), tp=q["利確"].astype(str))).reset_index(drop=True)
    mm = dict(t=mt, bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    H = N.holding(mm, U)
    assert ((H.held_same_side == "○") | (H.opens == "○")).all()
    held = dict(zip(U.id, H.held_same_side))
    R["held_main_old"] = [oi.held_main.get(i, "") for i in R.id]
    R["held_main"] = [held.get(i, "") for i in R.id]
    R["数える組"] = ["落ちた(数えない)" if i not in held else "主" if held[i] == "×" else "重ね" for i in R.id]
    R = R[cols + [c_ for c_ in ["CV", "損切り_old", "倍率_old", "held_main_old", "stop_at_open", "stop_none"] if c_ not in cols]]
    mada = int(sum((R[c_].astype(str) == "まだ").sum() for c_ in ITEMS)); added_mada = int(sum((R.loc[R.CV == "増えた", c_].astype(str) == "まだ").sum() for c_ in ITEMS))
    print("45項目に「まだ」の欄", mada, "うち増えた行", added_mada, " 空の45項目", int(sum((R[c_].astype(str) == "").sum() for c_ in ITEMS)))
    empt = {c_: int((R.loc[R.CV == "増えた", c_].astype(str) == "").sum()) for c_ in cols}
    empo = {c_: float((old.loc[old["形"] == "e2", c_] == "").mean()) for c_ in cols}
    print("増えた行で空の列(前の表ではいつも埋まっている)", {k: v for k, v in empt.items() if v and empo[k] == 0})
    if t10_new is not None: return R
    put(R, "step_cv_trades.csv.gz", "1行=1回の入る形。列は step_cd_trades と同じ+CV(前から/増えた/落ちた)・損切り_old・倍率_old・held_main_old・stop_at_open・stop_none。損切りは新しい s6。")
    print("表", len(R), R.CV.value_counts().to_dict(), R["数える組"].value_counts().to_dict())


if __name__ == "__main__":
    dict(stops=stops, cut=cut, table=table)[sys.argv[1]]()
