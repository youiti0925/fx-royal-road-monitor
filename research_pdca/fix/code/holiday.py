"""Diagnostic: gotobi trades on Tokyo bank holidays (no 09:55 fix) against real business days, and the shifted day.
Bank closed = weekend, national holiday, Dec 31 to Jan 3. The frozen rule is not changed by this."""
from exits import *
import jpholiday
T = dt.timedelta(1)
def closed(d): return d.weekday() >= 5 or jpholiday.is_holiday(d) or (d.month, d.day) in {(12, 31), (1, 1), (1, 2), (1, 3)}
def bank_goto(day):
    last = calendar.monthrange(day.year, day.month)[1]
    def eff(n):
        x = dt.date(day.year, day.month, n)
        while closed(x): x -= T
        return x
    # Jan 5 can roll back into the previous month only through closed days; same-month comparison is enough here
    return day in {eff(n) for n in (5, 10, 15, 20, 25, min(30, last), last)}
D = load("USDJPY", ["fxcm_m1_old", "fxcm_m1"]); W = D.between_time("09:55", "11:55"); P = {}
for day, x in W.groupby(W.index.date):
    if day.weekday() < 5 and x.index[0].strftime("%H:%M") == "09:55" and x.index[-1].strftime("%H:%M") == "11:55":
        e = x.BidOpen.iloc[0]; y = x.iloc[:-1]
        P[day] = (pd.Timestamp(day), (e - y.AskLow.values) / .01, (y.AskHigh.values - e) / .01, (e - x.AskOpen.iloc[-1]) / .01)
def show(n, f):
    s = sim([v for k, v in P.items() if f(k)], 8, 30)
    print(n, "| ALL", st(s)); print("     2015-21", st(s[:"2021"])); print("     2022-26", st(s["2022":]))
show("frozen rule", goto)
show("frozen rule, bank open", lambda d: goto(d) and not closed(d))
show("frozen rule, bank closed", lambda d: goto(d) and closed(d))
show("added days: moved to earlier business day", lambda d: bank_goto(d) and not goto(d))
show("bank calendar rule", bank_goto)
show("other days, bank open", lambda d: not bank_goto(d) and not closed(d))
