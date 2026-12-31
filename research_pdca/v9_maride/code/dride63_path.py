"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。後から見る用。
dride62c_key.csv の 24 回の、入った後の道のりを数字にする。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride63_path.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride62b_table as tb  # noqa: E402

NOTE = """# experiment only / not traded / AI-assumed. LOOKED AFTER THE RESULTS (exploration, not a test). No totals.
# rows = dride62c_key.csv (G01..G24 = F01..F24). BUY Bid, SELL Ask; 1m bars from in_utc_new up to the exit of dride62c_result.csv (the stop bar not counted; a target exit counts up to the target).
# mfe_R: furthest favourable move from in_price / R. mfe_minutes, r1/r2/r3_minutes: end of the 1m bar that made it / first reached 1R,2R,3R, minus in_utc_new (blank = not reached; mfe blank if never above in_price).
# x5_*: first 5m bar ending at or after the MFE bar's end and no later than the exit bar's start whose close is on the wrong side of the 5m SMA20. x5_utc = bar end, x5_R = (close - in_price)/R in trade direction. x60_*: same with 60m bars and the 60m SMA20. Blank = the trade ended first (or no MFE)."""


def trades():
    k = pd.read_csv(sc.TAB / "dride62c_key.csv", comment="#", parse_dates=["in_utc_new"])
    s = pd.read_csv(sc.TAB / "dride62b_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc_new"])
    s = s[s.state == "入る"].merge(tb.scenes()[["side", "signal_utc", "target"]], on=["side", "signal_utc"], validate="one_to_one")
    r = pd.read_csv(sc.TAB / "dride62c_result.csv", comment="#", parse_dates=["in_utc_new", "out_utc"])
    on = ["side", "in_utc_new"]
    d = k.merge(s[on + ["in_price_new", "stop_new", "target"]], on=on, how="left", validate="one_to_one")
    d = d.merge(r, on=on, how="left", validate="one_to_one")
    assert len(d) == 24 and d[["in_price_new", "out_utc"]].notna().all().all()
    d["name"] = [f"G{i + 1:02d}" for i in range(len(d))]
    return d


def bars(main, side):
    one = sc.side_px(main, side)
    out = [one]
    for rule in ("5min", "60min"):
        f = one.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        out.append(f)
    return out


def path(q, one, m5, h1):
    sg = 1 if q.side == "BUY" else -1
    e, R = q.in_price_new, sg * (q.in_price_new - q.stop_new)
    w = one.iloc[one.index.searchsorted(q.in_utc_new):one.index.searchsorted(q.out_utc) + 1]
    assert w.index[-1] == q.out_utc
    fav = sg * ((w.High if sg > 0 else w.Low).to_numpy() - e)
    if q.reason == "stop":
        fav = fav[:-1]
    elif q.reason == "target":
        fav = np.r_[fav[:-1], sg * (q.target - e)]
    row = dict(name=q.name_, side=q.side, in_utc_new=q.in_utc_new, R_pips=round(float(R / sc.PIP), 1),
               reason=q.reason, pips=q.pips, minutes=int(q.minutes), mfe_R=0.0, mfe_minutes="", r1_minutes="",
               r2_minutes="", r3_minutes="", x5_utc="", x5_R="", x60_utc="", x60_R="")

    def mins(j):
        return int((w.index[j] + sc.M - q.in_utc_new) / sc.M)

    if len(fav) and fav.max() > sc.EPS:
        j = int(np.argmax(fav))
        row.update(mfe_R=round(float(fav[j] / R), 2), mfe_minutes=mins(j))
        for k in (1, 2, 3):
            hit = np.flatnonzero(fav >= k * R - sc.EPS)
            if len(hit):
                row[f"r{k}_minutes"] = mins(int(hit[0]))
        top = w.index[j] + sc.M
        for tag, f, step in (("x5", m5, sc.FIVE), ("x60", h1, sc.H)):
            end = f.index + step
            bad = f[(end >= top) & (end <= q.out_utc) & (sg * (f.Close - f.sma) < 0)]
            if len(bad):
                row[f"{tag}_utc"] = bad.index[0] + step
                row[f"{tag}_R"] = round(float(sg * (bad.Close.iat[0] - e) / R), 2)
    assert abs(row["mfe_R"] - q.mfe_over_R) <= .011, (q.name_, "mfe mismatch")
    return row


def main():
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    fr = {s: bars(m1, s) for s in ("BUY", "SELL")}
    rows = [path(q, *fr[q.side]) for q in trades().rename(columns={"name": "name_"}).itertuples(index=False)]
    with open(sc.TAB / "dride63_path.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print(pd.DataFrame(rows).drop(columns=["in_utc_new", "side"]).to_string(index=False))


if __name__ == "__main__":
    main()
