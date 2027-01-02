"""時刻・曜日・日ごとの数、間があく長さ、上の足に向きがある時間。勝ち負けは見ない。使い方: python timeview.py"""
from base import *
import numpy as np

TB = HERE / "tables"
fr = [pd.read_pickle(CACHE / f"{l[0]}_base.pkl") for l in LADDERS]
mk = market()


def day_of(t):
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    return ny.floor("1D")


b = pd.DatetimeIndex(mk.bars("M5").t)
b = b[b >= D.COUNT_FROM]
bd = day_of(b)
days = pd.DatetimeIndex(sorted(set(bd[bd.weekday < 5])))
assert len(days) == mk.span()[0]
d = total(fr, NOFLAG)
d["t"] = pd.to_datetime(d.time)
o = d.sort_values("t").drop_duplicates(["side", "opp"])
out = {}
for name, x in (("入り", d), ("機会", o)):
    day = day_of(x.t)
    n = pd.Series(1, index=day).groupby(level=0).size().reindex(days, fill_value=0)
    out[name] = n
    print(name, "日ごと 0/1/2/3+:", [int((n == k).sum()) for k in (0, 1, 2)] + [int((n >= 3).sum())], "平均", round(n.mean(), 3),
          "最大", n.max(), "平日外の日の数", int((~day.isin(days)).sum()))
    z = (n == 0).astype(int)
    runs = z.groupby((z == 0).cumsum()).sum()
    print("  0件が続いた最長の平日数", int(runs.max()), "(最後の日)", str(days[z.groupby((z == 0).cumsum()).cumsum().values.argmax()].date()))
share = pd.DataFrame([dict(kind=k, per_day=str(j) if j < 3 else "3+", days=int(((n == j) if j < 3 else (n >= 3)).sum()),
                           share=round(float(((n == j) if j < 3 else (n >= 3)).mean()), 3), owner_goal=GOAL)
                      for k, n in out.items() for j in range(4)])
share.to_csv(TB / "time_days.csv", index=False, encoding="utf-8-sig")
print(share.drop(columns="owner_goal").to_string(index=False))
jst = lambda t: (t + pd.Timedelta(hours=9)).dt.hour
h = pd.DataFrame(dict(hour_jst=range(24)))
h["entries"] = jst(d.t).value_counts().reindex(range(24), fill_value=0).values
h["opportunities"] = jst(o.t).value_counts().reindex(range(24), fill_value=0).values
h["opp_per_day"] = (h.opportunities / len(days)).round(3)
h["owner_goal"] = GOAL
h.to_csv(TB / "time_hour_jst.csv", index=False, encoding="utf-8-sig")
print(h.drop(columns="owner_goal").to_string(index=False))
wd = []
for k, name in enumerate("月火水木金"):
    nd = int((days.weekday == k).sum())
    a, c = int((day_of(d.t).weekday == k).sum()), int((day_of(o.t).weekday == k).sum())
    wd.append(dict(weekday=name, days=nd, entries=a, opportunities=c, entries_per_day=round(a / nd, 3), opp_per_day=round(c / nd, 3), owner_goal=GOAL))
pd.DataFrame(wd).to_csv(TB / "time_weekday.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(wd).drop(columns="owner_goal").to_string(index=False))
# 間(入りと入りの間。週末を含むので、平日の時間だけで数える = 5分足の本数)
allb = b.values
pos = np.searchsorted(allb, d.t.sort_values().values)
gap = np.diff(pos) * 5 / 60
ts = d.t.sort_values().values
g = pd.DataFrame(dict(from_utc=ts[:-1], to_utc=ts[1:], trading_hours=gap.round(1))).sort_values("trading_hours", ascending=False)
g.head(10).to_csv(TB / "time_gaps.csv", index=False, encoding="utf-8-sig")
print(g.head(5).to_string(index=False))
print("間の真ん中・9割(取引時間)", np.median(gap).round(1), np.quantile(gap, 0.9).round(1))
# データの抜け(平日が丸ごと無い所)
miss = pd.bdate_range(days[0], days[-1]).difference(days)
print("データの無い平日", len(miss))
# 上の足に向きがある時間
rows = []
L = mk.bars("M5")
keep = L.t >= np.datetime64(D.COUNT_FROM)
for tf in ("H1", "M15"):
    H = mk.bars(tf)
    st = mk.state(tf, S.P["kd"])[0][np.searchsorted(H.end, L.end[keep], side="right") - 1]
    for name, m in (("上向き", st == 1), ("下向き", st == -1), ("向きなし", st == 0)):
        rows.append(dict(higher=tf, direction=name, bars=int(m.sum()), share=round(float(m.mean()), 4),
                         hours_per_day=round(float(m.sum() * 5 / 60 / len(days)), 2)))
    ch = int((np.diff(st) != 0).sum())
    print(tf, "向きが変わった回数 1日あたり", round(ch / len(days), 2))
pd.DataFrame(rows).to_csv(TB / "direction_hours.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(rows).to_string(index=False))
