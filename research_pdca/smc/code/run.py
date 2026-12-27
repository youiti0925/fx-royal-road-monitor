"""outcomes (experiment, not a verification). Rules: ../PREREG.md."""
from lib import *

DRAWS, CAND = 1000, 200
WEEKS = {1: (SPLIT - START) / np.timedelta64(7, "D"), 2: (END - SPLIT) / np.timedelta64(7, "D")}
DAYS = {1: np.busday_count("2022-02-11", "2023-02-01"), 2: np.busday_count("2023-02-01", "2024-02-01")}


class Run:
    def __init__(self):
        self.D = Data(); self.cache = {}; self.pool = {}

    def candidates(self, s, htf, ltf, month, hour):
        key = (s, htf, ltf)
        if key not in self.pool:
            D = self.D; end = D.raw[ltf]["end"]; J = D.nclosed(htf, ltf); tr = D.st(s, htf)[0]
            ok = (J >= 0) & (tr[np.clip(J, 0, None)] == 1) & (end >= START) & (end < END)
            t = pd.DatetimeIndex(end[ok]); i = np.searchsorted(D.t, end[ok])
            keep = i < D.N
            self.pool[key] = (i[keep], (t.year * 12 + t.month).values[keep], t.hour.values[keep])
        i, m, h = self.pool[key]
        d = np.abs(h - hour); d = np.minimum(d, 24 - d)
        return i[(m == month) & (d <= 1)]

    def walk(self, s, i, stop, tg):
        return self.D.walk(s, i, stop, tg)

    def trade(self, x, target):
        D = self.D; s = x["s"]; i = D.minute(x["time"])
        if i >= D.N: return None
        px = D.X[s]["fill"][i]; stop = D.stop_of(x)
        if target == "a": tg = x["ta"]
        else:
            q = D.tb(s, x["htf"], x["time"], px); tg = None if q is None else q[0]
        if tg is None or not (stop < px < tg): return None
        pips, k, how = D.walk(s, i, stop, tg)
        return dict(s=s, time=x["time"], i=i, k=k, how=how, pips=pips, risk=(px - stop) / PIP, reward=(tg - px) / PIP,
                    fill=s * px, stop=s * stop, take=s * tg)

    def random(self, x, T, rng):
        """CAND random outcomes with the same stop/target distances."""
        s = T["s"]; t = pd.Timestamp(T["time"])
        key = (s, x["htf"], x["ltf"], int(T["i"]), round(T["risk"], 2), round(T["reward"], 2))
        if key not in self.cache:
            c = self.candidates(s, x["htf"], x["ltf"], t.year * 12 + t.month, t.hour)
            c = rng.choice(c, CAND)
            fill = self.D.X[s]["fill"]
            self.cache[key] = np.array([self.D.walk(s, int(i), fill[i] - T["risk"] * PIP, fill[i] + T["reward"] * PIP)[0] for i in c])
        return self.cache[key]


def main():
    R = Run(); rng = np.random.default_rng(104)
    out, trades = [], []
    for name, E in rows(R.D):
        for target in ("a", "b"):
            T = [(x, R.trade(x, target)) for x in E]
            for year in (1, 2):
                allx = [(x, t) for x, t in T if (x["time"] < SPLIT) == (year == 1)]
                got = [(x, t) for x, t in allx if t]
                row = dict(name, target="T-" + target, year=year, entries=len(got), skipped=len(allx) - len(got))
                if got:
                    d = pd.DataFrame([t for _, t in got])
                    eq = np.r_[0, np.cumsum(d.sort_values("k").pips.values)]
                    tot = np.zeros(DRAWS)
                    for x, t in got: tot += R.random(x, t, rng)[rng.integers(CAND, size=DRAWS)]
                    pips = d.pips.sum()
                    row.update(wins=int((d.pips > 0).sum()), losses=int((d.pips <= 0).sum()), win_pct=round(100 * (d.pips > 0).mean(), 1),
                               breakeven_pct=round(100 * ((d.risk + .5) / (d.risk + d.reward)).mean(), 1),
                               pips=round(pips, 1), yen=int(round(pips * 100)), worst_pips=round(d.pips.min(), 1),
                               maxdd_pips=round(float((np.maximum.accumulate(eq) - eq).max()), 1),
                               per_week=round(len(d) / WEEKS[year], 2), per_day=round(len(d) / DAYS[year], 3),
                               med_stop=round(d.risk.median(), 1), med_target=round(d.reward.median(), 1),
                               rand_mean=round(float(tot.mean()), 1), rand_p95=round(float(np.percentile(tot, 95)), 1),
                               p=round(float((tot >= pips - 1e-9).mean()), 3), open_at_end=int((d.how == "end").sum()))
                    trades += [dict(name, target="T-" + target, **{k: t[k] for k in ("s", "time", "how", "fill", "stop", "take", "pips")}) for _, t in got]
                else:
                    row.update(entries=0)
                out.append(row)
        print(name, flush=True)
    d = pd.DataFrame(out)
    for c in ("wins", "losses", "yen", "open_at_end"): d[c] = d[c].astype("Int64")
    d.to_csv(HERE / "tables/results.csv", index=False)
    pd.DataFrame(trades).round(3).to_csv(HERE / "tables/trades.csv.gz", index=False)


if __name__ == "__main__":
    main()
