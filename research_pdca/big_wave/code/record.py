"""入る所の候補1つごとに、資料の項目を記録する。全部、判断の時(入る足が閉じた時)までに閉じた足だけで作る。
入る・見送るは、ここでは決めない(rules.py)。成績は計算しない。"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import values as V
import directions as D
import lines as L
import candles as C
import indicators as I
from common import dow_states, mirror, pivot_flags

SHAPES, RETURNS = ("S", "T"), ("B", "T")      # 旗・三角・くさび / 戻ってから
CAL = Path(__file__).resolve().parents[1] / "data/calendar.csv"            # code/event_calendar_build.py が公開ページから作る
CAL_FROM, CAL_TO = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
CAL_TYPES = ("FOMC", "BOJ", "ECB", "BOE", "CPI", "PCE", "NFP", "GDP")
CAL_GAPS = "要人発言"                                   # 予定表に無い種類。「何も無い」とは数えない
USD_JPY = ("FOMC", "BOJ", "CPI", "PCE", "NFP", "GDP")
OVERLAP = V.num("N11", r"ATR×([\d.]+)")
WALL = V.num("N12", r"ATR×([\d.]+)")
CRISIS = V.num("N13", r"ATR×([\d.]+)")
CRISIS_BARS = V.whole("N14", r"直近(\d+)本")
EVENT_MIN = V.whole("N15", r"(\d+)分以内")
BAND_LO, BAND_HI = V.nums("N16", r"(\d+) から (\d+)")
ZONE_AXIS = V.pct("N17", r"(\d+)% から ([\d.]+)%")
BUILD_K = V.whole("N25", r"左右(\d+)本")
RR_MIN = V.num("X02", r"([\d.]+) 倍")
ROUND_STEP = V.num("N44", r"([\d.]+)円ごと")
CRISIS_BIG = (("H4", V.whole("N45", r"4時間足は直近(\d+)本")), ("D", V.whole("N45", r"日足は直近(\d+)本")))
CONV_BARS = V.whole("N46", r"直近(\d+)本")
SIFT = V.on("N51")                          # 逆側・割れたまま・利確の線は、支えの線に数えない
DEPTH_ALL = V.on("N52")                     # 戻りの深さを旗・三角の戻りにも記録
BREAK = V.num("E01", r"ATR×([\d.]+)")


class Book:
    """足と、足ごとに前から順に決まる値(向き・指標)。"""

    def __init__(self, P, bars):
        self.P, self.bars = P, bars
        self.st4, _, self.daily = F.context(P, bars)
        self.ends = {k: bars[k].end.values for k in ("E", "H1", "H4", "D", "W")}
        self.side = {s: {k: (bars[k] if s > 0 else mirror(bars[k])) for k in self.ends} for s in (1, -1)}
        self.ind = {s: I.table(self.side[s]["E"]) for s in (1, -1)}
        self.states = D.states(self)
        self.dow = D.dow_class(self)
        self.events = pd.read_csv(CAL, encoding="utf-8-sig", keep_default_na=False).to_dict("records") if CAL.exists() else []
        self.m15dir = {s: dow_states(self.side[s]["E"], D.K_OTHER)[0] for s in (1, -1)}

    def closed(self, tf, T):
        return int(np.searchsorted(self.ends[tf], T, side="right"))

    def view(self, sign, tf, T):
        """判断の時までに閉じた足だけ(売りは符号を反対にした足)。"""
        return self.side[sign][tf].iloc[:self.closed(tf, T)]


def calendar(book, T):
    """判断の時の前後24時間の発表・会合と、前後 N15 分の円・ドルの発表(K03 用)。予定は前から決まっている物なので後ろも見る。
    表が無い・期間の外は「表なし」。要人発言は表に無いので、いつも穴として残す(安全とは数えない)。
    時刻を確かめていない回は、日付(米東部)が前後24時間にかかれば「時刻未確認」として載せる。"""
    t = pd.Timestamp(T)
    have = {e["event"] for e in book.events}
    if not (set(CAL_TYPES) <= have and CAL_FROM <= t < CAL_TO):
        return dict(covered=False, near=None, before=None, after=None, gaps="全部")
    day = pd.Timedelta("24h")
    before, after, near = [], [], []
    for e in book.events:
        if not e["time_utc"]:
            start = pd.Timestamp(e["date_utc"], tz="America/New_York").tz_convert("UTC").tz_localize(None)
            if start <= t + day and start + day >= t - day:
                before.append(f"{e['event']} {e['date_utc']}(時刻未確認)")
            continue
        x = pd.Timestamp(f"{e['date_utc']} {e['time_utc']}")
        if abs(x - t) <= day:
            (before if x <= t else after).append(f"{e['event']} {x:%m-%d %H:%M}")
            if e["event"] in USD_JPY and abs((x - t).total_seconds()) <= EVENT_MIN * 60:
                near.append(e["event"])
    return dict(covered=True, near=near, before=before, after=after, gaps=CAL_GAPS)


def crisis(m15, i):
    """直近の急な下げ・上げ(買いの向き: down = 入る向きと逆の急な動き)。ATR はその足の1本前。"""
    a = max(1, i - CRISIS_BARS + 1)
    rng = (m15.h.values[a:i + 1] - m15.l.values[a:i + 1]) >= CRISIS * m15.atr.values[a - 1:i]
    down = rng & (m15.c.values[a:i + 1] < m15.o.values[a:i + 1])
    return bool(rng.any()), bool(down.any())


def wall_broken(o, c, atr, i, level, up):  # CORE K28
    """日足・週足の壁(足 i の山谷)を、その後もう抜けたか。首の抜けと同じ: 終値で ATR×E01 以上先へ、次の足も同じ向き。
    N50 off は前の作り(終値が少しでも越えたら抜けた)。足は判断の時までに閉じた物だけ(買いの向き)。"""
    k = 1 if up else -1
    j = np.arange(i + 1, len(c))
    if not F.K28_ALL:
        return bool((k * (c[j] - level) > 0).any())
    return bool(len(L.valid_breaks(o, c, j[k * (c[j] - level) > F.BRK * atr[j]], down=not up)))


def wall_ahead(book, T, sign, entry, atr):
    """すぐ先の日足・週足の線(確定した山谷で、終値でまだ越えていない物)とキリ番までの距離(入る足の ATR の倍数)。"""
    found = [((np.floor(entry / ROUND_STEP) + 1) * ROUND_STEP, "キリ番")] if ROUND_STEP > 0 else [(np.inf, "無し")]
    for tf, name in (("D", "日足の線"), ("W", "週足の線")):
        n = book.closed(tf, T)
        if not n:
            continue
        d = book.side[sign][tf]
        o, close, a = d.o.values[:n], d.c.values[:n], d.atr.values[:n]
        for kind, i, price in book.states[tf][1][n - 1]:
            p = sign * price
            if p > entry and not wall_broken(o, close, a, i, p, (kind == "H") == (sign > 0)):
                found.append((p, name))
    price, name = min(found)
    return float((price - entry) / atr), float(price), name


def inside_converging(h4, lines, close):
    """支えの線が抑えの線より急に近づいていて(収束)、今の値段が2本の間にあるか。"""
    s, r = lines["support"]["final"], lines["resistance"]["final"]
    if s is None or r is None:
        return False
    n = len(h4) - 1
    return bool(s["slope"] > r["slope"] and L.at(s, n) < close < L.at(r, n))


def buildup(m15, brk):
    """抜ける前のため: 抜けた足より前の小さい谷2つが切り上がっている(買いの向き)。"""
    low = pivot_flags(m15.h.values[:brk], m15.l.values[:brk], BUILD_K)[1]
    q = np.nonzero(low)[0][-2:]
    return bool(len(q) == 2 and m15.l.values[q[1]] > m15.l.values[q[0]])


def eight_items(x):  # CORE K47
    """CORE K47: 入る前の8項目を 賛成(+1)・反対(-1)・不明(0) で記録する。決め方は AI の仮定(N36)。"""
    higher = [x["favour"][t] for t in ("W", "D", "H4")]
    ind = [v for v in (x["ind"]["ma"], x["ind"]["bb"], x["ind"]["osc"]) if v]
    return dict(
        上の足=-1 if -1 in higher else (1 if 1 in higher else 0),
        ダウ=x["favour"]["H4"],
        支えと抑え=-1 if x["wall_dist"] <= WALL else (1 if x["axis_c"] else 0),
        チャートの形=1,                                   # ネックを終値で抜けた二番底・三尊だけが候補になる
        ローソク足=1 if (x["reversal"] or x["confirm"]) else (-1 if x["against_wick"] else 0),
        指標=0 if not ind else int(np.sign(sum(ind))),
        ファンダ=0,                                        # 未収集
        損切りの置き方=1 if x["rr"] >= RR_MIN else -1)


def five_axes(x, indicators=True):  # CORE K49
    """5軸(ダウ・線・移動平均・オシレーター・値動き)のうち賛成の数。3軸の数とは混ぜない。
    indicators=False は指標の票を全部無しにした時の数(K44 の確かめ用)。"""
    ind = (x["ind"]["ma"] == 1) + (x["ind"]["osc"] == 1) if indicators else 0
    return int((x["eight"]["ダウ"] == 1) + bool(x["line_below"]) + ind + (x["eight"]["ローソク足"] == 1))


def six_questions(x):  # CORE K50
    """6つの質問の はい/いいえ。どれで見送るかは rules.py(3番と4番は記録だけ)。"""
    return dict(q1_trend=x["dirs"]["H4"] in ("up", "down"), q2_line=x["drawable"],
                q3_agree=x["favour"]["H4"] == 1 and x["m15_favour"] == 1,
                q4_indicator=x["ind"]["ma"] == 1 or x["ind"]["bb"] == 1, q5_action=x["eight"]["ローソク足"] == 1,
                q6_stop=True)                              # 損切りの場所(型の端の外)は必ず決まる


def near_levels(book, r):
    """手前の4時間足の山と谷(実際の値段)。確定していて、その後まだ越えていない物のうち、入る値段に一番近い物。"""
    T = np.datetime64(pd.Timestamp(r.time))
    j = book.closed("H4", T) - 1
    h4 = book.bars["H4"]
    h, l = h4.h.values[:j + 1], h4.l.values[:j + 1]
    hi_f, lo_f = pivot_flags(h, l, book.P.k_h4)
    piv_hi, piv_lo = np.nonzero(hi_f)[0], np.nonzero(lo_f)[0]
    piv_hi = piv_hi[piv_hi <= j - book.P.k_h4]
    piv_lo = piv_lo[piv_lo <= j - book.P.k_h4]
    s = int(np.searchsorted(book.bars["E"].t.values, h4.end.values[j]))
    part = book.bars["E"].iloc[s:int(r.i) + 1]
    tail_h = part.h.max() if len(part) else -np.inf
    tail_l = part.l.min() if len(part) else np.inf
    up = [h[i] for i in piv_hi if h[i] > r.entry and h[i] >= tail_h and not (h[i + 1:] > h[i]).any()]
    dn = [l[i] for i in piv_lo if l[i] < r.entry and l[i] <= tail_l and not (l[i + 1:] < l[i]).any()]
    return (round(float(min(up)), F.DIGITS) if up else None), (round(float(max(dn)), F.DIGITS) if dn else None)


def big_fall(book, sign, T):
    """大きい足(4時間足・日足)の、入る向きと逆の急な値動き(N45)。"""
    out = False
    for tf, n in CRISIS_BIG:
        v = book.view(sign, tf, T).iloc[-(n + 1):]
        rng = (v.h.values[1:] - v.l.values[1:]) >= CRISIS * v.atr.values[:-1]
        out |= bool((rng & (v.c.values[1:] < v.o.values[1:])).any())
    return out


def strict_filters(book, sign, T, h4, x):  # CORE K23
    """K23 の4つを全部通る線が有るか(記録だけ。点。ふるい落とさない)。"""
    ok = lambda f: f["higher"] and f["strong"] and f["round"] and not f["worn"]
    dn = book.closed("D", T)
    daily = [sign * p for _, _, p in book.states["D"][1][dn - 1]] if dn else []
    flips = sum(ok(L.four_filters(h4, daily, (z["lo"] + z["hi"]) / 2)) for z in x["flips"])
    return dict(flips_ok=int(flips), levels_ok=[n for n, f in x["horizontal"].items() if ok(f)])


def level_price(h4, p):  # CORE K22
    """値段 p の所で何回も止まった水平の線の値段(近い山と谷の真ん中の値)。"""
    a, n = float(h4.atr.values[-1]), len(h4)
    hs, ls = L.swings(h4)
    first = max(0, n - L.PERIOD)
    prices = np.r_[h4.h.values[hs[hs >= first]], h4.l.values[ls[ls >= first]]]
    return float(np.median(prices[np.abs(prices - p) <= L.SAME * a]))


def good_lines(h4, entry, target, slant, flips, horizontal, neck, stop):  # CORE K22, K23, K28
    """支えの線として数える物(買いの向き)。入る値段の逆側・割れたまま(終値で ATR×E01 以上)・利確の値段そのものは数えない。
    戻り値: (斜めの支えを数えるか, 数える転換の帯, 数える水平の線の名前)。"""
    a, n = float(h4.atr.values[-1]), len(h4)
    need = F.K28_ALL
    near_goal = lambda v: abs(v - target) <= L.SAME * a
    broken = lambda level, start: L.broken_now(h4, level, start, BREAK, need)
    line = slant["support"]["final"]
    slant_ok = False
    if line is not None:
        y = L.at(line, np.arange(n))
        slant_ok = bool(y[-1] <= entry and not near_goal(y[-1]) and not broken(y, line["b"]))
    flips = [z for z in flips if z["lo"] <= entry and not (z["lo"] - L.SAME * a <= target <= z["hi"] + L.SAME * a)
             and not broken(z["lo"], z["m"] + 1)]
    first = max(0, n - L.PERIOD)
    level = []
    for name, p in (("ネック", neck), ("損切り", stop)):              # 利確の所の線は、支えに数えない
        if not horizontal[name]["strong"]:
            continue
        m = level_price(h4, p)
        if m <= entry and not near_goal(m) and not broken(m, first):
            level.append(name)
    return slant_ok, flips, level


def one(book, r):
    """候補の行 r(finder.py の行。実際の値段)1つ分の記録。"""
    sign = 1 if r.side == "long" else -1
    T = np.datetime64(pd.Timestamp(r.time))
    i, brk = int(r.i), int(r.brk_i)
    m15, h4 = book.view(sign, "E", T), book.view(sign, "H4", T)
    assert i == len(m15) - 1
    atr = float(m15.atr.values[i])
    entry, stop, target = sign * r.entry, sign * r.stop3, sign * r.g1
    neck, low = sign * r.neck, sign * r.low
    end, start = sign * r.wave_end, sign * r.wave_start
    real, favour = D.directions(book, T, sign)
    sl = L.slanted(h4)
    dn = book.closed("D", T)
    daily_prices = [sign * p for _, _, p in book.states["D"][1][dn - 1]] if dn else []
    flips = [z for z in L.flip_lines(h4) if z["hi"] >= low - OVERLAP * atr and z["lo"] <= neck + OVERLAP * atr]
    deep = float(r.retrace)
    axis_a = ZONE_AXIS[0] <= deep <= ZONE_AXIS[1]            # CORE K31: 50〜61.8%(記録)
    axis_c = bool(flips)
    zone_lo, zone_hi = end - F.ZONE[1] * (end - start), end - F.ZONE[0] * (end - start)
    points = [int(p) for p in (r.test1_i, r.low_i, r.low2_i) if p >= 0]
    rev = C.reversal_in_zone(m15, points, zone_lo, zone_hi)
    depth, depths = None, {}
    if r.kind in (RETURNS if DEPTH_ALL else ("B",)):          # K43: 測り方は資料に無いので3通りとも記録(どれでも落とさない)
        back = brk + 1 + int(np.argmin(m15.l.values[brk + 1:i + 1]))
        depth = float((m15.h.values[brk:back + 1].max() - m15.l.values[back]) / atr)
        depths = {"抜けた後の端から": depth, "抜けた足の終値から": float((m15.c.values[brk] - m15.l.values[back]) / atr),
                  "ネックの内側へ": float((neck - m15.l.values[back]) / atr)}
    wall_dist, wall_price, wall_name = wall_ahead(book, T, sign, entry, atr)
    any_crisis, down = crisis(m15, i)
    cal = calendar(book, T)
    now = C.kinds(m15, i)
    n4 = len(h4) - 1
    below = [s for s in (sl["support"]["final"],) if s is not None and L.at(s, n4) <= entry]
    horizontal = {name: L.four_filters(h4, daily_prices, p) for name, p in (("ネック", neck), ("損切り", stop), ("利確", target))}
    if SIFT:
        slant_ok, flips, level_ok = good_lines(h4, entry, target, sl, flips, horizontal, neck, stop)
        axis_c = bool(flips)
    else:
        slant_ok, level_ok = None, None
    conv = inside_converging(h4, sl, entry)
    for tf in ("H1", "E"):                                   # K25: 1時間足・15分足でも見る(N40)
        v = book.view(sign, tf, T).iloc[-CONV_BARS:].reset_index(drop=True)
        conv |= inside_converging(v, L.slanted(v), entry)
    strong = any(h["strong"] for h in horizontal.values())
    m15dir = book.m15dir[sign][i]
    first = int(r.s if r.kind in SHAPES else r.test1_i)
    x = dict(
        fundamentals="未収集", calendar=cal, favour=favour, dirs=real,
        swings={tf: D.labelled_swings(book, tf, T) for tf in ("W", "D", "H4", "H1", "E")},
        dow=D.classify(book, T),                                             # CORE K13
        # CORE K29: 資料どおりのトリプル根拠(帯 50〜61.8%・反転の形(二番底・三尊だけ)・役目が逆の線)。記録と分けた表だけ
        b_pattern=r.kind not in SHAPES, triple_as_written=bool(axis_a and r.kind not in SHAPES and axis_c),
        lines=sl, horizontal=horizontal, flips=flips, axis_a=axis_a, axis_b=True, axis_c=axis_c,
        axis_count=int(axis_a) + 1 + int(axis_c),
        zone=(zone_lo, zone_hi), zone_name=f"4時間足の波の戻り帯(深さ {100 * deep:.0f}%)", in_zone=bool(F.ZONE[0] <= deep <= F.ZONE[1]),
        reversal=None if rev is None else (rev[0], C.names(rev[1], sign)),
        reversal_time="" if rev is None else str(pd.Timestamp(m15.end.iat[rev[0]])), candle=C.names(now, sign),
        confirm=C.confirm_candle(m15, i), against_wick="upper_wick" in now,
        entry_strategy="retest" if r.kind in RETURNS else "breakout", retest_depth_atr=depth,
        retest_depths=depths, buildup=buildup(m15, brk), stop_pile="測れない", converging=conv, big_fall=big_fall(book, sign, T),
        wall_dist=wall_dist, wall_price=sign * wall_price, wall_name=wall_name,
        crisis=any_crisis, crisis_fall=down, band=bool(F.PAIR == "USDJPY" and sign > 0 and BAND_LO <= r.entry <= BAND_HI),
        officials="未収集", ind=I.read(book.ind[sign], i, favour["H4"] != 0),
        line_below=bool(slant_ok or flips or "損切り" in level_ok) if SIFT else bool(below or flips or horizontal["損切り"]["strong"]),
        drawable=bool(slant_ok or flips or level_ok) if SIFT else bool(sl["support"]["final"] is not None or flips or strong),
        slant_ok=slant_ok, level_ok=level_ok,          # 数えた線(絵に描くのはこれだけ)
        m15_favour=1 if m15dir == "up" else (-1 if m15dir == "down" else 0),
        returns=int(r.returns), first_i=first, rr=float((target - entry) / (entry - stop)),
        measured=float(sign * (neck + (neck - low))), nearest_line=float(r.g2),
        stop_name="右肩の外" if r.form == "hs" else ("形の一番端の外" if r.kind in SHAPES else "底(天井)の外"),
        target_name=getattr(r, "g_name", "大きい波の端"))
    x["k23"] = strict_filters(book, sign, T, h4, x)
    ok = lambda f: f["higher"] and f["strong"] and f["round"] and not f["worn"]     # CORE K23 の切り替えで使う値
    good = [z for z in flips if ok(L.four_filters(h4, daily_prices, (z["lo"] + z["hi"]) / 2))]
    if SIFT:
        x["k23_all"] = dict(axis_c=bool(good), line_below=bool(slant_ok or good or ("損切り" in level_ok and ok(horizontal["損切り"]))),
                            drawable=bool(slant_ok or good or any(ok(horizontal[n]) for n in level_ok)))
    else:
        x["k23_all"] = dict(axis_c=bool(good), line_below=bool(below or good or ok(horizontal["損切り"])),
                            drawable=bool(sl["support"]["final"] is not None or good or any(ok(f) for f in horizontal.values())))
    x["flip_filters"] = [L.four_filters(h4, daily_prices, (z["lo"] + z["hi"]) / 2) for z in flips]     # 使った転換の線の4つの答え
    x["wall_filters"] = L.four_filters(h4, daily_prices, wall_price)                                  # 手前の壁の4つの答え
    x["eight"] = eight_items(x)                               # CORE K47
    x["five"] = five_axes(x)
    x["six"] = six_questions(x)
    return x


def all_four(x):  # CORE K23
    """水平の線と転換の線を、4つの答えが全部通る物だけにした時の記録。"""
    y = dict(x, **x["k23_all"])
    y["eight"] = eight_items(y)
    y["five"] = five_axes(y)
    y["six"] = six_questions(y)
    return y


def flat(x):
    """表に書く形(列)。絵に使う細かい中身は落とす。"""
    cal = x["calendar"]
    out = {"ファンダ": x["fundamentals"], "予定表": "あり" if cal["covered"] else "表なし",
           "指標_前24時間": "; ".join(cal["before"] or []), "指標_後24時間": "; ".join(cal["after"] or []),
           "指標_表に無い物": cal["gaps"]}
    out.update({f"向き_{k}": D.JA[v] for k, v in x["dirs"].items()})
    out.update({f"ダウ分類_{k}": D.JA[v] for k, v in x["dow"].items()})     # CORE K13
    higher = [x["favour"][t] for t in ("W", "D", "H4", "H1")]
    out["上の足が食い違う"] = 1 in higher and -1 in higher                   # CORE K12: 分けて出す組
    out["日足がレンジ"] = x["dirs"]["D"] == "range"                          # CORE K11: 分けて出す組
    out.update({"反転の形が資料の形": x["b_pattern"], "資料どおりのトリプル": x["triple_as_written"]})     # CORE K29
    for role, name in (("support", "入る側"), ("resistance", "反対側")):
        s = x["lines"][role]
        out[f"斜めの線_{name}_決まりだけの本数"] = s["by_owner_rule"]
        out[f"斜めの線_{name}_残した本数"] = s["kept"]
        out[f"斜めの線_{name}_落とした線"] = json.dumps(s["lost"])
        out[f"斜めの線_{name}_実体を横切る"] = "" if s["final"] is None else s["final"]["body"]
    answers = lambda h: f"上の足{'○' if h['higher'] else '×'} タッチ{h['touches']} キリ番{'○' if h['round'] else '×'} ブレイク{h['breaks']}"
    for name, h in x["horizontal"].items():
        out[f"水平_{name}"] = answers(h)
    out["転換の線の4つの答え"] = " / ".join(map(answers, x["flip_filters"]))
    out["手前の壁の4つの答え"] = answers(x["wall_filters"])
    out["発表の幅の中"] = " ".join(cal["near"] or [])
    out.update({"帯": x["zone_name"], "軸A": x["axis_a"], "軸B": x["axis_b"], "軸C_転換の線": x["axis_c"], "軸の数": x["axis_count"],
                "反転の足": "" if x["reversal"] is None else x["reversal"][1], "反転の足が閉じた時": x["reversal_time"], "判断の足の形": x["candle"], "確認の足": x["confirm"],
                # CORE K43: 抜け・戻りの入り方と、戻りの深さ(3通り)・回数は記録。深さと回数で落とさない(資料は「理想」)
                "入り方": x["entry_strategy"], "戻りの深さATR": "" if x["retest_depth_atr"] is None else round(x["retest_depth_atr"], 2),
                **{f"戻りの深さ_{k}": round(x["retest_depths"][k], 2) if x["retest_depths"] else "" for k in ("抜けた後の端から", "抜けた足の終値から", "ネックの内側へ")},
                "ため": x["buildup"], "損切りの溜まり": x["stop_pile"], "収束の中": x["converging"],
                "手前の壁ATR": round(x["wall_dist"], 2), "壁": x["wall_name"], "急な値動き": x["crisis"], "大きい足の急な値動き": x["big_fall"], "介入の帯の買い": x["band"],
                "要人発言": x["officials"], "移動平均": x["ind"]["ma"], "ボリンジャー": x["ind"]["bb"], "オシレーター": x["ind"]["osc"],
                "オシレーターに使った物": x["ind"]["osc_used"]})
    out.update({f"8_{k}": v for k, v in x["eight"].items()})
    out.update({"5軸の数": x["five"], **{f"6_{k}": v for k, v in x["six"].items()}})
    out.update({"点_K23_4つ全部通る水平線": " ".join(x["k23"]["levels_ok"]) or "なし", "点_K23_4つ全部通る転換線の数": x["k23"]["flips_ok"],
                "点_K31_50〜61.8%": x["axis_a"], "点_K48_反対の項目": " ".join(k for k, v in x["eight"].items() if v == -1) or "なし",
                "戻りの回数": x["returns"]})
    out.update({"形の値幅分の値段": round(x["measured"], 3), "手前の線": x["nearest_line"], "損切りの外にある物": x["stop_name"], "利確の場所": x["target_name"]})
    return out
