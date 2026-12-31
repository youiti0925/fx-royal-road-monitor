"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride91_pick の回(X)を dride90_pics2 と同じ形で、入る足まで描く(結果は描かない・計算しない)。
  python -B research_pdca/v9_maride/code/dride91_pics.py 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride90_pics2 as p90  # noqa: E402  (same drawing; picture_gate is used inside draw)

p90.DOC = p90.DOC.parent / "dride91"


def main():
    d = pd.read_csv(sc.TAB / "dride91_pick.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    a, z = int(sys.argv[1]), int(sys.argv[2])
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    p90.DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(d))):
        p90.draw(d.iloc[i], m1)
    files = list(p90.DOC.glob("X*.png"))
    print("planned", len(d), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
