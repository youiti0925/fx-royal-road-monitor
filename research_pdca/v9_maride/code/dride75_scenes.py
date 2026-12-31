"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
抜けが続いたのを確かめてから入る。結果表は画面に出さない。
  python -B research_pdca/v9_maride/code/dride75_scenes.py"""
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.FIVE
NOTE = """# experiment only / not traded. ALL RULES AND NUMBERS ARE AI-ASSUMED (AI の仮の決め方). Pre-entry columns only. Scenes = dride74_scenes.csv (77). 5m bars BUY Bid, SELL Ask.
# ref = highest high (SELL lowest low) of the 5m bars from the breakout 60m bar start (signal_utc-1h) to the original entry. From the original in_utc: the first 5m bar ending by signal_utc+24h that
# either closes more than 3 pips back inside the box (state 先に箱へ戻った) or closes beyond ref (state 入った; in_utc = its end; price = close + spread). else 24時間越えなかった.
# stop = extreme of the last 6 5m bars incl. the entry bar, 1 pip outside. t2 = 2R. line_to_entry_pips / push_pips / stop_vs_line_pips "+" = breakout direction (stop_vs_line + = stop outside the box, - = inside the box).
# record only: stop_b = 1 pip behind the line (inside the box), R_b_pips, t2_b."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# a = 2R or stop, 10 days, 1m from in_utc, BUY Bid / SELL Ask, stop first. b = same entry with stop_b and t2_b. orig_a_pips = a of the original entry (dride74_result), also for rows not entered."""


def main():
    d = pd.read_csv(sc.TAB / "dride74_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    assert len(d) == 77
    ref74 = pd.read_csv(sc.TAB / "dride74_result.csv", comment="#", parse_dates=["in_utc"]).set_index(["side", "in_utc"]).a_pips
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    f5s = {s: one[s].resample("5min").agg(sc.AGG).dropna() for s in one}
    rows, res = [], []
    for q in d.to_dict("records"):
        s = q["side"]
        sg = 1 if s == "BUY" else -1
        f5, px = f5s[s], one[s]
        line, t0 = q["line"], q["in_utc"]
        hi = (f5.High if sg > 0 else f5.Low).to_numpy()
        k0 = f5.index.searchsorted(t0)
        seg = hi[f5.index.searchsorted(q["signal_utc"] - H):k0]
        ref = float(seg.max() if sg > 0 else seg.min())
        state, k = "24時間越えなかった", None
        for i in range(k0, len(f5)):
            end = f5.index[i] + FIVE
            if end > q["signal_utc"] + pd.Timedelta("24h") or end > sc.END:
                break
            c = f5.Close.iat[i]
            if sg * (c - line) < -.03 - EPS:
                state = "先に箱へ戻った"
                break
            if sg * (c - ref) > EPS:
                state, k = "入った", i
                break
        oR = sg * (q["in_price"] - q["stop"])
        row = dict(side=s, state=state, signal_utc=q["signal_utc"], in_utc="", in_price="", stop="", t2="", R_pips="", line=line,
                   box_top=q["box_top"], box_bot=q["box_bot"], ref_high_low=round(ref, 5), line_to_entry_pips="", wait_min="",
                   orig_in_utc=t0, orig_in_price=q["in_price"], orig_stop=q["stop"], orig_R_pips=round(oR / PIP, 1), push_pips="",
                   stop_vs_line_pips="", stop_b="", R_b_pips="", t2_b="")
        out = dict(side=s, state=state, orig_in_utc=t0, in_utc="", a_reason="", a_pips="", a_minutes="", a_mfe_over_R="", mae_over_R="",
                   b_reason="", b_pips="", orig_a_pips=ref74.loc[(s, t0)])
        if k is not None:
            t = f5.index[k] + FIVE
            last1 = px.index[px.index.searchsorted(t) - 1]
            price = round(float(f5.Close.iat[k]) + sg * float(m1.AskClose.at[last1] - m1.BidClose.at[last1]), 5)
            w = f5.iloc[k - 5:k + 1]
            stop = round(float(w.Low.min() if sg > 0 else w.High.max()) - sg * PIP, 5)
            R = sg * (price - stop)
            stop_b = round(line - sg * PIP, 5)
            Rb = sg * (price - stop_b)
            assert R > EPS and Rb > EPS
            t2, t2b = round(price + sg * 2 * R, 5), round(price + sg * 2 * Rb, 5)
            row.update(in_utc=t, in_price=price, stop=stop, t2=t2, R_pips=round(R / PIP, 1), line_to_entry_pips=round(sg * (price - line) / PIP, 1),
                       wait_min=int((t - t0) / M), push_pips=round(sg * (price - q["in_price"]) / PIP, 1),
                       stop_vs_line_pips=round(sg * (stop - line) / PIP, 1) + 0.0, stop_b=stop_b, R_b_pips=round(Rb / PIP, 1), t2_b=t2b)
            base = dict(side=s, in_utc=t, in_price=price, status="ok")
            a = sc.outcome(dict(base, stop=stop, target=t2), px)
            b = sc.outcome(dict(base, stop=stop_b, target=t2b), px)
            adv = (px.Low if sg > 0 else px.High).iloc[px.index.searchsorted(t):px.index.searchsorted(a["out_utc"]) + 1]
            out.update(in_utc=t, a_reason=a["reason"], a_pips=a["pips"], a_minutes=a["minutes"], a_mfe_over_R=a["mfe_over_R"],
                       mae_over_R=round(float(max((sg * (price - adv)).max(), 0) / R), 2), b_reason=b["reason"], b_pips=b["pips"])
        rows.append(row)
        res.append(out)
    for name, note, df in (("dride75_scenes.csv", NOTE, pd.DataFrame(rows)), ("dride75_result.csv", RESULT, pd.DataFrame(res))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    print("state", dict(Counter(r["state"] for r in rows)))
    print({s: dict(Counter(r["state"] for r in rows if r["side"] == s)) for s in ("BUY", "SELL")})


if __name__ == "__main__":
    main()
