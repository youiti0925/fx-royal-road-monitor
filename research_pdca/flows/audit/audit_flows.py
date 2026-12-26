"""Auditor's own recompute. Does not import engine.py / confirm.py.
Method: every bar gets a zoneinfo wall-clock label; trades are looked up by dict (date, minute-of-day) and walked bar by bar.
usage: audit_flows.py PAIR FOLDER   (writes trades to audit/<PAIR>_<FOLDER>.csv)"""
import calendar, csv, datetime as dt, glob, gzip, math, os, sys
from zoneinfo import ZoneInfo
sys.path.append(os.environ.get("JPLIB", ""))
import jpholiday
ROOT = "/home/user/fx-royal-road-monitor"
UTC, TK, LN = dt.timezone.utc, ZoneInfo("Asia/Tokyo"), ZoneInfo("Europe/London")
ONE = dt.timedelta(1)


def bizday(d):
    return d.weekday() < 5 and not jpholiday.is_holiday(d) and (d.month, d.day) not in ((12, 31), (1, 1), (1, 2), (1, 3))


def cal(y0, y1):
    W, H, M, L = set(), set(), set(), set()
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            last = calendar.monthrange(y, m)[1]
            for n in {5, 10, 15, 20, 25, min(30, last), last}:
                a = b = dt.date(y, m, n)
                while a.weekday() >= 5: a -= ONE
                while not bizday(b): b -= ONE
                W.add(a); H.add(b)
            a = b = dt.date(y, m, last)
            while not bizday(a): a -= ONE
            while b.weekday() >= 5: b -= ONE
            b = {dt.date(2024, 3, 29): dt.date(2024, 3, 28), dt.date(2026, 8, 31): dt.date(2026, 8, 28)}.get(b, b)
            M.add(a); L.add(b)
    return W, H, M, L


def load(pair, folder):
    q = {}
    for f in sorted(glob.glob(f"{ROOT}/data/ohlc/{folder}/{pair}_m1_*.csv.gz")):
        with gzip.open(f, "rt") as fh:
            r = csv.reader(fh); assert next(r)[1:] == ["BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"]
            for x in r:
                s = x[0]  # MM/DD/YYYY HH:MM
                k = int(dt.datetime(int(s[6:10]), int(s[:2]), int(s[3:5]), int(s[11:13]), int(s[14:16]), tzinfo=UTC).timestamp()) // 60
                q.setdefault(k, x)
    return q


def at(q, d, hm, tz, tol):
    h, m = map(int, hm.split(":"))
    k = int(dt.datetime(d.year, d.month, d.day, h, m, tzinfo=tz).timestamp()) // 60
    for i in range(tol + 1):
        if k + i in q: return k + i
    return None


def trade(q, d, a, b, side, tz, pip, stop):
    i, j = at(q, d, a, tz, 2), at(q, d, b, tz, 5)
    if i is None or j is None or j <= i: return None
    BO, BL, AO, AH = 1, 3, 5, 6
    e = float(q[i][BO]) if side < 0 else max(float(q[i][AO]), float(q[i][BO]))
    spr = max(float(q[i][AO]) - float(q[i][BO]), 0) / pip
    if stop:
        lv = e - side * stop * pip
        for k in range(i, j):
            x = q.get(k)
            if x is None: continue
            if side < 0 and max(float(x[AH]), float(x[2])) >= lv - 1e-9: return side * (max(lv, float(x[AO])) - e) / pip, "stop", spr
            if side > 0 and float(x[BL]) <= lv + 1e-9: return side * (min(lv, float(x[BO])) - e) / pip, "stop", spr
    x = max(float(q[j][AO]), float(q[j][BO])) if side < 0 else float(q[j][BO])
    return side * (x - e) / pip, "time", spr


def main(pair, folder):
    old = folder.endswith("old")
    y0, y1 = (2015, 2021) if old else (2022, 2026)
    lo, hi = (dt.date(2015, 1, 5), dt.date(2021, 12, 31)) if old else (dt.date(2022, 1, 3), dt.date(2026, 12, 18))
    W, H, M, L = cal(y0, y1)
    q = load(pair, folder)
    pip = .01 if pair.endswith("JPY") else .0001
    days = [lo + ONE * i for i in range((hi - lo).days + 1)]
    days = [d for d in days if d.weekday() < 5]
    c = lambda s: sum(d in s for d in days)
    print(pair, folder, "bars", len(q), "calendar W/H/M/GX/ORD", c(W), c(H), c(M), c(H - M), sum(bizday(d) and d not in H for d in days), flush=True)
    jobs = []
    if pair.endswith("JPY"):
        jobs += [("tokyo", "09:55", "11:55", -1, TK, 30), ("tokyo_nostop", "09:55", "11:55", -1, TK, None)]
        if pair == "USDJPY" and not old:
            jobs += [("1030", "09:55", "10:30", -1, TK, 30), ("prefix", "03:00", "09:55", 1, TK, 30), ("late1", "09:56", "11:55", -1, TK, None)]
    if not old and pair != "EURJPY": jobs += [("london", "16:05", "18:00", -1 if pair == "USDJPY" else 1, LN, 30)]
    with open(f"{os.path.dirname(os.path.abspath(__file__))}/{pair}_{folder}.csv", "w") as f:
        w = csv.writer(f); w.writerow("job day gross how spread W H M L biz rise".split())
        for n, a, b, s, tz, st in jobs:
            for d in days:
                r = trade(q, d, a, b, s, tz, pip, st)
                rise = ""
                if n == "tokyo":
                    u, v = at(q, d, "09:00", TK, 0), at(q, d, "09:54", TK, 0)
                    if u and v: rise = round(sum(float(q[v][z]) - float(q[u][z]) for z in (1, 5)) / 2 / pip, 4)
                if r: w.writerow([n, d, round(r[0], 6), r[1], round(r[2], 4), int(d in W), int(d in H), int(d in M), int(d in L), int(bizday(d)), rise])
    # clock check: hour of the largest minute range on first Fridays (US jobs report, 08:30 New York) by season
    ny = ZoneInfo("America/New_York"); got = {}
    for d in days:
        if d.weekday() == 4 and d.day <= 7:
            best = None
            for k in range(int(dt.datetime(d.year, d.month, d.day, 12, 0, tzinfo=UTC).timestamp()) // 60, int(dt.datetime(d.year, d.month, d.day, 14, 0, tzinfo=UTC).timestamp()) // 60):
                x = q.get(k)
                if x and (best is None or float(x[2]) - float(x[3]) > best[0]): best = (float(x[2]) - float(x[3]), k)
            if best:
                z = dt.datetime.fromtimestamp(best[1] * 60, UTC).astimezone(ny); key = ("summer" if z.dst() else "winter", z.strftime("%H:%M"))
                got[key] = got.get(key, 0) + 1
    print("  jobs-report spike, NY clock:", {f"{k[0]} {k[1]}": v for k, v in sorted(got.items(), key=lambda t: -t[1])[:4]})


main(*sys.argv[1:])
