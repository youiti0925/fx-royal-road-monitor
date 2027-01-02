"""round44: 4時間足の向き(M166)と三尊の首の線を直して数える。前の回の部品は読むだけ(big_wave と round43 は読まない)。
環境変数 CUR = 通貨(既定 USDJPY)、CUT = この時刻より前の1分足だけ(打ち切り試験)。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
OUT = ROOT / "round44"
BASE = Path("/tmp/claude-0/s/297670254253/scratchpad/r44")
CURS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
JA = {"USDJPY": "ドル円", "EURJPY": "ユーロ円", "EURUSD": "ユーロドル", "GBPUSD": "ポンドドル", "AUDUSD": "豪ドル米ドル"}
LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
CUR = os.environ.get("CUR", "USDJPY")
CUT = os.environ.get("CUT") or None
assert CUR in CURS
SCALE = 1 if CUR.endswith("JPY") else 100          # 円でない通貨は値段を100倍して読む(1pip = 0.01 にそろえる)
TAG = CUR + ("" if not CUT else "_cut_" + CUT.replace(" ", "_").replace(":", ""))
SCR = BASE / TAG
DATADIR = SCR / "data/ohlc/fxcm_m1"
os.environ["TRIPLE2_CACHE"] = str(SCR / "cache")
os.environ["R41_SCR"] = str(SCR)
LADDERS = ["S1", "S6", "S4", "S2", "P15", "S3", "P05"]


def make_data():
    """対象の通貨を 2025-07-01 の前(打ち切りなら CUT の前)で切り、USDJPY の名前で一時フォルダに置く。"""
    import pandas as pd
    DATADIR.mkdir(parents=True, exist_ok=True)
    end = pd.Timestamp("2025-07-01") if not CUT else pd.Timestamp(CUT)
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/{CUR}_m1_{y}.csv.gz", dtype={"DateTime": str})
        t = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        d = d[(t >= "2022-01-01") & (t < end)]
        if SCALE != 1:
            for c in d.columns[1:]:
                d[c] = d[c] * SCALE
        d.to_csv(DATADIR / f"USDJPY_m1_{y}.csv.gz", index=False, float_format="%.3f", compression={"method": "gzip", "compresslevel": 1})


import numpy as np
import pandas as pd

sys.path.insert(0, str(ROOT / "code_round41"))
import lib41 as G
import common
import finder

L, Z, Q = G.L, G.L.Z, G.L.Q
common.DATA = finder.DATA = DATADIR
L.REPO = SCR
assert str(common.CACHE) == str(finder.CACHE) == str(SCR / "cache")

# 向きの足: 波の足の1つ上(別の表。AIの仮定)
ABOVE1 = {"S1": "H4", "S6": "H4", "S4": "H4", "S2": "H1", "P15": "H1", "S3": "H1", "P05": "M15"}
MINLEN, MAXLEN, GAP = 12, 136, 6          # 三尊の長さと点の間(round33 / legwave の数。12と6はAIの仮定、136は前の回に調べた値)
SAME, BRK = 0.5, 0.3                      # 頭と同じ高さ ATR×0.5(K34)、抜けの幅 ATR×0.3(K28)


def shoulders(l, sh, sl, s0, c0, c1, last):
    """code_round42/finder42.py の shoulders の写し(right=False)。山と谷を交互にした時の、頭の両どなりの谷。"""
    H = sh[np.searchsorted(sh, s0 + 1):np.searchsorted(sh, last, side="right")]
    Lw = sl[np.searchsorted(sl, s0 + 1):np.searchsorted(sl, last, side="right")]
    a, b = H[H < c0], H[H > c1]
    if not len(a) or not len(b):
        return None
    lo, ro = Lw[Lw < a[-1]], Lw[Lw > b[0]]
    if not len(lo) or not len(ro):
        return None
    deepest = lambda run: int(run[np.argmin(l[run])])
    p = a[a < lo[-1]]
    p1 = deepest(lo[lo > p[-1]] if len(p) else lo)
    q = b[b < ro[-1]]
    return p1, deepest(ro[ro > q[-1]])


def hs_scan(Ld):
    """三尊(逆三尊)。戻り値: (抜けの行, 三尊の形ができている (向き, 判断の足, 頭の足) の集まり)。買いの向きにそろえて見る。"""
    rows, shaped = [], set()
    for s in (1, -1):
        D, recs = Ld.X.D[s], Ld.recs(s, True, True)
        h, l, c, a = (np.asarray(x, float) for x in (D.h, D.l, D.c, D.a))
        sh, sl = Ld.X.sh3b[s], Ld.X.sl3b[s]
        for t in sorted(recs):
            r = recs[t]
            e5, A, ret = r[3], r[4], r[5]
            if not (L.G.LO <= ret <= L.G.HI) or t - 3 < A:
                continue
            last = t - 3
            lows = sl[np.searchsorted(sl, e5 + 1):np.searchsorted(sl, last, side="right")]
            if len(lows) < 2:
                continue
            near = lows[l[lows] - l[A] <= SAME * a[A]]
            c0, c1 = (min(A, near[0]), max(A, near[-1])) if len(near) else (A, A)
            if c1 - c0 >= GAP:                       # 頭が2つ以上に分かれている = 二重・三重の底(三尊ではない)
                continue
            two = shoulders(l, sh, sl, e5, c0, c1, last)
            if two is None:
                continue
            p1, p2 = two
            if p2 - p1 < GAP:
                continue
            hs = sh[np.searchsorted(sh, p1 + 1):np.searchsorted(sh, p2)]
            x, y = hs[hs < c0], hs[hs > c1]
            if not len(x) or not len(y):
                continue
            n1, n2 = int(x[np.argmax(h[x])]), int(y[np.argmax(h[y])])
            if not (h[n1] > l[p1] and h[n2] > l[p2]):   # 首の点は両どなりの肩より上(肩より下の首は三尊の形でない)
                continue
            shaped.add((s, t, A))
            m = (h[n2] - h[n1]) / (n2 - n1)
            line = h[n1] + m * (t - n1)
            if not (c[t] >= line + BRK * a[t] and MINLEN <= t - p1 <= MAXLEN):
                continue
            k = np.arange(p2 + 1, t)                 # 右の肩の後の最初の抜けだけ
            if len(k) and (c[k] >= h[n1] + m * (k - n1) + BRK * a[k]).any():
                continue
            row = G.make_row_keep(Ld, s, t, r, p2, line, "HS", low3_i=p2, a1=n1, etype="抜け",
                             hs_p1=p1, hs_n1=n1, hs_n2=n2, hs_p2=p2)
            if row:
                rows.append(row)
    return rows, shaped


def hs_rows(Ld, shaped_rows):
    """三尊の抜けの行から、次の足で入る行(K28)と、斜めの首の線へ戻る行を作る。"""
    nxt = [x for x in (G.next_bar(Ld, r) for r in shaped_rows) if x]
    # 戻り: lib36.retests の斜めの線の道(SH)を使う。線=首の2点、反対側の線=両肩(長さの決まりも同じ)
    fake = [dict(r, form="SH", shape="hs", s_i=r["hs_n1"], b_i=r["hs_n2"], c1_i=r["hs_p1"], c2_i=r["hs_p2"], brk_time=r["time"]) for r in shaped_rows]
    t = {(r["side"], r["i"], r["hs_p1"], r["hs_n2"]): r for r in shaped_rows}
    make = Z.make_row
    Z.make_row = G.make_row_keep
    ret = []
    for f in fake:
        for x in L.retests(Ld, [f]):
            if x["time"] >= G.FROM:
                ret.append(dict(x, form="HS", brk_time=f["brk_time"], hs_p1=f["hs_p1"], hs_n1=f["hs_n1"], hs_n2=f["hs_n2"], hs_p2=f["hs_p2"]))
    Z.make_row = make
    return nxt, ret


_recs = Q.Lite.recs


def recs_leg(self, s, wave, upper):
    """最後の脚の波: 作る所の「4時間足が逆なら捨てる」(古い式)を切る。向きは後で M166 の式で掛ける。"""
    return _recs(self, s, wave, False)


class Ctx(L.Ctx):
    def features(self, r):
        if r["form"] != "HS":
            return super().features(r)
        f = super().features(r)                      # C2 と同じ道で作ってから、形の根拠を「あり」にする
        f["axes"] += 1 - int(f["axis_b"])
        f["axis_b"] = True
        return f

    def fair(self, r):
        f = super().fair(r)
        if r["form"] == "HS":
            f["bu"] = True                           # 右の肩 = 切り上げた安値(C3 と同じ扱い)
        return f


def calendar(C):
    """指標: 米の指標はどの通貨でも。円は日銀、ユーロは ECB、ポンドは BOE を足す(豪の指標は表に無い)。"""
    cal = pd.read_csv(ROOT / "round29/calendar.csv", encoding="utf-8-sig", keep_default_na=False)
    ev = ["FOMC", "CPI", "PCE", "NFP", "GDP"] + [{"USDJPY": "BOJ", "EURJPY": "BOJ", "EURUSD": "ECB", "GBPUSD": "BOE"}.get(CUR, "FOMC")]
    if CUR == "EURJPY":
        ev.append("ECB")
    cal = cal[cal.event.isin(ev) & (cal.time_utc != "")]
    C.ev = np.sort(pd.to_datetime(cal.date_utc + " " + cal.time_utc).values)
