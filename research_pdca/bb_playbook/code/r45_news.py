# AI-assumed definitions (record only, nothing filtered; no out_* column read). Rows = alive==1 rows of r33_late.csv and r35_late.csv (Bollinger route; 観測専用 / READY通知不可 / 売買未使用), keys (row, N). Events = news_surprise/data/events.csv, date + ny_time (America/New_York) converted to UTC; the Nov-2022 FOMC row dated 2022-11-01 is corrected in memory to 2022-11-02 14:00 NY. Rows with the same time are one event, distinct kinds joined by '+' in alphabetical order. next = first event time strictly after late_utc, last = latest event time at or before late_utc; hrs_* are positive hours; blank if the file has none on that side (file covers 2022-01-04..2024-01-31). "big" = kinds jobs, CPI, FOMC only (next_big_kinds / last_big_kinds are not output). ny_hour_at_entry = New York local hour of late_utc; weekday = UTC weekday of late_utc, 0=Monday. jump5_before_R = largest |close - previous close| of clock-aligned 5-minute Bid bars built from 1m bars in [late_utc-6h, late_utc), only between bars exactly 5 minutes apart, divided by stop_pips_A/100; blank if stop_pips_A is blank or no such pair. 1m data: rows at/after 2024-02-01 discarded at load. weekend_open = 1 if late_utc is at or within 3 h after (both ends included) the first 1m bar that follows a gap of more than 24 h in the 1m data, else 0. kinds_next24 = names of big events (jobs, CPI, FOMC) with time in (late_utc, late_utc+24h], in time order, ';'-joined, blank if none (or if beyond the event file).
from glob import glob
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[3]
V = R / "research_pdca/bb_playbook/tables"
BIG = ["jobs", "CPI", "FOMC"]

e = pd.read_csv(R / "research_pdca/news_surprise/data/events.csv", usecols=["date", "ny_time", "kind"])
fix = (e.kind == "FOMC") & (e.date == "2022-11-01")
assert fix.sum() == 1
e.loc[fix, "date"] = "2022-11-02"
e["t"] = (pd.to_datetime(e.date + " " + e.ny_time).dt.tz_localize("America/New_York")
          .dt.tz_convert("UTC").dt.tz_localize(None))

def collapse(d):
    return d.groupby("t").kind.agg(lambda k: "+".join(sorted(set(k))))

ev, big = collapse(e), collapse(e[e.kind.isin(BIG)])

m = pd.concat(pd.read_csv(f, usecols=["DateTime", "BidClose"])
              for f in sorted(glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))))
m.index = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
m = m[m.index < "2024-02-01"].sort_index()
close = m.BidClose[~m.index.duplicated()]

def around(s, t):
    i = s.index.searchsorted(t, side="right")
    nxt = ((s.index[i] - t).total_seconds() / 3600, s.iloc[i]) if i < len(s) else (None, "")
    lst = ((t - s.index[i - 1]).total_seconds() / 3600, s.iloc[i - 1]) if i else (None, "")
    return nxt, lst

def rnd(x, n):
    return None if x is None else round(x, n)

opens = close.index[close.index.to_series().diff() > pd.Timedelta(hours=24)]

out = []
for name in ("r33_late.csv", "r35_late.csv"):
    d = pd.read_csv(V / name, comment="#", usecols=["row", "N", "alive", "late_utc", "stop_pips_A"])
    for r in d[d.alive == 1].itertuples():
        t = pd.Timestamp(r.late_utc)
        (hn, kn), (hl, kl) = around(ev, t)
        (bn, _), (bl, _) = around(big, t)
        w = close.iloc[close.index.searchsorted(t - pd.Timedelta(hours=6)):close.index.searchsorted(t)]
        c = w.resample("5min").last()
        j = c.diff().abs().max()  # empty bins are NaN, so no move spans a gap
        jr = None if pd.isna(j) or pd.isna(r.stop_pips_A) else round(j / (r.stop_pips_A / 100), 3)
        k = opens.searchsorted(t, side="right")
        wo = int(k > 0 and t - opens[k - 1] <= pd.Timedelta(hours=3))
        nx = big[(big.index > t) & (big.index <= t + pd.Timedelta(hours=24))]
        ny = t.tz_localize("UTC").tz_convert("America/New_York")
        out.append(dict(row=r.row, N=r.N, late_utc=r.late_utc, hrs_to_next_event=rnd(hn, 2), next_kinds=kn,
                        hrs_since_last_event=rnd(hl, 2), last_kinds=kl, hrs_to_next_big=rnd(bn, 2),
                        hrs_since_last_big=rnd(bl, 2), ny_hour_at_entry=ny.hour, weekday=t.weekday(),
                        jump5_before_R=jr, weekend_open=wo, kinds_next24=";".join(nx)))
o = pd.DataFrame(out)
assert not o.duplicated(["row", "N"]).any()
head = Path(__file__).read_text().split("\n", 1)[0]
with open(V / "r45_news.csv", "w") as f:
    f.write(head + "\n")
    o.to_csv(f, index=False)
print(len(o), o.isna().sum().to_dict())
print(o.sample(5, random_state=1).T.to_string())
print(o.weekend_open.sum(), (o.kinds_next24 != "").sum(), o.kinds_next24.value_counts().to_dict())
