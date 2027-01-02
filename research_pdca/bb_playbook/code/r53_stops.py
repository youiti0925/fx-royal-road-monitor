"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 53 回:損切りを 60 分足の値幅の何倍かに置いた表。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r53_stops.py"""
import glob
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
TAB = CODE.parent / "tables"
CUT = pd.Timestamp("2024-02-01")
STOPS = (("orig", None), ("k1", 1.0), ("k15", 1.5), ("k2", 2.0), ("k3", 3.0))
RULE = ("# experiment only / not traded / AI-assumed. Scenes: r33_late+r35_late with alive=1, valid_A=1, rr_A>=2, "
        "first N per row. Entry late_price at late_utc (from those tables), target unchanged, life ends signal_utc+10 days. "
        "a60_pips = mean BidHigh-BidLow of the last 14 clock-aligned 60m bars complete at or before late_utc. "
        "Stops: orig=stop_A; k1/k15/k2/k3 = late_price -/+ 1/1.5/2/3 x a60 (BUY/SELL). Exit walk on 1m bars from "
        "late_utc (before life end): BUY Bid low<=stop first then Bid high>=target; SELL Ask high/low; fills at the "
        "level; else reason=life_end at the last bar's close (BUY Bid, SELL Ask). No cost subtracted. "
        "rr = target_pips/stop_pips. Data before 2024-02-01. Times UTC (1m bar open).\n")


def load():
    out = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        x = pd.read_csv(f)
        x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(x[x.t < CUT])
    return pd.concat(out).sort_values("t").reset_index(drop=True)


def scenes():
    d = pd.concat([pd.read_csv(TAB / f, comment="#") for f in ("r33_late.csv", "r35_late.csv")])
    d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
    d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1)
    d["t"] = pd.to_datetime(d.late_utc)
    return d.sort_values(["row", "N"]).groupby("row").head(1).reset_index(drop=True)


def walk(T, A, sg, i0, i1, stop, target):
    BH, BL, BC, AH, AL, AC = A
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC)
    h, l = hi[i0:i1], lo[i0:i1]
    hs = (l <= stop) if sg > 0 else (h >= stop)
    ht = (h >= target) if sg > 0 else (l <= target)
    hit = np.flatnonzero(hs | ht)
    if len(hit):
        j = hit[0]
        return pd.Timestamp(T[i0 + j]), (stop if hs[j] else target), "stop" if hs[j] else "target"
    return pd.Timestamp(T[i1 - 1]), cl[i1 - 1], "life_end"


def main():
    m1 = load()
    T = m1.t.values
    A = tuple(m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
    h = m1.set_index("t").resample("60min").agg({"BidHigh": "max", "BidLow": "min"}).dropna()
    rng = h.BidHigh - h.BidLow
    s = scenes()
    assert len(s) == 99, len(s)
    rows = []
    for q in s.itertuples():
        last = rng[rng.index + pd.Timedelta(hours=1) <= q.t].iloc[-14:]
        assert len(last) == 14
        a60 = last.mean()
        end = pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
        i0 = np.searchsorted(T, np.datetime64(q.t))
        i1 = np.searchsorted(T, np.datetime64(end))
        assert pd.Timestamp(T[i0]) == q.t and i1 > i0
        r = dict(row=q.row, N=q.N, side=q.side, signal_utc=q.signal_utc, late_utc=q.late_utc,
                 late_price=q.late_price, target=q.target, a60_pips=round(a60 * 100, 2))
        for name, k in STOPS:
            stop = q.stop_A if k is None else round(q.late_price - q.sg * k * a60, 5)
            sp = q.sg * (q.late_price - stop) * 100
            tp = q.sg * (q.target - q.late_price) * 100
            assert sp > 0
            out, px, why = walk(T, A, q.sg, i0, i1, stop, q.target)
            r.update({f"stop_price_{name}": stop, f"stop_pips_{name}": round(sp, 2), f"rr_{name}": round(tp / sp, 3),
                      f"out_utc_{name}": out, f"out_price_{name}": round(px, 5), f"reason_{name}": why})
        # 元の表との突き合わせ(orig は r33/r35 の A と同じになるはず)
        if r["reason_orig"] != q.out_reason_A or str(r["out_utc_orig"]) != q.out_utc_A:
            print("orig differs", q.row, q.N, r["reason_orig"], r["out_utc_orig"], q.out_reason_A, q.out_utc_A)
        if end > CUT:
            print("life cut by data end", q.row, q.N, end)
        rows.append(r)
    with open(TAB / "r53_stops.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows))


if __name__ == "__main__":
    main()
