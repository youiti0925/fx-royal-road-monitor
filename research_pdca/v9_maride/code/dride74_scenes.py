"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride71 の入り方・損切り・2 倍のまま、降り方 a / g(箱の中へ戻ったら降りる) / h(降りた後に 1 回だけ入り直す)。結果表は画面に出さない。
  python -B research_pdca/v9_maride/code/dride74_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, FIVE = sc.PIP, sc.EPS, sc.M, sc.FIVE
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED (AI の仮の決め方). Pre-entry columns only. Rows = dride71_scenes.csv (77): same entry, stop, t2 (2R).
# line = box_top (BUY) / box_bot (SELL). entry_to_line_pips "+" = entry beyond the line (negative = entry inside the box)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# 1m from in_utc, BUY Bid / SELL Ask, stop first, 10 days. a = 2R or stop (equals dride72_result a).
# g = out at the close of the first 5m bar (starting at/after in_utc) that closes strictly more than 3 pips back inside the box (reason box), unless stop/2R is hit earlier or inside that bar. g_mfe_over_R = best excursion until the g exit.
# h = after a box exit, one re-entry: first later 5m bar ending by in_utc+24h that closes outside the line and beyond the previous 5m high (SELL low). Price = close + spread (BUY Ask, SELL Bid).
# h_stop = 1 pip outside the extreme of the bars after the g exit through the re-entry bar; target 2R; 10 days. h_pips = g pips + re-entry pips. h_reason none = box exit, no re-entry; otherwise, without a box exit, h = g."""


def run(q, m1, one, f5):
    sg = 1 if q["side"] == "BUY" else -1
    e, t0 = q["in_price"], q["in_utc"]
    line = q["box_top"] if sg > 0 else q["box_bot"]
    R = sg * (e - q["stop"])
    pips = lambda px: round(float(sg * (px - e) / PIP), 2) + 0.0
    a = sc.outcome(dict(q, status="ok", target=q["t2"]), one)
    ia = one.index.searchsorted(a["out_utc"])
    g_reason, g_pips, g_exit = a["reason"], a["pips"], one.index[ia] + M
    for k in range(f5.index.searchsorted(t0), len(f5)):
        end = f5.index[k] + FIVE
        if end > one.index[ia]:  # stop / 2R (or end of life) came first
            break
        if sg * (f5.Close.iat[k] - line) < -.03 - EPS:
            g_reason, g_pips, g_exit = "box", pips(f5.Close.iat[k]), end
            break
    i0 = one.index.searchsorted(t0)
    w = one.iloc[i0:one.index.searchsorted(g_exit)]
    fav = (w.High if sg > 0 else w.Low).to_numpy()
    if g_reason == "stop":
        fav = fav[:-1]
    mfe = round(float(max((sg * (fav - e)).max(), 0) / R), 2) if len(fav) else 0.0
    row = dict(side=q["side"], in_utc=t0, a_reason=a["reason"], a_pips=a["pips"], a_minutes=a["minutes"],
               g_reason=g_reason, g_pips=g_pips, g_minutes=int((g_exit - t0) / M), g_exit_utc=g_exit,
               h_reentry_utc="", h_reentry_price="", h_stop="", h_R_pips="", h_reason=g_reason, h_pips=g_pips, g_mfe_over_R=mfe)
    if g_reason != "box":
        return row
    row["h_reason"] = "none"
    j0 = f5.index.searchsorted(g_exit)
    far = (f5.High if sg > 0 else f5.Low).to_numpy()
    for k in range(j0, len(f5)):
        end = f5.index[k] + FIVE
        if end > t0 + pd.Timedelta("24h") or end > sc.END:
            break
        c = f5.Close.iat[k]
        if sg * (c - line) > EPS and sg * (c - far[k - 1]) > EPS:
            last1 = one.index[one.index.searchsorted(end) - 1]
            price = round(float(c) + sg * float(m1.AskClose.at[last1] - m1.BidClose.at[last1]), 5)
            seg = f5.iloc[j0:k + 1]
            stop = round(float(seg.Low.min() if sg > 0 else seg.High.max()) - sg * PIP, 5)
            R2 = sg * (price - stop)
            assert R2 > EPS
            b = sc.outcome(dict(side=q["side"], in_utc=end, in_price=price, stop=stop, target=round(price + sg * 2 * R2, 5), status="ok"), one)
            row.update(h_reentry_utc=end, h_reentry_price=price, h_stop=stop, h_R_pips=round(R2 / PIP, 1),
                       h_reason=b["reason"], h_pips=round(g_pips + b["pips"], 2))
            break
    return row


def main():
    d = pd.read_csv(sc.TAB / "dride71_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    assert len(d) == 77
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    f5 = {s: one[s].resample("5min").agg(sc.AGG).dropna() for s in one}
    res = pd.DataFrame([run(q, m1, one[q["side"]], f5[q["side"]]) for q in d.to_dict("records")])
    ref = pd.read_csv(sc.TAB / "dride72_result.csv", comment="#", parse_dates=["in_utc"])
    assert (ref.in_utc.values == res.in_utc.values).all() and (ref.a_reason.values == res.a_reason.values).all()
    assert np.allclose(ref.a_pips.values, res.a_pips.values)
    sg = np.where(d.side == "BUY", 1, -1)
    line = np.where(d.side == "BUY", d.box_top, d.box_bot)
    pre = d[["side", "signal_utc", "in_utc", "in_price", "stop", "t2", "box_top", "box_bot", "R_pips"]].assign(
        line=line, entry_to_line_pips=(sg * (d.in_price - line) / PIP).round(1))
    for name, note, df in (("dride74_scenes.csv", NOTE, pre), ("dride74_result.csv", RESULT, res)):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    print("rows", len(pre), "| a matches dride72 | box exits", int((res.g_reason == "box").sum()))


if __name__ == "__main__":
    main()
