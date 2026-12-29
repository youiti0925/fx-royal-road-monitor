"""python -B sheet.py [--lookahead]   one sample sheet: the first variant D scene with (c) (else first of H). No outcome.  実験."""
import io, sys, json
from pathlib import Path
sys.dont_write_bytecode = True
import find                                                              # noqa: E402  (sets the paths)
from find import HERE, ROOT, np, pd, JST, gen, dow, H                   # noqa: E402
from gen import plt, Rectangle, Image, candles, ticks, hline, now, rlabels, marks, strips, ylim, wrap, Sheet, Wpx, RED, BLUE, GRN, ORG, PUR  # noqa: E402

OUT = ROOT / "docs/research/zone_scenes/sample.png"


def context(X, s, m1, cal, yl):
    """everything the sheet prints. Only rows closed at or before T (plus the entry quote)."""
    T = s["T"]; cut = {k: X[k][X[k].end <= T].reset_index(drop=True) for k in ("H1", "H4", "D", "W", "M5")}
    f = dict(s=s, T=T, NOW=T + JST, sg=s["sg"], **cut)
    Dp, Wp = gen.daily_weekly(cut["H1"]); f["Dp"], f["Wp"] = Dp, Wp          # charts include the unfinished day / week
    f["dow"] = {k: dow.describe(cut[k]) for k in ("W", "D", "H4", "H1")}
    m = m1[m1.t < T]
    g = m.set_index("t").resample("15min", label="left", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    f["M15"] = pd.DataFrame(dict(t=g.index + JST, o=g.BidOpen.values, h=g.BidHigh.values, l=g.BidLow.values, c=g.BidClose.values))
    around = cal[(cal.utc >= T - H("60min")) & (cal.utc <= T + H("60min"))]; nxt = cal[(cal.utc > T) & (cal.utc <= T + H("24h"))]
    prv = cal[cal.utc <= T]; name = lambda r: gen.EV_NAMES.get(r.Event, r.Event)
    f["ev_around"] = [f"{(r.utc + JST):%m/%d %H:%M} {name(r)}" for r in around.itertuples()]
    f["ev_next"] = [f"{(r.utc + JST):%m/%d %H:%M} {name(r)}" for r in nxt.itertuples()]
    f["ev_prev"] = [f"{(r.utc + JST):%m/%d %H:%M} {name(r)} 結果{r.Actual}/予想{r.Forecast}" for r in prv[prv.utc == prv.utc.max()].itertuples()]
    us, jp = yl
    nyd = (T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + H("7h")).normalize()
    u = us[us.index < nyd]; mon = (nyd.to_period("M") - 1).to_timestamp(); j = jp[jp.index <= mon]
    f["yld"] = f"米10年 {u.iloc[-1]:.2f}（{u.index[-1]:%m/%d}、20営業日前 {u.iloc[-21]:.2f}）　日10年 {j.iloc[-1]:.3f}（{j.index[-1]:%Y年%m月}の平均）　差 {u.iloc[-1] - j.iloc[-1]:.2f}"
    x = cut["H1"]; f["pb_t"] = x.t.iloc[s["pb_i"]]
    # the other kind of leg at the same moment (whole flow), as a fact
    d = dow.direction(cut["D"]); b = int(d["origin"][-1]); s0 = find.h1_of(X, "D", b, s["sg"]); S = (x.h if s["sg"] < 0 else x.l).iloc[s0]
    E = (x.l if s["sg"] < 0 else x.h).iloc[s0:].agg("min" if s["sg"] < 0 else "max")
    f["whole"] = dict(S=float(S), E=float(E), t=x.t.iloc[s0])
    return f


def facts(f):
    s, sg = f["s"], f["sg"]; A = s["atr4"]; lv = s["level"]; pips = lambda v: sg * (v - s["entry"]) * 100
    j = lambda i: f["H1"].t.iloc[i]
    side = "売り" if sg < 0 else "買い"; old, new = ("床", "天井") if sg < 0 else ("天井", "床")
    out = []
    out.append(("1 大きな材料・危ない時間", [
        f"金利: {f['yld']}　中央銀行の姿勢・通貨の強弱・リスクの雰囲気・要人の発言: 未取得",
        "米の発表（前後60分）: " + ("、".join(f["ev_around"]) or "この表にはなし") + "　このあと24時間の予定: " + ("、".join(f["ev_next"]) or "この表にはなし"),
        "直前の米の発表: " + ("、".join(f["ev_prev"]) or "表になし"),
        "予定表は米の11の発表だけ。日銀・日本の指標・PCE・GDP・要人の発言は入っていない（未取得）",
        f"介入の危ない帯(158〜162): 今 {s['close']:.3f} は帯より{'下' if s['close'] < 158 else '上か中'}"]))
    out.append(("2 上の足の向き（左右5本の山谷。押し安値・戻り高値を実体で割る／超えるまで同じ向き）",
                [f"{n}　{dow.text(f[k], f['dow'][k])}" for n, k in (("週足", "W"), ("日足", "D"), ("4時間足", "H4"), ("1時間足", "H1"))] +
                [f"日足と4時間足が同じ向き＝{side}。週足は逆向きではない（週足と日足は終わった足だけで判定）"]))
    w = f["whole"]; wd = sg * (w["E"] - s["pb"]) / (sg * (w["E"] - w["S"])) * 100
    out.append(("3 場所（戻し）", [
        f"最新の日足の波（この絵で使う波）: {s['S']:.3f}（{j(s['s0']):%m/%d}）→ {s['E']:.3f}（{j(s['e']):%m/%d}）。50% {s['z50']:.3f}・61.8% {s['z618']:.3f}・78.6% {s['E'] - sg * .786 * sg * (s['E'] - s['S']):.3f}",
        f"戻しの端 {s['pb']:.3f}（{f['pb_t']:%m/%d %H時}）＝戻し {s['depth'] * 100:.0f}%。帯に届いた1時間足 {j(s['first']):%m/%d %H時}",
        f"別の測り方・流れ全体の波（持ち主はこちらを主にすると答えている。M167・M168）: {w['S']:.3f}（{w['t']:%m/%d}）→ {w['E']:.3f}　同じ端は戻し {wd:.0f}%"]))
    g = []
    if lv:
        g.append(f"帯 {lv['lo']:.3f}〜{lv['hi']:.3f}　当たり{lv['n']}回（4時間足・半年）。見つかった種類: {'・'.join({'flip': '役割の入れ替わり', '3+': '3回以上の帯'}[k] for k in lv['kinds_found'])}")
        if lv["kind"] == "flip":
            t = lambda i: f["H4"].t.iloc[i]
            g.append(f"入れ替わり: ①{old}として " + "、".join(f"{t(i):%m/%d}" for i in lv["touch"]) + f" に止まる ②{t(lv['brk']):%m/%d %H時}の4時間足の実体で抜ける ③今回は{new}側になるかを見る所")
    if lv and sg * ((lv["lo"] + lv["hi"]) / 2 - s["entry"]) > 0:
        g.append(f"注意: この帯は入る値段より{'下' if sg < 0 else '上'}＝{side}では先の壁の側。背中の{'天井' if sg < 0 else '床'}にはなっていない" +
                 ("（利確①も同じ帯）" if s["major"] and s["major"]["lo"] <= lv["hi"] and s["major"]["hi"] >= lv["lo"] else ""))
    out.append(("4 線（条件(c)）", g or ["帯の中や近くに、入れ替わりの線も3回以上の帯もない"]))
    out.append(("5 入る合図", [f"{j(s['i']):%m/%d %H時}の1時間足: 実体で前の1時間足の{'安値' if sg < 0 else '高値'} {(f['H1'].l if sg < 0 else f['H1'].h).iloc[s['i'] - 1]:.3f} を{'下' if sg < 0 else '上'}に抜けて終わった（終値 {s['close']:.3f}、実体はATR(1時間)の{abs(f['H1'].c.iloc[s['i']] - f['H1'].o.iloc[s['i']]) / gen.atr(f['H1'])[-1]:.1f}倍）"]))
    g = [f"入る {s['entry']:.3f}（次の5分足の始め。{'買値' if sg > 0 else '売値'}）　損切り {s['stop']:.3f}＝戻しの端の{'下' if sg > 0 else '上'}に0.1×4時間ATR　損の幅 {s['risk'] * 100:.1f} pips"]
    g.append(f"利確① {s['t1']:.3f}（{s['t1_src']}の手前の端）: {pips(s['t1']):+.1f} pips　もうけ÷損 {s['rr1']:.2f}" if s["t1"] is not None else "利確①: 出せる線がない")
    g.append(f"利確② {s['t2']:.3f}（波の端）: {pips(s['t2']):+.1f} pips　もうけ÷損 {s['rr2']:.2f}")
    g.append(f"先の一番近い壁: {s['wall']:.3f}（{s['wall_name']}）まで {s['wall_pips']:+.1f} pips。4時間ATR×3＝{3 * A * 100:.0f} pips の{'内側' if s['wall_atr'] <= 3 else '外側'}")
    g.append("資料の基準はもうけ÷損2以上、すぐ先（4時間ATR×3の中）に壁があれば入らない。この絵は場面を外さず、数だけ出している")
    out.append(("6 損切りと利確", g))
    out.append(("7 見ていないもの", ["二つ底・三尊などの下位足の型、狭まる形、斜めの線、ボリンジャー、日銀と日本の指標、要人の発言、通貨の強弱"]))
    return out


def draw(f):
    s, sg = f["s"], f["sg"]; H1, H4 = f["H1"], f["H4"]; price = s["close"]; NOW = f["NOW"]; A = s["atr4"]
    word = "買い" if sg > 0 else "売り"; pips = lambda v: sg * (v - s["entry"]) * 100
    lv = s["level"]; zlo, zhi = sorted((s["z50"], s["z618"])); inval = s["E"] - .786 * (s["E"] - s["S"])
    sh = Sheet(5200)
    sh.txt(800, 14, "観測専用 / READY通知不可 / 売買未使用　【実験】", 17, "#a00000", ha="center", bbox=dict(fc="#fff2f2", ec="#a00000"))
    sh.txt(800, 56, f"ドル円　{NOW.year}年{NOW.month}月{NOW.day}日 {NOW.hour}時{NOW.minute:02d}分（日本時間）　{word}の場面の見本", 26, ha="center")
    t1s = f"利確① {s['t1']:.3f}（{pips(s['t1']):+.1f}）" if s["t1"] is not None else "利確① なし"
    sh.txt(800, 106, f"入る {s['entry']:.3f}　損切り {s['stop']:.3f}（{pips(s['stop']):+.1f} pips）　{t1s}　利確② {s['t2']:.3f}（{pips(s['t2']):+.1f}）", 16, ha="center", bbox=dict(fc="#eef6ff", ec="#0b2a6b"))

    def title(y, t, subs):
        sh.txt(40, y, t, 21, "#0b2a6b"); lines = [l for q in subs for l in wrap(q, 79)]
        for k, l in enumerate(lines): sh.txt(40, y + 36 + 23 * k, l, 13.5, "#333")
        return y + 36 + 23 * len(lines) + 26
    zone = lambda ax, x0, x1: ax.add_patch(Rectangle((x0, zlo), x1 - x0, zhi - zlo, color="#ffb000", alpha=.28, zorder=1))

    # 1 weekly
    W = f["Wp"]; n = len(W)
    y = title(150, "① 週足（橙＝20週の平均線。HH・HL・LH・LL＝山と谷）", [f"データは2022年2月11日から　{n}本（右端は途中の週）　{dow.text(f['W'], f['dow']['W'])}"])
    ax = sh.axes(y, 260); candles(ax, W); W20 = W.c.rolling(20).mean(); ax.plot(np.arange(n), W20, color="#f09000", lw=1.8, zorder=5)
    ylim(ax, W.l.min(), W.h.max()); ax.set_xlim(-1, n + 16); marks(ax, W, f["dow"]["W"]["P"], 0); ticks(ax, W.t, 9, "{y}年{m}/{d}"); now(ax, n)
    rlabels(ax, n - .5, [(price, f"今 {price:.3f}", RED)] + ([(W20.iloc[-1], f"平均線20週 {W20.iloc[-1]:.2f}", ORG)] if np.isfinite(W20.iloc[-1]) else []))

    # 2 daily
    D = f["Dp"]; a = max(0, len(D) - 110); X = D.iloc[a:].reset_index(drop=True); n = len(X)
    day = lambda i: int(np.searchsorted(D.t.values, np.datetime64((H1.t.iloc[i] - H("7h")).normalize()), "right")) - 1 - a
    y = title(y + 260 + 45, "② 日足（橙=20日・紫=50日の平均線。青い矢印＝最新の日足の波、黄色＝戻し50〜61.8%）",
              [f"{dow.text(f['D'], f['dow']['D'])}　今の向き＝{word}"])
    ax = sh.axes(y, 380); candles(ax, X)
    for per, col in ((20, "#f09000"), (50, "#8a4fd0")): ax.plot(np.arange(n), D.c.rolling(per).mean().values[a:], color=col, lw=1.8, zorder=5)
    ylim(ax, min(X.l.min(), s["E"]), max(X.h.max(), s["S"], s["stop"])); ax.set_xlim(-1, n + 34)
    x0, x1 = max(day(s["s0"]), 0), day(s["e"])
    ax.annotate("", (x1, s["E"]), (x0, s["S"]), arrowprops=dict(arrowstyle="-|>,head_length=.9,head_width=.45", color=BLUE, lw=3, alpha=.5), zorder=2)
    zone(ax, x1, n)
    hline(ax, inval, x1, n, "#a06000", 1.4, "--")
    items = [(price, f"今 {price:.3f}", RED), (s["S"], f"波の始まり {s['S']:.2f}", BLUE), (s["E"], f"波の端＝利確② {s['E']:.2f}", GRN),
             (s["z50"], f"50% {s['z50']:.2f}", "#8a4a00"), (s["z618"], f"61.8% {s['z618']:.2f}", "#8a4a00"), (inval, f"78.6% {inval:.2f}", "#8a4a00")]
    base = f["dow"]["D"]["base"]
    if base is not None and base[1] >= a:
        hline(ax, base[2], base[1] - a, n, BLUE, 1.6, ":"); items.append((base[2], f"{'押し安値' if sg > 0 else '戻り高値'} {base[2]:.2f}", BLUE))
    marks(ax, X, f["dow"]["D"]["P"], a); ticks(ax, X.t, 10, "{m}/{d}"); now(ax, n); rlabels(ax, n - .5, items, 12)

    # 3 H4
    start = int(np.searchsorted(H4.t.values, np.datetime64((NOW - H("35D")).normalize())))
    if lv: start = max(0, min(start, min(lv["touch"]) - 8))
    w = H4.iloc[start:].reset_index(drop=True); n = len(w); ind = gen.macd_rsi(H4.c)
    y = title(y + 380 + 45, "③ 4時間足（緑の帯＝条件(c)の線。黄色＝日足の戻し50〜61.8%。橙=20本・紫=75本の平均線）",
              [f"{w.t.iloc[0]:%m/%d}から　{dow.text(f['H4'], f['dow']['H4'])}"] +
              ([("丸の①＝前に" + ("床" if sg < 0 else "天井") + "になった所　②＝実体で抜けた足" if lv["kind"] == "flip" else "丸＝この帯に当たった所")] if lv else []))
    ax = sh.axes(y, 420); candles(ax, w)
    for per, col in ((20, "#f09000"), (75, "#8a4fd0")): ax.plot(np.arange(n), H4.c.rolling(per).mean().values[start:], color=col, lw=1.8, zorder=5)
    ylim(ax, min(w.l.min(), s["t1"] or price), max(w.h.max(), s["stop"], zhi)); ax.set_xlim(-1, n + n // 4)
    zone(ax, -1, n)
    items = [(price, f"今 {price:.3f}", RED), (s["stop"], f"損切り {s['stop']:.3f}", RED), ((zlo + zhi) / 2, f"戻し50〜61.8%\n{zlo:.2f}〜{zhi:.2f}", "#8a4a00")]
    if s["t1"] is not None: items.append((s["t1"], f"利確① {s['t1']:.3f}", GRN)); hline(ax, s["t1"], n - 40, n, GRN, 1.8)
    hline(ax, s["stop"], n - 30, n, RED, 1.8)
    if lv:
        ax.axhspan(lv["lo"] - .01, lv["hi"] + .01, color=GRN, alpha=.28, zorder=1)
        items.append(((lv["lo"] + lv["hi"]) / 2, f"(c)の帯 {lv['lo']:.2f}〜{lv['hi']:.2f}\n当たり{lv['n']}回", GRN))
        off = (ax.get_ylim()[1] - ax.get_ylim()[0]) * .05
        for i in lv["touch"]:
            k = i - start; low = lv["kind"] == "flip" and sg < 0
            v = w.l[k] if low or (lv["kind"] != "flip" and abs(w.l[k] - lv["lo"]) < abs(w.h[k] - lv["hi"])) else w.h[k]
            ax.plot(k, v, "o", ms=15, mfc="none", mec=PUR, mew=2.2, zorder=11)
            if lv["kind"] == "flip": ax.text(k, v + (-off if low else off), "①", fontsize=15, color=PUR, ha="center", va="center", zorder=12)
        if lv["kind"] == "flip":
            k = lv["brk"] - start; ax.plot(k, w.c[k], "X", ms=15, color=PUR, mec="white", zorder=12)
            ax.annotate("②抜けた", (k, w.c[k]), xytext=(36, -30 * -sg), textcoords="offset points", fontsize=14, color=PUR, zorder=13,
                        bbox=dict(fc="white", ec=PUR, pad=1.5), arrowprops=dict(arrowstyle="->", color=PUR))
    marks(ax, w, f["dow"]["H4"]["P"], start, 11); ticks(ax, w.t, 12, "{m}/{d}"); now(ax, n); rlabels(ax, n - .5, items, 12)
    y += 454; strips(sh, y, ind, start, n, n + n // 4, "4時間"); y += 140

    # 4 H1
    a = max(0, min(len(H1) - 160, s["s0"] if len(H1) - s["s0"] < 260 else len(H1) - 160, s["first"] - 30))
    a = max(a, len(H1) - 300); X = H1.iloc[a:].reset_index(drop=True); n = len(X)
    y = title(y + 45, "④ 1時間足（橙=20本・紫=75本の平均線。黄色＝戻し50〜61.8%）",
              [f"{X.t.iloc[0]:%m/%d %H時}から　{dow.text(H1, f['dow']['H1'])}", "届＝帯に届いた足　端＝戻しの端　合＝入る合図の足（終わった足だけ）"])
    ax = sh.axes(y, 380); candles(ax, X)
    for per, col in ((20, "#f09000"), (75, "#8a4fd0")): ax.plot(np.arange(n), H1.c.rolling(per).mean().values[a:], color=col, lw=1.8, zorder=5)
    lo, hi = min(X.l.min(), s["t1"] or price), max(X.h.max(), s["stop"], zhi); ylim(ax, lo, hi); ax.set_xlim(-1, n + n // 5)
    zone(ax, -1, n); off = (ax.get_ylim()[1] - ax.get_ylim()[0]) * .09
    for i, nm, above, dx in ((s["first"], "届", -sg, -52), (s["pb_i"], "端", -sg, -18), (s["i"], "合", sg, -6)):
        k = i - a
        if k < 0: continue
        v = X.h[k] if above > 0 else X.l[k]
        ax.annotate(nm, (k, v), xytext=(dx, 30 * above), textcoords="offset points", fontsize=15, color=ORG, ha="center", va="center", zorder=13,
                    bbox=dict(fc="white", ec=ORG, pad=1.5), arrowprops=dict(arrowstyle="->", color=ORG, lw=1.3))
    items = [(price, f"今 {price:.3f}", RED), (s["stop"], f"損切り {s['stop']:.3f}", RED), (s["z50"], f"50% {s['z50']:.3f}", "#8a4a00"), (s["z618"], f"61.8% {s['z618']:.3f}", "#8a4a00")]
    hline(ax, s["stop"], s["pb_i"] - a, n, RED, 2)
    if s["t1"] is not None: hline(ax, s["t1"], n - 50, n, GRN, 2); items.append((s["t1"], f"利確① {s['t1']:.3f}", GRN))
    marks(ax, X, f["dow"]["H1"]["P"], a, 11); ticks(ax, X.t, 10, "{m}/{d} {H}時"); now(ax, n); rlabels(ax, n - .5, items, 12)
    y += 414; strips(sh, y, gen.macd_rsi(H1.c), a, n, n + n // 5, "1時間"); y += 140

    # 5 M15 entry panel
    M = f["M15"].iloc[-170:].reset_index(drop=True); n = len(M); xr = n + int(n * .42); end = n + int(n * .16)
    y = title(y + 45, "⑤ 15分足（戻し・合図の足・入る所・損切り・利確）", [f"{M.t.iloc[0]:%m/%d %H:%M}から{NOW:%m/%d %H:%M}まで　薄い青＝合図の1時間足　点線＝その前の1時間足の{'安値' if sg < 0 else '高値'}"])
    ax = sh.axes(y, 500); candles(ax, M)
    lo, hi = min(M.l.min(), s["stop"], s["t1"] or price), max(M.h.max(), s["stop"], s["t1"] or price)
    ylim(ax, lo, hi, .1); ax.set_xlim(-1, xr)
    tb = H1.t.iloc[s["i"]]; k = np.flatnonzero((M.t >= tb).values)
    if len(k): ax.axvspan(k[0] - .5, n - .5, color=BLUE, alpha=.1, zorder=1)
    prev = float((H1.l if sg < 0 else H1.h).iloc[s["i"] - 1]); hline(ax, prev, max(n - 24, 0), n - .5, BLUE, 1.8, ":")
    if zlo < ax.get_ylim()[1] and zhi > ax.get_ylim()[0]: zone(ax, -1, n - .5); ax.set_ylim(*ax.get_ylim())
    hline(ax, s["entry"], n - 4, end, BLUE, 2.6); hline(ax, s["stop"], 0, end, RED, 2.6)
    ax.add_patch(Rectangle((n - .5, min(s["entry"], s["stop"])), end - n, abs(s["entry"] - s["stop"]), color=gen.DN, alpha=.22, zorder=1))
    items = [(s["entry"], f"入る {s['entry']:.3f}", BLUE), (s["stop"], f"損切り {s['stop']:.3f}（{pips(s['stop']):+.1f}）", RED), (prev, f"前の1時間足の{'安値' if sg < 0 else '高値'} {prev:.3f}", BLUE)]
    if s["t1"] is not None:
        hline(ax, s["t1"], 0, end, GRN, 2.2); items.append((s["t1"], f"利確① {s['t1']:.3f}（{pips(s['t1']):+.1f}）\nもうけ÷損 {s['rr1']:.2f}", GRN))
        ax.add_patch(Rectangle((n - .5, min(s["entry"], s["t1"])), end - n, abs(s["t1"] - s["entry"]), color=gen.UP, alpha=.18, zorder=1))
    items.append((s["t2"], f"利確② {s['t2']:.3f}（{pips(s['t2']):+.1f}）\nもうけ÷損 {s['rr2']:.2f}", GRN))
    ticks(ax, M.t, 9, "{d}日{H}:{M:02d}"); now(ax, n); rlabels(ax, end - .5, items, 13)
    y += 560

    sh.txt(40, y, "⑥ 計算した数（◯×は付けていない。「未取得」は調べていないという意味で、問題なしではない）", 21, "#0b2a6b"); y += 44
    for head, lines in facts(f):
        sh.txt(40, y, head, 14, "#0b2a6b", bbox=dict(fc="#e8eef8", ec="none", pad=2.5)); y += 29
        for q in lines:
            for k, l in enumerate(wrap(q, 77)): sh.txt(52 if k == 0 else 80, y, l, 13.5, "#222"); y += 23
        y += 7
    sh.txt(40, y + 6, "山と谷の取り方・帯の幅・合図の決め方などはAIの仮定（research_pdca/zone_scenes/ASSUMPTIONS.csv）。王道の検証ではない。study_gate は通していない。", 12.5, "#333"); y += 36
    assert y < sh.H, y
    sh.fig.canvas.draw(); rend = sh.fig.canvas.get_renderer(); bad = []
    for t in list(sh.fig.texts) + [t for a_ in sh.fig.axes for t in a_.texts]:
        if not t.get_text() or not t.get_visible(): continue
        e = t.get_window_extent(rend)
        if e.x1 > Wpx - 2 or e.x0 < 0: bad.append((t.get_text()[:30], round(e.x0), round(e.x1)))
    if bad: print("TEXT OUTSIDE", bad)
    buf = io.BytesIO(); sh.fig.savefig(buf, format="png", metadata={"Software": None}); plt.close(sh.fig); buf.seek(0)
    im = Image.open(buf).convert("RGB").crop((0, 0, Wpx, int(y) + 8)).quantize(160, dither=Image.Dither.NONE)
    out = io.BytesIO(); im.save(out, format="PNG", optimize=True)
    return out.getvalue()


def make(m1, cal, yl):
    X = find.prepare(m1); cache = {}
    for v in ("D", "H"):
        sc = [s for s in find.run(X, m1, v, cache)[1] if s["level"]]
        if sc:
            s = sc[0]; f = context(X, s, m1, cal, yl)
            return v, s, draw(f), json.dumps([find.row(X, s), facts(f)], ensure_ascii=False)
    raise SystemExit("no scene with (c)")


def main():
    m1 = gen.load_m1(); cal = gen.calendar(); yl = gen.yields()
    v, s, png, fx = make(m1, cal, yl); T = s["T"]
    print("variant", v, "T utc", T, "bytes", len(png))
    if "--lookahead" in sys.argv:
        cal_t = cal.copy(); cal_t.loc[cal_t.utc > T, ["Actual", "Forecast", "Previous"]] = np.nan
        us, jp = yl; day = T.normalize()
        _, s2, png2, fx2 = make(m1[m1.t <= s["entry_minute"]].reset_index(drop=True), cal_t, (us[us.index <= day], jp[jp.index < day.replace(day=1)]))
        print("later data removed: same scene", s2["T"] == T, "| facts identical", fx == fx2, "| PNG identical", png == png2,
              "| saved file identical", OUT.read_bytes() == png)
        return
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_bytes(png)


if __name__ == "__main__":
    main()
