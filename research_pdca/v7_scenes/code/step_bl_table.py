"""実験。観測専用 / READY通知不可 / 売買未使用。手順BL: 三角の両側。step_bl_scan.py の三角に、抜け(終値/線に触れた瞬間)・損切り(s6)・K53・利確(t7・t10)・倍率(K56)を付ける。勝ち負けは計算しない。
入った後の事(戻ったか・反対側を抜けたか)だけは別の表 step_bl_after.csv.gz に分ける。
python -B step_bl_table.py same(t7・t10 の作り直しを今の表と合わせる)/ build / counts / cut i n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7blscan", HERE / "code/step_bl_scan.py")
S = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(S)
A, V, M, read, np, pd, TAB, gate, WORK, A3 = S.A, S.V, S.M, S.read, S.np, S.pd, S.TAB, S.gate, S.WORK, S.A3
PIP, OVER = .01, .001          # OVER: 型の読みの線が「終値で割った」とする幅と同じ(line_of_side)
MIN = np.timedelta64(1, "m")
BACK_BARS = 48                 # 戻ったかを見る 5分足の本数(今の場面の追い方 after_break.MAX_BARS と同じ)
TFMIN = dict(M5=5, M15=15)
at = read.v6h.at
ts = lambda t: str(t)[:16]


def arrays(m1):
    return dict(t=m1.t.values.astype("datetime64[ns]"), **{k: m1[f"{s}{n}"].values.astype(float) for k, s, n in
                (("bo", "Bid", "Open"), ("bh", "Bid", "High"), ("bl", "Bid", "Low"), ("ao", "Ask", "Open"))})


def targets(d, T, sg, E):
    """t7 と t10 を、値段 E・時刻 T(その時までに終わった足)から。決め方は step_ba3 の t7、step_ba4 の t9、check_step_ba4_by_designer の t10 と同じ。"""
    alive = A3.pivots_alive(d, T, sg); yen = float(np.floor(E + 1e-9) + 1 if sg > 0 else np.ceil(E - 1e-9) - 1)
    near = lambda L: min([(p, s) for p, s in L if sg * (p - E) > 5e-4], key=lambda q: (sg * q[0], q[1]), default=None)
    base = [(p, s) for p, s, gone in alive if not gone]
    t7 = near(base + [(yen, "1円のキリ番")])
    t9 = near(base + [(v, "1円のキリ番") for v in (yen + sg * k for k in range(4)) if A3.A.crossings(d, T, v) < 2])
    w = near([(m["px"], m["name"]) for m in M.ST.dw_swings(d, T)] + [(yen, "1円のキリ番")])
    t10 = t9
    if w is not None and w[1] != "1円のキリ番" and (t9 is None or sg * (round(t9[0], 3) - round(w[0], 3)) > 0): t10 = w
    return {k: (None, "先に線が無い") if q is None else (round(q[0], 3), q[1]) for k, q in (("t7", t7), ("t10", t10))}


def trade(d, Te, sg, E, line_px, ln, tf):
    """抜けた値段 E から。-> 損切り・K53・利確・倍率の列"""
    e5 = d.end["M5"]; n5 = d.n_at("M5", Te); atr = float(d.X["atr"]["M5"][n5 - 1])
    fn = lambda p: float(at(ln, int(np.searchsorted(d.end[tf], e5[p], "left"))))
    q = A3.swing_stop(d, Te, sg, fn, 2); o = dict(entry_px=round(E, 3), entry_from_line_pips=round(100 * sg * (E - line_px), 1))
    stop = None if q is None else round(q[1] - sg * PIP, 3)
    o.update(stop_px="" if stop is None else stop, stop_swing_t="" if q is None else ts(e5[q[0]]), stop_pips="" if stop is None else round(100 * sg * (E - stop), 1))
    ok = stop is not None and sg * (E - stop) > 1e-9
    o.update(stop_ok="置ける" if ok else "置けない", K53="置けない" if not ok else "○" if sg * (line_px - stop) >= .5 * atr - 5e-4 else "×")
    for k, (p, src) in targets(d, Te, sg, E).items():
        o.update({f"{k}_px": "" if p is None else p, f"{k}_src": src, f"{k}_pips": "" if p is None else round(100 * sg * (p - E), 1), f"rr_{k}": ""})
        if not ok: o[f"K56_{k}"] = "損切りが置けない"
        elif p is None: o[f"K56_{k}"] = "利確が無い"
        else:
            good, _r, _g, rr = gate.check(sg, E, stop, p); o.update({f"rr_{k}": round(rr, 2), f"K56_{k}": "倍率合格" if good else "見送り"})
    return o


def row_lines():
    """今の 9,585 行の斜めの線: (足, 側, 線の始点, 終点) -> [(抜けた時刻, id)]"""
    got = {}
    for name in A.NAMES:
        X, G = A3.A.source(name)
        for x in X.itertuples(index=False):
            for r in G[(x.time_utc, x.side, x.rep_line_id)].itertuples(index=False):
                if r.type == "1": got.setdefault((r.tf, r.side, r.a_t, r.b_t), set()).add((r.time_utc, x.id))
    return got


def merged():
    got = {}
    for f in sorted(WORK.glob("scan_*.pkl")):
        for k, g in pickle.loads(f.read_bytes()).items():
            if k not in got: got[k] = g; continue
            a, b = sorted((got[k], g), key=lambda q: q["n_found"])
            a.update(seen=a["seen"] + b["seen"], last=max(a["last"], b["last"]), names=a["names"] | b["names"]); got[k] = a
    return got


def one(d, m, g, rows):
    tf, U, Dn, nf = g["tf"], g["U"], g["Dn"], g["n_found"]
    end = d.end[tf]; O, H, L, C = d.arr[tf]; N = len(C); F = end[nf - 1]; born = nf - g["ago"]
    left = max(U[0], Dn[0]); w0 = float(at(U, left) - at(Dn, left)); gap = Dn[3] - U[3]
    apex = left + w0 / gap if gap > 0 else np.inf
    ai = int(np.ceil(apex - 1e-9)) if np.isfinite(apex) else None
    n15 = d.n_at("M15", F); atr15 = float(d.X["atr"]["M15"][n15 - 1])
    width = lambda i: float(at(U, i) - at(Dn, i))
    o = dict(tf=tf, name=g["name"], names_all="/".join(sorted(g["names"])), found_t=ts(F), found_ago_bars=g["ago"], seen_bars=g["seen"])
    for tag, ln, px in (("upper", U, None), ("lower", Dn, None)):
        o.update({f"{tag}_a_t": ts(end[ln[0]]), f"{tag}_a_px": round(ln[1], 3), f"{tag}_b_t": ts(end[ln[2]]), f"{tag}_b_px": round(float(at(ln, ln[2])), 3), f"{tag}_slope_pips_per_bar": round(100 * ln[3], 4)})
    o.update(start_t=ts(end[left]), apex_t="" if ai is None else ts(end[ai] if ai < N else end[N - 1] + (ai - N + 1) * np.timedelta64(TFMIN[tf], "m")),
             apex_extrapolated="" if ai is None else "○" if ai >= N else "×", height_pips=round(100 * w0, 1), height_m15atr=round(w0 / atr15, 2), width_ratio_found=round(width(nf - 1) / w0, 3))
    after = {}
    # ---- 終値で抜けた ----
    ic = None; side = "抜け無し"
    for i in range(max(born, 0), N):
        up, dn = C[i] > at(U, i) + OVER, C[i] < at(Dn, i) - OVER
        if up or dn: ic = i; side = "両方(線が交わった後)" if up and dn else "上" if up else "下"; break
    pre = ic is not None and ic < nf
    o.update(pre_broken="○" if pre else "×", c_side=side)
    sg = 1 if side == "上" else -1 if side == "下" else 0
    if ic is not None:
        ln = U if sg > 0 else Dn
        o.update(c_break_t=ts(end[ic]), c_break_close=round(float(C[ic]), 3), c_after_apex="○" if ic > apex else "×", c_mark="三角は終わった" if ic > apex else "",
                 c_narrowed="○" if width(ic - 1) < w0 - 1e-9 else "×", c_width_ratio=round(width(ic - 1) / w0, 3))
        if sg:
            lp = float(at(ln, ic)); o.update(c_line_px=round(lp, 3), c_break_from_line_pips=round(100 * sg * (float(C[ic]) - lp), 1))
            key = (tf, "買い" if sg > 0 else "売り", o[("upper" if sg > 0 else "lower") + "_a_t"], o[("upper" if sg > 0 else "lower") + "_b_t"])
            same = rows.get(key, set())
            o.update(c_ids_same_break=";".join(sorted(i_ for t, i_ in same if t == o["c_break_t"])), c_ids_same_line=";".join(sorted({i_ for _t, i_ in same})))
    if pre:
        o.update(c_status="見つけた時にはもう抜けていた", k_status="見つけた時にはもう抜けていた")
        return o, after
    # 入る値段(終値の形)= 抜けた足が終わった次の1分足の始値(買いは Ask、売りは Bid)
    if ic is None: o["c_status"] = "抜け無し"
    elif not sg: o["c_status"] = "両方"
    else:
        ke = int(np.searchsorted(m["t"], end[ic], "left"))
        if ke >= len(m["t"]): o["c_status"] = "まだ"
        else:
            E = float(m["ao" if sg > 0 else "bo"][ke]); ln = U if sg > 0 else Dn
            o.update(c_status="抜けた", c_entry_t=ts(m["t"][ke])); o.update({f"c_{k}": v for k, v in trade(d, m["t"][ke], sg, E, float(at(ln, ic)), ln, tf).items()})
    # 線に触れた瞬間(見つけた後の 1分足。Bid)
    k0 = int(np.searchsorted(m["t"], F, "left")); k1 = len(m["t"]) if ic is None else int(np.searchsorted(m["t"], end[ic], "left"))
    idx = np.searchsorted(end, m["t"][k0:k1], "right")
    up = m["bh"][k0:k1] >= U[1] + U[3] * (idx - U[0]) - 1e-9; dn = m["bl"][k0:k1] <= Dn[1] + Dn[3] * (idx - Dn[0]) + 1e-9
    hit = np.flatnonzero(up | dn)
    ks = None; ksg = 0
    if not len(hit): o.update(k_status="触れていない", k_side="抜け無し")
    else:
        j = int(hit[0]); ks = k0 + j; i = int(idx[j]); both = bool(up[j] and dn[j]); ksg = 0 if both else 1 if up[j] else -1
        o.update(k_side="同じ1分に両方" if both else "上" if ksg > 0 else "下", k_t=ts(m["t"][ks]), k_after_apex="○" if i > apex else "×", k_mark="三角は終わった" if i > apex else "",
                 k_same_side_as_close="" if not sg or both else "○" if ksg == sg else "×", k_status="両方" if both else "触れた")
        if ksg:
            ln = U if ksg > 0 else Dn; lp = float(at(ln, i)); bo = float(m["bo"][ks]); px = max(lp, bo) if ksg > 0 else min(lp, bo)
            E = px + (float(m["ao"][ks]) - bo if ksg > 0 else 0.0)
            o.update(k_line_px=round(lp, 3), k_touch_px=round(px, 3), k_touch_from_line_pips=round(100 * ksg * (px - lp), 1))
            o.update({f"k_{k}": v for k, v in trade(d, m["t"][ks], ksg, E, lp, ln, tf).items()})
    # ---- 入った後の事(別の表) ----
    e5 = d.end["M5"]
    if sg and ic is not None:
        ln, other = (U, Dn) if sg > 0 else (Dn, U)
        j5 = int(np.searchsorted(e5, end[ic], "right")) - 1; last = j5 + BACK_BARS; full = last < len(e5); lim = e5[min(last, len(e5) - 1)]
        a = int(np.searchsorted(m["t"], end[ic], "left")); b = int(np.searchsorted(m["t"], lim, "left")); ii = np.searchsorted(end, m["t"][a:b], "right")
        line = ln[1] + ln[3] * (ii - ln[0])
        back = np.flatnonzero(sg * ((m["bl"] if sg > 0 else m["bh"])[a:b] - line) <= 1e-9)
        after.update(c_back_touch="○" if len(back) else "×" if full else "まだ", c_back_touch_min="" if not len(back) else int((m["t"][a + int(back[0])] - end[ic]) / MIN) + 1)
        inn = next((i for i in range(ic + 1, N) if end[i] <= lim and sg * (C[i] - at(ln, i)) < -OVER), None)
        after.update(c_back_close="○" if inn is not None else "×" if full else "まだ", c_back_close_min="" if inn is None else int((end[inn] - end[ic]) / MIN))
        ot = next((i for i in range(ic + 1, N) if sg * (C[i] - at(other, i)) < -OVER), None)
        after.update(c_other="○" if ot is not None else "×", c_other_t="" if ot is None else ts(end[ot]), c_other_min="" if ot is None else int((end[ot] - end[ic]) / MIN),
                     c_other_before_apex="" if ot is None else "○" if ot <= apex else "×")
    if ks is not None and ksg:
        other = Dn if ksg > 0 else U; i = int(np.searchsorted(end, m["t"][ks], "right"))
        b = len(m["t"]) if ai is None or ai >= N else int(np.searchsorted(m["t"], end[ai], "left")); ii = np.searchsorted(end, m["t"][ks:b], "right")
        v = other[1] + other[3] * (ii - other[0])
        h = np.flatnonzero(ksg * ((m["bl"] if ksg > 0 else m["bh"])[ks:b] - v) <= 1e-9) if i <= apex else []
        after.update(k_other_touch_before_apex="○" if len(h) else "×", k_other_touch_min="" if not len(h) else int((m["t"][ks + int(h[0])] - m["t"][ks]) / MIN),
                     k_then_close_same_side="○" if ksg == sg else "×")
    return o, after


def build(d, m, tris, rows):
    got = sorted(tris.items(), key=lambda kv: (d.end[kv[0][0]][kv[1]["n_found"] - 1], kv[0]))
    main, aft = [], []
    for k, (key, g) in enumerate(got, 1):
        o, a = one(d, m, g, rows); tid = f"BL{k:04d}"; main.append(dict(id=tid, **o))
        if a: aft.append(dict(id=tid, **a))
    R = pd.DataFrame(main)
    # 同じ抜け(同じ足・側・抜けた線・抜けた時刻)を持つ三角が何行あるか
    def brk(r):
        if r.c_side not in ("上", "下"): return None
        t = "upper" if r.c_side == "上" else "lower"
        return (r.tf, r.c_side, r[f"{t}_a_t"], r[f"{t}_b_t"], r.c_break_t)
    keys = [brk(r) for _i, r in R.iterrows()]; seen = {}
    R["c_break_key_first"] = ["" if v is None else seen.setdefault(v, i) for i, v in zip(R.id, keys)]
    return R, pd.DataFrame(aft)


def write(df, name, head):
    (TAB / name).write_bytes(gzip.compress((head + df.to_csv(index=False)).encode(), mtime=0))


def read_tab(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    mode = sys.argv[1]; m1, c, d = A.load(); m = arrays(m1)
    if mode == "same":
        B1 = {n: A3._tables("step_ba", n) for n in A.NAMES}; B3 = {n: A3._tables("step_ba3", n) for n in A.NAMES}
        T10 = read_tab("step_ba5_t10.csv.gz").set_index("id"); bad = []; done = 0
        for name in A.NAMES:
            X, _G = A3.A.source(name)
            for x in X.iloc[np.sort(np.random.RandomState(31).choice(len(X), 150, replace=False))].itertuples(index=False):
                got = targets(d, np.datetime64(x.time_utc, "ns"), 1 if x.side == "買い" else -1, float(B1[name][x.id]["entry"])); done += 1
                for k, want in (("t7", B3[name][x.id]["t7_px"]), ("t10", T10.t10_px[x.id])):
                    p = got[k][0]
                    if (p is None) != (want == "") or (p is not None and abs(p - float(want)) > 1e-6): bad.append((x.id, k, p, want))
        print("今の表と同じ値段か: 行", done, "違い", len(bad), bad[:6])
    elif mode == "build":
        R, Q = build(d, m, merged(), row_lines())
        write(R, "step_bl_tri.csv.gz", "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BL: 三角1つ1行。c_ = 終値で抜けた形、k_ = 線に触れた瞬間の形。勝ち負けは計算していない。決め方 ../notes/step_bl.md\n")
        write(Q, "step_bl_after.csv.gz", "# 実験。観測専用。手順BL の「入った後の事」(戻ったか・反対側を抜けたか)。入る・入らないの判定には使えない。勝ち負けは計算していない。\n")
        print("三角", len(R), "後の表", len(Q))
    elif mode == "counts":
        R = read_tab("step_bl_tri.csv.gz"); Q = read_tab("step_bl_after.csv.gz"); cnt = []
        def add(group, col, s):
            for v, k in s.value_counts().items(): cnt.append(dict(group=group, column=col, value=v, rows=int(k)))
        add("全部", "tf", R.tf); add("全部", "name", R["name"])
        for col in ("pre_broken", "c_side", "c_after_apex", "k_side", "k_after_apex", "k_same_side_as_close", "c_status", "k_status"): add("全部", col, R[col])
        N = R[R.pre_broken == "×"]
        for col in ("c_side", "c_after_apex", "c_narrowed", "k_side", "k_after_apex", "k_same_side_as_close"): add("見つけた後に抜けた", col, N[col])
        for e in ("c", "k"):
            for label, q in (("交わる前", N[(N[f"{e}_stop_ok"] != "") & (N[f"{e}_after_apex"] == "×")]), ("交わった後", N[(N[f"{e}_stop_ok"] != "") & (N[f"{e}_after_apex"] == "○")])):
                for col in ("stop_ok", "K53", "K56_t7", "K56_t10"): add(f"{e} {label}", col, q[f"{e}_{col}"])
        add("今の行と重なる(見つけた後に抜けた)", "同じ抜け", (N.c_ids_same_break != "").map({True: "○", False: "×"}))
        add("今の行と重なる(見つけた後に抜けた)", "同じ線(時刻は問わない)", (N.c_ids_same_line != "").map({True: "○", False: "×"}))
        add("全部", "同じ抜けの2行目以後", ((R.c_break_key_first != "") & (R.c_break_key_first != R.id)).map({True: "○", False: "×"}))
        J = N.merge(Q, on="id", how="left").fillna("")
        for col in ("c_back_touch", "c_back_close", "c_other", "c_other_before_apex", "k_other_touch_before_apex", "k_then_close_same_side"):
            add("入った後の事(見つけた後に抜けた)", col, J[col]); add("入った後の事(交わる前に抜けた)", col, J[(J.c_after_apex == "×")][col])
        for col in ("height_pips", "height_m15atr"):
            v = pd.to_numeric(R[col])
            for nm, q in (("下から1割", .1), ("中央値", .5), ("上から1割", .9)): cnt.append(dict(group="全部", column=col, value=nm, rows=round(float(v.quantile(q)), 2)))
        C_ = pd.DataFrame(cnt); C_.to_csv(TAB / "step_bl_counts.csv", index=False); print(C_.to_string(index=False))
    else:
        # 後の足を消して同じ答えか: 入る時刻(終値の形と触れた形の遅い方)までの足だけで作り直し、入った後の事でない列を比べる
        i, n = int(sys.argv[2]), int(sys.argv[3]); R = read_tab("step_bl_tri.csv.gz"); rows = row_lines(); tris = merged()
        order = sorted(tris.items(), key=lambda kv: (d.end[kv[0][0]][kv[1]["n_found"] - 1], kv[0]))
        pick = [int((j + .5) * len(R) / 30) for j in range(30)]; bad = []; done = 0
        for idx in pick[i::n]:
            y = R.iloc[idx].to_dict(); key, g = order[idx]
            times = [pd.Timestamp(y[k]) for k in ("found_t", "c_entry_t", "k_t") if y.get(k)]
            if y["pre_broken"] == "○": times = [pd.Timestamp(y["found_t"])]
            last = max(times)
            m2 = m1[m1.t <= last].reset_index(drop=True).copy()
            if last != pd.Timestamp(y["found_t"]) and m2.t.iat[-1] == last and y.get("c_entry_t") and pd.Timestamp(y["c_entry_t"]) == last:      # 入る足は始値だけ
                for s_ in ("Bid", "Ask"):
                    for k_ in ("High", "Low", "Close"): m2.loc[m2.index[-1], s_ + k_] = m2[s_ + "Open"].iat[-1]
            d2 = read.prep(read.v5.C(m2, last)); tf = y["tf"]
            nf = int(np.searchsorted(d2.end[tf], np.datetime64(y["found_t"], "ns"), "right"))
            q = read.pattern(d2, d2.end[tf][nf - 1], tf)                       # 見つけた時の読みそのものも作り直す
            same_key = "三角" in q["name"] and (tf, q["U"][0], q["U"][2], q["Dn"][0], q["Dn"][2]) == key
            got, _a = one(d2, arrays(m2), dict(g, U=q["U"], Dn=q["Dn"]) if same_key else g, rows); done += 1
            # 足を切ると、後で分かる列(抜け・交わる時刻の実際の足・重なる id の一覧)は比べない
            skip = {"id", "seen_bars", "names_all", "apex_t", "apex_extrapolated", "c_ids_same_line", "c_break_key_first"}
            if pd.Timestamp(y.get("c_break_t") or "2100-01-01") > last:
                skip |= {k for k in y if k.startswith("c_")}; skip.add("k_same_side_as_close")
            if y["pre_broken"] == "×" and not y.get("k_t"): skip |= {k for k in y if k.startswith("k_")}

            def same(a, b):
                a, b = str(a), str(b)
                if a == b: return True
                try: return abs(float(a) - float(b)) < 1e-9
                except ValueError: return False
            diff = [(k, y[k], got.get(k, "")) for k in y if k not in skip and not same(y[k], got.get(k, ""))]
            if diff or not same_key: bad.append((y["id"], same_key, diff[:5]))
        print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])
