"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride70 の 206 行から絵にした 48 回を除き、上の足が両方とも抜けの向き側の行を取る。結果は別の表に書き、画面に出さない。
  python -B research_pdca/v9_maride/code/dride71_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, M = sc.PIP, sc.M
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. Target group of this round (not a stop rule): dride70_scenes.csv rows not in dride70_key.csv, state != entry_beyond_stop,
# h4_side==1 and h4_slope_pips>0 and h1_side==1 and h1_slope_pips>0 (as in dride69_cols: "+" = breakout direction, the slopes are sign-flipped for SELL).
# columns = dride70_scenes.csv + t2 = in_price + side * 2 * R (R taken as at least its 0.1-pip rounding so that scripts/picture_gate does not fail on rounding). target/rr = the original 4h-30-bar end (tfar)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# 1m from in_utc, BUY Bid / SELL Ask; stop first then target; 10 days (dride60_scenes.outcome). a_ = all out at t2. b_ = all out at tfar (only state ok, i.e. rr>=2; else blank).
# min_to_1R / mae_over_R: over the bars of the a_ holding period; the stop bar counts for adverse but not for favourable (stop first). min_to_1R blank = not reached."""


def select():
    t = pd.read_csv(sc.TAB / "dride70_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    k = pd.read_csv(sc.TAB / "dride70_key.csv", comment="#", parse_dates=["in_utc"])
    seen = set(zip(k.side, k.in_utc))
    assert len(seen) == 48
    t = t[[(a, b) not in seen for a, b in zip(t.side, t.in_utc)]]
    t = t[(t.state != "entry_beyond_stop") & (t.h4_side == 1) & (t.h4_slope_pips > 0) & (t.h1_side == 1) & (t.h1_slope_pips > 0)]
    t = t.sort_values(["in_utc", "side"]).reset_index(drop=True)
    sg = np.where(t.side == "BUY", 1, -1)
    R = sg * (t.in_price - t.stop)
    t["t2"] = (t.in_price + sg * 2 * np.maximum(R, (R / PIP).round(1) * PIP)).round(5)
    return t


def main():
    t = select()
    m1, _ = sc.load()
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    res = []
    for q in t.to_dict("records"):
        sg = 1 if q["side"] == "BUY" else -1
        base = dict(q, status="ok")
        a = sc.outcome(dict(base, target=q["t2"]), one[q["side"]])
        b = sc.outcome(base, one[q["side"]]) if q["state"] == "ok" else dict(reason="", pips="", mfe_over_R="")
        e, stop = q["in_price"], q["stop"]
        R = sg * (e - stop)
        d = one[q["side"]]
        w = d.iloc[d.index.searchsorted(q["in_utc"]):d.index.searchsorted(a["out_utc"], side="right")]
        fav = (w.High if sg > 0 else w.Low).to_numpy()
        adv = (w.Low if sg > 0 else w.High).to_numpy()
        usable = fav[:-1] if a["reason"] == "stop" else fav
        hit = np.flatnonzero(sg * (usable - e) >= R - sc.EPS)
        res.append(dict(side=q["side"], in_utc=q["in_utc"], a_reason=a["reason"], a_pips=a["pips"], a_minutes=a["minutes"],
                        a_mfe_over_R=a["mfe_over_R"], b_reason=b["reason"], b_pips=b["pips"], b_mfe_over_R=b["mfe_over_R"],
                        min_to_1R=int((w.index[hit[0]] + M - q["in_utc"]) / M) if len(hit) else "",
                        mae_over_R=round(float(max((sg * (e - adv)).max(), 0) / R), 2)))
    for name, note, df in (("dride71_scenes.csv", NOTE, t), ("dride71_result.csv", RESULT, pd.DataFrame(res))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    print("rows", len(t), t.side.value_counts().to_dict(), "| state", t.state.value_counts().to_dict())


if __name__ == "__main__":
    main()
