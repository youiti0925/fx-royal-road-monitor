"""Repaired royal road against random and against the current system (experiment; ../PLAN.md).
usage: python run.py <lists.pkl> <scratch dir>"""
import ctypes, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE.parent / "tables"
sys.path.insert(0, str(HERE))
sys.path.append(str(ROOT / "research_pdca/zone_year2/check"))
import numpy as np
import pandas as pd

import lists as LS
import own
import data

D_mirror = data.mirror

PIP, DRAWS, FLOOR = 0.01, 1000, 0.4
CUT, START, MID = LS.CUT, LS.START, pd.Timestamp("2023-02-01")
YEARS = {1: (START, MID), 2: (MID, CUT)}
WEEKS = {y: (b - a).days / 7 for y, (a, b) in YEARS.items()}
SIZES = dict(big=("H4>M15", "H1>M15"), small=("M15>M5", "M15>M1", "M5>M1"))

M = LS.load_m1()
mk = LS.market(M)
T1 = M.t.values.astype("datetime64[ns]")
NM = len(T1)
col = lambda k: np.ascontiguousarray(M[k].values, dtype=float)
bo, bh, bl, bc = (col(k) for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
ao, ah, al = (np.ascontiguousarray(np.maximum(col(a), b + FLOOR * PIP)) for a, b in
              (("AskOpen", bo), ("AskHigh", bh), ("AskLow", bl)))
SCR = Path(sys.argv[2])
subprocess.run(["gcc", "-O2", "-shared", "-fPIC", str(HERE / "walk.c"), "-o", str(SCR / "walk.so")], check=True)
C = ctypes.CDLL(str(SCR / "walk.so")).walk
P = lambda a: a.ctypes.data_as(ctypes.c_void_p)


class Frame:
    def __init__(self, tf):
        b = mk.bars(tf)
        self.end, self.a = b.end, b.a
        self.start = np.searchsorted(T1, b.end).astype(np.int64)
        self.barend = np.zeros(NM, np.uint8)
        self.barend[np.clip(self.start - 1, 0, None)] = 1
        state = {}
        for hf in ("D", "H4"):
            h = mk.bars(hf)
            j = np.searchsorted(h.end, b.end, side="right") - 1
            state[hf] = np.where(j >= 0, mk.state(hf, 5)[0][np.maximum(j, 0)], 0)
        self.pool = {}
        for y, (p, q) in YEARS.items():
            inyear = (b.end >= np.datetime64(p)) & (b.end < np.datetime64(q)) & np.isfinite(b.a) & (self.start < NM)
            for s in (1, -1):
                self.pool[y, s] = np.flatnonzero(inyear & (state["D"] == s) & (state["H4"] == s))


FR = {tf: Frame(tf) for tf in ("M15", "M5", "M1")}


def walk(F, start, side, ctype, stop, target, bidonly=False):
    n = len(start)
    start = np.ascontiguousarray(start, np.int64)
    side, ctype = np.ascontiguousarray(side, np.int8), np.ascontiguousarray(ctype, np.int8)
    stop, target = np.ascontiguousarray(stop, float), np.ascontiguousarray(target, float)
    pin, pout, xi, res = np.zeros(n), np.zeros(n), np.zeros(n, np.int64), np.zeros(n, np.int8)
    C(ctypes.c_long(n), ctypes.c_long(NM), P(start), P(side), P(ctype), P(stop), P(target), ctypes.c_int(int(bidonly)),
      P(bo), P(bh), P(bl), P(bc), P(ao), P(ah), P(al), P(F.barend), P(pin), P(pout), P(xi), P(res))
    pips = np.where(res == 1, side * (pout - pin) / PIP - (FLOOR if bidonly else 0), np.nan)
    return pips, pin, pout, xi, res


# ------------------------------------------------ one list
def fill_prices(F, e, s, bidonly):
    i = np.minimum(F.start[e], NM - 1)
    return np.where((s > 0) & (not bidonly), ao[i], bo[i])


def trades(d, bidonly=False):
    """d: rows with ladder, s, e, level, ctype, tp. Real outcomes."""
    d = d.copy()
    for c in ("pips", "pin", "pout", "res"):
        d[c] = np.nan
    d["exit_time"] = pd.NaT
    for tf, x in d.groupby(d.ladder.str.split(">").str[1]):
        F = FR[tf]
        pips, pin, pout, xi, res = walk(F, F.start[x.e.values.astype(int)], x.s.values, x.ctype.values, x.level.values,
                                        x.tp.values, bidonly)
        d.loc[x.index, "pips"], d.loc[x.index, "pin"], d.loc[x.index, "pout"], d.loc[x.index, "res"] = pips, pin, pout, res
        d.loc[x.index, "exit_time"] = pd.to_datetime(np.where(xi >= 0, T1[np.clip(xi, 0, None)], np.datetime64("NaT", "ns")))
    return d


def randoms(d, year, bidonly=False, sym=None, seed=0):
    """(n x DRAWS) pips of random entries: same year, daily and 4h agree with the side, same stop / target distance.
    sym: +-sym x ATR of the random bar instead of the chart distances."""
    rng = np.random.default_rng(20261227 + seed)
    out = np.full((len(d), DRAWS), np.nan, np.float32)
    R = d.reset_index(drop=True)
    for (tf, s), x in R.groupby([R.ladder.str.split(">").str[1], "s"]):
        F = FR[tf]
        n = len(x)
        e = x.e.values.astype(int)
        pool = F.pool[year, int(s)]
        r = pool[rng.integers(len(pool), size=(n, DRAWS))].ravel()
        side = np.full(n * DRAWS, int(s))
        fill = fill_prices(F, r, side, bidonly)
        if sym:
            ds = dt = sym * F.a[r]
            ct = np.zeros(n * DRAWS)
        else:
            f0 = fill_prices(F, e, x.s.values, bidonly)
            ds = np.repeat(np.maximum(s * (f0 - x.level.values), 0.1 * PIP), DRAWS)
            dt = np.repeat(np.maximum(s * (x.tp.values - f0), 0.1 * PIP), DRAWS)
            ct = np.repeat(x.ctype.values, DRAWS)
        pips = walk(F, F.start[r], side, ct, fill - s * ds, fill + s * dt, bidonly)[0]
        out[x.index.values] = pips.reshape(n, DRAWS)
    return out


def symmetric(d, bidonly=False):
    x = d.copy()
    for tf, y in d.groupby(d.ladder.str.split(">").str[1]):
        F = FR[tf]
        e = y.e.values.astype(int)
        f = fill_prices(F, e, y.s.values, bidonly)
        x.loc[y.index, "level"] = f - y.s.values * 2 * F.a[e]
        x.loc[y.index, "tp"] = f + y.s.values * 2 * F.a[e]
    x["ctype"] = 0
    return trades(x, bidonly)


def stats(d, label, bidonly=False, random=True, seed=0):
    rows = []
    t = trades(d, bidonly) if len(d) else d.assign(pips=[], res=[], exit_time=[])
    sm = symmetric(d, bidonly) if len(d) else t
    for y, (p, q) in YEARS.items():
        m = (t.time >= p) & (t.time < q)
        x = t[m]
        r = dict(label, year=y, entries=len(x), per_week=round(len(x) / WEEKS[y], 2))
        done = x[x.pips.notna()]
        r.update(open=len(x) - len(done), wins=int((done.pips > 0).sum()), losses=int((done.pips <= 0).sum()))
        n = len(done)
        if n:
            cum = done.sort_values("exit_time").pips.cumsum().values
            aw = done.pips[done.pips > 0].mean() if (done.pips > 0).any() else np.nan
            al_ = -done.pips[done.pips <= 0].mean() if (done.pips <= 0).any() else np.nan
            r.update(avg_win=round(aw, 1), avg_loss=round(al_, 1), breakeven_win=round(100 * al_ / (aw + al_), 1))
            r.update(win=round(100 * (done.pips > 0).mean(), 1), pips=round(done.pips.sum()), yen=round(done.pips.sum() * 100),
                     worst=round(done.pips.min()), maxdd=round((np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum]).max()))
        if n and random:
            z = randoms(x, y, bidonly, seed=seed + y)[x.pips.notna().values]
            ok = np.isfinite(z)
            cnt = np.maximum(ok.sum(axis=0), 1)
            tot = np.nansum(z, axis=0, dtype=float) / cnt * n
            win = (np.nan_to_num(z, nan=-1.0) > 0).sum(axis=0) / cnt * 100
            obs_w = 100 * (done.pips > 0).mean()
            r.update(r_pips_mean=round(tot.mean()), r_pips_p95=round(np.quantile(tot, .95)),
                     p_pips=round((1 + int((tot >= done.pips.sum() - 1e-9).sum())) / (DRAWS + 1), 3),
                     r_win_mean=round(win.mean(), 1), r_win_p95=round(np.quantile(win, .95), 1),
                     p_win=round((1 + int((win >= obs_w - 1e-9).sum())) / (DRAWS + 1), 3))
            sx = sm[m]
            sd = sx[sx.pips.notna()]
            z = randoms(sx, y, bidonly, sym=2, seed=seed + 10 + y)[sx.pips.notna().values]
            ok = np.isfinite(z)
            win = (np.nan_to_num(z, nan=-1.0) > 0).sum(axis=0) / np.maximum(ok.sum(axis=0), 1) * 100
            obs_w = 100 * (sd.pips > 0).mean()
            r.update(sym2_win=round(obs_w, 1), sym2_random=round(win.mean(), 1),
                     p_sym2=round((1 + int((win >= obs_w - 1e-9).sum())) / (DRAWS + 1), 3))
        rows.append(r)
    return rows, t


# ------------------------------------------------ lists
ALL = None


def make(part, size, defects=()):
    """part: B_all, B, AB, BC, ABC, A, AC, C. defects: set of 'a','b','c','d','e1','e2','e3'."""
    D = set(defects)
    key = "m0" if "e1" in D else "e3" if "e3" in D else "main"
    if part in ("B_all", "B", "AB", "BC", "ABC"):
        d = ALL[ALL.fam == "P"]
        if "c" not in D:
            d = d[d.candle.astype(bool)]
        if "e2" in D:
            d = d[d.pattern.isin(LS.OLD_TYPES)]
        tp = d.z_old if "e3" in D else d.z
        end = tp
        half = 0.0
        if {"d", "e1", "e3"} <= D:                      # all together: old end, no margin, no touch order
            A = (d.bottom >= end - 0.618 * (end - d.a)) & (d.bottom <= end - 0.5 * (end - d.a))
        elif "d" in D:
            A = d.A_pf.astype(bool)
        else:
            A = d[{"m0": "A_m0", "e3": "A_e3", "main": "A"}[key]].astype(bool)
        c = d.C.astype(bool)
        keep = dict(B_all=c | ~c, B=~A & ~c, AB=A & ~c, BC=~A & c, ABC=A & c)[part]
        d = d[keep].assign(level=d.stop, ctype=0, tp=tp)
    else:
        name = dict(A="A", AC="AC", C="LINE")[part]
        if "c" in D:
            name += "_nocandle"
        fam = name if part == "C" else f"{name}|{key}"
        d = ALL[ALL.fam == fam]
        wick = "b" in D and part != "A"
        d = d.assign(level=d.wick_stop if wick else d.close_stop, ctype=0 if wick else 1, tp=d.z)
    d = d[d.ladder.isin(SIZES[size]) & (d.block == "")]
    d = d[(d.entry > d.level) & ((d.tp - d.entry) >= 2 * (d.entry - d.level))]       # K56 (buy form)
    d = d.assign(level=d.s * d.level, tp=d.s * d.tp)
    d = d.sort_values(["time", "ladder"], kind="stable").drop_duplicates(["s", "opp"]).drop_duplicates(["s", "time"])
    return d.reset_index(drop=True)


def pooled(parts, size, defects=()):
    d = pd.concat([make(p, size, defects) for p in parts], ignore_index=True)
    return d.sort_values(["time", "ladder"], kind="stable").drop_duplicates(["s", "opp"]) \
        .drop_duplicates(["s", "time"]).reset_index(drop=True)


LISTS = [("(i) triple A+B+C", ("ABC",)), ("(ii) two of three", ("AB", "BC", "AC")),
         ("(iii) A zone alone", ("A",)), ("(iii) B pattern alone", ("B_all",)), ("(iii) C line alone", ("C",)),
         ("pattern family: B only (1 ground)", ("B",)), ("pattern family: A+B", ("AB",)),
         ("pattern family: B+C", ("BC",)), ("pattern family: A+B+C", ("ABC",)),
         ("pattern family: 2 grounds", ("AB", "BC")), ("candle family: A+C", ("AC",))]


def current():
    Dd = own.Data(own.load())
    assert Dd.m.t.max() < CUT
    d = own.rows_for(own.all_visits(Dd), "E2")
    e = np.searchsorted(FR["M15"].end, d.time.values.astype("datetime64[ns]"))
    assert (FR["M15"].end[e] == d.time.values).all()
    return pd.DataFrame(dict(ladder=d.htf + ">M15", s=d.s, e=e, time=d.time, level=d.stop, tp=d.target, ctype=0))


def main():
    global ALL
    ALL = pd.read_pickle(sys.argv[1])
    ALL["opp"] = ALL.opp.astype(str)
    rows, seed = [], 0
    cur = current()
    r, ct = stats(cur, dict(table="main", list="current system (zone E2)", size="big"), seed=999)
    rows += r
    for size in SIZES:
        for name, parts in LISTS:
            seed += 20
            d = pooled(parts, size)
            r, t = stats(d, dict(table="main", list=name, size=size), seed=seed)
            rows += r
            if len(t):
                t.to_csv(OUT / f"trades_{size}_{'_'.join(parts)}.csv", index=False, float_format="%.6g")
            print(name, size, [(x["entries"], x.get("pips"), x.get("p_pips")) for x in r], flush=True)
    pd.DataFrame(rows).to_csv(OUT / "retest.csv", index=False)
    # ------------------------------------------- before / after
    rows = []
    steps = [("repaired", ()), ("+a bid-only exits", ("a",)), ("+b wick line stop", ("b",)), ("+c no candle", ("c",)),
             ("+d pattern first", ("d",)), ("+e1 no margin", ("e1",)), ("+e2 no flags/triangles", ("e2",)),
             ("+e3 old fib end", ("e3",)), ("all defects", ("a", "b", "c", "d", "e1", "e2", "e3"))]
    applies = dict(ABC="acde1 e2 e3", B_all="ac e2 e3", AC="abce1 e3", C="abc")
    for size in SIZES:
        for name, parts in (("triple A+B+C", ("ABC",)), ("two of three", ("AB", "BC", "AC")), ("pattern alone", ("B_all",)),
                            ("line alone", ("C",))):
            for k, (step, D) in enumerate(steps):
                d = pooled(parts, size, D)
                r, _ = stats(d, dict(table="before_after", list=name, size=size, step=step), bidonly="a" in D,
                             seed=5000 + 20 * len(rows) // 2)
                rows += r
            print("ba", name, size, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "before_after.csv", index=False)


if __name__ == "__main__":
    main()
