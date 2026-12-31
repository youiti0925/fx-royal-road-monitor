"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
逆に行ったら早く出て、勢いが戻ったら入り直す形の「出入りの表」(値段と時刻だけ)。合計・勝ち負けは出さない。決まりは全部 AI の仮定。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

HEADER = (
    "# AI-assumed rules. Campaign = dride2_entries.csv rows with long_pull=1 and ok2x_p4_g1=1 (campaign = 0-based data "
    "row). Life = 10 days from first entry; target = g1. Leg 1 = row entry time/price, stop = p4. BUY exits on 1m Bid "
    "(sell: 1m Ask), stop checked before target inside the same bar, exit at stop/g1, else at life end at last Bid close "
    "(sell: Ask close) with data before 2024-02-01. out_utc = open time of that 1m bar. After a stop-out, next leg = "
    "first 60m bar closing after the stop-out minute (and before life end) whose Bid close > first entry, entry = its Ask "
    "close (sell: Ask close < first entry, entry = its Bid close); stop = lowest Bid low from the stop-out minute to that "
    "bar close - 2 pips (sell: highest Ask high + 2). If not 2x by scripts/picture_gate: the first such signal after each "
    "stop-out is written as skipped_not2x (no exit; does not use up a leg number: it carries the number the next leg "
    "would have), later bars are still checked. At most 4 entered legs (R4); R2 = rows with leg_no <= 2.\n")
MIN = np.timedelta64(1, "m")


def campaigns():
    df = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#", parse_dates=["time_utc"])
    return df[(df.long_pull == 1) & (df.ok2x_p4_g1 == 1)]


def build(m1, df):
    T = m1.index.values
    bh, bl, bc, ah, al, ac = (m1[c].to_numpy() for c in
                              ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
    h = m1.resample("60min").agg({"BidClose": "last", "AskClose": "last"}).dropna()
    ct = (h.index + pd.Timedelta("60min")).values
    hb, ha = h.BidClose.to_numpy(), h.AskClose.to_numpy()
    rows = []
    for q in df.itertuples():
        sg = 1 if q.side == "BUY" else -1
        t0 = q.time_utc.to_datetime64()
        end = t0 + np.timedelta64(10, "D")
        j = np.searchsorted(T, end)
        against, favor, C = (bl, bh, bc) if sg > 0 else (ah, al, ac)   # 損切り側・利確側・終値
        trig, fill = (hb, ha) if sg > 0 else (ha, hb)
        first, g1 = float(q.entry), float(q.g1)
        t, entry, stop, leg = t0, first, float(q.p4), 1
        base = dict(campaign=q.Index, side=q.side, life_end_utc=pd.Timestamp(end))
        while True:
            i = np.searchsorted(T, t)
            r = dict(base, leg_no=leg, in_utc=pd.Timestamp(t), in_price=round(entry, 3), stop=round(stop, 3),
                     stop_pips=round(100 * sg * (entry - stop), 1))
            hs = sg * (against[i:j] - stop) <= 0
            ht = sg * (favor[i:j] - g1) >= 0
            hit = np.nonzero(hs | ht)[0]
            if len(hit):
                x = i + hit[0]
                reason, price = ("stop", stop) if hs[hit[0]] else ("target", g1)
            else:
                x, reason, price = j - 1, "life_end", float(C[j - 1])
            rows.append(dict(r, out_utc=pd.Timestamp(T[x]), out_price=round(price, 3), out_reason=reason))
            if reason != "stop" or leg >= 4:
                break
            out_t, leg, skipped, found = T[x], leg + 1, False, False
            for k in range(np.searchsorted(ct, out_t, "right"), np.searchsorted(ct, end)):
                if not sg * (trig[k] - first) > 0:
                    continue
                t, entry = ct[k], float(fill[k])
                seg = against[x:np.searchsorted(T, t)]
                stop = round(float((seg.min() if sg > 0 else seg.max()) - sg * 0.02), 3)
                if picture_gate.check(sg, entry, stop, g1)[0]:
                    found = True
                    break
                if not skipped:
                    skipped = True
                    rows.append(dict(base, leg_no=leg, in_utc=pd.Timestamp(t), in_price=round(entry, 3), stop=stop,
                                     stop_pips=round(100 * sg * (entry - stop), 1), out_utc=pd.NaT,
                                     out_price=np.nan, out_reason="skipped_not2x"))
            if not found:
                break
    cols = ["campaign", "side", "leg_no", "in_utc", "in_price", "stop", "stop_pips", "out_utc", "out_price",
            "out_reason", "life_end_utc"]
    return pd.DataFrame(rows)[cols]


def main():
    df = campaigns()
    legs = build(R.load_m1(), df)
    with open(R.OUT / "dride4_legs.csv", "w") as f:
        f.write(HEADER)
        legs.to_csv(f, index=False)
    real = legs[legs.out_reason != "skipped_not2x"]
    print("campaigns", len(df), "| entered legs by leg_no", real.leg_no.value_counts().sort_index().to_dict(),
          "| out_reason", legs.out_reason.value_counts().to_dict())
    print("median stop_pips leg1", real[real.leg_no == 1].stop_pips.median(), "later",
          real[real.leg_no > 1].stop_pips.median(), "min later", real[real.leg_no > 1].stop_pips.min())
    print("life end after data cut", int((legs[legs.leg_no == 1].life_end_utc > R.END).sum()),
          "| campaigns with >=2 legs", int((real.groupby("campaign").size() >= 2).sum()))


if __name__ == "__main__":
    main()
