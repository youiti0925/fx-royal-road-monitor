"""python -B pics.py : recognition pictures and recognition numbers. 「実験」. No trade outcomes."""
from noflow import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from matplotlib.colors import ListedColormap

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round111"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
WHY = dict(close_above="終値が上へ抜けた", close_below="終値が下へ抜けた", open="まだ続いている", short="短い", low="低すぎ",
           tall="高くなりすぎ", cross="横切りが足りない", imbalance="上下に偏った", drift="傾いた", edge="端に触れていない", leg="一方向が長すぎ")
S = State(); B = S.B["H4"]; C = S.C; n = len(B["c"])


def candles(ax, a, z):
    i = np.arange(a, z); o, h, l, c = (B[k][a:z] for k in "ohlc"); up = c >= o
    ax.vlines(i, l, h, color="#555", lw=1)
    ax.bar(i[up], np.maximum(c - o, .003)[up], .7, o[up], color="white", edgecolor="#555", lw=.8, zorder=2)
    ax.bar(i[~up], (o - c)[~up], .7, c[~up], color="#555", edgecolor="#555", lw=.8, zorder=2)
    ax.set_xlim(a - 1, z); ax.margins(y=.08); ax.tick_params(labelsize=17)


def ticks(ax, a, z, k):
    s = list(range(a, z, max(1, (z - a) // k)))
    ax.set_xticks(s, [f"{C[i].year % 100}/{C[i].month}/{C[i].day}" for i in s])


def head(fig, h, lines):
    fig.text(.5, 1 - .1 / h, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    for k, s in enumerate(lines):
        fig.text(.015, 1 - (.75 + .45 * k) / h, s, va="top", fontsize=23 if k else 30)


# the 12 stretches range_fix3 listed as missed by E2 (bar indices as in range_fix3/code/verdicts.py)
MS = pd.read_csv(ROOT / "research_pdca/range_fix3/tables/missed_stretches.csv")
MISS = []
for r in MS.itertuples():
    d0, d1 = r.stretch.split("..")
    a = int(C.searchsorted(pd.Timestamp(d0))); z = int(C.searchsorted(pd.Timestamp(d1) + pd.Timedelta("1D"))) - 1
    assert z - a + 1 == r.bars
    MISS.append((r.stretch, a, z))


def numbers():
    W = S.W; y = W.year > 0
    y4 = (B["end"] > np.datetime64("2022-02-11")) & (B["end"] <= np.datetime64("2024-02-01"))
    rows = [dict(state=k, frame="H4" if k != "N3" else "H1",
                 share_pct=round(100 * float(S.h4[k][y4].mean() if k != "N3" else S.h1[k][y].mean()), 1),
                 share_of_H1_decision_bars_pct=round(100 * float(S.h1[k][y].mean()), 1),
                 boxes=len(S.BX.get(k, [])) or "") for k in ("N1", "N2", "N3")]
    rows += [dict(state="N3 flat part", frame="H1", share_pct=round(100 * float(S.flat[y].mean()), 1)),
             dict(state="N3 tangled part", frame="H1", share_pct=round(100 * float(S.tangled[y].mean()), 1))]
    pd.DataFrame(rows).to_csv(HERE / "tables/share_on.csv", index=False); print(pd.DataFrame(rows).to_string(index=False))
    out = []
    for name, a, z in MISS:
        r = dict(stretch=name, bars=z - a + 1)
        for k in ("N1", "N2", "N3"):
            on = S.h4[k][a:z+1]; cov = float(on.mean())
            first = int(np.argmax(on)) if on.any() else None
            r[f"{k}_covered_pct"] = round(100 * cov)
            r[f"{k}_first_on_bar"] = "" if first is None else first + 1
            r[f"{k}_first_on_at_pct"] = "" if first is None else round(100 * first / (z - a + 1))
        out.append(r)
    g = pd.DataFrame(out); g.to_csv(HERE / "tables/missed_coverage.csv", index=False); print(g.to_string(index=False))
    for k in ("N1", "N2", "N3"):
        print(k, "covers >=50% of", int((g[f"{k}_covered_pct"] >= 50).sum()), "of 12")
    bx = []
    for j, x in enumerate(S.BX["N2"], 1):
        a, z = span(x, n)
        bx.append(dict(box=j, start=C[a], known=C[x["start"]], bars=z - a + 1, late_pct=round(100 * late(x, n)),
                       bars_after_known=z - x["start"], ended_by=x["why"], height_atr_at_known=round(x["at_known"]["atr"], 2),
                       upper_at_known=round(x["at_known"]["upper"], 2), top=round(x["top"], 3), bot=round(x["bot"], 3)))
    g = pd.DataFrame(bx); g.to_csv(HERE / "tables/e3_boxes.csv", index=False)
    print("E3 boxes", len(g), "median late", g.late_pct.median(), "median bars after known", g.bars_after_known.median())


def panel(ax, j, x):
    a, z = span(x, n); lo, hi = max(0, a - 40), min(n, z + 26)
    candles(ax, lo, hi)
    ax.add_patch(Rectangle((a - .5, x["bot"]), z - a + 1, x["top"] - x["bot"], fc="#d08a00", alpha=.22, ec="none", zorder=1))
    mid = (x["top"] + x["bot"]) / 2
    ax.hlines([x["top"], x["bot"]], a - .5, z + .5, color="#222", lw=2.5, zorder=3)
    ax.hlines(mid, a - .5, z + .5, color="#222", lw=2, ls=":", zorder=3)
    ax.axvline(x["start"], color="#007a30", lw=3, ls="--")
    end = "まだ続いている" if x["end"] is None else f"{C[x['end']]:%y/%m/%d}に終了({'・'.join(WHY[k] for k in x['why'].split())})"
    m = x["at_known"]
    ax.set_title(f"箱{j}  {C[a]:%y/%m/%d}から {end}\n全部で{z-a+1}本  分かった時には{late(x, n)*100:.0f}%経過  その後{z-x['start']}本\n"
                 f"分かった時: 高さ{m['atr']:.1f}ATR  横切る{m['cross']}回  ずれ{m['drift']:+.2f}  上半分{m['upper']*100:.0f}%", loc="left", fontsize=19)
    ticks(ax, lo, hi, 5)


def sheets():
    bx = S.BX["N2"]; parts = (len(bx) + 5) // 6
    for p in range(parts):
        fig, axs = plt.subplots(3, 2, figsize=(24, 20))
        fig.subplots_adjust(left=.035, right=.99, top=1 - 3.4 / 20, bottom=.025, hspace=.42, wspace=.09)
        head(fig, 20, [f"E3 の箱すべて 4時間足 ({p+1}/{parts})  (実験)", "橙=箱  実線=天井と床(分かった時に固定)  点線=真ん中  緑の縦点線=システムが分かった時",
                       "緑の線より左の橙は、後から塗った部分(その時は箱と分かっていない)。日本時間。"])
        for k, ax in enumerate(axs.flat):
            j = p * 6 + k
            if j < len(bx): panel(ax, j + 1, bx[j])
            else: ax.axis("off")
        fig.savefig(OUT / f"e3_h4_{p+1:02d}.png", dpi=100); plt.close(fig)


def strips():
    edges = np.linspace(0, n, 11).astype(int); pieces = list(zip(edges[:-1], edges[1:]))
    BANDS = [("N1", "N1 E2の箱", "#d08a00"), ("N2", "N2 E3の箱", "#1a7f37"), ("N3", "N3 9枚目STOP", "#2b5fd9")]
    for p in (0, 1):
        h = 3.6 + 5.8 * 5
        fig = plt.figure(figsize=(24, h))
        gs = fig.add_gridspec(5, 1, left=.095, right=.99, top=1 - 3.4 / h, bottom=.35 / h, hspace=.22)
        head(fig, h, [f"4時間足の2年分と「今は流れがない」3つの読み方 ({p+1}/2)  (実験)", "下の帯に色がある時 = その時点で「流れがない」と分かっている(未来の足は使わない)。橙の箱=E2。",
                      "N1=E2の箱が分かっている  N2=E3の箱(下のE3一覧)  N3=1時間足で75SMAが横ばい、または20と75が絡んでいる",
                      "赤い点線の枠=前回E2が取りこぼした横ばい12個(目で選んだ物。番号 見1~見12)。"])
        for k in range(5):
            a, z = pieces[p * 5 + k]
            sub = gs[k].subgridspec(4, 1, height_ratios=[10, .9, .9, .9], hspace=.06)
            ax = fig.add_subplot(sub[0]); candles(ax, a, z)
            for x in S.BX["N1"]:
                s, e = span(x, n)
                if e < a or s >= z: continue
                ax.add_patch(Rectangle((s - .5, x["bot"]), e - s + 1, x["top"] - x["bot"], fc="#d08a00", alpha=.25, zorder=1))
            for m, (name, i0, i1) in enumerate(MISS, 1):
                if i1 < a or i0 >= z: continue
                s0, s1 = max(i0, a), min(i1, z - 1)
                lo, hi = B["l"][s0:s1+1].min(), B["h"][s0:s1+1].max()
                ax.add_patch(Rectangle((s0 - .5, lo), s1 - s0 + 1, hi - lo, fill=False, ec="#d00000", lw=3.5, ls="--", zorder=5))
                ax.text(s0, hi, f"見{m}", color="#d00000", fontsize=24, va="bottom", zorder=6)
            ax.set_title(f"{C[a]:%Y/%m/%d}~{C[z-1]:%Y/%m/%d}", loc="left", fontsize=22)
            ax.set_xlim(a - .5, z - .5); ax.set_xticks([])
            for r, (key, label, col) in enumerate(BANDS):
                bb = fig.add_subplot(sub[1 + r])
                bb.imshow(S.h4[key][a:z].astype(float)[None, :], aspect="auto", cmap=ListedColormap(["#ffffff", col]), vmin=0, vmax=1,
                          interpolation="nearest", extent=(a - .5, z - .5, 0, 1))
                bb.set_yticks([.5], [label], fontsize=20); bb.set_xlim(a - .5, z - .5)
                if r < 2: bb.set_xticks([])
                else: ticks(bb, a, z, 12); bb.set_xlim(a - .5, z - .5)
        fig.savefig(OUT / f"strip_h4_{p+1}.png", dpi=100); plt.close(fig)


if __name__ == "__main__":
    h4 = S.B["H4"]
    for k in (n // 3, n // 2, n * 4 // 5):          # cut test: no future data in E3
        cut = {key: val[:k] for key, val in h4.items()}
        assert [(x["left"], x["start"]) for x in recognise3(cut)] == [(x["left"], x["start"]) for x in S.BX["N2"] if x["start"] < k]
    numbers(); sheets(); strips()
