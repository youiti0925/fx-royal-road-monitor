"""usage: python run.py 1|2 workdir   (rules: ../PLAN.md; experiment only)"""
import ctypes
import gzip
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/experiment_1y/code"))
import numpy as np
import pandas as pd
import more as M          # entries, once(), Sim, Pools (unchanged)

O, D, PIP = M.O, M.D, M.PIP
OUT = Path(__file__).resolve().parents[1] / "tables"
YEARS = {1: ("2022-02-11", "2023-02-01", "2022-08-06"), 2: ("2023-02-01", "2024-02-01", "2023-08-01")}
ROWS = (("E1", "push", "s786"), ("E1", "swing", "sstart"), ("E2", "push", "s786"), ("E2", "push", "sstart"))
EXITS = ("fixed", "own", "atr1", "atr2")
DAYS = (1, 3, 5)
DRAWS = 1000


def load(end):
    parts = []
    for y in range(2022, end.year + 1):
        buf = io.StringIO()
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            buf.write(f.readline())
            for line in f:
                if pd.Timestamp(year=int(line[6:10]), month=int(line[:2]), day=int(line[3:5])) >= end:
                    break
                buf.write(line)
        buf.seek(0)
        d = pd.read_csv(buf)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d)
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    assert m.t.max() < end
    O.check_bars(m.t.values)
    m1 = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))
    return D.Market(m1=m1[["t", "o", "h", "l", "c", "ac"]]), m


def last_closed(mk, tf, ends):
    b = mk.bars(tf)
    n = np.searchsorted(b.end.astype("datetime64[ns]"), ends, side="right") - 1
    return np.where(n >= 0, b.a[np.clip(n, 0, None)], np.nan)


class Ev:
    def __init__(self, mk, m, sim):
        self.sim = sim
        self.atr = {(tf, h): last_closed(mk, h, sim.bars[tf].end) for tf in ("M15",) for h in ("H4", "H1", "D")}
        self.askopen = m.AskOpen.values.astype(float)
        self.bidopen = m.BidOpen.values.astype(float)

    def run(self, x, e, cost):
        """pips per exit [n, 4] and move after k days in daily ATR [n, 3]."""
        sim = self.sim
        n = len(x)
        out, mv = np.full((n, 4), np.nan), np.full((n, len(DAYS)), np.nan)
        at, px = ctypes.c_long(), ctypes.c_double()
        for r, (tf, ladder, s, ds, dt) in enumerate(zip(x.tf, x.ladder, x.s, x.dstop, x.dtarget)):
            k, sg = int(e[r]), int(s)
            b = sim.bars[tf]
            i, bidc = int(sim.iend[tf][k]), b.c[k]
            entry = bidc + sim.spread_close[cost][i - 1] if sg > 0 else bidc
            o, h, l = sim.side[cost, sg]
            a = self.atr[tf, ladder.split(">")[0]][k]
            for j, (dstop, dtar) in enumerate(((1.5 * ds, 0.2 * dt), (ds, dt), (a, a), (2 * a, 2 * a))):
                stop, target = round(bidc - sg * dstop, 6), round(bidc + sg * dtar, 6)
                sim.f(o, h, l, sim.n, i, sg * stop, sg * target, ctypes.byref(at), ctypes.byref(px))
                if at.value >= 0:
                    out[r, j] = sg * (sg * px.value - entry) / PIP
            when = pd.Timestamp(b.end[k])
            datr = self.atr[tf, "D"][k]
            for j, d in enumerate(DAYS):
                day = np.busday_offset(when.date(), d, roll="forward")
                target_t = np.datetime64(day, "ns") + np.timedelta64((when - when.normalize()).value, "ns")
                q = int(np.searchsorted(sim.t, target_t))
                if q < sim.n:
                    if sg > 0:
                        p = self.bidopen[q]
                    else:
                        p = max(self.askopen[q], self.bidopen[q] + cost * PIP)
                    mv[r, j] = sg * (p - entry) / datr
        return out, mv


def summarize(v):
    y = v[np.isfinite(v)]
    n, w = len(y), int((y > 0).sum())
    lo, hi = O.wilson(w, n)
    run = best = 0
    for q in y > 0:
        run = 0 if q else run + 1
        best = max(best, run)
    return dict(n=n, open=int(len(v) - n), wins=w, win_rate=w / n, ci_low=lo, ci_high=hi, total=y.sum(),
                mean=y.mean(), worst=y.min(), losing_run=best)


def main(year, work):
    start, end, split = (pd.Timestamp(v) for v in YEARS[year])
    O.START, O.END, M.SPLIT = start, end, split
    mk, raw = load(end)
    sim = M.Sim(mk, raw, work)
    pools = M.Pools(mk, sim)
    ev = Ev(mk, raw, sim)
    z = M.zone_entries(mk)
    z = z[(z.time >= start) & (z.time < end) & z.ladder.isin(M.BIG_W)].reset_index(drop=True)
    weeks = (end - start).days / 7
    res, trades = [], []
    for ri, (kind, wave, stopread) in enumerate(ROWS):
        x = M.once(z[(z.kind == kind) & (z.wave == wave) & (z.stopread == stopread)])
        x = x.sort_values("time", kind="stable").reset_index(drop=True)
        name = f"{kind} {wave} {stopread}"
        half1 = (x.time < split).values
        real = {c: ev.run(x, x.e.values, c) for c in M.COSTS}
        rng = np.random.default_rng([11, year, ri])
        keys = ("n", "win_rate", "total", "mean")
        rand = {(c, col): [] for c in M.COSTS for col in range(7)}
        for _ in range(DRAWS):
            e = pools.draw(x, rng)
            for c in M.COSTS:
                out, mv = ev.run(x, e, c)
                for col, v in enumerate(np.c_[out, mv].T):
                    y = v[np.isfinite(v)]
                    rand[c, col].append((len(y), (y > 0).mean(), y.sum(), y.mean()))
        for c in M.COSTS:
            out, mv = real[c]
            for col, (ex, v) in enumerate(zip(EXITS + tuple(f"move{d}d" for d in DAYS), np.c_[out, mv].T)):
                st = summarize(v)
                R = pd.DataFrame(rand[c, col], columns=keys)
                st.update(year=year, row=name, exit=ex, cost=c, entries=len(x), per_week=len(x) / weeks,
                          h1_n=int(np.isfinite(v[half1]).sum()), h1_wins=int((v[half1] > 0).sum()),
                          h1_total=np.nansum(v[half1]), h2_n=int(np.isfinite(v[~half1]).sum()),
                          h2_wins=int((v[~half1] > 0).sum()), h2_total=np.nansum(v[~half1]))
                for key in ("win_rate", "total", "mean"):
                    st[f"rand_{key}"] = R[key].mean()
                    st[f"rand_{key}_p95"] = R[key].quantile(0.95)
                    st[f"p_{key}"] = (R[key] >= st[key] - 1e-9).mean()
                res.append(st)
                trades.append(pd.DataFrame(dict(year=year, row=name, exit=ex, cost=c, time=x.time, ladder=x.ladder,
                                                side=x.s, value=v)))
        print("done", year, name, len(x), flush=True)
    pd.DataFrame(res).round(4).to_csv(OUT / f"summary_y{year}.csv", index=False)
    pd.concat(trades).round(4).to_csv(OUT / f"trades_y{year}.csv", index=False)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
