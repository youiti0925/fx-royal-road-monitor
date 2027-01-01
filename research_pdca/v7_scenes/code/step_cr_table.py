"""実験。手順CR: 振り返りの表の下書き。review_gate が求める列の空の表と、事例集(CASEBOOK_PLAN)の欄。中身は人が絵を見て書く。
python -B step_cr_table.py 出す場所 回の名前 番号…   (番号の一覧 TRADES_<回>.csv と、空の REVIEW_<回>.csv。すでにあれば上書きしない)"""
import csv
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import review_gate

LOSS = ["負けの分け", "分けの理由", "見送る理由の45項目番号"]                       # LOSS_REVIEW の4つ+分からない
CASE = ["状況", "こうしたら良かった", "良かった理由・悪かった理由", "試した事(前→後)"]    # CASEBOOK_PLAN 2・3・4・5


def make(folder, name, ids):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    t, r = folder / f"TRADES_{name}.csv", folder / f"REVIEW_{name}.csv"
    assert not t.exists() and not r.exists(), "すでにある表は上書きしない"
    with open(t, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["name"]); w.writerows([[i] for i in ids])
    with open(r, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); cols = ["name", *review_gate.COLS, *LOSS, *CASE]; w.writerow(cols); w.writerows([[i] + [""] * (len(cols) - 1) for i in ids])
    return t, r


if __name__ == "__main__":
    print(*make(sys.argv[1], sys.argv[2], sys.argv[3:]))
