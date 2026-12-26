"""資料の決まりで候補を残す。1つの決まりに1つの関数。数字は ASSUMPTIONS.csv から。成績は計算しない。

版は切り替え1つ(sell_h4):
  False = 売りも買いと同じ扱い
  True  = 売りは4時間足の向きが下の時だけ(所有者は未回答。K08・K15)
indicators=False は、指標の票を全部無しにした時の数を出す(K44 の確かめ用。版ではない)。"""
import numpy as np
import pandas as pd

import finder as F
import record as Rc
import targets as G
import values as V
from common import pivot_flags

ORD = {"A": 0, "S": 1, "B": 2, "T": 3}
# 33回目の形(15分足・波の端・同じ足は1つ)に戻す切り替え。load(entry="M15") と合わせると 22回・15回が出る
OLD = dict(target="wave", both=False, k53=False, limits=(), k28=False)
LIMITS = ("neckline", "direction")          # C06・C07: 1つの首の線で抜け1回と戻り1回まで / 同じ日の買いと売りの両方はしない
AXES_MIN = V.whole("N26", r"(\d+)軸以上")
FIVE_MIN = V.whole("N27", r"(\d+)軸以上")
AXIS_A_FROM = V.pct("N47", r"([\d.]+)% 以上")[0]
WALL = Rc.WALL
RR_MIN = V.num("X02", r"([\d.]+) 倍")


def k03(r, x, ind):  # CORE K03, K04
    """指標の発表の前後 N15 分は入らない。幅は資料の中でぶつかる(60分と30分)。所有者は未決で、N15 分を使う。"""
    return not (x["calendar"]["covered"] and x["calendar"]["near"])


def k05(r, x, ind):  # CORE K05
    """158〜162円では円売り(ドル円の買い)をしない。要人発言は未収集(記録に「未収集」と出す)。"""
    return not x["band"]


def k06(r, x, ind):  # CORE K06
    """急な値動き(ATR×N13 以上)の最中は入らない。どの足の何本を見るかは AI の仮定(N14・N45)。"""
    return not (x["crisis"] or x["big_fall"])


def k10(r, x, ind):  # CORE K10
    """すぐ先 ATR×N12 以内に日足・週足の線かキリ番があれば入らない。ATR は15分足。"""
    return x["wall_dist"] > WALL


def k25(r, x, ind):  # CORE K25
    """2本の線が狭まる中では入らない(4時間足・1時間足・15分足)。"""
    return not x["converging"]


def k27_buildup(r, x, ind):
    """抜けの3つのしるしのうち「ため」だけ(戻りの入りには当てない)。他の2つは入れていないので K27 は未実装と書く。"""
    return r.kind in Rc.RETURNS or x["buildup"]


def axis_count(r, x):
    """3つの根拠の数。反転の形(B)は候補なら必ず1。A は戻りの深さが N47 以上、C は転換の線。"""
    return int(r.retrace >= AXIS_A_FROM) + 1 + int(x["axis_c"])


def k30(r, x, ind):  # CORE K30
    return axis_count(r, x) >= AXES_MIN


def k40(r, x, ind):  # CORE K40
    """戻り帯の中で反転の足(ピンバー・包み足・大陽線/大陰線)が出た形だけ。帯に着いただけでは入らない。"""
    return x["reversal"] is not None


def k49(r, x, ind):  # CORE K49
    """5軸が2つ以下なら見送り、3〜4は候補(資料の字のまま。移動平均とオシレーターも数える)。
    指標の票で3つ目になる入りがあるので K44 とぶつかる(README と FIDELITY に書く)。"""
    return Rc.five_axes(x, ind) >= FIVE_MIN


def k50(r, x, ind):  # CORE K50
    """6つの質問の1・2・5・6番。3番(上と下の足が同じ向き)は所有者の答え M176 とぶつかるので記録だけ、4番(指標)も記録だけ。"""
    six = Rc.six_questions(x)
    return all(six[q] for q in ("q1_trend", "q2_line", "q5_action", "q6_stop"))


def sell_h4(r, x, ind):
    return r.side == "long" or x["favour"]["H4"] == 1


RULES = {"K03": k03, "K05": k05, "K06": k06, "K10": k10, "K25": k25, "K27": k27_buildup,
         "K30": k30, "K40": k40, "K49": k49, "K50": k50}


def continues(book, r):  # CORE K28
    """抜けた次の足が、入る向きの色で、抜けた足の終値より先で閉じたか(資料「次足の方向継続(フェイク除外)」)。
    戻ってから入る形にも当てる(choose の k28)。"""
    m15 = book.side[1 if r.side == "long" else -1]["E"]
    m = int(r.brk_i)
    return m + 1 < len(m15) and bool(m15.c.iat[m + 1] > m15.c.iat[m] and m15.c.iat[m + 1] > m15.o.iat[m + 1])


# 資料の字のままだが、入りが変わる決まり。今は全部切ってある(どれも版にはしない)。回数は run.py --switches で出す。
SWITCHES = {
    "K23_線の4つの答えを全部必要": lambda book, r, x: True,          # choose が記録を置き換える
    "K44_指標を根拠に数えない": lambda book, r, x: True,             # choose が指標の票を切る
    "形の端が帯の中(38.2〜78.6%)": lambda book, r, x: F.ZONE[0] <= pattern_retrace(r) <= F.ZONE[1],
    "形の端が帯の中(50〜61.8%)": lambda book, r, x: Rc.ZONE_AXIS[0] <= pattern_retrace(r) <= Rc.ZONE_AXIS[1],
    "K08_週足・日足・4時間足のどれかが逆なら見送り": lambda book, r, x: x["eight"]["上の足"] != -1,
    "K15_4時間足が同じ向きだけ": lambda book, r, x: x["favour"]["H4"] == 1,
    "K48_8項目に反対が1つでもあれば見送り": lambda book, r, x: -1 not in x["eight"].values(),
    "K42_判断の足が確認の足だけ": lambda book, r, x: bool(x["confirm"]),
    "K29_根拠3つだけ": lambda book, r, x: axis_count(r, x) == 3,
    "K31_帯(50〜61.8%)に止まった物だけを根拠に数える": lambda book, r, x: int(x["axis_a"]) + 1 + int(x["axis_c"]) >= AXES_MIN,
}


def pattern_retrace(r):
    """反転の形そのものの端(二番底・三尊の一番安い足、旗などは形の中の一番安い足)が、波の何%戻った所か。"""
    return round(float((r.wave_end - r.low) / (r.wave_end - r.wave_start)), 4)


def line_stop(book, d):  # CORE K53
    """既定で入っている: 旗・三角・くさびの損切りを、反対側の線(判断の足の所)からも ATR×0.5 以上外に置く。"""
    rows = d.to_dict("records")
    for r in rows:
        if r["kind"] in Rc.SHAPES:
            s = 1 if r["side"] == "long" else -1
            first, brk = int(r["tl"].split(";")[0]), int(r["brk_i"])
            line = s * (r["lo0"] + (r["lo1"] - r["lo0"]) * (r["i"] - first) / (brk - first))
            r["stop3"] = round(float(s * min(s * r["stop3"], line - F.STOP * book.side[s]["E"].atr.iat[int(r["i"])])), F.DIGITS)
    return pd.DataFrame(rows, columns=d.columns)


def next_bar(book, ev):  # CORE K28
    """抜けた次の足が、入る向きの色で、抜けた足の終値より先で閉じた物だけ。
    抜けてすぐの入りは、次の足の終値に移る(判断の足がその足になる。損切りの ATR もその足)。
    戻りの入り(kind B・T)は choose が continues で同じ条件を当てる。"""
    rows = []
    for r in ev.to_dict("records"):
        s = 1 if r["side"] == "long" else -1
        m15 = book.side[s]["E"]
        m = int(r["brk_i"])
        n = m + 1
        if n >= len(m15) or not (m15.c.iat[n] > m15.c.iat[m] and m15.c.iat[n] > m15.o.iat[n]):
            continue
        if r["i"] < n:
            if m15.l.iat[n] < s * r["low"]:
                continue
            level = s * r["stop3"] + F.STOP * m15.atr.iat[r["i"]]
            r.update(i=n, time=str(pd.Timestamp(book.ends["E"][n])), entry=round(float(s * m15.c.iat[n]), F.DIGITS),
                     stop3=round(float(s * (level - F.STOP * m15.atr.iat[n])), F.DIGITS),
                     hours=round(float((book.ends["E"][n] - m15.t.values[int(r["low_i"])]) / np.timedelta64(1, "h")), 2))
        rows.append(r)
    return pd.DataFrame(rows, columns=ev.columns)


def higher_zone(d):  # CORE K09, K24
    """上の足(4時間足の波)の戻り帯 Z01 まで押した(戻した)形だけ。下の足の形だけでは理由にしない。
    日足がはっきり逆の行(K11)と、始まりと端が同じ4時間足の波(W13)も外す。"""
    lo, hi = F.ZONE
    return d[~d.daily_bad.astype(bool) & (d.retrace >= lo) & (d.retrace <= hi) & ~d.same_bar.astype(bool)]


def dead(book, r):
    """直し2: 損切りを取る足より後、判断の足までに、損切りの値段に触れた形は終わり。"""
    m15 = book.bars["E"]
    sb = int(r.right_i) if r.form == "hs" else int(r.low_i if r.kind in Rc.SHAPES else r.anchor_i)
    i = int(r.i)
    if sb >= i:
        return False
    if r.side == "long":
        return bool(m15.l.values[sb + 1:i + 1].min() <= r.stop3 + 1e-9)
    return bool(m15.h.values[sb + 1:i + 1].max() >= r.stop3 - 1e-9)


def rr_filter(d):  # CORE K56
    """利確(targets.py の線)が損切りの X02 倍以上。"""
    d = d.assign(rr=((d.g1 - d.entry) / (d.entry - d.stop)).round(3))
    return d[d.rr >= RR_MIN].sort_values(["i", "side"]).reset_index(drop=True)


def one_line(d):
    """C06(38回目の点検・所有者 Q5「両方を別々に記録」): 1つの波の押しで、最初に入れた首の線(旗などは形の線)の
    抜け1回と、同じ線への戻り1回まで。ほかの線の入りは数えない。結果は見ないで、時間の早い順で決める。"""
    keep = []
    for _, g in d.groupby(["side", "end_i"], sort=False):
        g = g.sort_values(["i", "kind"])
        g = g[g.brk_i == g.brk_i.iloc[0]]
        back = g.kind.isin(Rc.RETURNS)
        keep += list(g[~back].index[:1]) + list(g[back].index[:1])
    return d.loc[sorted(keep)]


def opportunities(d):
    """別々の機会の番号(行ごと)。同じ向きで4時間以内か、同じ押し(波の端の足)なら1つ(38・40回目の数え方)。"""
    x = d.assign(when=pd.to_datetime(d.time), pos=range(len(d)))
    parent = list(range(len(d)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for _, g in x.groupby("side"):
        g = g.sort_values("when")
        p, w = g.pos.values, g.when.values
        for a in range(len(p) - 1):
            if w[a + 1] - w[a] <= np.timedelta64(4, "h"):
                parent[find(p[a + 1])] = find(p[a])
        for _, h in g.groupby("end_i"):
            for b in h.pos.values[1:]:
                parent[find(b)] = find(h.pos.values[0])
    return np.array([find(i) for i in range(len(d))], int)


class Judge:
    def __init__(self, P, bars, rows):
        self.book, self.rows, self.cache = Rc.Book(P, bars), rows, {}

    def side(self, sign):
        """片方の向きの波(finder._Side)。1回だけ作る。"""
        if not hasattr(self, "sides"):
            ctx = F.context(self.book.P, self.book.bars)
            ix = F.build_index(self.book.bars, ctx[1])
            self.sides = {s: F._Side(self.book.P, self.book.bars, ctx, ix, s) for s in (1, -1)}
        return self.sides[sign]

    def one_direction(self, d, reading="day"):
        """C07: 反対の向きを同時に持たない。先に入った方を残す。判断の足までの足だけで決まる。
        "day"  (既定): 38回目の点検の言葉「同じ日の買いと売りの両方をやめる」のとおり。日本の日付が同じ反対向きは入らない。
        "wave" (数える時だけ): 先に入った押し(始まりと端が同じ波)がまだ今の波なら、反対は入らない。
        "held" (数える時だけ): 端が伸びても、始まりが同じ波が続く間は、反対は入らない。"""
        day = lambda t: (pd.Timestamp(t) + pd.Timedelta(hours=9)).date()
        kept, idx = [], []
        for r in d.sort_values(["i", "side"]).itertuples():
            stop = False
            for k in kept:
                if k.side == r.side:
                    continue
                if reading == "day":
                    stop = stop or day(k.time) == day(r.time)
                else:
                    w = self.side(1 if k.side == "long" else -1).wave(int(r.i))
                    stop = stop or (w is not None and w.i0 == k.wave_start_h4 and (reading == "held" or w.e5 == k.end_i))
            if not stop:
                kept.append(r)
                idx.append(r.Index)
        return d.loc[idx].sort_values(["i", "side"])

    def record(self, r):
        key = (r.kind, r.side, r.i, r.end_i, r.brk_i, r.entry, r.stop3, r.neck, r.wave_end, r.wave_start, r.g1)
        if key not in self.cache:
            self.cache[key] = Rc.one(self.book, r)
        return self.cache[key]

    def choose(self, sell4h=False, indicators=True, drop=(), switches=(), target=G.DEFAULT, both=True, k53=True, shape_ret=None, limits=LIMITS, k28=True):
        """残った入り。limits は回数の上限(one_line・one_direction)。数える時だけ外す。drop は決まりを外して、switches は切ってある決まり(SWITCHES)を入れて数える時だけ使う。
        target: 利確の線の読み(targets.py)。both: 抜けと戻りを別々に残す。shape_ret: 旗などの戻りも数える(指定しなければ both と同じ)。
        k53: 旗・三角・くさびの損切りを、反対側の線から ATR×0.5 以上外にする(資料。docs/doctrine_v7.md のトレンドラインベース)。
        k28: 戻ってから入る形も、抜けた次の足が続いた物だけにする。False で前の作り。"""
        d = self.rows if (both if shape_ret is None else shape_ret) else self.rows[self.rows.kind != "T"]
        back = d.kind.isin(Rc.RETURNS)
        moved = next_bar(self.book, d[~back].reset_index(drop=True))
        returns = d[back]
        if k28 and len(returns):
            returns = returns[[continues(self.book, r) for r in returns.itertuples()]]
        d = pd.concat([returns, moved], ignore_index=True)
        d = d.astype({k: int for k in ("i", "brk_i", "end_i", "low_i", "wave_end_h4")})
        d = higher_zone(d)
        if k53 or "K53_線の外" in switches:
            d = line_stop(self.book, d)
        d = d[[not dead(self.book, r) for r in d.itertuples()]]
        found = [G.find(self.book, r, target) for r in d.itertuples()]
        d = d.assign(g1=[g[0] for g in found], g_tf=[g[1] for g in found], g_bar=[g[2] for g in found], g_name=G.NAMES[target])
        if "K44_指標を根拠に数えない" in switches:
            indicators = False
        record = (lambda r: Rc.all_four(self.record(r))) if "K23_線の4つの答えを全部必要" in switches else self.record
        todo = [f for k, f in RULES.items() if k not in drop] + ([sell_h4] if sell4h else [])
        for rule in todo:
            if len(d):
                d = d[np.array([rule(r, record(r), indicators) for r in d.itertuples()], bool)]
        for k in switches:
            if len(d) and k in SWITCHES:
                d = d[np.array([SWITCHES[k](self.book, r, record(r)) for r in d.itertuples()], bool)]
        # 1つの押しに型ごと1回(C01)。同じ足で重なる時は、抜け同士・戻り同士だけ1つにする(C02)。抜けと戻りは別々の記録(所有者 M162)
        d = d.assign(o=d.kind.map(ORD)).sort_values(["i", "side", "o"]).drop_duplicates(["side", "end_i", "kind"])
        d = d.assign(back=d.kind.isin(Rc.RETURNS)).drop_duplicates(["i", "side"] + (["back"] if both else []))
        d = d.drop(columns=["o", "back"]).assign(stop=lambda z: z.stop3)
        near = [Rc.near_levels(self.book, r) for r in d.itertuples()]
        d = d.assign(near_high=[a for a, _ in near], near_low=[b for _, b in near])
        d = rr_filter(d)
        if "neckline" in limits:
            d = one_line(d)
        for name, reading in (("direction", "day"), ("direction_wave", "wave"), ("direction_held", "held")):
            if name in limits:
                d = self.one_direction(d, reading)
        d["stop_pips"] = ((d.entry - d.stop).abs() * 100).round(1)
        d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
        d["fig_wave_end"] = [G.find(self.book, r, "figwave")[0] for r in d.itertuples()]   # Q7 の絵の波の高値(記録だけ)
        # 深さは2つとも記録する(外さない): 一番深い押し(retrace)と、入る値段の戻り幅。M168: 最後の上げだけの深さも別に記録
        d["entry_retrace"] = ((d.wave_end - d.entry) / (d.wave_end - d.wave_start)).round(4)
        d["retrace_lastleg"] = [last_leg(self.book, r) for r in d.itertuples()]
        d["pattern_retrace"] = [pattern_retrace(r) for r in d.itertuples()]
        flips = [record(r)["flips"] for r in d.itertuples()]          # 使った転換の線の位置(波の戻り幅で。記録だけ)
        s = [1 if x == "long" else -1 for x in d.side]
        d["flip_retrace"] = [";".join(f"{(k * r.wave_end - (z['lo'] + z['hi']) / 2) / (k * (r.wave_end - r.wave_start)):.3f}" for z in f)
                             for r, k, f in zip(d.itertuples(), s, flips)]
        return d


def last_leg(book, r):
    """波の端の前の、最後の確定した4時間足の谷(天井)から端までを1本の波とした時の、一番深い押しの割合(記録だけ)。"""
    s = 1 if r.side == "long" else -1
    h4 = book.side[s]["H4"]
    a, b = int(r.wave_start_h4), min(int(r.wave_end_h4), book.closed("H4", np.datetime64(pd.Timestamp(r.time))))
    low = pivot_flags(h4.h.values[a:b], h4.l.values[a:b], book.P.k_h4)[1]
    found = np.nonzero(low)[0]
    foot = h4.l.values[a + found[-1]] if len(found) else s * r.wave_start
    end, start = s * r.wave_end, s * r.wave_start
    deepest = end - r.retrace * (end - start)
    return round(float((end - deepest) / (end - foot)), 4)


def scenes(d):
    return d.sort_values(["i", "side"]).drop_duplicates(["side", "end_i"])


def load(end=None, entry=None, fix=None):
    P, bars, _, rows = F.load(end, entry, fix)
    return Judge(P, bars, rows)
