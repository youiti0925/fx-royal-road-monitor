"""round17 の確かめ(check16 の写し)。勝ち負けは計算しない。判断の足より後の値は使わない。
python check17.py pictures            絵を描き直し(ファイルは書かない)、元の csv の1分足と突き合わせる -> round17/check_pictures.csv
python check17.py cut 0..7            元の csv を判断の時より前で切り、足から作り直して同じ行・同じ線の距離になるか
python check17.py table               -> round17/check_cut.csv
"""
import base64
import gzip
import io
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import common
import run17 as R

TMP = "/tmp/claude-0/s/297670254253/scratchpad"
# 作り直して確かめる場面: (段, 元の版の場面の中の時刻順の位置)
PICKS = [("L0", .15), ("L0", .5), ("L0", .9), ("L1", .2), ("L1", .55), ("L1", .85), ("L3", .3), ("L3", .7)]


def cut(k):
    name, frac = PICKS[k]
    s = R.load(name, **R.BASE[name])
    r = R.firsts(s).iloc[int(frac * len(R.firsts(s)))]
    sw = {k: R.BASE[name].get(k, 0) for k in ("x1", "x2b", "x3")}
    filt = {k: R.BASE[name].get(k, 0) for k in ("x2a", "x2c", "x4")}
    d_full = R.distances(F.all_bars(F.params()), F.params(), name, next(pd.DataFrame([r]).itertuples()))
    until = pd.Timestamp(r.time)
    lim = until.strftime("%Y%m%d%H:%M:%S")
    with tempfile.TemporaryDirectory(dir=TMP) as tmp:
        tmp = Path(tmp)
        (tmp / "data").mkdir()
        kept = 0
        for year in range(2022, 2026):
            src = common.DATA / f"USDJPY_m1_{year}.csv.gz"
            with gzip.open(src, "rt") as f, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
                g.write(f.readline())
                for line in f:
                    t = line[:19]                     # 月/日/年 時:分:秒
                    if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                        g.write(line)
                        kept += 1
        real = common.DATA, common.CACHE, F.CACHE
        common.DATA = F.DATA = tmp / "data"
        common.CACHE = F.CACHE = tmp / "cache"
        P = F.params()
        bars = F.all_bars(P)
        tf = F.LADDERS[name][1]
        assert bars["M1"].t.max() < until and bars[tf].end.iloc[-1] == until, "切れていない"
        R.switch(**sw)
        new = R.chosen(F.run(P, F.context(P, bars, name), tf, 5)[0], **filt)
        rr = new[(new.time == r.time) & (new.side == r.side) & (new.kind == r.kind)]
        d_cut = R.distances(bars, P, name, next(rr.itertuples()))
        last = str(bars["M1"].t.max())
        common.DATA, common.CACHE, F.CACHE = real
    full = R.load(name, **R.BASE[name])
    want = full[full.i <= r.i].reset_index(drop=True)
    line = dict(ladder=name, decision_utc=r.time, side=r.side, m1_rows_kept=kept, last_m1_utc=last, rows_until_then=len(want),
                rebuilt=len(new), same=bool(want.equals(new)),
                same_line_distances=bool(pd.Series(d_full).equals(pd.Series(d_cut))))
    print(line, flush=True)
    pd.DataFrame([line]).to_csv(Path(TMP) / f"r17_cut_{k}.csv", index=False)


def pictures():
    import matplotlib.pyplot as plt
    from PIL import Image
    import plain17 as PL
    parts = []
    for y in (2022, 2023, 2024, 2025):
        df = pd.read_csv(common.DATA / f"USDJPY_m1_{y}.csv.gz", usecols=[0, 1, 2, 3, 4])
        df.columns = ["t", "o", "h", "l", "c"]
        df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(df[(df.t >= "2022-01-01") & (df.t < "2025-07-01")])
    M1 = pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    T = M1.t.values
    out = []

    def save(fig, path):
        ax = fig.axes[0]
        d = PL.DRAWN.pop(ax)
        when = np.datetime64(pd.Timestamp(PL.CHECKS[-1]["decision_utc"]))
        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        plt.close(fig)
        new = np.asarray(Image.open(buf).convert("RGB").quantize(128, dither=Image.Dither.NONE).convert("RGB"))
        old = np.asarray(Image.open(path).convert("RGB"))
        starts = d.t.values.astype("datetime64[ns]")
        a = np.searchsorted(T, starts)
        b = np.r_[a[1:], np.searchsorted(T, when)]
        ok = bool((b > a).all())
        if ok:
            hi = np.array([M1.h.values[x:y].max() for x, y in zip(a, b)])
            lo = np.array([M1.l.values[x:y].min() for x, y in zip(a, b)])
            ok = bool(np.allclose(hi, d.h.values) and np.allclose(lo, d.l.values)
                      and np.allclose(M1.o.values[a], d.o.values) and np.allclose(M1.c.values[b - 1], d.c.values))
        right = max((float(np.nanmax(np.asarray(ln.get_xdata(), float))) for ln in ax.lines if len(ln.get_xdata())), default=-1.0)
        last_x = max(s[0][0] for s in ax.collections[0].get_segments())
        out.append(dict(file=path.name, decision_utc=str(when), candles=len(d), last_minute_used_utc=str(pd.Timestamp(T[b[-1] - 1])),
                        no_bar_after_decision=bool((starts < when).all()), values_from_minutes_before_decision=ok,
                        last_wick_is_last_candle=bool(abs(last_x - (len(d) - 1)) < 1e-9),
                        marks_not_right_of_last_candle=bool(right <= len(d) - 1 + 1e-9),
                        same_pixels_as_file=bool(new.shape == old.shape and (new == old).all())))

    PL.save = save
    meta = pd.read_csv(F.OUT / "pictures.csv", encoding="utf-8-sig")
    for m in meta.to_dict("records"):
        s = PL.scenes(m["ladder"])
        r = next(s[(s.time == m["decision_utc"]) & (s.entry - m["entry"]).abs().lt(1e-6)].itertuples())
        PL.CHECKS.append(dict(decision_utc=r.time))
        head = f"{m['number']}番 {m['side']}"
        PL.big_picture(head, m["ladder"], r, F.OUT / m["big_picture"])
        PL.middle_picture(head, m["ladder"], r, F.OUT / m["mid_picture"])
        PL.entry_picture(head, m["ladder"], r, F.OUT / m["entry_picture"])
    t = pd.DataFrame(out)
    t.to_csv(F.OUT / "check_pictures.csv", index=False)
    print("pictures checked", len(t), "| files on disk", len(list(PL.PNG.glob("*.webp"))))
    for c in ("no_bar_after_decision", "values_from_minutes_before_decision", "last_wick_is_last_candle",
              "marks_not_right_of_last_candle", "same_pixels_as_file"):
        print(c, int(t[c].sum()), "/", len(t))
    blobs = {p.read_bytes() for p in PL.PNG.glob("*.webp")}
    for page in (PL.PAGE,):
        html = page.read_text(encoding="utf-8")
        em = re.findall(r"data:image/webp;base64,([A-Za-z0-9+/=]+)", html)
        print(page.name, "images", len(re.findall("<img", html)), "embedded", len(em), "identical to files",
              sum(base64.b64decode(x) in blobs for x in em), "MB", round(page.stat().st_size / 1e6, 2))


if __name__ == "__main__":
    if sys.argv[1] == "pictures":
        pictures()
    elif sys.argv[1] == "cut":
        cut(int(sys.argv[2]))
    else:
        t = pd.concat([pd.read_csv(Path(TMP) / f"r17_cut_{k}.csv") for k in range(len(PICKS))])
        t.to_csv(F.OUT / "check_cut.csv", index=False)
        print(t.to_string(index=False))
