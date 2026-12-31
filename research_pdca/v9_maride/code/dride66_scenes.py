"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride60 の 2 倍以上 91 場面で、抜けた後の最初の押し(5 分 20 本平均に触れて戻る)で入る。結果は別の表に書き、画面に出さない。
  python -B research_pdca/v9_maride/code/dride66_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

WAIT = pd.Timedelta("6h")
PIP, EPS = sc.PIP, sc.EPS
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. rows: the 91 dride60 scenes with status=ok and rr>=2 (signal unchanged). BUY below; SELL mirrored (SELL bars = Ask, entry = Bid).
# wait: 5m Bid bars starting at or after signal_utc and ending within 6 hours of it. SMA20 of 5m closes including the bar itself.
# touch: first bar with low <= SMA20. entry: first bar AFTER the touch bar with close > open and close > SMA20; price = Ask close of its last 1m; in_utc_new = bar end.
# state 箱の反対を越えた: a close below box_bot before the entry. state 起きない: no touch+entry within 6 hours. state 2倍に足りない: rr < 2 (not entered; stop/target not moved). state 入る: the rest.
# stop = lowest low from the touch bar through the entry bar - 1 pip. target = dride60 target. life 10 days. minutes_from_signal = in_utc_new - signal_utc.
# pull_depth_pips: highest high from the signal bar start through the touch bar, minus the lowest low from the touch bar through the entry bar. box_dist_atr / stretch_m5: copied from dride65_cols.csv (values at the ORIGINAL dride60 entry)."""
RESULT = """# experiment only / not traded / AI-assumed. RESULTS: do not open before the pictures are judged. state=入る rows of dride66_scenes.csv. No totals.
# Same rules as dride60_result.csv (dride60_scenes.outcome): from the 1m bar at in_utc_new, BUY on Bid, SELL on Ask; stop first then target, fill at level; else after 10 days (life_end) or data_end. minutes from in_utc_new."""


def scenes():
    d = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = d[(d.status == "ok") & (d.rr >= 2)].sort_values(["in_utc", "side"]).reset_index(drop=True)
    assert len(d) == 91
    c = pd.read_csv(sc.TAB / "dride65_cols.csv", comment="#", parse_dates=["in_utc"])
    return d.merge(c[["side", "in_utc", "box_dist_atr", "stretch_m5"]], on=["side", "in_utc"], how="left", validate="one_to_one")


def find(q, m5, ask, bid):
    sg = 1 if q.side == "BUY" else -1
    r = dict(side=q.side, signal_utc=q.signal_utc, state="起きない", in_utc_new="", in_price="", stop="", target=q.target,
             R_pips="", rr="", minutes_from_signal="", box_dist_atr=q.box_dist_atr, stretch_m5=q.stretch_m5, pull_depth_pips="")
    other = q.box_bot if sg > 0 else q.box_top
    a = m5.index.searchsorted(q.signal_utc)
    z = m5.index.searchsorted(q.signal_utc + WAIT - sc.FIVE, side="right")
    near = (m5.Low if sg > 0 else m5.High).to_numpy()
    far = (m5.High if sg > 0 else m5.Low).to_numpy()
    op, cl, sma = m5.Open.to_numpy(), m5.Close.to_numpy(), m5.sma.to_numpy()
    touch = None
    for j in range(a, z):
        if sg * (cl[j] - other) < -EPS:
            r["state"] = "箱の反対を越えた"
            break
        if touch is None:
            if sg * (near[j] - sma[j]) <= EPS:
                touch = j
            continue
        if sg * (cl[j] - op[j]) > EPS and sg * (cl[j] - sma[j]) > EPS:
            end = m5.index[j] + sc.FIVE
            last1 = bid.index[bid.index.searchsorted(end) - 1]
            price = float(ask.at[last1] if sg > 0 else bid.at[last1])
            worst = float((near[touch:j + 1] * sg).min() * sg)
            stop = worst - sg * PIP
            R = sg * (price - stop)
            assert R > 0
            rr = sg * (q.target - price) / R
            b = m5.index.searchsorted(q.signal_utc - sc.H)
            peak = float((far[b:touch + 1] * sg).max() * sg)
            r.update(state="入る" if rr >= 2 - EPS else "2倍に足りない", in_utc_new=end, in_price=round(price, 5),
                     stop=round(stop, 5), R_pips=round(float(R / PIP), 1), rr=round(float(rr), 2),
                     minutes_from_signal=int((end - q.signal_utc) / sc.M),
                     pull_depth_pips=round(float(sg * (peak - worst) / PIP), 1) + 0.0)
            break
    return r


def load_bars():
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    fr = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        m5 = one.resample("5min").agg(sc.AGG).dropna()
        m5["sma"] = m5.Close.rolling(20).mean()
        fr[side] = (one, m5)
    return m1, old, fr


def main():
    m1, _, fr = load_bars()
    rows, res = [], []
    for q in scenes().itertuples(index=False):
        one, m5 = fr[q.side]
        r = find(q, m5, m1.AskClose, m1.BidClose)
        rows.append(r)
        if r["state"] == "入る":
            o = sc.outcome(dict(side=q.side, in_utc=r["in_utc_new"], status="ok", in_price=r["in_price"],
                                stop=r["stop"], target=r["target"]), one)
            o["in_utc_new"] = o.pop("in_utc")
            res.append(o)
    t = pd.DataFrame(rows)
    with open(sc.TAB / "dride66_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        t.to_csv(fh, index=False)
    with open(sc.TAB / "dride66_result.csv", "w", encoding="utf-8") as fh:
        fh.write(RESULT + "\n")
        pd.DataFrame(res)[["side", "in_utc_new", "reason", "pips", "minutes", "mfe_over_R"]].to_csv(fh, index=False)
    e = t[t.state == "入る"]
    print(t.state.value_counts().to_dict())
    for c in ("R_pips", "rr"):
        print(c, "median entered", pd.to_numeric(e[c]).median(), "| all with an entry bar", pd.to_numeric(t[c], errors="coerce").median())


if __name__ == "__main__":
    main()
