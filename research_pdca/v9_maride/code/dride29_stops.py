"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
損切りの幅を 60 分足の平均の値幅の 1 / 1.5 / 2 / 3 倍と元のままで比べる表。合計・平均・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride29_stops.py"""
import glob
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/v9_maride/tables"
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

CUT = pd.Timestamp("2024-02-01")
MULT = {"orig": None, "k1": 1.0, "k15": 1.5, "k2": 2.0, "k3": 3.0}
HEAD = ("# AI-assumed rules (観測専用). scenes = dride10_late + dride11_late, alive=1 valid_C=1 rr_C>=2 N in (8,12), "
        "first line per row by N. a60 = mean BidHigh-BidLow of last 14 clock-aligned 60m bars complete at late_utc. "
        "stop: orig=stop_C, kX = late_price -/+ X*a60 (k15=1.5). target=g1. walk 1m bars from late_utc to before "
        "time_utc+10d (data <2024-02-01); BUY Bid low<=stop then Bid high>=g1; SELL Ask high/low; stop first; "
        "fill at level; life_end = last close. no extra cost.")


def load():
    parts = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        d = pd.read_csv(f)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < CUT])
    return pd.concat(parts).sort_values("t").drop_duplicates("t").reset_index(drop=True)


def scenes():
    t = pd.concat([pd.read_csv(TAB / f"dride{i}_late.csv", comment="#") for i in (10, 11)])
    t = t[(t.alive == 1) & (t.valid_C == 1) & (t.rr_C >= 2) & t.N.isin((8, 12))]
    t = t.sort_values(["row", "N"], kind="stable").drop_duplicates("row").reset_index(drop=True)
    for k in ("time_utc", "late_utc"):
        t[k] = pd.to_datetime(t[k])
    return t


def main():
    m1 = load()
    hi60 = m1.set_index("t").resample("60min").agg({"BidHigh": "max", "BidLow": "min"}).dropna()
    rng = hi60.BidHigh - hi60.BidLow
    ts = m1.t.to_numpy()
    rows, same = [], 0
    for q in scenes().itertuples():
        sg = 1 if q.side == "BUY" else -1
        a60 = rng[rng.index + pd.Timedelta("1h") <= q.late_utc].iloc[-14:]
        assert len(a60) == 14
        a60 = float(a60.mean())
        i, j = ts.searchsorted(np.datetime64(q.late_utc)), ts.searchsorted(np.datetime64(q.time_utc + pd.Timedelta("10D")))
        w = m1.iloc[i:j]
        s = "Bid" if sg > 0 else "Ask"
        assert w.t.iloc[0] == q.late_utc
        r = {"row": q.row, "N": q.N, "side": q.side, "time_utc": q.time_utc, "late_utc": q.late_utc,
             "late_price": q.late_price, "g1": q.g1, "a60_pips": round(a60 * 100, 1)}
        for x, m in MULT.items():
            stop = q.stop_C if m is None else round(q.late_price - sg * m * a60, 5)
            sp, tp = 100 * sg * (q.late_price - stop), 100 * sg * (q.g1 - q.late_price)
            hs = (w[s + ("Low" if sg > 0 else "High")].to_numpy() - stop) * sg <= 1e-9
            ht = (w[s + ("High" if sg > 0 else "Low")].to_numpy() - q.g1) * sg >= -1e-9
            hit = np.flatnonzero(hs | ht)
            if len(hit):
                k = hit[0]
                out, price, why = w.t.iloc[k], stop if hs[k] else q.g1, "stop" if hs[k] else "target"
            else:
                out, price, why = w.t.iloc[-1], w[s + "Close"].iloc[-1], "life_end"
            r.update({f"stop_price_{x}": stop, f"stop_pips_{x}": round(sp, 1), f"rr_{x}": round(tp / sp, 2),
                      f"out_utc_{x}": out, f"out_price_{x}": price, f"reason_{x}": why})
        same += r["out_utc_orig"] == pd.Timestamp(q.out_utc_C) and r["reason_orig"] == q.out_reason_C
        rows.append(r)
    with open(TAB / "dride29_stops.csv", "w", encoding="utf-8") as f:
        f.write(HEAD + "\n")
        pd.DataFrame(rows).to_csv(f, index=False)
    print("rows", len(rows), "orig matches table C", same)


if __name__ == "__main__":
    main()
