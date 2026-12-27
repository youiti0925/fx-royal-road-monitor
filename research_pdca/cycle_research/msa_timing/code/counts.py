from common import *

B, h4 = load()
TAB = Path(__file__).resolve().parents[1] / "tables"
rows, ov = [], []
for tf, b in B.items():
    day = (pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).normalize()
    keep = day.weekday < 5
    days = pd.DatetimeIndex(sorted(set(day[keep])))
    mins = pd.Series(1, index=day[keep]).groupby(level=0).size()
    days = mins[mins >= 0.5 * mins.median()].index      # drop stub days
    weeks = len(days) / 5
    known = np.mean(b["dir"] != 0)
    cum = {d: np.cumsum(b["dir"] != d) for d in (1, -1)}
    S = {k: signals(b, k) for k in CANDS}
    for k, s in S.items():
        idx = np.array([i for i, _ in s]); dr = np.array([d for _, d in s])
        per_day = pd.Series(1, index=day[idx]).groupby(level=0).size().reindex(days, fill_value=0)
        gap = np.array([idx[n] - idx[n-1] for n in range(1, len(idx)) if dr[n] == dr[n-1] and cum[dr[n]][idx[n]] == cum[dr[n]][idx[n-1]]])
        lows = np.array([low_bar(b, i, d) for i, d in s])
        after = idx - lows
        pips = np.array([d * (b["c"][i] - (b["l"][j] if d == 1 else b["h"][j])) / PIP for (i, d), j in zip(s, lows)])
        q = lambda x: np.percentile(x, [10, 25, 50, 75, 90])
        g, a, p = q(gap), q(after), q(pips)
        rows.append(dict(frame=tf, cand=k, signals=len(s), trading_days=len(days), per_week=round(len(s)/weeks, 1),
            per_day_mean=round(per_day.mean(), 2), per_day_median=per_day.median(), days_with_0_pct=round(100*(per_day == 0).mean()),
            direction_known_pct=round(100*known), up_pct=round(100*np.mean(dr == 1)),
            gap_p10=g[0], gap_p25=g[1], gap_median=g[2], gap_p75=g[3], gap_p90=g[4], gap_cv=round(gap.std()/gap.mean(), 2),
            gap_within_half_to_1p5_median_pct=round(100*np.mean((gap >= 0.5*g[2]) & (gap <= 1.5*g[2]))),
            bars_after_low_p25=a[1], bars_after_low_median=a[2], bars_after_low_p75=a[3],
            pips_above_low_p25=round(p[1], 1), pips_above_low_median=round(p[2], 1), pips_above_low_p75=round(p[3], 1)))
    for k in CANDS:
        for j in CANDS:
            if j == k: continue
            oth = {d: np.array([i for i, dd in S[j] if dd == d]) for d in (1, -1)}
            hit = [np.any(np.abs(oth[d] - i) <= 3) for i, d in S[k]]
            ov.append(dict(frame=tf, of=k, also_within_3_bars=j, pct=round(100*np.mean(hit))))
pd.DataFrame(rows).to_csv(TAB / "counts.csv", index=False)
pd.DataFrame(ov).to_csv(TAB / "overlap.csv", index=False)
print(pd.DataFrame(rows).T.to_string()); print(pd.DataFrame(ov).to_string(index=False))
