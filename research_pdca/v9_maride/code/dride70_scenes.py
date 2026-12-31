"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride60 の作りから「4 時間平均への押し」だけを外した場面。dride60 の 91 回の合図は除く。結果は別の表に書き、画面に出さない。
  python -B research_pdca/v9_maride/code/dride70_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride69_cols as c69  # noqa: E402

PIP, EPS, H, H4, M, FIVE = sc.PIP, sc.EPS, sc.H, sc.H4, sc.M, sc.FIVE
NEWS_WIN = 90
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. Same build as dride60_scenes.py WITHOUT condition 2 (the pullback to the 4h SMA20). 2022-02-11..2024-01-31.
# same side: a signal is taken only if more than 24 hours after the previous TAKEN one (replaces dride60's 12 hours); applied to all signals first, then signals equal (side, signal_utc) to the 91 dride61 trades are dropped.
# state: ok / rr_under_2 (not entered) / entry_beyond_stop. Other columns as in dride69_cols.csv (see its header); news_min / news_kind window is +-90 minutes here."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# dride60_scenes.outcome: 1m from in_utc, BUY Bid / SELL Ask; stop first then target; 10 days; else life_end / data_end. reason rr_under_2 / entry_beyond_stop = not entered."""


def signals(side, main, fr, pullback=False, gap=None):
    """every signal of the dride60 build (no spacing rule). pullback=True keeps dride60's condition 2."""
    sg = 1 if side == "BUY" else -1
    one, f4, day, h1, f5 = fr
    ends4 = f4.index + H4
    c4, sma, atr = f4.Close.to_numpy(), f4.sma.to_numpy(), f4.atr.to_numpy()
    ext = sg * (c4 - sma) / atr
    far4 = (f4.High if sg > 0 else f4.Low).to_numpy()
    dsma = day.rolling(20).mean()
    end1 = h1.index + H
    di = day.index.searchsorted(sc.ny_day(end1)) - 1
    hi, lo, cl = (h1[k].to_numpy() for k in ("High", "Low", "Close"))
    last = None
    for i in range(6, len(h1)):
        now, k = end1[i], di[i]
        if now > sc.END or k < 24 or not sg * (dsma.iat[k] - dsma.iat[k - 5]) > EPS:
            continue
        p = ends4.searchsorted(now, side="right") - 1
        if p < 52:
            continue
        a, mean = atr[p], sma[p]
        if pullback and (not np.nanmax(ext[p - 29:p + 1]) >= 1.5 - EPS or abs(cl[i] - mean) > .75 * a + EPS):
            continue
        top, bot = hi[i - 6:i].max(), lo[i - 6:i].min()
        if top - bot > 1.0 * a + EPS or not (cl[i] > top + EPS if sg > 0 else cl[i] < bot - EPS):
            continue
        if last is not None and not gap(now - last):
            continue
        j = f5.index.searchsorted(now)
        n5 = f5.index.searchsorted(now - FIVE, side="right")
        if j >= len(f5) or n5 < 12:
            continue
        in_utc = f5.index[j] + FIVE
        if in_utc > sc.END:
            continue
        last = now
        last1 = one.index[one.index.searchsorted(in_utc) - 1]
        spread = float(main.AskClose.at[last1] - main.BidClose.at[last1])
        price = float(f5.Close.iat[j]) + sg * spread
        stop = (float(f5.Low.iloc[n5 - 12:n5].min()) - spread) if sg > 0 else (float(f5.High.iloc[n5 - 12:n5].max()) + spread)
        w = far4[p - 29:p + 1]
        target = float(w[int(np.argmax(sg * w))])
        R = sg * (price - stop)
        rr = sg * (target - price) / R if R > EPS else np.nan
        state = "entry_beyond_stop" if not R > EPS else ("ok" if rr >= 2 - EPS else "rr_under_2")
        yield dict(side=side, state=state, signal_utc=now, in_utc=in_utc, in_price=round(price, 5), stop=round(stop, 5),
                   target=round(target, 5), R_pips=round(float(R / PIP), 1), rr=round(float(rr), 2) if R > EPS else "",
                   box_top=round(float(top), 5), box_bot=round(float(bot), 5))


def bars(m1, old):
    fr, ext = {}, {}
    for side in ("BUY", "SELL"):
        fr[side] = sc.frames(m1, old, side)
        one, f4 = fr[side][0], fr[side][1]
        h1 = one.resample("60min").agg(sc.AGG).dropna()
        h1["sma"] = h1.Close.rolling(20).mean()
        pc = h1.Close.shift()
        h1["atr"] = (np.maximum(h1.High, pc) - np.minimum(h1.Low, pc)).rolling(14).mean()
        ext[side] = (one, f4, h1)
    return fr, ext


def main():
    m1, old = sc.load()
    fr, ext = bars(m1, old)
    ref = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    # 照合: 押しの条件と 12 時間の決まりを戻すと dride60 の 98 場面になる
    again = [r for s in fr for r in signals(s, m1, fr[s], True, lambda d: d >= 12 * H)]
    key = lambda rs: {(r["side"], r["signal_utc"], r["in_utc"], r["stop"], r["target"]) for r in rs}
    assert key(again) == key(ref.to_dict("records")), (len(again), len(ref))
    allsig = [r for s in fr for r in signals(s, m1, fr[s], False, lambda d: True)]
    taken = [r for s in fr for r in signals(s, m1, fr[s], False, lambda d: d > 24 * H)]
    t61 = pd.read_csv(sc.TAB / "dride61_trades.csv", comment="#", parse_dates=["in_utc"], usecols=["side", "in_utc"])
    seen = t61.merge(ref[["side", "in_utc", "signal_utc"]], on=["side", "in_utc"], validate="one_to_one")
    assert len(seen) == 91
    seen_keys = set(zip(seen.side, seen.signal_utc))
    new = sorted([r for r in taken if (r["side"], r["signal_utc"]) not in seen_keys], key=lambda r: (r["in_utc"], r["side"]))
    news = c69.news_table()
    rows, res = [], []
    for q in new:
        one, f4, h1 = ext[q["side"]]
        c = c69.cols(q, f4, h1, None)
        if news is not None:
            gap = (news.utc - q["in_utc"]) / M
            near = gap[gap.abs() <= NEWS_WIN]
            if len(near):
                i = near.abs().idxmin()
                c.update(news_min=int(gap[i]), news_kind=news.kind[i])
        rows.append({**q, **{k: v for k, v in c.items() if k not in ("side", "in_utc")}})
        if q["state"] == "ok":
            o = sc.outcome(dict(q, status="ok"), one)
        else:
            o = dict(side=q["side"], in_utc=q["in_utc"], reason=q["state"], pips="", minutes="", mfe_over_R="")
        res.append(o)
    t = pd.DataFrame(rows)
    with open(sc.TAB / "dride70_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        t.to_csv(fh, index=False)
    with open(sc.TAB / "dride70_result.csv", "w", encoding="utf-8") as fh:
        fh.write(RESULT + "\n")
        pd.DataFrame(res)[["side", "in_utc", "reason", "pips", "minutes", "mfe_over_R"]].to_csv(fh, index=False)
    near91 = sum(any(s == r["side"] and abs(u - r["signal_utc"]) <= 24 * H for s, u in seen_keys) for r in new)
    print("all signals", len(allsig), "| after 24h rule", len(taken), "| dropped by 24h", len(allsig) - len(taken),
          "| equal to the 91", len(taken) - len(new), "| scenes", len(new), t.state.value_counts().to_dict(),
          "| within 24h of one of the 91 (same side)", near91)
    print("news blank", int(t.news_min.astype(str).eq("").sum()), "| side", t.side.value_counts().to_dict())
    for c in ("R_pips", "rr", "h4_side", "box_range_atr", "range_pos"):
        v = pd.to_numeric(t[c][t.state == "ok"])
        print(c, "ok rows median", round(float(v.median()), 3), "mean" if c == "h4_side" else "", round(float(v.mean()), 3) if c == "h4_side" else "")


if __name__ == "__main__":
    main()
