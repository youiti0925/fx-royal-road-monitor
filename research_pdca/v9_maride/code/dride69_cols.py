"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。列の決め方も降り方も全部 AI の仮の決め方。
dride61 の 91 回(dride60 の入り方のまま)に、入る時より前の足だけで数字の列を付ける。降り方の結果は別の表。どちらも勝ち負けは画面に出さない。
  python -B research_pdca/v9_maride/code/dride69_cols.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, H, H4, M = sc.PIP, sc.EPS, sc.H, sc.H4, sc.M
NEWS = sc.ROOT / "research_pdca/news_surprise/data/events.csv"
NOTE = """# experiment only / not traded. ALL DEFINITIONS ARE AI-ASSUMED. No outcome columns. rows: the 91 trades of dride61_trades.csv (dride60 entry unchanged).
# Only bars closed by in_utc (news: scheduled release time only). BUY Bid bars, SELL Ask. "+" = breakout direction. ATR = mean true range of the last 14 closed bars. 60m ATR / SMA include the signal bar.
# h4_side: last closed 4h close beyond 4h SMA20 on the breakout side. h4_slope_pips: 4h SMA20 now - 5 bars ago. h4_recent_against: in the last 12 4h bars, largest High(i)->Low(j) fall (SELL: Low->High rise), j later than i; the same bar counts only if it closed against. _atr = / 4h ATR14.
# h1_slope_pips: 60m SMA20 now - 5 bars ago. h1_side: in_price beyond 60m SMA20. base_hours: consecutive 60m closes, going back from the bar BEFORE the signal bar, within [box edge - 1.5 ATR, box edge] (edge = box_top BUY / box_bot SELL, mirrored).
# box_range_atr: (box_top - box_bot) / 60m ATR. h1_chop: changes of sign of (close - SMA20) among the last 24 closed 60m bars. range_pos: in_price inside high-low of the last 120 closed 4h bars (= the "20 days" of the pictures), 1 = far end in the breakout direction; can leave 0..1.
# break_bar_atr: signal 60m range / 60m ATR. break_close_pips: signal close beyond the box edge. news_min: release time - in_utc in minutes (+ = still to come), nearest release within +-60; every release in events.csv (CPI, jobs, FOMC, ISM, retail); news_kind = its kind. 2022-11 FOMC moved from 11-01 to 11-02. hour_utc, weekday (0 = Monday): of in_utc."""
EXITS = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# dride60 entry and stop. 1m bars from in_utc, BUY Bid / SELL Ask; stop before target inside one bar; fills at the level; 10 days, then last close (life_end) or data_end.
# a: as is. b: all out at 2R. c: all out at 3R (replaces the target even if the target is nearer). d: half out at 2R, rest: stop to entry price, original target. e: after 1R in favour, stop to entry price, original target.
# d, e: the moved stop works from the NEXT 1m bar; the trigger bar can still reach the original target. pips_d = mean of the two halves. minutes_x = to the last exit."""


def news_table():
    if not NEWS.exists():
        return None
    e = pd.read_csv(NEWS)
    bad = (e.kind == "FOMC") & (e.date == "2022-11-01")
    assert bad.sum() == 1
    e.loc[bad, "date"] = "2022-11-02"
    t = pd.to_datetime(e.date + " " + e.ny_time).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    return e.assign(utc=t)[["utc", "kind"]]


def cols(q, f4, h1, news):
    sg = 1 if q["side"] == "BUY" else -1
    t, price = q["in_utc"], q["in_price"]
    p = f4.index.searchsorted(t - H4, side="right") - 1
    n = h1.index.searchsorted(t - H, side="right") - 1
    s = h1.index.searchsorted(q["signal_utc"] - H)
    assert h1.index[s] == q["signal_utc"] - H and s <= n and f4.index[p] + H4 <= t
    edge = q["box_top"] if sg > 0 else q["box_bot"]
    a4, a1 = f4.atr.iat[p], h1.atr.iat[n]
    w = f4.iloc[p - 11:p + 1]
    near, far = (w.High, w.Low) if sg > 0 else (w.Low, w.High)
    near, far, op, cl = near.to_numpy(), far.to_numpy(), w.Open.to_numpy(), w.Close.to_numpy()
    against = max([0.0] + [sg * (near[i] - far[j]) for j in range(12) for i in range(j + 1)
                           if i < j or sg * (cl[j] - op[j]) < 0])
    base = 0
    while -EPS <= sg * (edge - h1.Close.iat[s - 1 - base]) <= 1.5 * a1 + EPS:
        base += 1
    d = np.sign((h1.Close - h1.sma).iloc[n - 23:n + 1].to_numpy())
    d = d[d != 0]
    r = f4.iloc[p - 119:p + 1]
    lo, hi = r.Low.min(), r.High.max()
    news_min, news_kind = "", ""
    if news is not None:
        gap = (news.utc - t) / M
        near_i = gap[gap.abs() <= 60]
        if len(near_i):
            i = near_i.abs().idxmin()
            news_min, news_kind = int(gap[i]), news.kind[i]
    return dict(side=q["side"], in_utc=t,
                h4_side=int(sg * (f4.Close.iat[p] - f4.sma.iat[p]) > EPS),
                h4_slope_pips=round(float(sg * (f4.sma.iat[p] - f4.sma.iat[p - 5]) / PIP), 1),
                h4_recent_against_pips=round(float(against / PIP), 1), h4_recent_against_atr=round(float(against / a4), 2),
                h1_slope_pips=round(float(sg * (h1.sma.iat[n] - h1.sma.iat[n - 5]) / PIP), 1),
                h1_side=int(sg * (price - h1.sma.iat[n]) > EPS), base_hours=base,
                box_range_atr=round(float((q["box_top"] - q["box_bot"]) / a1), 2),
                h1_chop=int((d[1:] != d[:-1]).sum()),
                range_pos=round(float((price - lo) / (hi - lo) if sg > 0 else (hi - price) / (hi - lo)), 3),
                break_bar_atr=round(float((h1.High.iat[s] - h1.Low.iat[s]) / a1), 2),
                break_close_pips=round(float(sg * (h1.Close.iat[s] - edge) / PIP), 1),
                news_min=news_min, news_kind=news_kind, hour_utc=t.hour, weekday=t.dayofweek)


def move_stop(q, one, trigger_r, half):
    """d (half=True) and e: -> (reason, pips, minutes)"""
    sg = 1 if q["side"] == "BUY" else -1
    e, stop, tgt, t = q["in_price"], q["stop"], q["target"], q["in_utc"]
    R = sg * (e - stop)
    first = sc.outcome(dict(q, status="ok", target=e + sg * trigger_r * R), one)
    if first["reason"] != "target":
        return first["reason"], first["pips"], first["minutes"]
    life = t + pd.Timedelta("10D")
    w = one.iloc[one.index.searchsorted(first["out_utc"]):one.index.searchsorted(life)]
    fav = (w.High if sg > 0 else w.Low).to_numpy()
    adv = (w.Low if sg > 0 else w.High).to_numpy()
    ht = sg * (fav - tgt) >= -EPS
    hs = sg * (adv - e) <= EPS
    hs[0] = False
    hit = np.flatnonzero(hs | ht)
    if len(hit):
        j = int(hit[0])
        why, px = ("be", e) if hs[j] else ("target", tgt)
    else:
        j, px = len(w) - 1, float(w.Close.iat[-1])
        why = "life_end" if life <= sc.END else "data_end"
    rest = float(sg * (px - e) / PIP)
    pips = (first["pips"] + rest) / 2 if half else rest
    label = ("half+" if half else "moved+") + why
    return label, round(pips, 2) + 0.0, int((w.index[j] + M - t) / M)


def main():
    trades = pd.read_csv(sc.TAB / "dride61_trades.csv", comment="#", parse_dates=["in_utc"],
                         usecols=["side", "in_utc", "reason", "pips", "minutes"])
    sce = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = trades[["side", "in_utc"]].merge(sce, on=["side", "in_utc"], how="left", validate="one_to_one")
    assert len(d) == 91 and d.in_price.notna().all()
    m1, old = sc.load()
    news = news_table()
    fr = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        f4 = sc.frames(m1, old, side)[1]
        h1 = one.resample("60min").agg(sc.AGG).dropna()
        h1["sma"] = h1.Close.rolling(20).mean()
        pc = h1.Close.shift()
        h1["atr"] = (np.maximum(h1.High, pc) - np.minimum(h1.Low, pc)).rolling(14).mean()
        fr[side] = (one, f4, h1)
    rows, ex = [], []
    for q, ref in zip(d.to_dict("records"), trades.itertuples(index=False)):
        one, f4, h1 = fr[q["side"]]
        rows.append(cols(q, f4, h1, news))
        sg = 1 if q["side"] == "BUY" else -1
        R = sg * (q["in_price"] - q["stop"])
        r = dict(side=q["side"], in_utc=q["in_utc"])
        for x, target in (("a", q["target"]), ("b", q["in_price"] + sg * 2 * R), ("c", q["in_price"] + sg * 3 * R)):
            o = sc.outcome(dict(q, status="ok", target=target), one)
            r.update({f"reason_{x}": o["reason"], f"pips_{x}": o["pips"], f"minutes_{x}": o["minutes"]})
        assert r["reason_a"] == ref.reason and r["minutes_a"] == ref.minutes and abs(r["pips_a"] - ref.pips) < .02
        for x, trig, half in (("d", 2, True), ("e", 1, False)):
            r[f"reason_{x}"], r[f"pips_{x}"], r[f"minutes_{x}"] = move_stop(q, one, trig, half)
        ex.append(r)
    t = pd.DataFrame(rows)
    for name, head, f in (("dride69_cols.csv", NOTE, t), ("dride69_exits.csv", EXITS, pd.DataFrame(ex))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(head + "\n")
            f.to_csv(fh, index=False)
    print("rows", len(t), "a matches dride61: all", len(ex), "| news file", news is not None, "| rr<3 rows", int((d.rr < 3).sum()))
    for c in t.columns[2:]:
        v = t[c].replace("", np.nan)
        if c == "news_kind":
            print(c, "blank", int(v.isna().sum()), v.value_counts().to_dict())
            continue
        v = pd.to_numeric(v)
        print(c, "min", v.min(), "med", round(float(v.median()), 3), "max", v.max(), "blank", int(v.isna().sum()),
              ("ones " + str(int((v == 1).sum()))) if c in ("h4_side", "h1_side") else "")


if __name__ == "__main__":
    main()
