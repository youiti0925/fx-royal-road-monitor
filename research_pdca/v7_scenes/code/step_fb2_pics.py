"""手順FB2 の絵 1 枚(× に戻った主の3場面、乱数 seed=303)。入る時刻まで。勝ち負けは無い。 python -B step_fb2_pics.py"""
import importlib.util
import step_fb_common as C
import step_fb2 as F
np, pd, read = C.np, C.pd, C.read
ROOT = C.HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fb"


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    sp = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    Y = pd.read_csv(C.TAB / "step_fb2_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); Bx = F.base().set_index("id")
    back = sorted(i for i in Y.index if Bx.at[i, "組_合わせ"] == "主" and i not in F.NEW and Bx.at[i, "K33_m162"] == "○" and Y.at[i, "K33_fb2"] == "×")
    ids = [str(v) for v in np.random.RandomState(303).choice(back, 3, replace=False)]
    a = F.got("a"); d, _ = C.DN.load(); M = C.main_rows().set_index("id", drop=False)
    fig = plt.figure(figsize=(14, 14), dpi=80)
    for k, i in enumerate(ids):
        r = M.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
        p = a[i]; tf = p["tf"]; n = d.n_at(tf, T); up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"])
        first = min(int(up[0]), int(dn[0])); lo = max(0, min(first - 8, n - 60)); ax = fig.add_axes([.05, .685 - .32 * k, .84, .21])
        op, h, l, c = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n)
        assert ends[-1] <= T, (i, ends[-1], T)
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        for ln, col, is_up in ((up, "#7b2fbf", True), (dn, "#b26b00", False)):
            ax.plot(range(N), read.v6h.at(ln, xs), color=col, lw=1.2)
            for q in sorted({int(ln[0]), int(ln[2]), *(int(v) for v in ln[4])}):
                if lo <= q < n: ax.plot([q - lo], [d.arr[tf][1 if is_up else 2][q]], "o", mfc="none", mec=col, ms=9, mew=1.6)
        xc = next(m for m in range(lo, n + 1) if read.v6h.at(up, m) <= read.v6h.at(dn, m))
        ax.axvline(xc - lo, color="#555", lw=1, ls=":")
        i5 = F.ix(d, "M5", p["brk_t"]); b = d.n_at(tf, read.prev5(d, i5)); px = d.arr["M5"][3][i5]
        assert b >= xc
        if lo <= b <= n: ax.plot([b - lo], [px], "D", mfc="none", mec="black", ms=11, mew=1.8)
        ys = list(l) + list(h) + [E]; pad = .12 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for v, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= v <= y1: ax.axhline(v, color=col, lw=.9, ls="--"); ax.text(N + 2.5, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2.5, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        y = .685 - .32 * k
        fig.text(.01, y + .267, f"{i} {r['向き']}  K33 ○ → ×({F.AFTER})  型={p['pat']}({tf}足)  抜けた足 {p['brk_t']}", fontsize=11)
        fig.text(.01, y + .247, f"入る時刻 {str(T)[:10]} {str(T)[11:16]}UTC(その先は描かない)  紫=上の線 茶=下の線 丸=線の端と触れ  点線の縦=2本が交わった所  黒ひし形=数えていた抜け", fontsize=9)
        fig.text(.01, y + .227, gate.headline(s, E, sl, tp), fontsize=9)
    fig.text(.01, .985, "手順FB2 交わった後の抜け  実験・観測専用・入ってよいではない", fontsize=12)
    path = OUT / "FB2_K33_owari.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", ids, "候補", back)


if __name__ == "__main__":
    main()
