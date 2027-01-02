"""実験。観測専用 / READY通知不可 / 売買未使用。手順DR の絵 4 枚(主の行から K39 ○2・×2。種 20270105)。入る時刻まで。
丸=今の型の点、四角=骨格の点、×=骨格に無い型の点。 python -B step_dr_pics.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("drc", HERE / "code/step_dr_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np, pd, ROOT, TAB = C.np, C.pd, C.ROOT, C.TAB
OUT = ROOT / "docs/research/v7_scenes/step_dr"


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    g = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(g); g.loader.exec_module(gate)
    X = pd.read_csv(TAB / "step_dr_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
    M = X[X["数える組"] == "主"]; rng = np.random.RandomState(20270105)
    ids = [i for v in (C.OK, C.NG) for i in M.id[M.K39 == v].iloc[rng.permutation(int((M.K39 == v).sum()))[:2]]]
    d, d2 = C.DN.load(); R = {r["id"]: r for r in C.rows()}; OUT.mkdir(parents=True, exist_ok=True)
    for i in ids:
        r = R[i]; o = C.one(d, d2, r); tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); n = d.n_at(tf, T)
        pts, name = C.pattern_points(d2 if tf == "H1" else d, r)
        zz, atr = C.skeleton(d, tf, n, min(p[0] for p in pts))
        hit = [p.split(":")[-1] == "1" for p in o["K39_points"].split(" ")]
        a = max(0, min(p[0] for p in pts) - 20)
        s = 1 if r["向き"] == "買い" else -1; px, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        fig = plt.figure(figsize=(14, 8), dpi=85); ax = fig.add_axes([.06, .07, .90, .80])
        op, hi, lo, cl = (v[a:n] for v in d.arr[tf])
        for j, (oo, h, l, c) in enumerate(zip(op, hi, lo, cl)):
            col = "#e0524a" if c >= oo else "#3b6fd1"
            ax.plot([j, j], [l, h], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, c)), .64, max(abs(c - oo), .002), color=col))
        z = [(j - a, p) for j, p, _ in zz if a <= j < n]
        ax.plot([q[0] for q in z], [q[1] for q in z], color="#555", lw=.8, marker="s", mfc="none", ms=10, label="四角=前のアプリの骨格(0.8ATR)")
        ax.plot([j - a for j, _, _ in pts], [p for _, p, _ in pts], ls="none", marker="o", color="#7b2fbf", ms=6, label=f"丸=今の型({name})の点")
        miss = [(j - a, p) for (j, p, _), h in zip(pts, hit) if not h]
        if miss: ax.plot([q[0] for q in miss], [q[1] for q in miss], ls="none", marker="x", color="black", ms=13, mew=2.2, label="×=骨格に無い点")
        ax.legend(fontsize=10, loc="upper left")
        for v, label, col in ((px, gate.entry_label(s, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            ax.axhline(v, color=col, lw=1, ls="--"); ax.text(len(op) + .5, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=10)
        ax.set_xlim(-1, len(op) + 16)
        ticks = sorted({int(j) for j in np.linspace(0, len(op) - 1, 7)})
        ax.set_xticks(ticks); ax.set_xticklabels([str(d.end[tf][a + j])[5:16].replace("T", " ") for j in ticks], fontsize=9)
        fig.text(.01, .965, f"DR_K39 {i} 実験・観測専用・入ってよいではない  {r['向き']}  入る時刻 {str(T)[:16]}UTC  {tf}(閉じた足。入った後は描かない)", fontsize=13)
        fig.text(.01, .925, gate.headline(s, px, sl, tp), fontsize=11)
        fig.text(.01, .89, f"K39={o['K39']}  骨格にもある点 {o['K39_zz_match']}  型={name}  1つ上の足 {o['K39_big_name']}({o['K39_big_side']})  RSIのずれ {o['K39_rsi_div']} / MACDの弱まり {o['K39_macd_weak']}", fontsize=11)
        path = OUT / f"DR_K39_{i}.png"; fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", o["K39"], r["src"])


if __name__ == "__main__":
    main()
