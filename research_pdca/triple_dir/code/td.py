"""EXPERIMENT (study gate not passed). run_cut2 RC+N with a Dow-state direction filter. Rules: ../PREREG.md
python -B td.py SIZE"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/run_cut2/code"))
from rc2 import run, frame, flow, hist_of, m1_bars, load, ends, events, HALF, PIP, trade   # noqa: E402,F401  (main guarded)
from core import load_bars, put                                                           # noqa: E402  (scene4)
import own                                                                                # noqa: E402
import numpy as np, pandas as pd

ENTRIES = ("E1", "E2a", "E2")
ROWS = ("none", "D1", "D2", "D1D2", "D3D1", "antiD1", "D1none", "W")
TF = dict(D1="H4", D2="H1", D3="D")


def reversal(b, k):
    """copied from wave_marks/code/marks.py"""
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


def states(b):
    """per bar: (state 1/-1/0, known(two highs and two lows), the 4 marks used)."""
    out = []
    for P in reversal(b, 2.0):
        H = [tuple(x) for x in P if x[0] == "H"][-2:]; L = [tuple(x) for x in P if x[0] == "L"][-2:]
        s, known = 0, len(H) == 2 and len(L) == 2
        if known:
            u = np.sign(H[1][2] - H[0][2]); v = np.sign(L[1][2] - L[0][2])
            s = int(u) if u == v else 0
        out.append((s, known, H + L))
    return out


def bars_until(m, T):
    """scene4 load_bars' rule on minute data cut at T: only bars that ended at or before T."""
    T = pd.Timestamp(T)
    m = m[(m.t >= pd.Timestamp("2022-02-11")) & (m.t < T)].reset_index(drop=True)
    out = {}
    for tf in ("D", "H4", "H1"):
        b = own.bars(m, tf)
        keep = np.asarray(pd.DatetimeIndex(b["end"]) <= T)
        if tf in ("H4", "D"):
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        out[tf] = {k: v[keep] for k, v in b.items()}
    return out


class Dirs:
    def __init__(self):
        self.b = load_bars(("D", "H4", "H1"))
        for v in self.b.values(): assert v["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        self.s = {d: states(self.b[tf]) for d, tf in TF.items()}

    def at(self, d, T):
        i = int(np.searchsorted(self.b[TF[d]]["end"], T, side="right")) - 1
        return self.s[d][i] if i >= 0 else (0, False, [])


def keep(D, T, side, row):
    if row in ("none", "W"): return True
    d1 = D.at("D1", T)[0]
    if row == "D1": return d1 == side
    if row == "D2": return D.at("D2", T)[0] == side
    if row == "D1D2": return d1 == side and D.at("D2", T)[0] == side
    if row == "D3D1": return d1 == side and D.at("D3", T)[0] == side
    if row == "antiD1": return d1 == -side
    return d1 == 0


class Ctx:
    def __init__(self, size):
        self.m1 = m1_bars(); self.W, self.S = load(size)          # this order: see rc2.main
        W = self.W; self.m, self.t = W.B["M15"], W.t
        assert self.t[-1] < np.datetime64("2024-02-01", "ns") and self.m["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        assert self.m1["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        self.ev, self.hist = events(self.m, 2.0), hist_of(self.m)
        self.E = ends(self.t)
        self.D = Dirs()

    def trades(self, e, row, y):
        src = [s for s in self.S[e] if keep(self.D, self.m["end"][s["i"]], s["side"], row)]
        return run(self.W, src, e, "RC+N+W" if row == "W" else "RC+N", self.ev, self.hist, *self.E[y], self.m1)


def main(size):
    C = Ctx(size); W, t, m, D = C.W, C.t, C.m, C.D
    # reproduction first
    old = pd.read_csv(ROOT / f"research_pdca/run_cut2/tables/trades_{size}.csv")
    base = {}
    for e in ENTRIES:
        for row, oname in (("none", "RC+N"), ("W", "RC+N+W")):
            a = pd.concat([frame(W, C.trades(e, row, y)) for y in (0, 1)]); o = old[(old.entry_type == e) & (old["row"] == oname)]
            assert len(a) == len(o) and (a.i.values == o.i.values).all() and (a.j.values == o.j.values).all() and np.allclose(a.pips, o.pips, atol=2e-3), (e, row, len(a), len(o))
            print(size, e, oname, "reproduced trade by trade:", len(a), "trades", round(a.pips.sum()), "pips", flush=True)
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    first = W.B["H4"]["end"][14]
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    days = []
    for lo, hi in C.E:
        d = pd.DatetimeIndex(np.unique(ny[max(lo, np.searchsorted(t, first)):hi].normalize()))
        days.append(int((d.dayofweek < 5).sum()))

    def random_totals(d, lo, hi, draws=1000):                   # rc2's
        if not len(d): return np.zeros(draws)
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        k = lambda x: np.searchsorted(o, x, side="right") - 1
        dur = np.clip(k(d.j.values.astype(int)) - k(d.i.values.astype(int)), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        return (np.where(d.side.values > 0, bid[a + dur] - ask[a], bid[a] - ask[a + dur]) / PIP - 0.5).sum(axis=1)

    def stats(d, nd, R):
        n = len(d)
        if not n: return dict(trades=0, wins=0, losses=0, net_pips=0.0, per_week=0.0)
        P = d.pips.values.astype(float); w = P[P > 0]; l = P[P <= 0]
        f = lambda v, k=1: round(float(v), k)
        return dict(trades=n, wins=len(w), losses=len(l), win_pct=f(100 * len(w) / n), net_pips=f(P.sum()), yen=f(P.sum() * 100, 0),
                    avg_win=f(w.mean()) if len(w) else np.nan, avg_loss=f(l.mean()) if len(l) else np.nan, per_day=f(n / nd, 3), per_week=f(5 * n / nd, 2),
                    without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum()), rand_mean=f(R.mean()), rand_p95=f(np.percentile(R, 95)), p=f((R >= P.sum() - 1e-9).mean(), 3))

    rows, halves, per = [], [], []
    for e in ENTRIES:
        for row in ROWS:
            got = [frame(W, C.trades(e, row, y)) for y in (0, 1)]
            R2 = 0
            for y in (1, 2):
                R = random_totals(got[y - 1], *C.E[y - 1]); R2 = R2 + R
                rows.append(dict(size=size, entry=e, row=row, year=str(y), **stats(got[y - 1], days[y - 1], R)))
            d = pd.concat(got, ignore_index=True)
            rows.append(dict(size=size, entry=e, row=row, year="1+2", **stats(d, sum(days), R2)))
            et = pd.DatetimeIndex(t[d.i.values.astype(int)])
            for q in range(4):
                x = d[(et >= HALF[q]) & (et < HALF[q + 1])]
                halves.append(dict(size=size, entry=e, row=row, half=q + 1, start=str(HALF[q].date()), trades=len(x), wins=int((x.pips > 0).sum()), net_pips=round(float(x.pips.sum()), 1)))
            # state of each trade at its signal bar close
            z = d.copy(); z.insert(0, "row", row); z.insert(0, "entry_type", e)
            z["year"] = [1] * len(got[0]) + [2] * len(got[1])
            T = m["end"][np.searchsorted(m["end"], t[z.i.values.astype(int)], side="right") - 1]
            for name in TF:
                st = [D.at(name, x) for x in T]
                z[name] = [s[0] * sd for s, sd in zip(st, z.side)]       # +1 with, -1 against, 0 none
                z[name + "_known"] = [s[1] for s in st]
            z["entry_jst"] = [str(pd.Timestamp(t[int(i)]) + pd.Timedelta("9h")) for i in z.i]
            per.append(z)
    per = pd.concat(per)
    pd.DataFrame(rows).to_csv(HERE / f"tables/rows_{size}.csv", index=False)
    pd.DataFrame(halves).to_csv(HERE / f"tables/halves_{size}.csv", index=False)
    per.drop(columns=["steps", "macd_side", "stopd", "nd", "mfe"]).round(3).to_csv(HERE / f"tables/trades_{size}.csv", index=False)
    # W keep/drop x D1 state on no-filter trades (W value of each trade's own signal)
    x = []
    for e in ENTRIES:
        for y in (0, 1):
            for u in C.trades(e, "none", y):
                s = u["sig"]; f = flow(C.m1, m, s)
                x.append(dict(entry=e, year=y + 1, w="drop" if f < 0 else "keep", D1=D.at("D1", m["end"][s["i"]])[0] * s["side"], pips=u["pips"]))
    pd.DataFrame(x).round(3).to_csv(HERE / f"tables/wcross_{size}.csv", index=False)
    pct = {n: {k: round(100 * np.mean([s[0] == v for s in D.s[n]]), 1) for k, v in (("up", 1), ("down", -1), ("none", 0))} for n in TF}
    unk = {n: round(100 * np.mean([not s[1] for s in D.s[n]]), 1) for n in TF}
    print(size, "days", days, "share of bars", pct, "unknown %", unk, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
