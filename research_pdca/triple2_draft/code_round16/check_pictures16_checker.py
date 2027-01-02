"""fresh checker: redraw every round16 picture in memory (nothing written to the repo), read the candles back from the drawn artists,
compare with raw 1-minute csv strictly before the decision time, and compare pixels with the file on disk. No outcome."""
import io, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
REPO = Path("/home/user/fx-royal-road-monitor")
sys.path.insert(0, str(REPO / "research_pdca/triple2_draft/code_round16"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import finder as F, run16 as R, plain16 as PL
parts = []
for y in (2022, 2023, 2024, 2025):
    df = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=[0, 1, 2, 3, 4]); df.columns = list("tohlc")
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f"); parts.append(df)
M1 = pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True)
T = M1.t.values
out = []; WHEN = [None]
def save(fig, path):
    ax = fig.axes[0]; d = PL.DRAWN.pop(ax); when = np.datetime64(pd.Timestamp(WHEN[0]))
    seg = ax.collections[0].get_segments(); body = list(ax.containers[0])
    n = len(seg)
    lo = np.array([s[0][1] for s in seg]); hi = np.array([s[1][1] for s in seg]); xs = np.array([s[0][0] for s in seg])
    starts = d.t.values.astype("datetime64[ns]")
    stop = int(np.searchsorted(T, when))            # minutes strictly before the decision time
    a = np.searchsorted(T[:stop], starts); b = np.r_[a[1:], stop]
    ok_t = bool(n == len(d) == len(body) and (starts < when).all() and (b > a).all() and (np.diff(xs) == 1).all() and xs[0] == 0)
    ok_v = False
    if ok_t:
        H = np.array([M1.h.values[x:y].max() for x, y in zip(a, b)]); L = np.array([M1.l.values[x:y].min() for x, y in zip(a, b)])
        top = np.array([p.get_y() + p.get_height() for p in body]); bot = np.array([p.get_y() for p in body])
        o = M1.o.values[a]; c = M1.c.values[b - 1]
        ok_v = bool(np.allclose(H, hi) and np.allclose(L, lo) and np.allclose(bot, np.minimum(o, c)) and np.allclose(top, np.maximum(np.maximum(o, c), np.minimum(o, c) + .001)))
    # every other drawn thing with data x: lines/markers/bars not right of last candle unless horizontal (level lines, labels)
    worst = -1.0
    for ln in ax.lines:
        x = np.asarray(ln.get_xdata(), float); yv = np.asarray(ln.get_ydata(), float)
        if len(x): worst = max(worst, float(x.max()))
    nbars = sum(len(c) for c in ax.containers)
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    new = np.asarray(Image.open(buf).convert("RGB").quantize(128, dither=Image.Dither.NONE).convert("RGB"))
    old = np.asarray(Image.open(path).convert("RGB"))
    out.append(dict(file=path.name, decision=str(when), candles=n, last_candle_start=str(starts[-1]), times_ok=ok_t, values_ok=ok_v,
                    lines_not_right=bool(worst <= n - 1 + 1e-9), only_one_bar_set=bool(nbars == n and len(ax.containers) == 1),
                    same_pixels=bool(new.shape == old.shape and (new == old).all())))
PL.save = save
meta = pd.read_csv(F.OUT / "pictures.csv", encoding="utf-8-sig")
for m in meta.to_dict("records"):
    s = PL.scenes(m["ladder"], 0 if str(m["number"]).endswith("早い") else R.BASE_N, 1)
    r = next(s[(s.time == m["decision_utc"]) & (s.entry - m["entry"]).abs().lt(1e-6)].itertuples())
    WHEN[0] = r.time; n = str(m["number"])
    head = f"{n}番 {m['side']}" if m["page"] == "index" else f"比べ{n.split('-')[0]} {n.split('-')[1]}　{m['side']}"
    PL.big_picture(head, m["ladder"], r, F.OUT / m["big_picture"]); PL.middle_picture(head, m["ladder"], r, F.OUT / m["mid_picture"]); PL.entry_picture(head, m["ladder"], r, F.OUT / m["entry_picture"])
t = pd.DataFrame(out); t.to_csv("mypic.csv", index=False)
print(len(t), "files on disk", len(list((F.OUT / "pictures").glob("*.webp"))), "distinct", t.file.nunique())
for c in ("times_ok", "values_ok", "lines_not_right", "only_one_bar_set", "same_pixels"): print(c, int(t[c].sum()), "/", len(t))
