"""round5 の写し(足の組を切り替える版。元は triple2/code/common.py)。
場所の名前 M5=入る足、H4=波と向きの足、D=そろえる上の足、W=もう1つ上、H1=記録だけ。中身の時間足は LADDERS で決める。

triple2 共通: 仮の値の読み込み、足のまとめ、ATR、山と谷、ダウ。

どの関数も、足 i の値は足 i までのデータだけで決まる(後は読まない)。
成績(勝ち負け・その後の値動き)は計算しない。
"""
import csv
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
STUDY = REPO / "research_pdca/triple2"    # ASSUMPTIONS.csv は元の物を読むだけ
DATA = REPO / "data/ohlc/fxcm_m1"
# 出力は下書きのフォルダへ(triple2/ に置くと門が「結果のファイル」と見る)
OUT = REPO / "research_pdca/triple2_draft/round5"
CACHE = Path(os.environ.get("TRIPLE2_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/round5_cache"))
TFS = ("M5", "H1", "H4", "D", "W")


class Params:
    """数字は ASSUMPTIONS.csv の value から読む。コードに直接書かない。"""

    def __init__(self, ladder="H4_M5"):
        self.ladder = ladder
        self.entry_min = MINUTES[LADDERS[ladder]["M5"]]
        with open(STUDY / "ASSUMPTIONS.csv", encoding="utf-8-sig") as f:
            self.rows = {r["item"].split()[0]: r for r in csv.DictReader(f)}
        g = self._get
        self.start, self.end = re.findall(r"\d{4}-\d\d-\d\d", self.rows["D05"]["value"])
        self.pip = g("D09", r"([\d.]+)円")
        self.atr_n = int(g("T01", r"(\d+)"))
        self.k_h4 = int(g("S01", r"左右(\d+)本"))      # 所有者 M166
        self.k_htf = int(g("S01b", r"左右(\d+)本"))    # 日足・週足・1時間足(未決)
        self.lookback = int(g("B14", r"(\d+)本"))      # 大きい波の始点を探す本数(未決)
        self.k_m5 = int(g("S02", r"左右(\d+)本"))
        self.wave_n = int(g("W02", r"山(\d+)つ"))
        self.wall_atr = g("H06", r"ATR(\d+(?:\.\d+)?)倍")
        self.round_step = g("H08", r"(\d+)円ごと")
        self.interv = g("F06", r"([\d.]+)円")
        self.crisis_atr = g("F09", r"([\d.]+)倍")
        self.crisis_min = int(g("F11", r"(\d+)分"))
        self.fib_lo, self.fib_hi = (x / 100 for x in map(float, re.findall(r"([\d.]+)%", self.rows["B06"]["value"])))
        self.fib_end = g("B09", r"([\d.]+)%") / 100
        self.dbl_atr = g("P04", r"ATRの([\d.]+)倍")
        self.tri_atr = g("P07", r"ATRの([\d.]+)倍")
        self.hs_atr = g("P12", r"ATRの([\d.]+)倍")
        self.brk_atr = g("N02", r"ATRの([\d.]+)倍")
        self.conf_atr = g("N06", r"ATRの([\d.]+)倍")
        self.bu_k = int(g("N09", r"左右(\d+)本"))
        self.bu_n = int(g("N09", r"本\)が(\d+)つ"))
        self.dep_lo, self.dep_hi = map(float, re.search(r"([\d.]+)倍から([\d.]+)倍", self.rows["E04"]["value"]).groups())
        self.retest_max = int(g("E05", r"(\d+)回目まで"))
        self.retest_wait = int(g("E09", r"(\d+)本"))
        self.pin = g("C01", r"実体の([\d.]+)倍")
        self.bigbar = g("C04", r"ATRの([\d.]+)倍")
        self.flip_n = int(g("L03", r"山が(\d+)つ"))
        self.flip_same = g("L04", r"ATRの([\d.]+)倍")
        self.flip_brk = g("L06", r"ATRの([\d.]+)倍")
        self.flip_back = int(g("L08", r"(\d+)本"))
        self.flip_breaks = int(g("L09", r"(\d+)回"))
        self.stop_atr = g("R01", r"ATRの([\d.]+)倍")
        self.rr_min = g("R08", r"([\d.]+)")
        self.n_sample = int(g("M01", r"等間隔に(\d+)枚"))
        self.n_q2 = int(g("M02", r"小さい方から(\d+)場面"))
        self.n_noflip = int(g("M02", r"別の組で(\d+)枚"))
        self.n_skip = int(g("M04", r"(\d+)枚足す"))
        self.bars_h4 = int(g("M03", r"4時間足(\d+)本"))
        self.bars_m5 = int(g("M03", r"5分足(\d+)本"))
        assert self.wave_n == 2 and self.flip_n == 2 and self.bu_n == 2, "コードは2つの場合だけ"
        # ---- 未決の値の「別の案」(sensitivity.py が1つずつ切り替える。既定は ASSUMPTIONS.csv の仮の値)
        self.gap_pips = 0.0            # V02: 帯からどこまで外でよいか
        self.end_closed_only = False   # B04 X07: 端は確定した4時間足だけ
        self.wave_body = False         # B05: 始点と端に実体を使う
        self.touch_close = False       # B08: 帯に着いたかを終値で見る
        self.dead_wick = False         # B10: 78.6%をヒゲで見る
        self.arrive_expire = False     # X09: 帯より戻ったら「着いた」を取り消す
        self.search_anywhere = False   # P03: 型を場所でしぼらない
        self.cont_loose = False        # N05: 次の足はネックの先で閉じればよい
        self.need_confirm = True       # N07
        self.wick_rule = True          # N08
        self.touch_atr = 0.0           # E03: ネックにどこまで近ければ戻ったとするか
        self.depth_from_neck = False   # E06
        self.rev_any = False           # E07: 反発の足は入る向きの色なら何でもよい
        self.other_tf_stop = False     # D04: 週足か1時間足が逆なら見送る
        self.d_opposite_ok = False     # H05
        self.d_push = False            # 日足の向きを4時間足と同じ決め方にする
        self.flip_tf = "H4"            # L02
        self.interv_block = True
        self.wall_h4atr = False        # H07
        self.wall_round = True         # H08
        self.target_mode = "near"      # R05 R06: near=損切り幅より先の手前の4時間足の山谷 / far=波の端 / nearest=条件なし
        self.stop_h4atr = False        # T04
        self.edge_second = False       # R02
        self.cost_pips = 0.0           # R09
        self.need_buildup = False      # N11
        self.same_price = False        # V03: 3つはネックと転換ラインも同じ値段
        self.keep_late = False         # X19
        self.utc_bars = False          # D07
        self.atr_simple = False        # T02
        # ---- 決まりを1つずつ外す切り替え(rules_off.py)。既定はどれも今の動きのまま
        for k in ("d_unknown_ok", "no_dead", "dead_revive", "keep_pending", "pts_before_ok", "multi_pending",
                  "no_die", "no_cont", "failed_ok_b", "conf_either", "wick_only", "pair_ok", "depth_either",
                  "depth_off", "keep_after_fail", "flip_nonext", "flip_no_arrive", "flip_mid_ok",
                  "flip_broken_ok", "flip_any_price", "keep_dups", "fib_any"):
            setattr(self, k, False)
        self.crisis_block = True       # F09
        self.wall_block = True         # H06
        self.min_count = 2             # V04

    def _get(self, item, pat):
        m = re.search(pat, self.rows[item]["value"])
        if not m:
            raise ValueError(f"{item}: 値が読めない: {self.rows[item]['value']}")
        return float(m.group(1))


# ---------------------------------------------------------------- 足
def _agg(m1, key):
    g = m1.groupby(key, sort=True)
    return pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})


def _to_utc(local_shifted):
    t = pd.DatetimeIndex(local_shifted) - pd.Timedelta(hours=7)
    return t.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


# 場所の名前 → 実際の時間足
LADDERS = {
    "H4_M5": dict(M5="M5", H1="H1", H4="H4", D="D", W="W"),      # 今の版(比べる用)
    "H1_M5": dict(M5="M5", H1="M15", H4="H1", D="H4", W="D"),
    "H1_M1": dict(M5="M1", H1="M5", H4="H1", D="H4", W="D"),
    "M15_M1": dict(M5="M1", H1="M5", H4="M15", D="H1", W="H4"),
}
FLOOR = {"M1": "1min", "M5": "5min", "M15": "15min", "H1": "1h"}      # 世界標準時で区切る
NYBAR = {"H4": "4h", "D": "1D"}                                        # ニューヨーク17時で区切る(D07)
MINUTES = {"M1": 1, "M5": 5, "M15": 15, "H1": 60, "H4": 240, "D": 1440}


def build_year(year, P):
    """1年分の1分足(bid)を各時間足にまとめる。期間の外は読まない。作った足はキャッシュする。"""
    assert not P.utc_bars
    cache = CACHE / f"bars_{year}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    df = pd.read_csv(DATA / f"USDJPY_m1_{year}.csv.gz", usecols=[0, 1, 2, 3, 4])
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[(df.t >= P.start) & (df.t < P.end)].sort_values("t")
    local = df.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    out = {tf: _agg(df, df.t.dt.floor(f)) for tf, f in FLOOR.items()}
    out.update({tf: _agg(df, local.dt.floor(f)) for tf, f in NYBAR.items()})
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_suffix(f".{os.getpid()}.tmp")
    pd.to_pickle(out, tmp)
    os.replace(tmp, cache)
    return out


def load_bars(P):  # CORE K70
    """全期間の足。t=足の始まり(UTC)、end=足が確定する時刻(UTC)。キーは場所の名前。"""
    assert P.start >= "2022-01-01" and P.end <= "2025-07-01"
    parts = [build_year(y, P) for y in range(int(P.start[:4]), int(P.end[:4]) + 1)]

    def join(tf):
        d = pd.concat([p[tf] for p in parts])
        return d.groupby(level=0).agg({"o": "first", "h": "max", "l": "min", "c": "last"})

    bars = {}
    for slot, tf in LADDERS[P.ladder].items():
        if tf == "W":
            d = join("D")
            d = d.groupby(d.index - pd.to_timedelta(d.index.weekday, unit="D")).agg(
                {"o": "first", "h": "max", "l": "min", "c": "last"})
            t, end = _to_utc(d.index), _to_utc(d.index + pd.Timedelta("5D"))
        else:
            d = join(tf)
            if tf in FLOOR:
                t, end = d.index, d.index + pd.Timedelta(FLOOR[tf])
            else:
                t, end = _to_utc(d.index), _to_utc(d.index + pd.Timedelta(NYBAR[tf]))
        d = d.reset_index(drop=True)
        d.insert(0, "t", t.values)
        d["end"] = end.values
        d["atr"] = atr(d, P.atr_n, P.atr_simple)
        bars[slot] = d
    return bars


def atr(d, n, simple=False):
    """ワイルダーのATR(T01, T02)。simple は別案(単純平均)。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    if simple:
        return pd.Series(tr).rolling(n).mean().values
    out = np.full(len(d), np.nan)
    if len(d) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(d)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


# ---------------------------------------------------------------- 山と谷、ダウ
def pivot_flags(h, l, k):  # CORE K16
    """戻り値 (hi, lo): 位置 c が山(谷)なら True。使えるのは c+k の足が確定してから(S06)。
    同じ高さは先の足(S03)。ヒゲの先(S04)。"""
    n = len(h)
    hi = np.ones(n, bool)
    lo = np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def push_pivot(seq, kind, idx, price):
    """S05: 山と谷を交互にする。同じ種類が続いたら端のものを残す。変わったら True。"""
    if seq and seq[-1][0] == kind:
        better = price > seq[-1][2] if kind == "H" else price < seq[-1][2]
        if not better:
            return False
        seq[-1] = (kind, idx, price)
    else:
        seq.append((kind, idx, price))
    return True


# CORE K13 K14: ダウ理論。山と谷の並びと、押し安値の終値割れ。
def dow_states(d, k):
    """足ごとの向き(up/down/range/unknown)と、その時点の山谷の並び。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, states, snaps = [], [], []
    override = None
    snap = ()
    for i in range(len(d)):
        j = i - k
        changed = False
        if j >= 0:
            if hi[j]:
                changed |= push_pivot(seq, "H", j, h[j])
            if lo[j]:
                changed |= push_pivot(seq, "L", j, l[j])
        if changed:
            snap = tuple(seq[-200:])
        highs = [p[2] for p in seq[-6:] if p[0] == "H"][-2:]
        lows = [p[2] for p in seq[-6:] if p[0] == "L"][-2:]
        if len(highs) < 2 or len(lows) < 2:
            base = "unknown"
        elif highs[1] > highs[0] and lows[1] > lows[0]:          # W01
            base = "up"
        elif highs[1] < highs[0] and lows[1] < lows[0]:
            base = "down"
        else:
            base = "range"
        if override == base:
            override = None
        cur = override or base
        # W03-W07: 直近の切り上げた谷(切り下げた山)を終値で越えたら反対の向き
        if cur == "up" and i > 0:
            level = _last_stepped(seq, "L", +1)
            if level is not None and c[i] < level <= c[i - 1]:
                override = "down"
        elif cur == "down" and i > 0:
            level = _last_stepped(seq, "H", -1)
            if level is not None and c[i] > level >= c[i - 1]:
                override = "up"
        if override == base:
            override = None
        states.append(override or base)
        snaps.append(snap)
    return np.array(states), snaps


# 所有者が決めた4時間足の向き(M166「あってる」、絵 q2_s4_A.png の案イ)
def push_states(d, k):
    """押し安値(戻り高値)を終値で割るまで同じ向き。山と谷は左右 k 本。
    戻り値: 向き、山谷の並び、今の向きの一番端の足、その端より前の直近の谷(山)の足(小さい波の始点)。
    draw_choices.py の push_states と同じ進め方。足 i の値は足 i までで決まる。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    snaps = dow_states(d, k)[1]
    st, ext = "unknown", -1
    out, exts, subs = [], np.full(len(d), -1), np.full(len(d), -1)
    for i in range(len(d)):
        highs = [p[1] for p in snaps[i] if p[0] == "H"]
        lows = [p[1] for p in snaps[i] if p[0] == "L"]
        if st == "unknown":
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st, ext = ("up" if up else "down"), i
        elif st == "up":
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(lows) if x < ext), None)
            if p is not None and c[i] < l[p]:
                st, ext = "down", ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(highs) if x < ext), None)
            if p is not None and c[i] > h[p]:
                st, ext = "up", ext + int(np.argmax(h[ext:i + 1]))
        out.append(st)
        if st != "unknown":
            exts[i] = ext
            p = next((x for x in reversed(lows if st == "up" else highs) if x < ext), None)
            subs[i] = -1 if p is None else p
    return np.array(out), snaps, exts, subs


def _last_stepped(seq, kind, sign):
    prices = [p[2] for p in seq[-24:] if p[0] == kind]
    for n in range(len(prices) - 1, 0, -1):
        if sign * (prices[n] - prices[n - 1]) > 0:
            return prices[n]
    return None


def mirror(d):
    """売りは、値段の符号を反対にして買いと同じ決まりを当てる。"""
    m = d.copy()
    m["o"], m["h"], m["l"], m["c"] = -d.o, -d.l, -d.h, -d.c
    return m
