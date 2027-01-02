"""EXPERIMENT (実験). 12 charts per scale (seeded, not by result) + summary. python -B pics6.py D|B|S|sum"""
from run6 import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

OUT = ROOT / "docs/research/round151/v6"
BANNER = "観測専用 / READY通知不可 / 売買未使用　【実験】"
TF = {"D": "日足", "H4": "4時間足", "H1": "1時間足", "M15": "15分足", "M5": "5分足"}
SC = {"D": "版5の形（日足→1時間足）", "B": "大きい波（4時間足→15分足）", "S": "小さい波（1時間足→5分足）"}
NAME = {"x1": "①で全部", "x2": "②で全部", "x3": "半分ずつ"}


def candles(ax, o, h, l, c):
    k = np.arange(len(o)); up = c >= o
    ax.vlines(k, l, h, color="#444", lw=.8)
    ax.bar(k[up], np.maximum(c - o, (h - l).mean() * .03)[up], .7, o[up], color="white", edgecolor="#333", lw=.6)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444", lw=0)
    ax.grid(alpha=.25)


def ticks(ax, start, n=8):
    t = pd.DatetimeIndex(start) + JST
    ix = range(0, len(t), max(1, len(t) // n))
    ax.set_xticks(list(ix), [f"{t[i].month}/{t[i].day} {t[i].hour}時" for i in ix], fontsize=8)


def chart(W, x, vers, path, title, note=None):
    s = x["s"]; cfg = W.W["cfg"]
    L, P = W.W["B"][cfg["L"]], W.W["B"][cfg["P"]]
    res = {m_: W.walk(s, x["m5"], x["entry"], x["stop"], x["T1"], x["T2"], m_) for m_ in EXITS}
    entry, stop, T1, T2, neck, A_, B_ = (s * x[k] for k in ("entry", "stop", "T1", "T2", "neck", "L", "H"))
    pt = P["start"]
    ex_t = {m_: W.M.t[res[m_][1]] for m_ in EXITS}
    fig = plt.figure(figsize=(12, 14), dpi=68)
    fig.text(.5, .994, BANNER, ha="center", va="top", fontsize=15, color="#a00000")
    side = "買い" if s > 0 else "売り"
    typ = "抜けの次で入る" if x["v"] == "E-break" else "戻りを待って入る"
    flt = "" if cfg["filt"] is None else ("　上の足の向き：合う" if x["trend_ok"] else "　上の足の向き：合わない")
    fig.text(.5, .972, f"{title}　{jst(x['when'])[:16]} {side}　{typ}　版 {vers}{flt}", ha="center", va="top", fontsize=15)
    skip = "" if x["rr"] >= 2 else "　※2未満：見送る版では入らない"
    if note is not None: skip = note
    fig.text(.5, .952, f"入る {entry:.2f}　損切り {stop:.2f}（-{(x['entry'] - x['stop']) * 100:.0f}）　利確① {T1:.2f}（+{(x['T1'] - x['entry']) * 100:.0f}）　利確② {T2:.2f}　利益÷損 {x['rr']:.1f}{skip}", ha="center", va="top", fontsize=12)
    fig.text(.5, .933, "結果： " + "　/　".join(f"{NAME[m_]} {res[m_][0]:+.0f} pips" for m_ in EXITS), ha="center", va="top", fontsize=14,
             color="#006600" if res["x1"][0] > 0 else "#b00000")
    # 1 leg timeframe (up to the decision)
    ax = fig.add_axes([.07, .665, .88, .235])
    d_now = int(np.searchsorted(L["end"], np.datetime64(x["T"]), side="right"))
    a, b = max(0, x["iL"] - 15), d_now
    candles(ax, *(L[k][a:b] for k in "ohlc"))
    ax.annotate("", (x["iH"] - a, B_), (x["iL"] - a, A_), arrowprops=dict(arrowstyle="-|>", lw=2.5, color="#0044dd"))
    for r in (.382, .618, .786):
        y = B_ - (B_ - A_) * r
        ax.plot([x["iH"] - a, b - a + 1], [y, y], color="#b06000", ls="--", lw=1); ax.text(b - a + 1, y, f"{r * 100:.1f}%", fontsize=9, color="#8a4a00", va="center")
    ax.set_title(f"① {TF[cfg['L']]}：測る波 {A_:.2f} → {B_:.2f}（判断した時まで）", fontsize=12)
    ticks(ax, L["start"][a:b]); ax.set_xlim(-1, b - a + 6)
    # 2 pattern timeframe (up to the entry)
    ax = fig.add_axes([.07, .355, .88, .275])
    i_in = x["i"] + 1
    a = max(0, x["lows"][0] - 30); b = i_in
    candles(ax, *(P[k][a:b] for k in "ohlc"))
    for n, q in enumerate(x["lows"], 1):
        y = P["l"][q] if s > 0 else P["h"][q]
        ax.plot(q - a, y, "o", ms=13, mfc="none", mec="#0044dd", mew=2.2)
        ax.annotate(f"{'底' if s > 0 else '天井'}{n} {y:.2f}", (q - a, y), (0, -17 if s > 0 else 11), textcoords="offset points", ha="center", fontsize=10, color="#0044dd")
    w = b - a
    ax.plot([x["nb"] - a, w + w * .08], [neck, neck], color="#d07000", lw=1.8); ax.text(x["nb"] - a, neck, f"首の線 {neck:.2f}", color="#d07000", fontsize=11, va="bottom")
    ax.plot(x["brk"] - a, P["c"][x["brk"]], "D", ms=8, mfc="none", mec="#d07000", mew=2)
    ax.plot(w, entry, ">" if s > 0 else "<", ms=11, color="#0044dd", zorder=6); ax.text(w + w * .015, entry, " 入る", color="#0044dd", fontsize=11, va="center")
    ax.plot([w, w * 1.08], [stop, stop], color="#d00000", lw=2); ax.text(w * 1.085, stop, "損切り", color="#d00000", fontsize=10, va="center")
    ax.set_title(f"② {TF[cfg['P']]}：形と入る所（日本時間。印は全部、機械が出した値）", fontsize=12)
    ticks(ax, pt[a:b]); ax.set_xlim(-2, w * 1.16 + 2)
    # 3 outcome
    ax = fig.add_axes([.07, .04, .88, .275])
    last = max(int(np.searchsorted(pt, ex_t[m_], side="right")) - 1 for m_ in EXITS)
    a, b = max(0, i_in - 20), min(len(pt), last + 12)
    f = max(1, int(np.ceil((b - a) / 200)))
    idx = np.arange(a, b, f)
    o, c = P["o"][idx], P["c"][np.minimum(idx + f, b) - 1]
    h, l = np.maximum.reduceat(P["h"][a:b], idx - a), np.minimum.reduceat(P["l"][a:b], idx - a)
    candles(ax, o, h, l, c)
    q0 = (i_in - a) / f
    ax.axvline(q0 - .5, color="#d00000", lw=1, ls=":")
    lo, hi = min(l.min(), stop, T1), max(h.max(), stop, T1); pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad)
    for y, col, lab, ls in ((entry, "#0044dd", "入る", "-"), (stop, "#d00000", "損切り", "-"), (T1, "#008a00", "利確①", "-"), (T2, "#008a00", "利確②", "--")):
        if lo - pad <= y <= hi + pad:
            ax.plot([q0, len(idx)], [y, y], color=col, lw=1.6, ls=ls); ax.text(len(idx), y, f" {lab}", color=col, fontsize=10, va="center")
        else: ax.text(.99, .96 if y > hi else .04, f"{lab} {y:.2f} は枠の外", transform=ax.transAxes, ha="right", va="top" if y > hi else "bottom", fontsize=10, color=col)
    k, how = (int(np.searchsorted(pt, ex_t["x1"], side="right")) - 1 - a) / f, res["x1"][2]
    y = T1 if how == "target" else stop if how == "stop" else c[min(int(k), len(c) - 1)]
    ax.plot(int(k), y, "*" if how == "target" else "X", ms=15, color="#e0a000" if how == "target" else "#d00000", mec="#000", zorder=7)
    ax.set_title("③ その後（①で全部の時の出口に印）" + (f"　※1本＝{TF[cfg['P']]}{f}本分" if f > 1 else ""), fontsize=12)
    ticks(ax, pt[idx]); ax.set_xlim(-2, len(idx) + 10)
    fig.savefig(path, pil_kwargs=dict(optimize=True)); plt.close(fig)


def one(sc):
    W = World(sc)
    t = pd.read_csv(TAB / f"trades_{sc}.csv")
    keys = {}
    for r in t.itertuples():
        keys.setdefault((r.entry_jst, 1 if r.side == "buy" else -1, r.entry_type), set()).update(r.version.split("+"))
    ks = sorted(keys)
    pick = np.sort(np.random.default_rng(SEED).choice(len(ks), min(12, len(ks)), replace=False))
    print(sc, "unique traded signals", len(ks), "charts", len(pick))
    for n, q in enumerate(pick, 1):
        when, s, et = ks[q]; vers = keys[ks[q]]
        x = next(u for u in W.sig["S" if "S" in vers else "H"] if u["v"] == et and u["s"] == s and jst(u["when"]) == when)
        name = f"{sc}_{n:02d}_{when[:10]}_{'buy' if s > 0 else 'sell'}_{et[2:]}.png"
        chart(W, x, "・".join(sorted(vers, reverse=True)), OUT / name, f"{sc}-{n}　{SC[sc]}")
        print(name)


def summary():
    r = pd.concat([pd.read_csv(TAB / f"results_{sc}.csv") for sc in "DBS"])
    r = r[(r["exit"] == "x1") & (r["filter"] == "none")]
    fig = plt.figure(figsize=(14, 10), dpi=75)
    fig.text(.5, .985, BANNER, ha="center", va="top", fontsize=15, color="#a00000")
    fig.text(.5, .95, "版6 まとめ（①で全部・向きの絞りなし）　2022-02-11〜2024-01-31 ドル円。合否の判定ではない", ha="center", va="top", fontsize=16)
    y = .89
    for sc in "DBS":
        fig.text(.02, y, SC[sc] + ("　目標：週1回" if sc != "S" else "　目標：1日数回"), fontsize=14); y -= .033
        for u in r[r.scale == sc].itertuples():
            nm = f"　{ {'E-break': '抜けの次', 'E-retest': '戻り'}[u.entry]} 版{u.version} {'2未満は見送り' if u.K56 == 'skip' else '見送りなし'}"
            txt = f"{nm}：0回" if u.trades == 0 else f"{nm}：{u.trades:.0f}回 {u.wins:.0f}勝{u.losses:.0f}敗 勝率{u.win_pct:.0f}% {u.net_pips:+.0f} pips（{u.yen:+,.0f}円） 上位5回抜き{u.without_best5:+.0f} 週{u.per_week:.2f}回 p={u.p:.2f}"
            fig.text(.03, y, txt, fontsize=11.5, color="#555" if u.trades == 0 else "#006600" if u.net_pips > 0 else "#b00000"); y -= .027
        y -= .02
    fig.savefig(OUT / "summary.png"); plt.close(fig)


if __name__ == "__main__":
    summary() if sys.argv[1] == "sum" else one(sys.argv[1])
