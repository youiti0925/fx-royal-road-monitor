"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB の絵 4 枚(1枚3場面。主から乱数 seed=301)。入る時刻まで。勝ち負けは無い。 python -B step_fb_pics.py"""
import importlib.util
import pickle
import sys
import step_fb_common as C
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
    X = pd.read_csv(C.TAB / "step_fb_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
    m = X[X["組_合わせ"] == "主"]; rng = np.random.RandomState(301)
    pick = lambda q: [str(v) for v in rng.choice(sorted(q.id), 3, replace=False)]
    plan = [("K33_batsu_maru", "K33", pick(m[(m.K33 == "×") & (m.K33_m162 == "○")])), ("K39_maru", "K39", pick(m[(m.K39 == "対象外") & (m.K39_fb == "○")])),
            ("K39_batsu", "K39", pick(m[(m.K39 == "対象外") & (m.K39_fb == "×")])), ("K34_sankaku", "K34", pick(m[(m.形 == "c_cf") & (m.K34 == "○") & (m.K34_fb == "×")]))]
    got = {n: pickle.loads((C.WORK / f"{n}.pkl").read_bytes()) for n in ("a", "k39", "k34")}
    d, _ = C.DN.load(); M = C.main_rows().set_index("id", drop=False); Xi = X.set_index("id"); OUT.mkdir(parents=True, exist_ok=True)
    idx = lambda tf, t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
    if sys.argv[1:] == ["k39b"]: plan = [(n_ + "_b", i_, v_) for n_, i_, v_ in plan if i_ == "K39"]
    for name, item, ids in plan:
        fig = plt.figure(figsize=(14, 14), dpi=80)
        for k, i in enumerate(ids):
            r = M.loc[i].to_dict(); x = Xi.loc[i]; T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
            o = got[{"K33": "a", "K39": "k39", "K34": "k34"}[item]][i]; tf = o["tf"]; n = d.n_at(tf, T)
            pts = [(q.rsplit(":", 2)[0][:16], *q.rsplit(":", 2)[1:]) for q in []]
            if item == "K33":
                lns = [(o["ln"], "#7b2fbf", "抜けた線", s > 0), (o["other_ln"], "#b26b00", "もう一方の線", s < 0)]
                first = min(int(o["ln"][0]), int(o["other_ln"][0]))
            elif item == "K39":
                pts = []
                for q in o["points"].split(" "):
                    a = q.split(":"); pts.append((":".join(a[:2]), a[2], float(a[3]), int(a[4])))
                first = idx(tf, pts[0][0])
            else:
                first = idx(tf, o["a_t"])
            a = max(0, min(first - 10, n - 70)); ax = fig.add_axes([.05, .685 - .32 * k, .86, .22])
            op, h, l, c = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]
            assert len(ends) and ends[-1] <= T, (i, ends[-1], T)
            for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
                col = "#e0524a" if cc >= oo else "#3b6fd1"
                ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            N = n - a; xs = np.arange(a, n)
            if item == "K33":
                for ln, col, label, up in lns:
                    ax.plot(range(N), read.v6h.at(ln, xs), color=col, lw=1.2, label=label)
                    for p in sorted({int(ln[0]), int(ln[2]), *(int(v) for v in ln[4])}):
                        if a <= p < n: ax.plot([p - a], [d.arr[tf][1 if up else 2][p]], "o", mfc="none", mec=col, ms=9, mew=1.6)
                b = idx(tf, o["brk_t"]) - a
                if 0 <= b < N: ax.plot([b], [d.arr[tf][3][b + a]], "D", mfc="none", mec="black", ms=11, mew=1.8); ax.annotate("抜けた足", (b, d.arr[tf][3][b + a]), xytext=(-8, -18 if s < 0 else 12), textcoords="offset points", ha="right", fontsize=9)
                ax.legend(loc="upper left", fontsize=8, bbox_to_anchor=(0, 1.0))
                line1 = f"{i} {r['向き']}  K33 × → ○  型={o['pat']}({tf}足)  状態={o['state']}(抜けた足 {o['brk_t']})  軸B {x.ax_pat}→{x.ax_pat_m162}(線まで {x['型の線までATR']}ATR)"
            elif item == "K39":
                for t, kind, price, hit in pts:
                    p = idx(tf, t)
                    if a <= p < n: ax.plot([p - a], [price], "o" if hit else "X", mfc="none" if hit else "#c62828", mec="#2e7d32" if hit else "#c62828", ms=11, mew=1.8)
                ax.plot([pts[j_][0] and idx(tf, pts[j_][0]) - a for j_ in range(len(pts))], [p_[2] for p_ in pts], color="#888", lw=.8, ls="--")
                line1 = f"{i} {r['向き']}  K39 対象外 → {x.K39_fb}  型={x.K38_型の名前}({tf}足)  緑丸=骨組みにもある点 / 赤いばつ=無い点  合った点 {o['match']}(4分の3以上で○)"
            else:
                for t, price in ((o["a_t"], o["a_px"]), (o["b_t"], o["b_px"])):
                    p = idx(tf, t)
                    if a <= p < n: ax.plot([p - a], [price], "o", mfc="none", mec="#7b2fbf", ms=13, mew=2)
                ax.axhline(o["neck"], color="#7b2fbf", lw=1); ax.text(0, o["neck"], f"首 {o['neck']:.3f}", color="#7b2fbf", fontsize=9, va="bottom")
                line1 = f"{i} {r['向き']}  K34 ○ → ×  丸=二つの山・底({tf}足)  間の振れ {o['depth']}ATR(1.5ATR 以上で○)"
            ys = list(l) + list(h) + [E]; pad = .1 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for v, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= v <= y1: ax.axhline(v, color=col, lw=.9, ls="--"); ax.text(N + .5, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
                else: ax.text(N + .5, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.15 + 2)
            ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
            day = str(T)[:10]; assert day == r["入る時刻_utc"][:10] and str(ends[-1])[:10] <= day
            y = .685 - .32 * k
            fig.text(.01, y + .267, line1, fontsize=11)
            fig.text(.01, y + .247, f"入る時刻 {day} {str(T)[11:16]}UTC(最後の足の終わり {str(ends[-1])[5:16].replace('T', ' ')}。その先は描かない)", fontsize=9)
            fig.text(.01, y + .229, gate.headline(s, E, sl, tp), fontsize=9)
        fig.text(.01, .985, f"手順FB {name}  実験・観測専用・入ってよいではない", fontsize=12)
        path = OUT / f"FB_{name}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", ids)


if __name__ == "__main__":
    main()
