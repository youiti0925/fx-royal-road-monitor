"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride41 でまだ絵にしていない rng_rule=40・rr>=2 の別々の入りから、入る時刻順に等間隔で 48 回取り、RandomState(42) で混ぜる。
絵の形は dride41_pics.draw そのまま(入る足まで。その先は描かない)。絵の倍率の門は scripts/picture_gate。
出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride42_pics.py [始め 終わり]"""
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

base.DOC = ROOT / "docs/research/v9_maride/dride42"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]


def select():
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", usecols=base.COLS, parse_dates=["entry_utc"])
    t = t[(t.rng_rule == 40) & (t.rr >= 2)].sort_values(["entry_utc", "row", "N"])
    t = t.drop_duplicates(["side", "entry_utc", "stop_price"])
    done = pd.read_csv(base.TAB / "dride41_key.csv", comment="#", parse_dates=["entry_utc"])
    seen = set(map(tuple, done[KEY].to_numpy().tolist()))
    new = np.array([tuple(v) not in seen for v in t[KEY].to_numpy().tolist()])
    assert len(t) - new.sum() == len(done)
    rest = t[new]
    ok = [r.target_pips > 0 and picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price,
                                                   r.target_price)[0] for r in rest.itertuples()]
    rest = rest[ok]
    p = rest.iloc[np.linspace(0, len(rest) - 1, min(48, len(rest))).round().astype(int)]
    p = p.iloc[np.random.RandomState(42).permutation(len(p))].copy()
    p.insert(0, "name", [f"G{i + 1:02d}" for i in range(len(p))])
    print("distinct", len(t), "not drawn", int(new.sum()), "pass picture_gate", len(rest), "->", len(p))
    return p


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, m1)
    with open(base.TAB / "dride42_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry_utc. rng_rule=40, rr>=2, distinct "
                 "(side+entry_utc+stop_price) entries of dride41_entries.csv not in dride41_key.csv (and passing "
                 "picture_gate), in entry_utc order, 48 evenly spaced, shuffled with RandomState(42). "
                 "Join on row,N,rng_rule,side,entry_utc.\n")
        p[["name"] + KEY].to_csv(fh, index=False)
    files = list(base.DOC.glob("G*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
