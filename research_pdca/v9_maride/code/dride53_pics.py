"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
絵にしていない 97 回を entry_utc 順に描く。形は 224 回の入る絵と同じ(dride41_pics.draw。入る足まで)。
出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride53_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402

base.DOC = ROOT / "docs/research/v9_maride/dride53"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]


def select():
    def keys(f):
        return pd.read_csv(base.TAB / f, comment="#", usecols=KEY, parse_dates=["entry_utc"])[KEY]

    seen = pd.concat([keys("dride41_key.csv"), keys("dride42_key.csv")])
    m = keys("dride42_exits.csv").merge(seen, on=KEY, how="left", indicator=True)
    k = m[m._merge == "left_only"][KEY].sort_values(["entry_utc", "row", "N"])
    assert len(k) == 97
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", usecols=base.COLS, parse_dates=["entry_utc"])
    p = k.merge(t, on=KEY, how="left", validate="one_to_one")
    assert p.entry_price.notna().all()
    p.insert(0, "name", [f"Q{i + 1:02d}" for i in range(len(p))])
    bad = sum(not picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price, r.target_price)[0]
              for r in p.itertuples())
    print("pool", len(p), "fail picture_gate (drawn as 見送り)", bad)
    return p


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, m1)
    with open(base.TAB / "dride53_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry_utc. The 97 entries of dride42_exits.csv "
                 "that are in neither dride41_key.csv nor dride42_key.csv, in entry_utc order. Join on row,N,rng_rule,side,entry_utc.\n")
        p[["name"] + KEY].to_csv(fh, index=False)
    files = list(base.DOC.glob("Q*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
