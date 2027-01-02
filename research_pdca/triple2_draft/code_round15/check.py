"""round15: 出した案の確かめ(丸めた値・組ごと・13回目の場面がいくつ残るか・でたらめな判定でどこまで当たるか)。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from analyze import OUT, apply, search, tally

FOUR = [("bars_ext_to_entry", 1, 27), ("straight_range12_atr", -1, 12.0), ("largest_bar_share", -1, 0.85), ("depth", -1, 0.735)]
TWO = [("bars_ext_to_entry", 1, 27), ("straight_range6_atr", -1, 5.7)]


def main():
    d = pd.read_csv(OUT / "features.csv", encoding="utf-8-sig")
    al = pd.read_csv(OUT / "all13.csv", encoding="utf-8-sig")
    u = d[d.used].reset_index(drop=True)
    for name, rs in (("four", FOUR), ("two", TWO)) + tuple((f"only_{r[0]}", [r]) for r in FOUR + TWO[1:]):
        k = apply(u, rs)
        print(name, "unique", tally(u, k), "all", tally(d, apply(d, rs)))
        for lad in ("L0", "L1", "L3"):
            s = u[u.ladder == lad].reset_index(drop=True)
            a = al[al.ladder == lad].reset_index(drop=True)
            print("   ", lad, tally(s, apply(s, rs)), "scenes13", a.scene.nunique(), "->", a[apply(a, rs)].scene.nunique(), "entries", len(a), "->", int(apply(a, rs).sum()))
        st = u[u.judged_in >= 13].reset_index(drop=True)
        print("   strict eye only", tally(st, apply(st, rs)))

    # 判定をでたらめに入れ替えて、同じ選び方でどこまで分かれるか
    two = u[u.verdict != "あやしい"].reset_index(drop=True)
    rng = np.random.default_rng(0)
    res = []
    for i in range(100):
        x = two.copy()
        x["verdict"] = rng.permutation(x.verdict.values)
        t = tally(x, apply(x, search(x, 0.8, 4, width=50)))
        res.append((t["まとも"][0], 27 - t["おかしい"][0]))
    r = np.array(res)
    print("shuffled: kept good median", np.median(r[:, 0]), "dropped bad median", np.median(r[:, 1]), "95%", np.percentile(r[:, 1], 95), "max", r[:, 1].max())
    print(d[d.verdicts_differ].sort_values(["ladder", "time_utc"])[["judged_in", "ladder", "time_utc", "verdict"]].to_string(index=False))


if __name__ == "__main__":
    main()
