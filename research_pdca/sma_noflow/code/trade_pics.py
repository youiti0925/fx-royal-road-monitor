"""python -B trade_pics.py : 8 removed + 8 kept trades of "old", drawn by lottery (seed 1111). 「実験」."""
from split import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from matplotlib.colors import ListedColormap
from PIL import Image

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round111"
RED, BLUE = "#d8363f", "#1f6fd0"
d = T["old"]
removed = d[d.N1 | d.N2 | d.N3].reset_index(drop=True); kept = d[~(d.N1 | d.N2 | d.N3)].reset_index(drop=True)
rng = np.random.default_rng(1111)


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def draw(t, name, group, num):
    i, s = int(t.i), int(t.s); x = W.S[1]
    ex = int(np.searchsorted(W.start, W.D.t[int(t.k)], side="right")) - 1
    a = max(0, i - 70); b = min(W.n, max(i + 20, ex + 8), i + 110)
    n = b - a; xs = np.arange(n)
    px = s * t.px; tp = s * (t.px + t.width * PIP); stop = s * (t.px - t.width * PIP)
    fig = plt.figure(figsize=(24, 14), dpi=100)
    gs = fig.add_gridspec(4, 1, height_ratios=[14, .8, .8, .8], left=.085, right=.87, top=.83, bottom=.085, hspace=.08)
    ax = fig.add_subplot(gs[0])
    for k, j in enumerate(range(a, b)):
        o, h, l, c = (x[q][j] for q in "ohlc")
        ax.plot([k, k], [l, h], color="#555", lw=1.3)
        ax.add_patch(Rectangle((k - .32, min(o, c)), .64, max(abs(c - o), .004), fc="white" if c >= o else "#555", ec="#555", zorder=2))
    ax.plot(xs, x["s75"][a:b], color=RED, lw=3); ax.plot(xs, x["s20"][a:b], color=BLUE, lw=3)
    at = i - a + .5
    ax.axvline(at, color="#007a30", lw=2.5, ls="--")
    for price, col, lab in ((px, "#b07d00", "入る"), (stop, "#c00000", "損切り"), (tp, "#007a30", "利確")):
        ax.hlines(price, at, n + .5, color=col, lw=3)
        ax.text(1.008, price, f"{lab} {price:.3f}", transform=ax.get_yaxis_transform(), color=col, fontsize=27, va="center")
    if ex < b:
        ep = px + s * (t.pips + 0.5) * PIP
        ax.plot(ex - a, ep, "o", ms=22, mfc="none", mec="black", mew=4, zorder=6)
    ax.set_xlim(-1, n + .5); ax.margins(y=.08); ax.tick_params(labelsize=22); ax.set_xticks([])
    for r, (key, lab, col) in enumerate((("N1", "N1 E2の箱", "#d08a00"), ("N2", "N2 E3の箱", "#1a7f37"), ("N3", "N3 9枚目STOP", "#2b5fd9"))):
        bb = fig.add_subplot(gs[1 + r])
        bb.imshow(S.h1[key][a:b].astype(float)[None, :], aspect="auto", cmap=ListedColormap(["#ffffff", col]), vmin=0, vmax=1,
                  interpolation="nearest", extent=(-.5, n - .5, 0, 1))
        bb.axvline(at, color="#007a30", lw=2.5, ls="--")
        bb.set_yticks([.5], [lab], fontsize=22); bb.set_xlim(-1, n + .5)
        if r < 2: bb.set_xticks([])
        else:
            tk = np.arange(0, n, max(1, n // 7))
            bb.set_xticks(tk, [f"{jst(W.start[a+k]):%m/%d %H時}" for k in tk], fontsize=21)
    why = "・".join(k for k in ("N1", "N2", "N3") if getattr(t, k))
    res = "勝ち" if t.pips > 0 else "負け"
    how = dict(stop="損切りにかかった", target="利確に届いた", end="期間の終わりで決済")[t.how]
    fig.text(.5, .985, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.015, .935, f"{group}{num}  {jst(W.end[i]):%Y/%m/%d %H時}  {'買い' if s > 0 else '売り'}  →  {res} {t.pips:+.0f}pips({t.pips*100:+,.0f}円)  {how}  (実験)",
             fontsize=34, va="top")
    fig.text(.015, .89, (f"入る時点で「流れがない」と出ていた読み方: {why} → この読み方なら入らない" if why else "入る時点で、3つの読み方はどれも「流れがない」と出ていない → 入る"), fontsize=27, va="top")
    fig.text(.015, .022, "赤=75本の平均線 青=20本の平均線 緑の縦点線=入った時(右側はその後) 黒丸=決済 下の帯に色=流れがない 1時間足ドル円・日本時間", fontsize=23)
    fig.savefig(OUT / name, dpi=100); plt.close(fig)


from detect import ROOT
PIP = 0.01
BANNER = "観測専用 / READY通知不可 / 売買未使用"
log = []
for pool, tag, jp in ((removed, "removed", "除く場面"), (kept, "kept", "残す場面")):
    pick = sorted(rng.choice(len(pool), min(8, len(pool)), replace=False))
    sheet = Image.new("RGB", (2400, 2800), "white")
    for num, j in enumerate(pick, 1):
        t = pool.iloc[j]; name = f"trade_{tag}_{num}.png"
        draw(t, name, jp, num)
        sheet.paste(Image.open(OUT / name).convert("RGB").resize((1200, 700), Image.LANCZOS), (((num - 1) % 2) * 1200, ((num - 1) // 2) * 700))
        log.append(dict(pic=name, signal_close_jst=jst(W.end[int(t.i)]), side=int(t.s), pips=round(float(t.pips), 1), N1=t.N1, N2=t.N2, N3=t.N3))
    sheet.save(OUT / f"sheet_{tag}.png")
    print(tag, "pool", len(pool))
pd.DataFrame(log).to_csv(HERE / "tables/picture_trades.csv", index=False)
