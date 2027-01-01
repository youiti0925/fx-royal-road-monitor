"""ボリンジャー r80。AI 本人の確かめ(係の表 r80_bbcols を、係のコードを使わずに計算し直す)。観測専用 / READY通知不可 / 売買未使用。勝ち負けは読まない。"""
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
CUT = pd.Timestamp("2024-02-01")
ds = []
for y in (2022, 2023, 2024):
    for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose"], chunksize=20000):
        ch["t"] = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        ds.append(ch.loc[ch.t < CUT, ["t", "BidClose"]])
        if (ch.t >= CUT).any():
            break
m = pd.concat(ds).drop_duplicates("t").sort_values("t")
b = pd.read_csv(ROOT / "research_pdca/bb_playbook/tables/r80_bbcols.csv.gz", parse_dates=["time_utc"])
print("行", len(b), "重なり", int(b.time_utc.duplicated().sum()), b.time_utc.min(), b.time_utc.max())
tt, pp = m.t.values, m.BidClose.values
bad = {}; n = 0
for _, r in b.sample(400, random_state=8001).iterrows():
    T = r.time_utc; n += 1
    for mins, pre in ((5, "m5"), (60, "h1")):
        e = np.searchsorted(tt, np.datetime64(T.floor(f"{mins}min")))      # この時刻までに閉じた足だけ
        s = max(0, e - mins * 130 * (1 if mins == 60 else 6))
        k = tt[s:e].astype("datetime64[m]").astype(np.int64) // mins
        last = np.r_[np.nonzero(np.diff(k))[0], len(k) - 1]
        c = pp[s:e][last]
        sd = np.array([c[i - 19:i + 1].std() for i in range(len(c) - 100, len(c))]); mu = np.array([c[i - 19:i + 1].mean() for i in range(len(c) - 100, len(c))])
        z = (c[-100:] - mu) / sd
        got = {f"{pre}_z": z[-1], f"{pre}_width_ratio": sd[-1] / np.median(sd)}
        if pre == "m5":
            got["m5_width_pips"] = sd[-1] * 400
            for nm, sg in (("up", 1), ("dn", -1)):
                w = 0
                while w < 100 and sg * z[-1 - w] > 1: w += 1
                got[f"m5_walk_{nm}"] = w
                o = np.nonzero(sg * z[::-1] > 2)[0]
                if len(o): got[f"m5_bars_since_{nm}"] = o[0]
        for c_, v in got.items():
            if abs(r[c_] - v) > 0.011: bad.setdefault(c_, []).append((str(T), r[c_], round(float(v), 3)))
print("確かめた行", n, "合わない列", {k: (len(v), v[:3]) for k, v in bad.items()})
