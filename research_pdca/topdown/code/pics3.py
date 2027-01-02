"""EXPERIMENT. One diagnosis picture of the failed must-pass (no outcomes). python -B pics.py"""
from td import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

"""EXPERIMENT (実験). One chart per trade + summary sheet, from the generator's own values. python -B pics3.py"""
from run import *

OUT = ROOT / ("docs/research/round151/v5" if V5 else "docs/research/round151")
BANNER = "観測専用 / READY通知不可 / 売買未使用　【実験】"
NAME = {"x1": "①で全部", "x2": "②で全部", "x3": "半分ずつ"}


def candles(ax, o, h, l, c):
    k = np.arange(len(o)); up = c >= o
    ax.vlines(k, l, h, color="#444", lw=.8)
    ax.bar(k[up], np.maximum(c - o, (h - l).mean() * .03)[up], .7, o[up], color="white", edgecolor="#333", lw=.6)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444", lw=0)
    ax.grid(alpha=.25)


def real(W, tf, s):
    return W.S[1]["b"][tf]


def chart(W, x, vers, path, num):
    s, D, H = x["s"], W.S[1]["b"]["D"], W.S[1]["b"]["H1"]
    res = {m_: W.walk(s, x["m5"], x["entry"], x["stop"], x["T1"], x["T2"], m_) for m_ in EXITS}
    entry, stop, T1, T2, neck, A_, B_ = (s * x[k] for k in ("entry", "stop", "T1", "T2", "neck", "L", "H"))
    td = pd.DatetimeIndex(D["start"]) + JST + pd.Timedelta("3h")
    th = pd.DatetimeIndex(H["start"]) + JST
    fig = plt.figure(figsize=(13, 12), dpi=70)
    fig.text(.5, .992, BANNER, ha="center", va="top", fontsize=15, color="#a00000")
    side = "買い" if s > 0 else "売り"
    typ = "首の線抜けの次で入る(E-break)" if x["v"] == "E-break" else "戻りを待って入る(E-retest)"
    skip = "" if x["rr"] >= 2 else "　※利益÷損が2未満：見送る版では入らない"
    fig.text(.5, .965, f"{num}　{jst(x['when'])[:16]} {side}　{typ}　版 {vers}", ha="center", va="top", fontsize=19)
    fig.text(.5, .938, f"入る {entry:.2f}　損切り {stop:.2f}（-{(x['entry'] - x['stop']) * 100:.0f}）　利確① {T1:.2f}（+{(x['T1'] - x['entry']) * 100:.0f}）　利確② {T2:.2f}　利益÷損 {x['rr']:.1f}{skip}",
             ha="center", va="top", fontsize=13)
    fig.text(.5, .916, "結果： " + "　/　".join(f"{NAME[m_]} {res[m_][0]:+.0f} pips" for m_ in EXITS), ha="center", va="top", fontsize=16,
             color="#006600" if res["x1"][0] > 0 else "#b00000")
    # daily
    ax = fig.add_axes([.07, .62, .90, .245])
    ex_t = pd.Timestamp(W.M.t[res["x2"][1]])
    d_exit = int(np.searchsorted(D["start"], np.datetime64(ex_t), side="right"))
    d_now = int(np.searchsorted(D["end"], np.datetime64(x["T"]), side="right"))
    a, b = max(0, x["iL"] - 15), min(len(D["c"]), d_exit + 8)
    candles(ax, *(D[k][a:b] for k in "ohlc"))
    ax.annotate("", (x["iH"] - a, B_), (x["iL"] - a, A_), arrowprops=dict(arrowstyle="-|>", lw=3, color="#0044dd"))
    for r, ls in ((.382, "--"), (.618, "--"), (.786, ":")):
        y = B_ - (B_ - A_) * r
        ax.plot([x["iH"] - a, b - a], [y, y], color="#b06000", ls=ls, lw=1.2); ax.text(b - a, y, f"{r * 100:.1f}%", fontsize=10, color="#8a4a00", va="center")
    ax.axhspan(*sorted((B_ - (B_ - A_) * .382, B_ - (B_ - A_) * .618)), xmin=(x["iH"] - a) / (b - a), color="#ffb000", alpha=.2)
    ax.axvline(d_now - a - .5, color="#d00000", lw=1.5)
    if d_now - a < b - a: ax.axvspan(d_now - a - .5, b - a, color="#999", alpha=.12)
    ax.set_title(f"日足：測る波 {A_:.2f} → {B_:.2f}（赤い線が判断した時。灰色はその後）", fontsize=13)
    ax.set_xticks(range(0, b - a, 15), [f"{td[a + q].month}/{td[a + q].day}" for q in range(0, b - a, 15)])
    ax.set_xlim(-1, b - a + 4)
    # H1
    ax = fig.add_axes([.07, .05, .90, .52])
    i_in = x["i"] + 1
    iex = {m_: int(np.searchsorted(H["start"], W.M.t[res[m_][1]], side="right")) - 1 for m_ in EXITS}
    a = max(0, x["lows"][0] - 30)
    b = min(len(H["c"]), max(i_in + 30, iex["x2"] + 8, iex["x1"] + 8), i_in + 220)
    candles(ax, *(H[k][a:b] for k in "ohlc"))
    col = "#0044dd"
    for n, q in enumerate(x["lows"], 1):
        y = H["l"][q] if s > 0 else H["h"][q]
        ax.plot(q - a, y, "o", ms=15, mfc="none", mec=col, mew=2.5)
        ax.annotate(f"{'底' if s > 0 else '天井'}{n} {y:.2f}", (q - a, y), (0, -18 if s > 0 else 12), textcoords="offset points", ha="center", fontsize=11, color=col)
    ax.plot([x["nb"] - a, i_in - a + 6], [neck, neck], color="#d07000", lw=2); ax.text(x["nb"] - a, neck, f"首の線 {neck:.2f}", color="#d07000", fontsize=12, va="bottom")
    ax.plot(x["brk"] - a, H["c"][x["brk"]], "D", ms=9, mfc="none", mec="#d07000", mew=2)
    ax.annotate("抜け", (x["brk"] - a, H["c"][x["brk"]]), (-22, 22 * s), textcoords="offset points", fontsize=11, color="#d07000", arrowprops=dict(arrowstyle="->", color="#d07000"))
    if x["touch"] is not None:
        y = H["l"][x["touch"]] if s > 0 else H["h"][x["touch"]]
        ax.annotate("戻り", (x["touch"] - a, y), (-6, -28 * s), textcoords="offset points", fontsize=11, color="#008a00", arrowprops=dict(arrowstyle="->", color="#008a00"))
    ax.axvline(i_in - a - .5, color="#d00000", lw=1, ls=":")
    ax.plot(i_in - a, entry, ">" if s > 0 else "<", ms=13, color="#0044dd", zorder=6); ax.text(i_in - a, entry, "  入る", color="#0044dd", fontsize=12, va="center")
    end = b - a
    for y, c_, lab in ((stop, "#d00000", "損切り"), (T1, "#008a00", "利確①"), (T2, "#008a00", "利確②")):
        ax.plot([i_in - a, end], [y, y], color=c_, lw=1.8, ls="--" if lab == "利確②" else "-")
    lo = min(H["l"][a:b].min(), stop, T1); hi = max(H["h"][a:b].max(), stop, T1); pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    for y, c_, lab in ((stop, "#d00000", "損切り"), (T1, "#008a00", "利確①"), (T2, "#008a00", "利確②")):
        if lo - pad <= y <= hi + pad: ax.text(end, y, f" {lab}", color=c_, fontsize=11, va="center")
        else: ax.text(.99, .97 if y > hi else .03, f"{lab} {y:.2f} は枠の外", transform=ax.transAxes, ha="right", va="top" if y > hi else "bottom", fontsize=11, color=c_)
    q, how = iex["x1"] - a, res["x1"][2]
    if q < end:
        y = T1 if how == "target" else stop if how == "stop" else H["c"][iex["x1"]]
        ax.plot(q, y, "*" if how == "target" else "X", ms=18, color="#e0a000" if how == "target" else "#d00000", mec="#000", zorder=7)
        ax.annotate("届いた" if how == "target" else "損切り" if how == "stop" else "時間切れ", (q, y), (8, 10), textcoords="offset points", fontsize=13)
    ax.set_xticks(range(0, end, 24), [f"{th[a + j].month}/{th[a + j].day}" for j in range(0, end, 24)], fontsize=9)
    ax.set_xlim(-2, end + 9)
    ax.set_title("1時間足（日本時間）。印は全部、機械が出した値", fontsize=13)
    fig.savefig(path, pil_kwargs=dict(optimize=True)); plt.close(fig)
    return res


def main():
    W = World()
    t = pd.read_csv(TAB / "trades.csv")
    keys = {}
    for r in t.itertuples():
        keys.setdefault((r.entry_jst, 1 if r.side == "buy" else -1, r.entry_type), set()).update(r.version.split("+"))
    assert all(sum(v in k for k in keys.values()) <= 30 for v in "SH")
    names = []
    for n, ((when, s, et), vers) in enumerate(sorted(keys.items()), 1):
        x = next(q for q in W.sig["S" if "S" in vers else "H"] if q["v"] == et and q["s"] == s and jst(q["when"]) == when)
        name = f"t{n:02d}_{when[:10]}_{'buy' if s > 0 else 'sell'}_{et[2:]}_{''.join(sorted(vers, reverse=True))}.png"
        chart(W, x, "・".join(sorted(vers, reverse=True)), OUT / name, f"{n}/{len(keys)}")
        names.append(name)
    r = pd.read_csv(TAB / "results.csv")
    fig = plt.figure(figsize=(15, 12), dpi=75)
    fig.text(.5, .99, BANNER, ha="center", va="top", fontsize=15, color="#a00000")
    fig.text(.5, .962, f"まとめ{'（版5）' if V5 else ''}：2022-02-11〜2024-01-31 ドル円（見本を通す判定は「ゆるめた」もの。合格ではない）", ha="center", va="top", fontsize=17)
    y = .925
    for r_ in r.itertuples():
        nm = f"{ {'E-break': '抜けの次', 'E-retest': '戻り'}[r_.entry]} 版{r_.version} {'利益÷損2未満は見送り' if r_.K56 == 'skip' else '見送りなし'} {NAME[r_.exit]}"
        wr = f"勝率{r_.win_pct:.0f}%"
        if r_.trades == 0:
            fig.text(.02, y, f"{nm}：0回（入った所なし）", fontsize=12.5, color="#555")
            y -= .029 if r_.exit != "x3" else .04
            continue
        fig.text(.02, y, f"{nm}：{r_.trades:.0f}回 {r_.wins:.0f}勝{r_.losses:.0f}敗 {wr}　{r_.net_pips:+.0f} pips（{r_.yen:+,.0f}円）　でたらめが同じか上 p={r_.p:.2f}　週 {r_.per_week:.2f}回（目標 週1回）",
                 fontsize=12.5, color="#006600" if r_.net_pips > 0 else "#b00000")
        y -= .029 if r_.exit != "x3" else .04
    ax = fig.add_axes([.07, .04, .9, .2])
    for et, ver, c_ in (("E-break", "S+H", "#555"), ("E-retest", "S", "#0044dd"), ("E-retest", "H", "#d07000")):
        for k, ls in (("skip", "-"), ("no-RR", ":")):
            q = t[(t.entry_type == et) & (t.version == ver) & (t.K56 == k) & (t.exit == "x1")].sort_values("entry_jst")
            ax.step(pd.to_datetime(q.entry_jst), q.pips.cumsum(), where="post", color=c_, ls=ls, label=f"{et} {ver} {k}")
    ax.axhline(0, color="#000", lw=.8); ax.legend(fontsize=10, ncol=3); ax.grid(alpha=.3); ax.set_title("積み上げ pips（①で全部。実線＝見送りあり、点線＝なし）", fontsize=12)
    fig.savefig(OUT / "summary.png"); plt.close(fig)
    print(len(names), *names, sep="\n")


if __name__ == "__main__":
    main()
