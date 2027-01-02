"""Detector A: faithful port of the old app's wave recognition
(patterns.detect_swings lookback 3 -> waveform_encoder zigzag 0.8 ATR / gap 3 / max 12 / developing pivot ->
64-point normalisation -> 15 templates, unbanded DTW, score = max(0, 1-2*dtw), 0.70/0.82 -> positional part map
-> wave_derived_lines), scales 30/100/300/1000. Numpy instead of pandas; DTW in C (same operation order)."""
import numpy as np

import cwave
from events import PatternEvent
from templates_old import ALL_TEMPLATES

SCALES = (30, 100, 300, 1000)
STRONG, CAND = 0.82, 0.70
_GRID = np.linspace(0.0, 1.0, 64)
TM = np.ascontiguousarray([np.interp(_GRID, [p[0] for p in t.points], [p[1] for p in t.points])
                           for t in ALL_TEMPLATES])
KINDS = []
for _t in ALL_TEMPLATES:
    if _t.kind not in KINDS:
        KINDS.append(_t.kind)
KIDX = [[i for i, t in enumerate(ALL_TEMPLATES) if t.kind == k] for k in KINDS]
FAM = {"double_top": "double_top", "double_bottom": "double_bottom", "head_and_shoulders": "head_and_shoulders",
       "inverse_head_and_shoulders": "inverse_head_and_shoulders", "ascending_triangle": "triangle_asc",
       "descending_triangle": "triangle_desc", "symmetric_triangle": "triangle_sym"}
PARTMAP = {"first_top": "T1", "second_top": "T2", "first_bottom": "T1", "second_bottom": "T2",
           "neckline_trough": "NL", "neckline_peak": "NL", "left_shoulder": "LS", "head": "H",
           "right_shoulder": "RS", "neckline_left_trough": "N1", "neckline_right_trough": "N2",
           "neckline_left_peak": "N1", "neckline_right_peak": "N2"}


class Prep:
    """Window-independent parts of detect_swings (max/min/prominence conditions, lookback 3)."""

    def __init__(self, b, lb=3):
        h, l, c = b.h, b.l, b.c
        n = len(h)
        self.h, self.l, self.c = h, l, c
        isH = np.zeros(n, bool)
        isL = np.zeros(n, bool)
        promH = np.zeros(n)
        promL = np.zeros(n)
        if n >= 2 * lb + 1:
            wh = np.lib.stride_tricks.sliding_window_view(h, 2 * lb + 1)
            wl = np.lib.stride_tricks.sliding_window_view(l, 2 * lb + 1)
            mx, mn = wh.max(1), wl.min(1)
            m = slice(lb, n - lb)
            isH[m] = (h[m] == mx) & (h[m] - np.maximum(h[lb - 1:n - lb - 1], h[lb + 1:n - lb + 1]) >= 0)
            isL[m] = (l[m] == mn) & (np.minimum(l[lb - 1:n - lb - 1], l[lb + 1:n - lb + 1]) - l[m] >= 0)
            promH[m] = h[m] - mn
            promL[m] = mx - l[m]
        self.iH, self.iL = np.flatnonzero(isH), np.flatnonzero(isL)
        self.pH, self.pL = promH[self.iH], promL[self.iL]
        pc = np.r_[c[0], c[:-1]] if n else c
        self.tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))


def swings(pr, s, e, lb=3, min_prom=0.3):
    """Confirmed swings of window [s, e): list of (window index, price, kind), highs before lows on ties."""
    n = e - s
    if n < 2 * lb + 1:
        return []
    lo, hi = s + lb, e - lb
    a0, a1 = np.searchsorted(pr.iH, (lo, hi))
    b0, b1 = np.searchsorted(pr.iL, (lo, hi))
    idxH, idxL = pr.iH[a0:a1], pr.iL[b0:b1]
    # window ATR (first bar of the window has no previous close)
    tr_w = pr.tr[s:e].copy()
    tr_w[0] = pr.h[s] - pr.l[s]
    atr = _ewm_atr_fast(tr_w)  # pandas ewm(alpha=1/14, adjust=False, min_periods=14)
    out = []
    for idx, prom, kind, src in ((idxH, pr.pH[a0:a1], "H", pr.h), (idxL, pr.pL[b0:b1], "L", pr.l)):
        av = atr[idx - s]
        thr = np.maximum(min_prom * np.where(np.isnan(av), 0.0, av), 1e-9)
        for i in idx[prom >= thr].tolist():
            out.append((i - s, float(src[i]), kind))
    out.sort(key=lambda x: x[0])  # stable: H before L on the same bar, as in the old merge
    return out


_POW = (1 - 1 / 14) ** np.arange(4096)


def _ewm_atr_fast(tr_w):
    n = len(tr_w)
    a = 1 / 14
    x = tr_w * a
    x[0] = tr_w[0]
    v = np.convolve(x, _POW[:n])[:n]
    v[:13] = np.nan
    return v


def zigzag(merged, atr, rev=0.8, gap=3):
    if not merged:
        return []
    thr = max(0.0, rev * atr)
    kept = [merged[0]]
    for sw in merged[1:]:
        i, p, k = sw
        pi, pp, pk = kept[-1]
        more = (k == "H" and p > pp) or (k == "L" and p < pp)
        if i - pi < gap:
            if k == pk and more:
                kept[-1] = sw
            continue
        if abs(p - pp) < thr and k != pk:
            continue
        if k == pk:
            if more:
                kept[-1] = sw
            continue
        kept.append(sw)
    return kept


def encode(pr, s, e):
    """(pivots [(window idx, price, kind)], atr) or (None, atr) like encode_wave_skeleton."""
    n = e - s
    if n < 15:
        return None, None
    tr14 = pr.tr[e - 14:e].copy()
    if n == 14:
        tr14[0] = pr.h[s] - pr.l[s]
    atr = float(tr14.sum() / 14)
    if not np.isfinite(atr) or atr <= 0:
        return None, atr
    merged = swings(pr, s, e)
    if len(merged) < 2:
        return None, atr
    kept = zigzag(merged, atr)
    if len(kept) > 12:
        kept = kept[-12:]
    if len(kept) < 2:
        return None, atr
    piv = list(kept)
    li, lp, lk = kept[-1]
    after = s + li + 1
    if after < e:
        thr = 0.8 * atr
        if lk == "L":
            j = after + int(np.argmax(pr.h[after:e]))
            if pr.h[j] - lp >= thr:
                piv.append((j - s, float(pr.h[j]), "H"))
        else:
            j = after + int(np.argmin(pr.l[after:e]))
            if lp - pr.l[j] >= thr:
                piv.append((j - s, float(pr.l[j]), "L"))
    return piv, atr


def normalise(piv):
    xs = np.array([p[0] for p in piv], float)
    ys = np.array([p[1] for p in piv], float)
    lo, hi = ys.min(), ys.max()
    if hi <= lo:
        n = len(piv)
        return np.array([0.0 if n == 1 else i / (n - 1) for i in range(n)]), np.full(n, 0.5)
    x = (xs - xs[0]) / max(1, xs[-1] - xs[0])
    y = (ys - lo) / (hi - lo)
    t = np.linspace(x[0], x[-1], 64)
    return t, np.interp(t, x, y)


def scores(piv):
    """Score of every template; returns (per-kind best (score, template index), dtw)."""
    x, y = normalise(piv)
    if x[0] == x[-1]:
        a = np.full(64, y[-1])
    else:
        a = np.ascontiguousarray(np.interp(np.linspace(x[0], x[-1], 64), x, y))
    sc = np.maximum(0.0, 1.0 - 2.0 * cwave.dtw_all(a, TM))
    best = []
    for idx in KIDX:
        k = idx[0]
        for i in idx[1:]:
            if sc[i] > sc[k]:
                k = i
        best.append((float(sc[k]), k))
    return best


def status_of(ti, piv, score):
    t = ALL_TEMPLATES[ti]
    if score < CAND:
        return "not_matched"
    parts = t.required_parts
    if len(piv) < min(4, len(parts)):
        return "forming"
    if "breakout" in parts:
        last = piv[-1]
        prior = [p[1] for p in piv[:-1]]
        if t.side_bias == "BUY":
            return "neckline_broken" if last[2] == "H" and prior and last[1] > max(prior) else "forming"
        if t.side_bias == "SELL":
            return "neckline_broken" if last[2] == "L" and prior and last[1] < min(prior) else "forming"
    return "forming"


def map_parts(ti, piv):
    t = ALL_TEMPLATES[ti]
    idx = [p[0] for p in piv]
    lo, span = idx[0], max(1, idx[-1] - idx[0])
    return {name: min(idx, key=lambda v: abs(v - (lo + px * span))) for name, (px, _) in
            zip(t.required_parts, t.points)}


def top_match(piv, cache=None):
    """(score, template index, status) of the first-ranked family."""
    if cache is not None:
        key = tuple(piv)
        r = cache.get(key)
        if r is not None:
            return r
    best = scores(piv)
    k = 0
    for i in range(1, len(best)):
        if best[i][0] > best[k][0]:
            k = i
    sc, ti = best[k]
    second = sorted((v[0] for v in best), reverse=True)[1]
    r = (sc, ti, status_of(ti, piv, sc), second)
    if cache is not None:
        cache[key] = r
    return r


def lines(kind, side_bias, parts, price, atr):
    """wave_derived_lines: (neckline, stop, target) from mapped part prices (None where absent)."""
    g = lambda n: price.get(parts.get(n))
    nl = sl = tp = None
    if kind in ("double_bottom", "double_top"):
        s = 1 if kind == "double_bottom" else -1
        b1, b2 = g("first_bottom" if s > 0 else "first_top"), g("second_bottom" if s > 0 else "second_top")
        nl = g("neckline_peak" if s > 0 else "neckline_trough")
        if b2 is not None:
            sl = b2 - s * max(atr * 0.30, 0.0)
        v = [x for x in (b1, b2) if x is not None]
        if nl is not None and v:
            base = min(v) if s > 0 else max(v)
            tp = nl + (nl - base)
    elif kind in ("head_and_shoulders", "inverse_head_and_shoulders"):
        s = -1 if kind == "head_and_shoulders" else 1
        head, rs = g("head"), g("right_shoulder")
        suf = "trough" if s < 0 else "peak"
        nl = g("neckline_left_" + suf)
        if nl is None:
            nl = g("neckline_right_" + suf)
        anchor = rs if rs is not None else head
        if anchor is not None:
            sl = anchor - s * max(atr * 0.30, 0.0)
        if nl is not None and head is not None:
            tp = nl - (head - nl) if s < 0 else nl + (nl - head)
    else:
        up = [x for x in (g(f"upper_anchor_{i}") for i in (1, 2, 3)) if x is not None]
        lw = [x for x in (g(f"lower_anchor_{i}") for i in (1, 2, 3)) if x is not None]
        nl = g("breakout")
        if up and lw:
            sl = (max(up) + min(lw)) / 2.0
            w = max(up) - min(lw)
            if side_bias == "BUY" and nl is not None:
                tp = nl + w
            elif side_bias == "SELL" and nl is not None:
                tp = nl - w
    return nl, sl, tp


def make_event(b, s, piv, atr, ti, score, t, scale, thr):
    tp = ALL_TEMPLATES[ti]
    parts = map_parts(ti, piv)
    price = {p[0]: p[1] for p in piv}
    nl, sl, tg = lines(tp.kind, tp.side_bias, parts, price, atr)
    fam = FAM.get(tp.kind, tp.kind)
    named = {}
    for name, idx in parts.items():
        key = PARTMAP.get(name)
        if name.startswith("upper_anchor_"):
            key = "H" + name[-1]
        elif name.startswith("lower_anchor_"):
            key = "L" + name[-1]
        if key is None:
            key = name
        named[key] = (s + idx, price[idx])
    side = {"BUY": 1, "SELL": -1}.get(tp.side_bias, 0)
    nlv = nl if nl is not None else np.nan
    height = abs(tg - nlv) if tg is not None and nl is not None else np.nan
    e = PatternEvent("A%d" % round(thr * 100), b.pair, b.tf, scale, fam, side, named, nlv, 0.0,
                     height, max(1, piv[-1][0] - piv[0][0]), atr, score,
                     {"template": tp.template_id}, "BROKEN", t, t, None, None,
                     np.nan if sl is None else sl, np.nan if tg is None else tg)
    return e


def detect(b, scales=SCALES, thrs=(STRONG, CAND), pr=None, start=14, retest=False, stats=None, cache=None, shape_only=None):
    """BROKEN events: first bar where (top family, score>=thr, status neckline_broken) starts."""
    pr = pr or Prep(b)
    n = len(b)
    cache = {} if cache is None else cache
    out = {thr: [] for thr in thrs}
    for sc in scales:
        prev = {thr: None for thr in thrs}
        hist = [] if stats is not None else None
        for t in range(start, n):
            s = max(0, t + 1 - sc)
            piv, atr = encode(pr, s, t + 1)
            if piv is None:
                for thr in thrs:
                    prev[thr] = None
                if hist is not None:
                    hist.append(None)
                continue
            score, ti, st, second = top_match(piv, cache)
            kind = ALL_TEMPLATES[ti].kind
            if hist is not None:
                hist.append((score, second, kind))
            for thr in thrs:
                cur = kind if (score >= thr and st == "neckline_broken") else None
                if cur is not None and cur != prev[thr]:
                    out[thr].append(make_event(b, s, piv, atr, ti, score, t, sc, thr))
                prev[thr] = cur
            if shape_only is not None:  # extra (not in the design): candidate shape regardless of status
                cur = kind if score >= STRONG else None
                if cur is not None and cur != prev.get("s"):
                    shape_only.append(make_event(b, s, piv, atr, ti, score, t, sc, STRONG))
                prev["s"] = cur
        if stats is not None:
            stats[sc] = hist
        if len(cache) > 300000:
            cache.clear()
    if retest:
        from trade_util import old_retest
        for v in out.values():
            for e in v:
                old_retest(e, b)
    return out
