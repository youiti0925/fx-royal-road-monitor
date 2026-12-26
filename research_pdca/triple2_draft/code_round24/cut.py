"""round24: 1分足を 2025-07-01 より前だけに切った写しを作る。2022〜2025 のファイルだけ開く(2026 は開かない)。後の行は出さない。
python cut.py <PAIR>"""
import gzip
import os
import sys

sys.dont_write_bytecode = True
os.environ["PAIR"] = sys.argv[1]
import pair as PR

PR.DATA.mkdir(parents=True, exist_ok=True)
for y in (2022, 2023, 2024, 2025):
    name = f"{PR.PAIR}_m1_{y}.csv.gz"
    n = 0
    with gzip.open(PR.REPO / "data/ohlc/fxcm_m1" / name, "rt") as src, gzip.open(PR.DATA / name, "wt", compresslevel=1) as dst:
        dst.write(src.readline())
        for line in src:                      # MM/DD/YYYY ...
            key = line[6:10] + line[0:2] + line[3:5]
            if "20220101" <= key < "20250701":
                dst.write(line)
                n += 1
    print(PR.PAIR, y, n, flush=True)
