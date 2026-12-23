"""All tests of DESIGN.md on 2022-26 only. Opens data/ohlc/fxcm_m1/ and nothing else."""
import glob
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "research_pdca/flows/out"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
START, END = pd.Timestamp("2022-01-03"), pd.Timestamp("2026-12-18")
TK, NY, LN = "Asia/Tokyo", "America/New_York", "Europe/London"
EPS = 1e-9
HOL = """2022 01-10 02-11 02-23 03-21 04-29 05-03 05-04 05-05 07-18 08-11 09-19 09-23 10-10 11-03 11-23
2023 01-02 01-09 02-23 03-21 05-03 05-04 05-05 07-17 08-11 09-18 10-09 11-03 11-23
2024 01-01 01-08 02-12 02-23 03-20 04-29 05-03 05-06 07-15 08-12 09-16 09-23 10-14 11-04
2025 01-01 01-13 02-11 02-24 03-20 04-29 05-05 05-06 07-21 08-11 09-15 09-23 10-13 11-03 11-24
2026 01-01 01-12 02-11 02-23 03-20 04-29 05-04 05-05 05-06 07-20 08-11 09-21 09-22 09-23 10-12 11-03 11-23"""
HOLS = {pd.Timestamp(f"{l.split()[0]}-{d}") for l in HOL.splitlines() for d in l.split()[1:]}


def tbd(d):
    return d.weekday() < 5 and d not in HOLS and (d.month, d.day) not in {(12, 31), (1, 1), (1, 2), (1, 3)}


def calendars():
    calw, calh, me_t, me_l = set(), set(), set(), set()
    for m in pd.period_range("2022-01", "2026-12", freq="M"):
        for n in {5, 10, 15, 20, 25, min(30, m.days_in_month), m.days_in_month}:
            w = h = pd.Timestamp(m.year, m.month, n)
            while w.weekday() > 4:
                w -= pd.Timedelta(days=1)
            while not tbd(h):
                h -= pd.Timedelta(days=1)
            calw.add(w)
            calh.add(h)
        last = pd.Timestamp(m.year, m.month, m.days_in_month)
        a = b = last
        while not tbd(a):
            a -= pd.Timedelta(days=1)
        while b.weekday() > 4:
            b -= pd.Timedelta(days=1)
        b = {pd.Timestamp("2024-03-29"): pd.Timestamp("2024-03-28"),
             pd.Timestamp("2026-08-31"): pd.Timestamp("2026-08-28")}.get(b, b)
        me_t.add(a)
        me_l.add(b)
    cut = lambda s: {d for d in s if START <= d <= END}
    return cut(calw), cut(calh), cut(me_t), cut(me_l)


CALW, CALH, ME_T, ME_L = calendars()
DAYS = list(pd.date_range(START, END, freq="D"))
WEEK = [d for d in DAYS if d.weekday() < 5]
TBDS = [d for d in WEEK if tbd(d)]
ORD = [d for d in TBDS if d not in CALH]
S = lambda s: sorted(s)


class Px:
    def __init__(self, pair):
        self.pair, self.pip = pair, 0.01 if pair.endswith("JPY") else 0.0001
        files = sorted(glob.glob(str(ROOT / f"data/ohlc/fxcm_m1/{pair}_m1_*.csv.gz")))
        d = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
        t = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        d["t"] = (t - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1)
        d = d.drop_duplicates("t").sort_values("t")
        self.t = d.t.to_numpy()
        for k in ("Open", "High", "Low", "Close"):
            b = d["Bid" + k].to_numpy()
            setattr(self, "b" + k[0].lower(), b)
            setattr(self, "a" + k[0].lower(), np.maximum(d["Ask" + k].to_numpy(), b))
        self.mo = (self.bo + self.ao) / 2
        self.cache = {}
        self._daily()

    def _daily(self):
        """NY trading days (roll at 17:00 NY): mid close of last bar, bar count."""
        loc = pd.DatetimeIndex(self.t.astype("datetime64[m]").astype("datetime64[ns]")).tz_localize("UTC").tz_convert(NY).tz_localize(None)
        day = (loc + pd.Timedelta(hours=7)).normalize()
        g = pd.DataFrame({"d": day, "c": (self.bc + self.ac) / 2}).groupby("d").c.agg(["last", "size"])
        self.close = g["last"].to_dict()
        full = g[g["size"] >= 600]["last"]
        self.fdays = full.index
        self.s25, self.s75 = full.rolling(25).mean().to_numpy(), full.rolling(75).mean().to_numpy()

    def down(self, day):
        """day = Tokyo date; latest NY day closed at 09:55 JST is dated <= day-1."""
        i = self.fdays.searchsorted(day) - 1
        if i < 0 or np.isnan(self.s75[i]):
            return None
        return bool(self.s25[i] < self.s75[i])

    def mins(self, days, hm, tz):
        """UTC minute number of local hm for every date."""
        k = (hm, tz)
        if k not in self.cache:
            idx = pd.DatetimeIndex([d + pd.Timedelta(f"{hm}:00") for d in [pd.Timestamp("2022-01-02")] + DAYS])
            u = idx.tz_localize(tz).tz_convert("UTC").tz_localize(None)
            m = (u - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1)
            self.cache[k] = dict(zip([pd.Timestamp("2022-01-02")] + DAYS, m))
        return [self.cache[k][d] for d in days]

    def bar(self, m, tol):
        i = int(np.searchsorted(self.t, m))
        return i if i < len(self.t) and self.t[i] - m <= tol else None

    def mid(self, m):
        i = self.bar(m, 0)
        return None if i is None else self.mo[i]

    def trade(self, i, j, side, stop=None, target=None):
        """i entry bar, j time-exit bar; stop = price distance from fill; target = price level.
        Returns net pips at 0.3 cost and exit type."""
        e = self.ao[i] if side > 0 else self.bo[i]
        x, how = (self.bo[j] if side > 0 else self.ao[j]), "time"
        if stop is not None or target is not None:
            lo, hi, op = (self.bl, self.bh, self.bo) if side > 0 else (self.al, self.ah, self.ao)
            adverse, fav = (lo, hi) if side > 0 else (hi, lo)
            none = np.zeros(j - i, bool)
            sl = e - side * stop if stop is not None else None
            hs = side * (adverse[i:j] - sl) <= EPS if stop is not None else none
            ht = side * (fav[i:j] - target) >= -EPS if target is not None else none
            hit = np.flatnonzero(hs | ht)
            if len(hit):
                k = hit[0]
                if hs[k]:
                    x, how = (min if side > 0 else max)(sl, op[i + k]), "stop"
                else:
                    x, how = target, "target"
        return side * (x - e) / self.pip - 0.3, how


class Book:
    def __init__(self, px):
        self.px, self.rows, self.drop, self.info = px, [], Counter(), Counter()

    def add(self, test, st, day, i, j, side, stop=None, target=None):
        p = self.px
        pnl, how = p.trade(i, j, side, stop, target)
        self.rows.append((test, st, day, p.pair, int(p.t[i]), pnl, how, (p.ao[i] - p.bo[i]) / p.pip))

    def window(self, test, st, days, tz, t0, t1, side, stop_pips=30, twin=True):
        p = self.px
        for d, m0, m1 in zip(days, p.mins(days, t0, tz), p.mins(days, t1, tz)):
            i, j = p.bar(m0, 2), p.bar(m1, 5)
            if i is None or j is None or j <= i:
                self.drop[test, st] += 1
                continue
            self.add(test, st, d, i, j, side, stop_pips * p.pip)
            if twin and st == "test":
                self.add(test, "twin", d, i, j, side)


def tokyo(b):
    p = b.px
    win = lambda t, st, days, t1="11:55": b.window(t, st, S(days), TK, "09:55", t1, -1)
    notw = [d for d in WEEK if d not in CALW]
    gx = CALH - ME_T
    if p.pair == "EURJPY":
        win("T01", "test", CALW); win("T01", "control", notw)
        win("T05", "test", ME_T); win("T05", "control", ORD); win("T05", "control2", gx)
        flt = ["T09"]
    else:
        win("T02", "test", CALH); win("T02", "control", ORD)
        win("T03", "test", ME_T); win("T03", "control", ORD); win("T03", "control2", gx)
        win("T04", "test", gx); win("T04", "control", ORD)
        win("T06", "test", CALH, "10:30"); win("T06", "control", ORD, "10:30")
        fri = [d for d in ORD if d.weekday() == 4]
        win("T10", "test", fri); win("T10", "control", [d for d in ORD if d.weekday() < 4])
        b.window("T11", "test", S(CALH), TK, "03:00", "09:55", 1)
        b.window("T11", "control", ORD, TK, "03:00", "09:55", 1)
        flt = ["T07", "T08"]
    for t in flt:
        for days, yes, no in ((S(CALH), "test", "removed"), (ORD, "control", None)):
            keep, rem = [], []
            for d, a, z in zip(days, p.mins(days, "09:00", TK), p.mins(days, "09:54", TK)):
                if t == "T07":
                    f = p.down(d)
                else:
                    ma, mz = p.mid(a), p.mid(z)
                    f = None if ma is None or mz is None else (mz - ma) / p.pip >= 5.0 - 1e-6
                if f is None:
                    b.drop[t, yes] += 1
                else:
                    (keep if f else rem).append(d)
            win(t, yes, keep)
            if no:
                win(t, no, rem)


def london(b):
    p = b.px
    hist, T = [], {k: dict(zip(WEEK, p.mins(WEEK, k, LN))) for k in ("15:00", "16:00", "16:05", "17:00", "18:00")}
    for d in WEEK:
        st = "test" if d in ME_L else "control"
        a, z = p.mid(T["15:00"][d]), p.mid(T["16:00"][d])
        i = p.bar(T["16:05"][d], 2)
        if a is not None and z is not None:
            M = z - a
            if len(hist) >= 20 and abs(M) > np.median(hist[-20:]) + EPS:
                j = p.bar(T["17:00"][d], 5)
                if i is None or j is None:
                    b.drop["T12", st] += 1
                else:
                    side = -1 if M > 0 else 1
                    stop = min(max(abs(M), 10 * p.pip), 30 * p.pip)
                    b.add("T12", st, d, i, j, side, stop)
                    if st == "test":
                        b.add("T12", "twin", d, i, j, side)
            hist.append(abs(M))
        else:
            b.drop["T12", st] += 1
        side = -1 if p.pair == "USDJPY" else 1
        b.window("T13", st, [d], LN, "16:05", "18:00", side)


def shift(hm, n):
    h, m = map(int, hm.split(":"))
    v = h * 60 + m + n
    return f"{v // 60:02d}:{v % 60:02d}"


def cuts(b):
    p = b.px
    specs = [("T14", "T16", NY, "10:00", "12:00", WEEK)]
    if p.pair == "USDJPY":
        specs.append(("T15", "T17", TK, "15:00", "13:30", TBDS))
    for fade, pin, tz, cut, placebo, days in specs:
        for st, c in (("test", cut), ("control", placebo)):
            T = {o: p.mins(days, shift(c, o), tz) for o in (-60, -30, 0, 5, 45)}
            hist = []
            for n, d in enumerate(days):
                a, z = p.mid(T[-30][n]), p.mid(T[0][n])
                if a is None or z is None:
                    b.drop[fade, st] += 1
                else:
                    M = z - a
                    if len(hist) >= 20 and abs(M) > 1.5 * np.median(hist[-20:]) + EPS:
                        i, j = p.bar(T[5][n], 2), p.bar(T[45][n], 5)
                        if i is None or j is None:
                            b.drop[fade, st] += 1
                        else:
                            side = -1 if M > 0 else 1
                            b.add(fade, st, d, i, j, side, min(max(abs(M), 8 * p.pip), 30 * p.pip))
                            if st == "test":
                                b.add(fade, "twin", d, i, j, side)
                    hist.append(abs(M))
                i, j = p.bar(T[-60][n], 0), p.bar(T[0][n], 5)
                if i is None or j is None:
                    b.drop[pin, st] += 1
                    continue
                step = 50 * p.pip
                k = round(p.mo[i] / step) * step
                dist = k - p.mo[i]
                if 10 - 1e-6 <= abs(dist) / p.pip <= 20 + 1e-6:
                    b.add(pin, st, d, i, j, 1 if dist > 0 else -1, abs(dist), k)


def monday(b):
    p = b.px
    days = WEEK
    for d, m0, m1 in zip(days, p.mins(days, "07:30", TK), p.mins(days, "15:00", TK)):
        mon = d.weekday() == 0
        st = "test" if mon else "control"
        ref = p.close.get(d - pd.Timedelta(days=3 if mon else 1))
        i, j = p.bar(m0, 2), p.bar(m1, 5)
        if ref is None or i is None or j is None:
            b.drop["T18", st] += 1
            b.drop["T19", st] += 1
            continue
        G = p.mo[i] - ref
        g = abs(G) / p.pip
        test = "T18" if 8 - 1e-6 <= g < 20 - 1e-6 else "T19" if 20 - 1e-6 <= g <= 60 + 1e-6 else None
        if test is None:
            continue
        if p.ao[i] - p.bo[i] > 0.2 * abs(G) + EPS:
            b.info[test, st, "spread_skip"] += 1
            continue
        b.add(test, st, d, i, j, -1 if G > 0 else 1, abs(G), ref)


def quiet(b):
    p = b.px
    slot = p.t // 5
    base = slot[0]
    n = slot[-1] - base + 1
    c = np.full(n, np.nan)
    c[slot - base] = (p.bc + p.ac) / 2  # later M1 bar in a slot overwrites earlier
    w = np.lib.stride_tricks.sliding_window_view(c, 20)
    m = np.r_[np.full(19, np.nan), w.mean(1)]
    sd = np.r_[np.full(19, np.nan), w.std(1)]
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.where(sd > 1e-9, (c - m) / sd, np.nan)
    sun = [pd.Timestamp("2022-01-02")] + DAYS
    specs = [("T20", NY, "18:00", "19:00", "19:45", [d for d in sun if d.weekday() in (6, 0, 1, 2, 3)]),
             ("T21", TK, "11:00", "14:00", "14:45", WEEK),
             ("T22", NY, "14:30", "16:00", "16:45", WEEK)]
    for test, tz, a, e, hard, days in specs:
        if p.pair not in (("EURUSD", "GBPUSD", "USDJPY") if test == "T22" else ("EURUSD", "GBPUSD")):
            continue
        for st, (tz_, a_, e_, h_, days_) in (("test", (tz, a, e, hard, days)),
                                             ("control", (LN, "08:00", "11:00", "11:45", WEEK))):
            for d, ma, me, mh in zip(days_, p.mins(days_, a_, tz_), p.mins(days_, e_, tz_), p.mins(days_, h_, tz_)):
                if p.bar(ma, 30) is None:
                    b.drop[test, st] += 1
                    continue
                for dec in range(ma, me + 1, 5):
                    k = dec // 5 - 1 - base
                    if not (0 <= k < n) or not abs(z[k]) >= 2.0:
                        continue
                    i = p.bar(dec, 2)
                    if i is None:
                        continue
                    D, spr = abs(c[k] - m[k]), (p.ao[i] - p.bo[i]) / p.pip
                    if D / p.pip < 3 * (spr + 0.3) - 1e-6 or spr > 2.0 + 1e-6:
                        b.info[test, st, "cost_reject"] += 1
                        continue
                    b.info[test, st, "signal_ok"] += 1
                    j = p.bar(min(int(p.t[i]) + 60, mh), 5)
                    if j is None or j <= i:
                        b.drop[test, st] += 1
                    else:
                        b.add(test, st, d, i, j, -1 if z[k] > 0 else 1, D, m[k])
                    break


def run(pair):
    b = Book(Px(pair))
    if pair in ("USDJPY", "EURJPY"):
        tokyo(b)
    if pair != "EURJPY":
        london(b)
        quiet(b) if pair != "AUDUSD" else None
    if pair in ("USDJPY", "EURUSD"):
        cuts(b)
    monday(b)
    return b.rows, dict(b.drop), dict(b.info), (pair, str(np.datetime64(int(b.px.t[0]), "m")), str(np.datetime64(int(b.px.t[-1]), "m")))


def sanity():
    """Reproduce the known lines (CAL_W, no stop) before anything new is read."""
    for pair in ("USDJPY", "EURJPY"):
        b = Book(Px(pair))
        b.window("S", "control", S(CALW), TK, "09:55", "11:55", -1, stop_pips=10**6)
        x = np.array([r[5] for r in b.rows])
        w, l = x[x > 0].mean(), -x[x <= 0].mean()
        print(f"SANITY {pair} n={len(x)} win={100*(x>0).mean():.1f} BE={100*l/(l+w):.1f} net={x.mean():+.2f} dropped={sum(b.drop.values())}")


def main():
    with Pool(3) as pool:
        res = pool.map(run, PAIRS)
    rows = [r for x in res for r in x[0]]
    t = pd.DataFrame(rows, columns=["test", "set", "day", "pair", "tmin", "pnl", "exit", "spread"])
    drop, info = Counter(), Counter()
    for x in res:
        drop.update(x[1]); info.update(x[2]); print(x[3])
    t.to_csv(OUT / "trades.csv.gz", index=False)
    pd.DataFrame([(*k, "dropped", v) for k, v in drop.items()] + [(k[0], k[1], k[2], v) for k, v in info.items()],
                 columns=["test", "set", "what", "count"]).to_csv(OUT / "counts.csv", index=False)


if __name__ == "__main__":
    import sys
    sanity() if "sanity" in sys.argv else main()
