"""python -B draw.py TMPDIR A B : sheets for trades A..B-1 (time order) from TMPDIR/bundle.pkl (made by prep.py).
python -B draw.py TMPDIR contact : contact sheets (top panels only). Pictures only; no rule is changed. 実験."""
import pickle, sys
from io import BytesIO
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
OUT = ROOT / "docs/research/v3_review"
import numpy as np                                        # noqa: E402
import pandas as pd                                       # noqa: E402
import matplotlib; matplotlib.use("Agg")                   # noqa: E402,E702
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib import font_manager as fm                  # noqa: E402
from matplotlib.collections import LineCollection, PatchCollection   # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
JST = pd.Timedelta("9h"); H = pd.Timedelta("1h"); Z = .03
C_LINE, C_STOP, C_TGT, C_R = "#0044dd", "#c00000", "#8a6d00", "#1d8a1d"
FOOT = "【実験・負けた回の見直し】観測専用 / READY通知不可 / 売買未使用"
JP = {"BIG": "大きい波", "SMALL": "小さい波", "buy": "買い", "sell": "売り", "flip": "レジサポ転換", "pattern": "型(首の線)",
      "Tokyo": "東京", "London": "ロンドン", "NY": "NY"}


def candles(ax, w):
    o, h, l, c = (w[k].values for k in "ohlc")
    col = np.where(c >= o, "#1a9b8a", "#e04848")
    ax.add_collection(LineCollection([[(k, l[k]), (k, h[k])] for k in range(len(w))], colors=col, linewidths=1))
    ax.add_collection(PatchCollection([plt.Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .002)) for k in range(len(w))],
                                      facecolors=col, edgecolors="none"))


def ticks(ax, w, count, fs):
    n = len(w); step = max(1, n // count)
    ax.set_xticks(range(0, n - step // 3, step))
    ax.set_xticklabels([f"{t.month}/{t.day}\n{t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[:n - step // 3:step]], fontsize=fs)
    ax.tick_params(axis="y", labelsize=fs); ax.grid(alpha=.25)


def labels(ax, lab, right, ylo, yhi, fs, gap):
    """price labels right of the axes, pushed apart so they never overlap."""
    idx = np.argsort([v for v, _, _ in lab]); span = yhi - ylo
    lo, hi = ylo + .04 * span, yhi - .04 * span
    pos = np.clip([lab[i][0] for i in idx], lo, hi)
    for _ in range(600):
        for q in range(1, len(pos)):
            x = gap * span - (pos[q] - pos[q - 1])
            if x > 1e-12: pos[q - 1] -= x / 2; pos[q] += x / 2
        pos = np.clip(pos, lo, hi)
    tx = right + .035 * (right + 2)
    for i, y in zip(idx, pos):
        v, txt, col = lab[i]
        ax.plot([right, tx - .1 * (tx - right)], [min(max(v, ylo), yhi), y], color=col, lw=1, clip_on=False)
        ax.text(tx, y, txt, fontsize=fs, color=col, va="center", clip_on=False)


def m5_window(t, M5):
    end = M5.end.values
    ei = int(np.searchsorted(end, np.datetime64(pd.Timestamp(t["time_utc"])), "right"))
    xt = pd.Timestamp(t["exit_time_utc"])
    xi = int(np.searchsorted(end, np.datetime64(xt), "right"))
    brk = t["brk"]
    z_t = max(xt + 4 * H, pd.Timestamp(t["time_utc"]) + 8 * H)
    a = max(0, int(np.searchsorted(M5.t.values, np.datetime64(M5.t.iat[brk] - 3 * H), "left")))
    z = min(len(M5), int(np.searchsorted(end, np.datetime64(z_t), "right")) + 1)
    return a, z, ei, xi


def panel_m5(ax, t, M5, fs=15, small=False):
    a, z, ei, xi = m5_window(t, M5)
    w = M5.iloc[a:z].reset_index(drop=True); n = len(w); sg = t["sg"]; buy = sg > 0
    right = n + max(2, n // 40)
    e, L, stop, tgt, r1 = t["entry_fill"], t["line"], t["stop"], t["target1"], t["plus1R"]
    vals = [w.l.min(), w.h.max(), stop, tgt, r1, L - Z, L + Z, e]
    lo, hi = min(vals), max(vals); span = hi - lo
    ylo, yhi = lo - .09 * span, hi + .09 * span
    ax.set_ylim(ylo, yhi); ax.set_xlim(-1.5, right)
    k_e = ei - a
    ax.axvspan(k_e - .5, right, color="#888888", alpha=.09, lw=0)
    ax.axhspan(L - Z, L + Z, color=C_LINE, alpha=.11)
    ax.hlines(L, -1.5, right, color=C_LINE, lw=1.8)
    ax.axvspan(t["brk"] - a - .5, t["brk"] - a + .5, color="#7a00cc", alpha=.28, lw=0)
    ax.axvspan(t["sign_bar"] - a - .5, t["sign_bar"] - a + .5, color="#ffb000", alpha=.40, lw=0)
    candles(ax, w)
    ax.axvline(k_e - .5, color="black", lw=1.4)
    ax.hlines(stop, -1.5, right, color=C_STOP, lw=2.2, ls=(0, (7, 3)))
    ax.hlines(tgt, -1.5, right, color=C_TGT, lw=2.4, ls="-.")
    ax.hlines(r1, -1.5, right, color=C_R, lw=1.1)
    ax.plot(k_e, e, "*", ms=22 if not small else 19, color="black", zorder=8)
    k_x = xi - a
    ax.plot(k_x, t["exit_price"], "X", ms=17, color="#ff00aa", mec="black", mew=1, zorder=9)
    tx = pd.Timestamp(t["exit_time_utc"]) + JST
    # exit time: nearest spot where the box covers no candle, no level line and no marker
    pos_ = ax.get_position(); fw, fh = ax.figure.get_size_inches()
    bw = 12.0 * fs / 72 / (pos_.width * fw) * (right + 1.5); bh = 1.9 * fs / 72 / (pos_.height * fh) * (yhi - ylo)
    hs, ls_ = w.h.values, w.l.values
    levels = [stop, tgt, r1, L]
    best = None
    for x0 in np.linspace(-1, right - bw - .5, 90):
        k0, k1 = max(0, int(x0) - 1), min(n, int(x0 + bw) + 2)
        for y0 in np.linspace(ylo + .02 * (yhi - ylo), yhi - bh - .02 * (yhi - ylo), 60):
            y1 = y0 + bh
            if k1 > k0 and np.any((ls_[k0:k1] <= y1) & (hs[k0:k1] >= y0)): continue
            if any(y0 <= v <= y1 for v in levels): continue
            if x0 - 1 <= k_e <= x0 + bw + 1 and y0 - bh <= e <= y1 + bh: continue
            dist = ((x0 + bw / 2 - k_x) / (right + 1.5)) ** 2 + ((y0 + bh / 2 - t["exit_price"]) / (yhi - ylo)) ** 2
            if best is None or dist < best[0]: best = (dist, x0 + bw / 2, y0 + bh / 2)
    assert best is not None, t["name"]
    ax.annotate(f"×出口 {tx.month}/{tx.day} {tx.hour:02d}:{tx.minute:02d}", (k_x, t["exit_price"]), xytext=(best[1], best[2]),
                ha="center", va="center", fontsize=fs, zorder=10, bbox=dict(fc="white", ec="#ff00aa", pad=2),
                arrowprops=dict(arrowstyle="-", color="#ff00aa"))
    trans = ax.get_xaxis_transform()
    fx = (k_e - .5 + 1.5) / (right + 1.5)
    ax.text(k_e - .5, 1.008, "入る前 ◀ ", transform=trans, ha="right", va="bottom", fontsize=fs)
    ax.text(k_e - .5, 1.008, " ▶ 入った後", transform=trans, ha="left", va="bottom", fontsize=fs)
    ticks(ax, w, 9, fs - 2)
    lab = [(L, f"線 {L:.3f}(帯±3)", C_LINE), (e, f"★入 {e:.3f}", "black"), (stop, f"損切り {stop:.3f}", C_STOP),
           (tgt, f"利確1 {tgt:.3f}", C_TGT), (r1, f"+1R {r1:.3f}", C_R)]
    labels(ax, lab, right, ylo, yhi, fs - 1, .062 if not small else .085)
    return fx


def panel_h1(ax, t, H1):
    sg = t["sg"]; buy = sg > 0
    et = pd.Timestamp(t["time_utc"]) + JST
    ei = int(np.searchsorted(H1.t.values, np.datetime64(et), "right")) - 1
    a, z = max(0, ei - 72), min(len(H1), ei + 25)
    w = H1.iloc[a:z].reset_index(drop=True); n = len(w); right = n + 2
    k_e = ei - a
    starts = w.t.values

    def pos(when):
        return int(np.searchsorted(starts, np.datetime64(when), "right")) - 1
    S, F, pb, L = t["legS"], t["legF"], t["pb"], t["line"]
    vals = [w.l.min(), w.h.max(), L] + ([F] if t["legF_t"] >= w.t.iat[0] else []) + ([pb] if t["pb_t"] >= w.t.iat[0] else [])
    lo, hi = min(vals), max(vals); span = hi - lo
    ylo, yhi = lo - .12 * span, hi + .12 * span
    ax.set_ylim(ylo, yhi); ax.set_xlim(-1, right)
    ax.axvspan(k_e - .5, right, color="#888888", alpha=.11, lw=0)
    candles(ax, w)
    ax.axvline(k_e - .5, color="black", lw=1.2)
    notes = []
    xS, xF, xP = pos(t["legS_t"]), pos(t["legF_t"]), pos(t["pb_t"])
    hours = lambda a_, b_: max(1, int(np.searchsorted(H1.t.values, np.datetime64(b_), "right") - np.searchsorted(H1.t.values, np.datetime64(a_), "right")))
    if xS >= 0:
        ax.plot([xS, xF], [S, F], color="black", lw=2.2)
        inS = ylo <= S <= yhi
        if inS:
            ax.plot(xS, S, "s", ms=9, color="black")
            ax.annotate("波の始まり", (xS, S), xytext=(6, -12 if buy else 12), textcoords="offset points", fontsize=14, va="top" if buy else "bottom")
        else:
            notes.append(f"波の始まり {S:.2f} は図の{'下' if buy else '上'}の外")
    else:                                                  # start is left of the picture: draw the part inside
        total = hours(t["legS_t"], t["legF_t"]); inside = xF + 1
        if xF >= 0:
            y0 = F - (F - S) * min(1.0, inside / total)
            ax.plot([0, xF], [y0, F], color="black", lw=2.2)
        s_t = t["legS_t"]
        notes.append(f"波の始まり {S:.2f}({s_t.month}/{s_t.day})は図の左の外")
    if xF >= 0:
        ax.plot(xF, F, "s", ms=9, color="black")
        ax.annotate("波の端", (xF, F), xytext=(0, 9 if buy else -9), textcoords="offset points", ha="center", va="bottom" if buy else "top", fontsize=14)
        if xP >= 0:
            ax.plot([xF, xP], [F, pb], color="black", lw=2.2, ls="--")
    else:
        notes.append(f"波の端 {F:.2f} も図の左の外")
    if xP >= 0:
        ax.plot(xP, pb, "o", ms=13, mfc="none", mec="black", mew=2.4)
        ax.annotate("戻りの先", (xP, pb), xytext=(-10, -12 if buy else 12), textcoords="offset points", ha="right", va="top" if buy else "bottom", fontsize=14,
                    bbox=dict(fc="white", ec="none", alpha=.8, pad=1))
    else:
        notes.append(f"戻りの先 {pb:.2f} も図の左の外")
    xq = max(0, pos(t["line_t"]))
    ax.hlines(L, xq, right, color=C_LINE, lw=2)
    ax.plot(k_e, t["entry_fill"], "*", ms=19, color="black", zorder=8)
    labels(ax, [(L, f"入る線 {L:.3f}", C_LINE), (t["entry_fill"], f"★入 {t['entry_fill']:.3f}", "black")], right, ylo, yhi, 14, .095)
    ticks(ax, w, 9, 12)
    ax.set_title("1時間足(入る3日前〜1日後。灰色=入った後)" + (" / " + " / ".join(notes) if notes else ""), fontsize=16, loc="left")


def pp(v):
    return "データなし" if v == "" or (isinstance(v, float) and np.isnan(v)) else f"{v:+.1f}pips"


def sheet(t, M5, H1):
    fig = plt.figure(figsize=(25, 16.5))
    ax = fig.add_axes([.035, .445, .635, .420]); ax2 = fig.add_axes([.035, .085, .635, .290])
    panel_m5(ax, t, M5)
    panel_h1(ax2, t, H1)
    res = "負け" if t["result"] == "loss" else "勝ち"
    fig.text(.015, .975, f"{t['name']}({res})  {JP[t['size']]}・{JP[t['side']]}・{JP[t['type']]}   入った時 {t['time_jst']}(日本時間)",
             fontsize=23, fontweight="bold", va="center")
    fig.text(.015, .942, f"損切り {t['stop_pips']}pips / RR {t['rr']} / 結果 XA(利確1まで) {t['XA_pips']:+.1f}pips ・ XB(+1Rで利確) {t['XB_pips']:+.1f}pips "
             f"/ 出口まで {t['minutes_to_exit']}分 / 出口 {t['exit_time_jst']} {'損切り' if t['XA_reason'] == 'stop' else '利確1'}", fontsize=18, va="center")
    side = "足は売値(Bid)。買いは Ask で入るので★が足より少し上になることがある。" if t["sg"] > 0 else \
        "足は売値(Bid)。売りの損切り・利確は買値(Ask)で当たるので、×印が足と少しずれることがある。"
    fig.text(.035, .897, f"5分足  紫=線を抜けた足  橙=反転の足  ★=入る  ×印=出口  赤点線=損切り  金=利確1  細い緑=+1R  / {side}", fontsize=14, va="center")
    y = [.865]

    def put(s, fs=17, dy=.029, bold=False, col="black"):
        fig.text(.775, y[0], s, fontsize=fs, va="top", fontweight="bold" if bold else "normal", color=col); y[0] -= dy
    put("数字(入る値段から、入った向き)", bold=True)
    until = "損切りまで" if t["XA_reason"] == "stop" else "利確まで"
    put(f"{until}の一番の含み益")
    put(f"   {t['mfe_pips_before_exit']}pips({t['mfe_R']}R)")
    put("一番の逆行")
    put(f"   出口まで {t['mae_pips_until_exit']}pips")
    put(f"   24時間内 {t['mae_pips_24h']}pips")
    y[0] -= .01
    put("入った後の値段", bold=True)
    put(f"   1時間後  {pp(t['after_1h_pips'])}")
    put(f"   4時間後  {pp(t['after_4h_pips'])}")
    put(f"   24時間後 {pp(t['after_24h_pips'])}")
    if t["result"] == "loss":
        put("損切りの後24時間内に")
        put(f"   +1R より先: {'行った' if t['later24h_plus1R'] == 1 else '行かない'}")
        put(f"   利確1 より先: {'行った' if t['later24h_target1'] == 1 else '行かない'}")
    y[0] -= .01
    put("入る時", bold=True)
    put(f"スプレッド {t['spread_pips']}pips")
    put(f"5分足ATR(14) {t['m5_atr_pips']}pips")
    put(f"損切り ÷ 5分足ATR = {t['stop_over_m5_atr']}")
    put(f"1時間足ATR {t['h1_atr_pips']}pips")
    put(f"反転の足の実体 ÷ 5分足ATR = {t['sign_body_over_m5_atr']}")
    put(f"足の名前(K41): {t['k41_name']}")
    put(f"線で止まった回数(K36): {t['k36_held']}回")
    put(f"時間帯: {JP[t['session']]}")
    fig.text(.015, .020, FOOT, fontsize=17)
    fig.savefig(OUT / f"{t['name']}.png", dpi=80); plt.close(fig)


def contact(trades, M5):
    from PIL import Image
    def tile(t):
        fig = plt.figure(figsize=(14, 8), dpi=100)
        ax = fig.add_axes([.06, .10, .77, .76])
        panel_m5(ax, t, M5, fs=15, small=True)
        fig.text(.012, .965, f"{t['name']}  {JP[t['size']]}・{JP[t['side']]}  {t['time_jst']}", fontsize=21, fontweight="bold", va="center")
        fig.text(.012, .915, f"損切り{t['stop_pips']}pips  RR{t['rr']}  XA {t['XA_pips']:+.1f}pips  出口まで{t['minutes_to_exit']}分", fontsize=18, va="center")
        b = BytesIO(); fig.savefig(b, format="png", dpi=100); plt.close(fig); b.seek(0)
        return Image.open(b).convert("RGB")

    def page(ts, name, rows):
        W, Hh, head, foot = 1400, 800, 70, 60
        img = Image.new("RGB", (W * 2, head + Hh * rows + foot), "white")
        for k, t in enumerate(ts):
            img.paste(tile(t), (W * (k % 2), head + Hh * (k // 2)))
        fig = plt.figure(figsize=(28, .7), dpi=100); fig.text(.005, .5, name[1], fontsize=26, va="center", fontweight="bold")
        for text, y in ((name[1], 0), (FOOT + "  / 紫=抜けた足 橙=反転の足 ★=入る ×印=出口 灰色=入った後", head + Hh * rows)):
            fig.clear(); fig.set_size_inches(28, .6); fig.text(.005, .5, text, fontsize=26, va="center")
            b = BytesIO(); fig.savefig(b, format="png", dpi=100); b.seek(0); img.paste(Image.open(b).convert("RGB"), (0, y))
        plt.close(fig)
        img.save(OUT / name[0])
    L = [t for t in trades if t["result"] == "loss"]; Wn = [t for t in trades if t["result"] == "win"]
    for p in range(0, len(L), 6):
        ts = L[p:p + 6]
        page(ts, (f"contact_losses_{p // 6 + 1}.png", f"負けた回 {ts[0]['name']}〜{ts[-1]['name']}(5分足だけ)"), 3)
    page(Wn, ("contact_wins.png", f"勝った回 {Wn[0]['name']}〜{Wn[-1]['name']}(5分足だけ)"), (len(Wn) + 1) // 2)


if __name__ == "__main__":
    B = pickle.load(open(Path(sys.argv[1]) / "bundle.pkl", "rb"))
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[2] == "contact":
        contact(B["trades"], B["M5"])
    else:
        for t in B["trades"][int(sys.argv[2]):int(sys.argv[3])]:
            sheet(t, B["M5"], B["H1"]); print(t["name"], flush=True)
