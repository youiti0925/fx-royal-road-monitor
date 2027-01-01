"""実験。観測専用 / READY通知不可 / 売買未使用。手順DS2: 三角の「確かめてから」で K38 が × の36行を全部絵にする(1枚6場面×6枚)。入る時刻まで。 python -B step_ds_pics2.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dsc", HERE / "code/step_ds_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np, pd, ROOT, TAB, read = C.np, C.pd, C.DR.ROOT, C.TAB, C.read
OUT = ROOT / "docs/research/v7_scenes/step_ds"


def panel(ax, gate, d, r, conf):
    q = C.loose(d, r); tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); n = d.n_at(tf, T); o = C.k38(d, r)
    U, Dn, used, extra, start = q["U"], q["Dn"], q["used"], q["extra"], q["start"]
    a = max(0, min(used[0][0], used[1][0]) - 12); end = d.end[tf]; dur = np.timedelta64({"M5": 5, "M15": 15}[tf], "m")

    def xt(t):
        k = int(np.searchsorted(end, t, "right")) - 1
        return k + float((t - end[k]) / dur) - a
    op, hi, lo, cl = (v[a:n] for v in d.arr[tf])
    for j, (oo, h, l, c) in enumerate(zip(op, hi, lo, cl)):
        col = "#e0524a" if c >= oo else "#3b6fd1"
        ax.plot([j, j], [l, h], color=col, lw=.6); ax.add_patch(plt.Rectangle((j - .34, min(oo, c)), .68, max(abs(c - oo), .002), color=col))
    xe = xt(T)
    for ln, us, ex, px, col, mk in ((U, used[0], extra[0], d.arr[tf][1], "#7b2fbf", "v"), (Dn, used[1], extra[1], d.arr[tf][2], "#b26b00", "^")):
        xs = np.array([min(us) - a, xe]); ax.plot(xs, [read.v6h.at(ln, x + a) for x in xs], color=col, lw=1)
        ax.plot([j - a for j in us], [px[j] for j in us], ls="none", marker=mk, color=col, ms=7)
        if ex: ax.plot([j - a for j in ex], [px[j] for j in ex], ls="none", marker=mk, mfc="white", mec=col, mew=1.6, ms=9)
    ax.axvline(start - a, color="black", lw=1, ls=":")
    sg = 1 if r["向き"] == "買い" else -1; px_, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    bt = np.datetime64(conf.at[r["id"].replace("_cf", ""), "届いた足_終わり"], "ns"); assert bt <= T
    k5 = int(np.searchsorted(d.end["M5"], bt, "left")); assert d.end["M5"][k5] == bt
    by = float(d.arr["M5"][3][k5]); bx = xt(bt)
    ax.plot([bx], [by], ls="none", marker="o", mfc="none", mec="#00897b", mew=2, ms=13)
    ax.annotate("抜けた足", (bx, by), xytext=(-8, -22 if sg < 0 else 16), textcoords="offset points", ha="right", fontsize=8, color="#00897b")
    ax.plot([xe], [px_], ls="none", marker="*", color="black", ms=12)
    ys = list(lo) + list(hi) + [px_, sl]
    pad = .09 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
    xr = xe + .02 * (xe + 2)
    for v, label, col in ((px_, gate.entry_label(sg, px_, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
        if y0 <= v <= y1:
            ax.axhline(v, color=col, lw=.8, ls="--"); ax.text(xr, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
        else:
            ax.text(xr, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
    ax.set_ylim(y0, y1); ax.set_xlim(-1, xe + .28 * (xe + 2))
    ticks = sorted({int(j) for j in np.linspace(0, len(op) - 1, 4)})
    ax.set_xticks(ticks); ax.set_xticklabels([str(end[a + j])[5:16].replace("T", " ") for j in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
    ax.set_title(f"{r['id']}  {r['向き']} {tf} {q['name']}  入る {str(T)[5:16]}\n上{o['K38_up_n']}・下{o['K38_dn_n']}(±0.25 ×) → ±0.5で 上{q['up_n']}・下{q['dn_n']} {C.OK if q['ok'] else C.NG}\n{gate.headline(sg, px_, sl, tp)}", fontsize=9)
    return q


def main():
    global plt
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    g = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(g); g.loader.exec_module(gate)
    X = C.rd("step_ds_cols.csv.gz"); ids = list(X.id[(X["形"] == "cf") & (X.K38_strict == C.NG)]); assert len(ids) == 36
    conf = C.rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
    d, _d2 = C.DN.load(); R = {r["id"]: r for r in C.rows()}; OUT.mkdir(parents=True, exist_ok=True)
    for p in range(6):
        fig, axes = plt.subplots(2, 3, figsize=(21, 11.5), dpi=75)
        for ax, i in zip(axes.flat, ids[6 * p:6 * p + 6]): panel(ax, gate, d, R[i], conf)
        fig.suptitle(f"DS2_TRI_{p + 1:02d} 実験・観測専用・入ってよいではない  三角の確かめ後で K38 が × の場面(入った後は描かない)\n紫▼=上の線と点、茶▲=下の線と点(塗り=使った点、白抜き=±0.5本分で足された点)、点線=2本がそろった時刻、緑丸=抜けた足(5分)、★=入る所", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .94))
        path = OUT / f"DS2_TRI_{p + 1:02d}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", ids[6 * p:6 * p + 6])


if __name__ == "__main__":
    main()
