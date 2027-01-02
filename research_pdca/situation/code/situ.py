"""python -B situ.py : 14 situation readings at entry3 entries. EXPERIMENT. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/entry3/code"))
sys.path.insert(0, str(ROOT / "research_pdca/range_fix3/code"))
from e3 import load, load_bars, WL, PIP                      # noqa: E402
from e2 import recognise as boxes_e2, bars as box_bars       # noqa: E402
import numpy as np, pandas as pd

ENTRIES = [("E1", "MM"), ("E2a", "MM"), ("E2", "MM"), ("E3", "MM"), ("E1", "N")]
READS = {"1a": ("with", "against"), "1b": ("with", "against"), "2a": ("with", "against"), "2b": ("with", "against"),
         "3a": ("with", "against"), "3b": ("no", "yes"), "4a": ("with", "against"), "4b": ("with", "against"),
         "5a": ("with", "against"), "5b": ("notfast", "fast"), "6": ("yes", "no"), "7a": ("original", "flipped"),
         "7b": ("1", "3+"), "8": ("no", "yes")}
MID = pd.Timestamp("2023-02-01")
label = WL._M["label"]; reversal = WL._M["reversal"]


def dow(b):
    return [label(P, b["a"], 0.5) for P in reversal(b, 2.0)]


def resample(b, minutes):
    d = pd.DataFrame({k: b[k] for k in "ohlc"}, index=pd.DatetimeIndex(b["start"]))
    g = d.groupby(d.index.floor(f"{minutes}min")).agg({"o": "first", "h": "max", "l": "min", "c": "last"})
    out = {k: g[k].values for k in "ohlc"}
    out["start"] = g.index.values.astype("datetime64[ns]"); out["end"] = out["start"] + np.timedelta64(minutes, "m")
    return out


def ind(b):
    c = pd.Series(b["c"])
    s20, s75 = c.rolling(20).mean(), c.rolling(75).mean()
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    hist = macd - macd.ewm(span=9, adjust=False).mean()
    hist.iloc[:34] = np.nan
    diff = (s20 - s75).values
    sg = np.sign(diff)
    cross = np.r_[False, (sg[1:] * sg[:-1]) < 0].astype(float)
    tang = pd.Series(cross).rolling(20).max().values.copy()
    tang[:94] = np.nan
    return dict(slope=s75.diff().values, order=diff, tang=tang, hist=hist.values, dhist=hist.diff().values)


def day_table(m1):
    """per M1 bar: NY day, range so far, and mean range of the previous 20 days."""
    t = pd.DatetimeIndex(m1["start"]).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    d = pd.DataFrame(dict(day=t.normalize(), h=m1["h"], l=m1["l"]))
    g = d.groupby("day")
    so = (g.h.cummax() - g.l.cummin()).values
    full = g.h.max() - g.l.min()
    full = full[full.index.dayofweek < 5]
    adr = full.rolling(20).mean().shift(1)
    return so, d.day.map(adr).values


def rel(x, side):
    if x is None or not np.isfinite(x): return "unknown"
    v = x * side
    return "with" if v > 0 else "against" if v < 0 else "neutral"


class Ctx:
    """everything built once from bars; cut = keep only bars closed by that time (for the check)."""
    def __init__(self, size, W, m1, cut=None):
        c = (lambda x: x) if cut is None else (lambda x: {k: v[x["end"] <= cut] for k, v in x.items()})
        self.W, self.line, self.shape = W, W.B["H4"], W.B["M15"]
        line = c(self.line)
        hi = load_bars(("D", "H4", "H1"))
        up1, up2 = (("H4", "D") if size == "small" else ("H1", "H4"))
        self.u1, self.u2 = c(hi[up1]), c(hi[up2])
        self.d1, self.d2 = dow(self.u1), dow(self.u2)
        x12 = line if size == "small" else c(resample(self.shape, 12))
        self.x12 = x12; self.ix = ind(x12); self.lineC = line; self.il = ind(line)
        bb = c(box_bars()["H4"]); self.bb = bb; self.boxes = boxes_e2(bb)
        m1c = c(m1); self.m1 = m1c; self.so, self.adr = day_table(m1c)
        self.first = {}
        for k, S in enumerate(W.S4):
            for comp, lo, hi_, role in S:
                for q in comp: self.first.setdefault(q, role)

    def read(self, s, T):
        sg, out = s["side"], {}
        k = lambda b: int(np.searchsorted(b["end"], T, side="right")) - 1
        for key, b, lab in (("1a", self.u1, self.d1), ("1b", self.u2, self.d2)):
            i = k(b); out[key] = rel(None if i < 0 else lab[i], sg)
        i, j = k(self.x12), k(self.lineC)
        out["2a"] = rel(self.ix["slope"][i], sg)
        out["2b"] = rel(self.il["slope"][j], sg)
        out["3a"] = rel(self.il["order"][j], sg)
        v = self.il["tang"][j]; out["3b"] = "unknown" if not np.isfinite(v) else "yes" if v else "no"
        out["4a"] = rel(self.il["hist"][j], sg)
        out["4b"] = rel(self.il["dhist"][j], sg)
        i1 = s["i1"]; c = self.shape["c"]
        assert self.shape["end"][i1] <= T
        net = c[i1] - c[i1 - 12] if i1 >= 12 else np.nan
        out["5a"] = rel(net, sg)
        out["5b"] = "unknown" if not np.isfinite(net) else "fast" if abs(net) > 2 * s["A"] else "notfast"
        h = k(self.bb)
        out["6"] = "yes" if any(x["start"] <= h and (x["end"] is None or h < x["end"]) for x in self.boxes) else "no"
        q = min(s["members"]); out["7a"] = "original" if self.first[q] == sg else "flipped"
        k1 = int(np.searchsorted(self.line["end"], self.shape["start"][i1], side="right"))
        assert self.line["end"][k1 - 1] <= T
        start = min(p[0] for m in s["members"] for p in self.W.L[m]["pts"][:1])
        lo, hi_, A = s["lo"] - 0.25 * s["A"], s["hi"] + 0.25 * s["A"], s["A"]
        n, away = 0, True
        for x in range(start, k1):
            l_, h_ = self.line["l"][x], self.line["h"][x]
            if away and l_ <= hi_ and h_ >= lo: n, away = n + 1, False
            elif not away and (l_ >= s["hi"] + A or h_ <= s["lo"] - A): away = True
        out["7b"] = "1" if n <= 1 else "2" if n == 2 else "3+"
        m = k(self.m1)
        out["8"] = "unknown" if not np.isfinite(self.adr[m]) else "yes" if self.so[m] > self.adr[m] else "no"
        return out


def trades(size, W, S):
    d = pd.read_csv(ROOT / f"research_pdca/entry3/tables/trades_{size}.csv")
    d = d[[(e, t) in ENTRIES for e, t in zip(d.entry, d.tgt)]].reset_index(drop=True)
    idx = {}
    for e in dict.fromkeys(x for x, _ in ENTRIES):
        for s in S[e]:
            key = (e, s["side"], s["i1"], s["t"]); assert key not in idx; idx[key] = s
    d["T"] = pd.to_datetime(d.entry_time_jst) - pd.Timedelta("9h")
    d["year"] = np.where(d["T"] < MID, 1, 2)
    return d, [idx[(r.entry, r.side, r.first_low_bar, r.signal_bar)] for r in d.itertuples()]


def main():
    rb = boxes_e2(box_bars()["H4"]); assert len(rb) == 13, len(rb)
    m1 = load("tiny")[0].B["M15"]                                   # M1 bid bars
    for size in ("small", "tiny"):
        W, S = load(size); assert W.t[-1] < np.datetime64("2024-02-01", "ns")
        d, sig = trades(size, W, S)
        C = Ctx(size, W, m1)
        T = d["T"].values.astype("datetime64[ns]")
        R = pd.DataFrame([C.read(s, t) for s, t in zip(sig, T)])
        out = pd.concat([d[["size", "entry", "tgt", "side", "first_low_bar", "signal_bar", "entry_time_jst", "year", "pips"]], R], axis=1)
        out.to_csv(HERE / f"tables/readings_{size}.csv", index=False)
        print(size, out.groupby(["entry", "tgt", "year"]).pips.agg(["size", "sum"]).round(0).to_string())
        # cut-off check: 10 entries, readings rebuilt with all bars after the entry removed
        for z in sorted(np.random.default_rng(123).choice(len(d), 10, replace=False)):
            got = Ctx(size, W, m1, cut=T[z]).read(sig[z], T[z])
            diff = {k: (got[k], R.iloc[z][k]) for k in got if got[k] != R.iloc[z][k]}
            print("cut-check", size, d.entry_time_jst[z], "identical" if not diff else diff, flush=True)


if __name__ == "__main__":
    main()
