"""実験。観測専用 / READY通知不可 / 売買未使用。手順FA の絵(入る時刻まで)。勝ち負けは描かない。
python -B step_fa_pics.py 1|2|3|4"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fa"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("fa_main", HERE / "code/step_fa_cols.py"); PG = _load("pg", ROOT / "scripts/picture_gate.py"); G = A.BD.G
S, read, np, pd = A.S, A.read, A.np, A.pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "ipag" in f.lower() or "NotoSansCJK" in f: fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
JA = dict(M5="5分足", M15="15分足", H4="4時間足")
JST = np.timedelta64(9, "h")


def jst(t):
    return str(np.datetime64(t, "ns") + JST)[:16].replace("T", " ")


def panel(ax, d, tf, T, start, title, lines, band=None, marks=()):
    """start=左端の足の番号。入る時刻までの足だけ。"""
    o, h, l, c, e = G.bars(d, tf, T)
    assert e[-1] <= T and T - e[-1] < np.timedelta64(3, "D"), (e[-1], T)
    a = max(0, start); x = np.arange(len(c) - a)
    for k in x:
        j = a + k; col = "#d62728" if c[j] >= o[j] else "#1f77b4"
        ax.vlines(k, l[j], h[j], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .002), color=col))
    if band: ax.axhspan(*band, color="#f0a500", alpha=.25, zorder=0)
    for px, word, col, ls in lines: ax.axhline(px, color=col, ls=ls, lw=1.1, label=f"{word} {px:.3f}")
    for t, px, word, col in marks:
        j = int(np.searchsorted(e, np.datetime64(t, "ns"), "left"))
        if a <= j < len(c): ax.plot(j - a, px, "o", ms=9, mfc="none", mec=col, mew=2, label=f"{word}({jst(e[j])[5:]})")
        else: ax.plot([], [], "o", mfc="none", mec=col, label=f"{word}(絵より左 {jst(t)})")
    w = len(x); step = max(1, w // 6); ax.set_xticks(range(0, w, step)); ax.set_xticklabels([jst(e[a + i])[5:] for i in range(0, w, step)], fontsize=8)
    ax.set_xlim(-1, w + 1); ax.set_title(title, loc="left", fontsize=10)
    ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1), fontsize=8, frameon=False)


def n_of(e_arr, t):
    return int(np.searchsorted(e_arr, np.datetime64(t, "ns"), "left"))


def picks(t):
    rng = np.random.RandomState(300)
    m = t[(t.group == "主") & (t["形"] == "e2")]
    dist = pd.to_numeric(m["K31_帯からの距離pips"], errors="coerce")
    ch = lambda ids, k=3: sorted(rng.choice(sorted(ids), k, replace=False))
    p1 = ch(m[(m.K31_old == "○") & (m.K31_new == "×")].id)
    p2 = ch(m[(m.K31_old == "○") & (m.K31_new == "○")].id)
    p3 = ch(m[m["K14_K13違い"] == "○"].id)
    far = "X4533 X1539 R1385 R1593 X4249 X6208 R0172".split()
    p4 = ["R0743"] + ch(far, 2)
    return [p1, p2, p3, p4], dist


if __name__ == "__main__":
    n = int(sys.argv[1]); t = A.rd("step_fa_cols.csv.gz"); M = A.rd("step_dw6_main.csv.gz").set_index("id"); P, _ = picks(t); t = t.set_index("id")
    ids = P[n - 1]; m1, c = S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c)
    head = ["K31:主の○が×になる 3 場面", "K31:○のままの 3 場面", "K14=○ なのに場面の足の形が崩れた(入る向きと同じ流れ)3 場面", "K14 の値段が入る値段から 150 pips より遠い 3 場面"][n - 1]
    two = n <= 2
    fig, axs = plt.subplots(3, 2 if two else 1, figsize=(20, 15.5), gridspec_kw=dict(width_ratios=[1, 1]) if two else None, squeeze=False)
    fig.suptitle(f"手順FA {head}(id順に乱数300で選んだ。足は入る時刻まで。時刻は日本時間)。勝ち負けは描いていない", fontsize=13, x=.01, ha="left")
    for k, i in enumerate(ids):
        r = t.loc[i]; q = M.loc[i]; T = np.datetime64(q["入る時刻_utc"], "ns"); E = float(q["入る値段"]); sg = 1 if q["向き"] == "買い" else -1
        gate = PG.headline(sg, E, float(q["損切り"]), float(q["利確"]))
        date = jst(T)[:10]
        base = f"{i} {q['向き']} 入る {jst(T)} {E:.3f}  {gate}"
        ent = (E, "入る値段", "black", "-")
        if two:
            band = (float(r["K31_帯下"]), float(r["K31_帯上"])) if r["K31_帯下"] != "" else None
            tag = f"K31 前={r.K31_old} → 新={r.K31_new}  帯から {r['K31_帯からの距離pips']}pips"
            _o, _h, _l, _c, e4 = G.bars(d, "H4", T)
            panel(axs[k][0], d, "H4", T, n_of(e4, r["K31_波の始点t"]) - 8, f"{base}\n{date} まで 4時間足の波  {tag}", [ent], band,
                  [(r["K31_波の始点t"], float(r["K31_波の始点"]), "波の始点", "#1033cc"), (r["K31_波の終点t"], float(r["K31_波の終点"]), "波の終点", "#7b1fa2")])
            _o, _h, _l, _c, e15 = G.bars(d, "M15", T)
            why = r.K31_why if len(r.K31_why) < 60 else r.K31_why[:60] + "…"
            panel(axs[k][1], d, "M15", T, len(e15) - 70, f"{date} まで 15分足の直近70本(橙=帯 {r['K31_帯下']}〜{r['K31_帯上']})\n理由: {why}", [ent], band)
        else:
            tf = r.tf; _o, _h, _l, _c, e = G.bars(d, tf, T)
            lines = [ent, (float(r["K14_値段"]), "K14の" + ("押し安値" if sg > 0 else "戻り高値"), "#2ca02c", "--")]
            marks = [(r["K14_山谷の足"], float(r["K14_値段"]), "K14の山谷", "#2ca02c")]
            if r["K13_崩れ値段"] != "":
                lines.append((float(r["K13_崩れ値段"]), "形が崩れた時に割った山谷", "#9467bd", ":"))
                marks.append((r["K13_崩れ足"], float(r["K13_崩れ値段"]), "最初に終値で割った足", "#9467bd"))
            if r["K14_一番新しい山谷"] != "":
                marks.append((r["K14_一番新しい山谷の足"], float(r["K14_一番新しい山谷"]), "その後の一番新しい山谷", "#ff7f0e"))
            start = min(len(e) - 110, n_of(e, r["K14_山谷の足"]) - 15)
            panel(axs[k][0], d, tf, T, start, f"{base}\n{date} まで {JA[tf]}  K14={r.K14_old}  K14の値段は入る値段から {r['K14_入る値段との差pips']}pips、その後の山谷 {r['K14_後の山谷の数']} 個"
                  + (f"  {JA[tf]}の形は崩れた({r['K13_崩れ向き']}の流れ)" if r["K13_崩れ向き"] != "" else ""), lines, None, marks)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"FA_{n}.png"; assert not p.exists(), p
    fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(p, dpi=85); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(96).save(p)
    print(p.name, ids, p.stat().st_size)
