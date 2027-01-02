"""実験。観測専用 / READY通知不可 / 売買未使用。財務省の国債金利(日ごと)の10年だけを 2022-02-01〜2024-01-31 に切って置く。
python -I -B fetch_jgb.py [取ってあるファイル]   (引数が無ければ下の URL から1回取る。名前やメールは送らない)"""
import csv, datetime, hashlib, sys, urllib.request
from pathlib import Path
URL = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv"
OUT = Path(__file__).resolve().parent / "jgb10y_mof.csv"
raw = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "generic-research-client"}), timeout=30).read()
rows = list(csv.reader(raw.decode("utf-8", "replace").splitlines()))
i = rows[1].index("10Y"); out = []
for r in rows[2:]:
    try:
        d = datetime.datetime.strptime(r[0], "%Y/%m/%d").date(); v = float(r[i])
    except (ValueError, IndexError):
        continue
    if datetime.date(2022, 2, 1) <= d <= datetime.date(2024, 1, 31):
        out.append((d.isoformat(), v))
with OUT.open("w", encoding="utf-8") as f:
    f.write(f"# 出どころ: 日本の財務省「国債金利情報」 {URL} 取得日 {datetime.date.today()} 元ファイルsha256={hashlib.sha256(raw).hexdigest()} 単位% 期間2022-02-01〜2024-01-31だけ\n")
    f.write("date,jp10y\n"); f.writelines(f"{d},{v}\n" for d, v in out)
print(len(out), "行", out[0], out[-1])
