"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride44 の組(rng_rule=60・rr>=2 で rng_rule=40 の組にない入り)を入る時刻順に並べ、等間隔で 48 回取り、RandomState(44) で混ぜる。
絵の形は dride41_pics.draw そのまま(dride42 と同じ。入る足まで)。出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride44_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402

base.DOC = ROOT / "docs/research/v9_maride/dride44"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
SAME = ["side", "entry_utc", "stop_price"]


def select():
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", usecols=base.COLS, parse_dates=["entry_utc"])
    t = t[t.rr >= 2].sort_values(["entry_utc", "row", "N"])
    a, b = (t[t.rng_rule == r].drop_duplicates(SAME) for r in (40, 60))
    used = set(map(tuple, a[SAME].to_numpy().tolist()))
    rest = b[[tuple(v) not in used for v in b[SAME].to_numpy().tolist()]]
    p = rest.iloc[np.linspace(0, len(rest) - 1, min(48, len(rest))).round().astype(int)]
    p = p.iloc[np.random.RandomState(44).permutation(len(p))].copy()
    p.insert(0, "name", [f"H{i + 1:02d}" for i in range(len(p))])
    bad = sum(not picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price, r.target_price)[0]
              for r in p.itertuples())
    print("set", len(rest), "->", len(p), "fail picture_gate (drawn as 見送り)", bad)
    return p


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, m1)
    with open(base.TAB / "dride44_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry_utc. rng_rule=60, rr>=2, distinct "
                 "(side+entry_utc+stop_price) entries of dride41_entries.csv not among the rng_rule=40 rr>=2 ones, in "
                 "entry_utc order, 48 evenly spaced, shuffled with RandomState(44). Join on row,N,rng_rule,side,entry_utc.\n")
        p[["name"] + KEY].to_csv(fh, index=False)
    files = list(base.DOC.glob("H*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
