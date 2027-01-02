"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 40 回:細かい版(r28_entries.csv)の合図に、r33/r35 の遅れて入る表と r36 の道すじの列を当てる。表を作るだけ。合計・勝率は計算しない。
  python -B r40_fine_late.py"""
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r33_late as R                                                            # noqa: E402
import r36_path as P36                                                          # noqa: E402

np, pd, F = R.np, R.pd, R.F
NM = (15, 30, 45, 60, 90, 120, 180)
LIFE = pd.Timedelta(days=2.5)
S1COLS = [f"{n}_S1" for n in ("stop", "valid", "stop_pips", "target_pips", "rr", "out_utc", "out_price", "out_reason")]
NOTE = ("# experiment only / not traded / AI-assumed. BUY (SELL mirrored). Fine-version signals of r28_entries.csv: "
        "signal_utc=entry_utc, signal_price=entry, target=target_b, s4=s4. One row per (row,N_min), N_min = minutes "
        "(wall clock) after signal_utc; life ends 2.5 days (60 wall-clock hours) after signal_utc (life length given by "
        "the r40 task; r28_entries.py defines none). alive=1: a 1-min bar exists at/after signal+N_min before life end "
        "and no earlier bar from the signal minute touched s4 (Bid low) or target (Bid high); SELL uses Ask; else alive=0 "
        "and the rest blank. s1 touches do not affect alive. late_utc/late_price: first 1-min bar at/after signal+N_min, "
        "Ask open (SELL Bid open). pos_R=(late_price-signal_price) in favour / R, R=|signal_price-s4|. Stops: A=s4; "
        "B=signal_price 2 pips to the losing side; C=worst Bid low from signal to late entry (incl. the late bar's Bid "
        "open; SELL Ask high) 2 pips further; S1=r28 s1 (same rules; s1_touched_before=1 if an earlier bar from the "
        "signal minute already touched s1, the row is kept). valid_X=0 (rest of X blank) if stop_X is not >=3 pips on "
        "the losing side of late_price. stop_pips_X, target_pips_X (to target, negative = already beyond), "
        "rr_X=target/stop pips from late_price; exit on Bid (SELL Ask) from the late bar, stop checked first, fills at "
        "the level; out_reason_X stop/target/life_end (last close; near 2024-02-01 the data end cuts the life). "
        "atr5_pips: mean true range of the last 14 complete 5-min Bid bars before late_utc. move_last_60m: favourable "
        "pips from the last Bid close before late_utc-60 min to the late bar's Bid open. Path columns (as r36), prices on "
        "the pos_R side (BUY Ask, SELL Bid), R units: path = signal_price, 1-min bars from the signal minute to before the "
        "late bar, then late_price. mfe_R>=0 / mae_R<=0: best / worst of path. giveback=(mfe_R-pos_R)/mfe_R (blank if "
        "mfe_R<=0.05). hours_since_mfe: late_utc minus the last bar at the best (signal_utc if never above signal_price). "
        "rng90_R: high-low of the last 90 1-min bars before late_utc (may start before the signal); move90_R: last close "
        "of those minus the close just before them. max_adverse_swing_R>=0: largest fall from the running high (earlier "
        "bars) to a later bar low or late_price. n60/n60_fav: clock-hour bars of the path minutes (partial hours kept) / "
        "those with close beyond open in favour. flips60: up/down changes between consecutive such bodies, flat ones "
        "skipped. jump15_R: largest |change| between consecutive 15-min closes of the path, starting at signal_price "
        "(blank if no bar between signal and late entry). *_utc UTC; no extra cost; data cut before 2024-02-01")


def signals():
    e = pd.read_csv(F.TABLES / "r28_entries.csv", comment="#")
    e = e.assign(signal_utc=e.entry_utc, entry_price=e.entry, stop=e.s4, target=e.target_b,
                 t=pd.to_datetime(e.entry_utc)).sort_values(["t", "row"]).reset_index(drop=True)
    assert e.row.is_unique and set(e.side) == {"buy", "sell"} and e.t.max() < F.CUT
    return e


def redirected(mod, tables, m, main):
    keep = mod.F
    mod.F = SimpleNamespace(load_m1=lambda: m, CUT=F.CUT, LIFE=LIFE, TABLES=tables)
    try:
        with redirect_stdout(io.StringIO()) as log:
            main()
    finally:
        mod.F = keep
    return log.getvalue()


def main():
    m, sig = F.load_m1(), signals()
    assert m.DateTime.max() < F.CUT
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        keep = R.NS, R.signals
        R.NS, R.signals = tuple(n / 60 for n in NM), lambda: sig
        try:
            redirected(R, d, m, R.main)
        finally:
            R.NS, R.signals = keep
        late = pd.read_csv(d / "r33_late.csv", comment="#", dtype=str, keep_default_na=False)
        late.head(0).to_csv(d / "r35_late.csv", index=False)
        log = redirected(P36, d, m, P36.main)
        path = pd.read_csv(d / "r36_path.csv", comment="#", dtype=str, keep_default_na=False)
    print(log.strip().splitlines()[-1])

    T = m.DateTime.values
    BH, BL, BC, AH, AL, AC = (m[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
    by_row = {str(q.row): q for q in sig.itertuples()}
    extra = []
    for r in late.itertuples():
        x = dict.fromkeys(S1COLS + ["s1_touched_before"], "")
        extra.append(x)
        if r.alive != "1":
            continue
        q = by_row[r.row]
        sg = 1 if q.side == "buy" else -1
        stop, G, price_in = round(float(q.s1), 6), q.target, float(r.late_price)
        i, a, j = (int(np.searchsorted(T, np.datetime64(pd.Timestamp(t)))) for t in (q.t, r.late_utc, q.t + LIFE))
        adv = BL if sg > 0 else AH
        ok = sg * (price_in - stop) >= .03 - 1e-9
        x.update(stop_S1=stop, valid_S1=int(ok), s1_touched_before=int((sg * (adv[i:a] - stop) <= 1e-9).any()))
        if not ok:
            continue
        hs = sg * (adv[a:j] - stop) <= 1e-9
        ht = sg * ((BH if sg > 0 else AL)[a:j] - G) >= -1e-9
        hit = np.flatnonzero(hs | ht)
        if len(hit):
            h = int(hit[0])
            out, price, why = a + h, (stop if hs[h] else G), ("stop" if hs[h] else "target")
        else:
            out, price, why = j - 1, (BC if sg > 0 else AC)[j - 1], "life_end"
        sp, tp = sg * (price_in - stop) * 100, sg * (G - price_in) * 100
        x.update(stop_pips_S1=round(sp, 2), target_pips_S1=round(tp, 2), rr_S1=round(tp / sp, 3),
                 out_utc_S1=str(pd.Timestamp(T[out])), out_price_S1=price, out_reason_S1=why)

    late = pd.concat([late, pd.DataFrame(extra)], axis=1)
    late["N_min"] = (late.N.astype(float) * 60).round().astype(int)
    path["N_min"] = (path.N.astype(float) * 60).round().astype(int)
    path = path.drop(columns=["N", "pos_R"])
    out = late.drop(columns="N").merge(path, on=["row", "N_min"], how="left", validate="1:1").fillna("")
    front = ["row", "side", "N_min"]
    out = out[front + [c for c in out.columns if c not in front]]
    out = out.assign(_r=out.row.astype(int)).sort_values(["_r", "N_min"]).drop(columns="_r")
    assert len(out) == len(sig) * len(NM) and (out.mfe_R[out.alive == "1"] != "").all()
    with open(F.TABLES / "r40_fine_late.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        out.to_csv(fh, index=False)
    live = out[out.alive == "1"]
    print("signals", len(sig), "rows", len(out), "alive per N_min", live.N_min.value_counts().sort_index().to_dict())
    print("valid_A", int((live.valid_A == "1").sum()), "valid_S1", int((live.valid_S1 == 1).sum()),
          "late delay>N+60m", int(((pd.to_datetime(live.late_utc) - pd.to_datetime(live.signal_utc))
                                   > pd.to_timedelta(live.N_min + 60, unit="m")).sum()),
          "life cut by data end (signals)", int((sig.t + LIFE > F.CUT).sum()))


if __name__ == "__main__":
    main()
