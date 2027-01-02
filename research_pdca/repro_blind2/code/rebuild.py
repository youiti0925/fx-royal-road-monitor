"""Signals and prices from RULE.md only. No exits, no pips (see results.py)."""
import gzip, bisect
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "tables"
NY = "America/New_York"

def load(end):  # end: exclusive UTC; stop at the first later line, never past 2025-06
    endts = pd.Timestamp(end)
    assert endts <= pd.Timestamp("2025-07-01")
    rows = []
    for y in range(2022, endts.year + 1):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt") as f:
            next(f)
            for line in f:
                key = line[6:10] + line[0:2] + line[3:5]
                if key >= endts.strftime("%Y%m%d"):
                    break
                rows.append(line.rstrip("\n").split(","))
    cols = "t bo bh bl bc ao ah al ac".split()
    d = pd.DataFrame(rows, columns=cols)
    d["t"] = pd.to_datetime(d.t, format="%m/%d/%Y %H:%M:%S.%f")
    d[cols[1:]] = d[cols[1:]].astype(float)
    return d.sort_values("t").reset_index(drop=True)

def bars(d, tf):
    t = d.t
    if tf in ("15m", "1h"):
        step = pd.Timedelta("15min" if tf == "15m" else "1h")
        key = t.dt.floor(step)
    else:
        step = pd.Timedelta("4h" if tf == "4h" else "24h")
        wall = t.dt.tz_localize("UTC").dt.tz_convert(NY).dt.tz_localize(None) + pd.Timedelta("7h")
        key = wall.dt.floor(step)
    g = d.groupby(key.values, sort=True).agg(o=("bo", "first"), h=("bh", "max"), l=("bl", "min"), c=("bc", "last"))
    lab = pd.DatetimeIndex(g.index)
    if tf in ("15m", "1h"):
        start, stop = lab, lab + step
    else:
        def utc(x):
            return (x - pd.Timedelta("7h")).tz_localize(NY, ambiguous=np.ones(len(x), bool), nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        start, stop = utc(lab), utc(lab + step)
    ns = lambda x: x.values.astype("datetime64[ns]").astype(np.int64)
    return dict(o=g.o.values.copy(), h=g.h.values.copy(), l=g.l.values.copy(), c=g.c.values.copy(), s=ns(start), e=ns(stop))

def mirror(b):
    return dict(o=-b["o"], h=-b["l"], l=-b["h"], c=-b["c"], s=b["s"], e=b["e"])

def atr(b):
    out, v, pc = [], None, b["c"][0]
    for i, (h, l, c) in enumerate(zip(b["h"], b["l"], b["c"])):
        tr = max(h, pc) - min(l, pc)
        v = tr if v is None else v + (tr - v) / 14
        out.append(v if i >= 13 else None)
        pc = c
    return out

def direction(b):
    h, l, c = b["h"].tolist(), b["l"].tolist(), b["c"].tolist()
    peaks, troughs, dirs, flips = [], [], [], []
    d, end, flip = 0, None, None
    for i in range(len(c)):
        p = i - 5
        if p >= 5:
            if h[p] > max(h[p-5:p]) and h[p] >= max(h[p+1:p+6]): peaks.append(p)
            if l[p] < min(l[p-5:p]) and l[p] <= min(l[p+1:p+6]): troughs.append(p)
        if d == 0:
            if peaks and c[i] > h[peaks[-1]]: d, end, flip = 1, i, i
            elif troughs and c[i] < l[troughs[-1]]: d, end, flip = -1, i, i
        elif d == 1:
            if h[i] > h[end]: end = i
            k = bisect.bisect_left(troughs, end) - 1
            if k >= 0 and c[i] < l[troughs[k]]:
                d, flip = -1, i
                end = min(range(end, i+1), key=lambda j: (l[j], j))
        else:
            if l[i] < l[end]: end = i
            k = bisect.bisect_left(peaks, end) - 1
            if k >= 0 and c[i] > h[peaks[k]]:
                d, flip = 1, i
                end = max(range(end, i+1), key=lambda j: (h[j], -j))
        dirs.append(d); flips.append(flip)
    return dirs, flips, troughs

def visits(m15, A, tfs, wtf):
    """One side (already mirrored for sells), one wave frame."""
    W = tfs[wtf]; dirs, flips, troughs = W["dir"]
    need = [wtf, "4h", "D"] if wtf == "1h" else ["4h", "D"]
    n = len(m15["c"])
    o, h, l, c = (m15[k].tolist() for k in "ohlc")
    s15, e15 = m15["s"], m15["e"]
    last = {tf: (np.searchsorted(tfs[tf]["e"], e15, side="right") - 1) for tf in tfs}
    wh, wl, wc = W["h"].tolist(), W["l"].tolist(), W["c"].tolist()
    lo15 = np.searchsorted(s15, W["s"], side="left")   # 15m bars of each wave bar
    hi15 = np.searchsorted(s15, W["e"], side="left")
    ok = lambda k: all(last[tf][k] >= 0 and tfs[tf]["dir"][0][last[tf][k]] == 1 for tf in need)
    cache_J, T, pv, pk, base = None, None, None, None, None
    prev, used, vis, out = None, False, None, []
    for k in range(n):
        J = int(last[wtf][k]); wave = None
        if J >= 0 and dirs[J] == 1:
            if J != cache_J:
                cache_J = J
                T = max(range(flips[J], J+1), key=lambda j: (wh[j], -j))
                known = troughs[:bisect.bisect_right(troughs, J - 5)]
                newest = known[-1] if known else None
                i = bisect.bisect_left(known, T) - 1
                if i >= 0:
                    q = known[i]
                    top = max(range(q, J+1), key=lambda j: (wh[j], -j))
                    e_id = max(range(lo15[top], hi15[top]), key=lambda j: (h[j], -j))
                    base = (wl[q], wh[top], e_id)
                else:
                    base = None
                pv = None
                for j in range(int(np.searchsorted(s15, W["e"][J], side="left")), k):
                    if pv is None or h[j] > pv: pv, pk = h[j], j
            if s15[k] >= W["e"][J] and (pv is None or h[k] > pv): pv, pk = h[k], k
            if pv is not None and pv > wh[T]:
                if newest is not None: wave = (wl[newest], pv, pk)
            else:
                wave = base
            if wave and not wave[1] > wave[0]: wave = None
        if wave is None:
            prev, used, vis = None, False, None
            continue
        a, z, eid = wave
        if eid != prev:
            prev, used, vis = eid, False, None
        if k <= eid: continue
        ebar = int(np.searchsorted(W["s"], s15[eid], side="right") - 1)
        dead = J > ebar and wc[J] < z - 0.786 * (z - a)
        if vis is None:
            if used: continue
            if dead: used = True; continue
            if l[k] <= z - 0.5 * (z - a):
                if not ok(k): used = True; continue
                vis = dict(start=int(e15[k]), end=int(e15[k]), sig=None, done=False, touch=k)
                out.append(vis)
            continue
        if dead:
            vis, used = None, True
            continue
        vis["end"] = int(e15[k])
        if not vis["done"] and ok(k) and c[k] > c[k-1] and c[k] > o[k]:
            vis["done"] = True
            C, At = c[k], A[k]
            if At is None: continue
            L = z - 0.786 * (z - a) - 0.5 * At
            if C > L and z > C:
                vis["sig"] = dict(t=int(e15[k]), C=C, a=a, z=z, stop=C - 1.5*(C - L), target=C + 0.2*(z - C), wave_end_bar=int(s15[eid]))
    return out

PERIODS = [("P1", "2022-02-11", "2023-02-01", "2024-02-01"), ("P2", "2023-02-01", "2024-02-01", "2024-02-01"), ("P3", "2024-02-01", "2025-07-01", "2025-07-01")]

def run():
    cache = {}
    for name, ps, pe, read_end in PERIODS:
        if read_end not in cache:
            d = load(read_end)
            raw = {tf: bars(d, tf) for tf in ("15m", "1h", "4h", "D")}
            A = atr(raw["15m"])
            found = []
            for side in (1, -1):
                B = raw if side == 1 else {k: mirror(v) for k, v in raw.items()}
                tfs = {tf: dict(B[tf], dir=direction(B[tf])) for tf in ("1h", "4h", "D")}
                for wtf in ("1h", "4h"):
                    for v in visits(B["15m"], A, tfs, wtf):
                        if v["sig"]: found.append(dict(side=side, frame=wtf, vstart=v["start"], vend=v["end"], **v["sig"]))
            cache[read_end] = (d, found)
        d, found = cache[read_end]
        lo, hi = pd.Timestamp(ps).value, pd.Timestamp(pe).value
        cand = sorted((x for x in found if lo <= x["t"] < hi), key=lambda x: (x["t"], x["frame"] != "1h"))
        block, rows = {}, []
        mt = d.t.values.astype("datetime64[ns]").astype(np.int64)
        for x in cand:
            s = x["side"]
            if s not in block or x["vstart"] > block[s]:
                block[s] = x["vend"]
            else:
                block[s] = max(block[s], x["vend"]); continue
            r = dict(signal_time=pd.Timestamp(x["t"]), side="buy" if s == 1 else "sell", frame=x["frame"],
                     wave_start=s*x["a"], wave_end=s*x["z"], wave_end_bar=pd.Timestamp(x["wave_end_bar"]),
                     signal_close=s*x["C"], touch_end=pd.Timestamp(x["vstart"]), visit_end=pd.Timestamp(x["vend"]))
            for delay in (0, 1):
                i = int(np.searchsorted(mt, x["t"] + delay*60_000_000_000, side="left"))
                if i < len(mt):
                    m = d.iloc[i]
                    r[f"entry_time_d{delay}"] = m.t
                    r[f"entry_d{delay}"] = max(m.ao, m.bo + 0.004) if s == 1 else m.bo
            r["stop"], r["target"] = s*x["stop"], s*x["target"]
            rows.append(r)
        pd.DataFrame(rows).to_csv(OUT / f"trades_{name}.csv", index=False)
        print(name, ps, pe, "candidates", len(cand), "trades", len(rows),
              "buy", sum(r["side"] == "buy" for r in rows), "1h", sum(r["frame"] == "1h" for r in rows))

if __name__ == "__main__":
    run()
