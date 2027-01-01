"""実験。観測専用。手順FA2 の絵(足は入る時刻まで。勝ち負けは描かない)。python -B step_fa2_pics.py k14|k25"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fa"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG  # noqa: E402


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("fa2_main", "step_fa2_cols.py"); P = _load("fa_pics", "step_fa_pics.py")
S, read, np, pd, plt, G, jst = F.S, F.read, F.np, F.pd, P.plt, P.G, P.jst
A = F.A


def candles(ax, o, h, l, c, e, a):
    for k, j in enumerate(range(a, len(c))):
        col = "#d62728" if c[j] >= o[j] else "#1f77b4"
        ax.vlines(k, l[j], h[j], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .002), color=col))
    w = len(c) - a; step = max(1, w // 6)
    ax.set_xticks(range(0, w, step)); ax.set_xticklabels([jst(e[a + i])[5:] for i in range(0, w, step)], fontsize=8)
    ax.set_xlim(-1, w + 1)


def mark(ax, e, h, a, t, word, col):
    j = int(np.searchsorted(e, np.datetime64(t, "ns"), "left")); off = .03 * (ax.get_ylim()[1] - ax.get_ylim()[0])
    if a <= j < len(e): ax.plot(j - a, h[j] + off, "v", ms=11, color=col, label=f"▼ {word} {jst(e[j])[5:]}")
    else: ax.plot([], [], "v", color=col, label=f"▼ {word} {jst(t)}(絵より左)")


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / name; assert not p.exists(), p
    fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(p, dpi=85); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(64).save(p)
    assert p.stat().st_size <= 300_000, p.stat().st_size
    print(p.name, p.stat().st_size)


if __name__ == "__main__":
    mode = sys.argv[1]; t = A.rd("step_fa2_cols.csv.gz").set_index("id"); M = A.rd("step_dw6_main.csv.gz").set_index("id")
    if mode == "k14":
        ids = [i for i in t.index if t.at[i, "K14_前の作り"] != t.at[i, "K14_main"]]
        m1, c = S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c)
    else:
        ids = "X0405 X5312 X5790 X5599".split()
        DNM = _load("fa2_dn", "step_dn_cols.py"); d, d2 = DNM.load(); DN = A.rd("step_dn_cols.csv.gz").set_index("id")
    fig, axs = plt.subplots(len(ids), 1, figsize=(18, 4.8 * len(ids) + .6), squeeze=False)
    title = "手順FA2 K14:両端の足の中を1分足の順番で見ると ○× が変わる行" if mode == "k14" else "手順FA2 K25:入る値段が狭まる2本の線の間か逆の外(K25_main=×)"
    fig.suptitle(title + "。足は入る時刻まで。時刻は日本時間。勝ち負けは描いていない", fontsize=13, x=.01, ha="left")
    for ax, i in zip(axs[:, 0], ids):
        r = t.loc[i]; q = M.loc[i]; T = np.datetime64(q["入る時刻_utc"], "ns"); E = float(q["入る値段"]); sg = 1 if q["向き"] == "買い" else -1
        stop, tp = float(q["損切り"]), float(q["利確"])
        head = f"{i} {q['向き']} {jst(T)[:10]} 入る {jst(T)[11:]} {E:.3f}  {PG.headline(sg, E, stop, tp)}"
        entry = PG.entry_label(sg, E, stop, tp)
        if mode == "k14":
            tf = r.K14_足; o, h, l, c, e = G.bars(d, tf, T); assert e[-1] <= T and T - e[-1] < np.timedelta64(3, "D")
            old = F.level(d, T, tf, sg, False); new = F.level(d, T, tf, sg, True)
            a = max(0, min(old[1], new[1], len(c) - 60) - 12); candles(ax, o, h, l, c, e, a)
            ax.axhline(E, color="black", lw=1, label=f"{entry} {E:.3f}")
            ax.axhline(float(r.K14_前の値段), color="#999999", ls="--", label=f"前の値段 {float(r.K14_前の値段):.3f}")
            ax.axhline(float(r.K14_main_値段), color="#2ca02c", ls="--", label=f"新しい値段 {float(r.K14_main_値段):.3f}")
            mark(ax, e, h, a, d.end[tf][new[1]], "足の中の値段を足した足", "#2ca02c")
            if old[2] is not None: mark(ax, e, h, a, d.end[tf][old[2]], "前の値段を終値で割った足", "#ff7f0e")
            if new[2] is not None: mark(ax, e, h, a, d.end[tf][new[2]], "新しい値段を割った足", "#9467bd")
            ax.set_title(f"{head}\n{jst(T)[:10]} まで {P.JA[tf]}  K14 前の作り={r['K14_前の作り']} → 新={r.K14_main}  抜けた幅 {r['K14_抜けた幅pips']}pips(マイナス=残り)", loc="left", fontsize=10)
        else:
            dn = DN.loc[i]; key = next(k for k in ("main", "upper") if dn[f"K25_{k}_state"] == dn.K25_line_state); tf = dn[f"K25_{key}_tf"]
            x = d2 if tf == "H1" else d; pat = read.pattern(x, T, tf); n = x.n_at(tf, T)
            o, h, l, c, e = G.bars(x, tf, T); assert e[-1] <= T and T - e[-1] < np.timedelta64(3, "D")
            U, D = pat["U"], pat["Dn"]; a = max(0, min(int(U[0]), int(D[0])) - 10); candles(ax, o, h, l, c, e, a)
            for ln, word, col, col_name in ((U, "上の線", "#7b1fa2", "upper"), (D, "下の線", "#e65100", "lower")):
                xs = np.arange(int(ln[0]), len(c) + 1); ys = float(ln[1]) + float(ln[3]) * (xs - int(ln[0]))
                v = float(ln[1]) + float(ln[3]) * (n - int(ln[0])); assert abs(v - float(dn[f"K25_{key}_{col_name}"])) < .002, (i, v)
                ax.plot(xs - a, ys, color=col, lw=1.3, label=f"{word}(入る時 {v:.3f})")
            w = len(c) - a
            for px, word, col, ls in ((E, entry, "black", "-"), (stop, "損切り", "#d62728", "--"), (tp, "利確", "#2ca02c", "--")):
                ax.axhline(px, color=col, ls=ls, lw=1, label=f"{word} {px:.3f}")
            ax.plot(w - .5, E, "o", color="black", ms=7)
            ax.set_title(f"{head}\n{jst(T)[:10]} まで {P.JA.get(tf, '1時間足')}  形={dn[f'K25_{key}_name']}  状態={dn.K25_line_state}  K25_fix={'○'} / K25_line=× → K25_main={r.K25_main}", loc="left", fontsize=10)
        ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1), fontsize=9, frameon=False)
    save(fig, "FA2_K14.png" if mode == "k14" else "FA2_K25.png")
