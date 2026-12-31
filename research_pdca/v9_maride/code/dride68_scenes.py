"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride67 の state=入る 66 行で、損切りだけを 3 通りにする。結果は別の表に書き、画面に出さない。
  python -B research_pdca/v9_maride/code/dride68_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS = sc.PIP, sc.EPS
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. rows: dride67_scenes.csv state=入る (dride67 columns kept; entry, entry price, target, 10-day life unchanged). Only the stop differs.
# stop_A = dride67 stop (end of touch..entry bars -/+ 1 pip). stop_B = box edge -/+ atr5_pips (BUY box_top - atr5, SELL box_bot + atr5; atr5_pips as written, 0.1 pip), but never closer to the entry than A.
# stop_C = dride60 method moved to the entry: low (SELL high) of the last 12 completed 5m bars ending with the entry bar, minus (SELL plus) the spread of the last 1m before in_utc_new. It can be closer than A.
# R_X = |in_price - stop_X| pips. rr_X = (target - in_price) / R_X in trade direction. state_X: rr_X < 2 -> 2倍に足りない (that option is not entered; stop/target not moved)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# one row per dride68_scenes.csv row; per option X in A, B, C: reason_X, pips_X, minutes_X, mfe_over_R_X (dride60_scenes.outcome: BUY on Bid, SELL on Ask; stop first then target; else 10 days / data_end). reason rr_under_2 = not entered."""


def main():
    d = pd.read_csv(sc.TAB / "dride67_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc_new"])
    d = d[d.state == "入る"].sort_values(["in_utc_new", "side"]).reset_index(drop=True)
    assert len(d) == 66
    old67 = pd.read_csv(sc.TAB / "dride67_result.csv", comment="#", parse_dates=["in_utc_new"]).set_index(["side", "in_utc_new"])
    m1, _ = sc.load()
    bars = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        bars[side] = (one, one.resample("5min").agg(sc.AGG).dropna())
    rows, res = [], []
    for q in d.to_dict("records"):
        sg = 1 if q["side"] == "BUY" else -1
        one, f5 = bars[q["side"]]
        t, price = q["in_utc_new"], q["in_price"]
        last1 = m1.index[m1.index.searchsorted(t) - 1]
        spread = float(m1.AskClose.at[last1] - m1.BidClose.at[last1])
        n5 = f5.index.searchsorted(t - sc.FIVE, side="right")
        w = f5.iloc[n5 - 12:n5]
        a = q["stop"]
        edge = q["box_top"] if sg > 0 else q["box_bot"]
        b = edge - sg * q["atr5_pips"] * PIP
        b = min(a, b) if sg > 0 else max(a, b)
        c = float(w.Low.min()) - spread if sg > 0 else float(w.High.max()) + spread
        r, o = dict(q), dict(side=q["side"], in_utc_new=t)
        for x, stop in (("A", a), ("B", b), ("C", c)):
            R = sg * (price - stop)
            assert R > 0
            rr = sg * (q["target"] - price) / R
            ok = rr >= 2 - EPS
            r.update({f"stop_{x}": round(stop, 5), f"R_{x}": round(float(R / PIP), 1), f"rr_{x}": round(float(rr), 2),
                      f"state_{x}": "入る" if ok else "2倍に足りない"})
            out = sc.outcome(dict(side=q["side"], in_utc=t, status="ok", in_price=price, stop=r[f"stop_{x}"],
                                  target=q["target"]), one) if ok else dict(reason="rr_under_2", pips="", minutes="", mfe_over_R="")
            o.update({f"{k}_{x}": out[k] for k in ("reason", "pips", "minutes", "mfe_over_R")})
        old = old67.loc[(q["side"], t)]
        assert o["reason_A"] == old.reason and o["minutes_A"] == old.minutes and abs(o["pips_A"] - old.pips) < .02
        rows.append(r)
        res.append(o)
    t = pd.DataFrame(rows)
    for name, head, f in (("dride68_scenes.csv", NOTE, t), ("dride68_result.csv", RESULT, pd.DataFrame(res))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(head + "\n")
            f.to_csv(fh, index=False)
    print(len(t))
    for x in "ABC":
        print(x, "R med", t[f"R_{x}"].median(), "min", t[f"R_{x}"].min(), "max", t[f"R_{x}"].max(), "rr med", t[f"rr_{x}"].median(),
              "short", int((t[f"state_{x}"] != "入る").sum()))
    sg = t.side.map({"BUY": 1, "SELL": -1})
    print("B same as A", int((abs(t.stop_B - t.stop_A) < 1e-9).sum()), "C same as A", int((abs(t.stop_C - t.stop_A) < 1e-9).sum()),
          "C closer than A", int((sg * (t.stop_C - t.stop_A) > 1e-9).sum()))


if __name__ == "__main__":
    main()
