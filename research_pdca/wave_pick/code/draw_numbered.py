"""python -B draw_numbered.py : the same clean H1 charts with numbered turning points, so the owner can answer in words."""
import sys
sys.dont_write_bytecode = True
from pics import *

OUT = ROOT / "docs/research/draw"
STEP = 0.80  # yen; a turn is numbered once price has come back this far (drawing aid only, not a trading rule)


def zigzag(h, l, step):
    pts = []; d = 0; hi = 0; lo = 0
    for i in range(1, len(h)):
        if h[i] > h[hi]: hi = i
        if l[i] < l[lo]: lo = i
        if d >= 0 and h[hi] - l[i] >= step and hi < i:
            pts.append((hi, h[hi], 1)); d = -1; lo = i
            hi = i
        elif d <= 0 and h[i] - l[lo] >= step and lo < i:
            pts.append((lo, l[lo], -1)); d = 1; hi = i
            lo = i
    pts.append((hi, h[hi], 1) if d > 0 else (lo, l[lo], -1))
    return pts


def numbered(B, month, path):
    h1 = B["H1"]
    d0 = pd.Timestamp(month + "-01"); d0 += pd.Timedelta(days=(7 - d0.dayofweek) % 7)
    a = idx(B, d0 - pd.Timedelta("14D")); full = idx(B, d0 + pd.Timedelta("14D"))
    o, h, l, c = (np.asarray(h1[k][a:full], float) for k in "ohlc"); n = full - a; k = np.arange(n)
    fig = plt.figure(figsize=(16, 11), dpi=100)
    fig.text(.5, .993, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=24, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .943, "番号で教えてください\n「測る波は ○番→○番。入るなら ○番のあたり」", ha="center", va="top", fontsize=31, weight="bold", linespacing=1.3)
    ax = fig.add_axes([.088, .075, .89, .70])
    rg = h.max() - l.min()
    ax.set_xlim(-3, n + 2); ax.set_ylim(l.min() - .10 * rg, h.max() + .12 * rg)
    up = c >= o
    ax.vlines(k, l, h, color="#444", lw=1, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .01)[up], .8, o[up], color="white", edgecolor="#333", lw=.7, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .8, c[~up], color="#444", edgecolor="#333", lw=.7, zorder=3)
    for j, (i, p, s) in enumerate(zigzag(h, l, STEP), 1):
        ax.annotate(str(j), (i, p), xytext=(0, 26 * s), textcoords="offset points", ha="center", va="center", fontsize=26,
                    weight="bold", color="#0044dd", bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec="#0044dd", lw=2), zorder=6)
    T = pd.DatetimeIndex(h1["start"][a:full]) + JST
    weeks = [i for i in range(n) if i == 0 or T[i].isocalendar()[1] != T[i-1].isocalendar()[1]]
    weeks = [i for p, i in enumerate(weeks) if p + 1 == len(weeks) or weeks[p+1] - i > 40]
    ax.set_xticks(weeks, [f"{T[i].month}/{T[i].day}" for i in weeks]); ax.tick_params(labelsize=27); ax.grid(alpha=.25)
    ax.axvline(n - .5, color="#d00000", lw=2)
    ax.text(n - .5, 1.005, "今", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=30, color="#d00000", weight="bold")
    ax.text(0, 1.008, f"ドル円 1時間足　{T[0].year}年{T[0].month}/{T[0].day}～{T[-1].month}/{T[-1].day}（日本時間）　番号は山と谷に付けた目印です", transform=ax.transAxes, ha="left", va="bottom", fontsize=22)
    fig.savefig(path); plt.close(fig)
    print(path.name)


if __name__ == "__main__":
    B = bars()
    for m in MONTHS:
        numbered(B, m, OUT / f"bango_{m.replace('-', '_')}.png")
