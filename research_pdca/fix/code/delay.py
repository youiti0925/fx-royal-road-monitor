"""Diagnostic only: how much a late entry costs the frozen +8/-30 gotobi rule on USDJPY. Selects nothing."""
from exits import *
D = load("USDJPY", ["fxcm_m1_old", "fxcm_m1"]); W = D.between_time("09:55", "11:55")
for k in (0, 1, 2, 3, 5):
    a = f"{9 + (55 + k) // 60:02d}:{(55 + k) % 60:02d}"; P = []
    for day, x in W.groupby(W.index.date):
        if day.weekday() < 5 and goto(day):
            x = x[x.index.strftime("%H:%M") >= a]
            if len(x) > 1 and x.index[0].strftime("%H:%M") == a and x.index[-1].strftime("%H:%M") == "11:55":
                e = x.BidOpen.iloc[0]; y = x.iloc[:-1]
                P.append((pd.Timestamp(day), (e - y.AskLow.values) / .01, (y.AskHigh.values - e) / .01, (e - x.AskOpen.iloc[-1]) / .01))
    s = sim(P, 8, 30); print(a, st(s)); print("    2015-21", st(s[:"2021"])); print("    2022-26", st(s["2022":]))
