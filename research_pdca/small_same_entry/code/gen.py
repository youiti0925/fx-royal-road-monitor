"""own.py generalised by frame names. Same statements; only frames are parameters (and lows[:n] search is bisected)."""
import sys
from bisect import bisect_left
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

DUR = dict(M1="1min", M5="5min", M15="15min", H1="1h")

def bars(m, tf):
    if tf in ("H4", "D", "M15", "H1"):
        return own.bars(m, tf)
    dur = pd.Timedelta(DUR[tf])
    g = m.groupby(m.t.dt.floor(dur).values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"] = g.index.values.astype("datetime64[ns]")
    d["end"] = (pd.DatetimeIndex(g.index) + dur).values.astype("datetime64[ns]")
    pc = np.r_[d["c"][0], d["c"][:-1]]
    tr = np.maximum(d["h"], pc) - np.minimum(d["l"], pc)
    a = np.full(len(tr), np.nan); v = tr[0]
    for i in range(len(tr)):
        v = tr[i] if i == 0 else v + (tr[i] - v) / 14
        if i >= 13: a[i] = v
    d["a"] = a
    return d

class Data:
    def __init__(self, m):
        self.m = m; self.t = m.t.values.astype("datetime64[ns]")
        self.B, self.S = {}, {}
    def bars(self, tf):
        if tf not in self.B: self.B[tf] = bars(self.m, tf)
        return self.B[tf]
    def state(self, tf, s):
        if (tf, s) not in self.S: self.S[tf, s] = own.direction(own.mirror(self.bars(tf), s))
        return self.S[tf, s]

def detect(D, htf, s, dirs, etf):
    L, H = own.mirror(D.bars(etf), s), own.mirror(D.bars(htf), s)
    st, flip, lows, snap = D.state(htf, s)
    frames = {htf, *dirs}
    nclosed = {tf: np.searchsorted(D.bars(tf)["end"], L["end"], side="right") - 1 for tf in frames}
    ok = np.ones(len(L["c"]), bool)
    for tf in frames:
        j = nclosed[tf]
        ok &= (j >= 0) & (D.state(tf, s)[0][np.clip(j, 0, None)] == 1)
    J = nclosed[htf].tolist(); st = st.tolist()
    a_e = L["a"]; h, l, c, o = L["h"], L["l"], L["c"], L["o"]
    hl, ll, cl, ol = h.tolist(), l.tolist(), c.tolist(), o.tolist()
    Hh, Hl, Hc = H["h"].tolist(), H["l"].tolist(), H["c"].tolist()
    lo_i = np.searchsorted(L["start"], H["start"]); hi_i = np.searchsorted(L["start"], H["end"])
    first_after = hi_i.tolist()
    wbar = (np.searchsorted(H["start"], L["start"], side="right") - 1).tolist()
    visits = []; cur_top = None; vis = None; state_j = -2; top_h = None; form_i = -1; done = False
    memo = {}
    for u in range(len(cl)):
        j = J[u]
        if j != state_j:
            if j >= 0 and st[j] == 1:
                f = flip[j]
                top_h = int(f + np.argmax(H["h"][f:j+1]))
            else:
                top_h = None
            state_j = j; form_i = -1; memo = {}
            if j >= 0:
                s0 = first_after[j]
                if s0 < u: form_i = s0 + int(np.argmax(h[s0:u]))
        if j >= 0 and u >= first_after[j] and (form_i < 0 or hl[u] > hl[form_i]):
            form_i = u
        lev = None
        if top_h is not None:
            n = snap[j]
            formh = hl[form_i] if form_i >= 0 else -np.inf
            if formh > Hh[top_h]:
                if n:
                    q = lows[n-1]; lev = (Hl[q], formh, form_i)
            else:
                if 0 in memo:
                    lev = memo[0]
                else:
                    p = bisect_left(lows, top_h, 0, n) - 1
                    if p >= 0:
                        q = lows[p]
                        kk = q + int(np.argmax(H["h"][q:j+1]))
                        x, y = lo_i[kk], hi_i[kk]
                        lev = (Hl[q], Hh[kk], int(x + np.argmax(h[x:y])))
                    memo[0] = lev
        if lev is None or not lev[1] > lev[0]:
            cur_top = None; vis = None; continue
        a, z, ti = lev
        if ti != cur_top:
            cur_top = ti; vis = None; done = False
        if done or u <= ti:
            continue
        dead = j > wbar[ti] and Hc[j] < z - 0.786 * (z - a)
        if vis is None:
            if dead: done = True; continue
            if ll[u] <= z - 0.5 * (z - a):
                if ok[u]:
                    vis = dict(htf=htf, s=s, u=u, start=L["end"][u], end=L["end"][u], bars=[])
                    visits.append(vis)
                else:
                    done = True; continue
            else:
                continue
        elif dead:
            done = True; continue
        vis["end"] = L["end"][u]
        stop = z - 0.786 * (z - a) - 0.5 * a_e[u]
        vis["bars"].append(dict(u=u, ok=bool(ok[u]), up=bool(u > 0 and cl[u] > cl[u-1] and cl[u] > ol[u]),
                                a=a, z=z, c=cl[u], stop=stop, sstart=a - 0.5 * a_e[u], time=L["end"][u],
                                atrw=H["a"][j]))
    return visits

def weekly(m):
    """Weekly bid bars, week cut at New York Friday/Sunday 17:00; usable from the following Sunday 17:00 NY."""
    ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
    key = ny.dt.normalize() - pd.to_timedelta(ny.dt.weekday, unit="D")
    g = m.groupby(key.values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    def utc(x):
        return (x - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"] = utc(pd.DatetimeIndex(g.index)).values.astype("datetime64[ns]")
    d["end"] = utc(pd.DatetimeIndex(g.index) + pd.Timedelta("7D")).values.astype("datetime64[ns]")
    d["a"] = np.full(len(g), np.nan)  # not used: weekly is a direction frame only
    return d
