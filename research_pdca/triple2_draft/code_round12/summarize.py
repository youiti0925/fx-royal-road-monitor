"""round12: 距離の数え上げ、目の判定(eye_blind.py)との突き合わせ、前の線の条件を緩めた時の確かめ。成績は計算しない。"""
import json
import numpy as np
import pandas as pd

import audit as A
from eye_blind import EYE

KINDS = ("flip", "simple", "round")


def main():
    P = A.F.params()
    bars = A.bars_all(P)
    t = pd.read_csv(A.OUT / "flipline.csv", encoding="utf-8-sig")
    t = t[[c for c in t.columns if not c.startswith(("eye_", "caught_", "relax_"))]]
    extra = []
    for n, r in enumerate(A.scene_list(), 1):
        verdict, level, typ, note = EYE[n]
        c = A.compute(P, bars, r)
        row = dict(eye_verdict=verdict, eye_level="" if level is None else level, eye_type=typ, eye_note=note)
        for k, lines in zip(KINDS, (c["flip"], c["simple"], c["other"])):
            hit = level is not None and any(max(0, z[0] - level, level - z[1]) <= .25 * c["atr"] for z in lines)
            row["caught_" + k] = int(hit)
        # 前の線の条件を1つずつ緩める(2つの山が要ることは変えない)
        for name, flags in (("nonext", ("flip_nonext",)), ("broken", ("flip_broken_ok",)), ("mid", ("flip_mid_ok",)),
                            ("all3", ("flip_nonext", "flip_broken_ok", "flip_mid_ok"))):
            for f in flags:
                setattr(P, f, True)
            ctx = A.F.context(P, bars, r["ladder"], until=c["until"])
            zs = ctx[4][c["sign"]].flip_zones(int(r["h4_j"]))
            z2 = [sorted((c["sign"] * z["lo"], c["sign"] * z["hi"])) for z in zs]
            row["relax_" + name] = int(level is not None and any(max(0, z[0] - level, level - z[1]) <= .25 * c["atr"] for z in z2))
            for f in flags:
                setattr(P, f, False)
        extra.append(row)
    t = pd.concat([t, pd.DataFrame(extra)], axis=1)
    t.to_csv(A.OUT / "flipline.csv", index=False, encoding="utf-8-sig")

    for label, g in (("L0", t[t.ladder == "L0"]), ("L1", t[t.ladder == "L1"]), ("all", t)):
        print("==", label, len(g))
        for k in ("flip", "simple", "round", "rn", "pday", "pweek"):
            d = pd.to_numeric(g[k + "_atr"], errors="coerce")
            line = f"{k:7s} none={d.isna().sum():2d}"
            for th in A.THR:
                line += f"  <={th}: {(d <= th).sum():2d}"
                if k in KINDS:
                    line += f" (chance {g[f'chance_{k}_{th}'].sum():.1f})"
            print(line)
        D = g[[k + "_atr" for k in KINDS]].apply(pd.to_numeric, errors="coerce")
        print("any", [int((D.min(axis=1) <= th).sum()) for th in A.THR], "flip|simple", [int((D.iloc[:, :2].min(axis=1) <= th).sum()) for th in A.THR])
        print("eye", g.eye_verdict.value_counts().to_dict())
        y = g[g.eye_verdict == "yes"]
        print("yes types", y.eye_type.value_counts().to_dict())
        print("caught", {k: int(y["caught_" + k].sum()) for k in KINDS}, "none", int((y[[f"caught_{k}" for k in KINDS]].sum(axis=1) == 0).sum()))
        for typ, z in y.groupby("eye_type"):
            print("  ", typ, len(z), {k: int(z["caught_" + k].sum()) for k in KINDS}, "flip no", list(z[z.caught_flip == 0].no), "flip yes", list(z[z.caught_flip == 1].no))
        print("relax", {k: int(y["relax_" + k].sum()) for k in ("nonext", "broken", "mid", "all3")})
        print("n lines median", g.n_flip.median(), g.n_simple.median(), "scenes with 0 flip", int((g.n_flip == 0).sum()))
    print(t[["no", "eye_verdict", "eye_type", "caught_flip", "caught_simple", "caught_round", "relax_all3", "n_flip", "flip_pips", "flip_atr", "simple_atr"]].to_string(index=False))
    print("dropped", t.own_level_dropped.notna().sum())


if __name__ == "__main__":
    main()
