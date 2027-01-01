"""実験。観測専用 / READY通知不可 / 売買未使用。手順BV の絵 6 枚(違いの中から、種 20270117)。行の時刻(入る時刻)より後の足は描かない。
損切りを描く絵の見出しは scripts/picture_gate。python -B step_bv_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
_sp = importlib.util.spec_from_file_location("v7bvc", HERE / "code/step_bv_check.py")
V = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(V)
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as gate  # noqa: E402
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
np, pd, TAB, rd = V.np, V.pd, V.TAB, V.read_csv
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
OUT = ROOT / "docs/research/v7_scenes/step_bv"; JST = np.timedelta64(9, "h")


def panel(ax, b, ln, T, a, title):
    n = V.n_at(b, T); o, h, l, c, e = (b[k][a:n] for k in ("o", "h", "l", "c", "end"))
    for i in range(len(o)):
        col = "#e0524a" if c[i] >= o[i] else "#3b6fd1"; ax.plot([i, i], [l[i], h[i]], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), .002), color=col))
    lv = ln.at(np.searchsorted(ln.b["end"], e, "left")) * np.ones(len(e)); ax.plot(range(len(e)), lv, color="#444444", lw=1.4, label="行の線")
    tk = list(range(0, len(o), max(1, len(o) // 6))); ax.set_xticks(tk)
    ax.set_xticklabels([str(np.datetime64(e[i] + JST, "m"))[5:].replace("T", " ") for i in tk], fontsize=8)
    ax.set_title(title + "(時刻は足の終わり・日本時間)", fontsize=11, loc="left"); ax.grid(alpha=.25); ax.set_xlim(-1, len(o) + 2); ax.ticklabel_format(axis="y", useOffset=False)
    return lv, e


def mark(ax, e, t, y, word, col, dy):
    i = int(np.searchsorted(e, np.datetime64(t, "ns"), "left"))
    if i < len(e) and e[i] == np.datetime64(t, "ns"):
        ax.annotate(word, (i, y[i]), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=10, color=col, arrowprops=dict(arrowstyle="->", color=col))


def main():
    B = V.all_bars(V.minutes()); b5 = B["M5"]
    S = {r["id"]: r for r in V.scene_inputs()}; M = {r["id"]: r for r in V.main_inputs()}
    D = rd(TAB / "step_bv_diff.csv.gz"); mine = rd(TAB / "step_bv_rows.csv.gz").set_index("id"); mm = rd(TAB / "step_bv_main.csv.gz").set_index("id")
    bb = rd(TAB / "step_bb_royal_rows.csv.gz", usecols=["id", "brk_t", "confirm_t", "touch_t", "back_t"]).set_index("id")
    P = rd(TAB / "step_bp_main.csv").set_index("id")
    want = [("K24", "bm2(今の列)", "×", "ア"), ("K24", "bm2(今の列)", "○", "未確認"), ("K28", "royal=bm2", "○", "ウ"), ("K43", "royal=bm2", "○", "ウ"), ("K53", "bm2", "×", "ウ"), ("K54", "bm2", "○", "ウ")]
    rs = np.random.RandomState(20270117); OUT.mkdir(parents=True, exist_ok=True)
    for no, (item, table, cur, cls) in enumerate(want, 1):
        q = D[(D["item"] == item) & (D["table"] == table) & (D.current == cur) & (D.cls == cls) & ~D.id.str.startswith("BL")]; x = q.iloc[rs.randint(len(q))]; i = x.id
        main_ = item in ("K53", "K54"); r = M[i] if main_ else S[i]; T = np.datetime64(r["time"], "ns"); sg = r["sg"]; ln = V.line_of(B, r); y = bb.loc[i]
        fig = plt.figure(figsize=(16, 9), dpi=72); a5 = fig.add_axes([.045, .53, .65, .40]); a2 = fig.add_axes([.045, .06, .65, .39])
        n5 = V.n_at(b5, T); ib = int(np.searchsorted(b5["end"], np.datetime64(y.brk_t, "ns"), "left"))
        lv, e = panel(a5, b5, ln, T, max(min(ib - 25, n5 - 70), n5 - 200), "5分足")
        low = (b5["l"] if sg > 0 else b5["h"])[n5 - len(e):n5]
        n = V.n_at(ln.b, T); lv2, e2 = panel(a2, ln.b, ln, T, max(n - 70, 0), dict(M5="5分足(線の足)", M15="15分足(線の足)", H1="1時間足(線の足)", H4="4時間足(線の足)")[r["tf"]])
        lines = [f"{item}   今の表: {x.current}   別の目: {x.mine}   分け: {x.cls}", f"今の表の列: {table}", ""]
        why = x.why; lines += [why[k:k + 26] for k in range(0, len(why), 26)] + [""]
        if not main_:
            for t, word, col, dy in ((y.brk_t, "今:抜けた足", "#6a1b9a", 28), (y.confirm_t, "今:確かめ", "#00695c", -34), (y.touch_t, "今:戻り", "#b35c00", 44), (y.back_t, "今:返し=行", "black", -50)):
                mark(a5, e, t, low, word, col, dy * sg)
            m = mine.loc[i]
        if item == "K24":
            lo, hi = float(m.k24_zone_lo), float(m.k24_zone_hi); a5.axhspan(lo, hi, color="#999999", alpha=.25, label="私の帯(±0.25×15分ATR)")
            if m.k24_sign_t: mark(a5, e, m.k24_sign_t.replace(" ", "T"), (b5["h"] if sg > 0 else b5["l"])[n5 - len(e):n5], "私:反転の足", "#c62828", 24 * sg)
            lines += [f"私: 届いた足 {m.k24_reach_t[5:]}(UTC)", f"    反転の足 {m.k24_sign} {m.k24_sign_t[5:]}"]
        if item == "K28":
            atr = ln.b["atr"][max(n - 70, 0):n]; a2.plot(range(len(e2)), lv2 + sg * 0.3 * atr, color="#c62828", ls="--", lw=1, label="線の先 0.3×線の足ATR")
            lines += ["私の○の条件(線の足):", "赤い点線より先で引け、", "次の足も抜けの色", f"別案(5分ATR) {m.k28_alt_atr5} / 次は線の先でよい {m.k28_alt_close}"]
        if item == "K43":
            if m.k43_break_t: mark(a2, e2, m.k43_break_t.replace(" ", "T"), (ln.b["h"] if sg > 0 else ln.b["l"])[max(n - 70, 0):n], "私:抜け", "#c62828", 22 * sg)
            lines += [f"私: 抜け {m.k43_break_t[5:]}(UTC)", f"戻り {m.k43_returns} 回 / 深さ {m.k43_depth_atr or '-'} ATR", f"反発 {m.k43_bounce} / {m.entry_strategy_bv}"]
        if main_:
            z = mm.loc[i]; p = P.loc[i]; E, stop, tp = float(p["入る値段"]), float(p["損切り"]), float(p["利確"])
            for ax in (a5, a2):
                ax.axhline(E, color="black", ls="-.", lw=1, label=f"入る値段 {E:.3f}"); ax.axhline(stop, color="#c62828", lw=1.3, label=f"損切り {stop:.3f}")
                if z.dow_px: ax.axhline(float(z.dow_px), color="#b35c00", ls=":", lw=1.3, label=f"私の直近の押し/戻り {float(z.dow_px):.3f}")
            if item == "K53" and r["type"] in ("2", "3"): a2.axhline(float(r["b_px"]), color="#6a1b9a", ls="--", lw=1.2, label=f"今: 2つ目の山(底) {float(r['b_px']):.3f}")
            if item == "K54" and z.k54_swing_t == "":
                sw = b5["l" if sg > 0 else "h"]; want_px = stop + sg * 0.01
                hit = [j for j in range(n5 - len(e), n5 - 2) if abs(sw[j] - want_px) < 0.0015]
                if hit: mark(a5, e, b5["end"][hit[-1]], (b5["l"] if sg > 0 else b5["h"])[n5 - len(e):n5], "同じ値が並ぶ谷(山)", "#c62828", -30 * sg)
            lines += [f"指す形(私): {z.k53_need}", f"線(入る時刻) {z.line_px_at_entry}", gate.headline(sg, E, stop, tp)]
        a5.legend(fontsize=9, loc="best"); a2.legend(fontsize=9, loc="best")
        for k, t in enumerate(lines): fig.text(.715, .91 - k * .032, t, fontsize=12, color="#d00000" if t.startswith("見送り") else "black")
        fig.suptitle(f"BV_{no:02d}  {i}  {'買い' if sg > 0 else '売り'}  {str(np.datetime64(T + JST, 'm')).replace('T', ' ')}(日本時間)", fontsize=13, x=.01, ha="left")
        path = OUT / f"BV_{no:02d}.png"; fig.savefig(path); plt.close(fig); assert path.stat().st_size <= 300_000, path.stat().st_size
        print(no, i, item)


if __name__ == "__main__":
    main()
