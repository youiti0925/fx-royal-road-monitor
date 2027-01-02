"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。dride71 でまだ絵にしていない回を dride71_pics.draw と同じ形で描く
(損切り線は scripts/picture_gate を通る)。結果は読まない。
  python -B research_pdca/v9_maride/code/dride72_pics.py [first last]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride71_pics as p71  # noqa: E402
import picture_gate  # noqa: E402,F401  (p71.draw の中で使う)

sc = p71.sc
p71.DOC = p71.p60.ROOT / "docs/research/v9_maride/dride72"


def select():
    d = pd.read_csv(sc.TAB / "dride71_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    k = pd.read_csv(sc.TAB / "dride71_key.csv", comment="#", parse_dates=["in_utc"])
    seen = set(zip(k.side, k.in_utc))
    p = d[[(a, b) not in seen for a, b in zip(d.side, d.in_utc)]].sort_values(["in_utc", "side"]).reset_index(drop=True)
    p.insert(0, "name", [f"P{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    p71.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    first, last = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(p))
    m1, old = sc.load()
    for i in range(first - 1, min(last, len(p))):
        p71.draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride72_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictured rows. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    files = list(p71.DOC.glob("P*.png"))
    print("key", len(p), p.side.value_counts().to_dict(), "| pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
