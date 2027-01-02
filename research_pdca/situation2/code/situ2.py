"""python -B situ2.py : readings A-D at entry3 entries. EXPERIMENT. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/situation/code"))
from situ import load, trades                                  # noqa: E402
import numpy as np, pandas as pd

HOURS = (3, 6, 24)


class Ctx:
    def __init__(self, W, m1, cut=None):
        f = (lambda x: x) if cut is None else (lambda x: {k: v[x["end"] <= cut] for k, v in x.items()})
        self.shape = f(W.B["M15"]); m = f(m1); self.m1 = m
        t = pd.DatetimeIndex(m["start"]).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        d = pd.DataFrame(dict(day=t.normalize(), h=m["h"], l=m["l"]))
        g = d.groupby("day")
        self.day = d.day.values; self.hi = g.h.cummax().values; self.lo = g.l.cummin().values
        full = pd.DataFrame(dict(h=g.h.max(), l=g.l.min()))
        full = full[full.index.dayofweek < 5]
        self.ph = full.h.rolling(4).max(); self.pl = full.l.rolling(4).min(); self.days = full.index.values
        x = pd.DataFrame(dict(h=m["h"], l=m["l"]), index=pd.DatetimeIndex(m["start"]))
        x = x.groupby(x.index.floor("5min")).agg({"h": "max", "l": "min"})
        end = x.index.values.astype("datetime64[ns]") + np.timedelta64(5, "m")
        if cut is not None: x, end = x[end <= cut], end[end <= cut]
        r = x.h - x.l
        ref = r.rolling(288).mean().shift(1)
        self.ok_from = end[288] if len(end) > 288 else None
        self.big = end[(r > 3 * ref).values]

    def read(self, s, T):
        sg, out = s["side"], {}
        m = self.m1; end = m["end"]
        e = self.shape["end"][s["i1"]]; assert e <= T
        i = int(np.searchsorted(end, e, side="right")) - 1
        net1 = self.shape["c"][s["i1"]]
        for H in HOURS:
            n = H * 60
            out[f"v{H}"] = (net1 - m["c"][i - n]) * sg / s["A"] if i >= n else np.nan
        k = int(np.searchsorted(end, T, side="right")) - 1
        price, day = m["c"][k], self.day[k]

        def third(hi, lo):
            if not hi > lo: return "unknown"
            p = (price - lo) / (hi - lo)
            if sg < 0: p = 1 - p
            return "lower" if p < 1 / 3 else "upper" if p > 2 / 3 else "middle"
        out["Bday"] = third(self.hi[k], self.lo[k])
        j = int(np.searchsorted(self.days, day, side="left")) - 1       # previous weekday days
        out["Bweek"] = "unknown" if j < 3 else third(max(self.hi[k], self.ph.iloc[j]), min(self.lo[k], self.pl.iloc[j]))
        h = (pd.Timestamp(T) + pd.Timedelta("9h")).hour
        out["C1"] = "early" if 7 <= h < 9 else "Tokyo" if 9 <= h < 15 else "London" if 15 <= h < 21 else "late" if 2 <= h < 7 else "NewYork"
        ny = pd.Timestamp(T).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        out["C2"] = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][ny.dayofweek]
        q = int(np.searchsorted(self.big, T, side="right")) - 1
        if q < 0 or self.ok_from is None or T < self.ok_from: out["D"] = "unknown"
        else:
            mins = (T - self.big[q]) / np.timedelta64(1, "m")
            out["D"] = "<30" if mins < 30 else "30-180" if mins <= 180 else ">180"
        return out


def main():
    m1 = load("tiny")[0].B["M15"]
    assert m1["start"][-1] < np.datetime64("2024-02-01", "ns")
    for size in ("small", "tiny"):
        W, S = load(size); d, sig = trades(size, W, S)
        C = Ctx(W, m1)
        T = d["T"].values.astype("datetime64[ns]")
        R = pd.DataFrame([C.read(s, t) for s, t in zip(sig, T)])
        uniq = ~d.duplicated(["side", "first_low_bar", "signal_bar"])
        for H in HOURS:
            v = R[f"v{H}"].values
            q1, q2 = np.nanquantile(np.abs(v[uniq.values & (d.year.values == 1)]), [1 / 3, 2 / 3])
            print(size, f"{H}h tercile cuts (ATR, year1): {q1:.2f} {q2:.2f}")
            nan = ~np.isfinite(v)
            R[f"A{H}dir"] = np.where(nan, "unknown", np.where(v > 0, "with", np.where(v < 0, "against", "neutral")))
            R[f"A{H}size"] = np.where(nan, "unknown", np.where(np.abs(v) <= q1, "small", np.where(np.abs(v) > q2, "large", "mid")))
            R[f"A{H}hard"] = np.where(nan, "unknown", np.where((v < 0) & (np.abs(v) > q2), "hard-against", "other"))
        R = R.round({f"v{H}": 3 for H in HOURS})
        out = pd.concat([d[["size", "entry", "tgt", "side", "first_low_bar", "signal_bar", "entry_time_jst", "year", "pips"]], R], axis=1)
        out.to_csv(HERE / f"tables/readings_{size}.csv", index=False)
        base = C
        for z in sorted(np.random.default_rng(123).choice(len(d), 10, replace=False)):
            got = Ctx(W, m1, cut=T[z]).read(sig[z], T[z]); full = base.read(sig[z], T[z])
            diff = {k: (got[k], full[k]) for k in got if not (got[k] == full[k] or (got[k] != got[k] and full[k] != full[k]))}
            print("cut-check", size, d.entry_time_jst[z], "identical" if not diff else diff, flush=True)


if __name__ == "__main__":
    main()
