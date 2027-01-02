"""実験。観測専用 / READY通知不可 / 売買未使用。手順DN の絵(入る時刻まで。入った後は描かない)。
K25: 間・同じ向き・逆を1枚ずつ。K09_mid: ×・○を1枚ずつ。主の行から種 20270104 で選ぶ。 python -B step_dn_pics.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dncols", HERE / "code/step_dn_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np, pd, read, v6h, ROOT, TAB = C.np, C.pd, C.read, C.v6h, C.ROOT, C.TAB
OUT = ROOT / "docs/research/v7_scenes/step_dn"
SEED = 20270104


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    g = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(g); g.loader.exec_module(gate)
    X = pd.read_csv(TAB / "step_dn_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
    R = C.rows().set_index("id"); d, d2, B = C.prepare(); rng = np.random.RandomState(SEED)
    M = X[X["数える組"] == "主"]
    pick = lambda z: z.id.iat[rng.randint(len(z))]
    plan = [("K25", pick(M[M.K25_line_state == s])) for s in ("間", "同じ向きへ抜けた", "逆へ抜けた") if (M.K25_line_state == s).any()]
    plan += [("K09", pick(M[M.K09_mid == v])) for v in (C.NG, C.OK)]
    OUT.mkdir(parents=True, exist_ok=True)
    for kind, i in plan:
        r = R.loc[i]; o = X[X.id == i].iloc[0]; s = 1 if r["向き"] == "買い" else -1
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); px, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        fig = plt.figure(figsize=(14, 8), dpi=85); ax = fig.add_axes([.06, .07, .90, .80])
        if kind == "K25":
            tf = o.K25_line_from; x = d2 if tf == "H1" else d; q = read.pattern(x, T, tf); n = x.n_at(tf, T)
            a = max(0, min(q["U"][0], q["Dn"][0]) - 20)
            note = f"K25_line={o.K25_line}({o.K25_line_state}) {tf} の {q['name']}  2本の今の値段 上 {float(v6h.at(q['U'], n)):.3f} / 下 {float(v6h.at(q['Dn'], n)):.3f}"
        else:
            tf = "H1"; n = d.n_at(tf, T); a = max(0, n - 150)
            note = f"K09_mid={o.K09_mid}  届いた物: {o.K09_mid_got[:70] or '無し'}"
        op, hi, lo, cl = (v[a:n] for v in d.arr[tf])
        for j, (oo, h, l, c) in enumerate(zip(op, hi, lo, cl)):
            col = "#e0524a" if c >= oo else "#3b6fd1"
            ax.plot([j, j], [l, h], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, c)), .64, max(abs(c - oo), .002), color=col))
        if kind == "K25":
            for ln, col in ((q["U"], "#7b2fbf"), (q["Dn"], "#ef8c00")):
                xs = np.arange(ln[0], n + 1); ax.plot(xs - a, v6h.at(ln, xs), color=col, lw=1.4)
        else:
            got = C.k09_mid(d, d2, B, T, s)
            for v in sorted({round(float(q["px"]), 3) for q in C.H1LEVELS(d, T, raw=True) if q["tf"] == "H1"}):
                if min(lo) - .1 <= v <= max(hi) + .1: ax.axhline(v, color="gray", lw=.7, ls=":")
            if got["K09_mid_zone"]:
                z0, z1 = (float(v) for v in got["K09_mid_zone"].split("〜")); ax.axhspan(z0, z1, color="#4fc3f7", alpha=.18, label="1時間足の戻りの帯(.382〜.618)")
                ax.legend(fontsize=9, loc="upper left")
            if got["K09_mid_extreme"] != "":
                ax.axhline(float(got["K09_mid_extreme"]), color="#00897b", lw=1, ls="-."); ax.text(0, float(got["K09_mid_extreme"]), "戻りの先", color="#00897b", fontsize=10, va="top")
        for v, label, col in ((px, gate.entry_label(s, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            ax.axhline(v, color=col, lw=1.1, ls="--"); ax.text(len(op) + .5, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=10)
        ax.plot([len(op)], [px], "ko", ms=5)
        ax.set_xlim(-1, len(op) + 14)
        ticks = sorted({int(j) for j in np.linspace(0, len(op) - 1, 7)})
        ax.set_xticks(ticks); ax.set_xticklabels([str(d.end[tf][a + j])[5:16].replace("T", " ") for j in ticks], fontsize=9)
        fig.text(.01, .965, f"DN_{kind} {i} 実験・観測専用・入ってよいではない  {r['向き']}  入る時刻 {str(T)[:16]}UTC  {tf}(閉じた足。入った後は描かない)", fontsize=13)
        fig.text(.01, .925, gate.headline(s, px, sl, tp), fontsize=11); fig.text(.01, .89, note, fontsize=11)
        path = OUT / f"DN_{kind}_{i}.png"; fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", o.K25_line_state if kind == "K25" else o.K09_mid)


if __name__ == "__main__":
    main()
