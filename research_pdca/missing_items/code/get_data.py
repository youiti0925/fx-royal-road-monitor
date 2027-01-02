"""別の場所で git を取り出した時に、git に入れていない 4 つの公開データを取り直す(鍵も登録も要らない)。
S&P500 と日本の金利は、配り直してよいと確かめていないので git に入れていない。今あるファイルは上書きしない。
python -B research_pdca/missing_items/code/get_data.py"""
import csv
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FILES = {"DGS10": "rates_direction", "DGS2": "rates_direction", "IRLTLT01JPM156N": "rates_direction", "SP500": "yucheru_claims"}

for sid, study in FILES.items():
    p = ROOT / "research_pdca" / study / "data" / f"{sid}.csv"
    if p.exists():
        print("ある:", p.relative_to(ROOT)); continue
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2021-01-01&coed=2024-01-31"  # 前と同じ期間。後の期間は設計に使わない
    text = subprocess.run(["curl", "-sSf", "-m", "60", url], check=True, capture_output=True, text=True).stdout
    rows = list(csv.reader(text.splitlines()))
    if rows[0] != ["observation_date", sid] or len(rows) < 30:
        raise SystemExit(f"{sid}: 中身がおかしいので保存しない")
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    print("取った:", p.relative_to(ROOT), len(rows) - 1, "行"); time.sleep(2)
