"""点検役: 絵を作り直し、絵の中の足を元の1分足(判断の時より前だけ)と突き合わせる。勝ち負けは見ない。"""
import sys, io, re, base64
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
CODE = Path("/home/user/fx-royal-road-monitor/research_pdca/triple2_draft/code_round17")
sys.path.insert(0, str(CODE))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import finder as F, common, plain17 as PL
parts = []
for y in (2022, 2023, 2024, 2025):
    df = pd.read_csv(common.DATA / f"USDJPY_m1_{y}.csv.gz", usecols=[0, 1, 2, 3, 4]); df.columns = list("tohlc")
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f"); parts.append(df)
M1 = pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True)
T = M1.t.values; H = M1.h.values; L = M1.l.values
out = []; CUR = {}
def save(fig, path):
    ax = fig.axes[0]
    d = PL.DRAWN.pop(ax)
    when = np.datetime64(pd.Timestamp(CUR["when"]))
    seg = ax.collections[0].get_segments()
    xs = np.array([s[0][0] for s in seg]); lo = np.array([min(s[0][1], s[1][1]) for s in seg]); hi = np.array([max(s[0][1], s[1][1]) for s in seg])
    starts = d.t.values.astype("datetime64[ns]")
    a = np.searchsorted(T, starts); b = np.r_[a[1:], np.searchsorted(T, when)]
    ok_time = bool((starts < when).all() and (b > a).all() and len(seg) == len(d))
    ok_val = ok_time and bool(np.allclose(hi, [H[x:y].max() for x, y in zip(a, b)]) and np.allclose(lo, [L[x:y].min() for x, y in zip(a, b)]))
    nbars = len(ax.containers[0]) if ax.containers else -1
    # 足の右に線・点が出ていないか(字は除く)
    mx = -1.0
    for ln in ax.lines:
        xd = np.asarray(ln.get_xdata(), float)
        if len(xd): mx = max(mx, float(np.nanmax(xd)))
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    new = np.asarray(Image.open(buf).convert("RGB").quantize(128, dither=Image.Dither.NONE).convert("RGB"))
    old = np.asarray(Image.open(path).convert("RGB"))
    out.append(dict(file=path.name, decision_utc=str(when), candles=len(d), last_candle_start_utc=str(starts[-1]),
                    last_minute_used_utc=str(pd.Timestamp(T[b[-1] - 1])), no_bar_after_decision=ok_time, values_only_from_before=ok_val,
                    bodies_equal_candles=bool(nbars == len(d)), wicks_end_at_last_candle=bool(abs(xs.max() - (len(d) - 1)) < 1e-9),
                    lines_not_right_of_last_candle=bool(mx <= len(d) - 1 + 1e-9), same_pixels_as_file=bool(new.shape == old.shape and (new == old).all())))
PL.save = save
meta = pd.read_csv(F.OUT / "pictures.csv", encoding="utf-8-sig")
for m in meta.to_dict("records"):
    s = PL.scenes(m["ladder"])
    r = next(s[(s.time == m["decision_utc"]) & (s.entry - m["entry"]).abs().lt(1e-6)].itertuples())
    CUR["when"] = r.time
    PL.CHECKS.append(dict(decision_utc=r.time))
    head = f"{m['number']}番 {m['side']}"
    PL.big_picture(head, m["ladder"], r, F.OUT / m["big_picture"]); PL.middle_picture(head, m["ladder"], r, F.OUT / m["mid_picture"]); PL.entry_picture(head, m["ladder"], r, F.OUT / m["entry_picture"])
t = pd.DataFrame(out); t.to_csv("mypics.csv", index=False)
print("pictures", len(t), "files", len(list(PL.PNG.glob("*.webp"))))
for c in t.columns[5:]: print(c, int(t[c].sum()), "/", len(t))
blobs = {p.read_bytes() for p in PL.PNG.glob("*.webp")}
html = PL.PAGE.read_text(encoding="utf-8")
em = re.findall(r"data:image/webp;base64,([A-Za-z0-9+/=]+)", html)
print("page imgs", len(re.findall("<img", html)), "embedded", len(em), "same as files", sum(base64.b64decode(x) in blobs for x in em), "external src", len(re.findall(r'src="(?!data:)', html)))
