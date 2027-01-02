"""docs/research/round71/ の絵: 本筋 + 最後の波の戻し78.6%以下(上の足の終値) + 型の高さが押しの20%以上
(30場面に足りなければ10%)の大きい波から、くじ82で10場面。型の入りだけ(線の入りには型の高さが無い)。
描き方は pics70.py。差し替えなし。判断の足より後は描かない。

使い方: python pics71.py 5分→1分の出力(mainline2_lists.pkl がある所)"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd

import data as D
import mainline as ML
import mainline2 as M2
import pics63 as P
import pics70 as Q

OUT = HERE.parents[2] / "docs" / "research" / "round71"
SEED, ENOUGH = 82, 30


def pool(got, size):
    keep = M2.size_keep(size, False)
    parts = []
    for name in ML.METHODS:
        x = ML.main_line(got[name])
        x = x[x.ladder.isin(("H4>M15", "H1>M15")) & (x.depth_close_htf <= 0.786)]
        parts.append(x[keep(x, name)])
    d = pd.concat(parts, ignore_index=True)
    src = d.groupby(["side", "time"]).source.agg(lambda s: " / ".join(dict.fromkeys(s))).rename("sources")
    return d.drop_duplicates(["side", "time"]).join(src, on=["side", "time"])


def main(m51):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    got = pd.read_pickle(Path(m51) / "mainline2_lists.pkl")
    size, d = 0.2, pool(got, 0.2)
    scenes = len(set(zip(d.side, d.opp)))
    if scenes < ENOUGH:
        size, d = 0.1, pool(got, 0.1)
    print("pool scenes at 20%:", scenes, "used size", size, "entries", len(d))
    paths = []
    for n, r in enumerate(P.draw([(lambda r: True, 10)], d, SEED, lambda r: (r.side, r.opp)), 1):
        paths.append(OUT / f"card_{n:02d}.png")
        dirs = Q.scene(mk, r, n, paths[-1])
        print(n, r.sources, r.ladder, r.side, r.time, r.etype, r.pattern, "shape", round(r.shape_ratio, 2),
              "bars", round(r.shape_bars_ratio, 2), "depth", round(r.depth_close_htf, 2), round(r.depth_wick, 2),
              "rr", round(float(r.rr_top), 1), "D", dirs["D"], "H4", dirs["H4"])
    Q.sheet(paths[:5], OUT / "cards_1-5.png")
    Q.sheet(paths[5:], OUT / "cards_6-10.png")


if __name__ == "__main__":
    main(sys.argv[1])
