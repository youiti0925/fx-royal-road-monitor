"""8 random scenes (seed 103) of the middle reading, cut at the entry bar. No outcome is computed."""
import sys
sys.dont_write_bytecode = True
from lib import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(F)
plt.rcParams.update({"font.family": fm.FontProperties(fname=F).get_name(), "font.size": 17, "axes.unicode_minus": False})
OUT = HERE.parents[1] / "docs/research/round103"


def candles(ax, o, h, l, c, x0):
    for k in range(len(o)):
        x = x0 + k
        col = "#c0392b" if c[k] >= o[k] else "#2c6fbb"
        ax.vlines(x + .5, l[k], h[k], color=col, lw=1)
        ax.add_patch(plt.Rectangle((x + .15, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), 0.002), color=col))


def partial(D, tf, n, j, lastn):
    """closed bars before n plus the forming bar built from 1M up to minute j (bid, real prices)."""
    b = D.B[tf]; a = max(0, n - lastn)
    o, h, l, c = (list(b[k][a:n]) for k in "ohlc")
    f = int(np.searchsorted(D.t, b["start"][n])); m = D.m
    if f <= j:
        o.append(m.BidOpen.values[f]); h.append(m.BidHigh.values[f:j+1].max())
        l.append(m.BidLow.values[f:j+1].min()); c.append(m.BidClose.values[j])
    return a, o, h, l, c


def jst(t):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime("%Y-%m-%d %H:%M")


def draw(D, c, chan, path, no):
    s, i, j, p = c["s"], c["i"], c["j"], c["p"]
    C = chan[s]; up = s > 0
    stop = D.stop(c, MID["stop"]); tg = D.target(c, MID["tp"], chan); fill = D.side[s]["fill"][i]
    fig, ax = plt.subplots(3, 1, figsize=(14, 17))
    # 1H
    n = D.n["H1"][j]; p1 = int(C["p1"][i]); p2 = int(C["p2"][i])
    a, o, h, l, cl = partial(D, "H1", n, j, max(70, n - p1 + 10))
    candles(ax[0], o, h, l, cl, a)
    xx = np.array([p1, D.x["H1"][i] + 1]) ; low = C["b0"][i] + C["sl"][i] * xx; w = C["w"][i]
    ax[0].plot(xx + .5, s * low, color="#d4a000", lw=4); ax[0].plot(xx + .5, s * (low + w), color="#d4a000", lw=4)
    ax[0].fill_between(xx + .5, s * low, s * (low + w), color="#ffd84d", alpha=.2)
    b = D.side[s]["H1"]
    ax[0].plot([p1 + .5, p2 + .5], [s * b["l"][p1], s * b["l"][p2]], "o", ms=13, mfc="none", color="#7a5c00", mew=3)
    ax[0].set_title(f"① 1時間足: 黄色の帯は{'右上がり → 買いだけ' if up else '右下がり → 売りだけ'}(丸 = 線を引いた点)", fontsize=21)
    # 5M
    n = D.n["M5"][j]
    a, o, h, l, cl = partial(D, "M5", n, j, max(60, n - p + 20))
    candles(ax[1], o, h, l, cl, a)
    xx = np.array([p, D.x["M5"][i] + 4]); line = s * (c["H0"] + c["slope"] * (xx - p))
    ax[1].plot(xx + .5, line, color="#f26a1b", lw=4)
    ax[1].plot([p + .5, c["p2"] + .5], [s * D.side[s]["M5"]["h"][p], s * D.side[s]["M5"]["h"][c["p2"]]], "o", ms=13, mfc="none", color="#a33d00", mew=3)
    ax[1].set_title(f"② 5分足: 逆向きの強い{'下げ' if up else '上げ'}に、オレンジの線", fontsize=21)
    # 1M
    a0 = max(0, min(j - 90, D.move(s, i, p)[0] - 10)); m = D.m
    idx = slice(a0, j + 1)
    candles(ax[2], m.BidOpen.values[idx], m.BidHigh.values[idx], m.BidLow.values[idx], m.BidClose.values[idx], a0)
    q = np.arange(a0, j + 8)
    xm = D.x["M5"][j] + (q - j) / 5
    pa = np.searchsorted(D.t, D.B["M5"]["start"][p])
    ax[2].plot(q[q >= pa] + .5, s * (c["H0"] + c["slope"] * (xm[q >= pa] - p)), color="#f26a1b", lw=4)
    real_fill, real_stop = s * fill, s * stop
    ax[2].plot([j + 1.5], [real_fill], marker="^" if up else "v", ms=22, color="black")
    ax[2].annotate(f"入る({'買い' if up else '売り'}) {real_fill:.3f}", (j + 1.5, real_fill), xytext=(j + 7, real_fill), va="center", fontsize=20, arrowprops=dict(arrowstyle="->"))
    ax[2].hlines(real_stop, j - 40, j + 8, color="black", lw=3, ls="--")
    ax[2].text(j + 8, real_stop, f"損切り {real_stop:.3f}", va="center", fontsize=20)
    info = "利確の線なし → 見送り"
    if tg:
        f, lab = tg
        x60 = D.x["H1"][i] + np.arange(-60, 9) / 60
        r = float(lab[:-1]) / 100
        ax[2].plot(np.arange(j - 60, j + 9) + .5, s * (C["b0"][i] + C["sl"][i] * x60 + r * C["w"][i]), color="#e6197f", lw=4)
        t0 = s * float(f(i, i + 1)[0])
        ax[2].text(j + 8, t0, f"利確(ピンク {lab}) {t0:.3f}", va="center", fontsize=20, color="#b3105f")
        info = f"損切りまで {(fill-stop)/PIP:.1f} pips / 利確まで {(float(f(i,i+1)[0])-fill)/PIP:.1f} pips / スプレッド {D.spread[i]:.1f} pips(+別に0.5)"
    ax[2].set_xlim(a0, j + 34)
    ax[2].set_title("③ 1分足: オレンジの線を抜けたら、次の足で入る\n" + info, fontsize=20)
    for k, (tf, axis) in enumerate(zip(("H1", "M5", None), ax)):
        x0, x1 = axis.get_xlim(); tk = np.linspace(x0, x1 - (x1 - x0) * (.05 if tf else .3), 5).astype(int)
        t = D.B[tf]["start"] if tf else D.t
        axis.set_xticks(tk); axis.set_xticklabels([jst(t[min(max(v, 0), len(t)-1)])[5:] for v in tk], fontsize=14)
        axis.grid(alpha=.25); axis.yaxis.set_major_formatter("{x:.2f}")
    fig.suptitle(f"観測専用 / READY通知不可 / 売買未使用\n場面 {no}: {jst(D.t[i])}(日本時間) ドル円 {'買い' if up else '売り'} — 実験(検証ではない)・結果は見せない", fontsize=22, color="#a00000")
    fig.tight_layout(rect=(0, 0, 1, .955))
    fig.savefig(path, dpi=75); plt.close(fig)


if __name__ == "__main__":
    D = Data()
    cs, chan = D.scenes(MID)
    print("middle-reading scenes", len(cs), "buys", sum(c["s"] > 0 for c in cs))
    rng = np.random.default_rng(103)
    pick = sorted(rng.choice(len(cs), 8, replace=False))
    OUT.mkdir(parents=True, exist_ok=True)
    for no, k in enumerate(pick, 1):
        draw(D, cs[k], chan, OUT / f"scene_{no}.png", no)
    pd.DataFrame([dict(no=n, time_utc=str(D.t[cs[k]["i"]]), s=cs[k]["s"]) for n, k in enumerate(pick, 1)]).to_csv(HERE / "tables/scenes_seed103.csv", index=False)
