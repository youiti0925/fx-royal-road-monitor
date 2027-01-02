"""実験。観測専用 / READY通知不可 / 売買未使用。
v6b: 止めるのは 追いかけ(5pips超)・K03・K05・K06・K08・K56 と同じ分の重なりだけ。他の 45 項目は全部 ○/×/? を記録する。
波 = 持ち主の向きの決まり(M166: 左右5本の山谷。最後の押し安値/戻り高値を実体で越えるまで同じ向き)の「流れの始点」から直近の端まで(M164)。
利確 = 同じ山谷(交互に並べた物)の一番近い物か波の端(M162)。損切り = 入る直前の5分足の押し安値の外(M431)。
v6 の部品を呼び、違う所だけ差し替える。勝ち負け・出方は計算しない。入る分より後の値は使わない。
python -B v6b.py scan A B DIR      月 A..B-1 -> DIR/mom_MM.csv
python -B v6b.py cut CSV A B OUT   CSV の A..B-1 行を、入る分より後を消して作り直して比べる"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6                                                   # noqa: E402
from v6 import v5, v4, np, pd, JST, Z, BUF, DTF, KTF, MONTHS, mir, EPS, MARGIN, TURN_HOLD, TURN_NEAR, TURN_BROKE, FLIP_TFS, BOTTOMS  # noqa: E402

dow = v4.upper.dow
STOPS = ["CHASE", "K03", "K05", "K06", "K08", "K56"]
v6.NAME.update(CHASE="入る値段が線/首から5pips以内(追いかけない)", K56="利確(波の足の山谷)が損切りの2倍以上")
SWING_LOOK = 500     # 利確の山谷を探す本数
PIV = 2              # 損切りの5分足の押し安値: 左右この本数より低くない足
v6_answers = v6.answers


# ---------------- 波(向きの決まりの流れの始点 → 直近の端) ----------------
def dow_of(c, tf):
    return c.m(("dowdir", tf), lambda: dow.direction(c.X[tf]))


def flow_b(c, size, sg, k):
    d, tf = c.d, DTF[size]
    n = int(np.searchsorted(d.end[tf], d.end["M5"][k], "right"))
    if n < 30: return "noleg"
    D = dow_of(c, tf)
    if int(D["state"][n - 1]) != sg: return "legdir"
    org = int(D["origin"][n - 1])
    if org < 0: return "noleg"
    o_, h_, l_, _ = c.arr[tf]
    far = h_ if sg > 0 else l_
    e = org + int(np.argmax(sg * far[org:n]))
    ext = d.h if sg > 0 else d.l
    start = c.m(("start", tf), lambda: (c.X[tf].t - JST).values)
    a = int(np.searchsorted(d.end["M5"], start[e], "right"))
    z = int(np.searchsorted(d.end["M5"], d.end[tf][e], "right"))
    z = min(max(z, a + 1), k + 1)
    if a >= z: return "noleg"
    fbar = a + int(np.argmax(sg * ext[a:z]))
    j0 = int(np.searchsorted(d.end["M5"], d.end[tf][n - 1], "right"))        # 最後に閉じた波の足の後の5分足
    if j0 <= k:
        j = j0 + int(np.argmax(sg * ext[j0:k + 1]))
        if sg * ext[j] > sg * ext[fbar]: fbar, e = j, n - 1
    F = float(ext[fbar])
    S = float((l_ if sg > 0 else h_)[org])
    if sg * (F - S) <= 0: return "noleg"
    adv = (d.l if sg > 0 else d.h)[fbar + 1:k + 1]
    pb = F if not len(adv) else float(adv.min() if sg > 0 else adv.max())
    return dict(S=S, F=F, fbar=fbar, pb=pb, leg=dict(up=sg, s=org, e=e, S=S, E=float(far[e])))


v4.C.flow = flow_b


def zig(c, tf, n):
    """最初の n 本で確定した山谷を交互に並べた物(向きの決まりと同じ物)。-> [(+1/-1, bar, price)]"""
    def f():
        T, L = c.m(("piv", tf), lambda: dow.pivots(c.X[tf])); h, l = c.arr[tf][1], c.arr[tf][2]; z = []
        for j in sorted(T | L):
            if j + dow.K >= n: break
            for kind, S, v in ((1, T, h), (-1, L, l)):
                if j not in S: continue
                if z and z[-1][0] == kind:
                    if kind * (v[j] - z[-1][2]) > 0: z[-1] = (kind, j, float(v[j]))
                else: z.append((kind, j, float(v[j])))
        return z
    return c.m(("zig", tf, n), f)


def swing_target(c, size, sg, k, e, s):
    tf = DTF[size]; n = c.n_at(tf, c.d.end["M5"][k])
    name = f"{dict(H4='4時間足', H1='1時間足')[tf]}の{'山' if sg > 0 else '谷'}"
    cand = [(sg * p, name, int(j)) for kind, j, p in zig(c, tf, n) if kind == sg and j >= n - SWING_LOOK]
    hi = mir(c.d, sg)[1]
    cand.append((max(sg * s["F"], float(hi[s["fbar"]:k + 1].max())), "波の端", -1))
    cand = [x for x in cand if x[0] > sg * e + EPS]
    if not cand: return None, "先に山谷がない", -1
    v, nm, j = min(cand)
    return sg * v, nm, j


v6.swing_target = swing_target


def m5_pull(lo, k):
    """入る直前の5分足の押し安値: 左右 PIV 本より高くない最後の足 j (j+PIV <= k)。そこから k までの一番安い値。-> (base, bar)"""
    for j in range(k - PIV, max(PIV, k - 600), -1):
        if lo[j] <= lo[j - PIV:j].min() and lo[j] <= lo[j + 1:j + PIV + 1].min():
            i = j + int(np.argmin(lo[j:k + 1]))
            return float(lo[i]), int(i)
    return float(lo[k]), int(k)


def at_k(c, size, r, s, st, k, iL):
    """型の後の turn/戻り: 波(始点・端・帯・深さ・軸A)を、型が確定した足ではなく判断の足 k で作り直す。
    k の時点で向きが逆/波がない -> None(場面でない)。役割が変わった線は型の時点の物のまま。"""
    if r["type"] == "flip" or k <= r["kc"]: return s, st
    sg = r["sg"]; g = c.flow(size, sg, k)
    if isinstance(g, str): return None
    F, S, fbar, leg = g["F"], g["S"], g["fbar"], g["leg"]; R = sg * (F - S); tf = DTF[size]
    if R <= 0: return None
    A = float(c.X["atr"][tf][c.n_at(tf, c.d.end["M5"][k]) - 1]); m = v6.MARGIN * A
    zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
    lo = mir(c.d, sg)[0]; first = min(b for _, b, _ in r["pts"])
    pbm = float(lo[fbar + 1:k + 1].min()) if fbar < k else float(sg * F)
    reach = bool(pbm <= zhi + EPS)
    if fbar < first:                                     # 端が型より前: 型の底が帯の中か
        vals = [sg * v for nm, _, v in r["pts"] if nm in BOTTOMS]
    else:                                                # 型の後に端が伸びた: 入る直前の押しの底が帯の中か
        vals = [float(lo[iL]) if iL is not None else pbm]
    a = bool(reach and min(vals) >= zlo - EPS and max(vals) <= zhi + EPS)
    s2 = dict(s, S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3), fbar=int(fbar), legS=int(leg["s"]),
              legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
              origin=not v6.origin_broken(c, tf, leg, sg, k), inpull=bool(first > fbar), reachA=reach, A=a,
              A_deep=bool(reach and zlo - EPS <= min(vals) <= zhi + EPS))
    st2 = dict(st, ORIGIN=bool(s2["origin"]), INPULL=bool(s2["inpull"]), REACH=bool(reach or s2["reachC"]), ZONE=bool(a or s2["C"]))
    return s2, st2


def evaluate(c, size, r, k, strategy, iL, s, q, st, pats):
    out = v6.evaluate(c, size, r, k, strategy, iL, s, q, st, pats)
    if out is None: return None
    km, f, v = out
    sg = r["sg"]; d = c.d; T = d.end["M5"][k]; flip = r["type"] == "flip"
    lo = mir(d, sg)[0]; L = sg * r["line"]
    _, e, spread = v4.entry_at(c, r, k)
    base, bar = (float(lo[iL]), int(iL)) if strategy == "turn" else m5_pull(lo, k)
    stop_s = base - spread - BUF; risk = sg * e - stop_s
    target = v["target"]; t_, _, _ = swing_target(c, size, sg, k, e, s)
    rr = float((sg * t_ - sg * e) / risk) if t_ is not None and risk > 0 else 0.0
    mm = None if flip else sg * (L + r["height"])
    edge = None
    if not flip:
        b0 = sg * (r["end"] if r["kind"] == "hs" else r["deep"])
        edge = round(100 * (sg * e - (b0 - spread - BUF)), 1)
    v.update(stop=round(sg * stop_s, 3), stop_name="直前の5分足の安値の外" if sg > 0 else "直前の5分足の高値の外", stop_pips=round(100 * risk, 1),
             stop_bar=bar, edge_stop_pips=edge, rr=round(rr, 2), spread=round(100 * spread, 1),
             stop_x_h=None if flip else round(100 * risk / q["height"], 2),
             rr_mm=round(float((sg * mm - sg * e) / risk), 2) if mm is not None and risk > 0 else 0.0, chase=round(100 * (sg * e - L), 1))
    f["K56"] = bool(t_ is not None and risk > 0 and rr >= 2.0 - EPS)
    f["CHASE"] = bool(abs(sg * e - L) <= TURN_NEAR + EPS)
    six = v["k50"]; six["q6"] = "○" if risk > 0 else "×"
    f["K50"] = all(six[x] == "○" for x in ("q1", "q2", "q3", "q5", "q6"))
    # 記録だけ: 線の決まり(役割が変わった線があればそれ、なければ首)
    fl = s["flip"]
    if fl: f["K23"] = bool(fl["k23"]); v["k23_on"] = dict(line=fl["line"], tf=fl["tf"], role=fl["role"], touches=fl["touches"], breaks=fl["breaks"], marks=fl["marks"])
    else:
        tc = v5.touches5(c, r); f["K23"] = bool(tc["breaks"] < 3 and len(tc["all"]) >= 2)
        v["k23_on"] = dict(line=r["line"], tf=v5.ttf_of(r), role=len(tc["role"]), touches=len(tc["all"]), breaks=tc["breaks"], marks=tc["all"])
    w = c.struct("W", T)["state"]; f["K07"] = w != -sg
    ls = c.struct(DTF[size], T)["state"]; f["K13"] = ls == sg
    v["k07"] = w; v["k13"] = ls
    return km, f, v


def answers(f, v, r, size, s):
    out = v6_answers(f, v, r, size, s)
    m = lambda b: "○" if b else "×"
    out.update(K23=m(f["K23"]), K07="○" if v["k07"] == r["sg"] else "×" if v["k07"] == -r["sg"] else "？",
               K13="○" if v["k13"] == r["sg"] else "×" if v["k13"] == -r["sg"] else "？")
    assert len(out) == 45
    return out


v6.answers = answers


# ---------------- 型のない線の折り返し(線の資格は記録だけ) ----------------
def flip_turns(c, size):
    def f():
        d = c.d; tf = DTF[size]; out = []; skipped = []
        for sg in (1, -1):
            lines = [fl for ftf in FLIP_TFS[size] for fl in v6.flips(c, ftf, sg) if fl["brk"] >= 0]
            if not lines: continue
            LL = np.array([sg * fl["line"] for fl in lines]); BK = np.array([fl["brk"] for fl in lines])
            lo, hi, cl, op = mir(d, sg)
            isl = np.flatnonzero((lo[1:-2] <= lo[:-3]) & (lo[2:-1] >= lo[1:-2]) & (lo[3:] >= lo[1:-2])) + 1
            last = {}
            for j in isl:
                j = int(j); k = j + TURN_HOLD
                hit = np.flatnonzero((np.abs(lo[j] - LL) <= Z + EPS) & (BK < j))
                if not len(hit): continue
                g = c.flow(size, sg, k)
                if isinstance(g, str): continue
                F, S, fbar = g["F"], g["S"], g["fbar"]; leg = g["leg"]
                if not fbar < j: continue
                start5 = int(np.searchsorted(d.end["M5"], (c.X[tf].t.iat[leg["s"]] - JST).to_datetime64(), "right"))
                ok = [fl_i for fl_i in hit if sg * S < LL[fl_i] < sg * F and start5 <= BK[fl_i] <= fbar
                      and not (cl[fbar:k + 1] < LL[fl_i] - TURN_BROKE - EPS).any()]
                if not ok: continue
                got = v4.entry_at(c, dict(sg=sg), k)
                if got is None: continue
                best = None
                for i in sorted(ok, key=lambda i: (abs(lo[j] - LL[i]), i))[:6]:       # 資格のある線を先に、次に近い線
                    fl = lines[i]
                    det = v6.flip_detail(c, fl); cross = len(v5.crossings(c, fl["line"], k))
                    q_ = bool(det["k36"] and det["k23"] and cross < v5.CROSS_MAX)
                    if best is None or (q_ and not best[0]): best = (q_, i, fl, det, cross)
                    if q_: break
                q_, i, fl, det, cross = best
                L = float(LL[i]); key = (fl["tf"], fl["q"])
                if key in last and not (lo[last[key] + 1:j + 1] > L + Z + EPS).any(): continue
                if abs(sg * got[1] - L) > TURN_NEAR + EPS:
                    skipped.append(k); continue
                last[key] = j
                A = float(c.X["atr"][tf][c.n_at(tf, d.end["M5"][k]) - 1]); m = MARGIN * A
                R = sg * (F - S); zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
                pbm = float(lo[fbar + 1:k + 1].min())
                s = dict(ok=True, why="", S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3), fbar=int(fbar),
                         legS=int(leg["s"]), legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
                         origin=not v6.origin_broken(c, tf, leg, sg, k), inpull=True, reachA=bool(pbm <= zhi + EPS), reachC=q_,
                         A=bool(zlo - EPS <= lo[j] <= zhi + EPS), C=q_, flip=dict(fl, cross=cross, ok=q_, **det))
                out.append(dict(k=k, j=j, sg=sg, fl=fl, s=s))
        return out, skipped
    return c.m(("flipturns_b", size), f)


def flip_args(c, size, x, pats):
    r = v6.flip_r(size, x["fl"]); s = dict(x["s"]); s["B"], _ = v6.flip_axis_b(c, size, x)
    st = {g: True for g in v6.PSTAGE}
    st["REACH"] = st["ZONE"] = bool(s["A"] or s["C"])
    near = [p for p in pats if x["k"] - 700 <= p["brk"] <= x["k"]]
    return r, s, st, near


def row(c, size, r, s, q, st, k, strategy, iL, visit, out):
    o = v6.row_of(c, size, r, s, q, st, k, strategy, iL, visit, True, out)
    v = out[2]; d = c.d
    fl = s["flip"]
    o.update(stop_bar=v["stop_bar"], edge_stop_pips=v["edge_stop_pips"], chase=v["chase"], spread=v["spread"],
             flip_line=None if not fl else fl["line"], flip_ok=None if not fl else int(fl["ok"]))
    return o


def scan_month(c, m):
    lo_i, hi_i = v6.month_bounds(c, m)
    rows, noleg = [], {"BIG": 0, "SMALL": 0, "BIG_later": 0, "SMALL_later": 0}
    for size in ("BIG", "SMALL"):
        pats = v6.all_patterns(c, size)
        for r in [r for r in pats if lo_i <= r["kc"] < hi_i]:
            s, q, st = v6.pattern_row(c, size, r)
            if not s["ok"]:
                noleg[size] += 1; continue
            opp = v6.opposite_pats(c, size, r, pats)
            for k, strategy, iL, visit, walk_ok in v6.moments(c, r):
                if not walk_ok: continue
                got = at_k(c, size, r, s, st, k, iL)
                if got is None:
                    noleg[size + "_later"] += 1; continue
                s_, st_ = got
                out = evaluate(c, size, r, k, strategy, iL, s_, q, st_, opp)
                if out: rows.append(row(c, size, r, s_, q, st_, k, strategy, iL, visit, out))
        for x in flip_turns(c, size)[0]:
            if not lo_i <= x["k"] < hi_i: continue
            r, s, st, opp = flip_args(c, size, x, pats)
            out = evaluate(c, size, r, x["k"], "turn", x["j"], s, None, st, opp)
            if out: rows.append(row(c, size, r, s, None, st, x["k"], "turn", x["j"], 0, out))
    return rows, noleg


def redo(c, q):
    """表の1行をもう一度判定。-> (r, s, q, st, km, f, v)"""
    size = q["size"]; pats = v6.all_patterns(c, size); k = int(q["k"])
    strategy = q["strategy"] if "strategy" in q else q["entry_strategy"]
    if str(q["cid"])[2] == "F":
        x = next(y for y in flip_turns(c, size)[0] if y["k"] == k and v6.flip_r(size, y["fl"])["cid"] == q["cid"])
        r, s, st, opp = flip_args(c, size, x, pats)
        return (r, s, None, st) + evaluate(c, size, r, k, "turn", x["j"], s, None, st, opp)
    r = next(p for p in pats if p["cid"] == q["cid"] and p["brk"] == int(q["brk"]))
    s, ql, st = v6.pattern_row(c, size, r)
    iL = None
    if strategy != "breakout":
        iL = next(x[2] for x in v6.moments(c, r) if x[0] == k and x[1] == strategy)
    s, st = at_k(c, size, r, s, st, k, iL)
    return (r, s, ql, st) + evaluate(c, size, r, k, strategy, iL, s, ql, st, v6.opposite_pats(c, size, r, pats))


def cut_check(src, a, b, out):
    m1, c = v6.load_all()
    N = pd.read_csv(src, comment="#", dtype={"cid": str}).iloc[a:b]
    res = []
    for q in N.to_dict("records"):
        r, s, ql, st, km, f, v = redo(c, q)
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        try:
            c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
            r2, s2, ql2, st2, km2, f2, v2 = redo(c2, q)
        except Exception as e:                                                # noqa: BLE001  (出ない = 不一致として残す)
            res.append(dict(name=q["name"], time_utc=q["time_utc"], same=0, diff=f"出ない {type(e).__name__}")); print(res[-1], flush=True); continue
        A, B = answers(f, v, r, q["size"], s), answers(f2, v2, r2, q["size"], s2)
        diff = [x for x in f if bool(f[x]) != bool(f2[x])] + [x for x in A if A[x] != B[x]]
        diff += [x for x in ("entry", "stop", "target", "rr", "stop_pips") if v[x] != v2[x]]
        diff += ["line"] if abs(r["line"] - r2["line"]) > EPS else []
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=" ".join(dict.fromkeys(diff))))
        if len(res) % 10 == 0 or diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)


def main(argv):
    if argv[0] == "cut":
        cut_check(argv[1], int(argv[2]), int(argv[3]), argv[4])
    elif argv[0] == "scan":
        m1, c = v6.load_all()
        out = Path(argv[3])
        for m in range(int(argv[1]), int(argv[2])):
            rows, noleg = scan_month(c, m)
            pd.DataFrame(rows).to_csv(out / f"mom_{m:02d}.csv", index=False)
            pd.DataFrame([dict(size=z, noleg=n) for z, n in noleg.items()]).to_csv(out / f"noleg_{m:02d}.csv", index=False)
            sk = [dict(size=z, k=k) for z in ("BIG", "SMALL") for k in flip_turns(c, z)[1] if v6.month_bounds(c, m)[0] <= k < v6.month_bounds(c, m)[1]]
            pd.DataFrame(sk, columns=["size", "k"]).to_csv(out / f"skip_{m:02d}.csv", index=False)
            print(MONTHS[m].strftime("%Y-%m"), len(rows), noleg, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
