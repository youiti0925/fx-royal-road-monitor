"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride71 の 77 回はそのまま、入り方だけ「線まで戻って、返したのを確かめてから」に変える。結果表は画面に出さない。
  python -B research_pdca/v9_maride/code/dride73_scenes.py"""
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, H4, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.H4, sc.FIVE
NOTE = """# experiment only / not traded. ALL RULES AND NUMBERS ARE AI-ASSUMED (AI の仮の決め方). No outcome columns. Scenes = dride71_scenes.csv (77), only the entry changes.
# line = box_top (BUY) / box_bot (SELL). 5m bars BUY Bid, SELL Ask. touch = first 5m bar starting in [signal_utc, signal_utc+24h) (signal_utc = end of the breakout 60m bar; clock hours) with BUY low <= line+3pips / SELL high >= line-3pips.
# return = first 5m bar from the touch bar on (start < touch+6h) whose close is above the previous 5m high AND above the line (SELL mirrored). A close beyond the other box end first = 崩れた. in_utc = end of the return bar.
# in_price = that close + spread at its last 1m (BUY Ask, SELL Bid). stop = extreme of touch..return bars, 1 pip outside. t2 = 2R. far_target = far end of the last 30 4h bars closed by in_utc; rr = its gain / R.
# line_to_entry_pips "+" = beyond the line in the breakout direction. break_to_touch_min = touch bar start - signal_utc. touch_to_return_min = return bar end - touch bar start.
# max_away_pips = farthest from the line in the breakout direction, from the breakout 60m bar start to the bar before the touch (no touch: to 24h)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals. Entered rows only.
# a = all out at 2R or stop, 10 days, 1m from in_utc, BUY Bid / SELL Ask, stop first. a_mfe_over_R / mae_over_R / min_to_1R over the holding period. orig_a_pips = dride71 entry, copied from dride72_result.csv."""


def find(q, f5):
    """-> (state, touch position, return position, window start, window end)"""
    sg = 1 if q["side"] == "BUY" else -1
    line, other = (q["box_top"], q["box_bot"]) if sg > 0 else (q["box_bot"], q["box_top"])
    idx = f5.index
    i0 = idx.searchsorted(q["signal_utc"])
    i1 = idx.searchsorted(q["signal_utc"] + pd.Timedelta("24h"))
    near = (f5.Low if sg > 0 else f5.High).to_numpy()
    far = (f5.High if sg > 0 else f5.Low).to_numpy()
    c = f5.Close.to_numpy()
    hit = np.flatnonzero(sg * (near[i0:i1] - line) <= .03 + EPS)
    if not len(hit):
        return "戻らない", None, None, i0, i1
    t = i0 + int(hit[0])
    for i in range(t, len(f5)):
        if idx[i] >= idx[t] + pd.Timedelta("6h") or idx[i] + FIVE > sc.END:
            break
        if sg * (c[i] - other) < -EPS:
            return "崩れた", t, None, i0, i1
        if sg * (c[i] - far[i - 1]) > EPS and sg * (c[i] - line) > EPS:
            return "入った", t, i, i0, i1
    return "返さない", t, None, i0, i1


def main():
    d = pd.read_csv(sc.TAB / "dride71_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    assert len(d) == 77
    m1, old = sc.load()
    fr = {s: sc.frames(m1, old, s) for s in ("BUY", "SELL")}
    ref = pd.read_csv(sc.TAB / "dride72_result.csv", comment="#", parse_dates=["in_utc"]).set_index(["side", "in_utc"]).a_pips
    rows, res = [], []
    for q in d.to_dict("records"):
        s = q["side"]
        sg = 1 if s == "BUY" else -1
        one, f4, _, _, f5 = fr[s]
        line = q["box_top"] if sg > 0 else q["box_bot"]
        state, t, r, i0, i1 = find(q, f5)
        row = dict(side=s, state=state, signal_utc=q["signal_utc"], box_top=q["box_top"], box_bot=q["box_bot"], line=line,
                   touch_utc="", in_utc="", in_price="", stop="", R_pips="", t2="", far_target="", rr="",
                   line_to_entry_pips="", break_to_touch_min="", touch_to_return_min="")
        a0 = f5.index.searchsorted(q["signal_utc"] - H)
        away = (f5.High if sg > 0 else f5.Low).iloc[a0:t if t is not None else i1]
        row["max_away_pips"] = round(float((sg * (away - line)).max() / PIP), 1)
        if t is not None:
            row.update(touch_utc=f5.index[t], break_to_touch_min=int((f5.index[t] - q["signal_utc"]) / M))
        if r is not None:
            in_utc = f5.index[r] + FIVE
            last1 = one.index[one.index.searchsorted(in_utc) - 1]
            spread = float(m1.AskClose.at[last1] - m1.BidClose.at[last1])
            price = round(float(f5.Close.iat[r]) + sg * spread, 5)
            w = f5.iloc[t:r + 1]
            stop = round(float(w.Low.min() if sg > 0 else w.High.max()) - sg * PIP, 5)
            R = sg * (price - stop)
            assert R > EPS
            t2 = round(price + sg * 2 * R, 5)
            p = f4.index.searchsorted(in_utc - H4, side="right") - 1
            far = round(float(f4.High.iloc[p - 29:p + 1].max() if sg > 0 else f4.Low.iloc[p - 29:p + 1].min()), 5)
            row.update(in_utc=in_utc, in_price=price, stop=stop, R_pips=round(R / PIP, 1), t2=t2, far_target=far,
                       rr=round(float(sg * (far - price) / R), 2), line_to_entry_pips=round(float(sg * (price - line) / PIP), 1),
                       touch_to_return_min=int((in_utc - f5.index[t]) / M))
            a = sc.outcome(dict(side=s, in_utc=in_utc, in_price=price, stop=stop, target=t2, status="ok"), one)
            i = one.index.searchsorted(in_utc)
            w1 = one.iloc[i:one.index.searchsorted(a["out_utc"]) + 1]
            fav = (w1.High if sg > 0 else w1.Low).to_numpy()
            adv = (w1.Low if sg > 0 else w1.High).to_numpy()
            hit = np.flatnonzero(sg * ((fav[:-1] if a["reason"] == "stop" else fav) - price) >= R - EPS)
            res.append(dict(side=s, in_utc=in_utc, a_reason=a["reason"], a_pips=a["pips"], a_minutes=a["minutes"],
                            a_mfe_over_R=a["mfe_over_R"], mae_over_R=round(float(max((sg * (price - adv)).max(), 0) / R), 2),
                            min_to_1R=int((one.index[i + int(hit[0])] + M - in_utc) / M) if len(hit) else "",
                            orig_in_utc=q["in_utc"], orig_a_pips=ref.loc[(s, q["in_utc"])]))
        row.update(orig_in_utc=q["in_utc"], orig_in_price=q["in_price"])
        rows.append(row)
    for name, note, df in (("dride73_scenes.csv", NOTE, pd.DataFrame(rows)), ("dride73_result.csv", RESULT, pd.DataFrame(res))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    print("state", dict(Counter(r["state"] for r in rows)))
    print({s: dict(Counter(r["state"] for r in rows if r["side"] == s)) for s in ("BUY", "SELL")})


if __name__ == "__main__":
    main()
