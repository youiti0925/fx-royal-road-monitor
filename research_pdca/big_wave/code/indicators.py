"""指標。補助の記録にだけ使う(入る・見送る・向きは、切り替えを入れない限り変えない)。
設定は資料に無いので AI の仮定(RSI の 70/30 だけ資料)。買いの向きの座標の15分足で計算する。"""
import numpy as np
import pandas as pd

import values as V

MA = V.whole("N28", r"(\d+)本の単純平均")
BB_N, BB_S = V.whole("N29", r"(\d+)本"), V.num("N29", r"(\d+)シグマ")
SQ_N, SQ_Q = V.whole("N30", r"直近(\d+)本"), V.num("N30", r"下から(\d+)%") / 100
WALK_N, WALK_S = V.whole("N30", r"直近(\d+)本の終値"), V.num("N30", r"(\d+)シグマの外")
M_FAST, M_SLOW = (int(x) for x in V.nums("N31", r"(\d+)・(\d+)"))
M_SIG = V.whole("N31b", r"(\d+)本")
RSI_N = V.whole("N32", r"(\d+)本")
RSI_HI, RSI_LO = V.nums("N33", r"(\d+) と (\d+)")


def table(d):
    """足 i の値は足 i までの終値だけで決まる(rolling と ewm)。"""
    c = d.c
    ma = c.rolling(MA).mean()
    mid, sd = c.rolling(BB_N).mean(), c.rolling(BB_N).std(ddof=0)
    width = 2 * BB_S * sd
    macd = c.ewm(span=M_FAST, adjust=False).mean() - c.ewm(span=M_SLOW, adjust=False).mean()
    sig = macd.ewm(span=M_SIG, adjust=False).mean()
    diff = c.diff()
    up = diff.clip(lower=0).ewm(alpha=1 / RSI_N, adjust=False).mean()
    dn = (-diff.clip(upper=0)).ewm(alpha=1 / RSI_N, adjust=False).mean()
    return pd.DataFrame(dict(c=c, ma=ma, slope=ma.diff(), mid=mid, sd=sd, width=width,
                             squeeze=width <= width.rolling(SQ_N).quantile(SQ_Q), macd=macd, signal=sig,
                             hist=macd - sig, rsi=100 * up / (up + dn)))


def read(t, i, trend):  # CORE K45
    """CORE K45: 相場の状態で読み分ける。RSI の逆張りはレンジの時だけ、ボリンジャーは絞り・広がり・帯歩き、
    MACD はゼロ線・交差・棒の変化。答えは +1 賛成 / -1 反対 / 0 不明。trend = 4時間足の向きが上か下。"""
    x, p = t.iloc[i], t.iloc[i - 1]
    ma = 0 if not np.isfinite(x.slope) else int(np.sign(x.slope))
    walk = t.iloc[i - WALK_N + 1:i + 1]
    if bool(x["squeeze"]):
        bb = 0                                                   # 絞りの間は待ち
    elif (walk.c > walk.mid + WALK_S * walk.sd).all():
        bb = 1
    elif (walk.c < walk.mid - WALK_S * walk.sd).all():
        bb = -1
    elif x.width > p.width:
        bb = int(np.sign(x.c - x.mid))                           # 広がりの向き
    else:
        bb = 0
    cross = 1 if (p["hist"] <= 0 < x["hist"]) else (-1 if p["hist"] >= 0 > x["hist"] else 0)
    zero, change = int(np.sign(x.macd)), int(np.sign(x["hist"] - p["hist"]))
    macd = zero if zero == change else 0
    if trend:
        osc, used = macd, "MACD"                                 # トレンドでは RSI の逆張りを使わない
    else:
        rsi = 1 if x.rsi <= RSI_LO else (-1 if x.rsi >= RSI_HI else 0)
        votes = {v for v in (rsi, cross) if v}
        osc, used = (votes.pop() if len(votes) == 1 else 0), "RSI・MACDの交差"
    return dict(ma=ma, bb=bb, osc=osc, osc_used=used, squeeze=bool(x["squeeze"]), macd_zero=zero,
                macd_cross=cross, macd_change=change, rsi=round(float(x.rsi), 1))
