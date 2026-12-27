"""python -B draw_clean.py : 6 clean H1 charts for the owner to draw on (candles only)."""
import sys
sys.dont_write_bytecode = True
from pics import *

OUT = ROOT / "docs/research/draw"


def clean(B, month, path):
    h1 = B["H1"]
    d0 = pd.Timestamp(month + "-01"); d0 += pd.Timedelta(days=(7 - d0.dayofweek) % 7)
    a = idx(B, d0 - pd.Timedelta("14D")); full = idx(B, d0 + pd.Timedelta("14D"))
    o, h, l, c = (h1[k][a:full] for k in "ohlc"); n = full - a; k = np.arange(n)
    fig = plt.figure(figsize=(16, 11), dpi=100)
    fig.text(.5, .993, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=24, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .943, "あなたならどの波を測りますか(青い線で波をなぞってください)。\n入るならどこですか(印をつけてください)", ha="center", va="top", fontsize=31, weight="bold", linespacing=1.3)
    ax = fig.add_axes([.088, .075, .89, .70])
    rg = h.max() - l.min()
    ax.set_xlim(-3, n + 2); ax.set_ylim(l.min() - .05 * rg, h.max() + .08 * rg)
    up = c >= o
    ax.vlines(k, l, h, color="#444", lw=1, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .01)[up], .8, o[up], color="white", edgecolor="#333", lw=.7, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .8, c[~up], color="#444", edgecolor="#333", lw=.7, zorder=3)
    T = pd.DatetimeIndex(h1["start"][a:full]) + JST
    weeks = [i for i in range(n) if i == 0 or T[i].isocalendar()[1] != T[i-1].isocalendar()[1]]
    weeks = [i for p, i in enumerate(weeks) if p + 1 == len(weeks) or weeks[p+1] - i > 40]   # drop stub weeks
    ax.set_xticks(weeks, [f"{T[i].month}/{T[i].day}" for i in weeks]); ax.tick_params(labelsize=27); ax.grid(alpha=.25)
    ax.axvline(n - .5, color="#d00000", lw=2)
    ax.text(n - .5, 1.005, "今", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=30, color="#d00000", weight="bold")
    ax.text(0, 1.008, f"ドル円 1時間足　{T[0].year}年{T[0].month}/{T[0].day}～{T[-1].month}/{T[-1].day}（日本時間）", transform=ax.transAxes, ha="left", va="bottom", fontsize=24)
    fig.savefig(path); plt.close(fig)
    print(path.name, n, "bars", T[0], "->", T[-1])


if __name__ == "__main__":
    B = bars()
    for m in MONTHS:
        clean(B, m, OUT / f"nami_{m.replace('-', '_')}.png")
