"""入る所の候補1つごとに、資料の項目を記録する。全部、判断の時(入る足が閉じた時)までに閉じた足だけで作る。
入る・見送るは、ここでは決めない(切り替えは switches.py)。使い方: python record.py --out <フォルダ>"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import run16 as R
import values as V
import directions as D
import lines as L
import candles as C
import indicators as I
from common import mirror, pivot_flags

CAL = F.HERE.parent / "data/calendar.csv"            # code/event_calendar_build.py が公開ページから作る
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
ROUND_STEP = V.num("N09", r"(\d+)円ごと")


class Book:
    """足と、足ごとに前から順に決まる値(向き・指標)。"""

    def __init__(self, P, bars):
        self.P, self.bars = P, bars
        _, self.st4, _, self.daily = F.context(P, bars, "L0")
        self.ends = {k: bars[k].end.values for k in ("M15", "H1", "H4", "D", "W")}
        self.side = {s: {k: (bars[k] if s > 0 else mirror(bars[k])) for k in self.ends} for s in (1, -1)}
        self.ind = {s: I.table(self.side[s]["M15"]) for s in (1, -1)}
        self.states = D.states(self)
        self.events = pd.read_csv(CAL, encoding="utf-8-sig", keep_default_na=False).to_dict("records") if CAL.exists() else []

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


def wall_ahead(book, T, sign, entry, atr):
    """すぐ先の日足・週足の線(確定した山谷で、終値でまだ越えていない物)とキリ番までの距離(15分足 ATR の倍数)。"""
    found = [((np.floor(entry / ROUND_STEP) + 1) * ROUND_STEP, "キリ番")]
    for tf, name in (("D", "日足の線"), ("W", "週足の線")):
        n = book.closed(tf, T)
        if not n:
            continue
        close = book.side[sign][tf].c.values[:n]
        for kind, i, price in book.states[tf][1][n - 1]:
            p = sign * price
            high_role = (kind == "H") == (sign > 0)
            later = close[i + 1:]
            if p > entry and not ((later > p).any() if high_role else (later < p).any()):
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


def five_axes(x):
    """5軸(ダウ・線・移動平均・オシレーター・値動き)のうち賛成の数。3軸の数とは混ぜない。"""
    return int(sum((x["eight"]["ダウ"] == 1, x["eight"]["支えと抑え"] == 1, x["ind"]["ma"] == 1,
                    x["ind"]["osc"] == 1, x["eight"]["ローソク足"] == 1)))


def six_questions(x):
    """6つの質問の はい/いいえ(決め方は AI の仮定 N37)。4番(指標)は記録だけ。"""
    return dict(q1_trend=x["favour"]["H4"] == 1, q2_line=x["line_below"], q3_agree=x["eight"]["上の足"] == 1,
                q4_indicator=x["ind"]["ma"] == 1 or x["ind"]["bb"] == 1, q5_action=x["eight"]["ローソク足"] == 1,
                q6_stop=True)                              # 損切りの場所(右肩・底の外)は必ず決まる


def one(book, r):
    """候補の行 r(finder.py の行。実際の値段)1つ分の記録。"""
    sign = 1 if r.side == "long" else -1
    T = np.datetime64(pd.Timestamp(r.time))
    i, brk = int(r.i), int(r.brk_i)
    m15, h4 = book.view(sign, "M15", T), book.view(sign, "H4", T)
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
    axis_a = ZONE_AXIS[0] <= deep <= ZONE_AXIS[1]
    axis_c = bool(flips)
    zone_lo, zone_hi = end - F.ZONES["Z3"][1] * (end - start), end - F.ZONES["Z3"][0] * (end - start)
    points = [int(p) for p in (r.test1_i, r.low_i, r.low2_i) if p >= 0]
    rev = C.reversal_in_zone(m15, points, zone_lo, zone_hi)
    depth = None
    if r.kind == "B":
        back = brk + 1 + int(np.argmin(m15.l.values[brk + 1:i + 1]))
        depth = float((m15.h.values[brk:back + 1].max() - m15.l.values[back]) / atr)
    wall_dist, wall_price, wall_name = wall_ahead(book, T, sign, entry, atr)
    any_crisis, down = crisis(m15, i)
    cal = calendar(book, T)
    now = C.kinds(m15, i)
    n4 = len(h4) - 1
    below = [s for s in (sl["support"]["final"],) if s is not None and L.at(s, n4) <= entry]
    horizontal = {name: L.four_filters(h4, daily_prices, p) for name, p in (("ネック", neck), ("損切り", stop), ("利確", target))}
    x = dict(
        fundamentals="未収集", calendar=cal, favour=favour, dirs=real,
        swings={tf: D.labelled_swings(book, tf, T) for tf in ("W", "D", "H4", "H1")},
        lines=sl, horizontal=horizontal, flips=flips, axis_a=axis_a, axis_b=True, axis_c=axis_c,
        axis_count=int(axis_a) + 1 + int(axis_c),
        zone=(zone_lo, zone_hi), zone_name=f"4時間足の波の戻り帯(深さ {100 * deep:.0f}%)", in_zone=bool(F.ZONES["Z3"][0] <= deep <= F.ZONES["Z3"][1]),
        reversal=None if rev is None else (rev[0], C.names(rev[1], sign)), candle=C.names(now, sign),
        confirm=C.confirm_candle(m15, i), against_wick="upper_wick" in now,
        entry_strategy="retest" if r.kind == "B" else "breakout", retest_depth_atr=depth,
        buildup=buildup(m15, brk), stop_pile="測れない", converging=inside_converging(h4, sl, entry),
        wall_dist=wall_dist, wall_price=sign * wall_price, wall_name=wall_name,
        crisis=any_crisis, crisis_fall=down, band=bool(sign > 0 and BAND_LO <= r.entry <= BAND_HI),
        officials="未収集", ind=I.read(book.ind[sign], i, favour["H4"] != 0),
        line_below=bool(below or flips or horizontal["損切り"]["strong"]), rr=float((target - entry) / (entry - stop)),
        measured=float(sign * (neck + (neck - low))), nearest_line=float(r.g2), stop_name="右肩の外" if r.form == "hs" else "底(天井)の外",
        target_name="大きい波の端")
    x["eight"] = eight_items(x)
    x["five"] = five_axes(x)
    x["six"] = six_questions(x)
    return x


def load():
    """今の作り(切り替えなし)の候補の行と、選ばれた行。"""
    P = F.params()
    F.OUT.mkdir(parents=True, exist_ok=True)
    R.events("L0", R.BASE_N, 1)
    ev = pd.read_pickle(R.path("L0", R.BASE_N, 1))
    return Book(P, F.all_bars(P)), ev, R.chosen(ev)


def flat(x):
    """表に書く形(列)。絵に使う細かい中身は落とす。"""
    cal = x["calendar"]
    out = {"ファンダ": x["fundamentals"], "予定表": "あり" if cal["covered"] else "表なし",
           "指標_前24時間": "; ".join(cal["before"] or []), "指標_後24時間": "; ".join(cal["after"] or []),
           "指標_表に無い物": cal["gaps"]}
    out.update({f"向き_{k}": D.JA[v] for k, v in x["dirs"].items()})
    for role, name in (("support", "入る側"), ("resistance", "反対側")):
        s = x["lines"][role]
        out[f"斜めの線_{name}_決まりだけの本数"] = s["by_owner_rule"]
        out[f"斜めの線_{name}_残した本数"] = s["kept"]
        out[f"斜めの線_{name}_落とした線"] = json.dumps(s["lost"])
        out[f"斜めの線_{name}_実体を横切る"] = "" if s["final"] is None else s["final"]["body"]
    for name, h in x["horizontal"].items():
        out[f"水平_{name}"] = f"上の足{'○' if h['higher'] else '×'} タッチ{h['touches']} キリ番{'○' if h['round'] else '×'} ブレイク{h['breaks']}"
    out.update({"帯": x["zone_name"], "軸A": x["axis_a"], "軸B": x["axis_b"], "軸C_転換の線": x["axis_c"], "軸の数": x["axis_count"],
                "反転の足": "" if x["reversal"] is None else x["reversal"][1], "判断の足の形": x["candle"], "確認の足": x["confirm"],
                "入り方": x["entry_strategy"], "戻りの深さATR": "" if x["retest_depth_atr"] is None else round(x["retest_depth_atr"], 2),
                "ため": x["buildup"], "損切りの溜まり": x["stop_pile"], "収束の中": x["converging"],
                "手前の壁ATR": round(x["wall_dist"], 2), "壁": x["wall_name"], "急な値動き": x["crisis"], "介入の帯の買い": x["band"],
                "要人発言": x["officials"], "移動平均": x["ind"]["ma"], "ボリンジャー": x["ind"]["bb"], "オシレーター": x["ind"]["osc"],
                "オシレーターに使った物": x["ind"]["osc_used"]})
    out.update({f"8_{k}": v for k, v in x["eight"].items()})
    out.update({"5軸の数": x["five"], **{f"6_{k}": v for k, v in x["six"].items()}})
    out.update({"形の値幅分の値段": round(x["measured"], 3), "手前の線": x["nearest_line"], "損切りの外にある物": x["stop_name"], "利確の場所": x["target_name"]})
    return out


def table(book, d):
    rows = []
    for r in d.itertuples():
        rows.append(dict(scene=r.scene, side=r.side, kind=r.kind, time=r.time, **flat(one(book, r))))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    book, _, d = load()
    t = table(book, d)
    t.to_csv(Path(a.out) / "records.csv", index=False, encoding="utf-8-sig")
    print(t.T.to_string(max_cols=15))
