"""Gotobi short 09:55 JST with take-profit / stop, time exit 11:55. Discovery 2022-26 unless 'old' is given."""
import sys
from pathlib import Path
exec((Path("/home/user/fx-royal-road-monitor/research_pdca/fix/code/audit.py")).read_text().split('u = load(')[0])
def paths(pair, dirs):
    d = load(pair, dirs); w = d.between_time("09:55", "11:55"); w = w[[goto(x) for x in w.index.date]] if len(w) < 1 else w
    P = []
    for day, x in w.groupby(w.index.date):
        if day.weekday() < 5 and goto(day) and x.index[0].strftime("%H:%M") == "09:55" and x.index[-1].strftime("%H:%M") == "11:55":
            e = x.BidOpen.iloc[0]; y = x.iloc[:-1]
            P.append((pd.Timestamp(day), (e - y.AskLow.values) / .01, (y.AskHigh.values - e) / .01, (e - x.AskOpen.iloc[-1]) / .01))
    return P
def sim(P, tp, sl, cost=.3):
    r = []
    for day, fav, adv, end in P:
        i = np.argmax(fav >= tp) if (fav >= tp).any() else 9999
        j = np.argmax(adv >= sl) if (adv >= sl).any() else 9999
        r.append((-sl if j <= i and j < 9999 else tp if i < 9999 else end) - cost)
    return pd.Series(r, index=[p[0] for p in P])
if __name__ == "__main__":
    for pair in ("USDJPY", "EURJPY"):
        P = paths(pair, ["fxcm_m1"]); print(pair, len(P))
        for tp in (5, 8, 10, 15, 20, 30):
            for sl in (15, 20, 30, 50, 100):
                s = sim(P, tp, sl); w, l = s[s > 0].mean(), -s[s <= 0].mean(); be = 100 * l / (l + w)
                print(f"tp{tp:3d} sl{sl:3d} win={100*(s>0).mean():.1f} BE={be:.1f} gap={100*(s>0).mean()-be:+.1f} net={s.mean():+.2f} t={s.mean()/s.std()*len(s)**.5:.2f} worstyear={s.groupby(s.index.year).sum().min():+.0f}")
