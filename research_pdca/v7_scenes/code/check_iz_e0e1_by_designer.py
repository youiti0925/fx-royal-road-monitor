"""実験・観測専用 / READY通知不可 / 売買未使用。案の比べの表 step_iz_e0e1 を、作った人のプログラムを使わずに分足から照らす。勝ち負けは読まない。
見る物:入る値段(その分の始まりの買値・売値)・損切り(線の損側の、確定した一番新しい 5 分足の左右 2 本の山谷か、そこを越えた先の 1 pip 外)・利確の向きと倍率・時刻の順。"""
from pathlib import Path

import numpy as np
import pandas as pd

H = Path(__file__).resolve().parents[1]; R = H.parents[1]; T = H / "tables"


def minutes():
    out = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(R / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        x["t"] = pd.to_datetime(x["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); out.append(x[x.t < "2024-02-01"])
    return pd.concat(out).set_index("t").sort_index()


def main():
    m = minutes(); g = m.resample("5min", label="right", closed="left").agg({"BidHigh": "max", "BidLow": "min"}).dropna()
    E, hi, lo = g.index.values, g.BidHigh.values, g.BidLow.values
    piv = lambda a: [j for j in range(2, len(a) - 2) if a[j] >= a[j - 2:j].max() and a[j] >= a[j + 1:j + 3].max()]
    P = {1: np.array(piv(-lo)), -1: np.array(piv(hi))}
    t = pd.read_csv(T / "step_iz_e0e1.csv.gz", comment="#", dtype=str); L = pd.read_csv(T / "step_ee_line.csv.gz", comment="#", dtype=str).set_index("id")
    n = dict(行=len(t), 値段=0, 損切り=0, 倍率=0, 時刻=0, 損切りを照らした=0, 値段を照らした=0); bad = []
    for r in t.itertuples():
        if not isinstance(r.入る値段, str) or not r.入る値段: continue
        sg = 1 if r.向き == "買い" else -1; at = pd.Timestamp(r.入る時刻_utc); px, st, tg = float(r.入る値段), float(r.損切り), float(r.利確)
        n["値段を照らした"] += 1
        if at not in m.index or abs(m.at[at, "AskOpen" if sg > 0 else "BidOpen"] - px) > 5.1e-4: n["値段"] += 1; bad.append((r.id, r.形, "値段", px, m.at[at, "AskOpen" if sg > 0 else "BidOpen"] if at in m.index else None))
        q = sg * (tg - px) / (sg * (px - st)) if sg * (px - st) > 0 else -9
        if (q >= 2 - 1e-9) != (r.状態 == "入る"): n["倍率"] += 1; bad.append((r.id, r.形, "倍率", round(q, 3), r.状態))
        if pd.Timestamp(r.場面の時刻_e0) > at: n["時刻"] += 1; bad.append((r.id, r.形, "時刻", r.場面の時刻_e0, r.入る時刻_utc))
        if r.id not in L.index: n["線の表に無い"] = n.get("線の表に無い", 0) + 1
        elif L.at[r.id, "種類"] == "水平":
            k = int(np.searchsorted(E, np.datetime64(at), "right")); p = P[sg]; p = p[p <= k - 3]; v = (lo if sg > 0 else hi)[p[-600:]]; line = float(L.at[r.id, "値段1"])
            side = np.flatnonzero(sg * (line - v) > 1e-9); n["損切りを照らした"] += 1
            want = None
            if len(side):                                 # 目印の山谷を、入る前の 1 分足がもう越えていたら、越えた先の一番端の 1 pip 外
                x = m.loc[E[p[-600:][side[-1]]]:at - pd.Timedelta("1min")]; far = (x.BidLow.min() if sg > 0 else x.BidHigh.max()) if len(x) else v[side[-1]]
                want = (min if sg > 0 else max)(v[side[-1]], far) - sg * .01
            if want is None or abs(want - st) > 5.1e-4: n["損切り"] += 1; bad.append((r.id, r.形, "損切り", want, st))
    print(n); b = pd.DataFrame(bad, columns="id 形 何 私 表".split()); print(b.groupby(["形", "何"]).size()); print(b.groupby("何").head(4).to_string())


if __name__ == "__main__": main()
