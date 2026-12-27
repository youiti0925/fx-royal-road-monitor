"""docs/research/round68/ の絵: long2(両側とも M039、M039 の言葉の順、幅の比 0.7 以下)の大きい波(15分で入る)6枚。
くじ 79。差し替えなし。描き方は pics63.py。

使い方: python pics68.py long2の出力"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import data as D
import long as G
import long2 as N
import pics63 as P
import slant as SL

OUT = HERE.parents[2] / "docs" / "research" / "round68"
SEED, TAG = 79, N.variant("both", "m039", "07")


def main(long_dir):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    d = G.passed(G.load(long_dir, TAG))
    d = d[(d.group == "A") & (d.ladder.map(SL.SIZE) == "big")].drop_duplicates(["side", "time"])
    print("big pool", len(d), d.kind.value_counts().to_dict())
    for n, r in enumerate(P.draw([(lambda r: True, 6)], d, SEED, lambda r: (r.side, r.opp)), 1):
        name = f"long2_{n:02d}_{r.kind}.png"
        P.stack(OUT / name, P.tri_panel(mk, r))
        print(name, r.ladder, r.side, r.time, r.etype, "width", r.width_bars, "span", r.span_broken, r.span_other,
              "touch", r.touches_broken, r.touches_other, "ratio", r.shrink_ratio)


if __name__ == "__main__":
    main(sys.argv[1])
