"""実験。観測専用 / 売買未使用。手順CK: 主の表を替えた時に、変わった行を出す。勝ち負けは読まない。
python -B step_ck_base_diff.py 前の表 後の表
入る時刻が変わった行・増えた行 = 型の抜け(step_ck_pb)と事実(step_ck_facts)を作り直す。損切り・倍率・利確・入る値段だけの行 = 損切りを読む項目を新しい値で作り直す。"""
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
old, new = rd(sys.argv[1]), rd(sys.argv[2])
both = old.index.intersection(new.index)
print("前だけ", len(old.index.difference(new.index)), "後だけ(事実が要る)", len(new.index.difference(old.index)))
for c in ("向き", "入る時刻_utc", "入る値段", "利確", "損切り", "倍率", "組_合わせ"):
    d = [i for i in both if old.at[i, c] != new.at[i, c]]
    print(c, "変わった行", len(d), d[:5])
