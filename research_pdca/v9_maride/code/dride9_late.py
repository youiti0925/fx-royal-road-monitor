"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
合図では入らず 2 時間後に入る表。損切り 3 通り。合計・勝ち負けは出さない。
  python -B dride9_late.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride5_exits as X  # noqa: E402
from dride5_exits import R, np, pd  # noqa: E402

HEADER = (
    "# AI-assumed rules. Rows = dride8_early.csv rows with stopped_by_120=0 (row = 0-based data row of "
    "dride2_entries.csv). time_utc = original signal/entry time; pos_120_R copied from dride8 (R = original |entry-p4|). "
    "late_utc/late_price = open of first 1m bar at or after time_utc+120min (BUY Ask, SELL Bid). g1 = target; life end = "
    "time_utc+10 days (unchanged). Suffix = stop variant: A = original p4; B = original entry price -/+ 2 pips (losing "
    "side); C = worst exit-side price of [time_utc, time_utc+120min) (BUY lowest Bid low, SELL highest Ask high) 2 pips "
    "further (no bar in that window: C blank, valid_C=0). valid_X=0 (rest blank) if stop is not on the losing side of late_price, or late_price is already at/beyond "
    "g1. stop_pips/target_pips from late_price; rr = target/stop. out_*_X = stop p/ target g1/ life_end, BUY exits on 1m "
    "Bid (SELL Ask), stop checked first in a bar, fill at the level, life_end = last close before life end (data before "
    "2024-02-01 only); out_utc = open of that 1m bar. X2 = same but after price went 2*stop_pips in favour the stop is "
    "late_price from the next minute (reason be). mfe_R_X = best favourable move before the non-X2 exit (exit bar "
    "excluded on stop, capped at target) / stop_pips.\n")


def one(T, col, q):
    sg = 1 if q.side == "BUY" else -1
    t0 = q.time_utc.to_datetime64()
    i = np.searchsorted(T, t0 + np.timedelta64(120, "m"))
    j = np.searchsorted(T, t0 + np.timedelta64(10, "D"))
    if i >= j:
        return None
    ent, ex = ("Ask", "Bid") if sg > 0 else ("Bid", "Ask")
    late = round(float(col[ent + "Open"][i]), 3)
    worst = col[ex + ("Low" if sg > 0 else "High")][np.searchsorted(T, t0):i]
    worst = float(worst.min() if sg > 0 else worst.max()) if len(worst) else np.nan  # 値段の記録なし -> C なし
    adv = sg * col[ex + ("Low" if sg > 0 else "High")][i:j]
    fav = sg * col[ex + ("High" if sg > 0 else "Low")][i:j]
    close = sg * col[ex + "Close"][i:j]
    g1 = float(q.g1)
    stops = dict(A=float(q.p4), B=round(float(q.entry) - sg * .02, 3), C=round(worst - sg * .02, 3))
    rec = dict(row=q.row, side=q.side, time_utc=q.time_utc, pos_120_R=q.pos_120_R, late_utc=pd.Timestamp(T[i]),
               late_price=late, g1=g1)
    for k, stop in stops.items():
        rec[f"stop_{k}"] = round(stop, 3)  # NaN は空欄
        ok = sg * (late - stop) > 1e-9 and sg * (g1 - late) > 1e-9
        rec[f"valid_{k}"] = int(ok)
        if not ok:
            continue
        rr = abs(late - stop)
        rec[f"stop_pips_{k}"] = round(100 * rr, 1)
        rec[f"target_pips_{k}"] = round(100 * sg * (g1 - late), 1)
        rec[f"rr_{k}"] = round(sg * (g1 - late) / rr, 2)
        for rule, suf in (("x0", k), ("x2", k + "2")):
            x, price, why = X.run(adv, fav, close, sg, late, stop, rule, rr, g1, None)
            rec.update({f"out_utc_{suf}": pd.Timestamp(T[i + x]), f"out_price_{suf}": round(float(sg * price), 3),
                        f"out_reason_{suf}": why})
            if rule == "x0":
                seen = fav[:x + 1] if why == "life_end" else fav[:x]
                best = max(0.0, (seen.max() - sg * late) if len(seen) else 0.0)
                if why == "target":
                    best = sg * (g1 - late)
                rec[f"mfe_R_{k}"] = round(float(min(best, sg * (g1 - late)) / rr), 2)
    return rec


def rows():
    d8 = pd.read_csv(R.OUT / "dride8_early.csv", comment="#", parse_dates=["time_utc"])
    e = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#", parse_dates=["time_utc"],
                    usecols=["row", "side", "time_utc", "entry", "p4", "g1"]).set_index("row")
    z = d8[d8.stopped_by_120 == 0].copy()
    s = e.loc[z.row]
    assert list(s.side) == list(z.side) and list(s.time_utc) == list(z.time_utc)
    for c in ("entry", "p4", "g1"):
        z[c] = s[c].to_numpy()
    return z


def main():
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    T = m1.index.values
    col = {s + k: m1[s + k].to_numpy() for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}
    z = rows()
    res = [one(T, col, q) for q in z.itertuples()]
    t = pd.DataFrame([r for r in res if r])
    cols = ["row", "side", "time_utc", "pos_120_R", "late_utc", "late_price", "g1"]
    for k in "ABC":
        cols += [f"{n}_{k}" for n in ("valid", "stop", "stop_pips", "target_pips", "rr", "out_utc", "out_price",
                                      "out_reason", "mfe_R")]
        cols += [f"{n}_{k}2" for n in ("out_utc", "out_price", "out_reason")]
    with open(R.OUT / "dride9_late.csv", "w") as f:
        f.write(HEADER)
        t[cols].to_csv(f, index=False)
    sg = np.where(t.side == "BUY", 1, -1)
    print("not stopped", len(z), "late rows", len(t), "valid", {k: int(t[f"valid_{k}"].sum()) for k in "ABC"})
    print("median stop pips", {k: float(t[f"stop_pips_{k}"].median()) for k in "ABC"})
    print("pos>=0.5", int((t.pos_120_R >= .5).sum()), "late beyond g1", int((sg * (t.g1 - t.late_price) <= 1e-9).sum()),
          "late gap >150m", int((t.late_utc - t.time_utc > pd.Timedelta("150min")).sum()), "no C window",
          int(t.stop_C.isna().sum()))


if __name__ == "__main__":
    main()
