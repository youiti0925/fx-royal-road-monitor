"""14回目の点検(作った人とは別)。勝ち負けは計算しない。判断の足より後の値は使わない。

元の1分足から足を作り直し(点検役の別のキャッシュ)、版ごとに行を作り直して、
 1. 直しを全部切った版が、13回目の場面の表(round13/scenes_<段>.csv)と全部の行で同じか。
 2. 版ごとの場面の表が、作った人の表(round14/scenes_<段>_<版>.csv)と同じか。
使い方: python check_rows.py L0     (後ろに版の名前を並べると、その版だけ) -> scratchpad に結果。 python check_rows.py table -> round14/check_rows.csv
"""
import io
import os
import sys
from pathlib import Path

TMP = "/tmp/claude-0/s/297670254253/scratchpad"
os.environ["TRIPLE2_CACHE"] = TMP + "/r14chk_cache"
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code_round7"))
sys.path.insert(0, str(HERE))

import pandas as pd  # noqa: E402


def main(name, only=None):
    import run as R
    F = R.F
    P = F.params()
    bars = F.all_bars(P)
    rows = []
    for v, (key, h3, label) in R.VARIANTS.items():
        if only and v not in only:
            continue
        R.switch(key)
        ev = F.run(P, F.context(P, bars, name), F.LADDERS[name][1], 5)[0]
        d = R.chosen(ev, h3)
        f = F.OUT / (f"scenes_{name}.csv" if v == "all" else f"scenes_{name}_{v}.csv")
        old = pd.read_csv(f, encoding="utf-8-sig")
        new = pd.read_csv(io.StringIO(d.assign(ladder=name)[old.columns].to_csv(index=False)))
        try:
            pd.testing.assert_frame_equal(new, old, check_dtype=False)
            same = True
        except AssertionError as e:
            same = False
            print(v, str(e)[:300])
        line = dict(ladder=name, variant=v, entries=len(d), scenes=int(d.scene.nunique()), same_as_builder_table=same)
        if v == "base":
            r13 = pd.read_csv(F.OUT.parent / "round13" / f"scenes_{name}.csv", encoding="utf-8-sig")
            n13 = pd.read_csv(io.StringIO(d.assign(ladder=name)[r13.columns].to_csv(index=False)))
            try:
                pd.testing.assert_frame_equal(n13, r13, check_dtype=False)
                line["same_as_round13"] = True
            except AssertionError as e:
                line["same_as_round13"] = False
                print("round13", str(e)[:300])
        rows.append(line)
        print(line, flush=True)
    pd.DataFrame(rows).to_csv(Path(TMP) / f"r14_check_rows_{name}{'_' + '_'.join(only) if only else ''}.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(p) for p in sorted(Path(TMP).glob("r14_check_rows_L*.csv"))])
        t = t.drop_duplicates(["ladder", "variant"]).sort_values(["ladder", "variant"])
        t.to_csv(HERE.parent / "round14" / "check_rows.csv", index=False)
        print(t.to_string(index=False))
    else:
        main(sys.argv[1], sys.argv[2:])
