"""docs/research/round72/:
(1) necklines.png = 所有者に聞く1枚。「この首の線のうち、どれならまだ入りますか」。本筋の大きい波の三尊・逆三尊(抜けで入る物、
    型の高さが押しの20%以上)から、首の傾き 0・0.25・0.5・0.75・1.0・1.5 に一番近い物を1つずつ、ゆるい順に1〜6番。
    ±0.05 に複数あればくじ83。15分足だけ。首の線は首の2点から抜けの足まで。
(2) card_01〜10 = round71 と同じ10場面を、直した首の線で描き直した物(くじ直しはしない)。
判断の足より後は描かない。勝ち負けは計算しない。

使い方: python pics72.py 5分→1分の出力(mainline2_lists.pkl がある所)"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd
from PIL import Image

import data as D
import mainline as ML
import pics70 as Q

OUT = HERE.parents[2] / "docs" / "research" / "round72"
SEED, NEAR, TARGETS = 83, 0.05, (0.0, 0.25, 0.5, 0.75, 1.0, 1.5)
ROUND71 = (("H4>M15", "long", "2024-10-16 08:45:00", 0), ("H4>M15", "long", "2022-01-28 17:45:00", 2),
           ("H4>M15", "short", "2025-04-23 06:45:00", 0), ("H4>M15", "short", "2023-12-05 05:30:00", 0),
           ("H4>M15", "short", "2025-04-14 22:30:00", 0), ("H4>M15", "long", "2022-04-14 06:00:00", 0),
           ("H4>M15", "short", "2023-07-18 04:45:00", 0), ("H4>M15", "short", "2025-03-11 21:00:00", 2),
           ("H1>M15", "short", "2023-02-08 06:45:00", 0), ("H4>M15", "short", "2024-08-20 12:30:00", 0))


def questions(got):
    d = ML.main_line(got[ML.METHODS[0]])
    d = d[d.ladder.isin(("H4>M15", "H1>M15")) & (d.pattern == "IHS") & (d.etype == "break") & (d.shape_ratio >= 0.2)]
    d = d.drop_duplicates(["side", "time"]).sort_values(["time", "ladder", "side"], kind="stable").reset_index(drop=True)
    rng, used, out = np.random.default_rng(SEED), set(), []
    for t in TARGETS:
        x = d[~d.opp.isin(used)]
        gap = (x.neck_tilt.abs() - t).abs()
        near = x[gap <= NEAR]
        r = near.iloc[int(rng.integers(len(near)))] if len(near) else x.loc[gap.idxmin()]
        used.add(r.opp)
        out.append(r)
    return len(d), sorted(out, key=lambda r: abs(r.neck_tilt))


def main(m51):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    got = pd.read_pickle(Path(m51) / "mainline2_lists.pkl")
    pool, rows = questions(got)
    print("pool", pool)
    head = Q.plt.figure(figsize=(Q.M.W * 3, 0.55), dpi=Q.M.DPI)
    head.text(0.01, 0.5, "この首の線（青）のうち、どれならまだ入りますか？　番号で教えてください", fontsize=16, va="center",
              weight="bold")
    ims = [Image.open(io.BytesIO(Q.entry_panel(mk, r, f"{n}番　" + ("買い" if r.side == "long" else "売り"), True)))
           .convert("RGB") for n, r in enumerate(rows, 1)]
    top = Image.open(io.BytesIO(Q.M.png(head))).convert("RGB")
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * 3 + 40, top.height + h * 2 + 20), "#dddddd")
    sheet.paste(Image.new("RGB", (sheet.width, top.height), "white"), (0, 0))
    sheet.paste(top, (0, 0))
    for n, im in enumerate(ims):
        sheet.paste(im, ((n % 3) * (w + 20), top.height + (n // 3) * (h + 20)))
    sheet.save(OUT / "necklines.png")
    for n, r in enumerate(rows, 1):
        print(n, r.ladder, r.side, r.time, "tilt", round(r.neck_tilt, 3), "shape", round(r.shape_ratio, 2),
              "balance", round(r.shoulder_balance, 2), "rr", round(float(r.rr_top), 1))
    paths = []
    for n, (lad, side, time, k) in enumerate(ROUND71, 1):
        d = got[ML.METHODS[k]]
        r = d[(d.ladder == lad) & (d.side == side) & (d.time == time)].iloc[0]
        paths.append(OUT / f"card_{n:02d}.png")
        Q.scene(mk, r, n, paths[-1])
    Q.sheet(paths[:5], OUT / "cards_1-5.png")
    Q.sheet(paths[5:], OUT / "cards_6-10.png")


if __name__ == "__main__":
    main(sys.argv[1])
