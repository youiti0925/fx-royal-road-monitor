"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方・実験。
「4 時間足の平均まで戻って来て、60 分足の横ばいを抜けた所」を 2022-02-11〜2024-01-31 から探す。
場面の表と結果の表を別々に書く。結果は画面に出さない。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride60_scenes.py [合図の数]   (数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

TAB = Path(__file__).resolve().parents[1] / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d60w")
START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
PIP, EPS = .01, 1e-9
M, H, FIVE, H4 = pd.Timedelta("1min"), pd.Timedelta("1h"), pd.Timedelta("5min"), pd.Timedelta("4h")
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
COLS = [s + k for s in ("Bid", "Ask") for k in AGG]

RULE = """# experiment only / not traded. ALL RULES AND NUMBERS ARE AI-ASSUMED, AN EXPERIMENT (AI の仮の決め方・実験). Not the owner's royal road. No totals.
# data: FXCM USDJPY 1m 2022-02-11..2024-01-31 (later rows dropped on read). Warm-up for 4h and daily bars only: fxcm_m1_old 2021 (so there is a hole 2022-01-01..02-10; warmup_gap=1 marks scenes whose daily SMA still spans it).
# BUY uses Bid bars, SELL uses Ask bars (rules below are for BUY; SELL mirrored). Only completed bars. 4h/60m/5m clock-aligned UTC; a daily bar ends 17:00 New York (Sunday evening belongs to Monday).
# 1 trend: daily SMA20 is above its value 5 daily bars ago. 2 pullback: in the last 30 completed 4h bars some close was >= that bar's 4h SMA20 + 1.5 x that bar's ATR14(4h), and the signal 60m close is within 0.75 x ATR14 (current) of the current 4h SMA20 (either side).
# 3 signal: a 60m close above the highest high of the previous 6 60m bars, whose high-low is <= 1.0 x ATR14(4h). Same side: the next signal is taken only 12 hours or more after the previous taken one.
# 4 entry: close of the next existing 5m bar after the signal hour; in_utc = END of that 5m bar. in_price = that Bid close + spread (AskClose-BidClose of its last 1m) (SELL: Ask close - spread).
# stop = lowest low of the last 12 completed 5m bars up to the signal time (= end of the signal hour), minus that spread. target = highest high of the last 30 completed 4h bars at the signal time. rr < 2 scenes are kept (picture_gate shows them as 見送り).
# R_pips = |in_price - stop|. rr = trade-direction (target - in_price) / R. status: ok / entry_beyond_stop (the entry bar closed at or past the stop; no trade)."""
STATE_COLS = """# d1_slope_pips: daily SMA20 now minus 5 bars ago. h4_slope_pips: 4h SMA20 now minus 3 bars ago. Both signed (+ = trade direction).
# h4_dist_atr: (signal 60m close - 4h SMA20) / ATR14, signed. ext_max_atr: largest (close - SMA20)/ATR among the last 30 4h bars (signed). pull_depth_atr: (highest high of those 30 4h bars - lowest low from that bar up to the signal) / ATR14.
# range6_atr: high-low of the 6 60m bars / ATR14. sigbody_atr: signal 60m bar (close - open) / ATR14, signed. spike60: 1 if any of the last 60 1m bars before in_utc has high-low >= R. hour_utc: of in_utc."""
RESULT = """# experiment only / not traded / AI-assumed. RESULTS: do not open before the pictures are judged. Rows = dride60_scenes.csv. No totals.
# From the 1m bar starting at in_utc: BUY on Bid, SELL on Ask; stop first then target, fill at level; else after 10 days the last close (life_end), or data_end if the data stops first. no_target: target not beyond the entry price. Blank: no trade.
# pips: trade-direction (exit price - in_price), spread included by in_price. minutes: end of exit bar - in_utc. mfe_over_R: furthest favourable move from in_price before the exit / R (the stop bar not counted; a target exit counts up to the target)."""


def read(pattern, lo, hi):
    parts = []
    for f in sorted(ROOT.glob(pattern)):
        d = pd.read_csv(f, usecols=["DateTime"] + COLS)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= lo) & (d.t < hi)])
    return pd.concat(parts).drop_duplicates("t").set_index("t").sort_index()


def load():
    main = read("data/ohlc/fxcm_m1/USDJPY_m1_202[234].csv.gz", START, END)
    old = read("data/ohlc/fxcm_m1_old/USDJPY_m1_2021.csv.gz", pd.Timestamp("2021-01-01"), pd.Timestamp("2022-01-01"))
    return main, old


def side_px(d, side):
    s = "Bid" if side == "BUY" else "Ask"
    return d[[s + k for k in AGG]].set_axis(list(AGG), axis=1)


def ny_day(idx):
    return (idx.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + 7 * H).normalize()


def frames(main, old, side):
    one = side_px(main, side)
    long = pd.concat([side_px(old, side), one])
    f4 = long.resample("4h").agg(AGG).dropna()
    f4["sma"] = f4.Close.rolling(20).mean()
    pc = f4.Close.shift()
    f4["atr"] = (np.maximum(f4.High, pc) - np.minimum(f4.Low, pc)).rolling(14).mean()
    days = ny_day(long.index)
    day = long.Close.groupby(days).last()
    day = day[day.index.dayofweek < 5]
    return one, f4, day, one.resample("60min").agg(AGG).dropna(), one.resample("5min").agg(AGG).dropna()


def signals(side, main, fr):
    sg = 1 if side == "BUY" else -1
    one, f4, day, h1, f5 = fr
    ends4 = f4.index + H4
    c4, sma, atr = f4.Close.to_numpy(), f4.sma.to_numpy(), f4.atr.to_numpy()
    ext = sg * (c4 - sma) / atr
    far4 = (f4.High if sg > 0 else f4.Low).to_numpy()
    near4 = (f4.Low if sg > 0 else f4.High).to_numpy()
    dsma = day.rolling(20).mean()
    end1 = h1.index + H
    today = ny_day(end1)
    di = day.index.searchsorted(today) - 1  # その日より前の、終わった日
    o, hi, lo, cl = (h1[k].to_numpy() for k in AGG)
    last_at = None
    for i in range(6, len(h1)):
        now, k = end1[i], di[i]
        if now > END or k < 24 or not sg * (dsma.iat[k] - dsma.iat[k - 5]) > EPS:
            continue
        p = ends4.searchsorted(now, side="right") - 1
        if p < 52:
            continue
        a, mean = atr[p], sma[p]
        if not np.nanmax(ext[p - 29:p + 1]) >= 1.5 - EPS or abs(cl[i] - mean) > .75 * a + EPS:
            continue
        top, bot = hi[i - 6:i].max(), lo[i - 6:i].min()
        if top - bot > 1.0 * a + EPS or not (cl[i] > top + EPS if sg > 0 else cl[i] < bot - EPS):
            continue
        if last_at is not None and now - last_at < 12 * H:
            continue
        j = f5.index.searchsorted(now)
        n5 = f5.index.searchsorted(now - FIVE, side="right")  # now までに終わった 5 分足
        if j >= len(f5) or n5 < 12:
            continue
        in_utc = f5.index[j] + FIVE
        if in_utc > END:
            continue
        last_at = now
        last1 = one.index[one.index.searchsorted(in_utc) - 1]
        spread = float(main.AskClose.at[last1] - main.BidClose.at[last1])
        price = float(f5.Close.iat[j]) + sg * spread
        stop = (float(f5.Low.iloc[n5 - 12:n5].min()) - spread) if sg > 0 else (float(f5.High.iloc[n5 - 12:n5].max()) + spread)
        w = far4[p - 29:p + 1]
        q = int(np.argmax(sg * w))
        target = float(w[q])
        start4 = f4.index[p - 29 + q]
        since = one.iloc[one.index.searchsorted(start4):one.index.searchsorted(now)]
        back = since.Low.min() if sg > 0 else since.High.max()
        R = sg * (price - stop)
        ok = R > EPS
        past = one.iloc[max(one.index.searchsorted(in_utc) - 60, 0):one.index.searchsorted(in_utc)]

        def pips(v):
            return round(float(v / PIP), 1) + 0.0

        yield dict(side=side, in_utc=in_utc, in_price=round(price, 5), stop=round(stop, 5), target=round(target, 5),
                   R_pips=pips(R), rr=round(float(sg * (target - price) / R), 2) if ok else "",
                   status="ok" if ok else "entry_beyond_stop", signal_utc=now,
                   box_top=round(float(top), 5), box_bot=round(float(bot), 5),
                   d1_slope_pips=pips(sg * (dsma.iat[k] - dsma.iat[k - 5])), h4_slope_pips=pips(sg * (mean - sma[p - 3])),
                   h4_dist_atr=round(float(sg * (cl[i] - mean) / a), 3), ext_max_atr=round(float(np.nanmax(ext[p - 29:p + 1])), 3),
                   pull_depth_atr=round(float(sg * (target - back) / a), 3), range6_atr=round(float((top - bot) / a), 3),
                   sigbody_atr=round(float(sg * (cl[i] - o[i]) / a), 3),
                   spike60=int(ok and float((past.High - past.Low).max()) >= R - EPS), hour_utc=in_utc.hour,
                   warmup_gap=int(day.index[k - 24] < START))


def outcome(r, one):
    sg = 1 if r["side"] == "BUY" else -1
    res = dict(side=r["side"], in_utc=r["in_utc"], reason="", out_utc="", pips="", minutes="", mfe_over_R="")
    if r["status"] != "ok":
        return res
    e, stop, tgt, R = r["in_price"], r["stop"], r["target"], sg * (r["in_price"] - r["stop"])
    if sg * (tgt - e) <= EPS:
        res["reason"] = "no_target"
        return res
    life = r["in_utc"] + pd.Timedelta("10D")
    a, z = one.index.searchsorted(r["in_utc"]), one.index.searchsorted(life)
    w = one.iloc[a:z]
    fav = (w.High if sg > 0 else w.Low).to_numpy()
    adv = (w.Low if sg > 0 else w.High).to_numpy()
    hs, ht = sg * (adv - stop) <= EPS, sg * (fav - tgt) >= -EPS
    hit = np.flatnonzero(hs | ht)
    if len(hit):
        j = int(hit[0])
        why, px = ("stop", stop) if hs[j] else ("target", tgt)
    else:
        j, px = len(w) - 1, float(w.Close.iat[-1])
        why = "life_end" if life <= END else "data_end"
    seen = fav[:j if why in ("stop", "target") else j + 1]
    best = max(float((sg * (seen - e)).max()) if len(seen) else 0.0, 0.0)
    if why == "target":
        best = sg * (tgt - e)
    res.update(reason=why, out_utc=w.index[j], pips=round(float(sg * (px - e) / PIP), 2) + 0.0,
               minutes=int((w.index[j] + M - r["in_utc"]) / M), mfe_over_R=round(float(best / R), 2))
    return res


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    main_, old = load()
    assert main_.index.min() >= START and main_.index.max() < END
    print(f"scenes: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows, results = [], []
    for side in ("BUY", "SELL"):
        fr = frames(main_, old, side)
        for c, r in enumerate(signals(side, main_, fr)):
            if n and c >= n:
                break
            rows.append(r)
            results.append(outcome(r, fr[0]))
        print(f"scenes: {side} done, total {len(rows)} {time.time() - t0:.1f}s", file=log, flush=True)
    order = sorted(range(len(rows)), key=lambda i: (rows[i]["in_utc"], rows[i]["side"]))
    out = WORK if n else TAB
    for name, head, data in (("dride60_scenes.csv", RULE + "\n" + STATE_COLS, rows), ("dride60_result.csv", RESULT, results)):
        with open(out / name, "w", encoding="utf-8") as fh:
            fh.write(head + "\n")
            pd.DataFrame([data[i] for i in order]).to_csv(fh, index=False)
    d = pd.DataFrame(rows)
    rr = pd.to_numeric(d.rr, errors="coerce")
    print("scenes", len(d), "side", d.side.value_counts().to_dict(), "year", d.in_utc.dt.year.value_counts().sort_index().to_dict())
    print("rr<2", int((rr < 2).sum()), "rr>=2", int((rr >= 2).sum()), "entry_beyond_stop", int((d.status != "ok").sum()),
          "warmup_gap", int(d.warmup_gap.sum()), f"{time.time() - t0:.1f}s", out)


if __name__ == "__main__":
    main()
