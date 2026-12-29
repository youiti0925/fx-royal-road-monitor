"""実験 / 観測専用。上位足・構造・線の項目の直した計算。結果(勝ち負け)は一切数えない。
どの関数も「判断の時刻で切った足」だけを受け取る。足の列: t(始まり,日本時間) end(確定,UTC) o h l c。
資料にない数字は ASSUME にまとめた(README の『AI の仮定』と同じ)。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "research_pdca/zone_scenes/code"), str(ROOT / "research_pdca/sheet20/code"), str(ROOT / "scripts")]
import gen                                                # noqa: E402  (read only)
import dow                                                # noqa: E402  (read only: owner direction rule, M166)
from gen import np, pd                                    # noqa: E402

DIR_TF = dict(BIG="H4", SMALL="H1")
ASSUME = dict(
    leg_bars=500,          # 波の向きの足で、波を探す本数。始点が端なら更に遡る(AI)
    leg_full_retrace=.618, # これ以上戻されたら、波は戻した側に入れ替わる(50〜61.8 が普通の戻り、の上限。AI)
    inner_share=.5,        # 波の途中の戻りを数えるのは、そこまでの動きが波の半分以上の時だけ(AI)
    spike_share=.5,        # 波の高さのこれ以上を足 1 本が占めたら、その足は実体で読む(AI)
    spike_min_bars=5,      # 波は最低この本数(AI)
    crisis_atr=3.0,        # 資料の ATR×3。どの ATR・何時間かは資料にない → 4時間足ATR・24時間(AI)
    crisis_hours=24,
    tl_window=dict(H4=(210, 120, 60), D=(150, 60)),   # 斜め線を探す期間。長い期間で線が無ければ短い期間(AI)
    tl_touch_atr=.25, tl_gap=4, tl_local=2,   # 「ある程度近い」・タッチの間隔・タッチは小さな谷(AI)
    band_atr=.25, band_days=dict(H4=60, D=240), round_tol=.20,   # 横線の帯の幅・期間・キリ番の近さ(AI)
    wall_recent_days=5)


# ---------------- bars ----------------
def frames(m1, T):
    """closed W / D / H4 / H1 bars at decision time T (UTC). Only minutes before T are used."""
    m = m1[m1.t < T]
    F = gen.frames(m)
    H1 = F["H1"][F["H1"].end <= T].reset_index(drop=True)
    D, W = gen.daily_weekly(H1)
    D["end"] = D.t + pd.Timedelta("22h"); W["end"] = W.t + pd.Timedelta("4D22h")
    return slice_frames(dict(W=W, D=D, H4=F["H4"], H1=H1), T)


def slice_frames(F, T):
    return {k: v[v.end <= T].reset_index(drop=True) for k, v in F.items()}


# ---------------- K07 / K13 / K14 ----------------
def swings(x):
    """alternating confirmed swings (5 bars each side, same pivots as the owner rule). [(+1 high / -1 low, bar, price)]"""
    T, L = dow.pivots(x); h, l = x.h.values, x.l.values; z = []
    for j in sorted(T | L):
        for kind, S, v in ((1, T, h), (-1, L, l)):
            if j not in S: continue
            if z and z[-1][0] == kind:
                if kind * (v[j] - z[-1][2]) > 0: z[-1] = (kind, j, float(v[j]))
            else: z.append((kind, j, float(v[j])))
    return z


def dir_owner(x):
    """M166 rule, unchanged: -> dict(state +1/-1/0, base = price that must hold, base_bar, flip_bar)."""
    if not len(x): return dict(state=0, base=None, base_bar=-1, flip_bar=-1)
    d = dow.direction(x); st, b, f = (int(d[k][-1]) for k in ("state", "base", "flip"))
    base = None if st == 0 or b < 0 else float((x.l if st > 0 else x.h).iloc[b])
    return dict(state=st, base=base, base_bar=b, flip_bar=f)


def structure(x):
    """K13: HH+HL = up(1), LH+LL = down(-1), mixed or the last pullback swing broken by a close (K14) = range(2), too few = 0."""
    z = swings(x); H = [q for q in z if q[0] == 1]; L = [q for q in z if q[0] == -1]
    if len(H) < 2 or len(L) < 2: return dict(state=0, word="不明", why="山と谷が2つずつない")
    hh = H[-1][2] > H[-2][2]; hl = L[-1][2] > L[-2][2]; c = float(x.c.iloc[-1])
    why = f"山は{'切り上げ' if hh else '切り下げ'}・谷は{'切り上げ' if hl else '切り下げ'}"
    if hh and hl: s = 1 if c >= L[-1][2] else 3
    elif not hh and not hl: s = -1 if c <= H[-1][2] else 3
    else: s = 2
    if s == 3: why += "・最後の" + ("谷を終値で割った" if hh else "山を終値で超えた")
    return dict(state=s, word=WORD[s], why=why)


WORD = {1: "上", -1: "下", 0: "不明", 2: "レンジ(そろわない)", 3: "崩れた"}


def directions(F):
    return {k: dict(owner=dir_owner(F[k]), structure=structure(F[k])) for k in ("W", "D", "H4", "H1")}


# ---------------- K08 ----------------
def higher_tf_gate(dirs, sg, size):
    """D and H4 (owner 2026-12-27 / K11) and, for SMALL, H1 must not be opposite (owner rule). Owner Q3 (D range, H4 one way -> follow H4)
    is NOT applied: what counts as a daily range is not fixed (question for the owner). Weekly is recorded only."""
    tfs = ("D", "H4") + (("H1",) if size == "SMALL" else ())
    against = [k for k in tfs if dirs[k]["owner"]["state"] == -sg]
    return dict(allowed=not against, against=against, weekly_against=dirs["W"]["owner"]["state"] == -sg)


# ---------------- K06 ----------------
def sharp_move(F):
    """largest fall (high then later low) and rise in the last 24 hours, in H4 ATR measured before the window."""
    h1 = F["H1"]; T = h1.end.iloc[-1]
    w = h1[h1.end > T - pd.Timedelta(hours=ASSUME["crisis_hours"])].reset_index(drop=True)
    h4 = F["H4"]; a = gen.atr(h4); n0 = int((h4.end <= T - pd.Timedelta(hours=ASSUME["crisis_hours"])).sum())
    A = float(a[n0 - 1]) if n0 >= 15 else float("nan")

    def move(up):
        best = (0., None, None)
        for j in range(len(w)):
            seg = (w.l if up else w.h).values[:j + 1]; i = int(np.argmin(seg) if up else np.argmax(seg))
            v = (w.h.iat[j] - seg[i]) if up else (seg[i] - w.l.iat[j])
            if v > best[0]: best = (float(v), i, j)
        return best
    fall, rise = move(False), move(True)
    r = dict(atr=A, fall=fall[0], rise=rise[0], fall_atr=fall[0] / A, rise_atr=rise[0] / A)
    big = "fall" if fall[0] >= rise[0] else "rise"
    flag = r[big + "_atr"] >= ASSUME["crisis_atr"]
    r.update(crisis=("急落" if big == "fall" else "急騰") if flag else "なし",
             block=(1 if big == "fall" else -1) if flag else 0)     # block = side that may not enter
    return r


# ---------------- leg (K31 base) ----------------
def _restart(h, l, s, e, up):
    """inside the leg: once a move of at least half the leg has been taken back by 61.8% or more, the leg starts again at that turn."""
    bot = l if up else -h; top = h if up else -l
    while True:
        height = top[e] - bot[s]; peak = bot[s]; hit = None
        for t in range(s + 1, e + 1):
            if peak - bot[s] >= ASSUME["inner_share"] * height and peak - bot[t] >= ASSUME["leg_full_retrace"] * (peak - bot[s]): hit = t; break
            peak = max(peak, top[t])
        if hit is None: return s
        z = next((q for q in range(hit, e + 1) if top[q] > peak), e)
        s2 = hit + int(np.argmin(bot[hit:z + 1]))
        if s2 >= e: return s
        s = s2


def leg(x, N=None):
    """the flow leg a person draws on the direction timeframe: lowest low <-> highest high of the last N bars (M167 'whole rise from the
    bottom'); if more than 61.8% of it has been taken back, the leg is the way back; a leg made by one bar reads that bar by its body."""
    N = N or ASSUME["leg_bars"]
    n = len(x); a = max(0, n - N)
    h, l = x.h.values.copy(), x.l.values.copy(); o, c = x.o.values, x.c.values
    clipped = []
    for _ in range(8):
        while True:
            i_hi = a + int(np.argmax(h[a:n])); i_lo = a + int(np.argmin(l[a:n]))
            S = min(i_hi, i_lo)
            p = max(0, a - N // 4)                         # start cut by the window edge = the move goes on just before it
            cut = a > 0 and S < a + N // 10 and (l[p:a].min() < l[S] if S == i_lo else h[p:a].max() > h[S])
            if not cut: break
            a = p
        up = i_lo < i_hi
        s, e = (i_lo, i_hi) if up else (i_hi, i_lo)
        for _turn in range(8):                            # restart inside the leg, then: mostly retraced -> the leg is the way back
            s = _restart(h, l, s, e, up)
            if e >= n - 1: break
            seg = (l if up else h)[e + 1:n]
            j = e + 1 + int(np.argmin(seg) if up else np.argmax(seg))
            ps, pe = (l[s], h[e]) if up else (h[s], l[e])
            if (pe - (l[j] if up else h[j])) / (pe - ps) < ASSUME["leg_full_retrace"]: break
            s, e, up = e, j, not up
        S, E = (l[s], h[e]) if up else (h[s], l[e])
        rng = h[s:e + 1] - l[s:e + 1]; k = s + int(np.argmax(rng))
        one = rng.max() >= ASSUME["spike_share"] * abs(E - S) or e - s + 1 < ASSUME["spike_min_bars"]
        if not one or k in clipped: break
        h[k], l[k] = max(o[k], c[k]), min(o[k], c[k]); clipped.append(k)
    after = (l if up else h)[e + 1:n]
    deepest = (float(after.min()) if up else float(after.max())) if len(after) else float(E)
    return dict(up=1 if up else -1, s=int(s), e=int(e), S=float(S), E=float(E), deepest=deepest,
                depth=float((E - deepest) / (E - S)) if E != S else 0., one_bar=bool(one), clipped=[int(q) for q in clipped])


# ---------------- K17 / K18 / K22 slanted lines ----------------
def _side_lines(x, sg, A):
    """owner rule M039. sg 1 = support under lows from the lowest low, -1 = resistance over highs from the highest high."""
    low = sg * (x.l if sg > 0 else x.h).values; close = sg * x.c.values; n = len(x); k = ASSUME["tl_local"]; gap = ASSUME["tl_gap"]
    local = [i for i in range(k, n - k) if low[i] <= low[i - k:i + k + 1].min()]
    s0 = int(np.argmin(low)); out = []
    for e in local:
        if e - s0 < 20: continue
        sl = (low[e] - low[s0]) / (e - s0); ln = low[s0] + sl * (np.arange(n) - s0)
        if (close[s0:e + 1] < ln[s0:e + 1] - .001).any(): continue          # no body close through it between the ends
        tc = []
        for i in local:
            if s0 + gap <= i <= e - gap and abs(low[i] - ln[i]) <= ASSUME["tl_touch_atr"] * A and (not tc or i - tc[-1] >= gap): tc.append(i)
        if len(tc) < 2: continue
        br = next((i for i in range(e + 1, n) if close[i] < ln[i]), None)
        out.append(dict(s0=s0, e=e, sl=float(sg * sl), v0=float(sg * low[s0]), touches=tc, broke=br, now=float(sg * ln[n - 1]), slope=float(sl)))
    return out


def trendlines(x, tf):
    """-> {sg: dict(live = steepest unbroken (K18) of the longest period that has one, broken = the most recently broken, period)}."""
    A = float(gen.atr(x)[-1]); res = {}
    for sg in (1, -1):
        live = broken = None; period = None
        for N in ASSUME["tl_window"][tf]:
            off = max(0, len(x) - N); w = x.iloc[off:].reset_index(drop=True)
            c = _side_lines(w, sg, A) if len(w) > 25 else []
            for q in c:
                q.update(s0=q["s0"] + off, e=q["e"] + off, touches=[i + off for i in q["touches"]], broke=None if q["broke"] is None else q["broke"] + off)
            alive = [q for q in c if q["broke"] is None]; dead = [q for q in c if q["broke"] is not None]
            if alive and live is None: live, period = max(alive, key=lambda q: q["slope"]), N
            if dead:
                d = max(dead, key=lambda q: (q["broke"], q["slope"]))
                if broken is None or d["broke"] > broken["broke"]: broken = d
        res[sg] = dict(live=live, broken=broken, period=period)
    return res


# ---------------- K23 horizontal lines ----------------
def pivots_k(x, k):
    h, l = x.h.values, x.l.values; P = []
    for i in range(k, len(x) - k):
        if h[i] >= h[i - k:i + k + 1].max(): P.append((float(h[i]), i))
        if l[i] <= l[i - k:i + k + 1].min(): P.append((float(l[i]), i))
    return P


def levels(F, tf):
    """bands of swing points (highs and lows together) with the 4 filter answers. Grades, does not reject."""
    x = F[tf]; up = {"H4": "D", "D": "W"}[tf]; T = x.end.iloc[-1]
    a = int((x.end <= T - pd.Timedelta(days=ASSUME["band_days"][tf])).sum())
    w = x.iloc[a:].reset_index(drop=True); A = float(gen.atr(x)[-1]); width = ASSUME["band_atr"] * A
    P = sorted(pivots_k(w, 2)); left = list(range(len(P))); out = []; groups = []
    upts = [p for p, _ in pivots_k(F[up], 2 if up == "D" else 1)]
    while left:
        best = None
        for q, i0 in enumerate(left):
            g = []
            for j in left[q:]:
                if P[j][0] - P[i0][0] > width + 1e-9: break
                g.append(j)
            kept = []
            for bar in sorted(P[j][1] for j in g):
                if not kept or bar - kept[-1] >= ASSUME["tl_gap"]: kept.append(bar)
            key = (len(kept), len(g), -P[i0][0])
            if best is None or key > best[0]: best = (key, g, kept)
        _, g, kept = best; gs = set(g); left = [j for j in left if j not in gs]
        groups.append((P[min(g)][0], P[max(g)][0], [P[j][1] for j in g]))
    merged = []                                        # bands closer than one width are one line to the eye (up to 2 widths tall)
    for lo_, hi_, bars in sorted(groups):
        if merged and lo_ - merged[-1][1] <= width and hi_ - merged[-1][0] <= 2 * width: merged[-1] = (merged[-1][0], hi_, merged[-1][2] + bars)
        else: merged.append((lo_, hi_, bars))
    for lo, hi, bars in merged:
        kept = []
        for bar in sorted(bars):
            if not kept or bar - kept[-1] >= ASSUME["tl_gap"]: kept.append(bar)
        if len(kept) < 2: continue
        c = w.c.values[kept[0]:]; side = np.where(c > hi, 1, np.where(c < lo, -1, 0)); side = side[side != 0]
        breaks = int((np.diff(side) != 0).sum())
        mid = (lo + hi) / 2; dr = max(0., max(lo - round(mid), round(mid) - hi))
        f1 = any(lo - width <= p <= hi + width for p in upts)
        out.append(dict(tf=tf, lo=lo, hi=hi, n=len(kept), bars=[a + b for b in kept], breaks=breaks, f1_higher=bool(f1), f2_touch3=len(kept) >= 3,
                        f3_round=bool(dr <= ASSUME["round_tol"]), f4_fresh=breaks < 3))
    for q in out: q["score"] = sum(q[k] for k in ("f1_higher", "f2_touch3", "f3_round", "f4_fresh"))
    return sorted(out, key=lambda q: q["lo"])


# ---------------- K10 wall ahead ----------------
def walls(F, price, sg):
    """nearest D/W swing high OR low ahead (role reversal), also the extreme of the last 5 closed days; and the next round yen."""
    D, W = F["D"], F["W"]; c = []
    for x, name, k in ((D, "日足の山谷", 5), (W, "週足の山谷", 2)):
        c += [(p, name, str(x.t.iloc[i].date())) for p, i in pivots_k(x, k)]
    r = D.iloc[-ASSUME["wall_recent_days"]:]
    c += [(float(r.h.max()), "直近5日の高値", str(r.t.loc[r.h.idxmax()].date())), (float(r.l.min()), "直近5日の安値", str(r.t.loc[r.l.idxmin()].date()))]
    ahead = [q for q in c if sg * (q[0] - price) > 0]
    lvl = min(ahead, key=lambda q: sg * q[0]) if ahead else None
    rn = float(np.floor(price) + 1 if sg > 0 else np.ceil(price) - 1)
    atr = {k: float(gen.atr(F[k])[-1]) for k in ("H1", "H4", "D")}
    out = dict(level=lvl, round=rn, atr=atr)
    for tag, v in (("level", lvl[0] if lvl else None), ("round", rn)):
        out[tag + "_pips"] = None if v is None else round(100 * sg * (v - price), 1)
        for k in atr:
            out[f"{tag}_atr_{k}"] = None if v is None else round(sg * (v - price) / atr[k], 2)
    return out
