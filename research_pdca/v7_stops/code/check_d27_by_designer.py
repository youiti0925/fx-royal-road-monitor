"""設計した本人の別計算。stops.py を使わず、1 分足から ATR と D27 の不足を出して表と比べる。実験。観測専用。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(R + f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz") for y in (2022, 2023)])
m.index = pd.to_datetime(m.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
m = m[["BidOpen", "BidHigh", "BidLow", "BidClose"]]; m.columns = list("ohlc"); m = m[~m.index.duplicated()].sort_index()
B = {k: m.resample(v).agg(dict(o="first", h="max", l="min", c="last")).dropna() for k, v in dict(M5="5min", M15="15min").items()}
def atr(tf, T, kind):
    x = B[tf]; x = x[x.index + pd.Timedelta(minutes=int(tf[1:])) <= T].tail(400)
    p = x.c.shift(); tr = pd.concat([x.h - x.l, (x.h - p).abs(), (x.l - p).abs()], axis=1).max(axis=1)
    return 100 * (tr.tail(14).mean() if kind == "sma" else tr.ewm(alpha=1 / 14, adjust=False).mean().iloc[-1])
s = pd.read_csv(R + "research_pdca/v7_stops/tables/stops_131.csv", comment="#"); d = pd.read_csv(R + "research_pdca/v7_stops/tables/d27.csv", comment="#")
for kind in ("sma", "wilder"):
    a = np.array([atr(r.tf, pd.Timestamp(r.T_utc), kind) for r in s.itertuples()])
    print(kind, "ATR の差の最大", round(np.abs(a - s.atr_tf_pips).max(), 3), "0.1pip 超", int((np.abs(a - s.atr_tf_pips) > .1).sum()))
    sg = np.where(s.side == "買い", 1, -1); out = 100 * sg * (s.line_px - s.stop); short = set(s.id[(a / 2 - out) > 0.05]); t = set(d.id)
    print(" 不足", len(short), "表", len(t), "表だけ", sorted(t - short), "私だけ", sorted(short - t))
rr = (100 * (s.tp1 - s.entry).abs()) / (100 * (s.stop - s.entry).abs())
print("2倍以上 今", int((rr >= 2).sum()), "K56○", int((s.K56 == "○").sum()), "d27の中 今", int((d.rr_now >= 2).sum()), "資料どおり", int((d.rr_doc >= 2).sum()))
print("K57", s.K57.value_counts().to_dict(), "K53", s.K53.value_counts().to_dict()); print(s[s.id.isin(["B020","B039","B057"])][["id","K57","K57_why"]].to_string())
