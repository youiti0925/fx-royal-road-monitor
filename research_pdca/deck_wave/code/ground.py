"""資料の必須の決まりのうち所有者の答えが要らない物を、判断の足の「記録の列」にする。
入る・入らないは変えない(元の一覧はそのまま)。勝ち負けも、判断の足より後も計算しない。
どの値も、判断の時までに閉じた足(と判断の足まで)だけで作る。指標は入る理由にしない(CORE K44)。
決め方が資料に無い物は ai_assumption(assumptions.py)。
斜めの線は、所有者が受け取った作り src/fx_monitor/live/structure_detector.py:detect_extreme_anchored_trendline を
呼んだ側の数字(entry_validator.py・research/owner_line.py・7ac46e7・d3c9783)でそのまま呼ぶ。条件は足さない。
列 slant_* は前の作り(big_wave の一番急な1本。M042〜M048 が入っていない)で、比べるためだけに残す。
レジサポ転換の線は big_wave/code/lines.py。"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parents[1] / "big_wave/code"))
sys.path.append(str(HERE.parents[2] / "src"))
import numpy as np
import pandas as pd

import data as D
import filters as F
import lines as BL          # big_wave: 所有者の決まりの斜めの線(K17・K18・K20)、レジサポ転換(K36)
import scan as S
from fx_monitor.live.atr import atr as live_atr
from fx_monitor.live.candle import Candle
from fx_monitor.live.pivots_v2 import detect_multi_scale_pivots     # 山谷 micro2・swing5・major10
from fx_monitor.live.structure_detector import detect_extreme_anchored_trendline

# 所有者が受け取った線の数字(M039 → M042 → M047 → M048)。呼んだ側と同じ
OWNER_LINE = dict(min_duration_bars=20, min_additional_touches=1.5, direction_aware=True, swing_weight=1.0,
                  micro_weight=0.7)
TOP_K = 3                   # 片側3本まで(M047。7ac46e7)
TOL_MULT = 0.6              # M048。d3c9783
ALONE = dict(OWNER_LINE, min_additional_touches=2.0, micro_weight=1.0, direction_aware=False)  # K20: M039 だけ(端を除いて2回)
PERIODS = (60, 120, 250)    # 期間は所有者が言っていない。60は呼んだ側、250は前の作り
USE = 60                    # 8項目・質問・5軸の「支える線」に使う読み(決定ではない)
CHAIN = ("M1", "M5", "M15", "H1", "H4", "D", "W")

# 数字は assumptions.py に根拠を書く
KD = S.P["kd"]              # 上の足の山谷 左右の本数(所有者 M166)
WAVE = S.P["wave"]          # フィボの波の始まりを探す本数
FIB_LO, FIB_HI = 0.5, 0.618  # CORE K31
WALL_ATR = 3.0              # CORE K10
ROUNDS = dict(line=None, r1=1.0, r10=10.0)   # キリ番の幅(円)。資料に無い
FLIP_SAME = BL.SAME         # 転換の線と押しの底の重なりの幅 ATR倍(K37 所有者は未決)
RET_LO, RET_HI = 0.3, 1.0   # CORE K43
AGAINST_WICK = 1.0          # 逆のひげが実体の何倍より長いと反対とするか
EIGHT = ("上位足方向", "ダウ構造", "サポレジ", "チャートパターン", "ローソク足反応", "インジケーター", "ファンダメンタルズ", "リスク位置")
SIX = ("q1_trend", "q2_line", "q3_agree", "q4_indicator", "q5_action", "q6_stop")
FIVE = ("five_dow", "five_line", "five_ma", "five_osc", "five_action")
UP = {1: "上", -1: "下", 0: "不明"}


def label(b, ph, pl, n):  # CORE K13
    """閉じた n 本で確定した山2つ・谷2つから (山の印, 谷の印, 形)。形は 1=上昇(HH+HL) -1=下降(LH+LL) 0=レンジ None=不明。"""
    hs = ph[:np.searchsorted(ph, n - 1 - KD, side="right")]
    ls = pl[:np.searchsorted(pl, n - 1 - KD, side="right")]
    if len(hs) < 2 or len(ls) < 2:
        return "", "", None
    a = "HH" if b.h[hs[-1]] > b.h[hs[-2]] else "LH"
    z = "HL" if b.l[ls[-1]] > b.l[ls[-2]] else "LL"
    return a, z, 1 if (a, z) == ("HH", "HL") else -1 if (a, z) == ("LH", "LL") else 0


class Ground:
    def __init__(self, mk):
        self.mk = mk
        self._piv, self._slant, self._flip, self._ind, self._owner, self._candle = {}, {}, {}, {}, {}, {}

    # ------------------------------------------------------------ 足
    def closed(self, tf, T):
        return int(np.searchsorted(self.mk.bars(tf).end, T, side="right"))

    def piv(self, tf, k=KD):
        if (tf, k) not in self._piv:
            b = self.mk.bars(tf)
            self._piv[tf, k] = D.pivots(b.h, b.l, k)
        return self._piv[tf, k]

    def frame(self, s, tf, n):
        """閉じた n 本のうち、線を見る分だけ(買いの向き)。"""
        b = D.mirror(self.mk.bars(tf), s)
        a = max(0, n - BL.PERIOD - BL.K)
        return pd.DataFrame(dict(o=b.o[a:n], h=b.h[a:n], l=b.l[a:n], c=b.c[a:n], atr=b.a[a:n])), a

    def slant(self, s, tf, n):  # 前の作り(比べるためだけ。M042〜M048 が入っていない)
        key = (s, tf, n)
        if key not in self._slant:
            d, a = self.frame(s, tf, n)
            if len(d) < BL.APART + 2 * BL.K or not np.isfinite(d.atr.values[-1]):
                self._slant[key] = None
            else:
                out = BL.slanted(d)     # 条件は足さない(所有者の決まりと、一番急な1本だけ)
                self._slant[key] = dict(out, first=a, n=len(d))
        return self._slant[key]

    def candles(self, tf, a, n):
        b, c = self.mk.bars(tf), self._candle.setdefault(tf, {})
        for i in range(a, n):
            if i not in c:
                c[i] = Candle(t=datetime.fromtimestamp(int(b.t[i].astype("datetime64[s]").astype(int)), timezone.utc),
                              o=float(b.o[i]), h=float(b.h[i]), l=float(b.l[i]), c=float(b.c[i]))
        return [c[i] for i in range(a, n)]

    def owner_lines(self, tf, n, period):  # CORE K17
        """閉じた足 n-period..n-1 だけで引く。kind ごとに top(受け取った作りの3本まで)、all(本数を切らない)、
        alone(M039 だけ)。線の値・割れは元の向きの値段。"""
        key = (tf, n, period)
        if key not in self._owner:
            a, pip = max(0, n - period), D.pip_size(self.mk.pair)
            window = self.candles(tf, a, n)
            atr_w = live_atr(window, period=14) if window else 0.0
            out = dict(first=a, n=n, LOW=dict(top=[], all=[], alone=[]), HIGH=dict(top=[], all=[], alone=[]))
            if atr_w > 0:
                pivots = [dict(index=p.index, price=p.price, kind=p.kind, scale=p.scale)
                          for p in detect_multi_scale_pivots(window, atr_m5=atr_w)]
                tol = max(0.5, atr_w / pip * TOL_MULT)
                b = self.mk.bars(tf)
                o, h, l, c = (x[a:n] for x in (b.o, b.h, b.l, b.c))
                for kind, sgn in (("LOW", 1), ("HIGH", -1)):
                    call = lambda kw, k: detect_extreme_anchored_trendline(
                        pivots, kind=kind, tolerance_pip=tol, pip_size=pip, top_k=k, **kw)
                    every = call(OWNER_LINE, 10 ** 6)
                    out[kind]["all"] = [(t.start_index, t.end_index) for t in every]
                    out[kind]["alone"] = [(t.start_index, t.end_index) for t in call(ALONE, 10 ** 6)]
                    edge = l.min() if kind == "LOW" else h.max()
                    for t in every[:TOP_K]:
                        x = np.arange(len(c))
                        y = t.intercept_price + t.slope_pip_per_bar * pip * x
                        after = x > t.start_index
                        through = (sgn * (c - y) < 0) & after
                        out[kind]["top"].append(dict(
                            a=a + t.start_index, b=a + t.end_index, now=float(y[-1]), slope=float(t.slope_pip_per_bar * pip),
                            touches=[a + i for i, _ in t.touches], broken=bool(through.any()),
                            before2=bool(through[x < t.end_index].any()),
                            body=bool(((np.minimum(o, c) < y) & (y < np.maximum(o, c)) & after).any()),
                            anchor_not_edge=bool(edge not in (t.start_price, t.end_price))))
            self._owner[key] = out
        return self._owner[key]

    def owner_columns(self, s, tag, tf, n, entry_price):  # CORE K20
        """1つの足の線の列。entry_price は元の向きの値段。割れた線を残す読み(keep)と外す読み(drop)の両方。"""
        out = {}
        mine, other = ("LOW", "HIGH") if s > 0 else ("HIGH", "LOW")
        for p in PERIODS:
            x = self.owner_lines(tf, n, p)
            ok = lambda v: s * (entry_price - v["now"]) >= 0            # 線が入る値段の支える側にある
            broke = lambda v: v["broken"] or not ok(v)
            sup, res = x[mine]["top"], x[other]["top"]
            k = f"ln{p}_{tag}"
            out.update({f"{k}_n": len(sup), f"{k}_broken": sum(map(broke, sup)), f"{k}_beyond": sum(not ok(v) for v in sup), f"{k}_before2": sum(v["before2"] for v in sup),
                        f"{k}_body": sum(v["body"] for v in sup), f"{k}_not_edge": sum(v["anchor_not_edge"] for v in sup),
                        f"{k}_sup_keep": int(any(map(ok, sup))), f"{k}_sup_drop": int(any(not broke(v) for v in sup))})
            for tail, keep in (("keep", lambda v: True), ("drop", lambda v: not v["broken"])):
                lo, hi = [v for v in x["LOW"]["top"] if keep(v)], [v for v in x["HIGH"]["top"] if keep(v)]
                out[f"{k}_conv_{tail}"] = int(any(u["slope"] > d["slope"] and u["now"] < entry_price < d["now"]
                                                  for u in lo for d in hi))
            alone = {(kd, ab) for kd in ("LOW", "HIGH") for ab in x[kd]["alone"]}
            every = {(kd, ab) for kd in ("LOW", "HIGH") for ab in x[kd]["all"]}
            top = {(kd, (v["a"] - x["first"], v["b"] - x["first"])) for kd in ("LOW", "HIGH") for v in x[kd]["top"]}
            out.update({f"{k}_alone": len(alone), f"{k}_final": len(top), f"{k}_lost_filter": len(alone - every),
                        f"{k}_lost_top3": len((alone & every) - top)})
        return out

    def flips(self, s, tf, n):  # CORE K36
        key = (s, tf, n)
        if key not in self._flip:
            d, a = self.frame(s, tf, n)
            self._flip[key] = (BL.flip_lines(d) if np.isfinite(d.atr.values[-1]) else [], a) if len(d) else ([], 0)
        return self._flip[key]

    def indicators(self, tf):
        """25EMA の向き(5本前と比べる)と MACD(12,26,9)。設定は資料に無い(K46)。記録だけ。"""
        if tf not in self._ind:
            c = self.mk.bars(tf).c
            e25, macd = S.ema(c, 25), S.ema(c, 12) - S.ema(c, 26)
            self._ind[tf] = (e25, macd, macd - S.ema(macd, 9))
        return self._ind[tf]

    # ------------------------------------------------------------ 列
    def walls(self, s, T, entry):  # CORE K10
        """入る値段の先にある、日足・週足の確定した山(売りは谷)で終値がまだ越えていない線。一番近い値段(買いの向き)。"""
        found = []
        for tf in ("D", "W"):
            n = self.closed(tf, T)
            if not n:
                continue
            b = D.mirror(self.mk.bars(tf), s)
            ph, pl = self.piv(tf)
            ids = ph if s > 0 else pl      # 鏡にした後の山
            for i in ids[:np.searchsorted(ids, n - 1 - KD, side="right")]:
                p = b.h[i]
                if p > entry and not (b.c[i + 1:n] > p).any():
                    found.append((p, tf))
        return min(found) if found else (np.nan, "")

    def fib(self, s, H, L, j, own, top_i, pull, peak):  # CORE K31
        """押しの深さ(1本の波の何割戻したか)。大きい波(WAVE本の一番安い所から)と、最後の上げ(最後の確定した谷から)。
        閉じた上の足と、まだ閉じていない分は入る足の高値まで。"""
        x = int(np.searchsorted(L.t, H.end[j]))
        tail = L.l[x:top_i + 1].min() if own > j and x <= top_i else np.inf
        last = min(own, j)
        a_big = min(H.l[max(0, own - WAVE + 1):last + 1].min(), tail)
        pl = self.piv(self.htf)[1 if s > 0 else 0]
        pl = pl[(pl < own) & (pl <= j - KD)]
        a_last = min(H.l[pl[-1]:last + 1].min(), tail) if len(pl) else np.nan
        ret = lambda a0: float((peak - pull) / (peak - a0)) if a0 == a0 and peak > a0 else np.nan
        return dict(fib_big_now=ret(a_big), fib_last_now=ret(a_last), fib_start=float(s * a_big), fib_end=float(s * peak))

    def features(self, r, shape):
        """r: 一覧の1行。shape: この向き・時刻に、首を抜けた反転の型(旗・三角も。M162 Q4)があるか。"""
        mk, s = self.mk, 1 if r.side == "long" else -1
        htf, ltf = r.ladder.split(">")
        self.htf = htf
        Hb, Lb = mk.bars(htf), mk.bars(ltf)
        H, L = D.mirror(Hb, s), D.mirror(Lb, s)
        e, top_i, low_i, break_i = int(r.i), int(r.top_i), int(r.low_i), int(r.break_i)
        T = Lb.end[e]
        entry, stop, level = s * r.entry, s * r.stop, s * r.line
        a = L.a[e]
        j = self.closed(htf, T) - 1
        own = int(np.searchsorted(H.t, L.t[top_i], side="right")) - 1
        pull, peak = L.l[low_i], L.h[top_i]
        out = dict(atr_ltf=float(a), atr_htf=float(H.a[j]))

        # 向き(K07)と形(K13)
        dirs = {}
        for tf in ("W", "D", "H4", "H1", ltf):
            n = self.closed(tf, T)
            st = int(mk.state(tf, KD)[0][n - 1]) if n else 0
            hi, lo, lb = label(mk.bars(tf), *self.piv(tf), n)
            key = "ltf" if tf == ltf else tf
            dirs[key] = st * s
            out.update({f"dir_{key}_now": UP[st], f"swing_{key}": f"{hi}/{lo}" if hi else "",
                        f"struct_{key}": "不明" if lb is None else {1: "上", -1: "下", 0: "レンジ"}[lb]})
            out[f"struct_{key}_side"] = 0 if lb is None else lb * s
        n_htf = self.closed(htf, T)
        dow_htf = int(mk.state(htf, KD)[0][n_htf - 1]) * s
        _, _, lb = label(Hb, *self.piv(htf), n_htf)
        struct = 0 if lb is None else lb * s
        out.update(htf_dow_side=dow_htf, htf_struct_side=struct)

        # 斜めの線(K17・K18・K20・K21・K22)と収束(K25)
        for tag, tf in (("htf", htf), ("ltf", ltf)):
            x = self.slant(s, tf, self.closed(tf, T))
            sup = x["support"] if x else None
            res = x["resistance"] if x else None
            best = sup["final"] if sup else None
            now = BL.at(best, x["n"] - 1) if best else np.nan
            out.update({f"slant_{tag}": int(bool(best) and now <= entry),
                        f"slant_{tag}_value": float(s * now) if best else np.nan,
                        f"slant_{tag}_body": int(bool(best) and best["body"]),
                        f"slant_{tag}_rule_n": sup["by_owner_rule"] + res["by_owner_rule"] if x else 0,
                        f"slant_{tag}_kept_n": sup["kept"] + res["kept"] if x else 0})
            through = []
            if best:
                b = D.mirror(self.mk.bars(tf), s)
                i0 = x["first"] + best["a"]
                n_tf = x["first"] + x["n"]
                through = [i for i in range(i0 + 1, n_tf) if b.c[i] < BL.at(best, i - x["first"])]
            out.update({f"slant_{tag}_broken": int(bool(best) and (bool(through) or now > entry)),
                        f"slant_{tag}_before2": int(any(i < x["first"] + best["b"] for i in through)) if best else 0})
            out.update(self.owner_columns(s, tag, tf, self.closed(tf, T), float(r.entry)))
            up, dn = (res["final"] if res else None), best
            out[f"converging_{tag}"] = int(bool(up and dn) and dn["slope"] > up["slope"]
                                           and BL.at(dn, x["n"] - 1) < entry < BL.at(up, x["n"] - 1))

        # レジサポ転換の線(軸C)
        zones, _ = self.flips(s, htf, n_htf)
        hit = lambda w: [z for z in zones if z["lo"] - w <= pull <= z["hi"] + w]
        wide, narrow = hit(FLIP_SAME * H.a[j]), hit(FLIP_SAME * a)
        if wide:
            z = min(wide, key=lambda z: abs((z["lo"] + z["hi"]) / 2 - pull))
            out.update(flip_lo=float(min(s * z["lo"], s * z["hi"])), flip_hi=float(max(s * z["lo"], s * z["hi"])))
        out.update(axis_c=int(bool(wide)), axis_c_narrow=int(bool(narrow)))

        # フィボ(軸A)と3軸(K29・K30)
        out.update(self.fib(s, H, L, j, own, top_i, pull, peak))
        fb = out["fib_big_now"]
        out.update(axis_a=int(FIB_LO <= fb <= FIB_HI), axis_a_reached=int(fb >= FIB_LO),
                   axis_a_last=int(FIB_LO <= out["fib_last_now"] <= FIB_HI), axis_b=int(bool(shape)))
        out["axes"] = out["axis_a"] + out["axis_b"] + out["axis_c"]

        # 手前の壁(K10)
        wp, wtf = self.walls(s, T, entry)
        nD = self.closed("D", T)
        atr_d = mk.bars("D").a[nD - 1] if nD else np.nan
        out.update(atr_d=float(atr_d), wall_line=float(s * wp) if wp == wp else np.nan, wall_line_tf=wtf)
        for tag, step in ROUNDS.items():
            p = wp
            if step:
                nxt = (np.floor(entry / step) + 1) * step      # 売りは鏡なので同じ式で手前のキリ番になる
                p = np.fmin(p, nxt)
            dist = p - entry
            out[f"wall_{tag}_atrD"] = int(bool(dist <= WALL_ATR * atr_d))
            out[f"wall_{tag}_atrE"] = int(bool(dist <= WALL_ATR * a))
            out[f"wall_{tag}_dist_atrD"] = float(dist / atr_d)
            out[f"wall_{tag}_dist_atrE"] = float(dist / a)

        # ローソク足・指標
        candle = F.candle(L, e)
        pin = any(F.candle(L, u) == "ピンバー" and L.l[u] <= pull + 0.5 * a for u in range(max(low_i - 1, 1), e + 1))
        body = L.c[e] - L.o[e]
        against_wick = bool(L.h[e] - max(L.o[e], L.c[e]) > AGAINST_WICK * abs(body))
        e25, macd, hist = self.indicators(ltf)
        ma = int(np.sign(e25[e] - e25[max(e - 5, 0)])) * s
        zero, chg = int(np.sign(macd[e])) * s, int(np.sign(hist[e] - hist[e - 1])) * s
        osc = zero if zero == chg else 0
        action = bool(candle or pin)
        out.update(candle_now=candle, pin_near_low=int(pin), against_wick=int(against_wick), ind_ma=ma, ind_osc=osc)

        # 8項目(K47)。賛成 +1 / 反対 -1 / 不明 0
        higher = [dirs[t] for t in ("W", "D", "H4", "H1")]
        items = {"上位足方向": -1 if -1 in higher else (1 if 1 in higher else 0),
                 "ダウ構造": struct,
                 "チャートパターン": 1 if shape else 0,
                 "ローソク足反応": 1 if action else (-1 if against_wick else 0),
                 "インジケーター": int(np.sign(ma + osc)),
                 "ファンダメンタルズ": 0,                               # 集めていない。推測しない
                 "リスク位置": 1 if r.rr_top >= 2 else -1}
        if dirs["W"] == 0 and items["上位足方向"] == 1:
            items["上位足方向"] = 0                                   # 週足が不明なら賛成にしない
        line_ok = bool(wide or out[f"ln{USE}_htf_sup_keep"] or out[f"ln{USE}_ltf_sup_keep"])
        for tag, col in (("", "wall_r1_atrE"), ("_D", "wall_r1_atrD")):   # ATR を入る足で読むか、日足で読むか
            items["サポレジ"] = -1 if out[col] else (1 if line_ok else 0)
            v = [items[k] for k in EIGHT]
            out.update({f"e{tag}_agree": sum(x == 1 for x in v), f"e{tag}_disagree": sum(x == -1 for x in v),
                        f"e{tag}_unknown": sum(x == 0 for x in v)})
            ni = [items[k] for k in EIGHT if k != "インジケーター"]
            out.update({f"e{tag}_agree_noind": sum(x == 1 for x in ni), f"e{tag}_disagree_noind": sum(x == -1 for x in ni)})
            out.update({f"item{tag}_{k}": items[k] for k in (EIGHT if not tag else ("サポレジ",))})

        # 6つの質問(K50)。4番は記録だけ
        q = dict(q1_trend=int(dow_htf != 0), q2_line=int(line_ok), q3_agree=int(dow_htf == 1 and dirs["ltf"] == 1),
                 q4_indicator=int(ma == 1), q5_action=int(action or bool(wide)), q6_stop=int(entry > stop))
        out.update(q, q1_trend_struct=int(struct != 0),
                   six_block=int(not all(q[k] for k in SIX if k != "q4_indicator")))

        # 5軸(K49)。3軸とは混ぜない
        five = dict(five_dow=int(dow_htf == 1), five_line=int(line_ok), five_ma=int(ma == 1), five_osc=int(osc == 1),
                    five_action=int(action))
        out.update(five, five=sum(five.values()), five_noind=five["five_dow"] + five["five_line"] + five["five_action"])

        # 直した8項目の材料(上の足の向きの読み4つ、支える線の読み6つ)
        d2 = dict(dirs)
        for tf in ("M5", "M15", "H1", "H4", "D", "W"):
            if tf not in d2:
                m = self.closed(tf, T)
                d2[tf] = int(mk.state(tf, KD)[0][m - 1]) * s if m else 0
        d2[ltf] = dirs["ltf"]
        for tag, base in (("up_entry", ltf), ("up_pair", htf)):
            tf = CHAIN[CHAIN.index(base) + 1]
            out[f"hi_{tag}"] = 0 if tf == htf else d2[tf]           # 組の上の足は入る条件そのもの。数え直さない
        out["hi_D"] = d2["D"]
        out["hi_WD"] = -1 if -1 in (d2["W"], d2["D"]) else int(d2["W"] == 1 and d2["D"] == 1)
        for p in PERIODS:
            for tail in ("keep", "drop"):
                out[f"line_{p}_{tail}"] = int(bool(wide) or out[f"ln{p}_htf_sup_{tail}"] or out[f"ln{p}_ltf_sup_{tail}"])

        # 抜けか戻りか(K43)。深さの読み方は2つ
        out["entry_strategy_now"] = "breakout" if r.etype == "break" else "retest"
        if r.etype != "break" and e > break_i:
            far = break_i + int(np.argmax(L.h[break_i:e + 1]))
            back = L.l[far:e + 1].min()
            out["ret_from_high_atr"] = float((L.h[far] - back) / a)
            out["ret_past_neck_atr"] = float(abs(L.l[break_i + 1:e + 1].min() - level) / a)
        return out

    def table(self, rows, shapes):
        """rows: 一覧。shapes: (向き, 時刻) の集まり(型がある入り)。"""
        out = [self.features(r, (r.side, r.time) in shapes) for r in rows.itertuples()]
        return pd.concat([rows.reset_index(drop=True), pd.DataFrame(out)], axis=1)
