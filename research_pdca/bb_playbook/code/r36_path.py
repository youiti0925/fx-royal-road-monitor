"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 36 回:r33_late.csv と r35_late.csv の alive=1 の全行について、合図から遅れて入るまでの値動きを表にする。
合計・勝率は計算しない。out_* は読まない。
  python -B r36_path.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r30_fills as F                                                        # noqa: E402

np, pd = F.np, F.pd
COLS = ["row", "side", "N", "signal_utc", "signal_price", "s4", "alive", "late_utc", "late_price", "pos_R"]
NOTE = ("# experiment only / not traded / AI-assumed. Prices on the pos_R side (BUY Ask, SELL Bid); R=|signal_price-s4|; "
        "+ = in trade direction. path = signal_price, then 1-min bars from the signal minute to before the late bar, "
        "then late_price. mfe_R>=0 / mae_R<=0: best / worst of path. giveback=(mfe_R-pos_R)/mfe_R (blank if mfe_R<=0.05)."
        " hours_since_mfe: late_utc minus the last bar at the best (signal_utc if never above signal_price). "
        "rng90_R: high-low of the last 90 1-min bars before late_utc (may start before the signal); move90_R: last close "
        "of those minus the close just before them. max_adverse_swing_R>=0: largest fall from the running high (earlier "
        "bars) to a later bar low or late_price. n60/n60_fav: clock-hour bars of the path minutes (partial hours kept) / "
        "those with close beyond open in favour. flips60: up/down changes between consecutive such bodies, flat ones "
        "skipped. jump15_R: largest |change| between consecutive 15-min closes of the path, starting at signal_price (blank if no bar between signal and late entry)")


def main():
    m = F.load_m1()
    assert m.DateTime.max() < F.CUT
    T = m.DateTime.values
    sides = {s: tuple(m[s_ + c].values for c in ("Open", "High", "Low", "Close"))
             for s, s_ in (("buy", "Ask"), ("sell", "Bid"))}
    t = pd.concat(pd.read_csv(F.TABLES / f, comment="#", usecols=COLS) for f in ("r33_late.csv", "r35_late.csv"))
    t = t[t.alive == 1].sort_values(["row", "N"]).reset_index(drop=True)
    assert not t.duplicated(["row", "N"]).any()
    rows, off, empty = [], 0, 0
    for q in t.itertuples():
        sg = 1 if q.side == "buy" else -1
        O, H, L, C = sides[q.side]
        E, R, late = q.signal_price, abs(q.signal_price - q.s4), pd.Timestamp(q.late_utc)
        i, a = (int(np.searchsorted(T, np.datetime64(pd.Timestamp(x)))) for x in (q.signal_utc, q.late_utc))
        assert a >= i and T[a] == np.datetime64(late) and a >= 91
        empty += a == i                                                     # 合図から遅れて入るまで足がない(週末など)
        r_ = lambda x: sg * (x - E) / R                                     # noqa: E731
        pos = r_(q.late_price)
        off += abs(pos - q.pos_R) > 6e-4 or abs(O[a] - q.late_price) > 1e-9
        fav = r_(H[i:a] if sg > 0 else L[i:a])
        adv = r_(L[i:a] if sg > 0 else H[i:a])
        mfe, mae = max(0.0, fav.max(initial=0.0), pos), min(0.0, adv.min(initial=0.0), pos)
        if pos >= mfe - 1e-12 and pos > 0:
            since = 0.0
        elif mfe > 0:
            k = i + int(np.flatnonzero(fav >= mfe - 1e-12)[-1])
            since = (late - pd.Timestamp(T[k])) / pd.Timedelta(hours=1)
        else:
            since = (late - pd.Timestamp(q.signal_utc)) / pd.Timedelta(hours=1)
        high = np.maximum.accumulate(np.concatenate(([0.0], fav)))          # その足より前の最高
        swing = max(0.0, (high[:-1] - adv).max(initial=0.0), high[-1] - pos)
        path = pd.DataFrame(dict(o=O[i:a], c=C[i:a]), index=pd.DatetimeIndex(T[i:a]))
        h = path.resample("60min").agg(dict(o="first", c="last")).dropna()
        body = np.sign((sg * (h.c - h.o)).round(6).values)
        moved = body[body != 0]
        c15 = np.concatenate(([E], path.c.resample("15min").last().dropna().values))
        rows.append(dict(
            row=q.row, N=q.N, pos_R=q.pos_R, mfe_R=round(mfe, 3), mae_R=round(mae, 3),
            giveback=round((mfe - pos) / mfe, 3) if mfe > 0.05 else "",
            hours_since_mfe=round(since, 2),
            rng90_R=round((H[a - 90:a].max() - L[a - 90:a].min()) / R, 3),
            move90_R=round(sg * (C[a - 1] - C[a - 91]) / R, 3),
            max_adverse_swing_R=round(swing, 3),
            n60_fav=int((body > 0).sum()), n60=len(h),
            flips60=int((moved[1:] != moved[:-1]).sum()),
            jump15_R=round(np.abs(np.diff(c15)).max() / R, 3) if a > i else ""))
        if len(rows) % 400 == 1 and len(rows) < 1700:
            print("check row", q.row, "N", q.N, "pos_R table", q.pos_R, "recomputed", round(pos, 3))
    with open(F.TABLES / "r36_path.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows), "pos_R or late price mismatches", off, "no bars between", empty)


if __name__ == "__main__":
    main()
