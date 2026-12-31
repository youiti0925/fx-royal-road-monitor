"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 31 回:1 回目が損切りになった後、値段が入った値段まで戻ったら入り直す。表を作るだけ。合計・勝率は計算しない。
  python -B r31_reentry.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r30_fills as F                                                        # noqa: E402

np, pd = F.np, F.pd
RULES = ("# experiment only / not traded / AI-assumed. BUY (SELL mirrored). leg 1: market entry at signal_price at the "
         "signal minute, stop=s4, target; exit on Bid (SELL Ask), stop checked first in a bar; life ends 10 days after "
         "the signal at the last close (life_end). leg 2 only if leg 1 out_reason=stop: first later 1-min bar with Ask "
         "high>=signal_price (SELL Bid low<=) before life end; entry=signal_price; stop=lowest Bid low from the leg-1 "
         "stop minute to the re-entry minute, both included, minus 2 pips (SELL highest Ask high plus 2 pips); same "
         "target and life end; exits from the re-entry minute. missed_target2 (leg-1 rows with stop): 1 = target touched "
         "(Bid high, SELL Ask low) after the stop minute in a bar before any re-entry bar, then no leg 2. wait_hours2 = "
         "hours from leg-1 stop to re-entry; stop2_pips, target2_pips, rr2 = leg-2 copies of stop_pips, target_pips, rr. "
         "row = signal id; *_utc are UTC; prices exclude extra cost; data cut before 2024-02-01")


def signals():
    e = pd.read_csv(F.TABLES / "r30_fills.csv", comment="#")
    e = e[e.k == .25].assign(t=lambda z: pd.to_datetime(z.signal_utc)).sort_values(["t", "row"]).reset_index(drop=True)
    assert len(e) == 290 and e.row.is_unique and set(e.side) == {"buy", "sell"}
    return e


def main():
    m = F.load_m1()
    assert m.DateTime.max() < F.CUT
    T = m.DateTime.values
    BH, BL, BC = m.BidHigh.values, m.BidLow.values, m.BidClose.values
    AH, AL, AC = m.AskHigh.values, m.AskLow.values, m.AskClose.values
    rows, entry_bar_extreme, cut_life = [], 0, 0

    def run(sg, start, end, stop, target):
        lo, hi = (BL[start:end], BH[start:end]) if sg > 0 else (AL[start:end], AH[start:end])
        hs = (lo <= stop + 1e-9) if sg > 0 else (hi >= stop - 1e-9)
        ht = (hi >= target - 1e-9) if sg > 0 else (lo <= target + 1e-9)
        hit = np.flatnonzero(hs | ht)
        if len(hit):
            h = int(hit[0])
            return start + h, (stop if hs[h] else target), ("stop" if hs[h] else "target")
        return end - 1, (BC if sg > 0 else AC)[end - 1], "life_end"

    for q in signals().itertuples():
        sg = 1 if q.side == "buy" else -1
        E, S, G = q.signal_price, q.stop, q.target
        assert sg * (E - S) > 0 and sg * (G - E) > 0, q.row
        i, j = (int(np.searchsorted(T, np.datetime64(t))) for t in (q.t, q.t + F.LIFE))

        def rec(leg, a, stop, x, price, why):
            sp, tp = abs(E - stop) * 100, abs(G - E) * 100
            return dict(row=q.row, leg=leg, side=q.side, signal_utc=q.signal_utc,
                        entry_utc=str(pd.Timestamp(a)), entry_price=E, stop=round(stop, 6), target=G,
                        stop_pips=round(sp, 2), target_pips=round(tp, 2), rr=round(tp / sp, 3),
                        out_utc=str(pd.Timestamp(T[x])), out_price=price, out_reason=why,
                        missed_target2="", wait_hours2="", stop2_pips="", target2_pips="", rr2="")

        x, price, why = run(sg, i, j, S, G)
        first = rec(1, q.t, S, x, price, why)
        rows.append(first)
        cut_life += why == "life_end" and q.t + F.LIFE > F.CUT
        if why != "stop":
            continue
        a = x + 1
        back = (AH[a:j] >= E - 1e-9) if sg > 0 else (BL[a:j] <= E + 1e-9)
        gone = (BH[a:j] >= G - 1e-9) if sg > 0 else (AL[a:j] <= G + 1e-9)
        f = int(np.argmax(back)) if back.any() else None
        g = int(np.argmax(gone)) if gone.any() else None
        missed = g is not None and (f is None or g < f)
        first["missed_target2"] = int(missed)
        if missed or f is None:
            cut_life += q.t + F.LIFE > F.CUT and not missed
            continue
        y = a + f
        ext = BL[x:y + 1] if sg > 0 else AH[x:y + 1]
        stop2 = (ext.min() - .02) if sg > 0 else (ext.max() + .02)
        entry_bar_extreme += bool(sg * ext[-1] < (sg * ext[:-1]).min() - 1e-9)
        x2, price2, why2 = run(sg, y, j, stop2, G)
        r = rec(2, T[y], stop2, x2, price2, why2)
        r.update(wait_hours2=round((pd.Timestamp(T[y]) - pd.Timestamp(T[x])) / pd.Timedelta(hours=1), 2),
                 stop2_pips=r["stop_pips"], target2_pips=r["target_pips"], rr2=r["rr"])
        rows.append(r)
        cut_life += why2 == "life_end" and q.t + F.LIFE > F.CUT
    out = pd.DataFrame(rows)
    with open(F.TABLES / "r31_reentry.csv", "w", encoding="utf-8") as fh:
        fh.write(RULES + "\n")
        out.to_csv(fh, index=False)
    one, two = out[out.leg == 1], out[out.leg == 2]
    print("leg1", len(one), one.out_reason.value_counts().to_dict(), "| missed_target2", int((one.missed_target2 == 1).sum()))
    print("leg2", len(two), two.out_reason.value_counts().to_dict(), "| median stop2_pips", two.stop_pips.median(),
          "| stop2 range", two.stop_pips.min(), two.stop_pips.max(), "| median wait h", two.wait_hours2.median(),
          "| rr2<2", int((two.rr < 2).sum()))
    print("extreme set by re-entry bar", entry_bar_extreme, "| same-minute exit leg2",
          int((two.entry_utc == two.out_utc).sum()), "| cut by data end", cut_life)


if __name__ == "__main__":
    main()
