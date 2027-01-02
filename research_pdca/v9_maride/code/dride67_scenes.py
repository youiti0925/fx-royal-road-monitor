"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride60 の 2 倍以上 91 場面で、値段が抜けた箱の端まで戻ってから入る。結果は別の表に書き、画面に出さない。
  python -B research_pdca/v9_maride/code/dride67_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride66_scenes as s66  # noqa: E402

PIP, EPS = sc.PIP, sc.EPS
TOL = 2 * PIP
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. rows: the 91 dride60 scenes with status=ok and rr>=2 (signal unchanged). BUY below; SELL mirrored (SELL bars = Ask, entry = Bid).
# wait: 5m bars starting at or after signal_utc and ending within 6 hours of it. touch: first bar with low <= box_top + 2 pips. entry: first bar from the touch bar (inclusive) with close > open and close > box_top; price = Ask close of its last 1m; in_utc_new = bar end.
# state 箱の反対を越えた: a 5m close below box_bot before the entry. state 起きない: no entry within 6 hours. state 2倍に足りない: rr < 2 (not entered; stop/target not moved). state 入る: the rest.
# stop = lowest low from the touch bar through the entry bar - 1 pip. target = dride60 target. life 10 days.
# box_top / box_bot: the real box prices (not mirrored). touch_depth_pips: lowest low(touch..entry) - box_top (negative = inside the box). run_after_break_pips: highest high(signal bar start..touch bar) - box_top. (SELL: mirrored from box_bot.)
# atr5_pips: mean true range of the last 14 completed 5m bars at entry. R_over_atr5 = R_pips / atr5_pips. box_dist_atr: from dride65_cols.csv (value at the ORIGINAL dride60 entry)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. state=入る rows of dride67_scenes.csv. No totals.
# Same columns and rules as dride66_result.csv (dride60_scenes.outcome): BUY on Bid, SELL on Ask; stop first then target; else 10 days or data_end."""


def find(q, m5, ask, bid):
    """returns (table row, start time of the touch bar or None)"""
    sg = 1 if q.side == "BUY" else -1
    r = dict(side=q.side, signal_utc=q.signal_utc, state="起きない", in_utc_new="", in_price="", stop="", target=q.target,
             R_pips="", rr="", minutes_from_signal="", box_top=q.box_top, box_bot=q.box_bot, touch_depth_pips="",
             atr5_pips="", R_over_atr5="", box_dist_atr=q.box_dist_atr, run_after_break_pips="")
    edge, other = (q.box_top, q.box_bot) if sg > 0 else (q.box_bot, q.box_top)
    a = m5.index.searchsorted(q.signal_utc)
    z = m5.index.searchsorted(q.signal_utc + s66.WAIT - sc.FIVE, side="right")
    near = (m5.Low if sg > 0 else m5.High).to_numpy()
    far = (m5.High if sg > 0 else m5.Low).to_numpy()
    op, cl = m5.Open.to_numpy(), m5.Close.to_numpy()
    touch = None
    for j in range(a, z):
        if sg * (cl[j] - other) < -EPS:
            r["state"] = "箱の反対を越えた"
            break
        if touch is None and sg * (near[j] - edge) <= TOL + EPS:
            touch = j
        if touch is None or not (sg * (cl[j] - op[j]) > EPS and sg * (cl[j] - edge) > EPS):
            continue
        end = m5.index[j] + sc.FIVE
        last1 = bid.index[bid.index.searchsorted(end) - 1]
        price = float(ask.at[last1] if sg > 0 else bid.at[last1])
        worst = float((near[touch:j + 1] * sg).min() * sg)
        stop = worst - sg * PIP
        R = sg * (price - stop)
        assert R > 0
        rr = sg * (q.target - price) / R
        h, lo, pc = m5.High.to_numpy()[j - 13:j + 1], m5.Low.to_numpy()[j - 13:j + 1], cl[j - 14:j]
        atr = float(np.maximum(h, pc).__sub__(np.minimum(lo, pc)).mean())
        b = m5.index.searchsorted(q.signal_utc - sc.H)
        peak = float((far[b:touch + 1] * sg).max() * sg)
        r.update(state="入る" if rr >= 2 - EPS else "2倍に足りない", in_utc_new=end, in_price=round(price, 5),
                 stop=round(stop, 5), R_pips=round(float(R / PIP), 1), rr=round(float(rr), 2),
                 minutes_from_signal=int((end - q.signal_utc) / sc.M),
                 touch_depth_pips=round(float(sg * (worst - edge) / PIP), 1) + 0.0,
                 atr5_pips=round(atr / PIP, 1), R_over_atr5=round(float(R / atr), 2),
                 run_after_break_pips=round(float(sg * (peak - edge) / PIP), 1) + 0.0)
        break
    return r, None if touch is None else m5.index[touch]


def main():
    m1, _, fr = s66.load_bars()
    rows, res = [], []
    for q in s66.scenes().itertuples(index=False):
        one, m5 = fr[q.side]
        r, _ = find(q, m5, m1.AskClose, m1.BidClose)
        rows.append(r)
        if r["state"] == "入る":
            o = sc.outcome(dict(side=q.side, in_utc=r["in_utc_new"], status="ok", in_price=r["in_price"],
                                stop=r["stop"], target=r["target"]), one)
            o["in_utc_new"] = o.pop("in_utc")
            res.append(o)
    t = pd.DataFrame(rows)
    with open(sc.TAB / "dride67_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        t.to_csv(fh, index=False)
    with open(sc.TAB / "dride67_result.csv", "w", encoding="utf-8") as fh:
        fh.write(RESULT + "\n")
        pd.DataFrame(res)[["side", "in_utc_new", "reason", "pips", "minutes", "mfe_over_R"]].to_csv(fh, index=False)
    e = t[t.state == "入る"]
    print(len(t), t.state.value_counts().to_dict())
    for c in ("R_pips", "rr", "R_over_atr5", "touch_depth_pips", "minutes_from_signal"):
        v = pd.to_numeric(e[c])
        print(c, "median", v.median(), "min", v.min(), "max", v.max())


if __name__ == "__main__":
    main()
