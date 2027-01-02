"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
h1_entries.csv の way=hl・dup=0 の回を、同じ入る時刻・値段のまま、60分足で決めた広い損切りと利確を足すだけ。結果は書かない。
閉じた60分足 = 始まり+60分 <= entry_close_time。形成中 = その後から entry_close_time まで。
売りは上下を逆にし、損切りは Ask の高値、利確は ma_h1 と同じく Bid の安値。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

STOPS = ("w1", "w2", "w3", "w4", "w5")
HEADER = ("# way=hl dup=0 of h1_entries.csv (h1_row = 0-based row there). closed 60m bar: start+60m <= entry_close_time. "
          "buy: Bid low for stops; sell: mirrored, Ask high. w1=5m stop. w2=extreme of last 6 closed+forming 60m, 2 pips out. "
          "w3=last closed 60m swing (strictly beyond 2 closed bars each side, pivot within last 48 closed), else 24-bar extreme, "
          "2 pips out; blank if not on the stop side of entry (w3_src). w4=24 closed bars, 2 pips out. "
          "w5=SMA75 of last closed 60m, 5 pips out (sell: plus entry spread), blank if not on stop side. "
          "tb=target_b. tc=Bid high(sell: Bid low) of last 120 closed 60m if >=5 pips beyond entry. "
          "td_wN=entry+2*width_wN. rr/ok2x by scripts/picture_gate.py; blank target: rr blank, ok2x 0.\n")


def bars60(m1):
    return m1.resample("60min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last",
                                     "AskHigh": "max"}).dropna()


def swing(a, sg):
    """閉じた足の端の列 a(買いは安値、売りは高値)から、直近の山谷。無ければ None。"""
    v = sg * a
    for p in range(len(v) - 3, max(len(v) - 49, 1), -1):
        if v[p] < v[p - 2:p].min() and v[p] < v[p + 1:p + 3].min():
            return a[p]
    return None


def main():
    m1 = R.load_m1()
    b = bars60(m1)
    s75 = b.BidClose.rolling(75).mean().to_numpy()
    src = pd.read_csv(R.OUT / "h1_entries.csv", parse_dates=["time", "entry_close_time"])
    hl = src[(src.way == "hl") & (src.dup == 0)]
    rows = []
    for idx, row in hl.iterrows():
        sg = 1 if row.side == "BUY" else -1
        cut, entry = row.entry_close_time, float(row.entry)
        n = b.index.searchsorted(cut - pd.Timedelta("60min"), "right")  # 閉じた足の数
        col = "BidLow" if sg > 0 else "AskHigh"
        a = b[col].to_numpy()[:n]
        worst = np.min if sg > 0 else np.max
        forming = m1.loc[(m1.index >= b.index[n - 1] + pd.Timedelta("60min")) & (m1.index < cut), col]
        piv = swing(a, sg)
        stop = {
            "w1": float(row.stop),
            "w2": worst(np.r_[a[-6:], forming.to_numpy()]) - sg * 0.02,
            "w3": (piv if piv is not None else worst(a[-24:])) - sg * 0.02,
            "w4": worst(a[-24:]) - sg * 0.02,
            "w5": s75[n - 1] - sg * 0.05 + (row.spread_pips / 100 if sg < 0 else 0),
        }
        r = dict(row, h1_row=idx, w3_src="swing" if piv is not None else "low24")
        tb = float(row.target_b) if pd.notna(row.target_b) else np.nan
        ext = b.BidHigh.iloc[max(0, n - 120):n].max() if sg > 0 else b.BidLow.iloc[max(0, n - 120):n].min()
        tc = round(ext, 3) if round(100 * sg * (ext - entry), 1) >= 5 else np.nan
        r.update(tb=tb, tc=tc)
        for w in STOPS:
            s = round(float(stop[w]), 3)
            on_side = round(100 * sg * (entry - s), 1) > 0
            r[w] = s if on_side else np.nan
            r[w + "_pips"] = round(100 * sg * (entry - s), 1) if on_side else np.nan
            r["td_" + w] = round(entry + 2 * sg * (entry - s), 3) if on_side else np.nan
            for tn, tv in (("tb", tb), ("tc", tc)):
                rr, ok = np.nan, 0
                if on_side and pd.notna(tv):
                    ok, _, _, rr = picture_gate.check(sg, entry, s, tv)
                    rr = round(rr, 2)
                r[f"rr_{w}_{tn}"], r[f"ok2x_{w}_{tn}"] = rr, int(ok)
        rows.append(r)
    df = pd.DataFrame(rows)
    with open(R.OUT / "h1w_entries.csv", "w") as f:
        f.write(HEADER)
        df.to_csv(f, index=False)
    print("hl rows", len(df), "BUY", int((df.side == "BUY").sum()), "w3_src", df.w3_src.value_counts().to_dict(),
          "has tb", int(df.tb.notna().sum()), "has tc", int(df.tc.notna().sum()))
    for w in STOPS:
        print(w, "median", df[w + "_pips"].median(), "blank", int(df[w].isna().sum()),
              "narrower than w1", int((df[w + "_pips"] < df.w1_pips).sum()),
              "ok2x tb", int(df[f"ok2x_{w}_tb"].sum()), "tc", int(df[f"ok2x_{w}_tc"].sum()))


if __name__ == "__main__":
    main()
