"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 32 回:入った後の最初の 24 時間の動き(勢いがあるか)。表を作るだけ。合計・勝率は計算しない。
  python -B r32_early.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r30_fills as F                                                        # noqa: E402

np, pd = F.np, F.pd
NS = (1, 4, 12, 24)
RULES = ("# experiment only / not traded / AI-assumed. one row per leg-1 signal of r31_reentry.csv. BUY enters Ask, "
         "exits Bid (SELL mirrored); 1-min bars from the signal minute; N hours = wall-clock, bars with time < "
         "signal+N h (weekend: last bar before). R = stop_pips. pos = exit-side close at N h in R (+ favourable); "
         "mfe / mae (positive) = exit-side extremes over the N h window; pos, mfe, mae ignore stop and target. "
         "stopped_by / target_by = first of stop/target hit within N h (stop first within a bar). exit_price = "
         "stop or target price if hit within N h, else exit-side close at N h. data cut before 2024-02-01. No bar in the window (signal at the Friday close, rows 92, 606): "
         "mfe=mae=0, pos / exit_price = last exit-side close before the signal, nothing hit")


def signals():
    t = pd.read_csv(F.TABLES / "r31_reentry.csv", comment="#")
    t = t[t.leg == 1].assign(t=lambda z: pd.to_datetime(z.signal_utc)).sort_values(["t", "row"])
    assert len(t) == 290 and t.row.is_unique and set(t.side) == {"buy", "sell"}
    return t.reset_index(drop=True)


def main():
    m = F.load_m1()
    assert m.DateTime.max() < F.CUT
    T = m.DateTime.values
    rows, cut = [], 0
    for q in signals().itertuples():
        sg = 1 if q.side == "buy" else -1
        E, S, G = q.entry_price, q.stop, q.target
        R = abs(E - S)
        assert sg * (E - S) > 0 and sg * (G - E) > 0, q.row
        lo_c, hi_c, cl = (m.BidLow, m.BidHigh, m.BidClose) if sg > 0 else (m.AskLow, m.AskHigh, m.AskClose)
        i = int(np.searchsorted(T, np.datetime64(q.t)))
        r = dict(row=q.row, side=q.side, signal_utc=q.signal_utc, rr=q.rr, R_pips=q.stop_pips)
        exits = {}
        cut += q.t + pd.Timedelta(hours=24) > F.CUT
        for n in NS:
            j = int(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(hours=n))))
            lo, hi, c = lo_c.values[i:j], hi_c.values[i:j], cl.values[j - 1]
            if j <= i:                     # market closed: no bar in the window, c = last close before it
                fav = adv = 0.0
            else:
                fav, adv = (hi.max() - E, E - lo.min()) if sg > 0 else (E - lo.min(), hi.max() - E)
            hs = (lo <= S + 1e-9) if sg > 0 else (hi >= S - 1e-9)
            ht = (hi >= G - 1e-9) if sg > 0 else (lo <= G + 1e-9)
            hit = np.flatnonzero(hs | ht)
            why = None if not len(hit) else ("stop" if hs[hit[0]] else "target")
            r.update({f"pos_{n}h_R": round(sg * (c - E) / R, 3), f"mfe_{n}h_R": round(max(fav, 0) / R, 3),
                      f"mae_{n}h_R": round(max(adv, 0) / R, 3), f"stopped_by_{n}h": int(why == "stop"),
                      f"target_by_{n}h": int(why == "target")})
            if n > 1:
                exits[f"exit_price_{n}h"] = round(float(S if why == "stop" else G if why == "target" else c), 6)
        rows.append({**r, **exits})
    out = pd.DataFrame(rows)
    with open(F.TABLES / "r32_early.csv", "w", encoding="utf-8") as fh:
        fh.write(RULES + "\n")
        out.to_csv(fh, index=False)
    big = out[out.rr >= 2]
    print("rows", len(out), "| rr>=2", len(big), "| rr>=2 stopped24", int(big.stopped_by_24h.sum()),
          "target24", int(big.target_by_24h.sum()), "| all stopped24", int(out.stopped_by_24h.sum()),
          "target24", int(out.target_by_24h.sum()), "| 24h window past data cut", cut)


if __name__ == "__main__":
    main()
