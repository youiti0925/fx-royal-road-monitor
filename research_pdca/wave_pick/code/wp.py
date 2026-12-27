"""EXPERIMENT. Which H4 wave to measure: R1 / R2 / R3 (../PREREG.md). Waves and counts only.
python -B wp.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/scene4/code"))
import numpy as np, pandas as pd
from core import load_bars, put

RULES = ("R1", "R2", "R3")


def reversal(b, k):
    """copied from triple_dir/code/td.py"""
    h, l, a = b["h"], b["l"], b["a"]
    P, d, hi, lo = [], 0, 0, 0
    for i in range(len(h)):
        if h[i] > h[hi]: hi = i
        if l[i] < l[lo]: lo = i
        up = d >= 0 and i > hi and np.isfinite(a[hi]) and h[hi] - l[i] >= k * a[hi]
        dn = d <= 0 and i > lo and np.isfinite(a[lo]) and h[i] - l[lo] >= k * a[lo]
        if up and dn:
            up, dn = hi < lo, lo <= hi
        if up:
            q = hi; put(P, "H", q, h[q], i); d = -1
            lo = q + 1 + int(np.argmin(l[q+1:i+1]))
        elif dn:
            q = lo; put(P, "L", q, l[q], i); d = 1
            hi = q + 1 + int(np.argmax(h[q+1:i+1]))
        yield P


def far(b, side, i, j):
    """(bar, price) of the most extreme high (side 1) / low (side -1) in bars i..j."""
    v = b["h" if side > 0 else "l"][i:j+1]
    q = int(np.argmax(v * side))
    return i + q, float(v[q])


def r1(b):
    """per H4 bar: None or dict(side, s=(bar,price), e=(bar,price), stale)."""
    out = []
    for i, P in enumerate(reversal(b, 2.0)):
        if len(P) < 2: out.append(None); continue
        s, e = P[-2], P[-1]
        side = 1 if e[0] == "H" else -1
        c = b["c"][e[1]+1:i+1]
        out.append(dict(side=side, s=(s[1], float(s[2])), e=(e[1], float(e[2])), stale=bool(((c - s[2]) * side < 0).any())))
    return out


def live(b, k):
    """R2 / R3: per H4 bar None or dict(side, s, e, stale=False)."""
    out, W, dead, c = [], None, None, b["c"]          # W = (side, start bar, start price); dead = (side, start bar) dropped
    for i, P in enumerate(reversal(b, k)):
        sw = [(t, q, float(p)) for t, q, p, _ in P[-40:]]

        def passed(q, price, side):                   # a close beyond a start at bar q
            return bool(((c[q+1:i+1] - price) * side < 0).any())
        if W and (c[i] - W[2]) * W[0] < 0:
            dead, W = (W[0], W[1]), None
        if W:
            side, q0, _ = W
            start_type = "L" if side > 0 else "H"
            for t, q, p in reversed(sw):
                if q <= q0: break
                if t != start_type or passed(q, p, side): continue
                if (far(b, side, q, i)[1] - far(b, side, q0, q)[1]) * side > 0:
                    W = (side, q, p); break
        if not W and dead:
            side = -dead[0]
            z = [(p * -side, q, p) for t, q, p in sw if q > dead[1] and t == ("L" if side > 0 else "H")]
            if z:
                _, q, p = max(z)
                if not passed(q, p, side): W = (side, q, p)
        if not W and not dead and len(sw) >= 2:
            (_, q, p), (t, _, _) = sw[-2], sw[-1]
            side = 1 if t == "H" else -1
            if not passed(q, p, side): W = (side, q, p)
        if W:
            side, q, p = W
            out.append(dict(side=side, s=(q, p), e=far(b, side, q, i), stale=False))
        else:
            out.append(None)
    return out


def compute(B):
    return dict(R1=r1(B["H4"]), R2=live(B["H4"], 2.0), R3=live(B["H4"], 3.0))


def seen(B, W, rule, j):
    """wave as seen at the close of H1 bar j -> None or dict with e_time, pct (of this close)."""
    h1, h4 = B["H1"], B["H4"]
    T = h1["end"][j]
    i = int(np.searchsorted(h4["end"], T, side="right")) - 1
    w = W[rule][i] if i >= 0 else None
    if w is None: return None
    side, s, e = w["side"], w["s"], w["e"]
    st, et = h4["start"][s[0]], h4["start"][e[0]]
    price = e[1]
    if rule != "R1":                                  # running extreme also counts H1 bars after the last H4 close
        x = int(np.searchsorted(h1["end"], h4["end"][i], side="right"))
        if x <= j:
            v = h1["h" if side > 0 else "l"][x:j+1]
            q = int(np.argmax(v * side))
            if (v[q] - price) * side > 0: price, et = float(v[q]), h1["start"][x+q]
    size = (price - s[1]) * side
    pct = float((price - h1["c"][j]) * side / size * 100) if size > 0 else np.nan
    return dict(side=side, s=s, e=(e[0], price), s_time=st, e_time=et, stale=w["stale"], size=size, pct=pct, i=i)


BINS = (("past end (<0)", -1e9, 0), ("0-38.2", 0, 38.2), ("38.2-50", 38.2, 50), ("50-61.8", 50, 61.8), ("61.8-100", 61.8, 100), ("past start (>=100)", 100, 1e9))


def counts(B, W):
    h1 = B["H1"]; n = len(h1["c"])
    months = (h1["end"][-1] - h1["start"][0]) / np.timedelta64(1, "D") / (365.25 / 12)
    rows = []
    for rule in RULES:
        got = [seen(B, W, rule, j) for j in range(n)]
        ok = [g for g in got if g and not g["stale"] and g["size"] > 0]
        keys = [None if w is None else (w["side"], w["s"][0]) + ((w["e"][0],) if rule == "R1" else ()) for w in W[rule]]
        new, last = 0, None
        for k in keys:
            if k is not None and k != last: new += 1; last = k
        size = np.array([g["size"] for g in ok]) / 0.01
        days = np.array([(g["e"][0] - g["s"][0]) / 6 for g in ok])
        row = dict(rule=rule, h1_bars=n, valid_bars=len(ok), valid_pct=round(100 * len(ok) / n, 1),
                   stale_pct=round(100 * sum(bool(g and g["stale"]) for g in got) / n, 1),
                   median_pips=round(float(np.median(size))), median_days=round(float(np.median(days)), 1),
                   new_waves=new, new_per_month=round(float(new / months), 1))
        for base, name in ((ok, "valid"), ([g for g in got if g], "drawn")):
            p = np.array([g["pct"] for g in base])
            for nm, lo, hi in BINS:
                row[f"{name}: {nm} %"] = round(100 * float(((p >= lo) & (p < hi)).mean()), 1)
        rows.append(row)
    return pd.DataFrame(rows)


def bars():
    B = load_bars(("H4", "H1"))
    for v in B.values(): assert v["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    return B


if __name__ == "__main__":
    B = bars(); W = compute(B)
    d = counts(B, W)
    d.to_csv(HERE / "tables/counts.csv", index=False)
    print(d.T.to_string())
