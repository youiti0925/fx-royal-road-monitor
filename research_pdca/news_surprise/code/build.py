"""Builds data/events.csv (release time, actual, forecast) from data/ff_usd_2022_2024jan.csv and checks it. No prices."""
import pandas as pd
from pathlib import Path
from pandas.tseries.holiday import USFederalHolidayCalendar
HERE = Path(__file__).resolve().parents[1]
f = pd.read_csv(HERE/"data/ff_usd_2022_2024jan.csv", dtype=str)
u = pd.to_datetime(f.utc)
# the file's clock is broken for part of the rows (shown the evening before). FOMC rows are on the right date.
f["date"] = (u.dt.normalize() + pd.to_timedelta(((u.dt.hour >= 18) & (f.Event != "Federal Funds Rate")).astype(int), unit="D")).dt.strftime("%Y-%m-%d")
KIND = {"CPI m/m":("CPI","cpi_mm"),"CPI y/y":("CPI","cpi_yy"),"Core CPI m/m":("CPI","core_mm"),
        "Non-Farm Employment Change":("jobs","nfp"),"Unemployment Rate":("jobs","unemp"),"Average Hourly Earnings m/m":("jobs","ahe_mm"),
        "ISM Manufacturing PMI":("ISMm","ism_m"),"ISM Services PMI":("ISMs","ism_s"),
        "Retail Sales m/m":("retail","retail_mm"),"Core Retail Sales m/m":("retail","retail_core_mm"),"Federal Funds Rate":("FOMC","rate")}
def num(x):
    return float(str(x).replace("<","").replace("%","").replace("K",""))
f["kind"] = f.Event.map(lambda e: KIND[e][0]); f["series"] = f.Event.map(lambda e: KIND[e][1])
f = f[f.date < "2024-02-01"].copy()
f["actual"] = f.Actual.map(num); f["forecast"] = f.Forecast.map(num)
# date checks against independent schedules
def rel(n, drop=()):
    return {d for d in (HERE/f"data/release_{n}.txt").read_text().split() if d[:4] in ("2022","2023") or d[:7]=="2024-01"} - set(drop)
want = {"CPI": rel(10, ("2022-02-08","2023-02-10")), "jobs": rel(50, ("2024-01-10",)), "retail": rel(9, ("2022-04-25","2023-04-24"))}
hol = USFederalHolidayCalendar().holidays("2021-12-01","2024-02-28")
# ISM publishes on its 1st (manufacturing) and 3rd (services) business day
bd = pd.bdate_range("2022-01-01","2024-01-31", freq="C", holidays=[h for h in hol if h.month not in (10,11) or h.day > 20])
byM = pd.Series(bd, index=bd).groupby(bd.to_period("M"))
want["ISMm"] = {g.iloc[0].strftime("%Y-%m-%d") for _,g in byM}
want["ISMs"] = {g.iloc[2].strftime("%Y-%m-%d") for _,g in byM}
for k, w in want.items():
    got = set(f[f.kind==k].date)
    print(k, "n", len(got), "file-only", sorted(got-w), "schedule-only", sorted(w-got))
TIME = {"CPI":"08:30","jobs":"08:30","retail":"08:30","ISMm":"10:00","ISMs":"10:00","FOMC":"14:00"}
f["ny_time"] = f.kind.map(TIME)
f[["date","ny_time","kind","series","actual","forecast","Previous"]].sort_values(["date","ny_time","series"]).to_csv(HERE/"data/events.csv", index=False)
print(f.groupby("series").size().to_dict())
