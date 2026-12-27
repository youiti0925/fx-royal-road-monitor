"""docs/research/round64/ の絵: 引き方 long(両側とも M039、触れた幅 ATR×0.6)の大きい波の三角 6枚と、
両側の予約 4枚(大2・小2)。くじ 78。差し替えなし。描き方は pics63.py。

使い方: python pics64.py longの出力"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import both as B
import data as D
import long as G
import pics63 as P
import slant as SL

OUT = HERE.parents[2] / "docs" / "research" / "round64"
SEED, TAG = 78, "06_both"


def main(long_dir):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    d = G.passed(G.load(long_dir, TAG))
    d = d[(d.group == "A") & (d.ladder.map(SL.SIZE) == "big")].drop_duplicates(["side", "time"])
    print("big pool", len(d), d.kind.value_counts().to_dict())
    for n, r in enumerate(P.draw([(lambda r: True, 6)], d, SEED, lambda r: (r.side, r.opp)), 1):
        name = f"long{n:02d}_{r.kind}.png"
        P.stack(OUT / name, P.tri_panel(mk, r))
        print(name, r.ladder, r.side, r.time, r.etype, "width", r.width_bars, "span", r.span_broken, r.span_other,
              "touch", r.touches_broken, r.touches_other)
    s = B.uniq(G.load(long_dir, TAG, "_scenes"))
    P.M.PURPLE = P.LINE                                  # 線は1色(青)
    conds = [((lambda r: SL.SIZE[r.ladder] == "big"), 2), ((lambda r: SL.SIZE[r.ladder] == "small"), 2)]
    for n, r in enumerate(P.draw(conds, s, SEED, lambda r: (r.ladder, r.time)), 1):
        name = f"long_both{n:02d}_{r.kind}.png"
        P.stack(OUT / name, P.both_panel(mk, r))
        print(name, r.ladder, r.time, "width", r.width_bars, "touch", r.touches_up, r.touches_down)


if __name__ == "__main__":
    main(sys.argv[1])
