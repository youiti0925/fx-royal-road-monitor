"""python -B rates.py  (rules: ../PLAN.md). Experiment. Prices and rates < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "big_trend/code"))
import numpy as np, pandas as pd
import trend as T
from own import PIP

DB, t, N, START, CUT = T.DB, T.t, len(T.t), T.START, T.CUT
RULES = ["always_long", "P", "Y1", "Y2", "Y3", "Y4", "Y5", "Y6"]
PERIODS = {"y1": T.PERIODS["y1"], "y2": T.PERIODS["y2"], **T.QS, "both": (START, CUT)}


def fred(name):
    d = pd.read_csv(HERE / f"data/{name}.csv", parse_dates=["observation_date"]).dropna()
    s = d.set_index("observation_date")[name].astype(float)
    assert s.index.max() < CUT
    return s


def yields():
    us10, us2, jp = fred("DGS10"), fred("DGS2"), fred("IRLTLT01JPM156N")
    prev = (us10.index.to_period("M") - 1).to_timestamp()
    diff = us10 - jp.reindex(prev, method="ffill").values
    diff = diff.dropna()          # January 2021 has no earlier Japan month
    assert diff.index[0] < pd.Timestamp("2021-03-01")
    return us10, us2, diff


def states():
    us10, us2, diff = yields()
    end = DB["end"]
    # trading date of each daily bar = New York date of its 17:00 close
    day = pd.DatetimeIndex(end).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None).normalize()

    def on_bars(sig):     # last value dated strictly before the trading date
        sig = sig.dropna()
        k = sig.index.searchsorted(day, side="left") - 1
        assert (sig.index[k[k >= 0]] < day[k >= 0]).all()
        return np.where(k >= 0, sig.values[np.clip(k, 0, None)], 0).astype(int)

    def sma(s):
        m = s.rolling(20).mean(); x = s - m
        return pd.Series(np.where(x.abs() < 1e-9, 0, np.sign(x)), index=s.index)[m.notna()]

    y1, y2, y3 = on_bars(sma(us10)), on_bars(sma(us2)), on_bars(sma(diff))
    ch5 = us10.diff(5).round(6).dropna()
    y4 = on_bars(np.sign(ch5))
    p = T.sma_state(DB["c"], 20)
    S = {"always_long": np.ones(len(p), int), "P": p, "Y1": y1, "Y2": y2, "Y3": y3, "Y4": y4,
         "Y5": np.where(p == y1, p, 0), "Y6": np.where(p != y1, p, 0)}
    return S, us10, day


def turns(S, day):
    R = pd.read_csv(HERE.parent / "direction_fix/tables/late_flips.csv", parse_dates=["extreme_time", "F0_time"])
    end = DB["end"]; rows = []
    for n, r in R.iterrows():
        s = int(r.s); x = np.datetime64(r.extreme_time)
        nx = np.datetime64(R.extreme_time[n+1] if n + 1 < len(R) else CUT)
        for rule in ("P", "Y1", "Y2", "Y3", "Y4", "Y5"):
            st = S[rule]; new = (st == s) & (np.r_[0, st[:-1]] != s)
            j0 = int(np.searchsorted(end, x, side="right")) - 1       # state in force at the extreme
            row = dict(turn=n + 1, side="buy" if s > 0 else "sell", extreme=r.extreme_time.date(), ext_px=r.ext,
                       old_rule=r.F0_time.date(), rule=rule, already_since="", flip="", days=np.nan, pips_gone=np.nan, left_again=np.nan)
            if st[j0] == s:
                k = j0
                while k > 0 and st[k-1] == s: k -= 1
                row["already_since"] = str(day[k].date())
            c = np.flatnonzero(new & (end > x) & (end <= nx))
            if len(c):
                j = int(c[0]); i = int(T.fillmin(end[j]))
                left = (st != s) & (np.r_[0, st[:-1]] == s)
                row.update(flip=str(day[j].date()), days=(day[j] - pd.Timestamp(r.extreme_time).normalize()).days,
                           pips_gone=round(s * (float(T.BO[i]) - r.ext) / PIP),
                           left_again=int((left & (end > end[j]) & (end <= np.datetime64(r.F0_time))).sum()))
            rows.append(row)
    return pd.DataFrame(rows)


def chart_combo(ch, visits, one):
    mi = np.array([i for i, _ in ch]); ps = np.array([s for _, s in ch])
    X = T.X; segs, hows, last = [], [], -1
    for v in visits:
        when = v["start"]
        if not (np.datetime64(START) <= when < np.datetime64(CUT)): continue
        i = X.minute(when)
        if i >= N: continue
        s = v["s"]; n = int(np.searchsorted(mi, i, side="right")) - 1
        if n < 0 or ps[n] != s or (one and i < last): continue
        S = X.SIDE[s]; b0 = v["bars"][0]
        stop = b0["a"] - (X.spread[int(np.searchsorted(t, when)) - 1] + PIP); tg = b0["z"]
        px = S["fill"][i]
        if not (stop < px < tg) or S["o"][i] <= stop: continue
        ex, k, how = X.walk(s, i, stop, X.N, tg)
        b = N if how == "end" else int(k)
        segs.append((s, i, s * px, b, s * ex)); hows.append(how)
        last = b
    return segs, hows


def main():
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    S, us10, day = states()
    end = DB["end"]; rng = np.random.default_rng(1)
    rows, flips, CH = [], [], {}
    for r in RULES:
        ch = CH[r] = T.changes(end, S[r]); segs = T.segments(ch); V = np.array([T.seg_value(s) for s in segs])
        ch1 = T.changes(end, S[r], 1); s1 = T.segments(ch1); V1 = np.array([T.seg_value(s) for s in s1])
        flips += [dict(rule=r, time=pd.Timestamp(t[i]), position=s, price=T.BO[i]) for i, s in ch]
        E = V.sum(0)
        for per, (a, b) in PERIODS.items():
            lo, hi = T.bounds(a, b)
            row = dict(rule=r, period=per, flips=sum(1 for i, _ in ch[1:] if a <= pd.Timestamp(t[i]) < b), **T.measure(segs, V, a, b))
            row["delay1_pips"] = T.measure(s1, V1, a, b)["pips"]
            if r != "always_long":
                real = E[hi-1] - (E[lo-1] if lo else 0)
                row.update(T.controls(end, ch, a, b, real, rng))
            rows.append(row)
        print(r, "done", flush=True)
    M = pd.DataFrame(rows)
    al = M[M.rule == "always_long"].set_index("period").pips
    M["vs_long"] = M.pips - M.period.map(al)
    M.to_csv(HERE / "tables/results.csv", index=False)
    pd.DataFrame(flips).to_csv(HERE / "tables/positions.csv", index=False)
    TN = turns(S, day); TN.to_csv(HERE / "tables/turns.csv", index=False)
    visits = T.touches(); comb = []
    for r in ("Y5", "P"):
        for kind, one in (("every touch", False), ("max 1 lot", True)):
            cs, hows = chart_combo(CH[r], visits, one)
            V = np.array([T.seg_value(s) for s in cs])
            for per in ("y1", "y2", "both"):
                a, b = PERIODS[per]
                m = T.measure(cs, V, a, b)
                k = [n for n, s in enumerate(cs) if a <= pd.Timestamp(t[s[1]]) < b]
                pn = [cs[n][0] * (cs[n][4] - cs[n][2]) / PIP - T.COST for n in k]
                comb.append(dict(rule=r, kind=kind, period=per, trades=len(k), per_week=round(len(k) / ((b - a).days / 7), 2),
                                 pips=m["pips"], per_month=m["per_month"], maxdd=m["maxdd"], max_lots=m["max_lots"],
                                 win_pct=round(100 * np.mean([p > 0 for p in pn])), per_trade=round(float(np.mean(pn)), 1),
                                 wo_best=m["wo_best"], targets=sum(hows[n] == "target" for n in k), stops=sum(hows[n] == "stop" for n in k),
                                 open_at_end=sum(hows[n] == "end" for n in k)))
    C = pd.DataFrame(comb); C.to_csv(HERE / "tables/combo.csv", index=False)
    print(M[M.period.isin(["y1", "y2", "both"])].to_string(index=False))
    q = M[M.period.isin(list(T.QS))]
    for c in ("pips", "per_month", "long_pct", "short_pct", "flips", "maxdd", "wo_best", "p", "shift_p", "delay1_pips"):
        print("== quarter", c); print(q.pivot(index="rule", columns="period", values=c).loc[[r for r in RULES if c not in ("p", "shift_p") or r != "always_long"]].to_string())
    f = q[q.period != "2024Q1"]
    print("positive full quarters of 8:", f.groupby("rule").pips.apply(lambda x: int((x > 0).sum())).to_dict())
    fa = f[f.rule == "always_long"].set_index("period").pips
    print("quarters beating long:", {r: int((f[f.rule == r].set_index("period").pips > fa).sum()) for r in RULES[1:]})
    print(TN.to_string(index=False)); print(C.to_string(index=False))


if __name__ == "__main__":
    main()
