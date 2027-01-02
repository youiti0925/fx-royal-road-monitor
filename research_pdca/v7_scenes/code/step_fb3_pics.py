"""手順FB3 の絵 3 枚: K39 の骨組みを左右3本と2本で重ねる。主で K38 ○ の行から乱数 seed=304。入る時刻まで。勝ち負けは無い。 python -B step_fb3_pics.py"""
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
    X = F.base().set_index("id"); Y = pd.read_csv(C.TAB / "step_fb2_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    K = C.tab("step_dl2d_k38").set_index("id"); v = F.got("k39", F.WD); DR = C.load("fbdr", "step_dr_cols.py"); d, _ = C.DN.load(); M = C.main_rows().set_index("id", drop=False)
    main_ = [i for i in sorted(X.index) if X.at[i, "組_合わせ"] == "主" and i in v and "h2" in v[i] and K.K38.get(i, "") == "○" and X.at[i, "K39_fb"] == "×"]
    kind = lambda i: K.K38_kind[i]; name = lambda i: X.at[i, "K38_型の名前"]
    up = [i for i in main_ if Y.at[i, "K39_左右2本"] == "○"]; still = [i for i in main_ if Y.at[i, "K39_左右2本"] == "×"]
    rng = np.random.RandomState(304); pick = lambda q, k: [str(x) for x in rng.choice(q, k, replace=False)]
    neck = lambda q, names: [i for i in q if kind(i) == "首の型" and name(i) in names]; line = lambda q: [i for i in q if kind(i) in ("線の型", "三角の行")]
    plan = [("kubi", pick(neck(up, ["二つの山"]), 1) + pick(neck(up, ["二つの底"]), 1) + pick(neck(up, ["三尊", "逆三尊"]), 1)), ("sen", pick(line(up), 3)),
            ("mada", pick([i for i in still if kind(i) == "首の型"], 2) + pick(line(still), 1))]
    print("候補 首", len([i for i in up if kind(i) == "首の型"]), "線", len(line(up)), "2本でも×", len(still))
    OUT.mkdir(parents=True, exist_ok=True)
    for tag, ids in plan:
        fig = plt.figure(figsize=(14, 14), dpi=80)
        for k, i in enumerate(ids):
            r = M.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
            q = v[i]; tf, pts = q["tf"], q["pts"]; n = d.n_at(tf, T); first = min(p[0] for p in pts)
            a = max(0, min(first - 20, n - 50)); N = n - a; ax = fig.add_axes([.05, .685 - .32 * k, .84, .21])
            op, h, l, c = (x[a:n] for x in d.arr[tf]); ends = d.end[tf][a:n]
            assert ends[-1] <= T, (i, ends[-1], T)
            for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
                col = "#f0908a" if cc >= oo else "#8fb0ea"
                ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            miss = {}
            for w, style in ((3, dict(color="#777", lw=4, alpha=.5)), (2, dict(color="#0b3fd6", lw=1.3))):
                zz, atr = F.skel(DR, d, tf, n, first, w)
                got = [any(kd == kk and abs(p - j) <= 2 and abs(px - pp) <= .25 * atr + 1e-9 for j, pp, kk in zz) for p, px, kd in pts]
                assert sum(got) == q[f"h{w}"], (i, w)
                miss[w] = [not g for g in got]
                ax.plot([j - a for j, _p, _k in zz if j >= a], [p for j, p, _k in zz if j >= a], **style)
            for m, (p, px, kd) in enumerate(pts):
                ax.plot([p - a], [px], "o", mfc="none", mec="black", ms=10, mew=1.5)
                for w, col, dx in ((3, "#555", -9), (2, "#0b3fd6", 9)):
                    if miss[w][m]: ax.annotate("×", (p - a, px), xytext=(dx, 15 if kd == "H" else -15), textcoords="offset points", ha="center", va="center", fontsize=17, fontweight="bold", color=col)
            ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for val, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= val <= y1: ax.axhline(val, color=col, lw=.7, ls=":"); ax.text(N + 2, val, f"{label} {val:.3f}", color=col, va="bottom", fontsize=8)
                else: ax.text(N + 2, y1 if val > y1 else y0, f"{label} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
            ticks = sorted({int(x) for x in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[x])[5:16].replace("T", " ") for x in ticks], fontsize=8)
            y = .685 - .32 * k
            fig.text(.01, y + .267, f"{i} {r['向き']}  {kind(i)}:{name(i)}({tf}足)  合った点 左右3本 {q['h3']}/{q['n']} → 2本 {q['h2']}/{q['n']}(4分の3以上で○)  K39 × → {Y.at[i, 'K39_左右2本']}", fontsize=11)
            fig.text(.01, y + .247, f"入る時刻 {str(T)[:10]} {str(T)[11:16]}UTC(その先は描かない)  黒丸=型の点  太い灰色=左右3本の骨組み  青=左右2本の骨組み  灰の×=3本に無い点  青の×=2本に無い点", fontsize=9)
            fig.text(.01, y + .227, gate.headline(s, E, sl, tp), fontsize=9)
        fig.text(.01, .985, f"手順FB3 K39 {tag}  実験・観測専用・入ってよいではない", fontsize=12)
        path = OUT / f"FB3_K39_{tag}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", ids)


if __name__ == "__main__":
    main()
