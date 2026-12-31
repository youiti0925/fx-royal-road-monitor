"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride72 の 77 場面と同じ作り(dride70 の合図 + 4 時間・60 分の向きと傾き)で箱の長さだけ 4・8・12 本にした新しい場面。結果は別の表に書き、画面に出さない。
  python -B research_pdca/v9_maride/code/dride80_scenes.py"""
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride69_cols as c69  # noqa: E402
import dride70_scenes as s70  # noqa: E402
import dride72_scenes as s72  # noqa: E402

PIP, EPS, M, H, H4, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.H4, sc.FIVE
LENGTHS = (4, 8, 12)
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. No outcome columns. Same build as the 77 scenes of dride72 (daily SMA20 slope, box range <= 1.0 ATR14(4h), 60m close beyond the box, next 5m close, stop = last 12 5m bars,
# 24h spacing per side and length, not filtered by the pullback, 4h and 60m side/slope in the breakout direction); only the box length is 4 / 8 / 12. Removed: in_utc within +-6h of one of the 77 (either side).
# Same side within 60 min across lengths = one row (the earliest one is kept; box4/8/12 = which lengths fired). state 見送り: stop width under 3 pips (or stop not on the losing side); kept, not a stop rule.
# t2 = in_price + side*2R. line = far edge of the box. past_line / sig_close_past / sig_body (signal 60m close - open) / stretch60 (close of the last 1m before in_utc - open of the first 1m of the 60 min): pips, + = trade direction.
# d_* / warmup_gap: same code as dride72. drawn: 1 if a picture was made (all, or 72 evenly spaced in time order)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# a = t2 or stop, 10 days, 1m from in_utc, BUY Bid / SELL Ask, stop first (time = life_end / data_end). e5 = close of the bar ending at +5 more than 3 pips against -> out there.
# prog5/15 = close of the 1m bar ending at +5/+15 - in_price (+ = trade direction). mfe_R = furthest favourable move before the a exit / R (stop bar not counted). 見送り rows: reason 見送り, pips blank."""


def signals(side, main, fr, L):
    """dride70 の signals を箱の長さ L にしたもの。24 時間の間隔つき。"""
    sg = 1 if side == "BUY" else -1
    one, f4, day, h1, f5 = fr
    ends4 = f4.index + H4
    atr = f4.atr.to_numpy()
    dsma = day.rolling(20).mean()
    end1 = h1.index + H
    di = day.index.searchsorted(sc.ny_day(end1)) - 1
    op, hi, lo, cl = (h1[k].to_numpy() for k in sc.AGG)
    last = None
    for i in range(L, len(h1)):
        now, k = end1[i], di[i]
        if now > sc.END or k < 24 or not sg * (dsma.iat[k] - dsma.iat[k - 5]) > EPS:
            continue
        p = ends4.searchsorted(now, side="right") - 1
        if p < 52:
            continue
        top, bot = hi[i - L:i].max(), lo[i - L:i].min()
        if top - bot > 1.0 * atr[p] + EPS or not (cl[i] > top + EPS if sg > 0 else cl[i] < bot - EPS):
            continue
        if last is not None and not now - last > 24 * H:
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
        price = round(float(f5.Close.iat[j]) + sg * spread, 5)
        stop = round((float(f5.Low.iloc[n5 - 12:n5].min()) - spread) if sg > 0 else (float(f5.High.iloc[n5 - 12:n5].max()) + spread), 5)
        line = float(top if sg > 0 else bot)
        yield dict(side=side, signal_utc=now, in_utc=in_utc, in_price=price, stop=stop, line=round(line, 5), box_top=round(float(top), 5), box_bot=round(float(bot), 5),
                   L=L, sig_close_past_pips=round(float(sg * (cl[i] - line) / PIP), 1), sig_body_pips=round(float(sg * (cl[i] - op[i]) / PIP), 1) + 0.0)


def main():
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    fr, ext = s70.bars(m1, old)

    def keep(q):
        _, f4, h1 = ext[q["side"]]
        c = c69.cols(dict(q, state="ok"), f4, h1, None)
        return c["h4_side"] == 1 and c["h4_slope_pips"] > 0 and c["h1_side"] == 1 and c["h1_slope_pips"] > 0

    base = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    assert len(base) == 77
    # 照合: 長さ 6 にすると 77 場面が同じ値段で出る
    six = {(r["side"], r["in_utc"]): r for s in fr for r in signals(s, m1, fr[s], 6) if keep(r)}
    for q in base.to_dict("records"):
        r = six[(q["side"], q["in_utc"])]
        assert abs(r["in_price"] - q["in_price"]) < 1e-4 and abs(r["stop"] - q["stop"]) < 1e-4
    cand = sorted([r for L in LENGTHS for s in fr for r in signals(s, m1, fr[s], L) if keep(r)], key=lambda r: (r["in_utc"], r["side"], r["L"]))
    near = [r for r in cand if (abs(base.in_utc - r["in_utc"]) <= 6 * H).any()]
    cand = [r for r in cand if not (abs(base.in_utc - r["in_utc"]) <= 6 * H).any()]
    rows, anchor = [], {}
    for r in cand:
        a = anchor.get(r["side"])
        if a is not None and r["in_utc"] - a["in_utc"] <= 60 * M:
            a[f"box{r['L']}"] = 1
            continue
        a = dict(r, box4=0, box8=0, box12=0)
        a[f"box{r['L']}"] = 1
        anchor[r["side"]] = a
        rows.append(a)
    rows.sort(key=lambda r: (r["in_utc"], r["side"]))
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    long = {s: pd.concat([sc.side_px(old, s), one[s]]) for s in one}
    n = len(rows)
    drawn = set(range(n)) if n <= 72 else set(np.round(np.linspace(0, n - 1, 72)).astype(int).tolist())
    out, res = [], []
    for i, q in enumerate(rows):
        s, t, price, stop = q["side"], q["in_utc"], q["in_price"], q["stop"]
        sg = 1 if s == "BUY" else -1
        px = one[s]
        R = sg * (price - stop)
        Rp = round(R / PIP, 1) + 0.0
        t2 = round(price + sg * 2 * max(R, Rp * PIP), 5)
        state = "置ける" if Rp >= 3 else "見送り"
        past = long[s].iloc[:long[s].index.searchsorted(t)]
        d = s72.features(dict(side=s, in_utc=t, in_price=price), past)
        hour = px.iloc[px.index.searchsorted(t - H):px.index.searchsorted(t)]
        name = f"V{i + 1:02d}"
        out.append(dict(name=name, side=s, signal_utc=q["signal_utc"], in_utc=t, in_price=price, stop=stop, t2=t2, R_pips=Rp, line=q["line"],
                        box_top=q["box_top"], box_bot=q["box_bot"], box4=q["box4"], box8=q["box8"], box12=q["box12"], state=state,
                        past_line_pips=round(sg * (price - q["line"]) / PIP, 1) + 0.0, sig_close_past_pips=q["sig_close_past_pips"], sig_body_pips=q["sig_body_pips"],
                        stretch60_pips=round(float(sg * (hour.Close.iat[-1] - hour.Open.iat[0]) / PIP), 1) + 0.0,
                        d_slope_pips=d["d_slope_pips"], d_new_ext=d["d_new_ext"], d_range20_pos=d["d_range20_pos"], warmup_gap=d["warmup_gap"], drawn=int(i in drawn)))
        c = {k: float(px.Close.iat[px.index.searchsorted(t + k * M) - 1]) for k in (5, 15)}
        prog = {k: round(sg * (c[k] - price) / PIP, 1) + 0.0 for k in c}
        row = dict(name=name, side=s, in_utc=t, a_reason="見送り", a_pips="", a_minutes="", e5_reason="見送り", e5_pips="", e5_minutes="",
                   prog5_pips=prog[5], prog15_pips=prog[15], mfe_R="")
        if state == "置ける":
            a = sc.outcome(dict(side=s, in_utc=t, status="ok", in_price=price, stop=stop, target=t2), px)
            why = a["reason"] if a["reason"] in ("stop", "target") else "time"
            row.update(a_reason=why, a_pips=a["pips"], a_minutes=a["minutes"], mfe_R=a["mfe_over_R"], e5_reason=why, e5_pips=a["pips"], e5_minutes=a["minutes"])
            done5 = why != "time" and a["out_utc"] < t + 5 * M
            if not done5 and sg * (c[5] - price) < -3 * PIP - EPS:
                row.update(e5_reason="e5", e5_pips=round(sg * (c[5] - price) / PIP, 2), e5_minutes=5)
        res.append(row)
    for fname, note, data in (("dride80_scenes.csv", NOTE, out), ("dride80_result.csv", RESULT, res)):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            pd.DataFrame(data).to_csv(fh, index=False)
    d = pd.DataFrame(out)
    print("length6 reproduces 77: True | candidates", len(cand) + len(near), "removed near 77", len(near), "| scenes", len(d), d.side.value_counts().to_dict())
    print("box4", int(d.box4.sum()), "box8", int(d.box8.sum()), "box12", int(d.box12.sum()), "| combos", dict(Counter(zip(d.box4, d.box8, d.box12))))
    print("見送り", int((d.state == "見送り").sum()), "of which stop beyond", int((d.R_pips <= 0).sum()), d.name[d.state == "見送り"].tolist(), "| drawn", int(d.drawn.sum()), "| warmup_gap", int(d.warmup_gap.sum()))


if __name__ == "__main__":
    main()
