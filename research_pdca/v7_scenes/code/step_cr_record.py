"""実験。観測専用 / READY通知不可 / 売買未使用。手順CR: 1回の売買と1分足から、振り返り(LOSS_REVIEW・M1_PLAN・TRADE_RECORD の途中の動き)の列を出す。
pre_ = 入る時刻より前の足(と、入る足の始値)だけ。post_ = 入った後。cand_ = 分けの候補(決める言葉は人が絵を見て書く)。
今は作り物の値動きでだけ使う。このファイルは値動きを読み込まない(呼ぶ側が渡す)。

trade: id, side(買い/売り), entry_t, entry_px, stop, target, exit_t(None=まだ), exit_px, exit_reason,
       line={"px":値} か {"a_t","a_px","b_t","b_px"}(5分足の本数で直線), brk_t(抜けた時刻), items={"K..":"×"}(任意)
m: DataFrame t, BidOpen, BidHigh, BidLow, BidClose, AskOpen, AskHigh, AskLow, AskClose(1分足の始まりの時刻)
中では売りを上下に返し、全部「買い」として計算する。chart = 線や形を見る足(買いは Bid、売りは Bid を返した物)、
ex = 出る側の足(買いは Bid、売りは Ask を返した物)。"""
import numpy as np
import pandas as pd

OK, NG, UNK, NA, NONE = "○", "×", "分からない", "対象外", "出ていない"
MIN = pd.Timedelta(minutes=1); FIVE = pd.Timedelta(minutes=5); EPS = 1e-7; PIP = .01
yn = lambda v: OK if v else NG
pips = lambda v: round(float(v) / PIP, 1) + 0.0


def _closed(t):
    """週末(NY の金曜17時〜日曜17時)は足が無くて当たり前。"""
    ny = t.tz_localize("UTC").tz_convert("America/New_York")
    return (ny.weekday == 4) & (ny.hour >= 17) | (ny.weekday == 5) | (ny.weekday == 6) & (ny.hour < 17)


class Bars:
    def __init__(self, trade, m):
        sg = self.sg = {"買い": 1, "売り": -1}[trade["side"]]
        m = m.set_index("t")

        def frame(p):
            c = m[[p + "Open", p + "High", p + "Low", p + "Close"]].copy(); c.columns = list("ohlc")
            if sg < 0:
                c = -c; c.columns = list("olhc"); c = c[list("ohlc")]
            return c
        self.chart = frame("Bid"); self.ex = frame("Bid" if sg > 0 else "Ask")
        self.spread = m.AskOpen - m.BidOpen
        g = self.chart.groupby(self.chart.index.floor("5min"))
        f = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); f["n"] = g.size()
        self.five = f

    def missing(self, a, b):
        """[a, b) の分のうち、足が無い分の数(週末は数えない)。"""
        want = pd.date_range(a, b - MIN, freq="min") if b > a else pd.DatetimeIndex([])
        gone = want.difference(self.chart.index)
        return int((~np.asarray(_closed(gone))).sum()) if len(gone) else 0

    def win(self, a, b, ex=False):
        x = self.ex if ex else self.chart
        return x.iloc[x.index.searchsorted(a, "left"):x.index.searchsorted(b, "left")]


def line_at(trade, sg, five_index):
    """5分足の番号ごとの線の値(返した向き)。"""
    L = trade["line"]
    if "px" in L: return np.full(len(five_index), sg * L["px"])
    ia, ib = (five_index.searchsorted(pd.Timestamp(L[k]).floor("5min")) for k in ("a_t", "b_t"))
    return sg * (L["a_px"] + (L["b_px"] - L["a_px"]) * (np.arange(len(five_index)) - ia) / (ib - ia))


def swing(x, low=True):
    """左右2本で決まる山谷の番号(M1_PLAN・PREREG の形)。"""
    v = x if low else -x; out = []
    for i in range(2, len(v) - 2):
        if v[i] < v[i - 1] and v[i] < v[i - 2] and v[i] <= v[i + 1] and v[i] <= v[i + 2]: out.append(i)
    return out


# ---------------- 入る前 ----------------
def pre(trade, b):
    sg = b.sg; T = pd.Timestamp(trade["entry_t"]); E = sg * trade["entry_px"]; stop, tp = sg * trade["stop"], sg * trade["target"]
    five = b.five[b.five.index + FIVE <= T]
    forming = T.floor("5min"); idx = five.index.append(pd.DatetimeIndex([forming])) if not len(five) or five.index[-1] != forming else five.index
    L = line_at(trade, sg, idx); lv = pd.Series(L, index=idx)
    line_of = lambda ts: lv.reindex(ts.floor("5min")).values if len(ts) else np.array([])
    now_line = float(L[-1])
    o = dict(pre_risk_pips=pips(E - stop), pre_gain_pips=pips(tp - E), pre_rr=round((tp - E) / (E - stop), 2), pre_line_pips=pips(E - now_line))
    miss30 = b.missing(T - 30 * MIN, T); o["pre_missing_min_30"] = miss30
    w = b.win(T - 30 * MIN, T); wl = line_of(w.index)
    have = lambda n: b.missing(T - n * MIN, T) == 0 and len(b.win(T - n * MIN, T)) == n
    # 1 線での反応
    keys = ("pre_react_min_since_touch", "pre_react_far_pips", "pre_react_by")
    if not have(30): o.update({k: UNK for k in keys})
    else:
        hit = np.flatnonzero(w.l.values <= wl + EPS)
        if not len(hit): o.update({k: "触れていない" for k in keys})
        else:
            j = int(hit[-1]); after = w.h.values[j:] - wl[j:]
            o.update(pre_react_min_since_touch=len(w) - j, pre_react_far_pips=pips(after.max()),
                     pre_react_by="ひげ" if min(w.o.iat[j], w.c.iat[j]) > wl[j] + EPS else "実体")
    # 2 切り替わり(1分足の直近の山を終値で越えたか)
    o.update(pre_switch=UNK, pre_switch_min_ago=UNK, pre_m2=UNK)
    if have(30):
        h, c = w.h.values, w.c.values; tops = swing(h, low=False)
        broke = [next((j for j in range(i + 3, len(w)) if c[j] > h[i] + EPS), None) for i in tops]       # 山が決まる(右2本)後
        last = [(i, j) for i, j in zip(tops, broke) if j is not None]
        if not tops: o.update(pre_switch="山が無い", pre_switch_min_ago=NA, pre_m2=NG)
        else:
            ago = len(w) - max(j for _, j in last) if last else None
            o.update(pre_switch=yn(ago is not None), pre_switch_min_ago=NA if ago is None else ago, pre_m2=yn(ago is not None and ago <= 10))
    # 3 勢い
    for n in (15, 30):
        if not have(n): o[f"pre_body_ratio_{n}"] = UNK; continue
        v = b.win(T - n * MIN, T); d = (v.c - v.o).values; up, dn = d[d > 0].sum(), -d[d < 0].sum()
        o[f"pre_body_ratio_{n}"] = "逆の足が無い" if dn < EPS else round(float(up / dn), 2)
    if have(15):
        v = b.win(T - 15 * MIN, T); d = (v.c - v.o).values; o["pre_m3"] = yn(d[d > 0].sum() > -d[d < 0].sum() + EPS)
    else: o["pre_m3"] = UNK
    # 4 速さ(「進んだ幅」「平均の幅」は2通り)
    o.update(pre_speed_pips_per_min=UNK, pre_m4_net=UNK, pre_m4_range=UNK)
    if have(35):
        blocks = [b.win(T - (k + 1) * 5 * MIN, T - k * 5 * MIN) for k in range(7)]
        net = [x.c.iat[-1] - x.o.iat[0] for x in blocks]; rng = [x.h.max() - x.l.min() for x in blocks]
        o.update(pre_speed_pips_per_min=pips(net[0] / 5), pre_m4_net=yn(net[0] > np.mean(np.abs(net[1:])) + EPS), pre_m4_range=yn(net[0] > np.mean(rng[1:]) + EPS))
    # 1の印
    o["pre_m1"] = yn(int((b.win(T - 5 * MIN, T).c.values > line_of(b.win(T - 5 * MIN, T).index) + EPS).sum()) >= 4) if have(5) else UNK
    # 5 戻りの浅さ
    o.update(pre_pullback_ratio=UNK, pre_m5=UNK)
    if trade.get("brk_t") and len(five) > 10:
        brk = five.index.searchsorted(pd.Timestamp(trade["brk_t"]).floor("5min"))
        lows = [i for i in swing(five.l.values) if i < brk]
        if lows:
            start = five.index[lows[-1]]; v = b.win(start, T)
            if b.missing(start, T) == 0 and len(v):
                top = int(np.argmax(v.h.values)); up = v.h.values[top] - v.l.values[:top + 1].min()
                back = v.h.values[top] - (v.l.values[top + 1:].min() if top + 1 < len(v) else v.h.values[top])
                if up > EPS: o.update(pre_pullback_ratio=round(float(back / up), 2), pre_m5=yn(back < .5 * up - EPS))
    # 6 押し返されていない(一番新しい閉じた5分足)
    last = five.iloc[-1] if len(five) else None
    o["pre_m6"] = UNK if last is None or last.n < 5 or five.index[-1] != forming - FIVE else yn(last.h - max(last.o, last.c) < abs(last.c - last.o) - EPS)
    # 売値と買値の差
    o["pre_spread_pips"] = pips(b.spread.loc[T]) if T in b.spread.index else UNK
    prev = b.spread[(b.spread.index < T.normalize()) & (b.spread.index.hour == T.hour) & (b.spread.index.minute == T.minute)]
    o.update(pre_spread_usual_pips=pips(prev.median()) if len(prev) else UNK, pre_spread_usual_days=len(prev))
    o["pre_below_ma20"] = UNK if len(five) < 20 else yn(five.c.iat[-1] < five.c.iloc[-20:].mean() - EPS)
    return o


# ---------------- 入った後 ----------------
def _extreme(v, E, risk, start):
    """-> 一番伸びた幅・逆の幅(pips と損切り幅の何倍か)と、それが入ってから何分後か。v は出る側の1分足。"""
    o = {}
    for name, val, pick in (("up", v.h.values - E, np.argmax), ("down", E - v.l.values, np.argmax)):
        if not len(val) or val.max() <= 0: o.update({f"{name}_pips": 0.0, f"{name}_R": 0.0, f"{name}_min": NA}); continue
        j = int(pick(val)); o.update({f"{name}_pips": pips(val[j]), f"{name}_R": round(float(val[j] / risk), 2), f"{name}_min": int((v.index[j] - start) / MIN)})
    return o


def post(trade, b):
    sg = b.sg; T = pd.Timestamp(trade["entry_t"]); E = sg * trade["entry_px"]; stop, tp = sg * trade["stop"], sg * trade["target"]; risk = E - stop
    done = trade.get("exit_t") is not None
    X = pd.Timestamp(trade["exit_t"]) if done else b.chart.index[-1] + MIN
    P = sg * trade["exit_px"] if done else None
    o = dict(post_exit_reason=trade.get("exit_reason") if done else "まだ", post_hold_min=int((X - T) / MIN) if done else NA)
    o["post_pips"] = pips(P - E) if done else NA; o["post_R"] = round(float((P - E) / risk), 2) if done else NA
    o["post_result"] = "まだ" if not done else "勝ち" if P > E + EPS else "負け" if P < E - EPS else "引き分け"
    miss = b.missing(T, X); o["post_missing_min_hold"] = miss
    # 持っている間(出た足は、出た値段だけを使う。足の中の順番は分からないので)
    v = b.win(T, X, ex=True)
    if done: v = pd.concat([v, pd.DataFrame(dict(o=P, h=P, l=P, c=P), index=pd.DatetimeIndex([X]))])
    ex = _extreme(v, E, risk, T)
    o.update({f"post_{k}": (UNK if miss else x) for k, x in ex.items()})
    for n in (5, 10, 15):
        part = v[v.index < T + n * MIN]; gone = b.missing(T, min(T + n * MIN, X)); x = _extreme(part, E, risk, T)
        o.update({f"post_{k}_{n}m_{u}": (UNK if gone else x[f"{k}_{u}"]) for k in ("up", "down") for u in ("pips", "R")})
    for n in (5, 10, 15, 30, 60):
        t = T + (n - 1) * MIN
        o[f"post_at_{n}m_pips"] = "" if (done and t >= X) else pips(b.ex.c.loc[t] - E) if t in b.ex.index else UNK
    # 5分足の形(入った後に閉じ、出た分より前に閉じた足)
    f = b.five; ends = f.index + FIVE; L = line_at(trade, sg, f.index)
    a = int(ends.searchsorted(T, "right")); z = int(ends.searchsorted(X, "right"))
    h, l, c, op = (f[k].values for k in ("h", "l", "c", "o"))
    ma = pd.Series(c).rolling(20).mean().values
    pc = np.r_[c[0], c[:-1]]; atr = pd.Series(np.maximum(h, pc) - np.minimum(l, pc)).ewm(alpha=1 / 14, adjust=False).mean().values
    lows = swing(l)
    low_for = lambda j: next((l[i] for i in reversed(lows) if i + 2 < j), None)          # 右2本が、その足より前に終わっている
    armed = a > 0 and not np.isnan(ma[a - 1]) and c[a - 1] >= ma[a - 1]
    first = {}
    for j in range(a, z):
        if "low" not in first and low_for(j) is not None and c[j] < low_for(j) - EPS: first["low"] = j
        if not np.isnan(ma[j]):
            if c[j] >= ma[j]: armed = True
            elif armed and "ma" not in first: first["ma"] = j
        if "line" not in first and c[j] < L[j] - EPS: first["line"] = j
        if "line_deep" not in first and c[j] - L[j] < -.25 * atr[j] - EPS: first["line_deep"] = j
    whole = lambda upto: b.missing(T.floor("5min"), upto) == 0          # そこまで足が欠けていないか
    for k, name in (("low", "break_swing"), ("ma", "below_ma20"), ("line", "inside_line"), ("line_deep", "inside_line_atr025")):
        j = first.get(k)
        if j is not None and whole(ends[j]): o.update({f"post_{name}_bar": j - a + 1, f"post_{name}_min": int((ends[j] - T) / MIN)})
        else: o.update({f"post_{name}_bar": NONE if j is None and whole(X) else UNK, f"post_{name}_min": NONE if j is None and whole(X) else UNK})
    if whole(X):
        best, n = E, 0
        for j in range(a, z):
            if h[j] > best + EPS: best, n = h[j], n + 1
        o.update(post_new_high_count=n, post_body_pips=" ".join(str(pips(c[j] - op[j])) for j in range(a, z)))
        for k in ("up", "down"):
            m_ = ex[f"{k}_min"]; o[f"post_{k}_bar5"] = NA if m_ == NA else int(((T + m_ * MIN).floor("5min") - T.floor("5min")) / FIVE) + 1
    else: o.update(post_new_high_count=UNK, post_body_pips=UNK, post_up_bar5=UNK, post_down_bar5=UNK)
    hv = b.win(T, X); hl = pd.Series(L, index=f.index).reindex(hv.index.floor("5min")).values
    o["post_touched_line_hold"] = OK if (hv.l.values <= hl + EPS).any() else UNK if miss else NG
    # 出た後:持った時間と同じ長さ
    keys = ("post_after_up_pips", "post_after_reached_target", "post_after_back_above_entry", "post_after_touched_line")
    if not done: o.update({k: NA for k in keys}); return o
    n = int((X - T) / MIN) + 1; end = X + MIN + n * MIN
    w = b.win(X + MIN, end, ex=True); full = b.missing(X + MIN, end) == 0 and b.chart.index[-1] >= end - MIN
    cw = b.win(X + MIN, end); line = pd.Series(L, index=f.index).reindex(cw.index.floor("5min")).values
    seen = lambda hit: OK if hit else NG if full else UNK
    o.update(post_after_up_pips=pips(max(w.h.max() - E, 0)) if full and len(w) else UNK,
             post_after_reached_target=seen(len(w) and w.h.max() >= tp - EPS),
             post_after_back_above_entry=seen(len(w) and w.h.max() > E + EPS),
             post_after_touched_line=seen(len(cw) and bool((cw.l.values <= line + EPS).any())))
    return o


# ---------------- 候補 ----------------
def cand(trade, p, q):
    """LOSS_REVIEW の4つの分けの候補。文に数字が無い所は形を並べる(選ばない)。"""
    bad_items = " ".join(k for k, v in (trade.get("items") or {}).items() if v == NG)
    o = dict(cand_no_value_rr=yn(p["pre_rr"] < 2 - 1e-9), cand_no_value_items=bad_items)
    names = ("cand_timing_target", "cand_timing_entry", "cand_exit_swing", "cand_exit_ma20", "cand_exit_line", "cand_both", "cand_unknown")
    if q["post_result"] != "負け":
        o.update({k: NA if q["post_result"] != "まだ" else UNK for k in names}); return o

    def all_of(*v):
        return NG if NG in v else UNK if UNK in v else OK
    # 1: 損切りの後に利確の方へ行き、もっと良い所(入った値段より安く、線)で入れた
    got = (q["post_touched_line_hold"], q["post_after_touched_line"])
    better = NG if p["pre_line_pips"] <= 0 else OK if OK in got else UNK if UNK in got else NG
    o["cand_timing_target"] = all_of(q["post_after_reached_target"], better)
    o["cand_timing_entry"] = all_of(q["post_after_back_above_entry"], better)
    # 2: 一度伸びて、その後、損切りの前に弱った印が出た
    up = q["post_up_pips"]
    for key, name in (("swing", "break_swing"), ("ma20", "below_ma20"), ("line", "inside_line")):
        at = q[f"post_{name}_min"]
        if up == UNK: v = UNK
        elif up <= 0 or at == NONE: v = NG
        elif at == UNK: v = UNK
        else:
            ups = q["post__up_first"]; v = yn(ups is not None and at > ups)
        o[f"cand_exit_{key}"] = v

    def any_of(v):
        return OK if OK in v else UNK if UNK in v else NG
    t = any_of([o["cand_timing_target"], o["cand_timing_entry"]]); e = any_of([o[f"cand_exit_{k}"] for k in ("swing", "ma20", "line")])
    o["cand_both"] = all_of(t, e)
    rest = [t, e, o["cand_no_value_rr"]]
    o["cand_unknown"] = NG if OK in rest else UNK if UNK in rest else OK
    return o


def record(trade, m):
    b = Bars(trade, m); p = pre(trade, b); q = post(trade, b)
    # 「一度伸びた」= 出る側の値段が、入った値段を初めて超えた分(幅の下限は文に無い)
    T = pd.Timestamp(trade["entry_t"]); X = pd.Timestamp(trade["exit_t"]) if trade.get("exit_t") is not None else b.chart.index[-1] + MIN
    v = b.win(T, X, ex=True); hit = np.flatnonzero(v.h.values > b.sg * trade["entry_px"] + EPS)
    q["post__up_first"] = int((v.index[hit[0]] - T) / MIN) + 1 if len(hit) else None
    c = cand(trade, p, q); q["post_first_favorable_min"] = q.pop("post__up_first")
    return dict(id=trade["id"], side=trade["side"], **p, **q, **c)
