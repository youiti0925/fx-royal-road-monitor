"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。結果を見た後に決めた(試験ではない)。
dride60 の 2 倍以上 91 回(元の入り方・損切り・利確のまま)に、入る時の平均の列と、降り方 4 案の列を付ける。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride64_cols.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

NOTE = """# experiment only / not traded / AI-assumed, decided AFTER seeing results (exploration, not a test). No totals. No re-entry.
# rows: the 91 rows of dride61_trades.csv (dride60 scenes rr>=2), entry / stop / target unchanged. BUY Bid bars, SELL Ask.
# at entry (only bars completed by in_utc): m5_slope_pips = 5m SMA20 now minus 6 bars earlier, signed (+ = trade direction). m5_slope = agree / against / flat. m5_price_side = entry price above / below the 5m SMA20. m5_side = agree (BUY above, SELL below) / against. h1_* = the same on 60m bars.
# A: original exit (stop first then target, else 10 days; same as dride60_result). B: after 2R has been reached, exit at the close of the first 60m bar (ending at or after the end of the 1m bar that reached 2R) whose close is on the wrong side of the 60m SMA20. C: same after 3R. D: after 2R, the same with 5m bars and the 5m SMA20.
# B/C/D: the original stop/target/time exit comes first if it happens before that close is known. *_out_utc: A = start of the exit 1m bar; sma exits = end of the signal bar. *_price: exit price. *_pips: trade direction, from in_price (spread included). *_reason: A's reason, or sma60 / sma5."""
VARIANTS = (("B", 2, "h1"), ("C", 3, "h1"), ("D", 2, "m5"))
STEP = {"m5": sc.FIVE, "h1": sc.H}


def trades():
    t = pd.read_csv(sc.TAB / "dride61_trades.csv", comment="#", parse_dates=["in_utc"])
    s = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = t[["name", "side", "in_utc", "reason", "pips"]].merge(
        s[["side", "in_utc", "in_price", "stop", "target", "status"]], on=["side", "in_utc"], how="left", validate="one_to_one")
    assert len(d) == 91 and (d.status == "ok").all()
    return d.sort_values(["in_utc", "side"]).reset_index(drop=True)


def bars(main, side):
    one = sc.side_px(main, side)
    out = {"one": one}
    for tag, rule in (("m5", "5min"), ("h1", "60min")):
        f = one.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        out[tag] = f
    return out


def row(q, fr):
    sg = 1 if q.side == "BUY" else -1
    e, R = q.in_price, sg * (q.in_price - q.stop)
    r = dict(name=q.name_, side=q.side, in_utc=q.in_utc, R_pips=round(float(R / sc.PIP), 1))
    for tag in ("m5", "h1"):
        f = fr[tag]
        n = f.index.searchsorted(q.in_utc - STEP[tag], side="right")  # 終わりが in_utc 以前の足だけ
        now, then = f.sma.iat[n - 1], f.sma.iat[n - 7]
        assert np.isfinite(now) and np.isfinite(then)
        slope = round(float(sg * (now - then) / sc.PIP), 2) + 0.0
        r[f"{tag}_slope_pips"] = slope
        r[f"{tag}_slope"] = "agree" if slope > 0 else "against" if slope < 0 else "flat"
        r[f"{tag}_price_side"] = "above" if e > now else "below"
        r[f"{tag}_side"] = "agree" if sg * (e - now) > 0 else "against"
    one = fr["one"]
    a = sc.outcome(dict(side=q.side, in_utc=q.in_utc, status="ok", in_price=e, stop=q.stop, target=q.target), one)
    assert a["reason"] == q.reason and abs(a["pips"] - q.pips) < .06, (q.name_, "A mismatch")
    out_a = a["out_utc"]
    ap = dict(out_utc=out_a, price=round(float(e + sg * a["pips"] * sc.PIP), 5), pips=round(float(a["pips"]), 1) + 0.0, reason=a["reason"])
    r.update({f"A_{k}": v for k, v in ap.items()})
    w = one.iloc[one.index.searchsorted(q.in_utc):one.index.searchsorted(out_a) + 1]
    fav = sg * ((w.High if sg > 0 else w.Low).to_numpy() - e)
    if a["reason"] == "stop":
        fav = fav[:-1]
    for name, k, tag in VARIANTS:
        res = ap
        hit = np.flatnonzero(fav >= k * R - sc.EPS)
        if len(hit):
            reached = w.index[int(hit[0])] + sc.M
            f = fr[tag]
            end = f.index + STEP[tag]
            bad = f[(end >= reached) & (end <= out_a) & (sg * (f.Close - f.sma) < 0)]
            if len(bad):
                px = float(bad.Close.iat[0])
                res = dict(out_utc=bad.index[0] + STEP[tag], price=round(px, 5),
                           pips=round(float(sg * (px - e) / sc.PIP), 1) + 0.0, reason="sma60" if tag == "h1" else "sma5")
        r.update({f"{name}_{key}": v for key, v in res.items()})
    return r


def build():
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    fr = {s: bars(m1, s) for s in ("BUY", "SELL")}
    d = trades()
    rows = [row(q, fr[q.side]) for q in d.rename(columns={"name": "name_"}).itertuples(index=False)]
    return d, pd.DataFrame(rows), fr


def main():
    _, t, _ = build()
    with open(sc.TAB / "dride64_cols.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        t.to_csv(fh, index=False)
    print("rows", len(t))


if __name__ == "__main__":
    main()
