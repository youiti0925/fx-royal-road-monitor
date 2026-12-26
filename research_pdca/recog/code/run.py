"""python run.py PAIR : recognise, simulate, random-entry draws -> out/res_PAIR.pkl"""
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parents[2] / "code"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(CODE), str(CODE / "xpair")]
sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"  # LATE is used as a third check only

import xlib  # noqa: E402
from xlib import data, features, sim  # noqa: E402
from rec import Recogniser  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "out"
H = pd.Timedelta(hours=1)
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
PERIODS = {"TRAIN": ("2022-01-01", "2024-01-01"), "TEST": ("2024-01-01", "2025-07-01"),
           "LATE": ("2025-07-01", "2027-01-01")}
TARGETS = ["1R", "2R", "level"]
N_RAND = 500


def h1_frame(m1):
    h1 = data.resample(m1, "1h")
    pc = h1.bc.shift()
    tr = pd.concat([h1.bh - h1.bl, (h1.bh - pc).abs(), (h1.bl - pc).abs()], axis=1).max(axis=1)
    h1["atr"] = tr.rolling(14).mean()
    h1["day"] = data.trading_day(h1.index)
    gap = h1.index.to_series().diff() > pd.Timedelta(hours=100)  # missing week(s): restart all objects
    h1["seg"] = gap.cumsum().values
    return h1


def recognise(h1, pair):
    r = Recogniser(h1.bo.values, h1.bh.values, h1.bl.values, h1.bc.values, h1.atr.values,
                   pd.DatetimeIndex(h1.day), h1.seg.values, PAIRS.index(pair))
    r.run()
    return r


def period_of(t):
    for k, (a, b) in PERIODS.items():
        if pd.Timestamp(a) <= t < pd.Timestamp(b):
            return k
    return None


class Factors:
    def __init__(self, h1, m1, pair):
        self.h1, self.pair, self.pip = h1, pair, xlib.pip_of(pair)
        self.h4 = data.resample(m1, "4h").bc
        g = h1.groupby("day")
        self.d = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last()})
        e = pd.read_csv(data.ROOT / "owner_inputs" / "history_events_long.csv")
        self.cur = set(e.currency)
        e = e[e.currency.isin([pair[:3], pair[3:]])]
        self.events = pd.DatetimeIndex(sorted(set(pd.to_datetime(e.ts_utc, utc=True).dt.tz_localize(None))))

    def __call__(self, t_bar, side, obj_px, a):
        h1 = self.h1
        close_t = h1.index[t_bar] + H
        day = h1.day.iat[t_bar]
        f = {"hour": close_t.hour, "session": ["asia", "london", "ny", "late"][int(np.searchsorted([7, 12, 17], close_t.hour, "right"))]}
        i4 = self.h4.index.searchsorted(close_t - 4 * H, "right")
        j = self.d.index.searchsorted(day)
        for nm, ser in (("h4", self.h4.iloc[max(0, i4 - 75):i4]), ("d1", self.d.c.iloc[max(0, j - 75):j])):
            st = features.trend(ser)["trend"]
            f[f"{nm}_align"] = st * side
        tol = 0.25 * a
        near = []
        step = 50 * self.pip
        if abs(obj_px - round(obj_px / step) * step) <= tol:
            near.append("round")
        if j:
            hi, lo, cl = self.d.h.iat[j - 1], self.d.l.iat[j - 1], self.d.c.iat[j - 1]
            p = (hi + lo + cl) / 3
            if any(abs(obj_px - x) <= tol for x in (p, 2 * p - lo, 2 * p - hi, p + hi - lo, p - hi + lo)):
                near.append("pivot")
            if any(abs(obj_px - (lo + q * (hi - lo))) <= tol for q in (.382, .5, .618)):
                near.append("fib")
        f["near_formula_level"] = "+".join(near) or "none"
        if close_t < features.EVENTS_FROM or not len(self.events):
            f["event"] = "unknown"
        else:
            e = self.events
            f["event"] = ("within_2h" if ((e >= close_t - 2 * H) & (e <= close_t + 2 * H)).any() else
                          "within_24h_ahead" if ((e > close_t + 2 * H) & (e <= close_t + 24 * H)).any() else "none")
        return f


def next_level(levels, side, entry):
    """Near edge of the closest alive respected/named level ahead of the entry."""
    c = [lo for lo, hi in levels if lo > entry] if side > 0 else [hi for lo, hi in levels if hi < entry]
    return (min(c) if side > 0 else max(c)) if c else None


def main(pair):
    t0 = time.time()
    xlib.use_pair(pair)
    mkt = sim.Market()
    h1 = h1_frame(mkt.m1)
    r = recognise(h1, pair)
    fac = Factors(h1, mkt.m1, pair)
    pip = xlib.pip_of(pair)
    # one trade per (group, trigger, bar, side): most touched / respected / H&S first
    best, coin = {}, {}
    for s in r.out:
        k = (s["group"], s["trigger"], s["bar"], s["side"])
        rank = (not s["far"], np.nan_to_num(s["geo"].get("touches", 0)), s["geo"].get("src") == "respected", -s["dist_atr"])
        coin[k] = coin.get(k, 0) + 1
        if k not in best or rank > best[k][0]:
            best[k] = (rank, s)
    sigs, skips = [], []
    for k, (_, s) in best.items():
        t, side, a = s["bar"], s["side"], s["atr"]
        close_t = h1.index[t] + H
        per = period_of(close_t)
        if per is None:
            continue
        base = {"pair": pair, "group": s["group"], "trigger": s["trigger"], "period": per, "bar": t,
                "signal_close": close_t, "side": side}
        if s["far"]:
            skips.append(base | {"why": "far"})
            continue
        i, why = mkt.entry_index(close_t)
        if why:
            skips.append(base | {"why": why})
            continue
        entry = mkt.entry_price(i, side)
        ext = h1.bl.iat[t] if side > 0 else h1.bh.iat[t]
        stop = side * min(side * s["edge"], side * ext) - side * 0.25 * a
        stop = side * min(side * stop, side * (entry - side * 0.75 * a))
        risk = side * (entry - stop)
        meta = base | {"dist_atr": s["dist_atr"], "atr_pips": a / pip, "coincident": coin[k]}
        if s["group"] == 0:
            meta |= fac(t, side, s["obj_px"], a) | {"geo": s["geo"]}
            meta |= {x: s["geo"].get(x) for x in ("touches", "src", "age", "slope_atr", "height_atr", "pattern", "width")}
        for tg in TARGETS:
            if tg == "level":
                target = next_level(r.respected_at.get(t, []), side, entry)
                if target is None or side * (target - entry) < risk:
                    continue
            else:
                target = entry + side * int(tg[0]) * risk
            sigs.append({"signal_close": close_t, "side": side, "stop": stop, "target": target, "min_rr": 0.0,
                         "deadline": close_t + 96 * H, "timeout_h": 48, "meta": meta | {"tg": tg}})
    tr, sk = sim.simulate(mkt, sigs)
    print(pair, "recognised+simulated", len(tr), sk, f"{time.time() - t0:.0f}s", flush=True)
    tr["R8"] = (tr.gross_pips - 0.8) / tr.risk_pips

    # random entries matched on hour, side, stop/target distance and 48 h exit, same period (real trades)
    days = pd.DatetimeIndex(sorted(set(mkt.m1.index.normalize())))
    days = days[days.weekday < 5]
    cache, memo = {}, {}
    draws = {}
    rng = np.random.default_rng(20261223)
    for t in tr[tr.group == 0].itertuples():
        key = (t.period, t.entry_time.hour)
        if key not in cache:
            a, b = (pd.Timestamp(x) for x in PERIODS[t.period])
            found = (mkt.entry_index(d + pd.Timedelta(hours=key[1]))[0] for d in days[(days >= a) & (days < b)])
            cache[key] = np.array([i for i in found if i is not None])
        pool = cache[key]
        picks = pool[rng.integers(0, len(pool), N_RAND)]
        sd, td, side = abs(t.entry - t.stop), abs(t.target - t.entry), t.side
        res = np.empty(N_RAND)
        for j, i in enumerate(picks):
            e = mkt.ao[i] if side > 0 else mkt.bo[i]
            _, px, _ = mkt.run(i, side, e - side * sd, e + side * td, mkt.ts[i] + np.timedelta64(48, "h"))
            res[j] = (side * (px - e) / pip - 0.3) / (sd / pip)
        k = (t.trigger, t.tg, t.period)
        draws[k] = draws.get(k, 0) + res
    meta = {"rows_h1": len(h1), "lines_log": r.lines_log, "pattern_log": r.pattern_log, "runtime": time.time() - t0}
    with open(OUT / f"res_{pair}.pkl", "wb") as f:
        pickle.dump({"trades": tr, "skips": pd.DataFrame(skips), "draws": draws, "meta": meta, "h1": h1}, f)
    print(pair, f"done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
