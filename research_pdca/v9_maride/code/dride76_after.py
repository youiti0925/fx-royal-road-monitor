"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。列の定義は全部 AI の仮の決め方。
元の入る足の直後の 1 分足の動きを並べるだけ(勝ち負け・結果の列は無い。合計も出さない)。
  python -B research_pdca/v9_maride/code/dride76_after.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.FIVE
NS = (5, 10, 15, 30, 60)
NOTE = """# experiment only / not traded / AI-assumed. Original entry of the 77 scenes (dride74_scenes.csv). BUY Bid, SELL Ask. No outcome columns. pips "+" = entry direction.
# N = clock minutes after in_utc (1m bars starting in [in_utc, in_utc+N)); 5m tests use 5m bars fully inside that window. Values keep counting after a stop touch. bars_N = number of 1m bars present.
# prog = last close - in_price. mfe_R / mae_R = furthest for / against (>=0) over R. stop_hit = 1m low (SELL high) touched stop. box_back = a 5m close more than 3 pips inside the box.
# ref_break = a 5m close beyond ref (extreme of 5m bars from signal_utc-1h to in_utc, as dride75). out_line = last close beyond the line.
# body5 = |close-open| of the entry 5m bar. range60 = 1m high-low of the 60 min before in_utc. with12 = entry-direction 5m bars among the last 12 (incl. entry bar). weekday 0=Mon (UTC). round_pips = to the next x.00/x.50 ahead of in_price."""


def main():
    d = pd.read_csv(sc.TAB / "dride74_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    assert len(d) == 77
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    f5s = {s: one[s].resample("5min").agg(sc.AGG).dropna() for s in one}
    rows = []
    for q in d.to_dict("records"):
        s = q["side"]
        sg = 1 if s == "BUY" else -1
        px, f5 = one[s], f5s[s]
        t, price, stop, line = q["in_utc"], q["in_price"], q["stop"], q["line"]
        R = sg * (price - stop)
        assert R > EPS
        k0 = f5.index.searchsorted(t)
        assert f5.index[k0 - 1] + FIVE == t
        seg = f5.iloc[f5.index.searchsorted(q["signal_utc"] - H):k0]
        ref = float(seg.High.max() if sg > 0 else seg.Low.min())
        e5 = f5.iloc[k0 - 1]
        h60 = px.iloc[px.index.searchsorted(t - 60 * M):px.index.searchsorted(t)]
        b12 = f5.iloc[k0 - 12:k0]
        lvl = (np.floor(price / .5 + 1e-6) + 1) * .5 if sg > 0 else (np.ceil(price / .5 - 1e-6) - 1) * .5
        row = dict(side=s, signal_utc=q["signal_utc"], in_utc=t, in_price=price, stop=stop, line=line, box_top=q["box_top"], box_bot=q["box_bot"],
                   R_pips=round(R / PIP, 1), ref_high_low=round(ref, 5), body5_pips=round(abs(e5.Close - e5.Open) / PIP, 1),
                   range60_pips=round((h60.High.max() - h60.Low.min()) / PIP, 1), with12=int((sg * (b12.Close - b12.Open) > EPS).sum()),
                   hour_utc=t.hour, weekday=t.dayofweek, round_pips=round(sg * (lvl - price) / PIP, 1))
        for n in NS:
            end = t + n * M
            w = px.iloc[px.index.searchsorted(t):px.index.searchsorted(end)]
            fw = f5.iloc[k0:f5.index.searchsorted(end - FIVE, side="right")]
            assert len(w) and end <= sc.END
            c = float(w.Close.iat[-1])
            fav, adv = (w.High, w.Low) if sg > 0 else (w.Low, w.High)
            worst = float((sg * (price - adv)).max())
            row.update({f"bars_{n}": len(w), f"prog_pips_{n}": round(sg * (c - price) / PIP, 1) + 0.0, f"prog_R_{n}": round(sg * (c - price) / R, 2) + 0.0,
                        f"mfe_R_{n}": round(max(float((sg * (fav - price)).max()), 0) / R, 2), f"mae_R_{n}": round(max(worst, 0) / R, 2),
                        f"stop_hit_{n}": int(worst >= R - EPS), f"box_back_{n}": int((sg * (fw.Close - line) < -.03 - EPS).any()),
                        f"ref_break_{n}": int((sg * (fw.Close - ref) > EPS).any()), f"out_line_pips_{n}": round(sg * (c - line) / PIP, 1) + 0.0})
        rows.append(row)
    df = pd.DataFrame(rows)
    with open(sc.TAB / "dride76_after.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        df.to_csv(fh, index=False)
    print("rows", len(df), "cols", df.shape[1], "| rows with fewer 1m bars than minutes(60):", int((df.bars_60 < 60).sum()), "min bars_60", int(df.bars_60.min()))


if __name__ == "__main__":
    main()
