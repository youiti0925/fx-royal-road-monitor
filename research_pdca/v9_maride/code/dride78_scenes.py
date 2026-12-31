"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
元の入る時刻の 15 分後に、進んでいたらそこで入り、損切りと利確を引き直す。A 組 = 77 場面、B 組 = 日足の向きの条件だけ外して増える場面。結果表は画面に出さない。
  python -B research_pdca/v9_maride/code/dride78_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride69_cols as c69  # noqa: E402
import dride70_scenes as s70  # noqa: E402

PIP, EPS, M, H, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.FIVE
TH, STOPS, W = (0, 3, 5), ("s1", "s2"), 15 * sc.M
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. A (with_daily=1) = the 77 scenes. B (with_daily=0) = same build and same other filters (24h spacing, not entry_beyond_stop, 4h and 60m side/slope) but the daily SMA20 slope is NOT in the breakout direction;
# a B signal is added only if no same-side signal taken by the dride70 build is within 24h of it, and it is more than 24h after the previous B signal.
# orig_close = original 5m close (BUY Bid, SELL Ask); orig_in_price = with spread. c15 = close of the 1m bar ending at orig_in_utc+15 (BUY Bid, SELL Ask). prog_pips = c15 - orig_close, + = trade direction. entry_price = c15 plus/minus spread (BUY Ask, SELL Bid); in_utc = orig_in_utc+15.
# thN: 入る if prog_pips >= N / 入らない / 待つ間に終わった (original stop or original 2R touched by a 1m bar in the 15 min). s1 = extreme of the three 5m bars in the 15 min (BUY low, SELL high). s2 = original stop. target = entry +/- 2R.
# sN_state: 見送り if the width is under 3 pips (cannot be placed), else 置ける. line_to_entry_pips: + = outside the box."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# from in_utc (orig+15), 1m BUY Bid / SELL Ask, stop first, 2R target, 10 days (dride60_scenes.outcome). Not entered rows carry the state as reason, pips blank."""


def build(m1, old):
    """A と B の元の場面(dict)。"""
    fr, ext = s70.bars(m1, old)
    ref70 = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    t61 = pd.read_csv(sc.TAB / "dride61_trades.csv", comment="#", parse_dates=["in_utc"], usecols=["side", "in_utc"])
    s61 = t61.merge(ref70[["side", "in_utc", "signal_utc"]], on=["side", "in_utc"])
    skip61 = set(zip(s61.side, s61.signal_utc))
    k = pd.read_csv(sc.TAB / "dride70_key.csv", comment="#", parse_dates=["in_utc"])
    seen70 = set(zip(k.side, k.in_utc))

    def keep(q):
        _, f4, h1 = ext[q["side"]]
        c = c69.cols(q, f4, h1, None)
        return q["state"] != "entry_beyond_stop" and c["h4_side"] == 1 and c["h4_slope_pips"] > 0 and c["h1_side"] == 1 and c["h1_slope_pips"] > 0

    A, B = [], []
    for side in ("BUY", "SELL"):
        sg = 1 if side == "BUY" else -1
        one, f4, day, h1, f5 = fr[side]
        taken = list(s70.signals(side, m1, fr[side], False, lambda d: d > 24 * H))
        A += [q for q in taken if (side, q["signal_utc"]) not in skip61 and (side, q["in_utc"]) not in seen70 and keep(q)]
        # 日足の条件を外す: 必ず向きが合う作り物の日足を渡す(他の判定は同じ)
        free = (one, f4, pd.Series(sg * np.arange(len(day), dtype=float), index=day.index), h1, f5)
        dsma = day.rolling(20).mean()
        last = None
        for q in s70.signals(side, m1, free, False, lambda d: True):
            i = day.index.searchsorted(sc.ny_day(pd.DatetimeIndex([q["signal_utc"]]))[0]) - 1
            if sg * (dsma.iat[i] - dsma.iat[i - 5]) > EPS:
                continue
            now = q["signal_utc"]
            if any(abs(now - a["signal_utc"]) <= 24 * H for a in taken) or (last is not None and now - last <= 24 * H):
                continue
            last = now
            if keep(q):
                B.append(q)
    order = lambda q: (q["in_utc"], q["side"])
    return sorted(A, key=order), sorted(B, key=order)


def main():
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    A, B = build(m1, old)
    old77 = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    names = pd.read_csv(sc.TAB / "dride77_key.csv", comment="#", parse_dates=["in_utc"]).set_index(["side", "in_utc"])["name"]
    j = pd.DataFrame(A).merge(old77[["side", "in_utc", "in_price", "stop", "t2"]], on=["side", "in_utc"], suffixes=("", "_77"))
    assert len(A) == 77 and len(j) == 77 and np.allclose(j.in_price, j.in_price_77) and np.allclose(j.stop, j.stop_77), (len(A), len(j))
    t2_77 = old77.set_index(["side", "in_utc"]).t2
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    rows, res = [], []
    scenes = [(names.loc[(q["side"], q["in_utc"])], 1, q) for q in A] + [(f"U{i + 1:02d}", 0, q) for i, q in enumerate(B)]
    for name, wd, q in scenes:
        s, t0 = q["side"], q["in_utc"]
        sg = 1 if s == "BUY" else -1
        px = one[s]
        t = t0 + W
        assert t <= sc.END
        w = px.iloc[px.index.searchsorted(t0):px.index.searchsorted(t)]
        assert len(w) and w.index[-1] >= t0
        last0 = px.index[px.index.searchsorted(t0) - 1]
        orig_close = round(q["in_price"] - sg * float(m1.AskClose.at[last0] - m1.BidClose.at[last0]), 5)
        last = w.index[-1]
        c15 = float(px.Close.at[last])
        price = float(m1.AskClose.at[last] if sg > 0 else m1.BidClose.at[last])
        R0 = sg * (q["in_price"] - q["stop"])
        t2 = float(t2_77.loc[(s, t0)]) if wd else round(q["in_price"] + sg * 2 * max(R0, round(R0 / PIP, 1) * PIP), 5)
        ended = bool((sg * ((w.Low if sg > 0 else w.High) - q["stop"]) <= EPS).any() or (sg * ((w.High if sg > 0 else w.Low) - t2) >= -EPS).any())
        prog = round(sg * (c15 - orig_close) / PIP, 1) + 0.0
        stops = dict(s1=round(float(w.Low.min() if sg > 0 else w.High.max()), 5), s2=q["stop"])
        line = q["box_top"] if sg > 0 else q["box_bot"]
        row = dict(name=name, with_daily=wd, side=s, signal_utc=q["signal_utc"], orig_in_utc=t0, orig_close=orig_close, orig_in_price=q["in_price"],
                   orig_stop=q["stop"], orig_t2=t2, line=line, box_top=q["box_top"], box_bot=q["box_bot"], in_utc=t, c15=c15, prog_pips=prog,
                   entry_price=price, line_to_entry_pips=round(sg * (price - line) / PIP, 1) + 0.0)
        for k in STOPS:
            R = round(sg * (price - stops[k]) / PIP, 1) + 0.0
            row.update({f"{k}_stop": stops[k], f"{k}_R_pips": R, f"{k}_target": round(price + sg * 2 * (price - stops[k]) * sg, 5),
                        f"{k}_state": "置ける" if R >= 3 else "見送り"})
        out = dict(name=name, side=s, in_utc=t, with_daily=wd)
        for th in TH:
            state = "待つ間に終わった" if ended else ("入る" if prog >= th else "入らない")
            row[f"th{th}"] = state
            for k in STOPS:
                v = (state if state != "入る" else "見送り", "", "")
                if state == "入る" and row[f"{k}_state"] == "置ける":
                    o = sc.outcome(dict(side=s, in_utc=t, status="ok", in_price=price, stop=stops[k], target=row[f"{k}_target"]), px)
                    v = (o["reason"], o["pips"], o["minutes"])
                out.update({f"th{th}_{k}_reason": v[0], f"th{th}_{k}_pips": v[1], f"th{th}_{k}_minutes": v[2]})
        rows.append(row)
        res.append(out)
    for fname, note, data in (("dride78_scenes.csv", NOTE, rows), ("dride78_result.csv", RESULT, res)):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            pd.DataFrame(data).to_csv(fh, index=False)
    d = pd.DataFrame(rows)
    print("A", int((d.with_daily == 1).sum()), "B", int((d.with_daily == 0).sum()), "| A time/price/stop same as dride77")
    for th in TH:
        print(f"th{th}", {int(wd): g[f"th{th}"].value_counts().to_dict() for wd, g in d.groupby("with_daily")})
    e = d[d.th0 == "入る"]
    print("th0 entries", len(e), e.with_daily.value_counts().to_dict(), e.side.value_counts().to_dict(), "| 見送り s1", int((e.s1_state == "見送り").sum()), "s2", int((e.s2_state == "見送り").sum()))


if __name__ == "__main__":
    main()
