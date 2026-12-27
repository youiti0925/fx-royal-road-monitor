"""Independent check. Own loader, bars, detection, outcome walk. No data >= 2024-02-01 is kept."""
import gzip, io
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
CUT = pd.Timestamp("2024-02-01")
YEARS = {1: (pd.Timestamp("2022-02-11"), pd.Timestamp("2023-02-01")), 2: (pd.Timestamp("2023-02-01"), CUT)}
PIP = 0.01

def load():
    parts = []
    for y in (2022, 2023, 2024):
        buf = io.StringIO()
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            buf.write(f.readline())
            for line in f:
                if (int(line[6:10]), int(line[:2])) >= (2024, 2):
                    break
                buf.write(line)
        buf.seek(0)
        parts.append(pd.read_csv(buf))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    m = m.sort_values("t").reset_index(drop=True)
    assert m.t.max() < CUT
    return m

def bars(m, tf):
    if tf in ("H4", "D"):
        ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
        dur = pd.Timedelta("4h" if tf == "H4" else "24h")
    else:
        ny, dur = m.t, pd.Timedelta(dict(M15="15min", H1="1h")[tf])
    key = ny.dt.floor(dur)
    g = m.groupby(key.values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    start, end = pd.DatetimeIndex(g.index), pd.DatetimeIndex(g.index) + dur
    if tf in ("H4", "D"):
        def utc(x):
            return (x - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        start, end = utc(start), utc(end)
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"], d["end"] = start.values.astype("datetime64[ns]"), end.values.astype("datetime64[ns]")
    pc = np.r_[d["c"][0], d["c"][:-1]]
    tr = np.maximum(d["h"], pc) - np.minimum(d["l"], pc)
    a = np.full(len(tr), np.nan); v = tr[0]
    for i in range(len(tr)):
        v = tr[i] if i == 0 else v + (tr[i] - v) / 14
        if i >= 13: a[i] = v
    d["a"] = a
    return d

def mirror(b, s):
    if s > 0: return b
    return dict(b, o=-b["o"], h=-b["l"], l=-b["h"], c=-b["c"])

def direction(b, k=5):
    """Sequential: state after each closed bar, plus confirmed swing lists known at that bar."""
    h, l, c = b["h"], b["l"], b["c"]; n = len(c)
    st, flip = np.zeros(n, int), np.zeros(n, int)
    highs, lows, snap = [], [], []
    s = 0; ext = 0; fl = 0
    for i in range(n):
        p = i - k
        if p >= k:
            if h[p] > h[p-k:p].max() and h[p] >= h[p+1:i+1].max(): highs.append(p)
            if l[p] < l[p-k:p].min() and l[p] <= l[p+1:i+1].min(): lows.append(p)
        if s == 0:
            if highs and c[i] > h[highs[-1]]: s, ext, fl = 1, i, i
            elif lows and c[i] < l[lows[-1]]: s, ext, fl = -1, i, i
        elif s == 1:
            if h[i] > h[ext]: ext = i
            d = next((q for q in reversed(lows) if q < ext), None)
            if d is not None and c[i] < l[d]: s, ext, fl = -1, ext + int(np.argmin(l[ext:i+1])), i
        else:
            if l[i] < l[ext]: ext = i
            d = next((q for q in reversed(highs) if q < ext), None)
            if d is not None and c[i] > h[d]: s, ext, fl = 1, ext + int(np.argmax(h[ext:i+1])), i
        st[i], flip[i] = s, fl
        snap.append(len(lows))
    return st, flip, lows, snap

class Data:
    def __init__(self, m):
        self.m = m
        self.B = {tf: bars(m, tf) for tf in ("M15", "H1", "H4", "D")}
        self.t = m.t.values.astype("datetime64[ns]")

def states_by_frame(D, s):
    out = {}
    for tf in ("H1", "H4", "D"):
        out[tf] = direction(mirror(D.B[tf], s))
    return out

def detect(D, htf, s):
    """One record per zone visit: touch bar, list of in-visit bars with their levels. Bar by bar."""
    L, H = mirror(D.B["M15"], s), mirror(D.B[htf], s)
    S = states_by_frame(D, s)
    st, flip, lows, snap = S[htf]
    nclosed = {tf: np.searchsorted(D.B[tf]["end"], L["end"], side="right") - 1 for tf in ("H1", "H4", "D")}
    ok = np.ones(len(L["c"]), bool)
    for tf in {htf, "H4", "D"}:
        j = nclosed[tf]
        ok &= (j >= 0) & (S[tf][0][np.clip(j, 0, None)] == 1)
    J = nclosed[htf]
    a15 = L["a"]; h, l, c, o = L["h"], L["l"], L["c"], L["o"]
    # M15 index range of each wave bar
    lo_i = np.searchsorted(L["start"], H["start"]); hi_i = np.searchsorted(L["start"], H["end"])
    first_after = np.searchsorted(L["start"], H["end"])
    visits = []; cur_top = None; vis = None; state_j = -2; top_h = None; run_from = None
    form_i = -1
    for u in range(len(c)):
        j = J[u]
        if j != state_j:
            # a wave bar has closed: recompute the closed-bar quantities
            if j >= 0 and st[j] == 1:
                f = flip[j]
                top_h = f + int(np.argmax(H["h"][f:j+1]))
            else:
                top_h = None
            state_j = j; form_i = -1
            if j >= 0:
                s0 = first_after[j]
                if s0 < u: form_i = s0 + int(np.argmax(h[s0:u]))
        if j >= 0 and u >= first_after[j] and (form_i < 0 or h[u] > h[form_i]):
            form_i = u
        lev = None
        if top_h is not None:
            known = lows[:snap[j]]
            formh = h[form_i] if form_i >= 0 else -np.inf
            if formh > H["h"][top_h]:
                if known:
                    q = known[-1]; lev = (H["l"][q], formh, form_i)
            else:
                before = [q for q in known if q < top_h]
                if before:
                    q = before[-1]
                    kk = q + int(np.argmax(H["h"][q:j+1]))
                    x, y = lo_i[kk], hi_i[kk]
                    lev = (H["l"][q], H["h"][kk], x + int(np.argmax(h[x:y])))
        if lev is None or not lev[1] > lev[0]:
            cur_top = None; vis = None; continue
        a, z, ti = lev
        if ti != cur_top:
            cur_top = ti; vis = None; done = False
        if done or u <= ti:
            continue
        wbar_of_top = np.searchsorted(H["start"], L["start"][ti], side="right") - 1
        dead = j > wbar_of_top and H["c"][j] < z - 0.786 * (z - a)
        if vis is None:
            if dead: done = True; continue
            if l[u] <= z - 0.5 * (z - a):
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
        stop = z - 0.786 * (z - a) - 0.5 * a15[u]
        vis["bars"].append(dict(u=u, ok=bool(ok[u]), up=bool(u > 0 and c[u] > c[u-1] and c[u] > o[u]),
                                a=a, z=z, c=c[u], stop=stop, sstart=a - 0.5 * a15[u], time=L["end"][u]))
    return visits

def all_visits(D):
    return [v for htf in ("H4", "H1") for s in (1, -1) for v in detect(D, htf, s)]

def pick(v, kind):
    """Which bar of the visit is the entry (None if none). E2/E1 as claimed; 'k<n>' = n bars after touch; 'down'."""
    b = v["bars"]
    if kind == "E1": return b[0] if b else None
    rest = [x for x in b[1:] if x["ok"]]
    if kind == "E2": return next((x for x in rest if x["up"]), None)
    if kind == "down": return next((x for x in rest if not x["up"]), None)
    n = int(kind[1:])
    return b[n] if len(b) > n and b[n]["ok"] else None

def entry_row(v, x, read="s786"):
    stop = x["stop"] if read == "s786" else x["sstart"]
    if not (x["c"] > stop and x["z"] > x["c"]): return None
    s = v["s"]
    return dict(htf=v["htf"], s=s, time=pd.Timestamp(x["time"]), start=v["start"], end=v["end"], u=x["u"],
                close=s * x["c"], stop=s * (x["c"] - 1.5 * (x["c"] - stop)), target=s * (x["c"] + 0.2 * (x["z"] - x["c"])),
                wstart=s * x["a"], wtop=s * x["z"], visit=id(v))

def once(rows):
    d = pd.DataFrame(rows).sort_values(["time", "htf"], ascending=[True, True], kind="stable")
    d["lad"] = d.htf + ">M15"
    d = d.sort_values(["time", "lad"], kind="stable")
    keep, last = [], {}
    for r in d.itertuples():
        if r.s not in last or r.start > last[r.s]:
            keep.append(r.Index); last[r.s] = r.end
        else:
            last[r.s] = max(last[r.s], r.end)
    return d.loc[keep].reset_index(drop=True)

def rows_for(vis, kind, read="s786", year=None, dedup=True):
    out = []
    for v in vis:
        x = pick(v, kind)
        if x is None: continue
        r = entry_row(v, x, read)
        if r: out.append(r)
    d = pd.DataFrame(out)
    a, b = YEARS[1][0], CUT
    d = d[(d.time >= a) & (d.time < b)]
    parts = []
    for y, (p, q) in YEARS.items():
        z = d[(d.time >= p) & (d.time < q)]
        z = once(z.to_dict("records")) if dedup else z.copy()
        z["year"] = y
        parts.append(z)
    return pd.concat(parts, ignore_index=True)

class Walk:
    def __init__(self, D, floor=0.4):
        m = D.m; self.t = D.t
        bid = [m["Bid" + k].values.astype(float) for k in ("Open", "High", "Low", "Close")]
        ask = [np.maximum(m["Ask" + k].values.astype(float), b + floor * PIP) for k, b in zip(("Open", "High", "Low", "Close"), bid)]
        self.bid, self.ask = bid, ask
    def one(self, when, s, stop, target, mode="next", delay=0, data_end=None):
        """mode 'close': filled at signal bar close + spread. 'next': first 1m open at/after time+delay."""
        i = int(np.searchsorted(self.t, np.datetime64(when + pd.Timedelta(minutes=delay), "ns")))
        end = len(self.t) if data_end is None else int(np.searchsorted(self.t, np.datetime64(data_end, "ns")))
        if i >= end: return dict(pips=np.nan)
        inn, out = (self.ask, self.bid) if s > 0 else (self.bid, self.ask)
        if mode == "close":
            px = self.bid[3][i-1] if s < 0 else self.ask[3][i-1]
        else:
            px = inn[0][i]
        o, h, l = out[0][i:end], out[1][i:end], out[2][i:end]
        if s > 0: hs, ht = l <= stop + 1e-9, h >= target - 1e-9
        else: hs, ht = h >= stop - 1e-9, l <= target + 1e-9
        any_ = hs | ht
        if not any_.any(): return dict(pips=np.nan, entry=px)
        k = int(np.argmax(any_))
        if hs[k]:
            gap = (o[k] <= stop) if s > 0 else (o[k] >= stop)
            ex, res = (o[k] if gap else stop), "stop"
        else:
            ex, res = target, "target"
            if k == 0 and ((o[0] >= target) if s > 0 else (o[0] <= target)): ex = o[0]
        adv = s * ((l[:k+1].min() if s > 0 else h[:k+1].max()) - px) / PIP
        return dict(pips=s * (ex - px) / PIP, entry=px, res=res, mae=-adv, exit_time=pd.Timestamp(self.t[i + k]))
    def table(self, d, **kw):
        r = pd.DataFrame([self.one(x.time, x.s, x.stop, x.target, **kw) for x in d.itertuples()])
        return pd.concat([d.reset_index(drop=True), r], axis=1)

def line(t, cost=0.0):
    y = t.pips.dropna() - cost
    return f"n {len(y):3d} win {100*(y>0).mean():5.1f}% total {y.sum():+7.0f} worst {y.min():+5.0f}" if len(y) else "n 0"
