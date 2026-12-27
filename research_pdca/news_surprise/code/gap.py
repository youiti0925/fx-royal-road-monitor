"""Part 0: weekdays (UTC date) 2022-02-11..2024-01-31 with < 600 one-minute bars. Reading stops at 2024-02-01."""
import gzip, collections, datetime as D
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
A, B, STOP = D.date(2022,2,11), D.date(2024,1,31), D.date(2024,2,1)
n = collections.Counter()
for y in (2022, 2023, 2024):
    with gzip.open(ROOT/f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt") as f:
        next(f)
        for line in f:
            d = D.date(int(line[6:10]), int(line[:2]), int(line[3:5]))
            if d >= STOP: break
            n[d] += 1
out = [(d, n[d]) for d in (A + D.timedelta(i) for i in range((B-A).days+1)) if d.weekday() < 5 and n[d] < 600]
with open(Path(__file__).resolve().parents[1]/"tables/gap_days.csv", "w") as f:
    f.write("date_utc,weekday,bars\n")
    for d, c in out: f.write(f"{d},{d:%a},{c}\n"); print(d, f"{d:%a}", c)
print(len(out), "days")
