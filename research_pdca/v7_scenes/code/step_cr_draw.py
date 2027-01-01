"""実験。手順CR の絵(今は作り物の値動きだけ)。1回を2枚に分ける。
python -B step_cr_draw.py pre S07 …            入る前まで。線・入る所・損切り・利確。結果は描かない。-> step_cr/pre/
python -B step_cr_draw.py post LOOKED.csv S07 … 入った後。LOOKED.csv(id,pre_view)に、その回の書き込みが無いと描かない。-> step_cr/post/"""
import csv
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "scripts"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import picture_gate as PG
import step_cr_record as R
import step_cr_synth as S

plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
OUT = ROOT / "docs/research/v7_scenes/step_cr"


def bars(m, freq):
    p = m.set_index("t")[["BidOpen", "BidHigh", "BidLow", "BidClose"]]
    return p.resample(freq).agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()


def panel(ax, x, freq, t, title, exit_t=None, levels=True):
    w = pd.Timedelta(freq)
    for i, r in enumerate(x.itertuples()):
        c = "#e0524a" if r.BidClose >= r.BidOpen else "#3b6fd1"; ax.plot([i, i], [r.BidLow, r.BidHigh], color=c, lw=.7)
        ax.add_patch(plt.Rectangle((i - .33, min(r.BidOpen, r.BidClose)), .66, max(abs(r.BidClose - r.BidOpen), .0008), color=c))
    n = len(x); right = n + max(6, n * .16)
    sg = 1 if t["side"] == "買い" else -1
    for v, col, word, style in ((t["line"]["px"], "#333333", "線", "-"), (t["entry_px"], "#1b5e20", PG.entry_label(sg, t["entry_px"], t["stop"], t["target"]), "--"),
                                (t["stop"], "#c62828", "損切り", "-."), (t["target"], "#6a1b9a", "利確", "-.")):
        ax.plot([-1, n + .5], [v, v], color=col, lw=1, ls=style, zorder=.6)
        ax.text(n + 1, v, f"{word} {v:.3f}", color=col, fontsize=9, va="center")
    pos = lambda ts: x.index.searchsorted(ts.floor(freq))
    for ts, word, col in ((t["entry_t"], "入る時刻", "#1b5e20"),) + (((exit_t, "出た時刻", "#b35c00"),) if exit_t is not None else ()):
        i = pos(ts) - (0.5 if word == "入る時刻" else 0)
        ax.axvline(i, color=col, ls=":", lw=1, zorder=.4); ax.text(i, 1.005, word, color=col, fontsize=9, ha="center", va="bottom", transform=ax.get_xaxis_transform())
    tk = list(range(0, n, max(1, n // 8))); ax.set_xticks(tk); ax.set_xticklabels([x.index[i].strftime("%H:%M") for i in tk], fontsize=9)
    ax.set_xlim(-1, right); ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.2); ax.set_title(title, fontsize=10.5, loc="left", pad=14)


def draw(cid, after):
    name = {v: k for k, v in S.IDS.items()}[cid]; t, m = S.case(name); T = t["entry_t"]; sg = 1 if t["side"] == "買い" else -1
    X = (t["exit_t"] if t["exit_t"] is not None else m.t.iat[-1]) if after else None
    fig, axes = plt.subplots(2, 1, figsize=(15, 10), dpi=70)
    fig.subplots_adjust(left=.06, right=.98, top=.87, bottom=.05, hspace=.28)
    if after:
        end = X + (X - T) + pd.Timedelta("1min")                          # 出た後も同じ長さ
        end = max(end, T + pd.Timedelta("30min"))
    for ax, freq, back, word in ((axes[0], "5min", 240, "5分足"), (axes[1], "1min", 45, "1分足")):
        a = T - pd.Timedelta(minutes=back)
        part = m[(m.t >= a) & (m.t < (end if after else T))]             # 入る前の絵には、入る時刻より後の足を渡さない
        panel(ax, bars(part, freq), freq, t, word + "(Bid。時刻は足の始まり・世界時)", exit_t=X if after and t["exit_t"] is not None else None)
    fig.text(.5, .5, "作り物の値動き", fontsize=90, color="#888888", alpha=.18, ha="center", va="center", rotation=18)
    head = PG.headline(sg, t["entry_px"], t["stop"], t["target"])
    fig.text(.01, .965, f"作り物の値動き  {cid}  {t['side']}  {head}", fontsize=15)
    if after:
        why = "まだ(出ていない)" if t["exit_t"] is None else f"{t['exit_reason']} {t['exit_t']:%H:%M} {t['exit_px']:.3f}({100 * sg * (t['exit_px'] - t['entry_px']):+.1f}pips)"
        fig.text(.01, .935, f"2枚目:入った後  {why}", fontsize=12)
    else:
        fig.text(.01, .935, "1枚目:入る時刻より前だけ", fontsize=12)
    folder = OUT / ("post" if after else "pre"); folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"CR_{'post' if after else 'pre'}_{cid}.png"; fig.savefig(p); plt.close(fig); assert p.stat().st_size <= 300_000, p.stat().st_size
    return p


def written(path):
    with open(path, encoding="utf-8") as f:
        return {r["id"] for r in csv.DictReader(f) if (r.get("pre_view") or "").strip()}


if __name__ == "__main__":
    if sys.argv[1] == "pre":
        for cid in sys.argv[2:]: print(draw(cid, False))
    else:
        done = written(sys.argv[2]); no = [c for c in sys.argv[3:] if c not in done]
        if no: sys.exit("止めた:1枚目を見て書いていない回がある " + " ".join(no))
        for cid in sys.argv[3:]: print(draw(cid, True))
