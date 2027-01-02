"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
元の入る足の後、5 分・15 分の値段で降りる形(e5・e15)と、5 分待って入る形(w5)を列で並べる。どれも止める条件ではない。結果表は画面に出さない。
  python -B research_pdca/v9_maride/code/dride77_scenes.py"""
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import picture_gate  # noqa: E402

PIP, EPS, M = sc.PIP, sc.EPS, sc.M
NOTE = """# experiment only / not traded / AI-assumed. 77 original entries (dride74_scenes.csv). BUY Bid bars, SELL Ask bars. pips "+" = entry direction. No outcomes in this file.
# px5 / px15 = close of the 1m bar ENDING at in_utc+5 / +15. prog = px - in_price.
# w5: enter at the +5 close only if px5 is at or beyond in_price (the original price incl. spread) and neither stop nor t2 was touched in the 5 minutes. w5_price = px5 plus spread (BUY Ask, SELL Bid).
# stop and t2 stay fixed. w5_state: 入る (gain >= 2 x risk, scripts/picture_gate) / 見送り (less than 2x) / 入らない / 入らない(待つ間に損切りか利確に届いた)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# a = 2R(t2) or stop, 10 days, 1m from in_utc, stop first. e5 / e15 = as a, but if still open at +5 / +15 and the close is more than 3 pips / more than 0 pips against in_price, exit at that close (reason cut).
# w5 = from in_utc+5 at w5_price with the same stop and t2. Filled for BOTH 入る and 見送り (record only; see w5_state). pips from w5_price, minutes from in_utc+5."""


def main():
    d = pd.read_csv(sc.TAB / "dride74_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    assert len(d) == 77
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    rows, res = [], []
    for q in d.to_dict("records"):
        s = q["side"]
        sg = 1 if s == "BUY" else -1
        px = one[s]
        t, price, stop, t2 = q["in_utc"], q["in_price"], q["stop"], q["t2"]
        a = sc.outcome(dict(side=s, in_utc=t, status="ok", in_price=price, stop=stop, target=t2), px)
        done5 = a["reason"] in ("stop", "target") and a["out_utc"] < t + 5 * M
        last = {n: px.index[px.index.searchsorted(t + n * M) - 1] for n in (5, 15)}
        c = {n: float(px.Close.at[last[n]]) for n in (5, 15)}
        row = dict(side=s, signal_utc=q["signal_utc"], in_utc=t, in_price=price, stop=stop, t2=t2, R_pips=q["R_pips"], line=q["line"],
                   box_top=q["box_top"], box_bot=q["box_bot"], px5=c[5], prog5_pips=round(sg * (c[5] - price) / PIP, 1) + 0.0,
                   px15=c[15], prog15_pips=round(sg * (c[15] - price) / PIP, 1) + 0.0,
                   w5_price="", w5_risk_pips="", w5_gain_pips="", w5_rr="", w5_state="入らない")
        out = dict(side=s, in_utc=t, a_reason=a["reason"], a_pips=a["pips"], a_minutes=a["minutes"])
        for n, limit in ((5, .03), (15, 0.0)):
            done = a["reason"] in ("stop", "target") and a["out_utc"] < t + n * M
            if not done and sg * (c[n] - price) < -limit - EPS:
                out.update({f"e{n}_reason": "cut", f"e{n}_pips": round(sg * (c[n] - price) / PIP, 2), f"e{n}_minutes": n})
            else:
                out.update({f"e{n}_reason": a["reason"], f"e{n}_pips": a["pips"], f"e{n}_minutes": a["minutes"]})
        out.update(w5_reason="", w5_pips="", w5_minutes="")
        if done5:
            row["w5_state"] = "入らない(待つ間に損切りか利確に届いた)"
        elif sg * (c[5] - price) >= -EPS:
            sp = float(m1.AskClose.at[last[5]] - m1.BidClose.at[last[5]])
            w = round(c[5] + sg * sp, 5)
            ok, risk, gain, rr = picture_gate.check(sg, w, stop, t2)
            row.update(w5_price=w, w5_risk_pips=risk, w5_gain_pips=gain, w5_rr=round(rr, 3), w5_state="入る" if ok else "見送り")
            if gain > 0:
                b = sc.outcome(dict(side=s, in_utc=t + 5 * M, status="ok", in_price=w, stop=stop, target=t2), px)
                out.update(w5_reason=b["reason"], w5_pips=b["pips"], w5_minutes=b["minutes"])
            else:
                out["w5_reason"] = "no_target"
        rows.append(row)
        res.append(out)
    ref = pd.read_csv(sc.TAB / "dride74_result.csv", comment="#", parse_dates=["in_utc"])
    r = pd.DataFrame(res)
    j = r.merge(ref[["side", "in_utc", "a_reason", "a_pips", "a_minutes"]], on=["side", "in_utc"], suffixes=("", "_74"))
    same = len(j) == 77 and (j.a_reason == j.a_reason_74).all() and np.allclose(j.a_pips, j.a_pips_74) and (j.a_minutes == j.a_minutes_74).all()
    for name, note, df in (("dride77_scenes.csv", NOTE, pd.DataFrame(rows)), ("dride77_result.csv", RESULT, r)):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    print("a matches dride74:", bool(same), "| w5_state", dict(Counter(x["w5_state"] for x in rows)))


if __name__ == "__main__":
    main()
