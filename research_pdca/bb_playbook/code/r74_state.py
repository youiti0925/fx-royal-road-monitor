"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 74 回:r68_all の 152 回に、入る前の状況と入った後の動きを 1 回ずつ記録する。合計・勝ち数・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r74_state.py [件数(時間の見積り用。表は書かない)]"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r69_cols as K                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI, H1 = K.TAB, K.MI, K.H1
LOG = Path("/tmp/claude-0/s/297670254253/scratchpad/r74w/progress.log")
NOTE = (
    "# experiment only / not traded / AI-assumed; information only, not a filter. All rows of r68_all.csv. BUY Bid, SELL "
    "Ask; pips = 0.01; 'signed' = positive in the trade direction; R = multiples of stop_pips. BEFORE ENTRY (only bars "
    "ending at/before entry_utc): h1_sma20_slope_pips = SMA20 of 60m closes now minus 5 bars ago, signed. "
    "h1_close_vs_sma20_pips = last closed 60m close minus that SMA20, signed. h4_sma20_slope_pips = SMA20 of 4h closes "
    "(bars aligned 00:00 UTC) now minus 3 bars ago, signed. d3_pos = entry_price in the high-low range of 1m bars in the "
    "previous 72 clock hours (weekend included): BUY (price-low)/(high-low), SELL (high-price)/(high-low); not clipped, "
    "above 1 or below 0 = outside the range. pre30/pre120_move_pips = last 1m close minus last 1m close ending at/before "
    "entry_utc-30m/-120m, signed. m5_atr14_pips = mean true range of the last 14 closed 5m bars. stop_over_atr = "
    "stop_pips/m5_atr14_pips. m5_bb_width_pips = 4 x population sd of the last 20 closed 5m closes (BB 20,2). "
    "m1_last5_range_pips = high-low of the last 5 1m bars. hour_utc, weekday of entry_utc. AFTER ENTRY (1m bars from "
    "entry_utc to out_utc; minutes = bar open minus entry_utc; on a stop exit bar only the stop fill counts, on a target "
    "exit bar the favourable side is the target fill): mfe_r_before_exit = best favourable move (>=0). mfe_min = minute of "
    "its first bar (blank if 0). mae_r_before_mfe = worst adverse move (written positive) up to and including the mfe bar "
    "(whole trade if mfe is 0). min_to_exit = out_utc-entry_utc. r_at_T = close of the last 1m bar opening before "
    "entry_utc+T minus entry_price, signed, R; blank if out_utc < entry_utc+T. reached_kr = mfe >= k R. "
    "back_to_entry_after_1r = yes if a bar after the first +1R bar touches entry_price before exit (stop exit = yes; a "
    "target exit bar itself is not counted); blank if 1R not reached. first_against_min = minute of the first bar with "
    "adverse >= 0.5R up to the exit (blank = never). after_stop_60_r / after_stop_240_r (reason=stop only) = best move in "
    "the original direction measured from entry_price in 1m bars opening in (out_utc, out_utc+60m / +240m], R, negatives "
    "written 0. reason, out_price, out_utc copied from r68_all.csv.\n")


def one(c, h4, q):
    sg = 1 if q.side.lower() == "buy" else -1
    px = c.px[sg]
    t, out, e, sp = q.t, pd.Timestamp(q.out_utc), float(q.entry_price), float(q.stop_pips)
    i = c.at(t)
    r = {k: getattr(q, k) for k in K.KEYS}
    r.update(entry_price=q.entry_price, stop_price=q.stop_price, stop_pips=q.stop_pips, target=q.target,
             out_utc=q.out_utc, out_price=q.out_price, reason=q.reason)

    h = c.h1[sg].iloc[:c.h1[sg].index.searchsorted(t - H1, side="right")]
    f4 = h4[sg].iloc[:h4[sg].index.searchsorted(t - 4 * H1, side="right")]
    f5 = c.m5[sg].iloc[:c.m5[sg].index.searchsorted(t - 5 * MI, side="right")]
    assert h.index[-1] + H1 <= t and f4.index[-1] + 4 * H1 <= t and f5.index[-1] + 5 * MI <= t and px.index[i - 1] < t
    r["h1_sma20_slope_pips"] = round(sg * (h.sma.iloc[-1] - h.sma.iloc[-6]) * 100, 1)
    r["h1_close_vs_sma20_pips"] = round(sg * (h.c.iloc[-1] - h.sma.iloc[-1]) * 100, 1)
    r["h4_sma20_slope_pips"] = round(sg * (f4.sma.iloc[-1] - f4.sma.iloc[-4]) * 100, 1)
    d3 = px.iloc[c.at(t - 72 * H1):i]
    hi, lo = d3.h.max(), d3.l.min()
    r["d3_pos"] = round(float(((e - lo) if sg > 0 else (hi - e)) / (hi - lo)), 2)
    for m in (30, 120):
        old = px.c.iloc[c.at(t - m * MI) - 1]
        r[f"pre{m}_move_pips"] = round(float(sg * (px.c.iloc[i - 1] - old) * 100), 1)
    g = f5.iloc[-15:]
    prev = g.c.shift()
    tr = pd.concat([g.h - g.l, (g.h - prev).abs(), (g.l - prev).abs()], axis=1).max(axis=1).iloc[1:]
    atr = tr.mean() * 100
    r["m5_atr14_pips"] = round(float(atr), 2)
    r["stop_over_atr"] = round(float(sp / atr), 2)
    r["m5_bb_width_pips"] = round(float(4 * f5.c.iloc[-20:].std(ddof=0) * 100), 1)
    last5 = px.iloc[i - 5:i]
    r["m1_last5_range_pips"] = round(float(last5.h.max() - last5.l.min()) * 100, 1)
    r["hour_utc"], r["weekday"] = t.hour, t.day_name()[:3]

    w = px.iloc[i:c.at(out) + 1]
    assert w.index[0] >= t and w.index[-1] == out, (q.row, q.N)
    mins = ((w.index - t) / MI).values.astype(int)
    fav = sg * ((w.h if sg > 0 else w.l).values - e) * 100 / sp
    adv = -sg * ((w.l if sg > 0 else w.h).values - e) * 100 / sp
    close = sg * (w.c.values - e) * 100 / sp
    fill = sg * (float(q.out_price) - e) * 100 / sp
    if q.reason == "stop":
        fav[-1], adv[-1] = 0, -fill
    elif q.reason == "target":
        fav[-1] = fill
    mfe = max(float(fav.max()), 0.0)
    j = int(np.argmax(fav)) if mfe > 1e-9 else len(w) - 1
    r["mfe_r_before_exit"] = round(mfe, 2)
    r["mfe_min"] = int(mins[j]) if mfe > 1e-9 else ""
    r["mae_r_before_mfe"] = round(max(float(adv[:j + 1].max()), 0.0), 2)
    r["min_to_exit"] = int(mins[-1])
    for m in (5, 15, 30, 60):
        r[f"r_at_{m}"] = "" if out < t + m * MI else round(float(close[mins < m][-1]), 2)
    for k in (1, 2, 3):
        r[f"reached_{k}r"] = "yes" if mfe >= k - 1e-6 else "no"
    r["back_to_entry_after_1r"] = ""
    if mfe >= 1 - 1e-6:
        first = int(np.argmax(fav >= 1 - 1e-6))
        after = adv[first + 1:len(w) - 1 if q.reason == "target" else len(w)]
        r["back_to_entry_after_1r"] = "yes" if (after >= -1e-9).any() else "no"
    bad = np.flatnonzero(adv >= .5 - 1e-6)
    r["first_against_min"] = int(mins[bad[0]]) if len(bad) else ""
    for m in (60, 240):
        v = ""
        if q.reason == "stop":
            a = px.iloc[c.at(out) + 1:c.at(out + (m + 1) * MI)]
            best = sg * ((a.h.max() if sg > 0 else a.l.min()) - e) * 100 / sp if len(a) else 0
            v = round(max(float(best), 0.0), 2)
        r[f"after_stop_{m}_r"] = v
    return r


def main():
    t0 = time.time()
    c = K.R.Ctx()
    assert c.T[-1] < np.datetime64("2024-02-01")
    h4 = {}
    for sg in (1, -1):
        f = c.px[sg].resample("4h").agg(dict(o="first", h="max", l="min", c="last")).dropna()
        f["sma"] = f.c.rolling(20).mean()
        h4[sg] = f
    d = pd.read_csv(TAB / "r68_all.csv", comment="#", usecols=K.USE + ["out_utc", "out_price", "reason"])
    d["t"] = pd.to_datetime(d.entry_utc)
    t1 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(d)
    out = pd.DataFrame([one(c, h4, q) for q in d.head(n).itertuples(index=False)])
    t2 = time.time()
    if n < len(d):
        msg = f"state estimate: load {t1 - t0:.1f}s, {n} rows {t2 - t1:.2f}s -> {len(d)} rows about {(t2 - t1) * len(d) / n:.1f}s"
    else:
        assert len(out) == 152 and not out.duplicated(K.KEYS).any()
        with open(TAB / "r74_state.csv", "w", encoding="utf-8") as fh:
            fh.write(NOTE)
            out.to_csv(fh, index=False)
        msg = f"state done {t2 - t0:.1f}s rows {len(out)}"
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")
    print(msg)


if __name__ == "__main__":
    main()
