"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride71 の 77 回はそのまま。流れの強さの列(入る時より前のデータだけ)と、降り方 a c d e の結果表(画面に出さない)。
  python -B research_pdca/v9_maride/code/dride72_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, H4 = sc.PIP, sc.EPS, sc.M, sc.H, sc.H4
WAIT = 120 * M
NOTE = """# experiment only / not traded. ALL DEFINITIONS ARE AI-ASSUMED. No outcome columns. rows = dride71_scenes.csv (77) unchanged; the columns below are added. Not stop rules.
# Only 1m bars before in_utc. BUY Bid, SELL Ask. "+" = breakout direction. Daily bar = New York 17:00 day. 4h = bars closed by in_utc.
# d_slope_pips: SMA20 of completed daily closes, now - 5 days ago. d_new_ext: 1 if the high (SELL low) of the last 20 daily bars INCLUDING today's partial bar is in the last 3 of them.
# h4_from_ext_pips: far end (BUY high / SELL low) of the last 30 4h bars minus in_price (negative = beyond it). h4_run_pips: 4h close now - close 12 bars ago. h4_run_over_atr: / 4h ATR14.
# d_range20_pos: in_price inside high..low of the last 20 daily bars incl. today's partial, 1 = breakout-side end (can exceed 1 by spread). warmup_gap: the 25 daily bars used reach back before 2022 (data missing 2022-01-01..02-10)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# Same entry and stop as dride71. 1m from in_utc, BUY Bid / SELL Ask; stop first. a = all out at 2R (10 days). c = half at 1R, half as a; pips = mean of the halves; reason = half1+half2; minutes = when the last half closed.
# 120-minute check = close of the first 1m bar starting at/after in_utc+119min (only if a is still open after that bar). d = out there if not in profit (time120), else as a.
# e = as d at 120 min, and if in profit, out at the close of the first later 60m bar that ends beyond the 60m SMA20 against the trade (h1_sma); a's stop/target first.
# a_mfe_over_R / mae_over_R / min_to_1R: over the a holding period (stop bar counts for adverse, not favourable). pips_at_120m blank = already out."""


def features(q, long):
    """long: 1m one side, only rows before in_utc."""
    sg = 1 if q["side"] == "BUY" else -1
    price = q["in_price"]
    assert long.index[-1] < q["in_utc"]
    days = sc.ny_day(long.index)
    day = long.groupby(days).agg(sc.AGG)
    day = day[day.index.dayofweek < 5]
    today = sc.ny_day(pd.DatetimeIndex([q["in_utc"]]))[0]
    done = day[day.index < today].Close
    sma = done.rolling(20).mean()
    last20 = day.iloc[-20:]
    ext = (last20.High if sg > 0 else -last20.Low).to_numpy()
    hi, lo = last20.High.max(), last20.Low.min()
    pos = (price - lo) / (hi - lo)
    f4 = long.resample("4h").agg(sc.AGG).dropna()
    pc = f4.Close.shift()
    atr = (np.maximum(f4.High, pc) - np.minimum(f4.Low, pc)).rolling(14).mean()
    p = f4.index.searchsorted(q["in_utc"] - H4, side="right") - 1
    far = (f4.High.iloc[p - 29:p + 1].max() if sg > 0 else f4.Low.iloc[p - 29:p + 1].min())
    run = sg * (f4.Close.iat[p] - f4.Close.iat[p - 12])
    return dict(d_slope_pips=round(float(sg * (sma.iat[-1] - sma.iat[-6]) / PIP), 1),
                d_new_ext=int(len(ext) - 1 - int(np.flatnonzero(ext == ext.max())[-1]) <= 2),
                h4_from_ext_pips=round(float(sg * (far - price) / PIP), 1), h4_run_pips=round(float(run / PIP), 1),
                h4_run_over_atr=round(float(run / atr.iat[p]), 2), d_range20_pos=round(float(pos if sg > 0 else 1 - pos), 3),
                warmup_gap=int(done.index[-25].year < 2022))


def results(q, one, h1):
    sg = 1 if q["side"] == "BUY" else -1
    e, stop = q["in_price"], q["stop"]
    R = sg * (e - stop)
    base = dict(q, status="ok", target=q["t2"])
    a = sc.outcome(base, one)
    half = sc.outcome(dict(base, target=round(e + sg * R, 5)), one)
    i0 = one.index.searchsorted(q["in_utc"])
    ia = one.index.searchsorted(a["out_utc"])
    j = one.index.searchsorted(q["in_utc"] + WAIT - M)
    mins = lambda i: int((one.index[i] + M - q["in_utc"]) / M)
    pips = lambda px: round(float(sg * (px - e) / PIP), 2) + 0.0
    A = (a["reason"], a["pips"], a["minutes"])
    d = x = A
    at120 = ""
    if ia > j:
        px = float(one.Close.iat[j])
        at120 = pips(px)
        if not sg * (px - e) > EPS:
            d = x = ("time120", at120, mins(j))
        else:
            checked = one.index[j] + M
            for n in range(h1.index.searchsorted(checked - H, side="right"), len(h1)):
                k = one.index.searchsorted(h1.index[n] + H) - 1
                if k >= ia:
                    break
                if sg * (h1.Close.iat[n] - h1.sma.iat[n]) < -EPS:
                    assert abs(one.Close.iat[k] - h1.Close.iat[n]) < 1e-9
                    x = ("h1_sma", pips(float(one.Close.iat[k])), mins(k))
                    break
    w = one.iloc[i0:ia + 1]
    fav = (w.High if sg > 0 else w.Low).to_numpy()
    adv = (w.Low if sg > 0 else w.High).to_numpy()
    hit = np.flatnonzero(sg * ((fav[:-1] if a["reason"] == "stop" else fav) - e) >= R - EPS)
    c_reason = f"{'1R' if half['reason'] == 'target' else half['reason']}+{a['reason']}"
    row = dict(side=q["side"], in_utc=q["in_utc"])
    for k, v in (("a", A), ("c", (c_reason, round((half["pips"] + a["pips"]) / 2, 3), a["minutes"])), ("d", d), ("e", x)):
        row.update({f"{k}_reason": v[0], f"{k}_pips": v[1], f"{k}_minutes": v[2]})
    row.update(a_mfe_over_R=a["mfe_over_R"], mae_over_R=round(float(max((sg * (e - adv)).max(), 0) / R), 2),
               min_to_1R=mins(i0 + int(hit[0])) if len(hit) else "", pips_at_120m=at120)
    return row


def main():
    t = pd.read_csv(sc.TAB / "dride71_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    assert len(t) == 77
    m1, old = sc.load()
    one, long, h1 = {}, {}, {}
    for s in ("BUY", "SELL"):
        one[s] = sc.side_px(m1, s)
        long[s] = pd.concat([sc.side_px(old, s), one[s]])
        h1[s] = one[s].resample("60min").agg(sc.AGG).dropna()
        h1[s]["sma"] = h1[s].Close.rolling(20).mean()
    rows, res = [], []
    for q in t.to_dict("records"):
        s = q["side"]
        past = long[s].iloc[:long[s].index.searchsorted(q["in_utc"])]
        rows.append({**q, **features(q, past)})
        res.append(results(q, one[s], h1[s]))
    out, res = pd.DataFrame(rows), pd.DataFrame(res)
    ref = pd.read_csv(sc.TAB / "dride71_result.csv", comment="#", parse_dates=["in_utc"])
    assert (ref.a_reason.values == res.a_reason.values).all() and np.allclose(ref.a_pips.values, res.a_pips.astype(float).values)
    for name, note, df in (("dride72_scenes.csv", NOTE, out), ("dride72_result.csv", RESULT, res)):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    print("rows", len(out), "| a matches dride71")
    far = np.where(out.side == "BUY", 1, -1) * (out.target - out.in_price) / PIP
    print("h4_from_ext same as tfar distance:", int((abs(far - out.h4_from_ext_pips) < .15).sum()))
    print("warmup_gap", int(out.warmup_gap.sum()), "| d_new_ext=1", int(out.d_new_ext.sum()), "| d_range20_pos>0.9", int((out.d_range20_pos > .9).sum()),
          ">1", int((out.d_range20_pos > 1).sum()), "| d_slope<=0", int((out.d_slope_pips <= 0).sum()), "| h4_run<=0", int((out.h4_run_pips <= 0).sum()))
    for s, g in out.groupby("side"):
        print(s, len(g), g[["d_slope_pips", "d_new_ext", "h4_from_ext_pips", "h4_run_pips", "h4_run_over_atr", "d_range20_pos"]].median().round(2).to_dict())


if __name__ == "__main__":
    main()
