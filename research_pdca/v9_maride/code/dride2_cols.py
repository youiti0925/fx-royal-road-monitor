"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride_entries.csv の同じ 578 回に、入る足が閉じるまでの足だけで作る列を足す。勝ち負け・結果は書かない。決まりは全部 AI の仮定。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_dride as M  # noqa: E402
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

HEADER = (
    "# AI-assumed rules, no outcomes. Same rows/order as dride_entries.csv; row = 0-based data row. Only bars closed at or "
    "before entry time. Sell = mirror of buy. long_pull = pull_bars >= 5; touched75 = in close-below run + crossing bar, "
    "Bid low <= SMA75(60m) of that bar (sell: Bid high >=); H0 = highest Bid high of the 60 closed 60m bars before the run "
    "(sell: lowest Bid low), H0_time_utc = its close time; L0 = lowest Bid low of the 120 closed 60m bars before the H0 bar "
    "(sell: highest Bid high); pull_ret_pct = (H0-pl)/(H0-L0)*100, pl from dride_entries (sell: Ask high), blank if "
    "|H0-L0| < 10 pips; entry_bar_* = entry 60m Bid bar; entry_close_vs_H0_pips = H0 - entry (sell: entry - H0); "
    "m5_hl = a 5m Bid swing low (strictly below 2 bars each side, all 4 closed by entry) starting in the last 3 h is above "
    "an earlier 5m swing low located since the run began (sell: swing highs, lower); p4 = lowest Bid low of last 6 closed "
    "60m bars incl. entry bar - 2 pips (sell: highest Ask high + 2); rr_p4_g1/ok2x_p4_g1 by scripts/picture_gate.py "
    "(blank g1: rr blank, ok2x 0).\n")


def load_entries():
    return pd.read_csv(R.OUT / "dride_entries.csv", comment="#",
                       parse_dates=["time_utc", "time_jst", "pl_time_utc", "ride_off_time"])


def m5_higher_low(b5, sg, t, run_start):
    x = b5[(b5.index >= run_start - pd.Timedelta("10min")) & (b5.index < t)]
    v = (x.BidLow if sg > 0 else -x.BidHigh).to_numpy()
    sw = [(x.index[j], v[j]) for j in range(2, len(v) - 2)
          if v[j] < min(v[j - 2], v[j - 1], v[j + 1], v[j + 2]) and x.index[j] >= run_start]
    return int(any(tb >= t - pd.Timedelta("3h") and any(va < vb for _, va in sw[:n])
                   for n, (tb, vb) in enumerate(sw)))


def build(m1, df):
    b, _ = M.frames(m1)
    b5 = R.bars(m1, "5min")
    o, h, l, c = (b[x].to_numpy() for x in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    s75, ah = b.s75.to_numpy(), b.AskHigh.to_numpy()
    rows = []
    for row in df.itertuples():
        sg = 1 if row.side == "BUY" else -1
        i = b.index.get_loc(row.time_utc - pd.Timedelta("60min"))
        start = i - int(row.pull_bars)
        side_low = l if sg > 0 else ah
        ext = side_low[start:i + 1].min() if sg > 0 else side_low[start:i + 1].max()
        assert abs(ext - row.pl) < 0.0006, (row.Index, ext, row.pl)
        near = l if sg > 0 else h
        touched = int(np.any(sg * (near[start:i + 1] - s75[start:i + 1]) <= 0))
        up, down = (h, l) if sg > 0 else (-l, -h)          # 売りは符号を返して同じ式
        a = max(0, start - 60)
        hj = a + int(np.argmax(up[a:start]))
        H0 = up[hj]
        L0 = down[max(0, hj - 120):hj].min()
        ret = round(100 * (H0 - sg * row.pl) / (H0 - L0), 1) if round(100 * (H0 - L0), 1) >= 10 else np.nan
        rng = h[i] - l[i]
        x6 = side_low[i - 5:i + 1]
        p4 = round(float((x6.min() if sg > 0 else x6.max()) - sg * 0.02), 3)
        rr, ok = np.nan, 0
        if pd.notna(row.g1):
            ok, _, _, rr = picture_gate.check(sg, row.entry, p4, row.g1)
            rr = round(rr, 2)
        rows.append(dict(
            row=row.Index, long_pull=int(row.pull_bars >= 5), touched75=touched,
            H0=round(float(sg * H0), 3), H0_time_utc=b.index[hj] + pd.Timedelta("60min"), L0=round(float(sg * L0), 3),
            pull_ret_pct=ret, entry_bar_range_pips=round(100 * rng, 1),
            entry_bar_body_pct=round(100 * abs(c[i] - o[i]) / rng, 1) if rng > 0 else np.nan,
            entry_close_vs_H0_pips=round(100 * (H0 - sg * row.entry), 1),
            m5_hl=m5_higher_low(b5, sg, row.time_utc, b.index[start]),
            p4=p4, p4_pips=round(100 * sg * (row.entry - p4), 1), rr_p4_g1=rr, ok2x_p4_g1=int(ok)))
    return pd.concat([df, pd.DataFrame(rows)], axis=1)


def main():
    df = build(R.load_m1(), load_entries())
    with open(R.OUT / "dride2_entries.csv", "w") as f:
        f.write(HEADER)
        df.to_csv(f, index=False)
    print("n", len(df), {k: int(df[k].sum()) for k in ("long_pull", "touched75", "m5_hl", "ok2x_p4_g1")},
          "p4 median", df.p4_pips.median(), "min", df.p4_pips.min(), "ret blank", int(df.pull_ret_pct.isna().sum()),
          "ret q", df.pull_ret_pct.quantile([0, .25, .5, .75, 1]).tolist(),
          "H0 behind entry", int((df.entry_close_vs_H0_pips < 0).sum()),
          "ok2x_p4 & long", int((df.ok2x_p4_g1 & df.long_pull).sum()))


if __name__ == "__main__":
    main()
