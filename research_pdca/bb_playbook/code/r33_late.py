"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 33 回:合図から N 時間後、元の損切りにも利確にも触れていなければ遅れて入る。表を作るだけ。合計・勝率は計算しない。
  python -B r33_late.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r30_fills as F                                                        # noqa: E402

np, pd = F.np, F.pd
NS, STOPS, H = (4, 12, 24, 48), "ABC", pd.Timedelta(hours=1)
RULES = ("# experiment only / not traded / AI-assumed. BUY (SELL mirrored). One row per (signal,N). signal_price, s4, "
         "target from r31 leg 1; life ends 10 days after the signal. alive=1: a 1-min bar exists at/after signal+N h "
         "before life end and no earlier bar from the signal minute touched s4 (Bid low) or target (Bid high); SELL uses "
         "Ask; else alive=0 and the rest blank. late_utc/late_price: first 1-min bar at/after signal+N h, Ask open (SELL "
         "Bid open). pos_R=(late_price-signal_price) in favour / |signal_price-s4|. Stops: A=s4; B=signal_price 2 pips to "
         "the losing side; C=worst Bid low from signal to late entry (incl. the late bar's Bid open; SELL Ask high) 2 pips "
         "further. valid_X=0 (rest of X blank) if stop_X is not >=3 pips on the losing side of late_price. stop_pips_X, "
         "target_pips_X (to original target, negative = already beyond), rr_X; exit on Bid (SELL Ask) from the late bar, "
         "stop checked first, fills at the level; out_reason_X stop/target/life_end (last close). atr5_pips: mean true "
         "range of the last 14 complete 5-min Bid bars before late_utc. move_last_60m: favourable pips from the last Bid "
         "close before late_utc-60 min to the late bar's Bid open. *_utc UTC; no extra cost; data cut before 2024-02-01")


def signals():
    e = pd.read_csv(F.TABLES / "r31_reentry.csv", comment="#")
    e = e[e.leg == 1].assign(t=lambda z: pd.to_datetime(z.signal_utc)).sort_values(["t", "row"]).reset_index(drop=True)
    assert len(e) == 290 and e.row.is_unique and set(e.side) == {"buy", "sell"}
    return e


def main():
    m = F.load_m1()
    assert m.DateTime.max() < F.CUT
    T = m.DateTime.values
    BO, BH, BL, BC = (m[c].values for c in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    AO, AH, AL, AC = (m[c].values for c in ("AskOpen", "AskHigh", "AskLow", "AskClose"))
    five = m.set_index("DateTime").resample("5min").agg(
        dict(BidHigh="max", BidLow="min", BidClose="last")).dropna()
    pc = five.BidClose.shift()
    tr = np.maximum(five.BidHigh, pc) - np.minimum(five.BidLow, pc)
    atr = (tr.rolling(14).mean() * 100).values
    T5 = five.index.values
    rows, cut_life = [], 0
    for q in signals().itertuples():
        sg = 1 if q.side == "buy" else -1
        E, S, G = q.entry_price, q.stop, q.target
        lo, hi = (BL, BH) if sg > 0 else (AL, AH)
        i, j = (int(np.searchsorted(T, np.datetime64(t))) for t in (q.t, q.t + F.LIFE))
        for N in NS:
            r = dict(row=q.row, side=q.side, N=N, signal_utc=q.signal_utc, signal_price=E, s4=S, target=G, alive=0)
            rows.append(r)
            a = int(np.searchsorted(T, np.datetime64(q.t + N * H)))
            if a >= j:
                continue
            adverse, fav = (lo[i:a], hi[i:a]) if sg > 0 else (hi[i:a], lo[i:a])
            if (sg * (adverse - S) <= 1e-9).any() or (sg * (fav - G) >= -1e-9).any():
                continue
            late = pd.Timestamp(T[a])
            P = (AO if sg > 0 else BO)[a]
            worst = np.append(BL[i:a], BO[a]).min() if sg > 0 else np.append(AH[i:a], AO[a]).max()
            # 5 分足は late より前に終わった足だけ
            k = int(np.searchsorted(T5, np.datetime64(late - pd.Timedelta(minutes=5)), side="right")) - 1
            b = int(np.searchsorted(T, np.datetime64(late - H))) - 1
            r.update(alive=1, late_utc=str(late), late_price=P, pos_R=round(sg * (P - E) / abs(E - S), 3),
                     atr5_pips=round(float(atr[k]), 2), move_last_60m=round(float(sg * (BO[a] - BC[b]) * 100), 2))
            for x, stop in zip(STOPS, (S, E - sg * .02, worst - sg * .02)):
                stop = round(float(stop), 6)
                ok = sg * (P - stop) >= .03 - 1e-9
                r.update({f"stop_{x}": stop, f"valid_{x}": int(ok)})
                if not ok:
                    continue
                hs = sg * (lo[a:j] - stop if sg > 0 else hi[a:j] - stop) <= 1e-9
                ht = sg * ((hi[a:j] if sg > 0 else lo[a:j]) - G) >= -1e-9
                hit = np.flatnonzero(hs | ht)
                if len(hit):
                    h = int(hit[0])
                    out, price, why = a + h, (stop if hs[h] else G), ("stop" if hs[h] else "target")
                else:
                    out, price, why = j - 1, (BC if sg > 0 else AC)[j - 1], "life_end"
                    cut_life += q.t + F.LIFE > F.CUT
                sp, tp = sg * (P - stop) * 100, sg * (G - P) * 100
                r.update({f"stop_pips_{x}": round(sp, 2), f"target_pips_{x}": round(tp, 2), f"rr_{x}": round(tp / sp, 3),
                          f"out_utc_{x}": str(pd.Timestamp(T[out])), f"out_price_{x}": price, f"out_reason_{x}": why})
    cols = ["row", "side", "N", "signal_utc", "signal_price", "s4", "target", "alive", "late_utc", "late_price",
            "pos_R", "atr5_pips", "move_last_60m"]
    cols += [f"{n}_{x}" for x in STOPS for n in
             ("stop", "valid", "stop_pips", "target_pips", "rr", "out_utc", "out_price", "out_reason")]
    out = pd.DataFrame(rows).reindex(columns=cols)
    for x in STOPS:
        out[f"valid_{x}"] = out[f"valid_{x}"].astype("Int64")
    with open(F.TABLES / "r33_late.csv", "w", encoding="utf-8") as fh:
        fh.write(RULES + "\n")
        out.to_csv(fh, index=False)
    live = out[out.alive == 1]
    print("rows", len(out), "alive per N", live.N.value_counts().sort_index().to_dict())
    for N, g in live.groupby("N"):
        print(N, "valid", {x: int(g[f"valid_{x}"].sum()) for x in STOPS},
              "median stop", {x: round(float(g[f"stop_pips_{x}"].median()), 2) for x in STOPS},
              "target beyond", int((g.late_price.sub(g.target) * np.where(g.side == "buy", 1, -1) >= 0).sum()),
              "late delay>1h", int(((pd.to_datetime(g.late_utc) - pd.to_datetime(g.signal_utc)) > (N + 1) * H).sum()),
              "nan atr/move", int(g[["atr5_pips", "move_last_60m"]].isna().any(axis=1).sum()))
    print("cut by data end", cut_life)


if __name__ == "__main__":
    main()
