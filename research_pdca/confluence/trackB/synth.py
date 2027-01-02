"""random-walk (random sign per trading day, same for all pairs) and planted-trend versions of the M1 data."""
import numpy as np, tb

def random_walk(data, seed):
    rng = np.random.default_rng(seed)
    lo = min(d['tl'][0] // 1440 for d in data.values()); hi = max(d['tl'][-1] // 1440 for d in data.values())
    sign = rng.choice([-1.0, 1.0], size=hi - lo + 1)
    out = {}
    for p, d in data.items():
        s = sign[d['tl'] // 1440 - lo]
        M = {f: np.log((d['b' + f] + d['a' + f]) / 2) for f in 'ohlc'}
        H = {f: (d['a' + f] - d['b' + f]) / 2 for f in 'ohlc'}
        gap = M['o'] - np.r_[M['o'][0], M['c'][:-1]]
        body = M['c'] - M['o']
        c = M['o'][0] + np.cumsum(s * (gap + body)); o = c - s * body
        up, dn = M['h'] - M['o'], M['o'] - M['l']
        h = o + np.where(s > 0, up, dn); l = o - np.where(s > 0, dn, up)
        mid = {'o': np.exp(o), 'h': np.exp(h), 'l': np.exp(l), 'c': np.exp(c)}
        hs = {'o': H['o'], 'c': H['c'], 'h': np.where(s > 0, H['h'], H['l']), 'l': np.where(s > 0, H['l'], H['h'])}
        x = {'t': d['t'], 'tl': d['tl']}
        for side, k in (('b', -1), ('a', 1)):
            y = {f: mid[f] + k * hs[f] for f in 'ohlc'}
            y['h'] = np.maximum(y['h'], np.maximum(y['o'], y['c'])); y['l'] = np.minimum(y['l'], np.minimum(y['o'], y['c']))
            for f in 'ohlc': x[side + f] = y[f]
        out[p] = x
    return out

def plant(data, k_sigma):
    """after state s = sign of the 63-day return, add drift s * k_sigma * daily sigma to the next trading day."""
    out = {}
    for p, d in data.items():
        day = d['tl'] // 1440
        u, first = np.unique(day, return_index=True); last = np.r_[first[1:], len(day)] - 1
        lm = np.log((d['bc'] + d['ac']) / 2)
        base = lm[last]
        sigma = float(np.std(np.diff(base)))
        cnt = last - first + 1
        off = np.zeros(len(u)); step = np.zeros(len(u)); c = base.copy(); cum = 0.0
        for i in range(len(u)):
            st = np.sign(c[i-1] - c[i-64]) if i >= 64 else 0.0
            step[i] = st * k_sigma * sigma; off[i] = cum; cum += step[i]; c[i] = base[i] + cum
        idx = np.repeat(np.arange(len(u)), cnt)
        frac = (np.arange(len(day)) - first[idx] + 1) / cnt[idx]
        mult = np.exp(off[idx] + step[idx] * frac)
        x = {'t': d['t'], 'tl': d['tl']}
        for f in tb.COLS:
            x[f] = d[f] * mult
        out[p] = x
    return out
