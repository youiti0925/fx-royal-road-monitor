"""実験。観測専用 / READY通知不可 / 売買未使用。D07 の3段目: 6場面の絵(上=新しい読み、下=前のアプリ)。python -B d07_draw.py 作業フォルダ"""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
sys.path.insert(1, "/home/user/youiti0925/test_rr")
import numpy as np                                           # noqa: E402
import matplotlib                                            # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                              # noqa: E402
from matplotlib import font_manager                          # noqa: E402
import d07_old as o                                          # noqa: E402

plt.rcParams["font.family"] = next(n for n in ("Noto Sans CJK JP", "IPAexGothic", "IPAGothic", "WenQuanYi Zen Hei")
                                   if any(f.name == n for f in font_manager.fontManager.ttflist))
OUT = HERE.parents[1] / "docs/research/v7_guard"
UP, DN, SAME, ONLY, PUR, BRN = "#1b8a5a", "#c62828", "#1565c0", "#e65100", "#7b1fa2", "#6d4c41"


def candles(ax, S, a, n):
    op, h, l, c = (S[k][a:n] for k in "ohlc"); x = np.arange(a, n)
    col = np.where(c >= op, UP, DN)
    ax.vlines(x, l, h, colors=col, lw=.8, alpha=.75)
    ax.vlines(x, np.minimum(op, c), np.maximum(op, c) + 1e-3, colors=col, lw=max(1.0, min(7, 330 / (n - a))), alpha=.75)
    pad = .14 * (h.max() - l.min()); ax.set_ylim(l.min() - pad, h.max() + pad); ax.set_xlim(a - 1.5, n + .5)
    t = list(range(a, n, max(1, (n - a) // 5)))
    ax.set_xticks(t); ax.set_xticklabels([o.jst(S["end"][i]) for i in t], fontsize=9); ax.tick_params(axis="y", labelsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")


def points(ax, S, pts, only):
    """pts = [(足, 山/谷, developing?)]。折れ線でつなぎ、両方にある点=青の丸、片方だけ=橙の菱形、確定前=橙の四角。"""
    xy = [(q, S["h"][q] if k == "H" else S["l"][q]) for q, k, _ in pts]
    if xy: ax.plot(*zip(*xy), color="#555", lw=.8, alpha=.6)
    for (q, k, dev), (x, y) in zip(pts, xy):
        alone = (q, k) in only
        ax.plot(x, y, "s" if dev else "D" if alone else "o", ms=10 if alone else 9, mfc="none", mec=ONLY if alone else SAME, mew=2)


def draw(bid, B, cmp_):
    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=90, gridspec_kw=dict(width_ratios=[1.5, 1]))
    for col, tf in enumerate((B["stf"], "H1")):
        S, R = B["tf"][tf], cmp_[bid, tf]; n = len(S["c"])
        a = max(0, min(R["first"] - 3, n - 24))
        new = sorted((q, k, False) for q, k in S["new"] if q >= R["first"])
        old = [(q, k, src == "developing") for q, k, src in R["piv"]]
        ax = axes[0, col]; candles(ax, S, a, n); points(ax, S, new, set(R["new_only"]))
        notes = []
        P = S["pattern"]
        if P and P["name"] != "なし":
            for key in ("U", "Dn"):
                i, v, j, s, _ = P[key]; i, j = i - S["off"], j - S["off"]
                x = np.arange(max(a, i), n)
                ax.plot(x, v + s * (x - i), color=PUR, lw=1.4, ls="-")
            notes.append("紫=型の2本の線")
        if S["neck"]:
            for key in ("tops", "bottoms"):
                N = S["neck"][key]
                if N["name"] != "なし":
                    x0 = max(a, int(np.searchsorted(S["end"], np.datetime64(N["a_t"].replace(" ", "T")))))
                    ax.plot([x0, n - 1], [N["neck_px"]] * 2, color=BRN, lw=1.2, ls="--")
                    notes.append(f"茶の点線={N['name']}の首")
        ax.set_title(f"新しい読み {o.TFJ[tf]}(左右{S['wing']}本) 型: {o.new_names(S) if P else 'この足では出さない'}", fontsize=11)
        if notes: ax.text(.01, .01, "、".join(dict.fromkeys(notes)), transform=ax.transAxes, fontsize=9, color="#333", bbox=dict(fc="white", ec="none", alpha=.8))
        ax = axes[1, col]; candles(ax, S, a, n); points(ax, S, old, set(R["old_only"]))
        if R["win"] > a: ax.axvline(R["win"] - .5, color="#888", ls=":", lw=1)
        ax.set_title(f"前のアプリ {o.TFJ[tf]}({R['scale']}段) 型: {o.old_name(R['best']).replace('、' + R['scale'] + '段', '')}", fontsize=11)
        for row, (cnt, label) in enumerate(((len(R["new_only"]), "新しい読みだけ"), (len(R["old_only"]), "前のアプリだけ"))):
            axes[row, col].text(.01, .985, f"同じ点 {len(R['same'])} / {label} {cnt}", transform=axes[row, col].transAxes, va="top", fontsize=10, bbox=dict(fc="white", ec="#999", alpha=.85))
    fig.suptitle(f"実験。観測専用 / READY通知不可 / 売買未使用\n{bid}(131の{B['side']}の場面)  日本時間 {o.jst(B['T'])} までの足。上=新しい読み、下=前のアプリ。どちらが正しいかは決めていない", fontsize=13)
    fig.text(.5, .008, "青い丸=両方にある山谷 / 橙の菱形=片方だけ / 四角=前のアプリの「確定前の今の端」(橙は片方だけ、青は両方) / 灰色の線=点を順につないだだけ", ha="center", fontsize=11)
    fig.tight_layout(rect=(0, .025, 1, .94))
    p = OUT / f"{bid}.png"; fig.savefig(p); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    print(p, p.stat().st_size)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    D = pickle.loads((work / "d07_new.pkl").read_bytes()); C = pickle.loads((work / "d07_cmp.pkl").read_bytes())
    for bid in "B001 B003 B007 B009 B011 B012".split(): draw(bid, D[bid], C)
