"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 30 回:合図の値段で入らず、損切り(s4)の方へ k だけ戻るのを指値で待つ。入った所・出た所の表を作るだけ。合計・勝率は計算しない。
  python -B r30_fills.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
TABLES = CODE.parent / "tables"
CUT = pd.Timestamp("2024-02-01")
KS = (0.25, 0.5, 0.75)
WAIT, LIFE = pd.Timedelta(hours=24), pd.Timedelta(days=10)
RULES = ("# experiment only / not traded / AI-assumed. BUY (SELL mirrored): limit L = entry - k*(entry - s4); "
         "1-min bars from the signal minute; fills at L at first bar with Ask low<=L within 24 h (SELL Bid high>=L); "
         "missed_target if Bid high>=target_b in an earlier bar (SELL Ask low<=target_b), a bar with both counts as fill; "
         "expired after 24 h; exit on Bid (SELL Ask): stop=s4 (checked first), target=target_b, from the fill minute; "
         "life ends 10 days after the signal at the last close (life_end); data cut before 2024-02-01; "
         "prices exclude any extra cost; stop_pips=|L-s4|, target_pips=|target-L|, rr=target_pips/stop_pips")


def load_m1():
    out = []
    for y in (2022, 2023, 2024):
        f = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        f["DateTime"] = pd.to_datetime(f.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(f[f.DateTime < CUT])
    return pd.concat(out).sort_values("DateTime").reset_index(drop=True)


def inputs():
    e = pd.read_csv(TABLES / "r22_check_by_designer.csv", comment="#",
                    usecols=["row", "side", "entry_utc", "entry", "target_b", "s4", "pips_s4"])
    e["t"] = pd.to_datetime(e.entry_utc)
    assert len(e) == 290 and e.row.is_unique and set(e.side) == {"buy", "sell"}
    return e.sort_values(["t", "row"]).reset_index(drop=True)


def main():
    m = load_m1()
    assert m.DateTime.max() < CUT
    T = m.DateTime.values
    BH, BL, BC = m.BidHigh.values, m.BidLow.values, m.BidClose.values
    AH, AL, AC = m.AskHigh.values, m.AskLow.values, m.AskClose.values
    rows, same_bar, cut_life = [], {k: [0, 0] for k in KS}, {k: 0 for k in KS}
    for q in inputs().itertuples():
        sg = 1 if q.side == "buy" else -1
        assert sg * (q.entry - q.s4) > 0, q.row
        i, w, j = (int(np.searchsorted(T, np.datetime64(t))) for t in (q.t, q.t + WAIT, q.t + LIFE))
        for k in KS:
            L = round(q.entry - k * (q.entry - q.s4), 6)
            stop_p, tgt_p = abs(L - q.s4) * 100, abs(q.target_b - L) * 100
            r = dict(row=q.row, side=q.side, k=k, signal_utc=q.entry_utc, signal_price=q.entry, limit_price=L,
                     stop=q.s4, target=q.target_b, stop_pips=round(stop_p, 2), target_pips=round(tgt_p, 2),
                     rr=round(tgt_p / stop_p, 3), status="expired", fill_utc="", wait_hours="",
                     out_utc="", out_price="", out_reason="")
            fill = (AL[i:w] <= L + 1e-9) if sg > 0 else (BH[i:w] >= L - 1e-9)
            gone = (BH[i:w] >= q.target_b - 1e-9) if sg > 0 else (AL[i:w] <= q.target_b + 1e-9)
            f = int(np.argmax(fill)) if fill.any() else None
            g = int(np.argmax(gone)) if gone.any() else None
            if g is not None and (f is None or g < f):
                r["status"] = "missed_target"
            elif f is not None:
                x0 = i + f
                lo, hi = (BL[x0:j], BH[x0:j]) if sg > 0 else (AL[x0:j], AH[x0:j])
                hs = (lo <= q.s4 + 1e-9) if sg > 0 else (hi >= q.s4 - 1e-9)
                ht = (hi >= q.target_b - 1e-9) if sg > 0 else (lo <= q.target_b + 1e-9)
                hit = np.flatnonzero(hs | ht)
                if len(hit):
                    h = int(hit[0])
                    x, why = x0 + h, "stop" if hs[h] else "target"
                    price = q.s4 if hs[h] else q.target_b
                    if h == 0:
                        same_bar[k][0 if hs[h] else 1] += 1
                else:
                    x, why, price = j - 1, "life_end", (BC if sg > 0 else AC)[j - 1]
                    cut_life[k] += q.t + LIFE > CUT
                r.update(status="filled", fill_utc=str(pd.Timestamp(T[x0])),
                         wait_hours=round((pd.Timestamp(T[x0]) - q.t) / pd.Timedelta(hours=1), 2),
                         out_utc=str(pd.Timestamp(T[x])), out_price=price, out_reason=why)
            rows.append(r)
    out = pd.DataFrame(rows)
    with open(TABLES / "r30_fills.csv", "w", encoding="utf-8") as fh:
        fh.write(RULES + "\n")
        out.to_csv(fh, index=False)
    e = inputs()
    sg = np.where(e.side == "buy", 1, -1)
    print("rows", len(out), "signals", len(e))
    print("target_b not beyond signal price:", int((sg * (e.target_b - e.entry) <= 0).sum()),
          "| pips_s4 mismatch:", int((abs(abs(e.entry - e.s4) * 100 - e.pips_s4) > .11).sum()),
          "| signals within 24h of data end:", int((e.t + WAIT > CUT).sum()))
    for k in KS:
        z = out[out.k == k]
        print(f"k={k} status {z.status.value_counts().to_dict()} out {z[z.status == 'filled'].out_reason.value_counts().to_dict()}"
              f" median stop_pips {z.stop_pips.median():.1f} | exit in fill minute stop/target {same_bar[k]}"
              f" | life_end cut by data end {cut_life[k]}"
              f" | rr<2 {int((z.rr < 2).sum())} | target wrong side of limit {int((np.where(z.side == 'buy', 1, -1) * (z.target - z.limit_price) <= 0).sum())}")


if __name__ == "__main__":
    main()
