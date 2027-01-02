"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
元の入りから遅い入りまでの値動きを表にする。合計・勝ち負けは出さない。out_* 列は読まない。
  python -B dride12_path.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride10_late as L  # noqa: E402
from dride10_late import R, np, pd  # noqa: E402

HEADER = (
    "# AI-assumed. Path from original entry (time_utc) to late entry (late_utc), alive=1 rows of dride10_late.csv "
    "(N 12/24/48) and dride11_late.csv (N 4/6/8). Prices: entry side as for pos_R (BUY Ask, SELL Bid), 1m bars in "
    "[time_utc, late_utc) plus late_price as the last point. R = |original entry - p4|; + = trade direction. pos_R "
    "copied. mfe_R/mae_R = best/worst excursion from the original entry. giveback = (mfe_R-pos_R)/mfe_R, blank if "
    "mfe_R<=0.05. hours_since_mfe = late_utc minus the bar of mfe (clock hours). rng90_R = high-low of the last 90 1m "
    "bars before late_utc; move90_R = last close - first close of those bars. max_adverse_swing_R = largest drop from "
    "any earlier high-water mark (starts at the original entry; marks only from earlier bars). n60/n60_fav = clock-hour "
    "bars in the window (partial ones included) / those with body in trade direction. flips60 = sign changes between "
    "consecutive non-zero 60m bodies. jump15_R = largest |change| between consecutive 15m closes (first one from the "
    "window's first open; weekend gaps included). A window with no 1m bars has only the late_price point.\n")


def main():
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    T = m1.index.values
    col = {s + k: m1[s + k].to_numpy() for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}
    orig = L.rows().set_index("row")
    use = ["row", "side", "N", "time_utc", "alive", "late_utc", "late_price", "pos_R"]
    t = pd.concat([pd.read_csv(R.OUT / f, comment="#", usecols=use, parse_dates=["time_utc", "late_utc"])
                   for f in ("dride11_late.csv", "dride10_late.csv")])
    t = t[t.alive == 1].sort_values(["row", "N"])
    out = []
    for q in t.itertuples():
        sg = 1 if q.side == "BUY" else -1
        o = orig.loc[q.row]
        risk = abs(o.entry - o.p4)
        assert abs(round(sg * (q.late_price - o.entry) / risk, 3) - q.pos_R) <= .0011, (q.row, q.N)
        a = np.searchsorted(T, q.time_utc.to_datetime64())
        i = np.searchsorted(T, q.late_utc.to_datetime64())
        ent = "Ask" if sg > 0 else "Bid"
        r = lambda x: sg * (x - o.entry) / risk
        op, cl = r(col[ent + "Open"][a:i]), r(col[ent + "Close"][a:i])
        hi = r(col[ent + ("High" if sg > 0 else "Low")][a:i])
        lo = r(col[ent + ("Low" if sg > 0 else "High")][a:i])
        end = r(q.late_price)
        hs, ls = np.append(hi, end), np.append(lo, end)
        k = int(hs.argmax())
        mfe, mae = float(hs[k]), float(ls.min())
        hwm = np.maximum.accumulate(np.concatenate([[0.], hi]))  # 前の足までの最高
        w = slice(max(i - 90, 0), i)
        s = pd.DataFrame(dict(o=op, c=cl), index=m1.index[a:i])
        h = s.resample("60min").agg({"o": "first", "c": "last"}).dropna() if len(s) else s
        body = np.sign((h.c - h.o).round(9).to_numpy())
        nz = body[body != 0]
        q15 = np.concatenate([[op[0] if len(op) else end], s.c.resample("15min").last().dropna().to_numpy()]) if len(s) else np.array([end])
        out.append(dict(
            row=q.row, N=q.N, pos_R=q.pos_R, mfe_R=round(mfe, 3), mae_R=round(mae, 3),
            giveback=round((mfe - q.pos_R) / mfe, 3) if mfe > .05 else np.nan,
            hours_since_mfe=round((q.late_utc - (m1.index[a + k] if k < i - a else q.late_utc))
                                  / pd.Timedelta("1h"), 2),
            rng90_R=round(float(col[ent + "High"][w].max() - col[ent + "Low"][w].min()) / risk, 3),
            move90_R=round(float(sg * (col[ent + "Close"][i - 1] - col[ent + "Close"][w.start])) / risk, 3),
            max_adverse_swing_R=round(float((hwm - ls).max()), 3),
            n60_fav=int((body > 0).sum()), n60=len(h), flips60=int((nz[1:] != nz[:-1]).sum()),
            jump15_R=round(float(np.abs(np.diff(q15)).max()), 3) if len(q15) > 1 else 0.))
    d = pd.DataFrame(out)
    with open(R.OUT / "dride12_path.csv", "w") as f:
        f.write(HEADER)
        d.to_csv(f, index=False)
    print("empty windows", int((d.n60 == 0).sum()), "lines", len(d), d.N.value_counts().sort_index().to_dict(), "pos_R reproduced: all")


if __name__ == "__main__":
    main()
