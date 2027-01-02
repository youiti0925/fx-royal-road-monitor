"""python -B v2.py : one scene (USDJPY 2023-09-22 05:05 JST, buy) with every required item on one sheet. 見本・実験.
Not a verification: no totals, no win rate, the scene was given, not picked by result."""
import sys, io, csv, contextlib
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "scripts"))
_argv = sys.argv; sys.argv = ["raw", "2023-09-22 05:05"]          # raw.py cuts at argv[1] (JST) on import
with contextlib.redirect_stdout(io.StringIO()):
    import raw
sys.argv = _argv
from raw import np, pd, plt, JST
from wp import reversal
from matplotlib.patches import Rectangle
import conditions_gate

NOW = pd.Timestamp("2023-09-22 05:05"); raw.nowu = np.datetime64(NOW - JST, "ns")
UP, DN, RED, BLUE, GRN, ORG, PUR = "#1a9b8a", "#e04848", "#c00000", "#0044dd", "#007a00", "#d07000", "#7a00cc"
ENTRY, STOP, NECK, B1, B2 = 147.604, 147.412, 147.544, 147.430, 147.443
T1 = NECK + (NECK - B1); OLD_PIPS = -10.2

def frame(d):
    x = pd.DataFrame(d); x["t"] = pd.to_datetime(x.start) + JST
    return x[x.t >= "2022-02-11"].reset_index(drop=True)
H1, H4, M = (frame(raw.cut(tf, 10**6)) for tf in ("H1", "H4", "M5"))
assert H1.t.iloc[-1] + pd.Timedelta("1h") <= NOW and M.t.iloc[-1] + pd.Timedelta("5min") <= NOW
# daily / weekly from closed H1 bars; day boundary 07:00 JST, weekend crumbs go to the neighbouring weekday
day = (H1.t - pd.Timedelta("7h")).dt.normalize()
day = day + pd.to_timedelta(np.where(day.dt.dayofweek == 6, 1, np.where(day.dt.dayofweek == 5, -1, 0)), unit="D")
def agg(key):
    g = H1.groupby(key).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    g["t"] = [k.start_time if isinstance(k, pd.Period) else k for k in g.index]
    return g.reset_index(drop=True)
D = agg(day.values); W = agg(day.dt.to_period("W").values)

def atr(x):
    pc = x.c.shift().fillna(x.c); tr = np.maximum(x.h, pc) - np.minimum(x.l, pc)
    return tr.ewm(alpha=1/14, adjust=False).mean().values
def swings(x, k):
    """zigzag pivots [(H/L, bar, price, label)], reversal of k x ATR14 (AI の仮定)."""
    P = []
    for P in reversal({"h": x.h.values, "l": x.l.values, "a": atr(x)}, k): pass
    out, last = [], {}
    for p in P:
        s, i, v = p[0], int(p[1]), float(p[2])
        lab = "" if s not in last else (("HH" if v > last[s] else "LH") if s == "H" else ("HL" if v > last[s] else "LL"))
        last[s] = v; out.append((s, i, v, lab))
    return out
def dow(x, k):
    """(word, pullback level): K14 = the last pullback low / rally high is broken only by a body close."""
    P = swings(x, k); H = [p for p in P if p[0] == "H"]; L = [p for p in P if p[0] == "L"]
    hh, hl = H[-1][2] > H[-2][2], L[-1][2] > L[-2][2]
    q = [p for p in H if p[3] == "HH"]
    if q:   # K14: the pullback low of the last higher high, broken by a body close
        base = [p for p in L if p[1] < q[-1][1]][-1]
        if (x.c.values[q[-1][1] + 1:] < base[2]).any():
            return "崩れ", base
    up = H[-1][3] == "HH"
    if up:
        base = [p for p in L if p[1] < H[-1][1]][-1]
        broken = (x.c.values[H[-1][1] + 1:] < base[2]).any()
        return ("崩れ" if broken else "上"), base
    base = [p for p in H if p[1] < L[-1][1]][-1]
    return ("下" if not hh and not hl else "レンジ"), base
WD, WB = dow(W, 2); DD, DB = dow(D, 3); H4D, H4B = dow(H4, 2); H1D, H1B = dow(H1, 2)

def macd_rsi(c):
    mac = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean(); sig = mac.ewm(span=9, adjust=False).mean()
    dl = c.diff()
    rsi = 100 - 100 / (1 + dl.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-dl.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean())
    return mac, sig, mac - sig, rsi

A4, A5 = atr(H4)[-1], atr(M)
# ---- M5 facts
ib = int(M.index[(M.t > "2023-09-22 04:30") & (M.c > NECK)][0]); brk = M.iloc[ib]; nxt = M.iloc[ib + 1]
assert ib + 1 == len(M) - 1
brk_pips = (brk.c - NECK) * 100; brk_atr = (brk.c - NECK) / A5[ib]
body_brk = (brk.c - brk.o) / A5[ib]; body_cf = (nxt.c - nxt.o) / A5[ib + 1]
def candle_types(i):
    r, p = M.iloc[i], M.iloc[i - 1]; body = abs(r.c - r.o); lw = min(r.o, r.c) - r.l; uw = r.h - max(r.o, r.c); out = []
    if lw > 2 * body or uw > 2 * body: out.append("ピンバー")
    if r.c > r.o and p.c < p.o and r.o <= p.c and r.c >= p.o: out.append("包み足")
    if r.h <= p.h and r.l >= p.l: out.append("はらみ足")
    if body >= A5[i]: out.append("大陽線")
    return out
types = candle_types(ib) + candle_types(ib + 1)
# ---- walls / levels
CEIL_LO, CEIL_HI = 147.87, 147.95       # H4 highs 9/7, 9/9, 9/15, 9/19, 9/20
T2 = CEIL_LO
risk = ENTRY - STOP; rr1 = (T1 - ENTRY) / risk; rr2 = (T2 - ENTRY) / risk
FL_LO, FL_HI = 147.43, 147.50           # old ceiling 9/13-15 -> floor 9/19-21
# crossings of the floor line by H4 closes in the 5-week window
w4 = H4[H4.t >= "2023-08-18"].reset_index(drop=True)
side = np.where(w4.c > FL_HI, 1, np.where(w4.c < FL_LO, -1, 0)); side = side[side != 0]
crosses = int((np.diff(side) != 0).sum())
# ---- K17/K18 line: from the lowest low, end point >= 20 bars later, >= 2 touches between, steepest
s0 = int(w4.l.idxmin()); low = w4.l.values; body = np.minimum(w4.o, w4.c).values; n4 = len(w4); cand = []
for e in range(s0 + 20, n4):
    sl = (low[e] - low[s0]) / (e - s0); ln = low[s0] + sl * (np.arange(n4) - s0)
    if sl <= 0 or (body[s0:e+1] < ln[s0:e+1] - .02).any(): continue
    tc = []
    for i in range(s0 + 3, e - 2):
        if abs(low[i] - ln[i]) <= .25 * A4 and (not tc or i - tc[-1] >= 4): tc.append(i)
    if len(tc) >= 2: cand.append((sl, e, tc))
LINE = max(cand) if cand else None
if LINE:
    sl, e1, TC = LINE; lineat = lambda i: low[s0] + sl * (i - s0)
    BRK4 = next((i for i in range(e1 + 1, n4) if w4.c[i] < lineat(i)), None)
# ---- daily fib
PD = swings(D, 3); LEG_LO = [p for p in PD if p[0] == "L"][-1]; j = LEG_LO[1] + int(D.h[LEG_LO[1]:].idxmax() - LEG_LO[1])
LEG_HI = float(D.h[j]); LEG_L = LEG_LO[2]
retr = (LEG_HI - M.c.iloc[-1]) / (LEG_HI - LEG_L) * 100
retr_max = (LEG_HI - D.l[j:].min()) / (LEG_HI - LEG_L) * 100
fib = lambda r: LEG_HI - (LEG_HI - LEG_L) * r
# ---- after (only here are later bars used)
m5 = raw.B["M5"]; F = pd.DataFrame({k: m5[k] for k in "ohlc"}); F["t"] = pd.to_datetime(m5["start"]) + JST
F = F[(F.t >= NOW) & (F.t < "2023-10-06 06:00")].reset_index(drop=True)
def first(cond): return F.t[cond].iloc[0] if cond.any() else None
t_stop, t_1, t_2 = first(F.l <= STOP), first(F.h >= T1), first(F.h >= T2)
H4c = H4.c; mac4, sig4, his4, rsi4 = macd_rsi(H4c); mac1, sig1, his1, rsi1 = macd_rsi(H1.c)
S20, S75 = H1.c.rolling(20).mean(), H1.c.rolling(75).mean()
D20, D50, W20 = D.c.rolling(20).mean(), D.c.rolling(50).mean(), W.c.rolling(20).mean()

# ================= drawing (all positions in pixels, 1600 wide) =================
Wpx, Hpx = 1600, 5200
fig = plt.figure(figsize=(16, Hpx / 100), dpi=100)
Y = lambda px: 1 - px / Hpx
def txt(x, y, s, size=15, c="#111", **kw):
    kw.setdefault("va", "top"); return fig.text(x / Wpx, Y(y), s, fontsize=size, color=c, **kw)
def axes(top, h): return fig.add_axes([80 / Wpx, Y(top + h), 1490 / Wpx, h / Hpx])
def title(y, s, sub):
    txt(40, y, s, 21, "#0b2a6b"); txt(40, y + 34, sub, 14, "#333")
def candles(ax, x, w=.72):
    o, h, l, c = (x[k].values for k in "ohlc"); k = np.arange(len(o)); up = c >= o; mn = (h.max() - l.min()) * .0015
    for m_, col in ((up, UP), (~up, DN)):
        ax.vlines(k[m_], l[m_], h[m_], color=col, lw=1.2, zorder=3)
        ax.bar(k[m_], np.maximum(np.abs(c - o), mn)[m_], w, np.minimum(o, c)[m_], color=col, zorder=4)
    ax.grid(alpha=.3); ax.tick_params(labelsize=13); ax.set_facecolor("#fbfbfd")
def ticks(ax, t, step, fmt="{m}/{d}"):
    ix = list(range(0, len(t), step)); ax.set_xticks(ix, [fmt.format(y=t.iloc[i].year % 100, m=t.iloc[i].month, d=t.iloc[i].day, H=t.iloc[i].hour) for i in ix])
def lab(ax, x, y, s, c, ha="left", va="center", size=13, box=True, **kw):
    ax.text(x, y, s, color=c, fontsize=size, ha=ha, va=va, zorder=12,
            bbox=dict(fc="white", ec=c if box else "none", alpha=.93, pad=2.5, lw=1) if box else None, **kw)
def hline(ax, y, x0, x1, c, lw=2, ls="-"): ax.plot([x0, x1], [y, y], color=c, lw=lw, ls=ls, zorder=6)
def now(ax, n):
    ax.axvline(n - .5, color=RED, lw=1.6, zorder=2); ax.text(n - .5, 1.003, "今", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=15, color=RED)
def marks(ax, x, P, a, pad, size=12, skip=()):
    for s, i, v, l in P:
        if i < a or not l or (s, i) in skip: continue
        ax.text(i - a, v + pad if s == "H" else v - pad, l, fontsize=size, color="#222", ha="center", va="bottom" if s == "H" else "top", zorder=11,)
def ma(ax, s, a, n, col, lbl): ax.plot(np.arange(n), s.values[a:a+n], color=col, lw=1.8, zorder=5, label=lbl)
def strips(top, x_all, a, n, xr, name):
    mac, sig, his, rsi = x_all; k = np.arange(n); hh = his.values[a:a+n]
    m_ = axes(top, 70); m_.bar(k, hh, .8, color=np.where(hh >= 0, UP, DN)); m_.plot(k, mac.values[a:a+n], color=BLUE, lw=1.4); m_.plot(k, sig.values[a:a+n], color="#f09000", lw=1.4); m_.axhline(0, color="#555", lw=.8)
    r = axes(top + 78, 62); rr = rsi.values[a:a+n]; r.plot(k, rr, color=PUR, lw=1.5); r.set_ylim(10, 90); r.set_yticks([30, 70])
    for y_, c_ in ((70, RED), (30, BLUE)): r.axhline(y_, color=c_, lw=1, ls="--")
    for q in (m_, r): q.set_xlim(-1, xr); q.set_xticks([]); q.tick_params(labelsize=11); q.grid(alpha=.3); q.axvline(n - .5, color=RED, lw=1.6)
    z = "0より上" if mac.iloc[-1] > 0 else "0より下"
    cr = "下向き（青が橙の下）" if mac.iloc[-1] < sig.iloc[-1] else "上向き（青が橙の上）"
    m_.text(n + .5, sum(m_.get_ylim()) / 2, f"MACD（{name}）{z}\n{cr}", fontsize=12, va="center", color="#111", bbox=dict(fc="white", ec="none", alpha=.9))
    r.text(n + .5, 50, f"RSI {rsi.iloc[-1]:.0f}（70買われすぎ\n／30売られすぎ）", fontsize=12, va="center", color=PUR, bbox=dict(fc="white", ec="none", alpha=.9))

txt(800, 14, "観測専用 / READY通知不可 / 売買未使用　【見本・実験】", 17, "#a00000", ha="center", bbox=dict(fc="#fff2f2", ec="#a00000"))
txt(800, 56, "ドル円　2023年9月22日 朝5時5分（日本時間）　買いの候補", 27, ha="center")
txt(800, 106, f"入る {ENTRY:.3f}　損切り {STOP:.3f}（−{risk*100:.1f} pips）　利確① {T1:.3f}（+{(T1-ENTRY)*100:.1f}）　利確② {T2:.3f}（+{(T2-ENTRY)*100:.1f}）　→ 資料どおりなら「見送り」",
    16, ha="center", bbox=dict(fc="#eef6ff", ec="#0b2a6b"))

# ---- 1 weekly
y = 150
title(y, f"① 週足：大きい流れは{WD}向き。今の週は高い所で上ヒゲ", "2022年2月〜2023年9月21日　橙＝20週の平均線　HH=前より高い山　HL=前より高い谷　LH=低い山　LL=低い谷（谷と山の取り方はAIの仮定）")
ax = axes(y + 82, 270); candles(ax, W); n = len(W); ma(ax, W20, 0, n, "#f09000", "平均線 20週")
marks(ax, W, swings(W, 2), 0, .7); ticks(ax, W.t, 9, "{y}年{m}月"); ax.set_xlim(-1, n + 12); ax.set_ylim(110, 157); ax.legend(loc="upper left", fontsize=13); now(ax, n)
lab(ax, n + .5, 147.6, f"今 {M.c.iloc[-1]:.2f}\n平均線 {W20.iloc[-1]:.2f}\nより上", RED)

# ---- 2 daily
y = 535
title(y, f"② 日足：上向き。ただし直近の上げは {retr_max:.0f}% までしか戻っていない（半分に遠い）",
      f"2023年4月末〜　橙=20日・紫=50日の平均線　青い矢印=測る波（日足の値幅の3倍で区切る）{LEG_L:.2f}→{LEG_HI:.2f}　茶色=戻しの目安の線")
a = int(D.index[D.t >= "2023-04-24"][0]); X = D.iloc[a:].reset_index(drop=True); n = len(X)
ax = axes(y + 82, 340); candles(ax, X); ma(ax, D20, a, n, "#f09000", "平均線 20日"); ma(ax, D50, a, n, "#8a4fd0", "平均線 50日")
x0, x1 = LEG_LO[1] - a, j - a
ax.annotate("", (x1, LEG_HI), (x0, LEG_L), arrowprops=dict(arrowstyle="-|>,head_length=.9,head_width=.45", color=BLUE, lw=3, alpha=.55), zorder=2)
ax.add_patch(Rectangle((x1, fib(.618)), n - x1 + 1, fib(.5) - fib(.618), color="#ffb000", alpha=.3, zorder=1))
for r, nm in [(.382, "38.2%"), (.5, "50%"), (.618, "61.8%"), (.786, "78.6%")]:
    hline(ax, fib(r), x0, n + 1, "#a06000", 1.4, "--"); lab(ax, n + 1.5, fib(r), f"{nm}  {fib(r):.2f}", "#8a4a00", box=False)
for v, nm, c_ in [(145.07, "6月の高値（今は下の支え）", GRN), (147.95, "9/15の高値（上の壁）", RED), (LEG_HI, "9/21の高値（上の壁）", RED)]:
    st = int(D.index[D.h.round(3) == round(v, 3)][-1]) - a if v != 145.07 and v != 147.95 else (int((D.h - v).abs().iloc[a:].idxmin()) - a)
    hline(ax, v, max(st, 0), n + 1, c_, 1.6); lab(ax, n + 1.5, v + (.35 if v == LEG_HI else -.1 if v == 147.95 else 0), f"{v:.2f} {nm}", c_, size=12, box=False)
marks(ax, X, PD, a, .25)
lab(ax, x0 - 2, LEG_L - 1.6, f"波の始まり {LEG_L:.2f}（{D.t[LEG_LO[1]].month}/{D.t[LEG_LO[1]].day}）", BLUE, ha="right")
ax.plot(n - 1, M.c.iloc[-1], "o", ms=9, color=RED, zorder=11)
lab(ax, n - 22, 149.9, f"今 {M.c.iloc[-1]:.2f}（高い所のまま）", RED, ha="right"); ax.annotate("", (n - 1.3, 147.75), (n - 22, 149.8), arrowprops=dict(arrowstyle="->", color=RED, lw=1.5), zorder=11)
ticks(ax, X.t, 10); ax.set_xlim(-1, n + 34); ax.set_ylim(131.6, 151); ax.legend(loc="upper left", fontsize=13); now(ax, n)

# ---- 3 H4
y = 985
title(y, f"③ 4時間足：流れは{H4D}。9/1からの上げの線は、もう下に割れている。すぐ上に壁",
      f"8/18〜9/22　緑の帯=床（昔の天井）　赤の帯=天井の壁　紫=斜めの線（一番安い所から・端は20本以上あけ・途中で{len(TC) if LINE else 0}回当たり・一番急な線。当たりの幅はAIの仮定）")
a = int(H4.index[H4.t >= "2023-08-18"][0]); X = w4; n = len(X); xr = n + 36
ax = axes(y + 82, 400); candles(ax, X)
ax.axhspan(CEIL_LO, CEIL_HI, color=RED, alpha=.14, zorder=1); ax.axhspan(FL_LO, FL_HI, color="#00a000", alpha=.22, zorder=1)
lab(ax, n + 1, 147.83, f"壁 {CEIL_LO}〜{CEIL_HI}（当たり5回）", RED, va="center")
lab(ax, n + 1, 147.40, f"床 {FL_LO}〜{FL_HI}\n昔の天井(9/13〜15に何度も)", GRN, va="top")
hline(ax, 148.00, n - 30, n + 1, "#666", 1.2, ":"); lab(ax, n + 1, 148.17, "148.00（きりのいい数字）", "#444", size=12)
hline(ax, LEG_HI, n - 6, n + 1, RED, 1.4); lab(ax, n + 1, LEG_HI + .08, f"9/21の高値 {LEG_HI:.2f}", RED, size=12)
if LINE:
    ax.plot([s0, n + 4], [lineat(s0), lineat(n + 4)], color=PUR, lw=2.4, zorder=8)
    for i in TC: ax.plot(i, low[i], "o", ms=13, mfc="none", mec=PUR, mew=2.2, zorder=11)
    for i, nm in ((s0, "始まり"), (e1, "終わり")): ax.plot(i, low[i], "s", ms=11, mfc="none", mec=PUR, mew=2.2, zorder=11); lab(ax, i + 2, low[i] - (.14 if i == s0 else .5), nm if i == s0 else "線の終わりの端", PUR, size=12, box=False)
    if BRK4 is not None:
        ax.annotate(f"斜めの線を実体で下に割った\n（{X.t[BRK4].month}/{X.t[BRK4].day}）", (BRK4, X.c[BRK4]), xytext=(BRK4 - 33, 148.45), fontsize=13, color=PUR,
                    arrowprops=dict(arrowstyle="->", color=PUR, lw=1.8), bbox=dict(fc="white", ec=PUR), zorder=12)
hline(ax, H4B[2], H4B[1] - a, n + 1, BLUE, 1.6, "--")
ax.annotate(f"最後の押し安値 {H4B[2]:.2f}\n（実体では割れていない）", (n - 3, H4B[2]), xytext=(n - 33, 145.55), fontsize=13, color=BLUE, arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.6), bbox=dict(fc="white", ec=BLUE), zorder=12)
marks(ax, X, swings(H4, 2), a, .06, skip=[("L", a + s0)])
ticks(ax, X.t, 12); ax.set_xlim(-1, xr); ax.set_ylim(144.1, 148.95); now(ax, n)
strips(y + 82 + 425, (mac4, sig4, his4, rsi4), a, n, xr, "4時間")

# ---- 4 H1
y = 1645
title(y, f"④ 1時間足：下向きに崩れた（押し安値 {H1B[2]:.2f} を実体で割った）。平均線2本の下",
      "9/14〜9/22 朝5時（1時間足は4時台まで）　橙=20本・紫=75本の平均線")
a = int(H1.index[H1.t >= "2023-09-14 09:00"][0]); X = H1.iloc[a:].reset_index(drop=True); n = len(X); xr = n + 36
ax = axes(y + 82, 300); candles(ax, X); ma(ax, S20, a, n, "#f09000", "平均線 20本"); ma(ax, S75, a, n, "#8a4fd0", "平均線 75本")
hline(ax, H1B[2], H1B[1] - a, n + 1, BLUE, 1.6, "--"); lab(ax, n + 1, H1B[2] - .02, f"押し安値 {H1B[2]:.2f}", BLUE)
lab(ax, n + 1, S20.iloc[-1] + .09, f"平均線20本 {S20.iloc[-1]:.2f}", "#b06000", size=12); lab(ax, n + 1, S75.iloc[-1] - .09, f"平均線75本 {S75.iloc[-1]:.2f}", "#6a2fb0", size=12)
marks(ax, X, swings(H1, 2), a, .04)
ib1 = int(X.index[(X.t > "2023-09-21 09:00") & (X.c < H1B[2])][0]); ax.annotate("実体で割った", (ib1, X.c[ib1]), xytext=(ib1 - 30, 147.27), fontsize=13, color=BLUE, arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.6), bbox=dict(fc="white", ec=BLUE), zorder=12)
ticks(ax, X.t, 12, "{m}/{d} {H}時"); ax.set_xlim(-1, xr); ax.set_ylim(146.82, 148.65); ax.legend(loc="upper left", fontsize=12); now(ax, n)
strips(y + 82 + 325, (mac1, sig1, his1, rsi1), a, n, xr, "1時間")

# ---- 5 M5
y = 2210
title(y, f"⑤ 5分足：二つ底 → 首の線を実体で {brk_pips:.1f} pips 抜け → 次の足も上。ただし抜け方は小さい",
      f"9/21 19時〜9/22 5時5分　ATR=ふだんの5分足1本の値幅（今 {A5[-1]*100:.1f} pips）　灰色の点線=上下が狭まる形（AIが目で引いた）")
a = int(M.index[M.t >= "2023-09-21 19:05"][0]); X = M.iloc[a:].reset_index(drop=True); n = len(X); xr = n + 66
ax = axes(y + 82, 440); candles(ax, X)
idx = lambda s: int(X.index[X.t == s][0])
i1, i2 = idx("2023-09-22 03:25"), idx("2023-09-22 04:25")
assert abs(X.l[i1] - B1) < .001 and abs(X.l[i2] - B2) < .001
for i, nm, v in ((i1, "底①", B1), (i2, "底②", B2)):
    ax.plot(i, v, "o", ms=20, mfc="none", mec=BLUE, mew=2.4, zorder=11); lab(ax, i, v - .05, f"{nm}\n{v:.3f}", BLUE, ha="center", va="top")
hline(ax, NECK, i1 - 8, n + 1, ORG, 2.6); ax.annotate(f"首の線 {NECK:.3f}", (i1 - 6, NECK), xytext=(i1 - 33, 147.70), fontsize=13, color=ORG, arrowprops=dict(arrowstyle="->", color=ORG, lw=1.4), bbox=dict(fc="white", ec=ORG), zorder=12)
for (p, q) in (("2023-09-22 01:40", "2023-09-22 04:05"), ("2023-09-22 02:35", "2023-09-22 04:25")):
    k_ = "h" if p.endswith("01:40") else "l"; p_, q_ = idx(p), idx(q); ax.plot([p_, q_], [X[k_][p_], X[k_][q_]], color="#555", lw=1.6, ls=":", zorder=7)
hline(ax, ENTRY, n - 4, n + 24, BLUE, 2.6); hline(ax, STOP, i1 - 8, n + 24, RED, 2.6); hline(ax, T1, n - .5, n + 24, GRN, 2.2); hline(ax, T2, n - .5, n + 24, GRN, 2.2)
ax.add_patch(Rectangle((n - .5, STOP), 24, risk, color=DN, alpha=.22, zorder=1)); ax.add_patch(Rectangle((n - .5, ENTRY), 24, T2 - ENTRY, color=UP, alpha=.16, zorder=1))
ax.axhspan(CEIL_LO, CEIL_HI, color=RED, alpha=.12, zorder=1)
lab(ax, n + 25, T2 + .03, f"利確② {T2:.3f}\n＝一番近い大きな壁\nもうけ÷損 = {rr2:.1f} 倍", GRN)
lab(ax, n + 25, T1 + .03, f"利確① {T1:.3f}\n＝底から首の高さ分\nもうけ÷損 = {rr1:.1f} 倍", GRN)
lab(ax, n + 25, ENTRY - .012, f"入る {ENTRY:.3f}", BLUE)
lab(ax, n + 25, STOP, f"損切り {STOP:.3f}\n（二つ底の下。\n割れたら形が崩れる）", RED)
ax.annotate(f"抜けた足（4:55）\n首の線の上へ {brk_pips:.1f} pips\n＝ATRの{brk_atr:.1f}倍（基準0.3倍）\n足の長さはATRの{body_brk:.1f}倍", (n - 2, X.h[n - 2]), xytext=(n - 46, 148.04), fontsize=13, color=ORG,
            arrowprops=dict(arrowstyle="->", color=ORG, lw=1.8), bbox=dict(fc="white", ec=ORG), zorder=12)
ax.annotate(f"確かめの足（5:00）陽線\n足の長さ ATRの{body_cf:.1f}倍（基準1倍に届かない）\n安値 {nxt.l:.3f}：首の線まで下げてすぐ上へ", (n - 1, X.l[n - 1]), xytext=(n + 5, 147.165), fontsize=13, color="#0a6b5a",
            arrowprops=dict(arrowstyle="->", color="#0a6b5a", lw=1.8), bbox=dict(fc="white", ec="#0a6b5a"), zorder=12)
ticks(ax, X.t, 12, "{H}時"); ax.set_xlim(-1, xr); ax.set_ylim(147.13, 148.22); now(ax, n)

# ---- 6 after
y = 2770
title(y, f"⑥ その後：利確①は{t_1.hour}時{t_1.minute:02d}分、利確②は{t_2.hour}時{t_2.minute:02d}分に届いた（損切りより先）",
      "9/22 の15分足（今より後の足を使うのはこの絵だけ）。売値で確認。「見送り」の場面が上がっても、条件の○×は変えない")
G = pd.concat([M, F], ignore_index=True); G = G[(G.t >= "2023-09-22 02:00") & (G.t < "2023-09-22 15:00")]
X = G.groupby(G.t.dt.floor("15min")).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
n = len(X); ax = axes(y + 82, 230); candles(ax, X); ie = 12.33
ax.axvline(ie, color=BLUE, lw=1.5, ls=":")
for v, s_, c_ in ((ENTRY, f"入る {ENTRY:.3f}", BLUE), (STOP, f"損切り {STOP:.3f}", RED), (T1, f"利確① {T1:.3f}", GRN), (T2, f"利確② {T2:.3f}", GRN)):
    hline(ax, v, ie, n, c_, 2.2); lab(ax, n + .5, v + (-.025 if v == ENTRY else .025 if v == T1 else 0), s_, c_)
for tt, v, s_ in ((t_1, T1, f"① {t_1:%H:%M}に到達 +{(T1-ENTRY)*100:.1f} pips"), (t_2, T2, f"② {t_2:%H:%M}に到達 +{(T2-ENTRY)*100:.1f} pips")):
    i = int(X.index[X.t <= tt][-1]); ax.plot(i, v, "*", ms=22, color="#ffd000", mec="#806000", zorder=12); lab(ax, i - 1, v + .06, s_, "#0a6b5a", ha="right")
old_px = ENTRY + OLD_PIPS / 100
iold = 13; ax.plot(iold, old_px, "X", ms=15, color=RED, zorder=12)
ax.annotate(f"昔の機械の実際：5時25分に首の線で降りた {OLD_PIPS} pips（約{old_px:.3f}）", (iold, old_px), xytext=(16, 147.34), fontsize=14, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=1.8), bbox=dict(fc="white", ec=RED), zorder=12)
ticks(ax, X.t, 4, "{H}時"); ax.set_xlim(-1, n + 7); ax.set_ylim(147.27, G.h.max() + .04)

# ---- 7 conditions
F4 = f"4時間足で{H4D}"
ev_none = "米の表では前後60分に発表なし。日本の表なし"
GROUPS = [
 ("1 大きな材料・危険な時間", [
  ("K01", "△", "経済の大きな向き", "金利差は買い向き（米10年4.35／日10年0.64）。中銀の姿勢・通貨の強弱は未確認"),
  ("K02", "△", "重要発表の予定表", "米の主な発表だけの写しがある。日銀などはない（指定の表は2022〜23年が空）"),
  ("K03", "？", "発表の前後60分は避ける", ev_none + "（記憶では日銀会合が約7時間後）"),
  ("K05", "△", "介入の危ない値段では買わない", "147.6は158〜162より下。要人の発言は集めていない（円の組は注意）"),
  ("K06", "△", "急落中の逆張り買いはしない", f"15時間で {LEG_HI:.2f}→147.32 と下げた後の最初の戻り。急落の線引きは資料にない")]),
 ("2 上の足の向き", [
  ("K07", "○", "週・日・4時間・1時間を全部見る", f"週={WD}・日={DD}・4時間={H4D}・1時間=下に崩れ"),
  ("K08", "△", "上の足に逆らわない", "週・日・4時間は上で買い向き。1時間は崩れていて逆"),
  ("K09", "△", "上の足の場所→下の足の形", f"4時間の床には来た。日足の半分戻しには来ていない（{retr_max:.0f}%まで）"),
  ("K10", "×", "すぐ先に壁があれば入らない", f"壁 {CEIL_LO}（+{(CEIL_LO-ENTRY)*100:.0f} pips）。ATR×3={A4*300:.0f} pipsの内側")]),
 ("3 高値と安値の並び（ダウ）", [
  ("K13", "○", "山と谷に印を付けて判定", "週・日・4時間・1時間の絵に HH/HL/LH/LL を描いた"),
  ("K14", "○", "実体で割るまで流れは続く", f"4時間は {H4B[2]:.2f} をヒゲだけ→続く。1時間は実体で割った→崩れ"),
  ("K15", "○", "流れと同じ向きに入る", F4 + "、入りも買い（基準は4時間足）")]),
 ("4 線と形", [
  ("K17", "○", "斜めの線の引き方（持ち主の決まり）", f"9/1の最安値から。端は{e1-s0}本離れ、途中{len(TC)}回当たり"),
  ("K18", "○", "線が複数なら一番急な線", f"引ける{len(cand)}本のうち一番急な線を残した"),
  ("K20", "○", "条件を足して線を消さない", "線は消えていない（実体で割らない等はAIの仮定）"),
  ("K22", "○", "斜めの線も実際に使う", "斜めの線は下に割れた＝買いに不利な材料"),
  ("K23", "×" if crosses >= 3 else "△", "水平の線の4つの関門", f"147.43〜.50：当たり3回以上・147.50に近いが、5週で{crosses}回割れた"),
  ("K24", "○", "線でなく帯で待ち、反転を見る", f"床の帯 {FL_LO}〜{FL_HI} の所で二つ底が出てから"),
  ("K25", "○", "狭まる形の中では入らない", "5分足の狭まる形（目で見た）を上に抜けた後"),
  ("K27", "△", "抜けただけで買わない（3つの印）", "ため=あり／上の足=1時間は逆／線の先の注文=見えない"),
  ("K28", "○", "実体でATR×0.3以上抜け次も同じ向き", f"{brk_pips:.1f} pips＝{brk_atr:.1f}倍。次の足も陽線")]),
 ("5 三つの根拠と形", [
  ("K29", "×", "三つの根拠（半分戻し・形・転換線）", "半分戻しがないので三つそろわない"),
  ("K30", "△", "根拠の数で大きさを決める", "形＝あり、転換線＝半分 → 多くて2つ（本命ではない）"),
  ("K31", "×", "根拠A：半分〜6割の戻し", f"戻しは{retr_max:.0f}%まで（半分は {fib(.5):.2f}）"),
  ("K33", "○", "根拠B：下の足の反転の形が完成", "二つ底が首の線の実体抜けで完成"),
  ("K34", "○", "二つ底の高さはほぼ同じ", f"差 {(B2-B1)*100:.1f} pips＝ATRの{(B2-B1)/A5[ib]:.1f}倍（0.5倍以内）。間の山 {(NECK-B1)*100:.1f} pips"),
  ("K36", "△", "根拠C：昔の天井が床に変わる", "147.45は9/13〜15の天井→9/15上抜け→床。前にも何度も行き来"),
  ("K38", "△", "どの形を見分けるか明記", "見たのは二つ底だけ。三尊・旗・三角・くさびなどは見分けていない"),
  ("K39", "？", "波を形として認識し見せて確かめる", "前のアプリの方法との照合・持ち主の確認はまだ")]),
 ("6 入る合図", [
  ("K40", "×", "根拠の場所で反転のろうそく足", "床の上で陽線は出たが、下の決まった形ではない"),
  ("K41", "○", "確かめの足の種類を決めておく", "ピンバー=ヒゲが実体の2倍超／包み／はらみ／大陽線=実体ATR以上：" + ("・".join(types) if types else "どれもなし")),
  ("K42", "×", "確かめの足はATR×1以上", f"抜けた足 {body_brk:.1f}倍、次の足 {body_cf:.1f}倍"),
  ("K43", "△", "首の線に戻って止まるか", "「抜けで入る」型。次の足が首の線まで下げただけ（戻り待ちではない）")]),
 ("7 指標（平均線・MACD・RSI）は助けだけ", [
  ("K44", "○", "指標だけを理由にしない", "理由は二つ底。指標は向きの決め手にしていない"),
  ("K45", "△", "指標は相場の状態で読む", "流れのある場面：RSIの逆張りに使わない。ボリンジャーは描いていない")]),
 ("8 そろい具合", [
  ("K47", "○", "入る前の8項目を記録", "下の表に記録（賛成5・反対3・不明0）"),
  ("K48", "×", "迷うなら入らない", "賛成と反対が割れている→本来は見送り"),
  ("K49", "△", "5つの軸の数（3〜4は候補どまり）", "下の表：5軸のうち3 → 本命(5)ではない"),
  ("K50", "×", "6つの質問が全部はい", "下の表：はい2・いいえ4 → 待つ")]),
 ("9 損切りと利確", [
  ("K52", "○", "入る前に決めて動かさない", "この絵の損切り・利確は入る前の足だけで決めた"),
  ("K53", "○", "根拠が崩れる所に損切り", f"二つ底の下 {(B1-STOP)*100:.1f} pips（下の 147.32 は今日のヒゲ）"),
  ("K54", "○", "値幅だけで決めた損切りは不可", "チャートの場所（二つ底の下）で決めた"),
  ("K56", "×", "もうけは損の2倍以上", f"損{risk*100:.1f}に対し ①{rr1:.1f}倍・②{rr2:.1f}倍 → 入らない"),
  ("K57", "○", "利確はチャートの実際の場所", f"①二つ底の高さ分 {T1:.3f}　②一番近い壁 {T2:.3f}")]),
 ("10 後で振り返る", [("K59", "○", "結果の後に振り返る", "下の振り返りに書いた")]),
]
req = conditions_gate.required_ids()
ids = [r[0] for g, rs in GROUPS for r in rs]
assert ids == req, (set(req) ^ set(ids))
COL = {"○": GRN, "×": RED, "△": "#b06000", "？": "#555"}
y = 3125
title(y, "⑦ 条件ごとの結果：資料の必須45項目（この場面で　○=満たす　×=満たさない　△=半分　？=確かめていない）", "左＝条件、右＝この場面の事実（値段か数）")
y += 68
for g, rows in GROUPS:
    txt(40, y, g, 14, "#0b2a6b", bbox=dict(fc="#e8eef8", ec="none", pad=2.5)); y += 29
    for k, m_, item, fact in rows:
        assert len(item) <= 22, item
        txt(52, y - 2, m_, 17, COL[m_]); txt(88, y, item, 13.5); t = txt(505, y, fact, 13.5, "#222"); y += 23
        fig.canvas.draw_idle(); r = t.get_window_extent(fig.canvas.get_renderer()); assert r.x1 < Wpx - 10, (k, r.x1)
    y += 3
cnt = {k: sum(1 for _, rs in GROUPS for r in rs if r[1] == k) for k in COL}
txt(800, y + 4, f"45項目の数：○ {cnt['○']}　× {cnt['×']}　△ {cnt['△']}　？ {cnt['？']}", 19, ha="center", bbox=dict(fc="#fffbe0", ec="#999")); y += 52

def block(x, y, head, lines, w=13):
    txt(x, y, head, 14, "#0b2a6b", bbox=dict(fc="#e8eef8", ec="none", pad=2.5)); y += 28
    for m_, s in lines:
        if m_: txt(x + 6, y - 1, m_, 14, COL.get(m_, "#111"))
        txt(x + 32, y, s, w); y += 23
    return y
b1 = block(40, y, "8項目の記録（○賛成 ×反対）", [("○", "上の足の向き：週・日・4時間は上"), ("○", "ダウ：4時間は上"), ("○", "支えと抵抗：床の上"), ("○", "形：二つ底が完成"),
    ("×", "ろうそく：決まった形なし"), ("×", "指標：1時間は平均線の下・下向き"), ("○", "ファンダ：金利差は買い向き"), ("×", "危ない位置：すぐ上に壁")])
b2 = block(560, y, "5つの軸（○数える）", [("○", "ダウ（4時間）"), ("○", "線（首の線・床）"), ("×", "平均線（1時間2本の下）"), ("×", "MACD・RSI（下向き）"), ("○", "値動き（首の線抜け）")])
b3 = block(1040, y, "6つの質問", [("×", "ダウの向きは明確？（1時間崩れ）"), ("○", "支える線が引ける？"), ("×", "上の足と下の足が一致？"), ("×", "平均線が味方？（記録のみ）"), ("×", "はっきりした値動き？"), ("○", "損切りの場所が明確？")])
y = max(b1, b2, b3) + 8
y = block(40, y, "振り返り（この1回）", [(None, "そろっていた：二つ底と首の線抜け、週・日・4時間の上向き。　欠けていた：半分戻し、確かめの足、1時間の向き、上の空き。"),
    (None, "入らない理由：すぐ上の壁ともうけが損の2倍未満。　上の足に逆らった：1時間足。　ファンダ：金利差には逆らっていない。　線と根拠：あるが弱い。"),
    (None, "損切りの位置：二つ底の下で、利確②までには触れていない。　入る位置：壁まで近すぎた。")]) + 8
b1 = block(40, y, "持ち主の項目（45の数に入れない）", [("○", "平均線・MACD・RSI を絵に描いた"), ("？", "MSA・周期：意味をまだ聞けていない"), ("×", "伸びる間は持つ・逆なら引く・勢いがなければ撤退：この絵の降り方に入っていない"), ("×", "細かい版（足を下げて何度も入る）：この絵ではやらない")])
y = b1 + 10
with contextlib.redirect_stdout(io.StringIO()):
    banner = conditions_gate.require(HERE.parent)
head, _, miss = banner.partition(" 入っていない: ")
head = head.replace(" ※", "\n※")
txt(40, y, head + ("\n入っていない: " + miss if miss else ""), 12.5, "#333", linespacing=1.5); y += 80
txt(40, y, "この絵は道具の見本（実験）。王道の検証ではない。study_gate は通していない。場面は結果で選んでいない。合計や勝率は出していない。", 12.5, "#333"); y += 30
assert y < Hpx, y
OUT = ROOT / "docs/research/one_sample/v2_sample.png"
fig.savefig(OUT); plt.close(fig)
from PIL import Image
im = Image.open(OUT).convert("RGB").crop((0, 0, Wpx, int(y) + 8)).quantize(256, dither=Image.Dither.NONE); im.save(OUT, optimize=True)
print(im.size, OUT.stat().st_size, cnt)
print("CHECK weekly", WD, "daily", DD, "h4", H4D, H4B[1:3], "h1", H1D, H1B[1:3], "leg", LEG_L, LEG_HI, "retr", retr, retr_max)
print("CHECK line", LINE and (str(w4.t[s0]), low[s0], str(w4.t[e1]), low[e1], len(TC), len(cand), str(w4.t[BRK4])), "crosses", crosses)
print("CHECK m5", str(brk.t), brk.c, brk_pips, brk_atr, body_brk, body_cf, types, "A4", A4, "rr", rr1, rr2, "t", t_1, t_2, t_stop)
