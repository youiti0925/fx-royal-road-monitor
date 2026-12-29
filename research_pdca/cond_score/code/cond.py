"""EXPERIMENT (実験; no study_gate.py). Conditions and score of the 269 candidates (../PREREG.md). Writes ../tables only.
python -B cond.py  -> conditions.csv (no results) , then results.csv (joined), cut-off check."""
import sys, io, contextlib
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "eye_test2/code"))
import numpy as np, pandas as pd
import make2                                   # no side effects at import
zs, own, load = make2.zs, None, make2.load
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import own

JST = pd.Timedelta("9h")
SEED = 20261229
SC = ["1", "2", "3", "4", "5", "6", "8", "9", "10", "11", "12", "13"]


def all_bars(m):
    B = {tf: own.bars(m, tf) for tf in ("H1", "H4", "D")}
    g = m.groupby(m.t.dt.floor("5min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"] = g.index.values.astype("datetime64[ns]"); d["end"] = d["start"] + np.timedelta64(5, "m")
    B["M5"] = d
    return B


def swings(x, up):
    """indices of swing highs (up) / lows, 2 bars each side, inside the closed bars x."""
    v = x["h"] if up else -x["l"]
    return [i for i in range(2, len(v) - 2) if v[i] > v[i-2:i].max() and v[i] >= v[i+1:i+3].max()]


def closed(B, tf, T, s):
    b = B[tf]; j = int(np.searchsorted(b["end"], T, side="right"))
    x = {k: v[:j] for k, v in b.items()}
    return own.mirror(x, s)


def conditions(B, c):
    """c: dict(T, side, neck, p1, p2, t1, t2, stop). Uses only bars with end <= T."""
    T, s = c["T"], c["side"]
    D, H4, H1, M5 = (closed(B, tf, T, s) for tf in ("D", "H4", "H1", "M5"))
    P = M5["c"][-1]
    neck, p1, p2, stop = (s * c[k] for k in ("neck", "p1", "p2", "stop"))
    low = min(p1, p2)
    r = {}
    sh, sl = swings(D, True), swings(D, False)
    nD = len(D["c"])
    r["1"] = (nD >= 20 and len(sh) > 1 and len(sl) > 1 and D["c"][-1] > D["c"][-20:].mean()
              and D["h"][sh[-1]] > D["h"][sh[-2]] and D["l"][sl[-1]] > D["l"][sl[-2]])
    w = max(0, nD - 40)
    iH = w + int(np.argmax(D["h"][w:])); Hh = D["h"][iH]; L = D["l"][w:iH+1].min()
    depth = (Hh - P) / (Hh - L) if Hh > L else np.nan
    r["2"] = 0.382 <= depth <= 0.786
    r["2b"] = 0.5 <= depth <= 0.618
    atrD, atr4, atr1 = D["a"][-1], H4["a"][-1], H1["a"][-1]
    lo, hi = H4["l"][-60:].min(), H4["h"][-60:].max()
    flag = (hi - lo) < 3 * atrD
    mid = lo + (hi - lo) / 3 <= P <= hi - (hi - lo) / 3
    r["3"] = bool(np.isfinite(atrD)) and len(H4["c"]) >= 60 and not (flag and mid)
    first_d = D["start"][max(0, nD - 60)]
    levels = []                                       # (level, broken before leg end ok, tf)
    flip = False
    above = []
    for tf, x in (("D", D), ("H4", H4)):
        for i in swings(x, True):
            if x["start"][i] < first_d: continue
            v = x["h"][i]
            if v > P: above.append((v, tf))
            if x["start"][i] < D["start"][iH] and (x["c"][i+1:] > v).any() and min(abs(v - p1), abs(v - p2)) <= 0.5 * atr4:
                flip = True; levels.append(v)
    r["4"] = flip
    sw = swings(H4, True); line = None
    for k in range(len(sw) - 1, -1, -1):
        b2 = sw[k]
        cand = [a for a in sw[:k] if b2 - a >= 20 and H4["h"][a] > H4["h"][b2]]
        if cand: line = (cand[-1], b2); break
    r["5"] = False
    if line:
        a, b2 = line
        sl_ = (H4["h"][b2] - H4["h"][a]) / (b2 - a)
        i = np.arange(b2 + 1, len(H4["c"]))
        over = i[H4["c"][b2+1:] > H4["h"][b2] + sl_ * (i - b2)]
        r["5"] = bool(len(over)) and over[0] >= len(H4["c"]) - 12
    i1, i2 = (int(np.searchsorted(M5["start"], c[k])) for k in ("t1", "t2"))
    assert M5["start"][i1] == c["t1"] and M5["start"][i2] == c["t2"]
    r["6"] = (neck - low) >= atr1 and i2 - i1 >= 12
    target = min(above)[0] if above else np.nan
    rr = (target - P) / (P - stop) if above and P > stop else np.nan
    r["8"] = rr >= 2
    r["9"] = not any(P < D["h"][i] <= P + atrD for i in sh if D["start"][i] >= first_d)
    rg = M5["h"] - M5["l"]
    spike = rg[-6:].max() / np.median(rg[-294:-6])
    r["10"] = spike < 4
    cl = pd.Series(H1["c"])
    r["11"] = len(cl) >= 75 and cl.iloc[-1] > cl.iloc[-20:].mean() and cl.iloc[-1] > cl.iloc[-75:].mean()
    mac = cl.ewm(span=12, adjust=False).mean() - cl.ewm(span=26, adjust=False).mean()
    r["12"] = (mac - mac.ewm(span=9, adjust=False).mean()).iloc[-1] > 0
    dl = cl.diff()
    up = dl.clip(lower=0).ewm(alpha=1/14, adjust=False).mean().iloc[-1]; dn = (-dl.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean().iloc[-1]
    rsi = 100 - 100 / (1 + up / dn)
    r["13"] = rsi <= 70
    r = {k: int(bool(v)) for k, v in r.items()}
    r["score"] = sum(r[k] for k in SC)
    info = dict(depth_pct=round(100 * depth, 1), rr=round(float(rr), 2), target=s * target, spike=round(float(spike), 2), rsi_side=round(float(rsi), 1),
                height_h1atr=round(float((neck - low) / atr1), 2), bars_apart=i2 - i1, short_history=int(nD < 40 or len(H4["c"]) < 60),
                line=line and (str(H4["start"][line[0]]), str(H4["start"][line[1]])), flip_level=s * levels[-1] if levels else np.nan, D_leg=(s * L, s * Hh))
    return r, info


def method_trade(X, c, hi):
    """outcome B."""
    W, t, s = X.W, X.t, c["side"]
    i = int(np.searchsorted(t, c["T"]))
    ny = lambda a: (pd.DatetimeIndex(a).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).normalize()
    k = min(len(t), i + 30000)
    days = ny(t[i:k]); wd = pd.DatetimeIndex(days.unique()); wd = wd[wd.dayofweek < 5]
    later = wd[wd > days[0]]
    end = i + int(np.searchsorted(days.values, later[9].to_datetime64(), side="right")) if len(later) >= 10 else hi
    end = min(end, hi)
    entry = W.ao[i] if s > 0 else W.bo[i]
    stop, tg = c["stop"], c["target"]
    hs = (W.bl[i:end] <= stop) if s > 0 else (W.ah[i:end] >= stop)
    ht = np.zeros(end - i, bool) if not np.isfinite(tg) else ((W.bh[i:end] >= tg) if s > 0 else (W.al[i:end] <= tg))
    any_ = hs | ht
    if any_.any():
        j = i + int(np.argmax(any_))
        if hs[j - i]:
            op = W.bo[j] if s > 0 else W.ao[j]
            ex, how = (min(stop, op) if s > 0 else max(stop, op)), "stop"
        else:
            ex, how = tg, "target"
    else:
        j, how = end - 1, "time"; ex = W.bc[j] if s > 0 else W.ac[j]
    return s * (ex - entry) / 0.01 - 0.5, how


def main():
    with contextlib.redirect_stdout(io.StringIO()) as o:
        X = zs.Env(); C = make2.candidates(X)
    print(o.getvalue().strip())
    print("candidates", len(C), "RC+N alone net", round(sum(c["u"]["pips"] for c in C)))
    assert (len(C), round(sum(c["u"]["pips"] for c in C))) == (269, 1434)
    m = load(); B = all_bars(m); st = X.m["start"]
    rows = []
    for n, c in enumerate(C):
        s = c["s"]
        c.update(T=X.m["end"][s["i"]], side=s["side"], neck=float(s["neck"]), p1=float(s["p1"]), p2=float(s["p2"]), stop=float(s["stop"]),
                 t1=st[s["i1"]].astype("datetime64[ns]"), t2=st[s["i2"]].astype("datetime64[ns]"))
        r, info = conditions(B, c)
        c.update(r=r, info=info, target=info["target"])
        rows.append(dict(n=n, entry_jst=str(pd.Timestamp(c["T"]) + JST), side=c["side"], year=c["year"], **r, **info))
    pd.DataFrame(rows).to_csv(HERE / "tables/conditions.csv", index=False)     # written before the join
    wk = [dict(n=n, pips_A=round(float(c["u"]["pips"]), 3), how_A=c["u"]["how"]) for n, c in enumerate(C)]
    for row, c in zip(wk, C):
        hi = X.E[c["year"] - 1][1]
        p, how = method_trade(X, c, hi); row.update(pips_B=round(float(p), 3), how_B=how)
    pd.DataFrame(wk).to_csv(HERE / "tables/results.csv", index=False)
    print("weekdays", X.days, "7-constant: E2 by construction")

    bad = 0
    for n in np.sort(np.random.default_rng(SEED).choice(len(C), 20, replace=False)):
        c = C[n]; s = c["s"]
        r, info = conditions(all_bars(m[m.t < c["T"]]), c)
        got = {zs.KEY(q): q for q in zs.detect({a: v[:s["i"] + 1] for a, v in X.m.items()}, "LS")}
        same = r == c["r"] and repr(info) == repr(c["info"]) and zs.KEY(s) in got and np.isclose(got[zs.KEY(s)]["stop"], s["stop"])
        bad += not same
    print("cut-off check: mismatches", bad, "of 20")


if __name__ == "__main__":
    main()
