"""実験。観測専用 / READY通知不可 / 売買未使用。手順FZ6: 線の場面(形 e2 の元。R・X)を、draft_count/fz6_line_text.csv の文の数字だけで別に作り直して照らす。
探す部分は前のプログラム(scenes.py・read.py・items.py)を呼ばない。足の配列と ATR は手順FZ の控え(scratchpad/fz/bars.pkl)。入った後の事(損得・勝ち負け)は読まない。
python -B step_fz6_line.py level i n 秒 | shape i n 秒 | join | cmp  (level・shape は「残り 0」まで繰り返す。斜めの線だけ step_fz6_sl.c)"""
import pickle, sys, time
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
S = Path("/tmp/claude-0/s/297670254253/scratchpad/fz"); W = S / "6"; W.mkdir(parents=True, exist_ok=True)
EPS = 1e-9
Z, TOUCH, BREAK, STRONG, BROKE_BACK = .03, .01, .3, 1.0, .10
WING = dict(H4=5, H1=5, M15=2, M5=2); LOOK = dict(H4=60, H1=240, M15=960)
FIRST = np.datetime64("2022-02-11T00:00", "ns")                      # 足はここから(H4・H1 の前の分は山谷の左側にだけ使う)
P0, P1 = np.datetime64("2022-02-10T15:00", "ns"), np.datetime64("2024-01-31T15:00", "ns")   # 抜けた足の閉じる時刻: P0 < T <= P1(日本時間 2/11〜1/31)
HALF = (np.datetime64("2022-08-31T15:00", "ns"), np.datetime64("2023-02-28T15:00", "ns"))   # この間に抜けた足は R の表、ほかは X の表

B = pickle.loads((S / "bars.pkl").read_bytes())
ARR = {tf: tuple(np.asarray(x, float) for x in v) for tf, v in B["arr"].items()}
END = {tf: np.asarray(v, "datetime64[ns]") for tf, v in B["end"].items()}
OFF = {tf: int(np.searchsorted(END[tf], FIRST, "right")) for tf in ("H4", "H1", "M15", "M5")}


def atr(tf):
    o, h, l, c = (x[OFF[tf]:] for x in ARR[tf]); tr = h - l
    tr[1:] = np.maximum(tr[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    out = np.empty(len(tr)); v = tr[0]
    for i, x in enumerate(tr): v = v + (x - v) / 14 if i else x; out[i] = v
    return out


ATR = {tf: atr(tf) for tf in OFF}
O5, H5, L5, C5 = ARR["M5"]; E5 = END["M5"]; A5 = ATR["M5"]; N5 = len(C5)
NAT = {tf: np.searchsorted(END[tf], E5, "right") for tf in ("H4", "H1", "M15", "M5", "D")}      # M5 足 j が閉じた時の足の本数
PREV = {tf: np.r_[np.searchsorted(END[tf], E5[0] - np.timedelta64(5, "m"), "right"), NAT[tf][:-1]] for tf in ("M15", "M5")}   # 1本前が閉じた時の本数


def pivots(tf, up):
    a = ARR[tf][1] if up else -ARR[tf][2]; k = WING[tf]; n = len(a)
    win = np.lib.stride_tricks.sliding_window_view(a, 2 * k + 1); mid = a[k:n - k]
    if k == 2: ok = mid >= win.max(1)                                              # 5分・15分: 左右2本、同じ値はどちらもよい
    else: ok = (mid > win[:, :k].max(1)) & (mid >= win[:, k + 1:].max(1))           # 1時間・4時間: 左より高く(同じはだめ)右以上
    return np.flatnonzero(ok) + k


PIV = {(tf, s): pivots(tf, s > 0) for tf in WING for s in (1, -1)}


def state(line_tf_n, born_end, sg, ln, i1):
    """線を、引けた後の5分足 z0..i1 で読む。-> (状態, 抜けた足, 触れた足)。ln=(a, 値, 傾き), line_tf_n=None なら水平。"""
    z0 = born_end
    if z0 > i1: return "none", -1, -1
    a, p, sl = ln
    if sl == 0: line = None
    else: line = p + sl * (line_tf_n[z0:i1 + 1] - a)
    c = C5[z0:i1 + 1]; dist = sg * (c - (p if line is None else line)); N = len(dist)
    out_idx = np.flatnonzero(dist > 0)
    if not len(out_idx): return "none", -1, -1
    i = int(out_idx[0]); last = ("none", -1, -1)
    while i < N:
        if not dist[i] > 0: i += 1; continue
        brk = i; conf = None; wait = False
        while i < N and dist[i] > 0:
            if dist[i] >= BREAK * A5[z0 + i] - EPS:
                if i + 1 >= N: wait = True
                elif sg * (c[i + 1] - c[i]) > EPS: conf = i + 1; break
            i += 1
        if conf is None:
            if wait: return "wait", z0 + brk, -1
            if i >= N: return "closed", z0 + brk, -1
            last = ("fail", z0 + brk, -1); continue
        near = L5 if sg > 0 else H5; touch = -1; failed = False
        for i in range(conf + 1, N):
            if dist[i] <= -BREAK * A5[z0 + i] + EPS: failed = True; break
            if touch < 0 and sg * (near[z0 + i] - (p if line is None else line[i])) <= TOUCH + EPS: touch = z0 + i
        if not failed: return ("touched" if touch >= 0 else "clear"), z0 + brk, touch
        last = ("fail", z0 + brk, -1); i += 0
    return last


def follow(ltf, born5, sg, ln, atr_tf, i0):
    """抜けた5分足 i0 の後、48本まで。戻って返した -> (返した足, 触れた足)、ほかは None。"""
    a, p, sl = ln; nn = None if sl == 0 else PREV[ltf]
    far = H5 if sg > 0 else L5
    val = (lambda j: p) if sl == 0 else (lambda j: p + sl * (nn[j] - a))
    for n in range(1, 49):
        i1 = i0 + n
        if i1 >= N5: return None
        st, brk, touch = state(nn, born5, sg, ln, i1)
        if st != "none" and brk != i0: return None
        if st == "touched":
            for j in range(touch + 1, i1 + 1):
                if sg * (C5[j] - far[j - 1]) > EPS and sg * (C5[j] - O5[j]) > EPS and sg * (C5[j] - val(j)) > .25 * ATR[atr_tf][NAT[atr_tf][j] - 1] + EPS:
                    return j, touch
        elif st == "fail": return None
    return None


def row(**k):
    return k


# ---------------- 水平の線 ----------------
def touches(tf, L, a, m):
    """足 a..m-1(2022-02-11 からの番号)。-> 止まった件の (触れた足, 前の終値の側)。"""
    o, h, l, c = (x[OFF[tf]:OFF[tf] + m] for x in ARR[tf]); at = ATR[tf]
    k0 = max(a, 1)
    prev = c[k0 - 1:m - 1]; s = np.where(prev > L + Z, 1, np.where(prev < L - Z, -1, 0))
    cand = np.flatnonzero((s != 0) & (l[k0:m] <= L + Z + EPS) & (h[k0:m] >= L - Z - EPS))
    got = []; nxt = k0
    for q in cand:
        k = k0 + int(q)
        if k < nxt: continue
        sd = int(s[q]); end = None
        for j in range(k, min(m, k + 6)):
            v = sd * (c[j] - L)
            if v >= 1.0 * at[j] - EPS and v > Z: got.append((k, sd)); end = j; break
            if -v > Z: end = j; break
        nxt = end + 1 if end is not None else min(m, k + 6)
    return got


H4PX = {}


def swing_px(utf, n4key):
    """上の足の山谷の値段(4時間: 左右2本・直近600本 / 日: 左右5本・直近800本。同じ値も山谷)。"""
    if (utf, n4key) not in H4PX:
        k, last = (5, 800) if utf == "D" else (2, 600)
        _, h, l, _c = (x[max(0, n4key - last):n4key] for x in ARR[utf])
        if len(h) < 2 * k + 1: H4PX[(utf, n4key)] = np.array([])
        else:
            wh = np.lib.stride_tricks.sliding_window_view(h, 2 * k + 1); wl = np.lib.stride_tricks.sliding_window_view(l, 2 * k + 1)
            H4PX[(utf, n4key)] = np.r_[h[k:-k][h[k:-k] >= wh.max(1)], l[k:-k][l[k:-k] <= wl.min(1)]]
    return H4PX[(utf, n4key)]


RANK = dict(H4=0, H1=1, M15=2)


def levels_all():
    out = []
    for tf in ("H4", "H1", "M15"):
        for kind in (1, -1):
            for q in PIV[(tf, kind)]:
                q = int(q); i = q - OFF[tf]
                if i < 0 or q + WING[tf] >= len(END[tf]): continue
                known = int(np.searchsorted(E5, END[tf][q + WING[tf]], "right")) - 1
                out.append((tf, kind, i, float(ARR[tf][1 if kind > 0 else 2][q]), known, q))
    return out


LV = levels_all()
BY = {}
for k, x in enumerate(LV): BY.setdefault((x[0], x[1]), ([], []))[0].append(x[2]); BY[(x[0], x[1])][1].append(k)
PX = np.array([x[3] for x in LV])
BY = {k: (np.array(a), np.array(b)) for k, (a, b) in BY.items()}
NATL = {tf: NAT[tf] - OFF[tf] for tf in LOOK}
STRONGZ = {}


def strong(k):
    """この線を強く抜けた5分足(上・下)の番号。"""
    if k not in STRONGZ:
        tf, kind, i, L, known, q = LV[k]; a0 = max(known + 1, 1)
        stop = min(N5 - 1, int(NATL[tf].searchsorted(i + LOOK[tf] + 1, "right")) + 2)
        got = []
        for up in (1, -1):
            if a0 >= stop: got.append(np.array([], int)); continue
            z = np.arange(a0, stop); thr = up * L + BREAK * A5[z]
            ok = (up * C5[z] >= thr) & (up * C5[z] > up * O5[z]) & (up * C5[z + 1] > up * C5[z]) & (up * C5[z - 1] < thr)
            ok &= (up * (C5[z] - O5[z]) >= STRONG * A5[z] - EPS) | (up * (C5[z + 1] - O5[z + 1]) >= STRONG * A5[z + 1] - EPS)
            got.append(z[ok])
        STRONGZ[k] = got
    return STRONGZ[k]


def sortkey(k, T5, memo):
    if k in memo: return memo[k]
    tf, kind, i, L, known, q = LV[k]; m = int(NAT[tf][T5]) - OFF[tf]; a = max(0, m - LOOK[tf]); n5 = T5 + 1; now = C5[T5]
    c = ARR[tf][3][OFF[tf] + a:OFF[tf] + m]; side = np.where(c > L + Z, 1, np.where(c < L - Z, -1, 0)); side = side[side != 0]
    breaks = int((np.diff(side) != 0).sum())
    got = touches(tf, L, a, m)
    best = None
    for up, zz in zip((1, -1), strong(k)):
        p = int(np.searchsorted(zz, n5 - 2, "right"))
        if p and (best is None or zz[p - 1] > best[0]): best = (int(zz[p - 1]), up)
    role = 0
    if best is not None and breaks < 3:
        z, up = best; mz = int(NAT[tf][z - 1]) - OFF[tf]
        if sum(1 for kk, s in got if kk < mz and s == -up) >= 2 and not (up * C5[z:n5] < up * L - BROKE_BACK - EPS).any() and up * (now - L) >= -BROKE_BACK - EPS: role = up
    utf = "D" if tf == "H4" else "H4"; n4 = int(NAT["H4"][T5]); ai = n4 - 1 - OFF["H4"]
    wide = .25 * ATR["H4"][ai] if ai >= 0 else np.nan
    px = swing_px(utf, int(NAT[utf][T5]))
    f1 = int(bool((np.abs(px - L) <= wide + EPS).any()))
    memo[k] = (role == 0, breaks >= 3, -f1, -len(got), -int(END[tf][OFF[tf] + i].astype("datetime64[m]").astype(int)), RANK[tf], round(100 * abs(now - L), 1), k)
    return memo[k]


def alive(L, T5):
    """時刻 T5 に読んでいて、値段が L から 3pips 以内の線。"""
    for (tf, kind), (ii, kk) in BY.items():
        m = int(NATL[tf][T5])
        lo = ii.searchsorted(max(0, m - LOOK[tf])); hi = ii.searchsorted(m - 1 - WING[tf], "right")
        if hi > lo:
            ks = kk[lo:hi]
            yield from ks[np.abs(PX[ks] - L) <= Z + EPS]


def survives(k, T5, memo, sv):
    if k not in sv:
        key = sortkey(k, T5, memo)
        sv[k] = not any(j != k and sortkey(int(j), T5, memo) < key and survives(int(j), T5, memo, sv) for j in alive(LV[k][3], T5))
    return sv[k]


def level_one(k):
    tf, kind, i, L, known, q = LV[k]; rows = []
    if known >= N5 - 1: return rows
    stop = min(N5, int(NATL[tf].searchsorted(i + LOOK[tf] + 1, "right")))   # i >= m - LOOK の間
    if stop <= known + 1: return rows
    c = C5[known:stop]; s = np.where(c > L + Z + EPS, 1, np.where(c < L - Z - EPS, -1, 0))
    nz = np.flatnonzero(s); v = s[nz]; ch = v != np.r_[-kind, v[:-1]]
    cnt = {1: 0, -1: 0}
    for p in np.flatnonzero(ch):
        iw = known + int(nz[p]); sg = int(v[p]); cnt[sg] += 1
        m = int(NAT[tf][iw]) - OFF[tf]
        if iw <= known or not (P0 < E5[iw] <= P1) or not (max(0, m - LOOK[tf]) <= i <= m - 1 - WING[tf]): continue
        r = follow("M5", iw, sg, (0, L, 0.0), "M5", iw)
        if r is None: continue
        if not survives(k, iw, {}, {}): continue
        rows.append(row(type="4", tf=tf, sg=sg, brk=iw, back=r[0], touch=r[1], a=q, b=q, ln=(0, L, 0.0), key=("水平", tf, kind, q), nth=cnt[sg]))
    return rows


# ---------------- 首の線と斜めの線 ----------------
NEG = {tf: (-ARR[tf][2], -ARR[tf][1], -ARR[tf][3]) for tf in ("M15", "M5")}


def neck_lines(tf, n):
    """n = 閉じた tf の足の本数。-> [(抜ける向き, type, a, b, 首の値段)]"""
    _, h, l, c = ARR[tf]; A = ATR[tf][n - 1]; out = []
    for sg in (1, -1):                                              # 1 = 山の形(首は下へ抜ける)
        hi, lo, cl = (h, l, c) if sg > 0 else NEG[tf]
        P = PIV[(tf, sg)]; P = P[P.searchsorted(n - 210):P.searchsorted(n - 3, "right")]
        got = None
        if len(P) >= 3:
            a, b, e = map(int, P[-3:])
            if e - b >= 2 and b - a >= 2 and hi[b] > hi[a] and hi[b] > hi[e] and abs(hi[a] - hi[e]) <= .5 * A + EPS:
                got = ("3", a, e, hi[b], min(lo[a + 1:b].min(), lo[b + 1:e].min()))
        if got is None and len(P) >= 2:
            a, e = map(int, P[-2:])
            if e - a >= 4 and abs(hi[a] - hi[e]) <= .5 * A + EPS: got = ("2", a, e, max(hi[a], hi[e]), lo[a + 1:e].min())
        if got is None: continue
        t, a, b, ext, neck = got
        if (cl[b + 1:n] > ext + TOUCH + EPS).any(): continue
        out.append((-sg, t, a, b, float(sg * neck), ("首", tf, sg, a, b)))
    return out


LS = {}
TAB_SL = {}


def all_lines(tf, up):
    """斜めの線は C(step_fz6_sl.c)で全部の (n, 窓) を 1 回で引く。"""
    if (tf, up) not in TAB_SL:
        import ctypes as C
        _, h, l, c = ARR[tf]; px = np.ascontiguousarray(h if up else l); c = np.ascontiguousarray(c); a = np.ascontiguousarray(ATR[tf])
        P = np.ascontiguousarray(PIV[(tf, 1 if up else -1)], np.int32); nt = len(px)
        io = np.empty((nt + 1) * 3 * 55, np.int32); so = np.empty((nt + 1) * 3)
        if not (W / "sl.so").exists():
            import subprocess
            subprocess.run(["gcc", "-O2", "-ffp-contract=off", "-shared", "-fPIC", "-o", str(W / "sl.so"), str(H / "code/step_fz6_sl.c"), "-lm"], check=True)
        lib = C.CDLL(str(W / "sl.so")); ptr = lambda x: x.ctypes.data_as(C.c_void_p)
        lib.lines(ptr(px), ptr(c), ptr(a), C.c_int(OFF[tf]), C.c_int(nt), ptr(P), C.c_int(len(P)), C.c_int(int(up)), ptr(io), ptr(so))
        TAB_SL[(tf, up)] = (io.reshape(nt + 1, 3, 55), so.reshape(nt + 1, 3), px)
    return TAB_SL[(tf, up)]


def side_line(tf, up, n, N):
    """tf の足 n-1 まで、窓 N の上(下)の線。-> (a, 値a, b, 傾き, 触れた足) か None。"""
    key = (tf, up, n, N)
    if key not in LS:
        io, so, px = all_lines(tf, up); w = (210, 120, 60).index(N); r = io[n, w]
        a = int(r[0])
        LS[key] = None if a < 0 else (a, float(px[a]), int(r[1]), float(so[n, w]), r[3:3 + int(r[2])].tolist())
    return LS[key]


def named(tf, U, D, n):
    val = lambda ln, i: ln[1] + ln[3] * (i - ln[0])
    left = max(U[0], D[0]); span = n - left
    if span < 10: return False
    w0, wn = val(U, left) - val(D, left), val(U, n) - val(D, n)
    if w0 <= 0 or wn <= 0: return False
    flat = lambda s: 0 if abs(s * span) <= .25 * w0 else (1 if s > 0 else -1)
    a, b = flat(U[3]), flat(D[3])
    if wn <= .75 * w0 + EPS:
        return (a == b != 0) or a * b == -1 and a < 0 or (a == 0 and b == 1) or (a == -1 and b == 0)
    if wn <= 1.25 * w0 and a == b != 0 and span <= 100:
        h, l = ARR[tf][1], ARR[tf][2]; z = max(0, left - span); mid = (val(U, left) + val(D, left)) / 2
        upb = left > z and mid - l[z:left].min() >= 2.0 * w0; dnb = left > z and h[z:left].max() - mid >= 2.0 * w0
        pole = 1 if upb and not dnb else -1 if dnb and not upb else 0
        return pole == -a
    return False


def slant_lines(tf, n):
    """n 本の時に引けている斜めの線 -> [(抜ける向き, a, b, (a, 値, 傾き))]"""
    got = {1: {}, -1: {}}
    for born in range(n, max(n - 24, 60), -1):
        for sg in (1, -1):
            for N in (210, 120, 60):
                if born < N: continue
                ln = side_line(tf, sg > 0, born, N)
                if ln is not None: got[sg].setdefault((ln[0], ln[2]), ln); break
    first = None; pick = None
    for born in range(n, max(n - 24, 60), -1):
        for N in (210, 120, 60):
            if born < N: continue
            U, D = side_line(tf, True, born, N), side_line(tf, False, born, N)
            if U is None or D is None or not named(tf, U, D, born): continue
            if first is None: first = (U, D)
            left = max(U[0], D[0])
            if all(sum(k >= left for k in (x[0], x[2], *x[4])) >= 1 for x in (U, D)): pick = (U, D); break
        if pick: break
    pick = pick or first
    if pick:
        for sg, ln in zip((1, -1), pick): got[sg][(ln[0], ln[2])] = ln
    return [(sg, a, b, (a, ln[1], ln[3])) for sg in (1, -1) for (a, b), ln in got[sg].items()]


def born5(tf, born):
    return int(np.searchsorted(E5, END[tf][born - 1], "right"))


def shape_chunk(z0, z1):
    rows = []; cache = {}
    for iw in range(z0, z1):
        if not (P0 < E5[iw] <= P1): continue
        for tf in ("M15", "M5"):
            n = int(NAT[tf][iw])
            if n < 5: continue
            if (tf, "s") not in cache or cache[(tf, "s")][0] != n: cache[(tf, "s")] = (n, slant_lines(tf, n), neck_lines(tf, n))
            _, slants, necks = cache[(tf, "s")]
            cand = [("1", sg, a, b, ln, ("斜め", tf, sg, a, b)) for sg, a, b, ln in slants] + [(t, sg, a, b, (a, px, 0.0), key) for sg, t, a, b, px, key in necks]
            for t, sg, a, b, ln, key in cand:
                bz = born5(tf, b + 3)
                if bz > iw or not sg * (C5[iw] - (ln[1] + ln[2] * (PREV[tf][iw] - ln[0]))) > 0: continue
                nn = None if ln[2] == 0 else PREV[tf]
                st, brk, _ = state(nn, bz, sg, ln, iw)
                if brk != iw or st == "none": continue
                r = follow(tf, bz, sg, ln, tf, iw)
                if r: rows.append(row(type=t, tf=tf, sg=sg, brk=iw, back=r[0], touch=r[1], a=a, b=b, ln=ln, key=key))
    return rows


def run(mode, i, n, secs):
    t0 = time.time()
    if mode == "level": todo = [(f"L{c:05d}", c) for c in range(0, len(LV), 60)]
    else: todo = [(f"P{c:06d}", c) for c in range(0, N5, 2000)]
    done = 0
    for name, c in todo[i::n]:
        f = W / f"{name}.pkl"
        if f.exists(): continue
        if time.time() - t0 > secs: break
        if mode == "level":
            ks = range(c, min(c + 60, len(LV))); step = 1
        else: ks = range(c, min(c + 2000, N5), 200); step = 200
        part = W / f"{name}.part"
        nxt, rows = pickle.loads(part.read_bytes()) if part.exists() else (c, [])
        for k in ks:                                                    # 途中を控える(止まっても続きから)
            if k < nxt: continue
            STRONGZ.clear(); LS.clear()
            rows += level_one(k) if mode == "level" else shape_chunk(k, min(k + step, N5))
            part.write_bytes(pickle.dumps((k + step, rows)))
            if time.time() - t0 > secs + 10: return print(mode, i, "途中", name, k, flush=True)
        f.write_bytes(pickle.dumps(rows)); done += 1
        print(name, len(rows), round(time.time() - t0), flush=True)
    print(mode, i, "残り", sum(not (W / f"{x}.pkl").exists() for x, _ in todo[i::n]), "全", len(todo[i::n]))


if __name__ == "__main__":
    m = sys.argv[1]
    if m in ("level", "shape"): run(m, int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    elif m == "size": print("levels", len(LV), "M5", N5)


# ---------------- まとめ(場面)と照らし。表を読むのはここから下だけ ----------------
def ts(t): return str(t.astype("datetime64[m]"))


def join():
    rows = [r for f in sorted(W.glob("[LP]*.pkl")) for r in pickle.loads(f.read_bytes())]
    val = lambda r, j: r["ln"][1] if r["ln"][2] == 0 else r["ln"][1] + r["ln"][2] * (PREV[r["tf"]][j] - r["ln"][0])
    for r in rows:
        tf, sg, t = r["tf"], r["sg"], r["type"]
        r["tab"] = "R" if HALF[0] < E5[r["brk"]] <= HALF[1] else "X"
        r["side"] = "買い" if sg > 0 else "売り"
        r["T"], r["back_t"], r["touch_t"] = ts(E5[r["brk"]]), ts(E5[r["back"]]), ts(E5[r["touch"]])
        r["a_t"], r["b_t"] = ts(END[tf][r["a"]]), ts(END[tf][r["b"]])
        col = 1 if (t == "4" and r["key"][2] > 0) or (t == "1" and sg > 0) or (t in "23" and sg < 0) else 2
        r["a_px"], r["b_px"] = round(float(ARR[tf][col][r["a"]]), 3), round(float(ARR[tf][col][r["b"]]), 3)
        r["px"] = round(float(val(r, r["brk"])), 3)
        # 場面の時刻に線を読み直した戻りの足(代表の線を選ぶ時の差)
        ln = r["ln"]; flat = t == "4"
        born = r["brk"] if flat else born5(tf, r["b"] + 3)
        st, _b, touch = state(None if ln[2] == 0 else PREV[tf], born, sg, ln, r["back"])
        r["gap"] = float("inf") if touch < 0 else round(abs(float((L5 if sg > 0 else H5)[touch]) - float(val(r, touch))), 6)
    scenes = {}
    for r in sorted(rows, key=lambda r: (r["tab"], r["brk"], r["sg"])): scenes.setdefault((r["tab"], r["back_t"], r["side"]), []).append(r)
    TFUP = dict(H4=0, H1=1, M15=2, M5=3); RK = {"1": 0, "2": 1, "3": 1, "4": 2}
    out = {}
    for k, g in scenes.items():
        gap = {r["key"]: r["gap"] for r in g}
        rep = min(g, key=lambda r: (RK[r["type"]], gap[r["key"]], TFUP[r["tf"]], r["px"], r["a_t"], r["b_t"], r["type"]))
        first = min((r for r in g if r["key"] == rep["key"]), key=lambda r: (r["touch"], r["brk"]))
        out[k] = dict(rep=first, rows=g)
    (W / "mine.pkl").write_bytes(pickle.dumps((rows, out)))
    print("行", len(rows), "場面", len(out), {t: sum(k[0] == t for k in out) for t in "RX"})


def cmp():
    import pandas as pd
    rd = lambda n: pd.read_csv(H / "tables" / n, comment="#", dtype=str, keep_default_na=False)
    rows, mine = pickle.loads((W / "mine.pkl").read_bytes())
    NAME = dict(halfyear="R", **{"2y_extra": "X"})
    tk = lambda tab, T, side, typ, tf, a, b, px: (tab, T, side, typ, tf, a, b, px if typ == "4" else "")
    want = {}; byline = {}
    for n, tab in NAME.items():
        L = rd(f"scene_lines_{n}.csv"); q = L[L.after_outcome == "戻って返した"]
        for r in q.itertuples():
            want[tk(tab, r.time_utc, r.side, r.type, r.tf, r.a_t, r.b_t, float(r.line_px))] = r
            byline.setdefault((tab, r.after_back_t, r.side, r.line_id), []).append(r)
    got = {tk(r["tab"], r["T"], r["side"], r["type"], r["tf"], r["a_t"], r["b_t"], r["px"]): r for r in rows}
    onlyT, onlyM = sorted(set(want) - set(got)), sorted(set(got) - set(want))
    diff = {}
    for k in set(want) & set(got):
        w, g = want[k], got[k]
        for c, a, b in (("返しの時刻", w.after_back_t, g["back_t"]), ("戻りの時刻", w.after_touch_t, g["touch_t"]), ("線の値段", float(w.line_px), g["px"]), ("a の値", float(w.a_px), g["a_px"]), ("b の値", float(w.b_px), g["b_px"])):
            if a != b and not (isinstance(a, float) and abs(a - b) < 2e-3): diff.setdefault(c, []).append((k, a, b))
    print(f"[行] 表 {len(want)} 文 {len(got)} 両方 {len(set(want) & set(got))} 表だけ {len(onlyT)} 文だけ {len(onlyM)}", {c: len(v) for c, v in diff.items()})
    by = lambda ks: {t: sum(k[3] == t for k in ks) for t in "1234"}
    print("表だけ 種類別", by(onlyT), onlyT[:6]); print("文だけ 種類別", by(onlyM), onlyM[:6])
    for c, v in diff.items(): print(c, v[:3])
    # 場面
    S = {}
    for n, tab in NAME.items():
        X = rd(f"items45_{n}.csv.gz")
        for x in X.itertuples():
            g = sorted(byline[(tab, x.time_utc, x.side, x.rep_line_id)], key=lambda r: (r.after_touch_t, r.time_utc))[0]
            S[x.id] = (tab, x.time_utc, x.side, g)
    wk = {(v[0], v[1], v[2]): (i, v[3]) for i, v in S.items()}
    onlyT = sorted(wk[k][0] for k in set(wk) - set(mine)); onlyM = sorted(set(mine) - set(wk))
    bad = dict(代表の線=[], 戻りの時刻=[], 値段=[])
    for k in set(wk) & set(mine):
        i, w = wk[k]; g = mine[k]["rep"]
        same = (w.type, w.tf, w.a_t, w.b_t) == (g["type"], g["tf"], g["a_t"], g["b_t"])
        if not same: bad["代表の線"].append((i, (w.type, w.tf, w.a_t, w.b_t), (g["type"], g["tf"], g["a_t"], g["b_t"])))
        if w.after_touch_t != g["touch_t"]: bad["戻りの時刻"].append((i, w.after_touch_t, g["touch_t"]))
        if abs(float(w.line_px) - g["px"]) >= 2e-3: bad["値段"].append((i, w.line_px, g["px"]))
    print(f"[場面] 表 {len(wk)} 文 {len(mine)} 表だけ {len(onlyT)} 文だけ {len(onlyM)}", {c: len(v) for c, v in bad.items()})
    print("表だけ", onlyT[:8]); print("文だけ", onlyM[:8])
    for c, v in bad.items(): print(c, sorted(v)[:4])
    # 形 e2 の元
    M = rd("step_dw7_main.csv.gz"); M = M[M["形"] == "e2"]
    sc = pickle.loads((S_ / "scenes.pkl").read_bytes())
    res = dict(場面が無い=[], 戻りの時刻=[], 線の値=[])
    for i in M.id:
        tab, T, side, w = S[i]; m = mine.get((tab, T, side))
        if m is None: res["場面が無い"].append(i); continue
        g = m["rep"]
        if g["touch_t"] != w.after_touch_t: res["戻りの時刻"].append(i)
        if i in sc:
            v = sc[i]; j = v["a"] + np.arange(len(v["line"]))
            mv = np.full(len(j), g["ln"][1]) if g["ln"][2] == 0 else g["ln"][1] + g["ln"][2] * (PREV[g["tf"]][j] - g["ln"][0])
            if np.abs(mv - v["line"]).max() >= 2e-3: res["線の値"].append((i, round(float(np.abs(mv - v["line"]).max()), 3)))
        elif abs(float(w.line_px) - g["px"]) >= 2e-3: res["線の値"].append((i, w.line_px, g["px"]))
    print("[e2 の元]", len(M), "線の値を足ごとに比べた", sum(i in sc for i in M.id), {c: len(v) for c, v in res.items()}, {c: v[:6] for c, v in res.items()})
    pd.DataFrame([dict(場所="行・表だけ", key=str(k)) for k in sorted(set(want) - set(got))] + [dict(場所="行・文だけ", key=str(k)) for k in sorted(set(got) - set(want))]
                 + [dict(場所="場面・" + c, key=str(x)) for c, v in bad.items() for x in sorted(v)] + [dict(場所="場面・表だけ", key=x) for x in onlyT] + [dict(場所="場面・文だけ", key=str(x)) for x in onlyM],
                 columns=["場所", "key"]).to_csv(H / "notes/FZ6_diff.csv", index=False, encoding="utf-8-sig")


S_ = S
if __name__ == "__main__" and sys.argv[1] in ("join", "cmp"):
    join() if sys.argv[1] == "join" else cmp()
