"""Paper record of the frozen gotobi rule on data published after 2026-12-23. Observation only, no orders.

Usage: python scripts/forward_gotobi.py      (safe to rerun: only new days are added, old rows never change)
Rule and pass conditions: research_pdca/forward/PREREG.md
"""
import calendar, csv, datetime as dt, gzip, io, subprocess
from pathlib import Path

import jpholiday  # pip install jpholiday

START = dt.date(2026, 12, 25)
PAIRS = ("USDJPY", "EURJPY", "GBPJPY")
TP, SL, COST, PIP = 8.0, 30.0, 0.3, 0.01
LOG = Path(__file__).resolve().parents[1] / "research_pdca/forward/log.csv"
COLS = ["date", "calendar", "pair", "entry_bid", "entry_spread_pips", "exit", "net_pips"]


def bank_closed(d):
    return d.weekday() >= 5 or jpholiday.is_holiday(d) or (d.month, d.day) in {(12, 31), (1, 1), (1, 2), (1, 3)}


def is_gotobi(day, closed=lambda d: d.weekday() >= 5):
    """Default closed = weekends only (rule A, frozen). closed=bank_closed gives rule B."""
    last = calendar.monthrange(day.year, day.month)[1]
    def eff(n):
        x = day.replace(day=n)
        while closed(x):
            x -= dt.timedelta(1)
        return x
    return day in {eff(n) for n in (5, 10, 15, 20, 25, min(30, last), last)}


def which(d):
    """'A', 'B', 'AB' or '' : the calendars that trade on this day."""
    return "A" * is_gotobi(d) + "B" * is_gotobi(d, bank_closed)


def fetch(pair, year, week):
    url = f"https://candledata.fxcorporate.com/m1/{pair}/{year}/{week}.csv.gz"
    r = subprocess.run(["curl", "-sf", "-m", "60", url], capture_output=True)
    if r.returncode == 22:  # HTTP error: this week is not published
        return []
    r.check_returncode()    # a network failure must not look like a missing week
    out = []
    for x in csv.DictReader(io.StringIO(gzip.decompress(r.stdout).decode())):
        t = dt.datetime.strptime(x["DateTime"], "%m/%d/%Y %H:%M:%S.%f") + dt.timedelta(hours=9)
        out.append((t, {k: float(v) for k, v in x.items() if k != "DateTime"}))
    return out


def trade(bars):
    """bars: {'HH:MM': row} of one JST day. Returns (entry, spread, exit kind, net pips), or None if incomplete."""
    if "09:55" not in bars or "11:55" not in bars:
        return None
    first = bars["09:55"]; e = first["BidOpen"]; spread = (first["AskOpen"] - e) / PIP
    for k in sorted(k for k in bars if "09:55" <= k < "11:55"):
        if (bars[k]["AskHigh"] - e) / PIP >= SL - 1e-9:
            return e, spread, "stop", -SL - COST
        if (e - bars[k]["AskLow"]) / PIP >= TP - 1e-9:
            return e, spread, "target", TP - COST
    return e, spread, "time", (e - bars["11:55"]["AskOpen"]) / PIP - COST


def weeks(start, end):
    """Archive folders that may hold each day; neighbours are included because its numbering differs from ISO."""
    w = set()
    for i in range((end - start).days + 1):
        y, n, _ = (start + dt.timedelta(i)).isocalendar()
        w |= {(y, k) for k in (n - 1, n, n + 1) if 1 <= k <= 53}
        if n >= 52: w.add((y + 1, 1))
        if n == 1: w |= {(y - 1, 52), (y - 1, 53)}
    return sorted(w)


def main():
    rows = list(csv.DictReader(LOG.open())) if LOG.exists() else []
    done = {(r["date"], r["pair"]) for r in rows}
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()
    for pair in PAIRS:
        todo = [d for d in (START + dt.timedelta(i) for i in range((today - START).days + 1))
                if d.weekday() < 5 and which(d) and (d.isoformat(), pair) not in done]
        if not todo:
            continue
        days = {}
        for y, w in weeks(todo[0], todo[-1]):
            for t, x in fetch(pair, y, w):
                days.setdefault(t.date(), {})[t.strftime("%H:%M")] = x
        for d in todo:
            r = trade(days.get(d, {}))
            if r is None:
                print(d, pair, "データ未公開または欠け"); continue
            rows.append(dict(zip(COLS, [d.isoformat(), which(d), pair, f"{r[0]:.3f}", f"{r[1]:.2f}", r[2], f"{r[3]:.2f}"])))
    rows.sort(key=lambda r: (r["date"], r["pair"]))
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("w", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)
    print("観測専用 / READY通知不可 / 売買未使用")
    for cal, pair in ((c, p) for c in "AB" for p in PAIRS):
        v = [float(r["net_pips"]) for r in rows if r["pair"] == pair and cal in r["calendar"]]
        if v:
            win = [x for x in v if x > 0]; loss = [-x for x in v if x <= 0]
            be = f"{100*(sum(loss)/len(loss))/(sum(loss)/len(loss)+sum(win)/len(win)):.1f}%" if win and loss else "-"
            print("土日だけ考慮 (本判定)" if cal == "A" else "銀行営業日版 (比較用)", pair, f"{len(v)}回 勝率 {100*len(win)/len(v):.1f}% 損益分岐 {be} 合計 {sum(v):+.1f} pips")


if __name__ == "__main__":
    main()
