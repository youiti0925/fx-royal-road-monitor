"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride2_entries.csv の ok2x_p4_g1 = 1 の回に、入る分より前の 1 分足(Bid)だけで作る列を足す。勝ち負けは読まない。決まりは全部 AI の仮定。
  python -B dride6_pre.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
from ma_ride import np, pd  # noqa: E402

MIN = pd.Timedelta("1min")
USE = ["side", "time_utc", "entry", "p4", "g1", "row", "long_pull", "ok2x_p4_g1"]  # 結果の列は読まない
HEADER = (
    "# AI-assumed rules, no outcomes. rows = dride2_entries with ok2x_p4_g1=1, row = its 0-based data row. Bid 1-min bars "
    "strictly before time_utc (entry minute) only; pips; positive = trade direction (BUY up, SELL down); N min = wall clock "
    "(windows spanning weekend hold fewer bars). move_Nm = last close - last close at least N+1 min before entry; "
    "from_extreme_240m = last close from 240-min low (SELL: high); pos_in_range_Nm = 0 adverse edge, 1 favorable edge "
    "(BUY (close-low)/(high-low), SELL (high-close)/(high-low)); range_Nm = high-low; dist_smaK_60m = last close - SMAK of "
    "closed 60-min closes, signed; slope_sma20_60m = SMA20 now - SMA20 5 bars earlier, signed; atr14_60m = simple mean of "
    "true range of last 14 closed 60-min bars (unsigned); R_pips = |entry-p4|; R_over_atr = R_pips/atr14_60m; "
    "hour_jst = JST hour of entry; long_pull, side, time_utc copied.\n")


def entries():
    e = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#", usecols=USE, parse_dates=["time_utc"])
    return e[e.ok2x_p4_g1 == 1]


def before(m1, T, days):
    """入る分より前の 1 分足だけ。"""
    a, z = m1.index.searchsorted(T - pd.Timedelta(days=days)), m1.index.searchsorted(T)
    return m1.iloc[a:z]


def measure(m1, q):
    sg, T = (1 if q.side == "BUY" else -1), q.time_utc
    b = before(m1, T, 21)
    assert b.index[-1] < T
    close = b.BidClose.iat[-1]
    pips = lambda x: round(float(100 * x), 1)
    rec = dict(row=q.row)
    for n in (60, 240, 480, 1440):
        rec[f"move_{n}m"] = pips(sg * (close - b.BidClose[b.index <= T - (n + 1) * MIN].iat[-1]))
    for n in (240, 1440):
        w = b[b.index >= T - n * MIN]
        hi, lo = w.BidHigh.max(), w.BidLow.min()
        if n == 240:
            rec["from_extreme_240m"] = pips(close - lo if sg > 0 else hi - close)
        rec[f"pos_in_range_{n}m"] = round(float((close - lo if sg > 0 else hi - close) / (hi - lo)), 3)
        rec[f"range_{n}m"] = pips(hi - lo)
    h = R.bars(b, "60min")
    h = h[h.index + 60 * MIN <= T]  # 閉じた足だけ
    assert len(h) >= 100
    s20, s75 = h.BidClose.rolling(20).mean(), h.BidClose.rolling(75).mean()
    rec["dist_sma20_60m"] = pips(sg * (close - s20.iat[-1]))
    rec["dist_sma75_60m"] = pips(sg * (close - s75.iat[-1]))
    rec["slope_sma20_60m"] = pips(sg * (s20.iat[-1] - s20.iat[-6]))
    pc = h.BidClose.shift()
    tr = np.maximum(h.BidHigh, pc) - np.minimum(h.BidLow, pc)
    atr = float(100 * tr.iloc[-14:].mean())
    rec["atr14_60m"] = round(atr, 1)
    rec["R_pips"] = pips(abs(q.entry - q.p4))
    rec["R_over_atr"] = round(rec["R_pips"] / atr, 2)
    rec["hour_jst"] = (T + pd.Timedelta("9h")).hour
    rec.update(long_pull=q.long_pull, side=q.side, time_utc=T)
    return rec


def main():
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    out = pd.DataFrame([measure(m1, q) for q in entries().itertuples()])
    assert out.notna().all().all()
    with open(R.OUT / "dride6_pre.csv", "w") as f:
        f.write(HEADER)
        out.to_csv(f, index=False)
    print("rows", len(out))
    print(out.drop(columns="row").median(numeric_only=True).round(3).to_string())


if __name__ == "__main__":
    main()
