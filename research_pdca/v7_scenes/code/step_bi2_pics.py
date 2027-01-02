"""実験。観測専用 / READY通知不可 / 売買未使用。手順BI2 の絵 8枚(各項目2枚)。行の時刻までに閉じた足だけ。
python -B step_bi2_pics.py [BI2_01 ...]"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7bi2T", HERE / "code/step_bi2_table.py")
P = _load("v7bi2P", HERE / "code/step_bi_pics.py")
np, pd, F, I, read, TAB, plt = Q.np, Q.pd, Q.F, Q.I, Q.read, Q.TAB, P.plt
OUT = ROOT / "docs/research/v7_scenes/step_bi2"


def rows():
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    new = rd("step_bi2_table.csv.gz"); old = rd("step_bi_table.csv.gz"); A = P.B.base()
    T = old.merge(new, on="id").merge(A[["id", "entry"]], on="id")
    rng = np.random.RandomState(20270110)
    pick = lambda m: T.id[m].tolist()[rng.randint(int(m.sum()))]
    L = [("K31", "X3187"), ("K31", pick(T.k31B_over == "○")), ("K38", "X4676"), ("K38", pick(T.k38_slope_differs != "対象外")),
         ("K22", "R0318"), ("K22", pick(T.id != "")), ("K27", "X6573"), ("K27", pick(T.id != ""))]
    return [(f"BI2_{n + 1:02d}", k, i) for n, (k, i) in enumerate(L)], T.set_index("id", drop=False)


def draw(d, name, item, o):
    T = np.datetime64(o["time_utc"], "ns"); sg = 1 if o["side"] == "買い" else -1; tf = o["tf"]; E = float(o["entry"])
    fig = plt.figure(figsize=(14, 7.6), dpi=80); ax = fig.add_axes([.06, .34, .92, .56]); text = []
    title = dict(K31="K31 流れの始点を取り直す", K38="K38 型の名前を線の傾きで", K22="K22 線が今の値段の近くにあるか", K27="K27 抜ける前に足が小さくなったか")[item]
    if item == "K31":
        w = read.wave_big(d, "H4", T); n = d.n_at("H4", T); idx = lambda t: int(np.searchsorted(d.end["H4"], np.datetime64(t, "ns")))
        a = max(0, idx(w["start_t"]) - 6); P.candles(ax, d, "H4", a, n, "4時間足(閉じた足だけ)")
        F_ = w["end_px"]; ax.plot([idx(w["start_t"]), idx(w["end_t"])], [w["start_px"], F_], color="#c62828", lw=1.4, marker="o", label=f"B(元の列) {w['start_px']:.3f}→{F_:.3f}")
        if o["k31C_start_px"]:
            s = float(o["k31C_start_px"]); far, near = (d.arr["H4"][1], d.arr["H4"][2]) if sg * 0 + w["dir"] > 0 else (d.arr["H4"][2], d.arr["H4"][1])
            j = a + int(np.argmin(np.abs(near[a:n] - s)))
            ax.plot([j, idx(w["end_t"])], [s, F_], color="#1565c0", lw=2, marker="o", label=f"C(取り直し) {s:.3f}→{F_:.3f}")
            for p, ls, nm in ((.5, "-", "50%"), (.618, "--", "61.8%"), (.786, ":", "78.6%")): ax.axhline(F_ - p * (F_ - s), color="#1565c0", lw=.9, ls=ls, label=f"C {nm}")
            k = a + int(np.argmax(w["dir"] * far[a:min(idx(w["end_t"]), n)]))
            if w["dir"] * (far[k] - F_) > Q.OVER: ax.plot(k, far[k], "X", ms=12, color="#6a1b9a", label=f"端より先へ行った所 {far[k]:.3f}")
        text += [f"端より先へ行った幅 {o['k31B_over_pips']}pips={o['k31B_over']} / 始点と端が同じ4時間足={o['k31B_onebar']}",
                 f"B: {o['k31B_state']} 深さ{o['k31B_depth']} 50〜61.8の中={o['k31B_in_zone']} / C: {o['k31C_state']} 深さ{o['k31C_depth']} 50%に届く={o['k31C_reach50']} 中={o['k31C_in_zone']} 61.8超={o['k31C_past618']} 78.6超={o['k31C_past786']}"]
    elif item == "K27":
        ltf = o["k27_line_tf"]; n = d.n_at(ltf, T); ref = d.n_at(ltf, np.datetime64(o["k27_brk"], "ns") - np.timedelta64(5, "m"))
        a = max(0, ref - 60); P.candles(ax, d, ltf, a, min(n, ref + 30), f"{ltf} 足")
        ax.axvline(ref, color="gray", ls=":", lw=1, label="抜けた足")
        h, l = d.arr[ltf][1], d.arr[ltf][2]
        for z, col, nm in ((ref - 20, "#9e9e9e", "その前の10本"), (ref - 10, "#ff8f00", "直前10本")):
            m = float((h[z:z + 10] - l[z:z + 10]).mean())
            ax.add_patch(plt.Rectangle((z - .5, l[z:z + 10].min()), 10, h[z:z + 10].max() - l[z:z + 10].min(), fill=False, ec=col, lw=2, label=f"{nm}(足1本の値幅の平均 {100 * m:.1f}pips)"))
        text += [f"比べる列(足の値幅の平均の比。AIの仮) {o['k27_squeeze_body_10_ratio']}倍={o['k27_squeeze_body_10']}",
                 f"前の列(箱の高安の幅の比) {o['k27_squeeze_ratio_10']}倍={o['k27_squeeze_10']}"]
    else:
        n = d.n_at(tf, T); a = max(0, n - 150); q = read.pattern(d, T, tf); L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
        if item == "K38" and q["name"] != "なし": a = max(0, min(q["U"][0], q["Dn"][0]) - 8)
        P.candles(ax, d, tf, a, n, f"場面の足 {tf}")
        lo, hi = float(d.arr[tf][2][a:n].min()), float(d.arr[tf][1][a:n].max())
        def seg(ln, col, nm, lw=1.6):
            xs = np.arange(max(a, int(ln[0])), n + 1); ax.plot(xs, [float(I.v6h.at(ln, i)) for i in xs], color=col, lw=lw, label=nm)
        if item == "K38":
            if q["name"] != "なし": seg(q["U"], "#c62828", "型の上の線"); seg(q["Dn"], "#1565c0", "型の下の線")
            text += [f"元の名前={o['k25a_pattern']} / 傾きどおりの名前={o['k38_name_slope'] or '対象外'} / 違う={o['k38_slope_differs']}"]
        else:
            now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); A = float(o["k22_atr5_pips"]) / 100
            for k, al in ((4, .10), (2, .14), (1, .18)): ax.axhspan(now - k * A, now + k * A, color="#fdd835", alpha=al, label=f"今の値段±5分足ATR×{k}")
            for k, e in enumerate(L["upper"] + L["lower"]): seg(e["ln"], "#c62828", "斜めの線" if not k else None, 1.1)
            N = read.necks(d, T, tf)
            for key in ("tops", "bottoms"):
                if N[key]["name"] != "なし": ax.axhline(N[key]["neck_px"], color="#6a1b9a", ls="-.", lw=1.2, label=f"首 {N[key]['name']}")
            lv = sorted(Q.level_px(d, T), key=lambda p: abs(p - now))[:3]
            for k, p in enumerate(lv): ax.axhline(p, color="gray", lw=.9, label="近い水平の線(3本まで)" if not k else None)
            for kind, nm in (("slant", "斜め"), ("horizontal", "水平"), ("neck", "首")):
                text.append(f"{nm}: 一番近い線まで ATRの{o[f'k22_{kind}_dist_atr5'] or '-'}倍  1倍内={o[f'k22_{kind}_near_1']} 2倍内={o[f'k22_{kind}_near_2']} 4倍内={o[f'k22_{kind}_near_4']}")
        ax.set_ylim(min(lo, E) - (hi - lo) * .08, max(hi, E) + (hi - lo) * .08)
    ax.axhline(E, color="black", lw=1.1, ls="-.", label=f"入る値段 {E:.3f}")
    fig.suptitle(f"{name}  {o['id']}  {o['side']}  {str(np.datetime64(T + P.JST, 'm')).replace('T', ' ')}(日本時間)  {title}", fontsize=13, x=.01, ha="left")
    h_, l_ = ax.get_legend_handles_labels(); fig.legend(h_, l_, loc="upper left", bbox_to_anchor=(.02, .29), ncol=4, fontsize=10, frameon=False)
    P.footer(fig, text, y=.14)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}.png"; fig.savefig(p); plt.close(fig); assert p.stat().st_size <= 300_000


if __name__ == "__main__":
    L, T = rows(); d = F.load(Q.CACHE)
    for name, item, i in L:
        if len(sys.argv) == 1 or name in sys.argv[1:]:
            draw(d, name, item, T.loc[i].to_dict()); print(name, item, i)
