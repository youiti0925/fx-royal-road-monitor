"""実験・観測専用。手順FO の絵(step_fo_cols.py pic から呼ぶ)。K27 が変わった三角 6 場面。入る前の足だけ。"""
import sys
import numpy as np, pandas as pd


def pic(M):
    sys.path.insert(0, str(M.ROOT / "scripts")); import picture_gate as PG
    N = M.L("fo_n", "step_cz_bn.py"); P = M.L("fo_p", "step_cz_pics.py"); plt = P.plt
    d, C = M.setup(); X = M.rd("step_fo_cols.csv.gz"); main = C["M"].set_index("id")
    ban = set(N.banned())
    Y = X[(X.形 == "c_cf") & (X.組 == "主") & ~X.id.isin(ban) & ~X.id.str[:-3].isin(ban)]
    down = Y[(Y.K27_三角の前の答え == "○") & (Y.K27_main == "×")].id.tolist(); up = Y[(Y.K27_三角の前の答え == "×") & (Y.K27_main == "○")].id.tolist()
    R = np.random.RandomState(299)
    ids = ["BL0001_cf", "BL0349_cf"] + [str(i) for i in R.choice(sorted(set(down) - {"BL0001_cf", "BL0349_cf"}), 2, replace=False)] + [str(i) for i in R.choice(sorted(up), 2, replace=False)]
    fig, axs = plt.subplots(3, 4, figsize=(20.5, 12.2), gridspec_kw=dict(width_ratios=[2.6, 1, 2.6, 1]))
    for k, i in enumerate(ids):
        ax, side = axs[k // 2][(k % 2) * 2], axs[k // 2][(k % 2) * 2 + 1]
        r = X.set_index("id").loc[i]; y = main.loc[i]; sg = 1 if y.向き == "買い" else -1; tf = r.K27_足; brk = np.datetime64(r.K27_抜けた足, "ns"); Te = np.datetime64(y.入る時刻_utc, "ns")
        o, h, l, c = d.arr[tf]; end = d.end[tf]; ref = d.n_at(tf, brk - np.timedelta64(5, "m"))
        q = C["bl"].loc[i[:-3]]; kk = "upper" if sg > 0 else "lower"; ia, ib = (int(np.searchsorted(end, M.ns(q[f"{kk}_{x}_t"]), "left")) for x in "ab")
        va, vb = float(q[f"{kk}_a_px"]), float(q[f"{kk}_b_px"]); line = lambda j: va + (vb - va) / (ib - ia) * (j - ia)
        lv0 = line(ref); A0 = M.read.atr_i(d, tf, ref - 1 - d.off.get(tf, 0)); px0 = h if sg > 0 else l
        cl_ = [j for j in M.I.confirmed(d, tf, sg > 0, ref) if j >= ref - 100 and abs(px0[j] - lv0) <= .5 * A0 + 1e-6 and j not in (ia, ib)]
        lo = min([ref - 34] + [j - 3 for j in cl_]); bars = [(o[j], h[j], l[j], c[j], end[j]) for j in range(lo, ref)]
        if end[ref] <= Te: bars.append((o[ref], h[ref], l[ref], c[ref], end[ref]))
        else:
            a5, b5 = d.n_at("M5", end[ref - 1]), d.n_at("M5", brk); O, Hh, Ll, Cc = (v[a5:b5] for v in d.arr["M5"]); bars.append((O[0], Hh.max(), Ll.min(), Cc[-1], brk))
        assert bars[-1][4] <= Te and brk <= Te, (i, brk, Te)
        for x, (o_, h_, l_, c_, _) in enumerate(bars):
            col = "#d84a3a" if c_ >= o_ else "#2b6fb3"; ax.vlines(x, l_, h_, color=col, lw=1); ax.add_patch(plt.Rectangle((x - .32, min(o_, c_)), .64, max(abs(c_ - o_), .002), color=col))
        txt = [f"{i} {y.向き}"]; px = l if sg > 0 else h
        for a, b, col, nm in ((ref - 20, ref - 10, "#777777", "前の10本"), (ref - 10, ref, "#ffb300", "直前の10本")):
            top, bot = h[a:b].max(), l[a:b].min(); ax.add_patch(plt.Rectangle((a - lo - .5, bot), b - a, top - bot, fc=col, alpha=.15, ec=col))
            j = a + int(np.argmin(px[a:b]) if sg > 0 else np.argmax(px[a:b])); ax.plot([j - lo], [px[j]], "^" if sg > 0 else "v", color="#000", ms=9, zorder=4)
            txt.append(f"{nm}: {'安値' if sg > 0 else '高値'} {px[j]:.3f} / 幅 {100 * (top - bot):.1f}pips")
        # 抜けた辺と注文のかたまり
        xs = np.arange(len(bars)); ax.plot(xs, [line(lo + x) for x in xs], color="#ff7f0e", lw=1.5)
        lv = line(ref); A = M.read.atr_i(d, tf, ref - 1 - d.off.get(tf, 0)); sp = h if sg > 0 else l
        got = [j for j in M.I.confirmed(d, tf, sg > 0, ref) if j >= ref - 100 and abs(sp[j] - lv) <= .5 * A + 1e-6 and j not in (ia, ib)]
        assert len(got) == int(float(r.K27_注文の山谷の数)), (i, len(got), r.K27_注文の山谷の数)
        ax.axhspan(lv - .5 * A, lv + .5 * A, xmin=0, xmax=1, color="#8e24aa", alpha=.08)
        seen = [j for j in got if j >= lo]
        ax.plot([j - lo for j in seen], [sp[j] for j in seen], "o", mfc="none", mec="#8e24aa", ms=11, mew=1.8, zorder=5)
        ax.annotate("抜けた足", (len(bars) - 1, bars[-1][1] if sg > 0 else bars[-1][2]), xytext=(0, sg * 22), textcoords="offset points", ha="center", va="center", fontsize=9, arrowprops=dict(arrowstyle="->"))
        ylo, yhi = min(b[2] for b in bars), max(b[1] for b in bars); w = yhi - ylo; ax.set_ylim(ylo - w * .2, yhi + w * .2); ax.set_xlim(-1, len(bars) + 2)
        tk = list(range(0, len(bars), max(8, len(bars) // 5))); ax.set_xticks(tk); ax.set_xticklabels([str(bars[x][4])[5:16].replace("T", " ") for x in tk], fontsize=7); ax.tick_params(axis="y", labelsize=8); ax.grid(alpha=.15)
        bh = M.BI.BH.bar_cols(d, brk, sg); assert bh["K08_strict_fs"] == r.K27_上の足と同じ向き
        E, sp_, tp = float(y.入る値段), float(y.損切り), float(y.利確)
        ax.set_title(f"{i} {y.向き} 入る {str(Te)[:16].replace('T', ' ')} {dict(M5='5分', M15='15分')[tf]}足 抜け {str(brk)[5:16].replace('T', ' ')}(UTC)\n{PG.headline(sg, E, sp_, tp)}", fontsize=9)
        txt += ["", f"{'安値切り上げ' if sg > 0 else '高値切り下げ'} {r.K27_step10}({r.K27_step10_差pips}pips)", f"値幅の比 {r.K27_値幅の比} → {r.K27_値幅が縮んだ}",
                f"注文のかたまり {r.K27_線の向こうに注文}", f"  (紫の帯=辺±ATR半分。その中の{'山' if sg > 0 else '谷'} {len(got)} 個", f"   うち絵の中 {len(seen)} 個=紫の丸)", "",
                f"上の足と同じ向き {r.K27_上の足と同じ向き}", f"  日足: 流れ {bh['k08_d_flow']} / 形 {bh['k08_d_shape']}", f"  4時間足: 流れ {bh['k08_h4_flow']} / 形 {bh['k08_h4_shape']}", f"  入る向き: {'上' if sg > 0 else '下'}", "",
                f"前の答え(ためるだけ) {r.K27_三角の前の答え}", f"新しい K27_main {r.K27_main}"]
        side.axis("off"); side.text(0, 1, "\n".join(txt), va="top", fontsize=9, transform=side.transAxes)
        print(" ", i, r.K27_三角の前の答え, "→", r.K27_main, "抜け", str(brk)[:16], "入る", str(Te)[:16], "最後の足", str(bars[-1][4])[:16])
    fig.suptitle("実験・観測専用・入ってよいではない  K27 三角: 線と同じ 4 つの材料で付け直すと変わる場面(入る前の足だけ)  橙=抜けた辺", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, .97))
    out = M.ROOT / "docs/research/v7_scenes/step_fo"; out.mkdir(parents=True, exist_ok=True); p = out / "FO_K27_01.png"; n = 2
    while p.exists(): p = out / f"FO_K27_01_v{n}.png"; n += 1
    N.save(plt, fig, p)
