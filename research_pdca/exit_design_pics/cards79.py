"""10 cards of the confirmed entry for the owner (round79). usage: python -B cards79.py
Entry detector = zone_year2/check/own.py (E2, s786), imported unchanged. Data < 2024-02-01 only (own.load).
Result shown = PREREG main reading (1 min delay, 0.5 pips extra)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research_pdca/zone_year2/check"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import own
from own import PIP

matplotlib.rcParams["font.family"] = "IPAGothic"
OUT = ROOT / "docs/research/round79"
SEED, DPI, W, H = 86, 150, 7.2, 17.0
GREEN, RED, BLUE, ORANGE = "#1b7f37", "#c62828", "#1457c8", "#c77700"
FOOT = "観測専用 / READY通知不可 / 売買未使用"


def direction_line(b):
    """own.direction() loop again, to get the level whose close-break flips the state after each bar."""
    h, l, c = b["h"], b["l"], b["c"]
    _, _, lows, snap = own.direction(b)
    highs, s, ext, out = [], 0, 0, []
    k = 5
    for i in range(len(c)):
        p = i - k
        if p >= k and h[p] > h[p-k:p].max() and h[p] >= h[p+1:i+1].max(): highs.append(p)
        lo = lows[:snap[i]]
        if s == 0:
            if highs and c[i] > h[highs[-1]]: s, ext = 1, i
            elif lo and c[i] < l[lo[-1]]: s, ext = -1, i
        elif s == 1:
            if h[i] > h[ext]: ext = i
            d = next((q for q in reversed(lo) if q < ext), None)
            if d is not None and c[i] < l[d]: s, ext = -1, ext + int(np.argmin(l[ext:i+1]))
        else:
            if l[i] < l[ext]: ext = i
            d = next((q for q in reversed(highs) if q < ext), None)
            if d is not None and c[i] > h[d]: s, ext = 1, ext + int(np.argmax(h[ext:i+1]))
        d = next((q for q in reversed(lo if s == 1 else highs) if q < ext), None) if s else None
        out.append((s, d))
    assert [x[0] for x in out] == list(own.direction(b)[0])
    return out


def candles(ax, o, h, l, c):
    x = np.arange(len(c))
    lw = 1.0 if len(c) < 200 else 0.6
    ax.vlines(x, l, h, color="#999999", lw=lw * 0.8, zorder=2)
    body = max(1.0, min(5.0, 330 / len(c)))
    ax.vlines(x, np.minimum(o, c), np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.004), color="#555555", lw=body, zorder=3)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#bbbbbb")


def spread(ys, gap):
    """Label heights pushed apart so that they do not overlap."""
    order = np.argsort(ys)
    v = np.array(ys, float)[order]
    for _ in range(100):
        for i in range(1, len(v)):
            d = gap - (v[i] - v[i-1])
            if d > 0:
                v[i-1] -= d / 2; v[i] += d / 2
    out = np.empty_like(v); out[order] = v
    return out


def labelled(ax, n, items, lo, hi, x_from, room=0.42, size=17, height_in=5.0):
    """Horizontal lines with their names in a blank margin on the right. items = (price, text, colour, style)."""
    pad = 0.09 * (hi - lo)
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n + room / (1 - room) * n)
    gap = (hi - lo + 2 * pad) * (size * 2.7 / 72) / height_in
    ys = spread([i[0] for i in items], gap)
    for (v, text, col, ls), y in zip(items, ys):
        ax.plot([x_from, n], [v, v], color=col, ls=ls, lw=2, zorder=4)
        ax.plot([n, n + 0.04 * n], [v, y], color=col, lw=1, zorder=4)
        ax.text(n + 0.05 * n, y, text, color=col, fontsize=size, va="center", ha="left", linespacing=1.1, zorder=6)


class Pics:
    def __init__(self):
        self.D = own.Data(own.load())
        vis = own.all_visits(self.D)
        self.vis = {id(v): v for v in vis}
        d = own.rows_for(vis, "E2", "s786")
        t = own.Walk(self.D).table(d, delay=1)
        t["pips"] = t.pips - 0.5
        t["stop_pips"] = (t.close - t.stop) * t.s / PIP
        t["target_pips"] = (t.target - t.close) * t.s / PIP
        self.t = t.sort_values("time").reset_index(drop=True)
        self.line = direction_line(self.D.B["D"])

    def draw(self):
        rng = np.random.default_rng(SEED)
        ix = []
        for s in (1, -1):
            pool = self.t.index[self.t.s == s]
            ix += list(rng.choice(pool, min(5, len(pool)), replace=False))
        return self.t.loc[sorted(ix)]

    # ---- panels
    def daily(self, ax, r):
        B = self.D.B["D"]; s = r.s
        j = int(np.searchsorted(B["end"], np.datetime64(r.time, "ns"), side="right")) - 1
        st, q = self.line[j]
        assert st == s
        a = max(0, min(j - 70, q - 8))
        o, h, l, c = (B[k][a:j+1] for k in "ohlc")
        candles(ax, o, h, l, c)
        level = B["l"][q] if s > 0 else B["h"][q]
        n = len(c)
        lo, hi = min(l.min(), level), max(h.max(), level)
        ax.set_ylim(lo - 0.08 * (hi - lo), hi + 0.08 * (hi - lo))
        ax.set_xlim(-1, n * 1.2)
        ax.plot([q - a, n], [level, level], color=BLUE, lw=3, zorder=4)
        ax.plot([q - a], [level], "o", color=BLUE, ms=9, zorder=5)
        col = GREEN if s > 0 else RED
        y0, y1 = (0.25, 0.75) if s > 0 else (0.75, 0.25)
        ax.annotate("", xy=(0.92, y1), xytext=(0.92, y0), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=5, mutation_scale=30))
        word = "上向き" if s > 0 else "下向き"
        how = "下で" if s > 0 else "上で"
        self.head(ax, f"① 日足：{word}", f"青い線より{how}足が終わるまで、{word}", col)
        return len(c)

    def head(self, ax, title, sub, col="black"):
        ax.text(0, 1.115, title, transform=ax.transAxes, fontsize=21, color=col, va="bottom", weight="bold")
        ax.text(0, 1.025, sub, transform=ax.transAxes, fontsize=15.5, color="#222222", va="bottom")

    def wave(self, ax, r):
        s = r.s; htf = r.htf
        B, M = self.D.B[htf], self.D.B["M15"]
        u = int(r.u)
        now = M["end"][u]
        j = int(np.searchsorted(B["end"], now, side="right")) - 1
        o, h, l, c = (list(B[k][:j+1]) for k in "ohlc")
        start = list(B["start"][:j+1])
        x0 = int(np.searchsorted(M["start"], B["end"][j]))
        if x0 <= u:                                   # the unfinished wave bar, built from 15m bars
            o.append(M["o"][x0]); h.append(M["h"][x0:u+1].max()); l.append(M["l"][x0:u+1].min()); c.append(M["c"][u])
            start.append(M["start"][x0])
        o, h, l, c = map(np.array, (o, h, l, c))
        a, z = r.wstart, r.wtop
        first, last = (l, h) if s > 0 else (h, l)
        iz = int(np.flatnonzero(np.isclose(last, z, atol=1e-7, rtol=0))[-1])
        ia = int(np.flatnonzero(np.isclose(first[:iz+1], a, atol=1e-7, rtol=0))[-1])
        n = len(c)
        lft = max(0, min(ia - 15, n - 80))
        ia, iz, n = ia - lft, iz - lft, n - lft
        o, h, l, c = (v[lft:] for v in (o, h, l, c))
        candles(ax, o, h, l, c)
        half = z - 0.5 * (z - a)
        end = z - 0.786 * (z - a)
        labelled(ax, n, [(half, "半分", ORANGE, "-"), (end, "ここを越えたら\n流れは終わり", RED, "-")],
                 min(l.min(), a, z), max(h.max(), a, z), ia, height_in=4.4, size=16)
        ax.plot([ia, iz], [a, z], color=GREEN, lw=6, solid_capstyle="round", zorder=5, alpha=0.85)
        ax.plot([ia, iz], [a, z], "o", color=GREEN, ms=11, zorder=6)
        box = dict(fc="white", ec="none", alpha=0.85, pad=1)
        ax.annotate("始まり", (ia, a), xytext=(0, -14 if s > 0 else 14), textcoords="offset points", ha="center",
                    va="top" if s > 0 else "bottom", fontsize=16, color=GREEN, bbox=box, zorder=7)
        ax.annotate("終わり", (iz, z), xytext=(0, 14 if s > 0 else -14), textcoords="offset points", ha="center",
                    va="bottom" if s > 0 else "top", fontsize=16, color=GREEN, bbox=box, zorder=7)
        name = "4時間足" if htf == "H4" else "1時間足"
        self.head(ax, f"② {name}：波（緑の太い線）", f"波の半分まで戻るのを待つ")
        return dict(wave_bars=iz - ia, start=pd.Timestamp(start[lft + ia]) + pd.Timedelta("9h"))

    def entry(self, ax, r, after):
        M = self.D.B["M15"]; u = int(r.u); s = r.s
        a = u - 95
        e = u
        if after:
            e = int(np.searchsorted(M["start"], np.datetime64(r.exit_time, "ns"), side="right")) - 1
        # long trades: keep every 15m bar, the window simply grows to the right
        last = min(e + (max(3, (e - a) // 30) if after else 0), len(M["c"]) - 1) if after else u
        o, h, l, c = (M[k][a:last+1] for k in "ohlc")
        n = len(c)
        candles(ax, o, h, l, c)
        sd, td = (f"{v:.1f}" if v < 5 else f"{v:.0f}" for v in (r.stop_pips, r.target_pips))
        items = [(r.target, f"利確\n{td} pips先", GREEN, (0, (5, 2))),
                 (r.close, "入る値段", "black", (0, (5, 2))),
                 (r.stop, f"損切り\n{sd} pips先", RED, (0, (5, 2)))]
        x = u - a
        labelled(ax, n, items, min(l.min(), r.stop, r.target), max(h.max(), r.stop, r.target),
                 max(0, x - 15) if not after else x, room=0.3, height_in=4.4 if not after else 6.0)
        ax.plot([x], [r.close], "o", color="black", ms=11, zorder=7)
        ax.axvline(x, color="black", lw=0.8, alpha=0.4, zorder=1)
        up = s > 0
        ax.annotate("入る", (x, r.close), xytext=(-95, -32 if up else 32), textcoords="offset points",
                    fontsize=18, ha="center", va="center", weight="bold", zorder=8,
                    bbox=dict(fc="white", ec="black", pad=3),
                    arrowprops=dict(arrowstyle="-|>", color="black", lw=2))
        act = "買う" if up else "売る"
        if not after:
            self.head(ax, f"③ 15分足：ここで{act}", f"足が{'上' if up else '下'}に向き直って終わったら入る")
        else:
            xe = e - a
            px = r.target if r.res == "target" else r.stop
            col = GREEN if r.pips > 0 else RED
            ax.plot([xe], [px], "*", color=col, ms=22, mec="white", zorder=9)
            self.head(ax, "15分足：そのあと", "★の所で終わった")
        return n


def footer(fig):
    fig.text(0.5, 0.008, FOOT, fontsize=10, ha="center", color="#666666")


def title(fig, r, n, y1, y2):
    jst = pd.Timestamp(r.time) + pd.Timedelta("9h")
    act = "買い" if r.s > 0 else "売り"
    fig.text(0.04, y1, f"{n}番　{act}", fontsize=28, weight="bold", va="center")
    fig.text(0.04, y2, f"ドル円　{jst.year}年{jst.month}月{jst.day}日 {jst:%H:%M}（日本時間）", fontsize=17, va="center")


def card(P, r, n):
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    title(fig, r, n, 0.978, 0.955)
    ax1 = fig.add_axes([0.04, 0.705, 0.92, 0.180])
    ax2 = fig.add_axes([0.04, 0.370, 0.92, 0.260])
    ax3 = fig.add_axes([0.04, 0.035, 0.92, 0.260])
    P.daily(ax1, r)
    info = P.wave(ax2, r)
    P.entry(ax3, r, False)
    footer(fig)
    fig.savefig(OUT / f"card_{n:02d}.png", dpi=DPI)
    plt.close(fig)

    fig = plt.figure(figsize=(W, 9.0), dpi=DPI)
    title(fig, r, n, 0.962, 0.920)
    ax = fig.add_axes([0.04, 0.165, 0.92, 0.590])
    bars = P.entry(ax, r, True)
    word = f"勝ち +{r.pips:.0f} pips" if r.pips > 0 else f"負け −{-r.pips:.0f} pips"
    fig.text(0.5, 0.127, word, fontsize=32, weight="bold", ha="center", va="center", color=GREEN if r.pips > 0 else RED)
    mins = (r.exit_time - r.time).total_seconds() / 60
    dur = f"{mins:.0f}分" if mins < 60 else f"約{mins/60:.0f}時間" if mins < 48 * 60 else f"約{mins/1440:.0f}日（休みの日も含む）"
    fig.text(0.5, 0.050, f"入ってから終わるまで {dur}\n1分遅れで入り、手数料0.5pipsを引いた数字", fontsize=13,
             ha="center", va="center", linespacing=1.4)
    if r.res == "target" and r.pips <= 0:
        fig.text(0.5, 0.093, "利確には届いたが、近すぎて手数料などで負け", fontsize=15, ha="center", va="center", color=RED)
    footer(fig)
    fig.savefig(OUT / f"card_{n:02d}_after.png", dpi=DPI)
    plt.close(fig)
    return dict(info, bars_after=bars, hours=round(mins / 60, 1))


def sheet(paths, out):
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = ims[0].size
    g = 30
    can = Image.new("RGB", (3 * w + 2 * g, 2 * h + g), "#dddddd")
    for i, im in enumerate(ims):
        can.paste(im, ((i % 3) * (w + g), (i // 3) * (h + g)))
    can.save(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = Pics()
    pick = P.draw()
    print("pool", len(P.t), "buys", int((P.t.s > 0).sum()), "sells", int((P.t.s < 0).sum()), "data max", P.D.m.t.max())
    for n, r in enumerate(pick.itertuples(), 1):
        info = card(P, r, n)
        print(n, pd.Timestamp(r.time) + pd.Timedelta("9h"), "buy" if r.s > 0 else "sell", r.htf,
              "stop %.1f target %.1f pips %.1f" % (r.stop_pips, r.target_pips, r.pips), r.res,
              "wave %.3f->%.3f" % (r.wstart, r.wtop), info)
    for kind, suf in (("cards", ""), ("after", "_after")):
        for a, b in ((1, 5), (6, 10)):
            sheet([OUT / f"card_{n:02d}{suf}.png" for n in range(a, b + 1)], OUT / f"{kind}_{a}-{b}.png")


if __name__ == "__main__":
    main()
