"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
N 時間後にすぐ入る代わりに、戻りを待って入る表(損切りと利確の値段は同じ)。合計・勝ち負けは出さない。
  python -B dride17_pull.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride5_exits as X  # noqa: E402
from dride5_exits import R, np, pd  # noqa: E402

NS = (4, 6, 8, 12)
VARIANTS = ("P25", "P50", "MA5")
WS = (2, 4)
HEADER = (
    "# AI-assumed rules. One line per (row, N, variant, W). Base rows = dride11_late.csv (N=4,6,8) and dride10_late.csv "
    "(N=12) rows with alive=1 and valid_C=1; row = 0-based data row of dride2_entries.csv. time_utc = original entry; "
    "late_utc/late_price/pos_R/g1 (target)/stop_C/stop_pips_C/rr_C/out_*_C = base row (market entry at N h). BUY enters "
    "on 1m Ask and exits on Bid (SELL: enters Bid, exits Ask, mirrored). No extra cost. Data before 2024-02-01 only. "
    "variant: P25/P50 = limit at late_price moved 0.25/0.50 x |late_price-stop_C| toward the stop (rounded to 0.001). "
    "MA5 = limit at SMA20 of 5-min Bid closes of the last 20 COMPLETED 5-min bars (bar end <= the 1m bar open; updated "
    "each completed bar; same Bid value used for BUY and SELL); already_through if at late_utc late_price is already "
    "at/below it (BUY; SELL at/above). W = fill window hours: 1m bars opening in [late_utc, late_utc+W h) and before "
    "life end (time_utc+10 days). Per 1m bar, in order: (1) if the entry-side open is at/through the limit, fill at "
    "that open (stop_first instead if the exit-side open is at/beyond stop_C); (2) else if the exit side touches "
    "stop_C: filled at the limit only if the entry side also reaches it and the limit is on the winning side of stop_C, "
    "else stop_first; (3) else if the exit side touches the target: target_first (even if the limit is also reached in "
    "that bar, order unknown); (4) else fill at the limit if the entry side reaches it. reason (filled=0): stop_first / "
    "target_first / no_fill / already_through. stop_pips = fill to stop_C, target_pips = fill to g1, rr = "
    "target/stop; valid=1 if stop_pips>=3, else outcome blank. out_*: from the fill bar, 1m exit side, stop checked "
    "first in a bar, fill at the level, life_end = last close before life end; out_utc = open of that 1m bar. pips = "
    "side x (out_price - fill_price) x 100.\n")
BASE = ["row", "side", "N", "time_utc", "late_utc", "late_price", "pos_R", "g1", "stop_C", "stop_pips_C", "rr_C",
        "out_reason_C", "out_price_C", "out_utc_C"]


def base():
    parts = []
    for f in ("dride11_late.csv", "dride10_late.csv"):
        t = pd.read_csv(R.OUT / f, comment="#", parse_dates=["time_utc", "late_utc", "out_utc_C"])
        parts.append(t[t.N.isin(NS) & (t.alive == 1) & (t.valid_C == 1)][BASE])
    z = pd.concat(parts).sort_values(["row", "N"]).reset_index(drop=True)
    assert not z.duplicated(["row", "N"]).any()
    return z


def sma5(m1):
    """(5分足が終わった時刻, その時の SMA20)"""
    five = R.bars(m1, "5min")
    s = five.BidClose.rolling(20).mean()
    return (five.index + pd.Timedelta("5min")).values, s.to_numpy()


def find_fill(C, sg, i, k, level, stop, target):
    """level(t) = 足 t の指値。-> (足, 約定値, "") か (None, None, 理由)"""
    eo, el, xo, xl, xh = C
    for t in range(i, k):
        lv = level(t)
        if sg * eo[t] <= sg * lv + 1e-9:
            if sg * xo[t] <= sg * stop + 1e-9:
                return None, None, "stop_first"
            return t, float(eo[t]), ""
        reach = sg * el[t] <= sg * lv + 1e-9
        if sg * xl[t] <= sg * stop + 1e-9:
            if reach and sg * (lv - stop) > 1e-9:
                return t, float(lv), ""
            return None, None, "stop_first"
        if sg * xh[t] >= sg * target - 1e-9:
            return None, None, "target_first"
        if reach:
            return t, float(lv), ""
    return None, None, "no_fill"


def main():
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    T = m1.index.values
    col = {s + k: m1[s + k].to_numpy() for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}
    ends, sma = sma5(m1)
    ma_at = sma[np.searchsorted(ends, T, side="right") - 1]  # 1分足の開く時刻までに終わった足の値
    ma_at[np.searchsorted(ends, T, side="right") == 0] = np.nan
    out = []
    for q in base().itertuples():
        sg = 1 if q.side == "BUY" else -1
        ent, ex = ("Ask", "Bid") if sg > 0 else ("Bid", "Ask")
        far, near = ("Low", "High") if sg > 0 else ("High", "Low")
        C = (col[ent + "Open"], col[ent + far], col[ex + "Open"], col[ex + far], col[ex + near])
        stop, g1, late = float(q.stop_C), float(q.g1), float(q.late_price)
        i = np.searchsorted(T, q.late_utc.to_datetime64())
        assert T[i] == q.late_utc.to_datetime64() and abs(col[ent + "Open"][i] - late) < 6e-4
        end = q.time_utc.to_datetime64() + np.timedelta64(10, "D")
        j = np.searchsorted(T, end)
        for v in VARIANTS:
            for w in WS:
                rec = {c: getattr(q, c) for c in BASE}
                rec.update(variant=v, W=w, filled=0)
                out.append(rec)
                k = min(j, np.searchsorted(T, q.late_utc.to_datetime64() + np.timedelta64(w, "h")))
                if v == "MA5":
                    assert np.isfinite(ma_at[i])
                    if sg * late <= sg * ma_at[i] + 1e-9:
                        rec["reason"] = "already_through"
                        continue
                    level = ma_at.__getitem__
                else:
                    lv = round(late - sg * {"P25": .25, "P50": .5}[v] * abs(late - stop), 3)
                    level = lambda t, lv=lv: lv
                t, price, why = find_fill(C, sg, i, k, level, stop, g1)
                if t is None:
                    rec["reason"] = why
                    continue
                price = round(price, 3)
                sp = round(100 * sg * (price - stop), 1)
                tp = round(100 * sg * (g1 - price), 1)
                ok = sp >= 3 - 1e-9
                rec.update(filled=1, fill_utc=pd.Timestamp(T[t]), fill_price=price, stop_pips=sp, target_pips=tp,
                           rr=round(tp / sp, 2) if sp > 0 else np.nan, valid=int(ok))
                if not ok:
                    continue
                x, p, why = X.run(sg * col[ex + far][t:j], sg * col[ex + near][t:j], sg * col[ex + "Close"][t:j], sg,
                                  price, stop, "x0", abs(price - stop), g1, None)
                p = round(float(sg * p), 3)
                rec.update(out_utc=pd.Timestamp(T[t + x]), out_price=p, out_reason=why,
                           pips=round(100 * sg * (p - price), 1))
    cols = BASE + ["variant", "W", "filled", "reason", "fill_utc", "fill_price", "stop_pips", "target_pips", "rr",
                   "valid", "out_utc", "out_price", "out_reason", "pips"]
    t = pd.DataFrame(out)[cols]
    t["valid"] = t.valid.astype("Int64")
    with open(R.OUT / "dride17_pull.csv", "w") as f:
        f.write(HEADER)
        t.to_csv(f, index=False)
    print("base", len(base()), base().N.value_counts().sort_index().to_dict(), "lines", len(t))
    print(t.groupby(["variant", "W"]).filled.sum().to_dict())
    print(t[t.filled == 0].reason.value_counts().to_dict(), "invalid", int((t.valid == 0).sum()))


if __name__ == "__main__":
    main()
