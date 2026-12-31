"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride60 の rr>=2 の 91 場面で、横ばいの端まで戻って来て止まったのを確かめてから入る所を作る。結果は作らない・読まない。
  python -B research_pdca/v9_maride/code/dride62b_table.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS = sc.PIP, sc.EPS
WAIT = pd.Timedelta("12h")

NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. ENTRY POINTS ONLY: no outcome columns, nothing after the new entry is used or written.
# rows: the 91 rows of dride60_scenes.csv with status=ok and rr>=2. BUY uses Bid 5m bars, SELL Ask (below is BUY; SELL mirrored). Box = box_bot..box_top of the scene.
# wait: clock-aligned 5m bars starting at or after signal_utc (end of the signal 60m bar) and ending within 12 hours of it.
# retest: first bar whose low <= box_top + 2 pips. retest_utc = END of that bar.
# left_first (record only, not a filter): 1 if a 5m close >= box_top + 0.25 x ATR14(4h) (recomputed as in dride60 at signal_utc) occurred in the waited bars BEFORE the retest bar (without a retest: all waited bars until the state was decided). left_max_pips: farthest such close from box_top in pips (negative = never closed above box_top; blank = retest on the first waited bar).
# tiny_stop: 1 if R_pips_new < 5.
# cancel (state 取り消し): a 5m close below box_bot while waiting (also after the retest, before the confirmation). state 戻らずに行った: the target was touched before the retest (same bar counts here). state 戻らない: no retest within 12 hours.
# confirm: first bar AFTER the retest bar whose close > the high of the previous 5m bar and whose own low is not a new low since the retest (it comes after the lowest point). state 入る. state 確かめなし (added by me): retest but no confirmation within 12 hours.
# in_utc_new = END of the confirming bar; in_price_new = its Bid close + spread (AskClose-BidClose of its last 1m), as dride60. stop_new = lowest low of the bars from the retest bar through the confirming bar, minus that spread. target = dride60 target (unchanged).
# R_pips_new = |in_price_new - stop_new|. rr_new = (target - in_price_new) / R (trade direction). price_diff_pips: trade-direction (old in_price - new), + = the new entry is better. wait_minutes: in_utc_new - signal_utc.
# retest_depth_pips: from box_top down to the lowest low from the retest bar to the decision bar (+ = went below box_top into / through the box; negative = stopped above it). Blank without a retest."""


def scenes():
    d = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = d[(d.status == "ok") & (d.rr >= 2)].sort_values(["in_utc", "side"]).reset_index(drop=True)
    assert len(d) == 91
    return d


def find(q, one, f5, atr, spread):
    sg = 1 if q.side == "BUY" else -1
    r = dict(side=q.side, signal_utc=q.signal_utc, in_utc=q.in_utc, in_price=q.in_price, state="", retest_utc="",
             wait_minutes="", in_utc_new="", in_price_new="", stop_new="", R_pips_new="", rr_new="",
             price_diff_pips="", retest_depth_pips="", left_first=0, left_max_pips="", tiny_stop="")
    away = []
    edge = q.box_top if sg > 0 else q.box_bot      # 抜けた側の端
    other = q.box_bot if sg > 0 else q.box_top
    a = f5.index.searchsorted(q.signal_utc)
    z = f5.index.searchsorted(q.signal_utc + WAIT - sc.FIVE, side="right")
    near = (f5.Low if sg > 0 else f5.High).to_numpy()
    far = (f5.High if sg > 0 else f5.Low).to_numpy()
    cl = f5.Close.to_numpy()
    rt = None
    for j in range(a, z):
        if rt is None and sg * (far[j] - q.target) >= -EPS:
            r["state"] = "戻らずに行った"
            break
        first = rt is None and sg * (near[j] - edge) <= 2 * PIP + EPS
        if first:
            rt = j
            r["retest_utc"] = f5.index[j] + sc.FIVE
        if rt is None:
            away.append(sg * (cl[j] - edge))
        if rt is not None:
            worst = (near[rt:j + 1] * sg).min() * sg
            r["retest_depth_pips"] = round(float(sg * (edge - worst) / PIP), 1) + 0.0
        if sg * (cl[j] - other) < -EPS:
            r["state"] = "取り消し"
            break
        if rt is not None and j > rt and sg * (cl[j] - far[j - 1]) > EPS:
            before = (near[rt:j] * sg).min() * sg
            if sg * (near[j] - before) >= -EPS:
                end = f5.index[j] + sc.FIVE
                last1 = one.index[one.index.searchsorted(end) - 1]
                sp = float(spread.at[last1])
                price = float(cl[j]) + sg * sp
                stop = float(worst) - sg * sp
                R = sg * (price - stop)
                assert R > 0
                r.update(state="入る", wait_minutes=int((end - q.signal_utc) / sc.M), in_utc_new=end,
                         in_price_new=round(price, 5), stop_new=round(stop, 5), R_pips_new=round(float(R / PIP), 1),
                         rr_new=round(float(sg * (q.target - price) / R), 2),
                         price_diff_pips=round(float(sg * (q.in_price - price) / PIP), 1) + 0.0)
                break
    if away:
        r["left_first"] = int(max(away) >= .25 * atr - EPS)
        r["left_max_pips"] = round(float(max(away) / PIP), 1) + 0.0
    if r["state"] == "入る":
        r["tiny_stop"] = int(r["R_pips_new"] < 5)
    if not r["state"]:
        r["state"] = "戻らない" if rt is None else "確かめなし"
    return r


def main():
    d = scenes()
    main_, old = sc.load()
    spread = main_.AskClose - main_.BidClose
    fr = {side: sc.frames(main_, old, side) for side in ("BUY", "SELL")}
    rows = []
    for q in d.itertuples(index=False):
        one, f4, _, _, f5 = fr[q.side]
        p = (f4.index + sc.H4).searchsorted(q.signal_utc, side="right") - 1
        atr = float(f4.atr.iat[p])
        # 確かめ: 場面の表の値を同じ計算で出せる
        h1 = one.Close.loc[q.signal_utc - sc.H:q.signal_utc - sc.M]
        assert abs((1 if q.side == "BUY" else -1) * (h1.iat[-1] - f4.sma.iat[p]) / atr - q.h4_dist_atr) < 2e-3
        rows.append(find(q, one, f5, atr, spread))
    with open(sc.TAB / "dride62b_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    t = pd.DataFrame(rows)
    e = t[t.state == "入る"]
    R = pd.to_numeric(e.R_pips_new).sort_values()
    print("rows", len(t), t.state.value_counts().to_dict())
    pdf = pd.to_numeric(e.price_diff_pips)
    print("left_first all", int(t.left_first.sum()), "entered", int(e.left_first.sum()), "tiny", int(pd.to_numeric(e.tiny_stop).sum()),
          "diff +", int((pdf > 0).sum()), "-", int((pdf < 0).sum()), "0", int((pdf == 0).sum()))
    print("R smallest", R.head(3).tolist(), "largest", R.tail(3).tolist()[::-1], "rr_new<2", int((pd.to_numeric(e.rr_new) < 2).sum()))


if __name__ == "__main__":
    main()
