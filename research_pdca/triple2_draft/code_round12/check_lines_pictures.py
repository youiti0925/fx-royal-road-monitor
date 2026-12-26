"""12回目の点検(作った人とは別)。線の点検の絵 78 枚に、入ると決めた時より後の足が無いかをコードで確かめる。勝ち負けは計算しない。
 1. 作った人のコード(audit.py)で同じ絵を一時フォルダに描き直し、round12/pictures の png と1点も違わないかを見る。
 2. 絵に使った足の表(V)を、元の csv から自分で読んだ1分足と比べる: 足の始まりが全部、判断の時より前。
    最後の足の高値・安値・終値が「その足の始まり〜判断の時」の1分足だけで作った値と同じ。その前の足は、足の終わりが判断の時以前。
使い方: python check_lines_pictures.py -> round12/check_lines_pictures.csv
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit as A          # noqa: E402

REPO = HERE.parents[2]
parts = []
for y in (2022, 2023, 2024, 2025):
    df = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=[0, 1, 2, 3, 4])
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    parts.append(df[(df.t >= "2022-01-01") & (df.t < "2025-07-01")])
M1 = pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True)
T = M1.t.values

P = A.F.params()
bars = A.bars_all(P)
rows = []
with tempfile.TemporaryDirectory(dir="/tmp/claude-0/s/297670254253/scratchpad") as tmp:
    for n, r in enumerate(A.scene_list(), 1):
        c = A.compute(P, bars, r)
        V, until = c["V"].iloc[-A.SHOW:], np.datetime64(pd.Timestamp(r["time"]))
        starts, ends = V.t.values.astype("datetime64[ns]"), V.end.values.astype("datetime64[ns]")
        a, b = np.searchsorted(T, starts[-1]), np.searchsorted(T, until)
        last_ok = bool(b > a and np.isclose(M1.h.values[a:b].max(), V.h.iloc[-1]) and np.isclose(M1.l.values[a:b].min(), V.l.iloc[-1])
                       and np.isclose(M1.c.values[b - 1], V.c.iloc[-1]))
        # 線の元になる値(山谷・前日・前週)も、判断の時までの足だけ
        row = dict(no=n, decision_utc=r["time"], candles=len(V), all_starts_before_decision=bool((starts < until).all()),
                   all_ends_not_after_decision=bool((ends <= until).all()), last_candle_from_minutes_before_decision=last_ok)
        for kind, flag in (("clean", False), ("lines", True)):
            p = Path(tmp) / f"{n:02d}_{kind}.png"
            A.draw(c, n, r, flag, p)
            new, old = np.asarray(Image.open(p).convert("RGB")), np.asarray(Image.open(A.OUT / "pictures" / p.name).convert("RGB"))
            row[f"{kind}_same_pixels"] = bool(new.shape == old.shape and (new == old).all())
        rows.append(row)
t = pd.DataFrame(rows)
t.to_csv(A.OUT / "check_lines_pictures.csv", index=False)
print("scenes", len(t), "pictures", 2 * len(t), "png on disk", len(list((A.OUT / "pictures").glob("*.png"))))
for c in t.columns[3:]:
    print(c, int(t[c].sum()), "/", len(t))
