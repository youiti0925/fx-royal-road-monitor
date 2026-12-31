"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
合図では入らず 12・24・48 時間後に入る表。損切り 2 通り。合計・勝ち負けは出さない。
  python -B dride10_late.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride5_exits as X  # noqa: E402
from dride5_exits import R, np, pd  # noqa: E402

NS = (12, 24, 48)
HEADER = (
    "# AI-assumed rules. One line per (row, N): rows = the dride8_early.csv rows (row = 0-based data row of "
    "dride2_entries.csv), N = hours waited after time_utc (original signal/entry time). alive=1 if neither p4 (stop) nor "
    "g1 (target) was touched on the exit side (BUY Bid, SELL Ask) by 1m bars in [time_utc, time_utc+N h) and a 1m bar "
    "exists at/after time_utc+N h before life end (time_utc+10 days); else 0, rest blank. late_utc/late_price = open of "
    "that first bar (BUY Ask, SELL Bid). pos_R = favourable move from original entry to late_price / |entry-p4|. g1 = "
    "target. Suffix A = stop at original p4; C = worst exit-side price of [time_utc, time_utc+N h) 2 pips further. "
    "valid_X=0 (rest blank) unless stop is at least 3 pips on the losing side of late_price and g1 is still beyond "
    "late_price. stop_pips/target_pips from late_price; rr = target/stop. out_*_X: stop / target / life_end; exits on "
    "1m exit side, stop checked first in a bar, fill at the level, life_end = last close before life end (data before "
    "2024-02-01 only); out_utc = open of that 1m bar. X2 = same, but after price went 2*stop_pips_X in favour the stop "
    "is late_price from the next minute (reason be).\n")


def rows():
    d8 = pd.read_csv(R.OUT / "dride8_early.csv", comment="#", usecols=["row", "side", "time_utc"],
                     parse_dates=["time_utc"])
    e = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#", parse_dates=["time_utc"],
                    usecols=["row", "side", "time_utc", "entry", "p4", "g1"]).set_index("row")
    s = e.loc[d8.row]
    assert list(s.side) == list(d8.side) and list(s.time_utc) == list(d8.time_utc)
    for c in ("entry", "p4", "g1"):
        d8[c] = s[c].to_numpy()
    return d8


def one(T, col, q, n):
    sg = 1 if q.side == "BUY" else -1
    t0 = q.time_utc.to_datetime64()
    a = np.searchsorted(T, t0)
    i = np.searchsorted(T, t0 + np.timedelta64(n, "h"))
    j = np.searchsorted(T, t0 + np.timedelta64(10, "D"))
    rec = dict(row=q.row, side=q.side, N=n, time_utc=q.time_utc, alive=0)
    ent, ex = ("Ask", "Bid") if sg > 0 else ("Bid", "Ask")
    low = sg * col[ex + ("Low" if sg > 0 else "High")]
    high = sg * col[ex + ("High" if sg > 0 else "Low")]
    p4, g1 = float(q.p4), float(q.g1)
    if i >= j or (low[a:i] <= sg * p4 + 1e-9).any() or (high[a:i] >= sg * g1 - 1e-9).any():
        return rec
    late = round(float(col[ent + "Open"][i]), 3)
    rec.update(alive=1, late_utc=pd.Timestamp(T[i]), late_price=late, g1=g1,
               pos_R=round(float(sg * (late - q.entry) / abs(q.entry - p4)), 3))
    close = sg * col[ex + "Close"][i:j]
    worst = float(sg * low[a:i].min()) if i > a else np.nan
    for k, stop in dict(A=p4, C=round(worst - sg * .02, 3)).items():
        rec[f"stop_{k}"] = round(stop, 3)
        ok = sg * (late - stop) >= .03 - 1e-9 and sg * (g1 - late) > 1e-9
        rec[f"valid_{k}"] = int(ok)
        if not ok:
            continue
        risk = abs(late - stop)
        rec[f"stop_pips_{k}"] = round(100 * risk, 1)
        rec[f"target_pips_{k}"] = round(100 * sg * (g1 - late), 1)
        rec[f"rr_{k}"] = round(sg * (g1 - late) / risk, 2)
        for rule, suf in (("x0", k), ("x2", k + "2")):
            x, price, why = X.run(low[i:j], high[i:j], close, sg, late, stop, rule, risk, g1, None)
            rec.update({f"out_utc_{suf}": pd.Timestamp(T[i + x]), f"out_price_{suf}": round(float(sg * price), 3),
                        f"out_reason_{suf}": why})
    return rec


def main():
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    T = m1.index.values
    col = {s + k: m1[s + k].to_numpy() for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}
    z = rows()
    t = pd.DataFrame([one(T, col, q, n) for q in z.itertuples() for n in NS])
    cols = ["row", "side", "N", "time_utc", "alive", "late_utc", "late_price", "pos_R", "g1"]
    for k in "AC":
        cols += [f"{c}_{k}" for c in ("valid", "stop", "stop_pips", "target_pips", "rr", "out_utc", "out_price",
                                      "out_reason")]
        cols += [f"{c}_{k}2" for c in ("out_utc", "out_price", "out_reason")]
    t = t[cols]
    for c in ("valid_A", "valid_C"):
        t[c] = t[c].astype("Int64")
    with open(R.OUT / "dride10_late.csv", "w") as f:
        f.write(HEADER)
        t.to_csv(f, index=False)
    print("rows", len(z), "lines", len(t))
    for n in NS:
        a = t[(t.N == n) & (t.alive == 1)]
        print("N", n, "alive", len(a), "valid", {k: int(a[f"valid_{k}"].sum()) for k in "AC"}, "median stop pips",
              {k: float(a[f"stop_pips_{k}"].median()) for k in "AC"}, "gap>1h past N",
              int((a.late_utc - a.time_utc > pd.Timedelta(hours=n + 1)).sum()))


if __name__ == "__main__":
    main()
