"""Download FXCM's public weekly 1-minute candle archive (bid and ask OHLC).

Usage: python scripts/fetch_fxcm_m1.py EURUSD 2022 2026 [out_dir]
Source: https://candledata.fxcorporate.com/m1/<PAIR>/<YEAR>/<WEEK>.csv.gz
Sequential, with a pause between requests. Research data only; never an order path.
"""
import gzip, subprocess, sys, time
from pathlib import Path

def main():
    pair, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    out = Path(sys.argv[4] if len(sys.argv) > 4 else "data/ohlc/fxcm_m1")
    out.mkdir(parents=True, exist_ok=True)
    for year in range(y0, y1 + 1):
        dest = out / f"{pair}_m1_{year}.csv.gz"
        if dest.exists():
            print("skip", dest); continue
        rows, header, got, missing = [], None, 0, []
        for week in range(1, 54):
            url = f"https://candledata.fxcorporate.com/m1/{pair}/{year}/{week}.csv.gz"
            try:
                raw = subprocess.run(["curl", "-sf", "-m", "90", url], capture_output=True, check=True).stdout
                text = gzip.decompress(raw).decode("utf-8", "replace")
            except Exception as e:  # missing week (future / not published)
                missing.append(week); time.sleep(0.2); continue
            lines = [l for l in text.splitlines() if l.strip()]
            if not lines: missing.append(week); continue
            header = header or lines[0]
            rows.extend(lines[1:]); got += 1
            time.sleep(0.25)
        if not rows:
            print(year, "no data"); continue
        with gzip.open(dest, "wt", newline="") as f:
            f.write(header + "\n"); f.write("\n".join(rows) + "\n")
        print(pair, year, "weeks", got, "rows", len(rows), "missing", missing, flush=True)

if __name__ == "__main__":
    main()
