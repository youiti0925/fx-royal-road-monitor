"""python -B gen.py [ids...] | --v2 | --lookahead [ids...]     実験 / EXPERIMENT. Decision pictures only; no results are computed.
ids: s01..s20 (default all). --v2 draws the v2 sample scene (2023-09-21 20:05 UTC buy) into the scratch folder for the must-pass.
--lookahead: rebuild with every row after the decision time deleted and compare PNG bytes and facts.
Every definition here that is not in the materials is listed in ../ASSUMPTIONS.csv."""
import sys, io, json, unicodedata
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/wave_pick/code"))
from pics import np, pd, plt, JST            # noqa: E402  (same fonts and time shift as v2)
from wp import reversal                      # noqa: E402
import own                                   # noqa: E402
from matplotlib.patches import Rectangle    # noqa: E402
from PIL import Image                        # noqa: E402

OUT = ROOT / "docs/research/sheet20"
TMP = Path("/tmp/claude-0/s/297670254253/scratchpad/sheet20_tmp")
T0, TEND = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
UP, DN, RED, BLUE, GRN, ORG, PUR = "#1a9b8a", "#e04848", "#c00000", "#0044dd", "#007a00", "#b86000", "#7a00cc"
EV_NAMES = {"ism_m": "ISM製造業", "ism_s": "ISM非製造業", "unemp": "失業率", "nfp": "雇用者数", "ahe_mm": "平均時給", "cpi_yy": "CPI前年比", "cpi_mm": "CPI前月比",
            "core_mm": "コアCPI", "retail_mm": "小売売上", "retail_core_mm": "コア小売", "rate": "米の政策金利(FOMC)"}
Wpx = 1600


# ================= data =================
def load_m1():
    m = own.load()
    return m[(m.t >= T0) & (m.t < TEND)].reset_index(drop=True)


def atr(x):
    pc = x.c.shift().fillna(x.c); tr = np.maximum(x.h, pc) - np.minimum(x.l, pc)
    return tr.ewm(alpha=1/14, adjust=False).mean().values


def frames(m1):
    """H4 / H1 as core.load_bars, M5 as one_sample/raw.py. Times: t = bar start JST, end = bar close UTC."""
    out = {}
    for tf in ("H4", "H1"):
        b = own.bars(m1, tf)
        start, end = pd.DatetimeIndex(b["start"]), pd.DatetimeIndex(b["end"])
        keep = np.asarray(end <= TEND)
        if tf == "H4":
            ny = start.tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        out[tf] = pd.DataFrame(dict(t=(start + JST)[keep], end=end[keep], **{k: b[k][keep] for k in "ohlc"}))
    g = m1.set_index("t").resample("5min", label="left", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    out["M5"] = pd.DataFrame(dict(t=g.index + JST, end=g.index + pd.Timedelta("5min"), o=g.BidOpen.values, h=g.BidHigh.values, l=g.BidLow.values, c=g.BidClose.values))
    for k in out:
        out[k] = out[k][out[k].t >= T0].reset_index(drop=True)
    return out


def calendar():
    """news_surprise/data/events.csv: New York release times. (The 'utc' column of ff_usd_2022_2024jan.csv is off for many rows.)"""
    e = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv", dtype=str)
    t = pd.to_datetime(e.date + " " + e.ny_time)
    e["utc"] = t.dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    return e.rename(columns=dict(series="Event", actual="Actual", forecast="Forecast"))


def yields():
    r = ROOT / "research_pdca/rates_direction/data"
    f = lambda n: pd.read_csv(r / f"{n}.csv", parse_dates=["observation_date"]).dropna().set_index("observation_date")[n].astype(float)
    return f("DGS10"), f("IRLTLT01JPM156N")


def cut(F, T):
    return {k: v[v.end <= T].reset_index(drop=True) for k, v in F.items()}


def daily_weekly(H1):
    """from closed H1 bars; day boundary 07:00 JST, weekend crumbs go to the neighbouring weekday (v2)."""
    day = (H1.t - pd.Timedelta("7h")).dt.normalize()
    day = day + pd.to_timedelta(np.where(day.dt.dayofweek == 6, 1, np.where(day.dt.dayofweek == 5, -1, 0)), unit="D")

    def agg(key):
        g = H1.groupby(key).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        g["t"] = [k.start_time if isinstance(k, pd.Period) else k for k in g.index]
        return g.reset_index(drop=True)
    return agg(day.values), agg(day.dt.to_period("W").values)


# ================= definitions =================
def swings(x, k):
    """zigzag pivots [(H/L, bar, price, label)], reversal of k x ATR14."""
    P = []
    for P in reversal({"h": x.h.values, "l": x.l.values, "a": atr(x)}, k): pass
    out, last = [], {}
    for p in P:
        s, i, v = p[0], int(p[1]), float(p[2])
        lab = "" if s not in last else (("HH" if v > last[s] else "LH") if s == "H" else ("HL" if v > last[s] else "LL"))
        last[s] = v; out.append((s, i, v, lab))
    return out


def dow(x, k):
    """latest HH or LL decides the trend; it ends only when a candle body close breaks the pullback before it (K14)."""
    P = swings(x, k); H = [p for p in P if p[0] == "H"]; L = [p for p in P if p[0] == "L"]
    r = dict(P=P, state="判定できない", base=None, broke=None, lastH=H[-1][3] if H and H[-1][3] else "—", lastL=L[-1][3] if L and L[-1][3] else "—", sign=0)
    ex = [p for p in P if p[3] in ("HH", "LL")]
    if not ex: return r
    top = ex[-1]; sg = 1 if top[3] == "HH" else -1
    base = [p for p in P if p[0] == ("L" if sg > 0 else "H") and p[1] < top[1]]
    if not base: return r
    base = base[-1]
    br = np.flatnonzero(sg * (x.c.values[top[1] + 1:] - base[2]) < 0)
    r.update(base=base, sign=sg)
    if len(br):
        r.update(state=("上の流れが崩れた" if sg > 0 else "下の流れが崩れた"), broke=top[1] + 1 + int(br[0]))
    else:
        r.update(state="上" if sg > 0 else "下")
    return r


def dow_text(r):
    if r["base"] is None: return f"ダウ: 判定できない（山と谷が足りない。最後の山={r['lastH']} 谷={r['lastL']}）"
    word = "押し安値" if r["sign"] > 0 else "戻り高値"
    tail = f"{word} {r['base'][2]:.3f} を実体で" + ("割った" if r["sign"] > 0 else "超えた") if r["broke"] is not None else \
           f"{word} {r['base'][2]:.3f} は実体で" + ("割れていない" if r["sign"] > 0 else "超えていない")
    return f"ダウ: {r['state']}（{tail}。最後の山={r['lastH']} 谷={r['lastL']}）"


def macd_rsi(c):
    mac = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean(); sig = mac.ewm(span=9, adjust=False).mean()
    dl = c.diff()
    rsi = 100 - 100 / (1 + dl.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-dl.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean())
    return mac, sig, mac - sig, rsi


def levels(x, width, k=2):
    """horizontal levels: pivot highs and lows (k bars each side) grouped into bands no wider than width.
    -> [dict(lo, hi, n touches >= 4 bars apart, nh as ceiling, nl as floor)]."""
    h, l = x.h.values, x.l.values; P = []
    for i in range(k, len(x) - k):
        if h[i] >= h[i - k:i + k + 1].max(): P.append((h[i], i, "H"))
        if l[i] <= l[i - k:i + k + 1].min(): P.append((l[i], i, "L"))
    P.sort(); left = list(range(len(P))); out = []
    while left:                                   # densest band first
        best = None
        for a in left:
            g = [b for b in left if 0 <= P[b][0] - P[a][0] <= width + 1e-9]
            kept = []
            for b in sorted(g, key=lambda b: P[b][1]):
                if not kept or P[b][1] - P[kept[-1]][1] >= 4: kept.append(b)
            key = (len(kept), len(g), -P[a][0])
            if best is None or key > best[0]: best = (key, g, kept)
        _, g, kept = best
        out.append(dict(lo=float(min(P[b][0] for b in g)), hi=float(max(P[b][0] for b in g)), n=len(kept),
                        nh=sum(P[b][2] == "H" for b in kept), nl=sum(P[b][2] == "L" for b in kept)))
        left = [b for b in left if b not in g]
    return sorted(out, key=lambda q: q["lo"])


def crossings(c, lo, hi):
    side = np.where(c > hi, 1, np.where(c < lo, -1, 0)); side = side[side != 0]
    return int((np.diff(side) != 0).sum())


def trendline(w, sg, A):
    """owner rule (K17/K18), v2 code; for sells the prices are mirrored. -> None or dict(s0, e, sl, v0, touches, n_lines, broke)."""
    low = (w.l if sg > 0 else -w.h).values; body = (np.minimum(w.o, w.c) if sg > 0 else -np.maximum(w.o, w.c)).values
    close = sg * w.c.values; n = len(w); s0 = int(np.argmin(low)); cand = []
    for e in range(s0 + 20, n):
        sl = (low[e] - low[s0]) / (e - s0); ln = low[s0] + sl * (np.arange(n) - s0)
        if sl <= 0 or (body[s0:e+1] < ln[s0:e+1] - .02).any(): continue
        tc = []
        for i in range(s0 + 3, e - 2):
            if abs(low[i] - ln[i]) <= .25 * A and (not tc or i - tc[-1] >= 4): tc.append(i)
        if len(tc) >= 2: cand.append((sl, e, tc))
    if not cand: return None
    sl, e, tc = max(cand)
    br = next((i for i in range(e + 1, n) if close[i] < low[s0] + sl * (i - s0)), None)
    return dict(s0=s0, e=e, sl=sg * sl, v0=sg * low[s0], touches=tc, n_lines=len(cand), broke=br)


def candle_types(M, i, sg, a):
    r, p = M.iloc[i], M.iloc[i - 1]; body = abs(r.c - r.o); lw = min(r.o, r.c) - r.l; uw = r.h - max(r.o, r.c); out = []
    if lw > 2 * body: out.append("ピンバー(下ヒゲ)")
    if uw > 2 * body: out.append("ピンバー(上ヒゲ)")
    if sg * (r.c - r.o) > 0 and sg * (p.c - p.o) < 0 and sg * (r.o - p.c) <= 0 and sg * (r.c - p.o) >= 0: out.append("包み足")
    if r.h <= p.h and r.l >= p.l: out.append("はらみ足")
    if body >= a: out.append("大陽線" if r.c > r.o else "大陰線")
    return out


# ================= facts =================
def facts(S, F, cal, yl):
    """S = scene dict; F = frames already cut at the decision time."""
    T = pd.Timestamp(S["decision_utc"]); NOW = T + JST; sg = 1 if S["side"] == "buy" else -1
    H4, H1, M = F["H4"], F["H1"], F["M5"]
    assert all(v.end.iloc[-1] <= T for v in F.values())
    D, W = daily_weekly(H1)
    assert M.end.iloc[-1] == T, (M.end.iloc[-1], T)
    f = dict(S=S, T=T, NOW=NOW, sg=sg, D=D, W=W, H4=H4, H1=H1, M=M)
    f["price"] = float(M.c.iloc[-1])
    f["atr"] = dict(M5=atr(M), H1=atr(H1)[-1], H4=atr(H4)[-1], D=atr(D)[-1])
    A5 = f["atr"]["M5"]; A4 = f["atr"]["H4"]
    f["dow"] = dict(W=dow(W, 2), D=dow(D, 3), H4=dow(H4, 2), H1=dow(H1, 2))
    # ---- pattern, entry, stop, targets
    p1, p2, neck, entry, stop = float(S["extreme1"]), float(S["extreme2"]), float(S["neckline"]), float(S["entry"]), float(S["stop"])
    ext = min(p1, p2) if sg > 0 else max(p1, p2)
    t1_bar, tn_bar, t2_bar = (pd.Timestamp(S[k]) + JST for k in ("extreme1_bar_utc", "neck_bar_utc", "extreme2_bar_utc"))
    ix = lambda t: int(M.index[M.t == t][0])
    i1, iN, i2 = ix(t1_bar), ix(tn_bar), ix(t2_bar)
    col = "l" if sg > 0 else "h"
    assert abs(M[col][i1] - p1) < 1e-3 and abs(M[col][i2] - p2) < 1e-3, "pattern points not on their bars"
    ic = len(M) - 1; ib = ic - 1
    brk, cf = M.iloc[ib], M.iloc[ic]
    assert sg * (brk.c - neck) > 0.3 * A5[ib] - 2e-3 and sg * (cf.c - brk.c) > 0, "break / next bar do not match E2"
    T1 = neck + (neck - ext); risk = sg * (entry - stop)
    f.update(p1=p1, p2=p2, neck=neck, entry=entry, stop=stop, ext=ext, i1=i1, iN=iN, i2=i2, ib=ib, ic=ic, T1=T1, risk=risk)
    f["brk_pips"] = sg * (brk.c - neck) * 100; f["brk_atr"] = sg * (brk.c - neck) / A5[ib]
    f["body_brk"] = sg * (brk.c - brk.o) / A5[ib]; f["body_cf"] = sg * (cf.c - cf.o) / A5[ic]
    f["retest_pips"] = sg * ((cf.l if sg > 0 else cf.h) - neck) * 100; f["retest_atr"] = f["retest_pips"] / 100 / A5[ic]
    f["types_brk"] = candle_types(M, ib, sg, A5[ib]); f["types_cf"] = candle_types(M, ic, sg, A5[ic])
    # ---- H4 window, levels, line
    start = (NOW - pd.Timedelta("35D")).normalize()
    w4 = H4[H4.t >= start].reset_index(drop=True); f["w4"] = w4; f["w4a"] = len(H4) - len(w4)
    f["levels"] = levels(w4, .25 * A4)
    ahead = lambda q: sg * ((q["lo"] if sg > 0 else q["hi"]) - entry) > 0
    near = lambda q: q["lo"] if sg > 0 else q["hi"]
    dpiv = [float(v) for i in range(3, len(D) - 3) for v in
            ([D.h[i]] if D.h[i] >= D.h[i - 3:i + 4].max() else []) + ([D.l[i]] if D.l[i] <= D.l[i - 3:i + 4].min() else [])]
    big = lambda q: q["n"] >= 3 and any(q["lo"] - 1e-9 <= v <= q["hi"] + 1e-9 for v in dpiv)        # K23: 3+ touches, also drawable on the daily
    major = sorted([q for q in f["levels"] if big(q) and ahead(q)], key=lambda q: sg * near(q))
    f["T2_from"] = "4時間足5週の帯"
    if not major:
        w26 = H4[H4.t >= (NOW - pd.Timedelta("182D")).normalize()].reset_index(drop=True)
        major = sorted([q for q in levels(w26, .25 * A4) if big(q) and ahead(q)], key=lambda q: sg * near(q))
        f["T2_from"] = "4時間足半年の帯"
    f["major"] = major[0] if major else None
    f["T2"] = near(major[0]) if major else None
    if not major:
        cand = [v for v in dpiv if sg * (v - entry) > 0]
        if cand:
            f["T2"] = min(cand, key=lambda v: sg * v); f["T2_from"] = "日足の山谷（4時間足の帯は条件を満たすものなし）"
    lim = f["T2"]
    f["weak"] = sorted([q for q in f["levels"] if q is not f["major"] and ahead(q) and (lim is None or sg * (near(q) - lim) < 0)], key=lambda q: sg * near(q))
    behind = sorted([q for q in f["levels"] if q["n"] >= 3 and sg * ((q["hi"] if sg > 0 else q["lo"]) - f["price"]) <= 0], key=lambda q: -sg * q["lo"])
    f["behind"] = behind[0] if behind else None
    zone = [q for q in f["levels"] if q["n"] >= 2 and q["lo"] - .25 * A4 <= ext <= q["hi"] + .25 * A4]
    f["zone"] = max(zone, key=lambda q: q["n"]) if zone else None
    rn = (np.floor(entry) + 1) if sg > 0 else (np.ceil(entry) - 1)
    half = (np.floor(entry * 2) + 1) / 2 if sg > 0 else (np.ceil(entry * 2) - 1) / 2
    f["round"], f["half"] = float(rn), float(half)
    dv = D.h.values if sg > 0 else D.l.values; dp = []
    for i in range(3, len(D) - 3):
        if sg * dv[i] >= (sg * dv[i - 3:i + 4]).max() and sg * (dv[i] - entry) > 0: dp.append((float(dv[i]), D.t[i]))
    f["dwall"] = min(dp, key=lambda q: sg * q[0]) if dp else None
    wv = W.h.values if sg > 0 else W.l.values; wp_ = []
    for i in range(2, len(W) - 2):
        if sg * wv[i] >= (sg * wv[i - 2:i + 3]).max() and sg * (wv[i] - entry) > 0: wp_.append((float(wv[i]), W.t[i]))
    f["wwall"] = min(wp_, key=lambda q: sg * q[0]) if wp_ else None
    walls = [(sg * (v - entry) * 100, v, n) for v, n in ([(near(f["major"]), "4時間と日足の帯")] if f["major"] else []) +
             ([(f["dwall"][0], "日足の山谷")] if f["dwall"] else []) + ([(f["wwall"][0], "週足の山谷")] if f["wwall"] else []) + [(f["round"], "きりのいい数字(円)")]]
    f["wall"] = min(walls)
    f["line"] = trendline(w4, sg, A4)
    # ---- daily leg
    PD = f["dow"]["D"]["P"]
    f["leg"] = None
    if PD:
        s, i, v, _ = PD[-1]; up = 1 if s == "L" else -1
        if i < len(D) - 1:
            seg = (D.h if up > 0 else D.l).values[i:]
            j = i + int(np.argmax(up * seg)); E = float((D.h if up > 0 else D.l)[j]); size = up * (E - v)
            if size > 0:
                after = (D.l if up > 0 else D.h).values[j:]
                worst = after.min() if up > 0 else after.max()
                fib = {r: E - up * size * r for r in (.382, .5, .618, .786)}
                f["leg"] = dict(up=up, i=i, j=j, S=v, E=E, retr=up * (E - f["price"]) / size * 100, retr_max=up * (E - worst) / size * 100, fib=fib)
    # ---- averages, indicators
    f["ma"] = dict(W20=W.c.rolling(20).mean(), D20=D.c.rolling(20).mean(), D50=D.c.rolling(50).mean(), S20=H1.c.rolling(20).mean(), S75=H1.c.rolling(75).mean())
    f["ind4"], f["ind1"] = macd_rsi(H4.c), macd_rsi(H1.c)
    # ---- last 24 h
    last = M[M.end > T - pd.Timedelta("24h")]
    f["d_hi"] = (float(last.h.max()), last.t[last.h.idxmax()]); f["d_lo"] = (float(last.l.min()), last.t[last.l.idxmin()])
    # ---- calendar: values only for releases at or before T
    around = cal[(cal.utc >= T - pd.Timedelta("60min")) & (cal.utc <= T + pd.Timedelta("60min"))]
    nxt = cal[(cal.utc > T) & (cal.utc <= T + pd.Timedelta("24h"))]
    prv = cal[cal.utc <= T]
    name = lambda r: EV_NAMES.get(r.Event, r.Event)
    f["ev_around"] = [f"{(r.utc + JST):%m/%d %H:%M} {name(r)}" for r in around.itertuples()]
    f["ev_next"] = [f"{(r.utc + JST):%m/%d %H:%M} {name(r)}" for r in nxt.itertuples()]
    f["ev_prev"] = [f"{(r.utc + JST):%m/%d %H:%M} {name(r)} 結果{r.Actual}/予想{r.Forecast}" for r in prv[prv.utc == prv.utc.max()].itertuples()] if len(prv) else []
    us, jp = yields() if yl is None else yl
    nyd = (T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).normalize()
    u = us[us.index < nyd]; mon = (nyd.to_period("M") - 1).to_timestamp(); j = jp[jp.index <= mon]
    if len(u) > 21 and len(j):
        u0, u20 = float(u.iloc[-1]), float(u.iloc[-21]); jm = float(j.iloc[-1])
        j20 = float(jp[jp.index <= (u.index[-21].to_period("M") - 1).to_timestamp()].iloc[-1])
        f["yld"] = dict(us=u0, us_date=u.index[-1], jp=jm, jp_month=j.index[-1], diff=u0 - jm, diff20=u20 - j20)
    else:
        f["yld"] = None
    return f


# ================= drawing =================
class Sheet:
    def __init__(self, height):
        self.H = height
        self.fig = plt.figure(figsize=(Wpx / 100, height / 100), dpi=100)

    def Y(self, px): return 1 - px / self.H

    def txt(self, x, y, s, size=15, c="#111", **kw):
        kw.setdefault("va", "top"); return self.fig.text(x / Wpx, self.Y(y), s, fontsize=size, color=c, **kw)

    def axes(self, top, h):
        return self.fig.add_axes([80 / Wpx, self.Y(top + h), 1490 / Wpx, h / self.H])


def width(s):
    return sum(1.0 if unicodedata.east_asian_width(c) in "WFA" else .56 for c in s)


def wrap(s, limit):
    """break at 全角 spaces / 。 so numbers are not cut; hard break only if one piece is too long."""
    pieces, cur = [], ""
    for c in s:
        cur += c
        if c in "　。、 ）": pieces.append(cur); cur = ""
    pieces.append(cur)
    lines, line = [], ""
    for p in pieces:
        if line and width(line + p) > limit: lines.append(line); line = ""
        line += p
        while width(line) > limit:
            k = len(line)
            while width(line[:k]) > limit: k -= 1
            lines.append(line[:k]); line = line[k:]
    if line: lines.append(line)
    return lines


def candles(ax, x, w=.72):
    o, h, l, c = (x[k].values for k in "ohlc"); k = np.arange(len(o)); up = c >= o; mn = (h.max() - l.min()) * .0015
    for m_, col in ((up, UP), (~up, DN)):
        ax.vlines(k[m_], l[m_], h[m_], color=col, lw=1.2, zorder=3)
        ax.bar(k[m_], np.maximum(np.abs(c - o), mn)[m_], w, np.minimum(o, c)[m_], color=col, zorder=4)
    ax.grid(alpha=.3); ax.tick_params(labelsize=13); ax.set_facecolor("#fbfbfd")


def ticks(ax, t, count, fmt):
    x0, x1 = ax.get_xlim(); step = max(1, len(t) // count, int(np.ceil((x1 - x0) / 13))); ix = list(range(0, len(t), step))
    ax.set_xticks(ix, [fmt.format(y=t.iloc[i].year % 100, m=t.iloc[i].month, d=t.iloc[i].day, H=t.iloc[i].hour, M=t.iloc[i].minute) for i in ix])


def hline(ax, y, x0, x1, c, lw=2, ls="-"): ax.plot([x0, x1], [y, y], color=c, lw=lw, ls=ls, zorder=6)


def now(ax, n):
    ax.axvline(n - .5, color=RED, lw=1.6, zorder=2); ax.text(n - .5, 1.003, "今", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=15, color=RED)


def marks(ax, x, P, a, size=12):
    lo, hi = ax.get_ylim(); pad = (hi - lo) * .012
    for s, i, v, l in P:
        if i < a or not l or not lo < v < hi: continue
        ax.text(i - a, v + pad if s == "H" else v - pad, l, fontsize=size, color="#222", ha="center", va="bottom" if s == "H" else "top", zorder=11, clip_on=True)


def rlabels(ax, x, items, size=12.5):
    """right-margin labels [(price, text, colour)]: spread so they never overlap; a leader goes to the true price."""
    if not items: return
    lo, hi = ax.get_ylim(); hpx = ax.get_position().height * ax.figure.get_figheight() * ax.figure.dpi
    per = (hi - lo) / hpx; lh = size * 1.39 * 1.25
    it = []
    for v, s, c in sorted(items, key=lambda q: q[0]):
        off = not lo <= v <= hi
        if off: s = s + ("\n（画面の上の外 ↑）" if v > hi else "\n（画面の下の外 ↓）")
        n = s.count("\n") + 1
        it.append([min(max(v, lo), hi), s, c, (n * lh + 7) * per, v])
    y = [min(max(q[0] - q[3] / 2, lo), hi - q[3]) for q in it]
    for i in range(1, len(it)): y[i] = max(y[i], y[i - 1] + it[i - 1][3])
    over = y[-1] + it[-1][3] - hi
    if over > 0:
        y[-1] -= over
        for i in range(len(it) - 2, -1, -1): y[i] = min(y[i], y[i + 1] - it[i][3])
    for yy, (v, s, c, h, raw) in zip(y, it):
        mid = yy + h / 2
        ax.plot([x, x + 2.2], [v, mid], color=c, lw=.9, zorder=11.5, clip_on=False)
        ax.text(x + 2.2, mid, s, fontsize=size, color=c, va="center", ha="left", zorder=12, clip_on=False, bbox=dict(fc="white", ec=c, pad=2.5, lw=1))


def strips(sh, top, ind, a, n, xr, name):
    mac, sig, his, rsi = ind; k = np.arange(n); hh = his.values[a:a+n]
    m_ = sh.axes(top, 70); m_.bar(k, hh, .8, color=np.where(hh >= 0, UP, DN)); m_.plot(k, mac.values[a:a+n], color=BLUE, lw=1.4); m_.plot(k, sig.values[a:a+n], color="#f09000", lw=1.4); m_.axhline(0, color="#555", lw=.8)
    r = sh.axes(top + 78, 62); r.plot(k, rsi.values[a:a+n], color=PUR, lw=1.5); r.set_ylim(10, 90); r.set_yticks([30, 70])
    for y_, c_ in ((70, RED), (30, BLUE)): r.axhline(y_, color=c_, lw=1, ls="--")
    for q in (m_, r): q.set_xlim(-1, xr); q.set_xticks([]); q.tick_params(labelsize=11); q.grid(alpha=.3); q.axvline(n - .5, color=RED, lw=1.6)
    m_.text(n + 1.5, sum(m_.get_ylim()) / 2, f"MACD（{name}）{macd_words(ind)}", fontsize=12, va="center", color="#111", bbox=dict(fc="white", ec="none", alpha=.9))
    r.text(n + 1.5, 50, f"RSI {rsi.iloc[-1]:.0f}（70と30の線）", fontsize=12, va="center", color=PUR, bbox=dict(fc="white", ec="none", alpha=.9))


def now_retr(leg):
    return f"今の戻し {leg['retr']:.0f}%" if leg["retr"] >= 0 else "今の値段は波の先を超えている"


def macd_words(ind):
    mac, sig, his, _ = ind
    z = "0より上" if mac.iloc[-1] > 0 else "0より下"
    cr = "青が橙の下" if mac.iloc[-1] < sig.iloc[-1] else "青が橙の上"
    h = "棒は前より上へ" if his.iloc[-1] > his.iloc[-2] else "棒は前より下へ"
    return f"{z}\n{cr}・{h}"


def ylim(ax, lo, hi, pad=.08):
    r = (hi - lo) or .1; ax.set_ylim(lo - r * pad, hi + r * pad)


def ma_side(price, s):
    v = s.iloc[-1]
    return "本数が足りず出せない" if not np.isfinite(v) else f"{v:.3f}（今の値段はその{'上' if price > v else '下'}）"


def draw(f):
    S, sg, D, W, H4, H1, M = (f[k] for k in ("S", "sg", "D", "W", "H4", "H1", "M"))
    NOW, price, entry, stop, neck, T1, T2, risk = (f[k] for k in ("NOW", "price", "entry", "stop", "neck", "T1", "T2", "risk"))
    A4, A5 = f["atr"]["H4"], f["atr"]["M5"][-1]
    pips = lambda v: sg * (v - entry) * 100
    rr = lambda v: pips(v) / (risk * 100)
    word = "買い" if sg > 0 else "売り"
    bot = "底" if sg > 0 else "天井"
    sh = Sheet(5600)
    sh.txt(800, 14, "観測専用 / READY通知不可 / 売買未使用　【実験】", 17, "#a00000", ha="center", bbox=dict(fc="#fff2f2", ec="#a00000"))
    sh.txt(800, 56, f"{S['id']}　ドル円　{NOW.year}年{NOW.month}月{NOW.day}日 {NOW.hour}時{NOW.minute:02d}分（日本時間）　{word}の候補", 26, ha="center")
    t2s = f"利確② {T2:.3f}（{pips(T2):+.1f}）" if T2 is not None else "利確② 出せる線がない"
    sh.txt(800, 106, f"入る {entry:.3f}　損切り {stop:.3f}（{pips(stop):+.1f} pips）　利確① {T1:.3f}（{pips(T1):+.1f}）　{t2s}", 16, ha="center", bbox=dict(fc="#eef6ff", ec="#0b2a6b"))

    def title(y, s, subs):
        sh.txt(40, y, s, 21, "#0b2a6b")
        lines = [l for q in subs for l in wrap(q, 79)]
        for k, l in enumerate(lines): sh.txt(40, y + 36 + 23 * k, l, 13.5, "#333")
        return y + 36 + 23 * len(lines) + 26
    tstr = lambda t: f"{t.month}/{t.day}"

    # ---- 1 weekly
    y = title(150, "① 週足（橙＝20週の平均線。HH・HL・LH・LL＝山と谷）",
              [f"{tstr(W.t.iloc[0])}({W.t.iloc[0].year})から　{len(W)}本（データは2022年2月11日から。今週の足は途中まで）　{dow_text(f['dow']['W'])}"])
    n = len(W); ax = sh.axes(y, 270); candles(ax, W); xr = n + max(14, int(n * .2))
    W20 = f["ma"]["W20"]; ax.plot(np.arange(n), W20, color="#f09000", lw=1.8, zorder=5)
    ylim(ax, W.l.min(), W.h.max()); ax.set_xlim(-1, max(xr, 24)); marks(ax, W, f["dow"]["W"]["P"], 0); ticks(ax, W.t, 9, "{y}年{m}/{d}"); now(ax, n)
    rlabels(ax, n - .5, [(price, f"今 {price:.3f}", RED)] + ([(W20.iloc[-1], f"平均線20週 {W20.iloc[-1]:.2f}", ORG)] if np.isfinite(W20.iloc[-1]) else []))

    # ---- 2 daily
    leg = f["leg"]
    a = max(0, len(D) - 110); X = D.iloc[a:].reset_index(drop=True); n = len(X)
    sub = [f"{tstr(X.t.iloc[0])}({X.t.iloc[0].year})から　橙=20日・紫=50日の平均線　{dow_text(f['dow']['D'])}"]
    if leg:
        sub.append(f"青い矢印＝最新の日足の波 {leg['S']:.3f}（{tstr(D.t[leg['i']])}）→{leg['E']:.3f}（{tstr(D.t[leg['j']])}）の{'上げ' if leg['up'] > 0 else '下げ'}。茶色＝戻しの線。{now_retr(leg)}・一番深く戻した所 {leg['retr_max']:.0f}%　（候補の向き＝{word}は、この波と{'同じ向き' if leg['up'] == sg else '逆向き'}）")
    else:
        sub.append("最新の日足の波: 出せない（山と谷が足りない）")
    y = title(y + 270 + 45, "② 日足（平均線・最新の波と戻しの線）", sub)
    ax = sh.axes(y, 340); candles(ax, X); xr = n + max(36, int(n * .3))
    D20, D50 = f["ma"]["D20"], f["ma"]["D50"]
    ax.plot(np.arange(n), D20.values[a:], color="#f09000", lw=1.8, zorder=5); ax.plot(np.arange(n), D50.values[a:], color="#8a4fd0", lw=1.8, zorder=5)
    lo, hi = X.l.min(), X.h.max()
    if leg: lo, hi = min(lo, leg["S"]), max(hi, leg["E"])
    ylim(ax, lo, hi); ax.set_xlim(-1, max(xr, 60))
    items = [(price, f"今 {price:.3f}", RED)]
    if leg:
        x0, x1 = max(leg["i"] - a, 0), leg["j"] - a
        ax.annotate("", (x1, leg["E"]), (leg["i"] - a, leg["S"]), arrowprops=dict(arrowstyle="-|>,head_length=.9,head_width=.45", color=BLUE, lw=3, alpha=.5), zorder=2)
        fb = leg["fib"]
        ax.add_patch(Rectangle((x1, min(fb[.5], fb[.618])), n - x1, abs(fb[.5] - fb[.618]), color="#ffb000", alpha=.3, zorder=1))
        for r, nm in ((.382, "38.2%"), (.5, "50%"), (.618, "61.8%"), (.786, "78.6%")):
            hline(ax, fb[r], x0, n, "#a06000", 1.4, "--"); items.append((fb[r], f"{nm} {fb[r]:.2f}", "#8a4a00"))
        items += [(leg["E"], f"波の先 {leg['E']:.2f}", BLUE), (leg["S"], f"波の始まり {leg['S']:.2f}", BLUE)]
    if f["dwall"]:
        v, t = f["dwall"]; st = max(int(D.index[D.t == t][0]) - a, 0); hline(ax, v, st, n, GRN, 1.6); items.append((v, f"先の日足の山谷 {v:.2f}（{tstr(t)}）", GRN))
    marks(ax, X, f["dow"]["D"]["P"], a); ticks(ax, X.t, 10, "{m}/{d}"); now(ax, n); rlabels(ax, n - .5, items, 12)

    # ---- 3 H4
    w4, a = f["w4"], f["w4a"]; n = len(w4); xr = n + 62; L = f["line"]; dw = f["dow"]["H4"]
    lname = "上げの線（一番安い所から）" if sg > 0 else "下げの線（一番高い所から）"
    if L:
        ls = f"紫＝斜めの{lname}: {w4.t[L['s0']]:%m/%d %H時}起点、端まで{L['e'] - L['s0']}本、途中の当たり{len(L['touches'])}回、引ける{L['n_lines']}本の中で一番急。" + \
             (f"{w4.t[L['broke']]:%m/%d %H時}の足の実体で{'下に割れた' if sg > 0 else '上に抜けた'}。" if L["broke"] is not None else "実体ではまだ抜けていない。")
    else:
        ls = f"斜めの{lname}: 引ける線なし（端まで20本以上・途中2回以上の当たりを満たす線がない）。"
    y = title(y + 340 + 45, "③ 4時間足（横の帯＝何度も止まった値段。紫＝斜めの線）",
              [f"{tstr(w4.t.iloc[0])}から　{dow_text(dw)}", ls + "帯の「当たり」＝山と谷の回数（4本以上あけて数える）。"])
    ax = sh.axes(y, 400); candles(ax, w4)
    shown = [q for q in (f["major"], f["behind"], f["zone"]) if q is not None]
    lo, hi = w4.l.min(), w4.h.max()
    rng = hi - lo
    for v in (entry, stop, T2 if T2 is not None and abs(T2 - price) < rng else entry, f["round"]):
        lo, hi = min(lo, v), max(hi, v)
    ylim(ax, lo, hi); ax.set_xlim(-1, xr)
    items = [(price, f"今 {price:.3f}", RED)]
    seen = []
    for q in shown:
        if q in seen: continue
        seen.append(q)
        col = RED if q is f["major"] else GRN
        pad = max(.004, (.0012 * (hi - lo)))
        ax.axhspan(q["lo"] - pad, q["hi"] + pad, color=col, alpha=.18, zorder=1)
        kind = "先の大きな帯" if q is f["major"] else ("形の所の帯" if q is f["zone"] else "後ろの帯")
        half_year = q is f["major"] and "半年" in f["T2_from"]
        if half_year: kind = "先の大きな帯(半年で数えた)"
        cr = crossings((H4[H4.t >= (NOW - pd.Timedelta("182D")).normalize()] if half_year else w4).c.values, q["lo"], q["hi"])
        items.append(((q["lo"] + q["hi"]) / 2, f"{kind} {q['lo']:.2f}〜{q['hi']:.2f}　当たり{q['n']}回\n（天井{q['nh']}・底{q['nl']}）実体で行き来{cr}回", col))
    hline(ax, f["round"], n - 30, n, "#666", 1.2, ":"); items.append((f["round"], f"{f['round']:.2f}（先のきりのいい数字）", "#444"))
    if L:
        xs = np.array([L["s0"], n + 3]); ax.plot(xs, L["v0"] + L["sl"] * (xs - L["s0"]), color=PUR, lw=2.4, zorder=8)
        px = (w4.l if sg > 0 else w4.h).values
        for i in L["touches"]: ax.plot(i, px[i], "o", ms=13, mfc="none", mec=PUR, mew=2.2, zorder=11)
        for i in (L["s0"], L["e"]): ax.plot(i, px[i], "s", ms=11, mfc="none", mec=PUR, mew=2.2, zorder=11)
        if L["broke"] is not None: ax.plot(L["broke"], w4.c[L["broke"]], "X", ms=13, color=PUR, mec="white", zorder=12)
    if dw["base"] is not None and dw["base"][1] >= a:
        hline(ax, dw["base"][2], dw["base"][1] - a, n, BLUE, 1.6, "--")
        items.append((dw["base"][2], f"{'最後の押し安値' if dw['sign'] > 0 else '最後の戻り高値'} {dw['base'][2]:.3f}", BLUE))
    marks(ax, w4, dw["P"], a); ticks(ax, w4.t, 12, "{m}/{d}"); now(ax, n); rlabels(ax, n - .5, items, 12)
    y += 434; strips(sh, y, f["ind4"], a, n, xr, "4時間"); y += 140

    # ---- 4 H1
    a = max(0, len(H1) - 140); X = H1.iloc[a:].reset_index(drop=True); n = len(X); xr = n + 44; dw = f["dow"]["H1"]
    y = title(y + 45, "④ 1時間足（橙＝20本・紫＝75本の平均線）", [f"{X.t.iloc[0]:%m/%d %H時}から{X.t.iloc[-1]:%m/%d %H時}の足まで（終わった足だけ）　{dow_text(dw)}"])
    ax = sh.axes(y, 300); candles(ax, X)
    S20, S75 = f["ma"]["S20"], f["ma"]["S75"]
    ax.plot(np.arange(n), S20.values[a:], color="#f09000", lw=1.8, zorder=5); ax.plot(np.arange(n), S75.values[a:], color="#8a4fd0", lw=1.8, zorder=5)
    ylim(ax, X.l.min(), X.h.max()); ax.set_xlim(-1, xr)
    items = [(price, f"今 {price:.3f}", RED), (S20.iloc[-1], f"平均線20本 {S20.iloc[-1]:.3f}", ORG), (S75.iloc[-1], f"平均線75本 {S75.iloc[-1]:.3f}", "#6a2fb0")]
    if dw["base"] is not None:
        b = dw["base"]; hline(ax, b[2], max(b[1] - a, 0), n, BLUE, 1.6, "--")
        items.append((b[2], f"{'押し安値' if dw['sign'] > 0 else '戻り高値'} {b[2]:.3f}", BLUE))
        if dw["broke"] is not None and dw["broke"] >= a: ax.plot(dw["broke"] - a, H1.c[dw["broke"]], "X", ms=13, color=BLUE, mec="white", zorder=12)
    marks(ax, X, dw["P"], a); ticks(ax, X.t, 11, "{m}/{d} {H}時"); now(ax, n); rlabels(ax, n - .5, items, 12)
    y += 337; strips(sh, y, f["ind1"], a, n, xr, "1時間"); y += 140

    # ---- 5 M5
    a = max(0, min(len(M) - 120, f["i1"] - 12)); X = M.iloc[a:].reset_index(drop=True); n = len(X); xr = n + int(n * .5)
    i1, i2, iN, ib, ic = (f[k] - a for k in ("i1", "i2", "iN", "ib", "ic"))
    subs = [f"{X.t.iloc[0]:%m/%d %H:%M}から{NOW:%m/%d %H:%M}まで　ATR＝ふだんの5分足1本の値幅（今 {A5*100:.1f} pips）　抜＝首の線を抜けた足　確＝次の足",
            f"二つ{bot} {f['p1']:.3f}／{f['p2']:.3f}（差 {abs(f['p1'] - f['p2'])*100:.1f} pips）　首の線 {neck:.3f}まで {abs(neck - f['ext'])*100:.1f} pips　"
            f"抜け {f['brk_pips']:.1f} pips＝ATRの{f['brk_atr']:.1f}倍　抜けた足の実体 {f['body_brk']:.1f}倍・次の足の実体 {f['body_cf']:.1f}倍（向きが逆ならマイナス）",
            f"次の足の{'安値' if sg > 0 else '高値'}と首の線の差 {f['retest_pips']:+.1f} pips（＋＝首の線の{'上' if sg > 0 else '下'}で止まった、−＝線を越えて戻った）　"
            f"入り方の型＝抜けで入る（戻りを待っていない）"]
    y = title(y + 45, f"⑤ 5分足（二つ{bot}・首の線・入る所・損切り・利確）", subs)
    ax = sh.axes(y, 460); candles(ax, X)
    core = [X.l.min(), X.h.max(), stop, T1, entry]
    lo, hi = min(core), max(core); r = hi - lo
    if T2 is not None and lo - 1.2 * r <= T2 <= hi + 1.2 * r: lo, hi = min(lo, T2), max(hi, T2)
    ylim(ax, lo, hi, .1); ax.set_xlim(-1, xr)
    if sg < 0: ax.set_ylim(ax.get_ylim()[0] - (hi - lo) * .06, ax.get_ylim()[1])     # room for 抜/確 under the bars
    off = (ax.get_ylim()[1] - ax.get_ylim()[0]) * .045
    for i, nm, v in ((i1, "①", f["p1"]), (i2, "②", f["p2"])):
        ax.plot(i, v, "o", ms=20, mfc="none", mec=BLUE, mew=2.4, zorder=11)
        ax.text(i, v - sg * off, nm, color=BLUE, fontsize=15, ha="center", va="center", zorder=12, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
    for i, nm in ((ib, "抜"), (ic, "確")):
        v = X.h[i] if sg > 0 else X.l[i]
        ax.annotate(nm, (i, v), xytext=(-20 if nm == "抜" else 4, 34 * sg), textcoords="offset points", fontsize=14, color=ORG, ha="center", va="center", zorder=13,
                    bbox=dict(fc="white", ec=ORG, pad=1.5), arrowprops=dict(arrowstyle="->", color=ORG, lw=1.3))
    end = n + int(n * .2)
    hline(ax, neck, min(i1, iN) - 3, n - .5, ORG, 2.6); hline(ax, entry, n - 4, end, BLUE, 2.6); hline(ax, stop, min(i1, i2) - 3, end, RED, 2.6); hline(ax, T1, n - .5, end, GRN, 2.2)
    ax.add_patch(Rectangle((n - .5, min(entry, stop)), end - n, abs(entry - stop), color=DN, alpha=.22, zorder=1))
    tgt = T2 if T2 is not None and pips(T2) > pips(T1) else T1
    if pips(tgt) > 0: ax.add_patch(Rectangle((n - .5, min(entry, tgt)), end - n, abs(tgt - entry), color=UP, alpha=.16, zorder=1))
    items = [(entry, f"入る {entry:.3f}", BLUE), (neck, f"首の線 {neck:.3f}", ORG),
             (stop, f"損切り {stop:.3f}（{pips(stop):+.1f}）\n二つ{bot}の{'下' if sg > 0 else '上'} {sg*(f['ext'] - stop)*100:.1f} pips", RED),
             (T1, f"利確① {T1:.3f}（{pips(T1):+.1f}）\n＝首の線まで の高さ分".replace("まで の", "までの") + f"\nもうけ÷損 = {rr(T1):.2f}", GRN)]
    if T2 is not None:
        hline(ax, T2, n - .5, end, GRN, 2.2)
        src = f"当たり{f['major']['n']}回＋日足の山谷" if f["major"] else "日足の山谷"
        items.append((T2, f"利確② {T2:.3f}（{pips(T2):+.1f}）\n＝先の一番近い大きな線\n（{src}）\nもうけ÷損 = {rr(T2):.2f}", GRN))
    ticks(ax, X.t, 10, "{H}:{M:02d}"); now(ax, n); rlabels(ax, end - .5, items, 13)
    y += 460 + 60

    # ---- facts
    sh.txt(40, y, "⑥ 計算した数（◯×は付けていない。「未取得」は調べていないという意味で、問題なしではない）", 21, "#0b2a6b"); y += 44
    for head, lines in fact_lines(f):
        sh.txt(40, y, head, 14, "#0b2a6b", bbox=dict(fc="#e8eef8", ec="none", pad=2.5)); y += 29
        for s in lines:
            for k, l in enumerate(wrap(s, 77)):
                sh.txt(52 if k == 0 else 80, y, l, 13.5, "#222"); y += 23
        y += 7
    y += 6
    sh.txt(40, y, "山と谷の取り方・帯の幅・窓の長さなどはAIの仮定（research_pdca/sheet20/ASSUMPTIONS.csv）。王道の検証ではない。study_gate は通していない。", 12.5, "#333"); y += 30
    assert y < sh.H, y
    # every text must stay inside the sheet
    sh.fig.canvas.draw(); rend = sh.fig.canvas.get_renderer(); bad = []
    for t in list(sh.fig.texts) + [t for ax_ in sh.fig.axes for t in ax_.texts]:
        if not t.get_text() or not t.get_visible(): continue
        e = t.get_window_extent(rend)
        if e.x1 > Wpx - 2 or e.x0 < 0: bad.append((t.get_text()[:30], round(e.x0), round(e.x1)))
    assert not bad, bad
    buf = io.BytesIO(); sh.fig.savefig(buf, format="png", metadata={"Software": None}); plt.close(sh.fig)
    buf.seek(0)
    im = Image.open(buf).convert("RGB").crop((0, 0, Wpx, int(y) + 8)).quantize(160, dither=Image.Dither.NONE)
    out = io.BytesIO(); im.save(out, format="PNG", optimize=True)
    return out.getvalue()


def fact_lines(f):
    S, sg, D, W, H1, M = (f[k] for k in ("S", "sg", "D", "W", "H1", "M"))
    price, entry, stop, neck, T1, T2, risk, NOW, T = (f[k] for k in ("price", "entry", "stop", "neck", "T1", "T2", "risk", "NOW", "T"))
    A = f["atr"]; A4, A5 = A["H4"], A["M5"][-1]
    pips = lambda v: sg * (v - entry) * 100
    y = f["yld"]
    out = []
    g = []
    g.append(f"金利(10年): 米 {y['us']:.2f}（{y['us_date']:%m/%d}）　日 {y['jp']:.3f}（{y['jp_month']:%Y年%m月}の月平均）　差 {y['diff']:.2f}（20営業日前は {y['diff20']:.2f}）　"
             "中央銀行の姿勢・通貨の強弱・リスクの雰囲気: 未取得" if y else "金利(10年): 未取得（この日付の値がない）")
    g.append("予定表: 米の11の発表（ISM2種・失業率・雇用者数・時給・CPI3種・小売2種・政策金利）の第三者の写し 2022/1〜2024/1。日銀・日本の指標・PCE・GDP・要人の発言は入っていない（未取得）")
    g.append("前後60分の米の発表: " + ("、".join(f["ev_around"]) if f["ev_around"] else "この表にはなし") +
             "　このあと24時間の予定: " + ("、".join(f["ev_next"]) if f["ev_next"] else "この表にはなし"))
    g.append("直前に出た米の発表: " + ("、".join(f["ev_prev"]) if f["ev_prev"] else "表になし"))
    band = "帯の中" if 158 <= price <= 162 else ("帯より下" if price < 158 else "帯より上")
    g.append(f"介入の危ない帯(158〜162): 今 {price:.3f} は{band}（帯の下の端まで {158 - price:+.2f}円）。要人の発言: 未取得")
    hi, lo = f["d_hi"], f["d_lo"]
    order = "高値→安値の順（下げ）" if hi[1] < lo[1] else "安値→高値の順（上げ）"
    g.append(f"直近24時間: 高値 {hi[0]:.3f}（{hi[1]:%d日%H:%M}）安値 {lo[0]:.3f}（{lo[1]:%d日%H:%M}）{order}　幅 {(hi[0]-lo[0])*100:.0f} pips＝日足ATR {A['D']*100:.0f} pips の {(hi[0]-lo[0])/A['D']:.1f}倍")
    out.append(("1 大きな材料・危ない時間", g))

    d = f["dow"]; ma = f["ma"]
    out.append(("2・3 上の足の向きとダウ", [
        f"週足 {dow_text(d['W'])}　20週の平均線 {ma_side(price, ma['W20'])}",
        f"日足 {dow_text(d['D'])}　20日 {ma_side(price, ma['D20'])}・50日 {ma_side(price, ma['D50'])}",
        f"4時間足 {dow_text(d['H4'])}",
        f"1時間足 {dow_text(d['H1'])}　20本 {ma_side(price, ma['S20'])}・75本 {ma_side(price, ma['S75'])}",
        f"候補の向き: {'買い' if sg > 0 else '売り'}"]))

    w = f["wall"]
    g = [f"ATR: 5分 {A5*100:.1f}・1時間 {A['H1']*100:.1f}・4時間 {A4*100:.1f}・日足 {A['D']*100:.0f} pips",
         f"先の一番近い壁（4時間の線・日足や週足の山谷・きりのいい円）: {w[1]:.3f}（{w[2]}）まで {w[0]:+.1f} pips。4時間ATR×3＝{3*A4*100:.0f} pips の{'内側' if w[0] <= 3*A4*100 else '外側'}"]
    parts = [f"きりのいい円 {f['round']:.2f}（{pips(f['round']):+.1f}）", f"半円 {f['half']:.2f}（{pips(f['half']):+.1f}）"]
    if f["dwall"]: parts.append(f"日足の山谷 {f['dwall'][0]:.3f}（{pips(f['dwall'][0]):+.1f}）")
    else: parts.append("先の日足の山谷: データの中になし")
    if f["wwall"]: parts.append(f"週足の山谷 {f['wwall'][0]:.3f}（{pips(f['wwall'][0]):+.1f}）")
    else: parts.append("先の週足の山谷: データの中になし")
    g.append("先の値段: " + "　".join(parts))
    if f["major"]:
        q = f["major"]; cr = crossings((f["w4"] if "5週" in f["T2_from"] else f["H4"][f["H4"].t >= (NOW - pd.Timedelta("182D")).normalize()]).c.values, q["lo"], q["hi"])
        g.append(f"先の大きな帯（{f['T2_from']}。当たり3回以上で日足の山谷もある）: {q['lo']:.3f}〜{q['hi']:.3f}　当たり{q['n']}回　同じ期間で実体の行き来{cr}回")
    else:
        g.append("先の大きな帯（4時間足の当たり3回以上＋日足の山谷）: 半年の中になし")
    g.append(("入る所と利確②の間" if T2 is not None else "入る所より先") + "にあるほかの4時間足の帯（大きな帯の条件は満たさない）: " + ("、".join(f"{q['lo']:.2f}〜{q['hi']:.2f}({q['n']}回)" for q in f["weak"][:6]) + (f" ほか{len(f['weak'])-6}" if len(f["weak"]) > 6 else "") if f["weak"] else "なし"))
    z = f["zone"]
    if z:
        cr = crossings(f["w4"].c.values, z["lo"], z["hi"])
        rn = min(abs(z["lo"] * 2 - round(z["lo"] * 2)), abs(z["hi"] * 2 - round(z["hi"] * 2))) / 2 * 100
        g.append(f"二つの{'底' if sg > 0 else '天井'}の所の帯: {z['lo']:.3f}〜{z['hi']:.3f}　当たり{z['n']}回（天井として{z['nh']}・底として{z['nl']}）　5週で実体の行き来{cr}回　一番近い半円まで {rn:.0f} pips")
    else:
        g.append(f"二つの{'底' if sg > 0 else '天井'}の所の帯（当たり2回以上・5週の4時間足）: なし")
    L = f["line"]
    g.append("斜めの線（持ち主の決まり）: " + ("引ける線なし" if not L else f"あり（当たり{len(L['touches'])}回）。{'実体で抜けた' if L['broke'] is not None else '実体では抜けていない'}。今の線の値段 {L['v0'] + L['sl']*(len(f['w4']) - 1 - L['s0']):.3f}"))
    g.append("狭まる形（三角・くさび）: 計算していない（未取得）")
    out.append(("4 線と壁", g))

    leg = f["leg"]
    g = []
    if leg:
        g.append(f"根拠A（半分〜6割の戻し）: 日足の波 {leg['S']:.3f}→{leg['E']:.3f}（{'上げ' if leg['up'] > 0 else '下げ'}）　50% {leg['fib'][.5]:.3f}・61.8% {leg['fib'][.618]:.3f}　"
                 f"{now_retr(leg)}・一番深い戻し {leg['retr_max']:.0f}%　二つの{'底' if sg > 0 else '天井'}の端は戻し {leg['up']*(leg['E']-f['ext'])/(leg['up']*(leg['E']-leg['S']))*100:.0f}%")
    else:
        g.append("根拠A（半分〜6割の戻し）: 日足の波が出せない")
    diff = abs(f["p1"] - f["p2"])
    g.append(f"根拠B（下の足の反転の形）: 二つ{'底' if sg > 0 else '天井'}、首の線を実体で抜けた　高さの差 {diff*100:.1f} pips＝ATRの{diff/A['M5'][f['ib']]:.2f}倍　首の線までの高さ {abs(neck - f['ext'])*100:.1f} pips　二点の間隔 {f['i2'] - f['i1']}本")
    g.append("根拠C（天井と床の入れ替わり）: 上の「二つの底/天井の所の帯」の回数を参照。入れ替わりかどうかは判定していない")
    g.append("見分けている形は二つ底・二つ天井だけ。三尊・旗・三角・くさび・戻り売買などは見ていない")
    out.append(("5 三つの根拠と形", g))

    t = lambda l: "・".join(l) if l else "どれもなし"
    out.append(("6 入る合図", [
        f"抜けた足 {M.t.iloc[f['ib']]:%H:%M}: 実体 {f['body_brk']:+.1f}×ATR　種類: {t(f['types_brk'])}",
        f"次の足 {M.t.iloc[f['ic']]:%H:%M}: 実体 {f['body_cf']:+.1f}×ATR　種類: {t(f['types_cf'])}　首の線との差 {f['retest_pips']:+.1f} pips＝{f['retest_atr']:+.1f}×ATR　型＝抜けで入る",
        f"抜け幅 {f['brk_pips']:.1f} pips＝{f['brk_atr']:.1f}×ATR（資料の目安 0.3）　次の足も同じ向きに終わった"]))

    def ind(v):
        mac, sig, his, rsi = v
        return macd_words(v).replace("\n", "・") + f"　RSI {rsi.iloc[-1]:.0f}"
    out.append(("7 指標（助け）", [f"4時間 MACD {ind(f['ind4'])}", f"1時間 MACD {ind(f['ind1'])}", "ボリンジャー: 描いていない（未取得）"]))

    g = [f"入る {entry:.3f}（次の1分足の始値。{'買値で入る。差は最低0.4 pips' if sg > 0 else '売値で入る'}）　損切り {stop:.3f}＝二つの端の外 {sg*(f['ext']-stop)*100:.1f} pips　損の幅 {risk*100:.1f} pips",
         f"利確① {T1:.3f}（首の線までの高さ分）: {pips(T1):+.1f} pips　もうけ÷損 {pips(T1)/(risk*100):.2f}"]
    g.append(f"利確②（先の一番近い大きな線の手前の端。{f['T2_from']}）{T2:.3f}: {pips(T2):+.1f} pips　もうけ÷損 {pips(T2)/(risk*100):.2f}" if T2 is not None else "利確②: 出せる線がない")
    g.append("損切りと利確は、今までの足だけで決めた。資料の基準はもうけ÷損 2 以上")
    out.append(("9 損切りと利確", g))
    return out


def csv_row(f):
    S = f["S"]
    return dict(id=S["id"], decision_utc=str(f["T"]), side=S["side"], price=round(f["price"], 3), entry=f["entry"], stop=round(f["stop"], 5), target1=round(f["T1"], 3),
                target2="" if f["T2"] is None else round(f["T2"], 3), rr1=round(f["sg"] * (f["T1"] - f["entry"]) / f["risk"], 3),
                rr2="" if f["T2"] is None else round(f["sg"] * (f["T2"] - f["entry"]) / f["risk"], 3), atr_m5_pips=round(f["atr"]["M5"][-1] * 100, 2), atr_h4_pips=round(f["atr"]["H4"] * 100, 1),
                wall=round(f["wall"][1], 3), wall_pips=round(f["wall"][0], 1), wall_kind=f["wall"][2], break_pips=round(f["brk_pips"], 2), break_atr=round(f["brk_atr"], 2),
                body_next_atr=round(f["body_cf"], 2), retrace_max_pct="" if not f["leg"] else round(f["leg"]["retr_max"], 1),
                dow_w=f["dow"]["W"]["state"], dow_d=f["dow"]["D"]["state"], dow_h4=f["dow"]["H4"]["state"], dow_h1=f["dow"]["H1"]["state"],
                h1_ma20=round(float(f["ma"]["S20"].iloc[-1]), 3), h1_ma75=round(float(f["ma"]["S75"].iloc[-1]), 3))


V2 = dict(id="v2check", decision_utc="2023-09-21 20:05:00", side="buy", extreme1=147.43, extreme2=147.443, neckline=147.544, entry=147.604, stop=147.41181368031212,
          extreme1_bar_utc="2023-09-21 18:25:00", neck_bar_utc="2023-09-21 19:05:00", extreme2_bar_utc="2023-09-21 19:25:00")


def scenes():
    return pd.read_csv(HERE / "tables/scenes.csv").to_dict("records")


def one(S, F, cal, yl):
    f = facts(S, cut(F, pd.Timestamp(S["decision_utc"])), cal, yl)
    return f, draw(f), json.dumps([csv_row(f), fact_lines(f)], ensure_ascii=False)


def main(argv):
    flags = [a for a in argv if a.startswith("--")]; ids = [a for a in argv if not a.startswith("--")]
    m1 = load_m1(); F = frames(m1); cal = calendar(); yl = yields()
    if "--v2" in flags:
        f, png, _ = one(V2, F, cal, yl); TMP.mkdir(exist_ok=True); (TMP / "v2check.png").write_bytes(png)
        print(csv_row(f))
        for h, ls in fact_lines(f): print(h, *ls, sep="\n  ")
        L, w4 = f["line"], f["w4"]
        print("line", L and (str(w4.t[L["s0"]]), L["v0"], str(w4.t[L["e"]]), len(L["touches"]), L["n_lines"], L["broke"] is not None and str(w4.t[L["broke"]])))
        print("levels", [(round(q["lo"], 3), round(q["hi"], 3), q["n"]) for q in f["levels"] if 147.3 < q["lo"] < 148.5])
        return
    todo = [S for S in scenes() if not ids or S["id"] in ids]
    if "--lookahead" in flags:
        for S in todo:
            T = pd.Timestamp(S["decision_utc"])
            cal_t = cal.copy(); cal_t.loc[cal_t.utc > T, ["Actual", "Forecast", "Previous"]] = np.nan
            us, jp = yl
            day = T.normalize()
            m1_t = m1[m1.t < T].copy()
            f2, png2, fx2 = one(S, frames(m1_t), cal_t, (us[us.index <= day], jp[jp.index < day.replace(day=1)]))
            f1, png1, fx1 = one(S, F, cal, yl)
            print(S["id"], "PNG identical", png1 == png2, "| facts identical", fx1 == fx2, "| saved file identical", (OUT / f"{S['id']}.png").read_bytes() == png1, flush=True)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    p = HERE / "tables/facts.csv"
    old = {r["id"]: r for r in pd.read_csv(p).to_dict("records")} if p.is_file() else {}
    for S in todo:
        f, png, _ = one(S, F, cal, yl)
        (OUT / f"{S['id']}.png").write_bytes(png)
        old[S["id"]] = csv_row(f)
        pd.DataFrame([old[k] for k in sorted(old)]).to_csv(p, index=False)
        print(S["id"], S["side"], "bytes", len(png), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
