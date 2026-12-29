"""python -B draw.py [tags...] : 実験・点検用。直した「戻りの先」と「利確」を1場面1枚に描く。結果は数えない。判断時刻より後は描かない。
場面: item_check と同じ6場面 + seed 20261230 で足した6場面(BIG3・SMALL3、重なりなし)。eye.csv があれば、AIが目で読んだ向きも絵に書く。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import broad                                              # noqa: E402 (scenes_v2 copy)
from broad import np, pd, JST, gen, dow, H                # noqa: E402
import matplotlib.pyplot as plt                           # noqa: E402

OUT = ROOT / "docs/research/scenes_v2"
SEED = 20261230
SAME = dict(BIG=[53, 287, 354], SMALL=[221, 1189, 1467])
FOOT = "【実験・点検用】結果は描いていません / 判断の時刻より後は描いていません　観測専用 / READY通知不可 / 売買未使用"
NAME = dict(W="週足", D="日足", H4="4時間足", H1="1時間足")
DIR = {1: "上", -1: "下", 0: "不明"}
plt.rcParams.update({"font.size": 18})


def candles(ax, x, a, b):
    s = x.iloc[a:b]; k = np.arange(a, a + len(s)); o, h, l, c = (s[q].values for q in "ohlc"); up = c >= o
    ax.vlines(k, l, h, color="#666", lw=1, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#333", lw=.8, zorder=3)
    ax.bar(k[~up], np.maximum(o - c, .004)[~up], .7, c[~up], color="#555", edgecolor="#333", lw=.8, zorder=3)
    ax.set_xlim(a - 1, b + max(3, (b - a) * .03))
    t = x.t; step = max(1, (b - a) // 6)
    long_ = (t.iloc[b-1] - t.iloc[a]).days > 60
    ticks = list(range(a, b, step))
    ax.set_xticks(ticks, [f"{t.iloc[i].year % 100}/{t.iloc[i].month}/{t.iloc[i].day}" if long_ else f"{t.iloc[i].month}/{t.iloc[i].day} {t.iloc[i].hour}時" for i in ticks], fontsize=15)
    ax.grid(axis="y", alpha=.25)


def ylim(ax, x, a, b, extra=()):
    lo, hi = x.l.iloc[a:b].min(), x.h.iloc[a:b].max()
    for v in extra:
        lo, hi = min(lo, v), max(hi, v)
    ax.set_ylim(lo - (hi - lo) * .07, hi + (hi - lo) * .07)


def rlabels(ax, items):
    """labels in the right margin, spread so they never overlap. items = [(y, text, color)]"""
    lo, hi = ax.get_ylim(); hpx = ax.get_position().height * ax.figure.get_figheight() * 72
    items = sorted(items, key=lambda q: q[0]); gap = [(q[1].count("\n") + 1) * 21 / hpx * (hi - lo) for q in items]
    pos = [q[0] for q in items]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i-1] + (gap[i] + gap[i-1]) / 2)
    if pos[-1] + gap[-1] / 2 > hi:
        pos[-1] = hi - gap[-1] / 2
        for i in range(len(pos) - 2, -1, -1):
            pos[i] = min(pos[i], pos[i+1] - (gap[i] + gap[i+1]) / 2)
    tr = ax.get_yaxis_transform()
    for (y, s, col), p in zip(items, pos):
        ax.annotate(s, xy=(1.0, y), xycoords=tr, xytext=(1.025, p), textcoords=tr, va="center", ha="left", fontsize=16, color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=1, relpos=(0, .5), shrinkA=0, shrinkB=0), annotation_clip=False)


def scenes():
    m1 = gen.load_m1()
    broad.CAL = gen.calendar()[["utc", "Event"]]; broad.YL = gen.yields(); broad.CAL_END = broad.CAL.utc.max()
    out = []; rng = np.random.default_rng(SEED)
    for size in ("BIG", "SMALL"):
        X, fun, sc = broad.build(m1, m1.t.iloc[-1] + H("1min"), size)
        C = broad.Ctx(X, size)
        old = pd.read_csv(ROOT / f"research_pdca/broad_scenes/tables/scenes_{size}.csv")
        new = pd.read_csv(HERE / f"tables/scenes_{size}.csv")
        assert len(old) == len(sc) == len(new)
        add = sorted(rng.choice([k for k in range(len(sc)) if k not in SAME[size]], 3, replace=False).tolist())
        for n, k in enumerate(SAME[size] + add, 1):
            s = sc[k]; T = pd.Timestamp(X[C.c["ttf"]].end.iloc[s["i"]])
            cutX = {q: X[q][X[q].end <= T].reset_index(drop=True) for q in ("W", "D", "H4", "H1", "M15", "M5")}
            cutX["atr"] = {q: X["atr"][q][:len(cutX[q])] for q in X["atr"]}
            cutX["dir"] = {q: {a: v[:len(cutX[q])] for a, v in X["dir"][q].items()} for q in X["dir"]}
            cutX["m1"] = m1[m1.t < T].reset_index(drop=True)
            cutX["end"] = {q: cutX[q].end.values for q in ("W", "D", "H4", "H1", "M15", "M5")}
            Cc = broad.Ctx(cutX, size)
            r = broad.facts(Cc, s)
            for q in ("pullback_extreme", "target1", "price"):
                assert str(r[q]) == "" and pd.isna(new[q].iat[k]) or abs(float(r[q]) - new[q].iat[k]) < 1e-6, (k, q)
            out.append(dict(tag=f"{size}{n}", size=size, k=k, s=s, r=r, o=old.iloc[k], C=Cc, X=cutX, T=T))
    return out


def marks(ax, x, sc, a, b, leg=True):
    """leg arrow, old / new pullback point on chart x (bars a..b-1)."""
    L = sc["L"]
    ib = lambda utc: min(int(np.searchsorted(x.end.values, np.datetime64(utc), "right")), len(x) - 1)
    at = lambda jst: ib(pd.Timestamp(jst) - JST)
    iS, iF = ib(L["tS"]), ib(L["tF"]); iN, iO = ib(L["tN"]), at(sc["o"].pullback_extreme_time_jst) if False else ib(L["tO"])
    if leg:
        ax.annotate("", (iF, L["F"]), (iS, L["S"]), arrowprops=dict(arrowstyle="-|>", color="#0044dd", lw=3, alpha=.8), zorder=6)
    if iO >= a: ax.plot(iO, L["O"], "s", ms=20, mfc="none", mec="#e07000", mew=4, zorder=8)
    if iN >= a: ax.plot(iN, L["N"], "o", ms=12, color="#c00000", zorder=9)
    return iS, iF


def sheet(sc, eye):
    r, o, X, C, s = sc["r"], sc["o"], sc["X"], sc["C"], sc["s"]; sg = s["sg"]; price = float(r["price"])
    buy = sg > 0; peak = "高値" if buy else "安値"
    new = broad.leg_pullback(X, sc["size"], s); assert new
    m = X["m1"]; x_t = X[C.c["ttf"]]
    s0 = broad.extreme_bar(X, sc["size"], int(X["dir"][C.c["dtf"]]["origin"][s["nd"] - 1]), sg)
    # times (UTC, inside the bar that holds the price)
    nF = int(np.flatnonzero((np.abs((m.BidHigh if buy else m.BidLow).values - new["E"]) < 6e-4) & (m.t.values < m.t.values[new["pbm"]]))[-1])
    old_pb = float(o.pullback_extreme)
    tO = pd.Timestamp(o.pullback_extreme_time_jst) - JST
    L = dict(S=new["S"], F=new["E"], N=new["pb"], O=old_pb, tS=x_t.end.iat[s0] - pd.Timedelta("1s"), tF=m.t.iat[nF], tN=m.t.iat[new["pbm"]], tO=tO)
    sc["L"] = L
    S, F = L["S"], L["F"]; dN = float(r["K31_depth_whole_pct"]); dO = sg * (F - old_pb) / (sg * (F - S)) * 100
    ot = None if pd.isna(o.target1) else float(o.target1)
    nt = None if r["target1"] == "" else float(r["target1"]); nx = None if r["target_next"] == "" else float(r["target_next"])
    pp = lambda v: sg * (v - price) * 100
    same = abs(old_pb - L["N"]) < 5e-4
    H_ = 40; fig = plt.figure(figsize=(20, H_), dpi=80)
    top = lambda y, t, fs, **kw: fig.text(.5, 1 - y / H_, t, ha="center", va="top", fontsize=fs, **kw)
    ax_ = lambda y, h, left=.06, w=.70: fig.add_axes([left, 1 - (y + h) / H_, w, h / H_])
    T = sc["T"] + JST
    top(.2, f"{sc['tag']}　{'買い' if buy else '売り'}の場面　判断 {T:%Y-%m-%d %H:%M}（日本時間）　値段 {price:.3f}", 30, weight="bold")
    top(.85, f"全体の波 {S:.3f} → {F:.3f}　／　戻りの先：旧 {old_pb:.3f}（{dO:.1f}%）→ 新 {L['N']:.3f}（{dN:.1f}%）" + ("　変化なし" if same else f"　{sg * (old_pb - L['N']) * 100:.1f}pips深い"), 23)
    top(1.4, f"利確：旧 " + ("なし" if ot is None else f"{ot:.3f}（{pp(ot):.1f}pips）") + " → 新 " + ("なし（先に確定した山谷がない）" if nt is None else f"{nt:.3f}（{pp(nt):.1f}pips）") +
        ("" if nx is None else f"、その次 {nx:.3f}（{pp(nx):.1f}pips）"), 23)
    prog = "　".join(f"{NAME[k]}={DIR[int(X['dir'][k]['state'][-1]) if len(X[k]) else 0]}" for k in ("W", "D", "H4", "H1"))
    top(1.95, f"向き（プログラム）：{prog}", 22)
    e = eye.get(sc["tag"])
    if e: top(2.45, "向き（AIが目で見た）：" + "　".join(f"{NAME[k]}={e[k]}" for k in ("W", "D", "H4", "H1")), 22, color="#5500aa")

    fibs = [(F - f * (F - S), f, c) for f, c in ((.382, "#888"), (.5, "#c08000"), (.618, "#c08000"), (.786, "#7a00cc"))]
    base = [(L["N"], f"●新 戻りの先 {L['N']:.3f}（{dN:.1f}%）", "#c00000"), (old_pb, f"□旧 戻りの先 {old_pb:.3f}（{dO:.1f}%）", "#b05000"), (price, f"今の値段 {price:.3f}", "black")]
    tg = []
    if nt is not None: tg.append((nt, f"新 利確 {nt:.3f}（{pp(nt):.1f}pips）", "#007a00", "-"))
    if nx is not None: tg.append((nx, f"新 その次 {nx:.3f}（{pp(nx):.1f}pips）", "#007a00", ":"))
    if ot is not None: tg.append((ot, f"旧 利確 {ot:.3f}（{pp(ot):.1f}pips）", "#b05000", "--"))

    # A: H4
    d = X["H4"]; n = len(d)
    iS = int(np.searchsorted(d.end.values, np.datetime64(L["tS"]), "right"))
    a = max(0, min(n - 100, iS - 20))
    ax = ax_(3.7, 10.5); candles(ax, d, a, n)
    ylim(ax, d, a, n, [S, F, L["N"]] + [v for v, *_ in tg] + [v for v, *_ in fibs])
    ax.set_title(f"① 4時間足：全体の波（青矢印）と戻り。●=新しい戻りの先　□=前の戻りの先　（全体の波の向きの元は{NAME[C.c['dtf']]}）", fontsize=20, loc="left")
    iS_, iF_ = marks(ax, d, sc, a, n)
    lab = []
    for v, f, c in fibs:
        ax.hlines(v, max(a, iS_), n + 2, color=c, ls="--", lw=1.6); lab.append((v, f"{f*100:g}%  {v:.3f}", c))
    for v, t_, c, ls in tg:
        ax.hlines(v, n - 25, n + 2, color=c, ls=ls, lw=2.6); lab.append((v, t_, c))
    lab += [(S, f"波の始点 {S:.3f}", "#0044dd"), (F, f"波の終点 {F:.3f}", "#0044dd")] + base
    rlabels(ax, lab)

    # B: H1 pullback
    h1 = X["H1"]; n = len(h1)
    iF1 = int(np.searchsorted(h1.end.values, np.datetime64(L["tF"]), "right"))
    a = max(0, min(n - 60, iF1 - 15))
    ax = ax_(15.5, 9); candles(ax, h1, a, n)
    near = [q for q in tg if q[2] == "#007a00"]
    ylim(ax, h1, a, n, [L["N"], old_pb] + [v for v, *_ in near])
    ax.set_title("② 1時間足：戻りの部分（波の終点から判断の時まで）", fontsize=20, loc="left")
    marks(ax, h1, sc, a, n, leg=False)
    if iF1 >= a: ax.plot(iF1, F, "D", ms=14, color="#0044dd", zorder=8)
    lab = [(F, f"◇波の終点 {F:.3f}", "#0044dd")] + base
    lo, hi = ax.get_ylim()
    for v, t_, c, ls in tg:
        if lo <= v <= hi:
            ax.hlines(v, n - 30, n + 1, color=c, ls=ls, lw=2.6); lab.append((v, t_, c))
    for v, f, c in fibs:
        if lo <= v <= hi:
            ax.hlines(v, a, n, color=c, ls="--", lw=1, alpha=.6); lab.append((v, f"{f*100:g}%", c))
    rlabels(ax, lab)

    # C: where the target comes from
    tgl = broad.swing_targets(C, {k: len(X[k]) for k in ("H1", "H4", "D")}, sg, price)
    tf = "H1"; q = None
    if tgl:
        tf = next(k for k in ("H1", "H4", "D") if k in tgl[0][1]); q = tgl[0][1][tf]
    y = X[tf]; n = len(y)
    a = max(0, min(n - 120, (q - 20) if q is not None else n - 120))
    ax = ax_(26.0, 6.0); candles(ax, y, a, n)
    ylim(ax, y, a, n, [v for v, *_ in near])
    T_, L_ = dow.pivots(y); piv = [j for j in sorted(T_ if buy else L_) if j >= a]
    col = (y.h if buy else y.l)
    rg = ax.get_ylim()[1] - ax.get_ylim()[0]
    ax.plot(piv, col.iloc[piv] + sg * rg * .03, "v" if buy else "^", ms=9, color="#007a00", zorder=7)
    if q is not None: ax.plot(q, col.iat[q], "o", ms=24, mfc="none", mec="#007a00", mew=4, zorder=8)
    lab = [(price, f"今の値段 {price:.3f}", "black")]
    for v, t_, c, ls in near:
        ax.hlines(v, a, n + 1, color=c, ls=ls, lw=2.2); lab.append((v, t_, c))
    rlabels(ax, lab)
    if q is None:
        ax.set_title(f"③ 新しい利確の元：なし（今の値段より先に、確定した{peak}がデータ内にない）　▼▲=左右5本で確定した{peak}", fontsize=20, loc="left")
    else:
        tfs = "・".join(NAME[k] for k in tgl[0][1]); w = y.t.iat[q]
        ax.set_title(f"③ 新しい利確の元：{w:%Y/%m/%d %H時}の{peak}（{tfs}、丸印）。下の絵は{NAME[tf]}　▼▲=左右5本で確定した{peak}", fontsize=20, loc="left")

    # D: directions
    fig.text(.06, 1 - 33.2 / H_, "④ 向きの確認（判断の時までの足。紫線=プログラムの向きが最後に変わった足）", fontsize=20, va="top")
    for p, (k, nbar) in enumerate((("W", 100), ("D", 120), ("H4", 130), ("H1", 130))):
        y = X[k]; n = len(y); a = max(0, n - nbar)
        ax = ax_(34.3 + (p // 2) * 2.8, 2.1, left=.06 + (p % 2) * .49, w=.42); candles(ax, y, a, n); ylim(ax, y, a, n)
        ax.set_xticks(ax.get_xticks()[::2], [t.get_text() for t in ax.get_xticklabels()][::2], fontsize=14); ax.set_xlim(a - 1, n + 2)
        flip = int(X["dir"][k]["flip"][-1]) if n else -1
        st = int(X["dir"][k]["state"][-1]) if n else 0
        if st and flip >= a: ax.axvline(flip, color="#7a00cc", ls="--", lw=2)
        ax.set_title(f"{NAME[k]}　プログラム={DIR[st]}" + (f"　目={e[k]}" if e else ""), fontsize=20, loc="left")
    fig.text(.5, .15 / H_, FOOT, ha="center", va="bottom", fontsize=19, color="#a00000")
    fig.savefig(OUT / f"{sc['tag']}.png"); plt.close(fig)
    return dict(scene=sc["tag"], row=sc["k"], time_jst=str(T), side=r["side"], price=price, leg_start=S, leg_end=F,
                pb_old=old_pb, depth_old=round(dO, 1), pb_new=L["N"], depth_new=dN, target_old=ot, target_old_pips=None if ot is None else round(pp(ot), 1),
                target_new=nt, target_new_pips=r["target1_pips"], target_new_from=r["target1_from"], target_next=nx, target_next_pips=r["target_next_pips"],
                **{f"dir_{k}": DIR[int(X['dir'][k]['state'][-1]) if len(X[k]) else 0] for k in ("W", "D", "H4", "H1")})


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    p = HERE / "tables/eye.csv"
    eye = {r["scene"]: r for r in pd.read_csv(p, dtype=str).to_dict("records")} if p.is_file() else {}
    rows = [sheet(sc, eye) for sc in scenes() if not sys.argv[1:] or sc["tag"] in sys.argv[1:]]
    if not sys.argv[1:]: pd.DataFrame(rows).to_csv(HERE / "tables/pictures.csv", index=False)
    for q in rows: print(q)
