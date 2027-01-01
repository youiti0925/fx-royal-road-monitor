"""実験。観測専用 / READY通知不可 / 売買未使用。手順BT の絵: 三角 6 枚(397 から乱数)。入る前の足だけ。右に勢いの列の値。見出しは scripts/picture_gate(step_bj_table が読んでいる gate)。
python -B step_bt_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
_sp = importlib.util.spec_from_file_location("v7btp", HERE / "code/step_bt_tri.py")
T = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(T)
np, pd, read, gate, A, B = T.np, T.pd, T.read, T.O.gate, T.A, T.B
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
OUT = ROOT / "docs/research/v7_scenes/step_bt"
JST = np.timedelta64(9, "h")


def candles(ax, o, h, l, c, st, title):
    for i in range(len(o)):
        col = "#e0524a" if c[i] >= o[i] else "#3b6fd1"; ax.plot([i, i], [l[i], h[i]], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), .002), color=col))
    tk = list(range(0, len(o), max(1, len(o) // 5))); ax.set_xticks(tk)
    ax.set_xticklabels([str(np.datetime64(st[i] + JST, "m"))[5:].replace("T", " ") for i in tk], fontsize=8)
    ax.set_title(title, fontsize=11, loc="left"); ax.grid(alpha=.25); ax.set_xlim(-1, len(o) + 1)


def draw(d, m, y, r, name):
    s, brk = T.scene(d, y); sg = s["sg"]; Te = s["T"]; E = r["entry_px"]; stop = float(r["stop_px"]); tp = float(r["t10_px"]) if r["t10_px"] else None
    fig = plt.figure(figsize=(16, 9), dpi=72)
    a5 = fig.add_axes([.04, .50, .65, .42]); a1 = fig.add_axes([.04, .07, .65, .34])
    end = d.end["M5"]; j = int(np.searchsorted(end, Te, "right"))
    ib = int(np.searchsorted(end, np.datetime64(brk, "ns"), "left"))
    ua = np.datetime64(min(y["upper_a_t"], y["lower_a_t"]), "ns"); k0 = max(0, min(int(np.searchsorted(end, ua, "left")) - 8, j - 60)); k0 = max(k0, j - 220)
    o, h, l, c = (v[k0:j] for v in d.arr["M5"]); st = end[k0:j] - np.timedelta64(5, "m")
    candles(a5, o, h, l, c, st, "5分足(入る前まで)")
    tf = y["tf"]
    for tag, col, word in (("upper", "#b8860b", "上の線"), ("lower", "#6a1b9a", "下の線")):
        e = d.end[tf]; ia, ib_ = (int(np.searchsorted(e, np.datetime64(y[f"{tag}_{q}_t"], "ns"), "left")) for q in "ab")
        pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib_, (pb - pa) / (ib_ - ia))
        xs = [i for i in range(k0, j) if d.n_at(tf, read.prev5(d, i)) >= ia]
        a5.plot([i - k0 for i in xs], [float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, i)))) for i in xs], color=col, lw=1.6, label=word)
    a5.axvline(ib - k0, color="gray", ls=":", lw=1, label="抜けた足")
    k = int(np.searchsorted(m["t"], Te, "left")); q = max(0, k - 45)
    candles(a1, m["bo"][q:k], m["bh"][q:k], m["bl"][q:k], m["bc"][q:k], m["t"][q:k], "1分足(入る前の45本。Bid)")
    fn = s["fn"]; a1.plot(range(k - q), [fn(int(np.searchsorted(end, m["t"][i], "right"))) for i in range(q, k)], color="#444444", lw=1.2, label="抜けた線")
    for ax, data in ((a5, (l, h)), (a1, (m["bl"][q:k], m["bh"][q:k]))):
        ax.axhline(E, color="black", ls="-.", lw=1.1, label=f"入る値段 {E:.3f}")
        lo, hi = min(float(data[0].min()), E), max(float(data[1].max()), E); pad = (hi - lo) * .6
        for px, col, word in ((stop, "#c62828", "損切り"), (tp, "#2e7d32", "利確 t10")):
            if px is not None and lo - pad <= px <= hi + pad: ax.axhline(px, color=col, lw=1.3, label=f"{word} {px:.3f}"); lo, hi = min(lo, px), max(hi, px)
        ax.set_ylim(lo - (hi - lo) * .06, hi + (hi - lo) * .06); ax.ticklabel_format(axis="y", useOffset=False)
    a5.legend(fontsize=9, loc="best", ncol=3)
    say = gate.headline(sg, E, stop, tp) if tp is not None and sg * (tp - E) > 0 else "利確が無い"
    mk = lambda c_: r[c_]
    lines = ["勢いの列(入る前の足だけ)", "",
             f"j1 1分足の終値が線の外(5本中4本以上): {mk('j1')}", f"    5本中 {mk('j1_bars')}本",
             f"j2 直近の1分足の山を越えた(10分内): {mk('j2')}", f"    何分前 {mk('j2_min_ago') or '-'}",
             f"j3 直近15分の実体 向き>逆: {mk('j3')}", f"    向き {mk('j3_with_pips')} / 逆 {mk('j3_against_pips')} pips",
             f"j4 直近5分の進み>普段の実体: {mk('j4')}", f"    {mk('j4_run_pips')} / {mk('j4_base_pips')} pips",
             f"j4r 同(普段の高安と比べる): {mk('j4r')}", f"    {mk('j4_run_pips')} / {mk('j4r_base_pips')} pips",
             f"j5 直前の上げを半分戻していない: {mk('j5')}", f"    戻した割合 {mk('j5_ratio') or '-'}",
             f"j6 最後の5分足 先のひげ<実体: {mk('j6')}", f"    ひげ {mk('j6_wick_pips')} / 実体 {mk('j6_body_pips')} pips", "",
             "降りる合図の元の値(入る時点)", f"xB 直近の5分の押し安値/戻り高値 {mk('pre_xB_swing_px') or '-'}", f"新しい高値/安値の基準 {mk('pre_new_ext_px')}",
             f"xC 20本平均 {mk('pre_sma20_px')} 正しい側={mk('pre_xC_armed')}", f"xD 線 {mk('pre_line_px')} 帯 {mk('pre_xD_band_pips')}pips", "",
             f"線から入る値段 {mk('entry_from_line_pips')}pips", f"損切り {stop:.3f} / 利確 {'-' if tp is None else format(tp, '.3f')}", say, f"主106={mk('main106')}"]
    for i, t in enumerate(lines): fig.text(.715, .91 - i * .029, t, fontsize=11.5, color="#d00000" if t.startswith("見送り") else "black")
    fig.suptitle(f"{name}  {r['id']}  {r['side']}  {str(np.datetime64(Te + JST, 'm')).replace('T', ' ')}(日本時間)  {dict(M5='5分足', M15='15分足')[tf]}の{y['name']}", fontsize=13, x=.01, ha="left")
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}.png"; fig.savefig(p); plt.close(fig); assert p.stat().st_size <= 300_000, p.stat().st_size


if __name__ == "__main__":
    m1, _c, d = A.load(); m = B.arrays(m1); Y = T.rows(); R = T.read_tab("step_bt_tri.csv.gz").set_index("id", drop=False)
    for n, i in enumerate(np.random.RandomState(20270115).choice(len(Y), 6, replace=False), 1):
        r = R.loc[Y[i]["id"]].to_dict(); r["entry_px"] = float(r["entry_px"]); draw(d, m, Y[i], r, f"BT_{n:02d}"); print(n, r["id"])
