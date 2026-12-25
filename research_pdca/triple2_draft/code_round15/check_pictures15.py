"""15回目の点検(作った人とは別)。A と B の絵に、入ると決めた時より後の足が無いかをコードで確かめる。勝ち負けは計算しない。

 1. 作った人の描くコードで同じ絵をもう一度描き(ファイルには書かない)、置いてある webp と1点も違わないかを見る。
 2. 描かれたろうそく足の表を取り出し、元の csv から自分で読んだ1分足と比べる:
    どの足の始まりも判断の時より前。足ごとの4つの値が「その足の始まり〜次の足の始まり(最後の足は判断の時)」の1分足だけで作った値と同じ。
 3. 絵の中の線(ろうそくのひげ)の右端が、最後の足であること。
 4. ページに埋めた絵が、ファイルと同じ中身か。
使い方: python check_pictures15.py A   /   python check_pictures15.py B   -> round15/check_pictures_<A|B>.csv
"""
import base64
import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round15"
WHICH = sys.argv[1]
sys.path.insert(0, str(HERE / WHICH))
if WHICH == "A":
    import plain as PL
    MOD, PNG, PAGE = PL, PL.PNG, PL.PAGE
else:
    import bplain as PL
    MOD, PNG, PAGE = PL.P14, PL.PNG, PL.PAGE
from PIL import Image                  # noqa: E402
import matplotlib.pyplot as plt       # noqa: E402


def raw_m1():
    parts = []
    for y in (2022, 2023, 2024, 2025):
        df = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=[0, 1, 2, 3, 4])
        df.columns = ["t", "o", "h", "l", "c"]
        df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(df[(df.t >= "2022-01-01") & (df.t < "2025-07-01")])
    return pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True)


M1 = raw_m1()
T = M1.t.values
ROWS, NOW = [], {}


def save(fig, path):
    ax = fig.axes[0]
    d = MOD.DRAWN.pop(ax)
    when = np.datetime64(pd.Timestamp(NOW["decision"]))
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    new = np.asarray(Image.open(buf).convert("RGB").quantize(128, dither=Image.Dither.NONE).convert("RGB"))
    old = np.asarray(Image.open(path).convert("RGB"))
    same_pixels = new.shape == old.shape and bool((new == old).all())
    starts = d.t.values.astype("datetime64[ns]")
    a = np.searchsorted(T, starts)
    b = np.r_[a[1:], np.searchsorted(T, when)]
    ok_time = bool((starts < when).all() and (np.diff(starts) > np.timedelta64(0, "ns")).all())
    ok_val = bool((b > a).all())
    if ok_val:
        hi = np.array([M1.h.values[x:y].max() for x, y in zip(a, b)])
        lo = np.array([M1.l.values[x:y].min() for x, y in zip(a, b)])
        ok_val = bool(np.allclose(hi, d.h.values) and np.allclose(lo, d.l.values)
                      and np.allclose(M1.o.values[a], d.o.values) and np.allclose(M1.c.values[b - 1], d.c.values))
    seg = ax.collections[0].get_segments()
    last_x = max(s[0][0] for s in seg)
    # ろうそく以外の点・折れ線が、最後の足より右に値動きを描いていないか(横線は値段の線なので除く)
    right = -1.0
    for ln in ax.lines:
        x = np.asarray(ln.get_xdata(), float)
        if len(x):
            right = max(right, float(np.nanmax(x)))
    ROWS.append(dict(file=path.name, decision_utc=NOW["decision"], candles=len(d), last_candle_start_utc=str(pd.Timestamp(starts[-1])),
                     last_minute_used_utc=str(pd.Timestamp(T[b[-1] - 1])), no_bar_after_decision=ok_time,
                     values_from_minutes_before_decision=ok_val, last_wick_is_last_candle=bool(abs(last_x - (len(d) - 1)) < 1e-9),
                     marks_not_right_of_last_candle=bool(right <= len(d) - 1 + 1e-9), same_pixels_as_file=same_pixels))


def main():
    MOD.save = save
    if WHICH == "A":
        for ladder in PL.TITLE:
            s, picked = PL.picks(ladder)
            for idx in picked:
                r = next(s.iloc[[idx]].itertuples())
                n = idx + 1
                head = f"{n}番 {PL.side_words(r)[0]}" + ("(帯の端)" if r.edge_only else "")
                NOW["decision"] = r.time
                files = [PNG / f"{ladder}_{n:03d}_{x}.webp" for x in ("big", "mid", "entry")]
                PL.big_picture(head, ladder, r, files[0])
                PL.middle_picture(head, ladder, r, files[1])
                PL.entry_picture(head, ladder, r, files[2])
    else:
        for ladder in PL.TITLE:
            s = pd.read_csv(OUT / f"B_scenes_{ladder}.csv", encoding="utf-8-sig")
            total = len(s)
            picked = list(range(total)) if ladder == "L0" or total <= 20 else [int((j + .5) * total / 20) for j in range(20)]
            for idx in picked:
                r = next(s.iloc[[idx]].assign(dip_at=0).itertuples())
                n = idx + 1
                head = f"{n}番 {'買い' if r.side == 'long' else '売り'}"
                NOW["decision"] = r.time
                files = [PNG / f"{ladder}_{n:03d}_{x}.webp" for x in ("big", "mid", "entry")]
                PL.P14.big_picture(head, ladder, r, files[0])
                PL.middle_picture(head, ladder, r, files[1])
                PL.entry_picture(head, ladder, r, files[2])
    t = pd.DataFrame(ROWS)
    on_disk = sorted(p.name for p in PNG.glob("*.webp"))
    html = PAGE.read_text(encoding="utf-8")
    embedded = re.findall(r"data:image/webp;base64,([A-Za-z0-9+/=]+)", html)
    blobs = {p.read_bytes() for p in PNG.glob("*.webp")}
    in_page = sum(base64.b64decode(x) in blobs for x in embedded)
    t.to_csv(OUT / f"check_pictures_{WHICH}.csv", index=False)
    print(WHICH, "pictures checked", len(t), "| files on disk", len(on_disk), "| same set", sorted(t.file) == on_disk)
    for c in ("no_bar_after_decision", "values_from_minutes_before_decision", "last_wick_is_last_candle",
              "marks_not_right_of_last_candle", "same_pixels_as_file"):
        print(c, int(t[c].sum()), "/", len(t))
    print("pictures in page", len(embedded), "| identical to files", in_page, "| other images in page", len(re.findall(r"<img", html)) - len(embedded))


if __name__ == "__main__":
    main()
