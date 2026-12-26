"""round33: 決まりと選び方。round31 の versions31.py を元に、資料の言葉どおりに直した決まりを足した。成績は計算しない。"""
import lib33 as B
from lib33 import F, np, pd
import build33 as Bd
import record as Rc
import switches as Sw
import lines as L
from common import dow_states, pivot_flags

Rc.ROUND_STEP = 10.0                       # K10 の読み(AIの仮定): 区切りは10円ごと
ORD = {"A": 0, "B": 1, "S": 2}
MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
# round31 の必須(再現用)
OLD = ("K03", "K05", "K06", "K09", "K10", "K25", "K27", "K28", "K30", "K40", "K49", "K50")
# round33 の主の版
NEW = ("K03", "K05", "K06", "K09", "K10", "K25", "K27", "K28", "K30", "K40", "K50",
       "K27_H4", "K23", "K48", "K50_Q3", "K49N")
MAIN = dict(rules=NEW, rows=("free", "s_end"), target="wave", zone=B.ZONE_WIDE, sell4h=False)
BASE = dict(rules=OLD, rows=("old", "s_old"), target="wave", zone=B.ZONE_WIDE, sell4h=False)


def load_book():
    P, bars = B.load()
    Bd.switch()
    return Rc.Book(P, bars)


class Ctx:
    def __init__(self, book, rows=None):
        self.book, self.cache, self.rows = book, {}, rows or {}
        self.m15dir = {s: dow_states(book.side[s]["M15"], Rc.D.K_OTHER)[0] for s in (1, -1)}

    def get(self, name):
        if name not in self.rows:
            self.rows[name] = pd.read_pickle(Bd.CAND / f"{name}.pkl")
        return self.rows[name]

    def dead(self, r):
        """損切りを取る足より後、判断の足までに、損切りの値段に触れたか(K53)。"""
        m15 = self.book.bars["M15"]
        sb = int(r.right_i) if r.form == "hs" else int(r.low_i if r.kind == "S" else r.anchor_i)
        i = int(r.i)
        if sb >= i:
            return False
        if r.side == "long":
            return bool(m15.l.values[sb + 1:i + 1].min() <= r.stop3 + 1e-9)
        return bool(m15.h.values[sb + 1:i + 1].max() >= r.stop3 - 1e-9)

    def x(self, r):
        key = (r.kind, r.side, r.i, r.end_i, r.brk_i, r.entry, r.stop3, r.neck, r.wave_end, r.wave_start, F.ZONES["Z3"])
        if key in self.cache:
            return self.cache[key]
        book, sign = self.book, 1 if r.side == "long" else -1
        T = np.datetime64(pd.Timestamp(r.time))
        x = Rc.one(book, r)
        fall = False
        for tf, n in (("H4", 6), ("D", 3)):                        # K06 の読み: 大きい足の急落
            v = book.view(sign, tf, T).iloc[-(n + 1):]
            rng = (v.h.values[1:] - v.l.values[1:]) >= Rc.CRISIS * v.atr.values[:-1]
            fall |= bool((rng & (v.c.values[1:] < v.o.values[1:])).any())
        conv = x["converging"]
        for tf in ("H1", "M15"):                                   # K25 の読み: 1時間足・15分足でも見る
            v = book.view(sign, tf, T).iloc[-300:].reset_index(drop=True)
            conv |= Rc.inside_converging(v, L.slanted(v), sign * r.entry)
        strong = any(h["strong"] for h in x["horizontal"].values())
        drawable = bool(x["lines"]["support"]["final"] is not None or x["flips"] or strong)
        # K23: 水平の線は4つのふるいを全部通った物だけを根拠にする
        h4 = book.view(sign, "H4", T)
        dn = book.closed("D", T)
        daily = [sign * p for _, _, p in book.states["D"][1][dn - 1]] if dn else []
        ok4 = lambda f: f["higher"] and f["strong"] and f["round"] and not f["worn"]
        flips_ok = [z for z in x["flips"] if ok4(L.four_filters(h4, daily, (z["lo"] + z["hi"]) / 2))]
        slanted = x["lines"]["support"]["final"]
        below = slanted is not None and L.at(slanted, len(h4) - 1) <= sign * r.entry
        stop_ok = ok4(x["horizontal"]["損切り"])
        k23 = dict(axis_c=bool(flips_ok), line_below=bool(below or flips_ok or stop_ok),
                   drawable=bool(slanted is not None or flips_ok or any(ok4(h) for h in x["horizontal"].values())),
                   flips=len(x["flips"]), flips_ok=len(flips_ok))
        brk = int(r.brk_i)
        i = int(r.i)
        first = int(r.s if r.kind == "S" else r.test1_i)
        m15 = book.view(sign, "M15", T)
        rng = (m15.h.values - m15.l.values)[first:brk]
        half = len(rng) // 2
        x.update(big_fall=fall, conv_all=conv, drawable=drawable, k23=k23,
                 m15_favour=1 if self.m15dir[sign][i] == "up" else (-1 if self.m15dir[sign][i] == "down" else 0),
                 contraction=bool(half and rng[half:].mean() < rng[:half].mean()))     # AIの仮定。記録だけ
        self.cache[key] = x
        return x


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
    s = int(np.searchsorted(book.bars["M15"].t.values, h4.end.values[j]))
    part = book.bars["M15"].iloc[s:int(r.i) + 1]
    tail_h = part.h.max() if len(part) else -np.inf
    tail_l = part.l.min() if len(part) else np.inf
    up = [h[i] for i in piv_hi if h[i] > r.entry and h[i] >= tail_h and not (h[i + 1:] > h[i]).any()]
    dn = [l[i] for i in piv_lo if l[i] < r.entry and l[i] <= tail_l and not (l[i + 1:] < l[i]).any()]
    return (round(float(min(up)), 3) if up else None), (round(float(max(dn)), 3) if dn else None)


def passes(rule, r, x):
    candle = x["eight"]["ローソク足"] == 1
    k23 = x["k23"]
    if rule == "K03":
        return not (x["calendar"]["covered"] and x["calendar"]["near"])
    if rule == "K05":
        return not x["band"]
    if rule == "K06":
        return not (x["crisis"] or x["big_fall"])
    if rule == "K09":
        return x["in_zone"]
    if rule == "K10":
        return x["wall_dist"] > Rc.WALL
    if rule == "K25":
        return not x["conv_all"]
    if rule == "K27":                                                  # round31 の形: ため(安値切り上げ)だけ
        return r.kind == "B" or x["buildup"]
    if rule == "K27_H4":                                               # 抜けの3つのしるしの2番: 上の足と同じ向き
        return r.kind == "B" or x["favour"]["H4"] == 1
    if rule == "K27_SHRINK":                                           # 別の読み: 値動きが小さくなっている(AIの仮定)
        return r.kind == "B" or x["contraction"]
    if rule in ("K30", "K30_23"):
        c = k23["axis_c"] if rule == "K30_23" else x["axis_c"]
        return int(r.retrace >= Rc.ZONE_AXIS[0]) + 1 + int(c) >= Sw.AXES_MIN
    if rule == "K40":
        return x["reversal"] is not None
    if rule == "K49":                                                  # round31 の形(指標も数える)
        return int(x["eight"]["ダウ"] == 1) + int(x["line_below"]) + int(x["ind"]["ma"] == 1) + int(x["ind"]["osc"] == 1) + int(candle) >= 3
    if rule in ("K49N", "K49N_23"):                                    # 指標の票では通れない: 指標でない3つが全部
        line = k23["line_below"] if rule == "K49N_23" else x["line_below"]
        return int(x["eight"]["ダウ"] == 1) + int(line) + int(candle) >= 3
    if rule == "K49_2":                                                # 別の読み: 指標でない物が2つ以上 + 合わせて3つ以上
        base = int(x["eight"]["ダウ"] == 1) + int(x["line_below"]) + int(candle)
        return base >= 2 and base + int(x["ind"]["ma"] == 1) + int(x["ind"]["osc"] == 1) >= 3
    if rule in ("K50", "K50_23"):
        d = k23["drawable"] if rule == "K50_23" else x["drawable"]
        return x["dirs"]["H4"] in ("up", "down") and d and candle
    if rule == "K50_Q3":                                               # 上の足(4時間足)と下の足(15分足)がどちらも入る向き
        return x["favour"]["H4"] == 1 and x["m15_favour"] == 1
    if rule == "K50_Q3H1":                                             # 別の読み: 下の足を1時間足にする
        return x["favour"]["H4"] == 1 and x["favour"]["H1"] == 1
    if rule in ("K48", "K48N", "K48_NOIND"):
        e = dict(x["eight"])
        if rule == "K48":                                              # 支えと抑えは K23 を通った線で
            e["支えと抑え"] = -1 if x["wall_dist"] <= Rc.WALL else (1 if k23["axis_c"] else 0)
        if rule == "K48_NOIND":
            e.pop("指標")
        return -1 not in e.values()
    if rule == "SELL4H":
        return r.side == "long" or x["favour"]["H4"] == 1
    raise KeyError(rule)


def resolve(rules):
    """K23 が入っている時は、水平の線を使う決まりを、ふるいを通った線の版に差し替える。"""
    rules = list(rules)
    if "K23" in rules:
        rules.remove("K23")
        swap = {"K30": "K30_23", "K50": "K50_23", "K49N": "K49N_23"}
        rules = [swap.get(k, k) for k in rules]
    return [k for k in rules if k != "K28"]


def choose(ctx, cfg):
    F.ZONES["Z3"] = cfg["zone"]
    d = pd.concat([ctx.get(n) for n in cfg["rows"]], ignore_index=True)
    rules = cfg["rules"]
    if "K28" in rules:                                                 # 次の足の確かめは抜けてすぐ(と形の抜け)だけ
        brk = d[d.kind != "B"].reset_index(drop=True)
        moved = Sw.next_bar(ctx.book, brk)
        d = pd.concat([d[d.kind == "B"], moved], ignore_index=True)
        d = d.astype({k: int for k in ("i", "brk_i", "end_i", "low_i")})
    lo, hi = cfg["zone"]
    d = d[~d.daily_bad.astype(bool) & (d.retrace >= lo) & (d.retrace <= hi) & ~d.same_bar.astype(bool)]
    if len(d):
        d = d[[not ctx.dead(r) for r in d.itertuples()]]
    todo = resolve(rules) + (["SELL4H"] if cfg["sell4h"] else [])
    for rule in todo:
        if len(d):
            d = d[np.array([passes(rule, r, ctx.x(r)) for r in d.itertuples()], bool)]
    d = d.assign(o=d.kind.map(ORD)).sort_values(["i", "side", "o"]).drop_duplicates(["side", "end_i", "kind"])
    d = d.drop_duplicates(["i", "side"]).drop(columns="o").assign(stop=lambda z: z.stop3)
    near = [near_levels(ctx.book, r) for r in d.itertuples()]
    d = d.assign(near_high=[a for a, _ in near], near_low=[b for _, b in near])
    if cfg["target"] == "near" and len(d):                             # 利確 = 手前の4時間足の山(谷)。無ければ波の端
        pick = np.where(d.side == "long", d.near_high.astype(float), d.near_low.astype(float))
        d = d.assign(g1=np.where(np.isfinite(pick), pick, d.g1))
    d["rr"] = ((d.g1 - d.entry) / (d.entry - d.stop)).round(3)
    d = d[d.rr >= F.V.num("X02", r"([\d.]+) 倍")].sort_values(["i", "side"]).reset_index(drop=True)
    d["stop_pips"] = ((d.entry - d.stop).abs() * 100).round(1)
    d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
    return d


def scenes(d):
    return d.sort_values(["i", "side"]).drop_duplicates(["side", "end_i"])


def count(d):
    return f"{len(scenes(d))} / {len(d)}"


def keys(d):
    """入りの見分け: 向きと時刻。"""
    return set(zip(d.side, d.time.astype(str)))
