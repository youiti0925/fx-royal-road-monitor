"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2a: K25 が × の行を絵にする。2本の線は step_cx2b.py と同じ作り。
足は入る時刻までに閉じた物だけ。勝ち負けは計算しない。  python -B step_cx2a_ng.py 行の番号…"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG  # noqa: E402  入る・損切り・利確の門


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def main(ids):
    C1 = _load("ngc1", "step_cx1_pics.py"); S = _load("ngs", "step_cx2b.py")
    np, pd, plt, rd, JST = C1.np, C1.pd, C1.plt, S.rd, C1.JST
    M = _load("ngm", "step_bm3_inputs.py"); d = _load("ngk", "step_bk4_keypoints.py").A.load()[2]
    read, at = M.read, M.read.v6h.at
    it = pd.concat([rd("items45_halfyear.csv.gz"), rd("items45_2y_extra.csv.gz")]).set_index("id")
    X = rd("step_cy_trades.csv.gz").set_index("id"); C = rd("step_cx2b_cols.csv.gz").set_index("id")
    kinds = rd("step_bi2_table.csv.gz").set_index("id").k38_lines
    out = ROOT / "docs/research/v7_scenes/step_cx2a"
    stamp = lambda t: str(np.datetime64(t, "ns") + JST)[5:16].replace("T", " ")
    for i in ids:
        x, c = X.loc[i], C.loc[i]; assert c.K25_fix == "×" and c.K25_src in ("型の2本", "型なしの組")
        T = np.datetime64(it.at[i, "time_utc"], "ns"); tf = it.at[i, "tf"]; Te = np.datetime64(x["入る時刻_utc"][:16], "ns")
        pq = read.pattern(d, T, tf); L = dict(upper=[], lower=[]) if kinds[i].startswith("型の2本") else read.slants(d, T, tf)
        read.add_pattern_lines(d, T, tf, L, pq); U, D = L["upper"][0]["ln"], L["lower"][0]["ln"]
        sg = 1 if x["向き"] == "買い" else -1
        E, stop, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
        assert abs(float(at(U, d.n_at(tf, Te))) - float(c.K25_upper_at_entry)) < .002, (i, "表の線と違う")
        fig = plt.figure(figsize=(20, 9), dpi=72)
        for pos, ptf in ((1, tf), (2, "M5")):
            ax = fig.add_axes([.04 + (pos - 1) * .49, .08, .43, .76])
            o, h, l, cl = d.arr[ptf]; end = d.end[ptf]; n = int(np.searchsorted(end, Te, "right"))
            if pos == 1: a = max(0, min(U[0], D[0]) - 10)
            else: a = max(0, n - 150)
            C1.candles(ax, o[a:n], h[a:n], l[a:n], cl[a:n], end[a:n], slice(5, 16))
            lo_, hi_ = l[a:n].min(), h[a:n].max(); pad = (hi_ - lo_) * .1; ax.set_ylim(lo_ - pad, hi_ + pad); ax.set_xlim(-1, n - a + 2)
            m = np.arange(a, n) if ptf == tf else np.array([d.n_at(tf, end[k] - np.timedelta64(5, "m")) for k in range(a, n)])
            for ln, col, word in ((U, "#6a1b9a", "上の線"), (D, "#00695c", "下の線")):
                ok = m >= ln[0]; xs = np.arange(n - a)[ok]
                ax.plot(xs, at(ln, m[ok]), color=col, lw=1.8, label=f"{word}(紫=上・緑=下)" if word == "上の線" else word)
                if ptf == tf:
                    ks = [k for k in (ln[0], ln[2], *ln[4]) if a <= k < n]
                    ax.plot([k - a for k in ks], [(h if word == "上の線" else l)[k] for k in ks], "o", mfc="none", mec=col, ms=10, mew=1.6)
            ax.legend(loc="upper left" if sg < 0 else "lower left", fontsize=10)
            if c.K25_brk_t:
                k = int(np.searchsorted(end, np.datetime64(c.K25_brk_t, "ns")))
                if a <= k < n: ax.axvline(k - a, color="#ef6c00", ls="--", lw=1); ax.text(k - a, hi_ + pad * .5, f"{c.K25_brk_line}の線を抜けた足", color="#ef6c00", fontsize=10, ha="right")
            if pos == 2:
                for v, word, col in ((E, "入る", "black"), (stop, "損切り", "#c62828"), (tp, "利確", "#1b5e20")):
                    if lo_ - pad <= v <= hi_ + pad: ax.axhline(v, color=col, ls="-.", lw=.9)
                    ax.text(n - a + 2.3, min(max(v, lo_ - pad), hi_ + pad), f"{word} {v:.3f}", color=col, fontsize=9, va="center")
                ax.plot([n - a - 1], [E], "D", color="black", ms=7)
            ax.set_title(f"{pos}) {'線を持つ足 ' + tf + '。丸=線を決めた点と触れ' if pos == 1 else '5分足。入る時刻まで'}", fontsize=11, loc="left")
        up, dn = float(c.K25_upper_at_entry), float(c.K25_lower_at_entry)
        where = "2本は交わった後" if up <= dn else "上の線より上" if E > up else "下の線より下" if E < dn else "2本の線の中"
        why = f"{c.K25_brk_line}の線(入る向きの反対)を {stamp(c.K25_brk_t)} に抜けた → ×" if c.K25_brk_t else "抜けが決まった線は無い(一度出て戻った物を含む。中で入っている)→ ×"
        fig.text(.01, .96, f"CX2a_NG  {i}  {x['向き']}  入る {stamp(Te)}(日本時間) {E:.3f}   {PG.headline(sg, E, stop, tp)}", fontsize=15)
        fig.text(.01, .915, f"K25 ×: {why}。入る時の上の線 {up:.3f}・下の線 {dn:.3f} → 入る値段は{where}。2本が交わる {stamp(c.K25_cross_t) if c.K25_cross_t else '無し'}。", fontsize=12)
        p = out / f"CX2a_NG_{i}.png"; fig.savefig(p); plt.close(fig)
        from PIL import Image
        Image.open(p).convert("RGB").quantize(96, dither=Image.Dither.NONE).save(p, optimize=True)
        print(p.name, p.stat().st_size, where)


if __name__ == "__main__":
    main(sys.argv[1:])
