"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
入ってから最初の 2〜4 時間の動きの表。行は dride6_pre.csv と同じ。合計・勝ち負けは出さない。
  python -B dride8_early.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
from ma_ride import np, pd  # noqa: E402

NS = (30, 60, 120, 240)
HEADER = (
    "# AI-assumed rules. Rows = dride6_pre.csv (row = 0-based data row of dride2_entries.csv). BUY measured on 1m Bid, "
    "SELL on 1m Ask; R = |entry-p4|, + = favourable. N = wall-clock minutes: 1m bars with time_utc <= open < time_utc+N "
    "(data before 2024-02-01 only). pos_N_R = last close in window; mfe_N_R = best high/low so far (floor 0); mae_N_R = "
    "worst so far as positive number (floor 0); these three follow the price path even after a stop touch; "
    "stopped_by_N = stop p4 touched in window. bars_fav_60 = bars in the 60 min window with close beyond own open in "
    "trade direction. exit_price_120 = p4 if stopped_by_120 else last close in 120 min window (target g1 ignored). "
    "Blank = no bar in window.\n")


def entries():
    pre = pd.read_csv(R.OUT / "dride6_pre.csv", comment="#", usecols=["row", "side", "time_utc"])
    e = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#", parse_dates=["time_utc"],
                    usecols=["row", "side", "time_utc", "entry", "p4", "g1", "ok2x_p4_g1"])
    e = e[e.ok2x_p4_g1 == 1].reset_index(drop=True)
    assert list(e.row) == list(pre.row) and list(e.side) == list(pre.side)
    assert list(e.time_utc) == list(pd.to_datetime(pre.time_utc))
    return e


def measure(m1, q):
    sg, t0 = (1 if q.side == "BUY" else -1), q.time_utc
    side = "Bid" if sg > 0 else "Ask"
    f = m1.iloc[m1.index.searchsorted(t0):m1.index.searchsorted(t0 + pd.Timedelta(minutes=max(NS)))]
    o, h, l, c = (f[side + k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    fav, adv = (h, l) if sg > 0 else (l, h)
    risk = abs(q.entry - q.p4)
    hit = sg * (adv - q.p4) <= 1e-9
    rec = dict(row=q.row, side=q.side, time_utc=t0, R_pips=round(100 * risk, 1))
    for n in NS:
        k = f.index.searchsorted(t0 + pd.Timedelta(minutes=n))
        if k:
            rec[f"pos_{n}_R"] = round(float(sg * (c[k - 1] - q.entry) / risk), 3)
            rec[f"mfe_{n}_R"] = round(float(max(0, (sg * (fav[:k] - q.entry)).max()) / risk), 3)
            rec[f"mae_{n}_R"] = round(float(max(0, (-sg * (adv[:k] - q.entry)).max()) / risk), 3)
        rec[f"stopped_by_{n}"] = int(hit[:k].any())
        if n == 60:
            rec["bars_fav_60"] = int((sg * (c[:k] - o[:k]) > 1e-9).sum())
        if n == 120:
            price = q.p4 if rec["stopped_by_120"] else (c[k - 1] if k else np.nan)
            rec["exit_price_120"] = round(float(price), 3)
    return rec


def main():
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    e = entries()
    out = pd.DataFrame([measure(m1, q) for q in e.itertuples()])
    cols = ["row", "side", "time_utc", "R_pips"] + [f"{k}_{n}{u}" for n in NS for k, u in
                                                    (("pos", "_R"), ("mfe", "_R"), ("mae", "_R"))]
    cols += [f"stopped_by_{n}" for n in NS] + ["bars_fav_60", "exit_price_120"]
    out = out[cols]
    with open(R.OUT / "dride8_early.csv", "w") as f:
        f.write(HEADER)
        out.to_csv(f, index=False)
    short = sum(m1.index.searchsorted(t + pd.Timedelta("120min")) - m1.index.searchsorted(t) < 100
                for t in e.time_utc)
    cut = int((e.time_utc + pd.Timedelta("240min") > R.END).sum())
    print("rows", len(out), "stopped_120", int(out.stopped_by_120.sum()), "eligible",
          int((out.stopped_by_120 == 0).sum()), "blank rows", int(out.isna().any(axis=1).sum()),
          "under 100 bars in 120m", int(short), "cut by data end", cut)


if __name__ == "__main__":
    main()
