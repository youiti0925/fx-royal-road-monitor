"""実験。観測専用 / READY通知不可 / 売買未使用。手順DS の絵 6 枚: K38 が ○→× の行(旗を除く)4、旗 2(種 20270108)。入る時刻まで。2本の線・使った点・2本がそろった時刻の縦線。 python -B step_ds_pics.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dsc", HERE / "code/step_ds_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np, pd, ROOT, TAB, read = C.np, C.pd, C.DR.ROOT, C.TAB, C.read
OUT = ROOT / "docs/research/v7_scenes/step_ds"


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    g = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(g); g.loader.exec_module(gate)
    X = pd.read_csv(TAB / "step_ds_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
    rng = np.random.RandomState(20270108)
    ch = X.id[(X.K38_old == "○") & (X.K38_strict == "×") & (X.flag_back == "")]; fl = X.id[X.flag_back != ""]
    ids = list(ch.iloc[rng.permutation(len(ch))[:4]]) + list(fl.iloc[rng.permutation(len(fl))[:2]])
    d, _d2 = C.DN.load(); R = {r["id"]: r for r in C.rows()}; OUT.mkdir(parents=True, exist_ok=True)
    for i in ids:
        r = R[i]; o = C.k38(d, r); tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); n = d.n_at(tf, T)
        name, U, Dn = C.entry_lines(d, r); s = C.CG.shape_of(d, tf, U, Dn, name); _ok, up_n, dn_n, start = C.CL.both2(s)
        at = lambda t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
        pu, pd_ = [at(t) for t in s["up_t"]], [at(t) for t in s["dn_t"]]
        flag = C.flag_parts(d, tf, s, name, T) if "フラッグ" in name else None
        a = max(0, min(pu + pd_ + ([flag[0]] if flag else [])) - 20)
        sg = 1 if r["向き"] == "買い" else -1; px, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        fig = plt.figure(figsize=(14, 8), dpi=85); ax = fig.add_axes([.06, .07, .90, .80])
        op, hi, lo, cl = (v[a:n] for v in d.arr[tf])
        for j, (oo, h, l, c) in enumerate(zip(op, hi, lo, cl)):
            col = "#e0524a" if c >= oo else "#3b6fd1"
            ax.plot([j, j], [l, h], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, c)), .64, max(abs(c - oo), .002), color=col))
        _o, H, L, _c = d.arr[tf]
        for ln, pts, px_, col, lab, mk, off in ((U, pu, H, "#7b2fbf", "上の線と使った点", "v", 9), (Dn, pd_, L, "#b26b00", "下の線と使った点", "^", -16)):
            xs = np.arange(min(pts), n)
            ax.plot(xs - a, [read.v6h.at(ln, j) for j in xs], color=col, lw=1.2, label=lab)
            ax.plot([j - a for j in pts], [px_[j] for j in pts], ls="none", marker=mk, color=col, ms=8)
            for k, j in enumerate(pts, 1):
                ax.annotate(str(k), (j - a, px_[j]), xytext=(0, off), textcoords="offset points", ha="center", fontsize=11, color=col, fontweight="bold")
        ax.axvline(at(start) - a, color="black", lw=1.2, ls=":", label="点線=2本がそろった時刻")
        if flag:
            b, t, e, pole, back = flag
            up = name.startswith("上昇"); ax.plot([b - a, t - a], [(L if up else H)[b], (H if up else L)[t]], color="#2e7d32", lw=3, alpha=.6, label=f"柱 {pole * 100:.0f}pips")
            ax.plot([e - a], [(L if up else H)[e]], ls="none", marker="o", mfc="none", mec="black", ms=16, mew=2, label=f"一番深い戻り {back * 100:.0f}pips(柱の{o['flag_back']}%)")
        ys = list(lo) + list(hi) + [px, sl]
        pad = .07 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        ax.legend(fontsize=9, loc="lower right", bbox_to_anchor=(1, 1.0), ncol=1, frameon=False)
        for v, label, col in ((px, gate.entry_label(sg, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= v <= y1:
                ax.axhline(v, color=col, lw=1, ls="--"); ax.text(len(op) + .5, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=10)
            else:
                ax.text(len(op) + .5, y1 if v > y1 else y0, f"{label} {v:.3f}\n(枠の外・{'上' if v > y1 else '下'})", color=col, va="top" if v > y1 else "bottom", fontsize=10)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, len(op) + 16)
        ticks = sorted({int(j) for j in np.linspace(0, len(op) - 1, 7)})
        ax.set_xticks(ticks); ax.set_xticklabels([str(d.end[tf][a + j])[5:16].replace("T", " ") for j in ticks], fontsize=9)
        fig.text(.01, .965, f"DS_K38 {i} 実験・観測専用・入ってよいではない  {r['向き']}  入る時刻 {str(T)[:16]}UTC  {tf}(閉じた足。入った後は描かない)", fontsize=13)
        fig.text(.01, .925, gate.headline(sg, px, sl, tp), fontsize=11)
        fig.text(.01, .89, f"型={name}  K38 前 {r['K38_old']} → 今 {o['K38_strict']}  そろった後の点 上{up_n}・下{dn_n}(2以上ずつ)" + (f"  旗の戻り {o['flag_back']}%(100超は×)" if flag else ""), fontsize=11)
        path = OUT / f"DS_K38_{i}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", o["K38_strict"], up_n, dn_n, o["flag_back"])


if __name__ == "__main__":
    main()
