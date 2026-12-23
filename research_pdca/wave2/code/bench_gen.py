"""Synthetic charts with known answers. Skeleton -> candle idea reused from research_pdca/wave2/vision/generate.py
(not edited). Levels are in pattern-height units; each series has a 100-bar flat noise warm-up (for ATR)."""
import numpy as np

import w2data
from events import FAMILIES, REVERSAL

WARM = 100
WIDTHS = (30, 60, 120, 240)
NOISES = (0.5, 1.0, 1.5, 2.0)
NEG_TYPES = ("N1", "N2", "N3", "N4", "N5", "N6")
CONTROLS = ("random_walk", "drift", "shuffled")
N_CELL = 200
N_CONTROL = 400
EVAL_LEN = 120
PIP = 0.0001


def candles(rng, sk, turns, noise, k_amp=1.0):
    """sk: [(bar, level)]; turns: {bar: +1 peak / -1 trough}. k_amp shrinks the levels but not the noise (N4)."""
    N = sk[-1][0] + 1
    o, h, l, c = (np.zeros(N) for _ in range(4))
    prev = sk[0][1] * k_amp
    step = np.median([abs(b[1] - a[1]) / max(1, b[0] - a[0]) for a, b in zip(sk, sk[1:])])
    for k, ((i0, p0), (i1, p1)) in enumerate(zip(sk, sk[1:])):
        n, amp = i1 - i0, abs(p1 - p0)
        sig = noise * min(.17, max(.06, .40 * amp / np.sqrt(n))) * rng.uniform(.8, 1.25)
        q0, q1 = p0 * k_amp, p1 * k_amp
        w = np.r_[0, np.cumsum(rng.standard_t(5, n) * sig * .8)] * (k_amp ** 0.5 if k_amp < 1 else 1)
        path = q0 + (q1 - q0) * np.arange(n + 1) / n + w - w[-1] * np.arange(n + 1) / n
        lo = -np.inf if k_amp < 1 else q0 if turns.get(i0) == -1 else q1 if turns.get(i1) == -1 else -np.inf
        hi = np.inf if k_amp < 1 else q0 if turns.get(i0) == 1 else q1 if turns.get(i1) == 1 else np.inf
        m = min(1.0, k_amp * 2)  # clamp margins shrink with the pattern
        for t in range(0 if k == 0 else 1, n + 1):
            i = i0 + t
            cl = path[t] + rng.normal(0, .35 * sig)
            if cl > hi - .03 * m:
                cl = hi - .03 * m - min(.6 * (cl - hi + .03 * m), .12 * m) - rng.uniform(0, .02 * m)
            if cl < lo + .03 * m:
                cl = lo + .03 * m + min(.6 * (lo + .03 * m - cl), .12 * m) + rng.uniform(0, .02 * m)
            op = prev + rng.normal(0, .15 * sig)
            op = min(max(op, lo + .015 * m), hi - .015 * m)
            wick = .6 * sig + .3 * step
            top = max(op, cl) + rng.exponential(wick * .6)
            bot = min(op, cl) - rng.exponential(wick * .6)
            top = max(op, cl, min(top, hi - rng.uniform(.01, .04) * m))
            bot = min(op, cl, max(bot, lo + rng.uniform(.01, .04) * m))
            o[i], h[i], l[i], c[i], prev = op, top, bot, cl, cl
    d = dict(sk)
    for i, s in (turns.items() if k_amp >= 1 else ()):
        p = d[i] * k_amp
        m = .03 * min(1.0, k_amp * 2)
        if s == 1:
            h[i] = p
            c[i], o[i] = min(c[i], p - m), min(o[i], p - m)
        else:
            l[i] = p
            c[i], o[i] = max(c[i], p + m), max(o[i], p + m)
        h[i], l[i] = max(h[i], o[i], c[i]), min(l[i], o[i], c[i])
    return np.array([o, h, l, c])


def _skeleton(rng, family, W, neg=None):
    """-> sk, named points {name: bar}, neck (a, b) in units, height, break side, flip."""
    u = rng.uniform
    N = 3 * W + 40
    f = int(round(1.5 * W))
    ratio = float(np.exp(u(np.log(.5), np.log(2))))
    w = int(rng.integers(4, 8)) if neg == "N3" else W
    tri = family.startswith("triangle")
    if not tri:
        flip = family in ("double_bottom", "inverse_head_and_shoulders")
        if family.startswith("double"):
            t2v = 1.0 + u(-.15, .15) * (1 if neg != "N2" else 0)
            if neg == "N2":
                t2v = 1.0 - u(.5, .8)
            nl = f + max(1, int(round(w * ratio / (1 + ratio))))
            t2 = max(nl + 1, f + w)
            body = [("T1", f, 1.0), ("NL", nl, 0.0), ("T2", t2, t2v)]
            if neg == "N6":
                g = t2 - nl
                body = [body[0], body[1], ("x1", nl + int(g * .35), .45), ("x2", nl + int(g * .68), -.25), body[2]]
            neck = (0.0, 0.0)
            first, height = 1.0, 1.0
        else:
            sh = u(.55, .68)
            hdv = u(1.15, 1.35)
            a1, a2 = u(-.04, .04), u(-.04, .04)
            rs_v = sh + u(-.07, .07)
            if neg == "N2":
                sh = hdv - .25
                rs_v = sh - u(.5, .8) * hdv
            hd = f + max(2, int(round(w * ratio / (1 + ratio))))
            rs = max(hd + 2, f + w)
            n1 = f + max(1, int(round((hd - f) * u(.4, .6))))
            n2 = hd + max(1, int(round((rs - hd) * u(.4, .6))))
            body = [("LS", f, sh), ("N1", n1, a1), ("H", hd, hdv), ("N2", n2, a2), ("RS", rs, rs_v)]
            if neg == "N6":
                g = rs - n2
                body = body[:4] + [("x1", n2 + int(g * .35), .45), ("x2", n2 + int(g * .68), -.3), body[4]]
            b = (a2 - a1) / (n2 - n1)
            neck = (a1 - b * n1, b)
            first, height = sh, hdv - (neck[0] + neck[1] * hd)
        last = body[-1][1]
        br = last + max(3, int(round(w * u(.25, .45))))
        br = min(br, N - 3)
        brv = neck[0] + neck[1] * br - .05
        tail = [(br, brv), (N - 1, brv - u(.45, .85))]
        side = -1
    else:
        sym = family == "triangle_sym"
        lv = [1.0, -.5, .75, -.25, .52, -.02] if sym else [1.0, -.3, 1.0, .12, 1.0, .5]
        flip = family == "triangle_desc" or (sym and u(0, 1) < .5)
        step = w / 5
        bars = [f] + [f + int(round(step * k + u(-.12, .12) * step)) for k in range(1, 5)] + [f + w]
        body = [(n, x, v + u(-.025, .025)) for n, x, v in zip(("H1", "L1", "H2", "L2", "H3", "L3"), bars, lv)]
        height = lv[0] - lv[1]
        br = f + w + max(3, int(round(w * u(.12, .2))))
        if sym:
            fit = np.polyfit(bars[0::2], [body[k][2] for k in (0, 2, 4)], 1)
            neck = (float(fit[1]), float(fit[0]))
        else:
            neck = (1.0, 0.0)
        brv = neck[0] + neck[1] * br + .08
        tail = [(br, brv), (N - 1, brv + u(.5, .9))]
        first, side = 1.0, 1
    R = u(.3, .8) * height if neg == "N1" else u(2.0, 4.0) * height
    s = first - R
    a, b_ = int(f * .38), int(f * .66)
    if neg == "N5":
        prior = [(0, s), (int(f * .35), first + u(.6, 1.2)), (int(f * .7), s)]
    else:
        prior = [(0, s), (a, s + R * u(.5, .6)), (b_, s + R * u(.25, .35))]
    sk = prior + [(x, v) for _, x, v in body] + tail
    return sk, {n: x for n, x, _ in body if not n.startswith("x")}, neck, height, side, flip


def make(seed, family, W, noise, neg=None):
    rng = np.random.default_rng(seed)
    sk, names, neck, height, side, flip = _skeleton(rng, family, W, neg)
    start = sk[0][1]
    sk = [(0, start)] + [(b + WARM, v) for b, v in sk]
    names = {n: b + WARM for n, b in names.items()}
    neck = (neck[0] - neck[1] * WARM, neck[1])
    turns = {}
    for i in range(1, len(sk) - 1):
        d0, d1 = sk[i][1] - sk[i - 1][1], sk[i + 1][1] - sk[i][1]
        if d0 * d1 < 0:
            turns[sk[i][0]] = 1 if d0 > 0 else -1
    k_amp = 1.0
    state = rng.bit_generator.state
    ohlc = candles(rng, sk, turns, noise)
    if neg == "N4":
        target = rng.uniform(.8, 1.5)
        k_amp = 0.3
        for _ in range(3):
            rng.bit_generator.state = state
            ohlc = candles(rng, sk, turns, noise, k_amp)
            tr = ohlc[1] - ohlc[2]
            k_amp = min(1.0, k_amp * target * float(np.mean(tr[WARM:])) / (height * k_amp))
        rng.bit_generator.state = state
        ohlc = candles(rng, sk, turns, noise, k_amp)
    if flip:
        o, h, l, c = ohlc
        ohlc = np.array([-o, -l, -h, -c])
        neck = (-neck[0], -neck[1])
        side = -side
    unit = rng.uniform(35, 75) * PIP
    base = 1.10 - float(ohlc.mean()) * unit
    px = np.round(base + ohlc * unit, 5)
    neck = (base + neck[0] * unit * k_amp if not flip else base + neck[0] * unit * k_amp, neck[1] * unit * k_amp)
    bars = w2data.Bars(px[0], px[1], px[2], px[3], 1_600_000_000 + 3600 * np.arange(px.shape[1]))
    parts = {}
    for n, i in names.items():
        is_high = turns.get(i, 1) * (-1 if flip else 1) > 0
        key = n
        if family.startswith("triangle") and flip:
            key = {"H": "L", "L": "H"}[n[0]] + n[1:]
        parts[key] = (int(i), float(px[1 if is_high else 2][i]))
    last = max(v[0] for v in parts.values())
    brk = None
    for i in range(last + 1, px.shape[1]):
        if side * (px[3][i] - (neck[0] + neck[1] * i)) > 0:
            brk = i
            break
    xs = [v[0] for v in parts.values()]
    key = {"family": family, "parts": parts, "neck": neck, "break": brk, "height": float(height * unit * k_amp),
           "width": max(xs) - min(xs)}
    return bars, key


_POOL = None


def shuffle_pool():
    """Bar shapes (open-prev close, high-open, low-open, close-open) of TRAIN H1, in units of the pair's median range."""
    global _POOL
    if _POOL is None:
        rows = []
        for pair in w2data.PAIRS:
            b = w2data.bars(pair, "H1")
            n = int(np.searchsorted(b.t, 1704067200))  # 2024-01-01
            u = np.median(b.h[:n] - b.l[:n])
            rows.append(np.c_[b.o[1:n] - b.c[:n - 1], b.h[1:n] - b.o[1:n], b.l[1:n] - b.o[1:n],
                              b.c[1:n] - b.o[1:n]] / u)
        _POOL = np.vstack(rows)
    return _POOL


def make_control(seed, kind):
    rng = np.random.default_rng(seed)
    n = WARM + EVAL_LEN
    u = 10 * PIP
    if kind == "shuffled":
        rows = shuffle_pool()[rng.integers(0, len(shuffle_pool()), n)]
        gap, up, dn, body = rows.T
        c = 1.1 + np.cumsum(gap + body) * u
        o = c - body * u
        h, l = o + up * u, o + dn * u
    else:
        sig = 0.7
        d = 0.0 if kind == "random_walk" else rng.choice([-1, 1]) * rng.uniform(.2, .35)
        c = 1.1 + np.cumsum(rng.standard_t(5, n) * sig * .8 + d * sig) * u
        o = np.r_[1.1, c[:-1]] + rng.normal(0, .1, n) * u
        h = np.maximum(o, c) + rng.exponential(.4, n) * u
        l = np.minimum(o, c) - rng.exponential(.4, n) * u
    o, h, l, c = (np.round(x, 5) for x in (o, h, l, c))
    h, l = np.maximum.reduce([h, o, c]), np.minimum.reduce([l, o, c])
    return w2data.Bars(o, h, l, c, 1_600_000_000 + 3600 * np.arange(n)), None


def jobs():
    """(group, family/neg/control, noise, width, seed)."""
    out = []
    ss = w2data.SEED * 100
    k = 0
    for noise in NOISES:
        for W in WIDTHS:
            for i in range(N_CELL):
                out.append(("pos", FAMILIES[i % 7], noise, W, ss + k))
                k += 1
    for neg in NEG_TYPES:
        for noise in NOISES:
            for i in range(N_CELL):
                out.append((neg, REVERSAL[i % 4], noise, WIDTHS[(i // 4) % 4], ss + k))
                k += 1
    for kind in CONTROLS:
        for i in range(N_CONTROL):
            out.append(("ctl", kind, 0.0, 0, ss + k))
            k += 1
    return out


def build(job):
    group, fam, noise, W, seed = job
    if group == "ctl":
        return make_control(seed, fam)
    return make(seed, fam, W, noise, None if group == "pos" else group)
