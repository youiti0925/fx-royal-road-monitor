"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 73 回:r68_all の 152 回で「勢いが出なければすぐ出る。勢いを確かめたら入り直す」を 1 分足でたどり、
1 本ずつ(leg)の表を作る。合計・勝ち数・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r73_reentry.py [件数(時間の見積り用。表は書かない)]"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r69_cols as K                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = K.TAB, K.MI
LOG = Path("/tmp/claude-0/s/297670254253/scratchpad/r73w/progress.log")
TS = (15, 30)
MAX_LEGS = 3
NOTE = (
    "# experiment only / not traded / AI-assumed. No costs, no sums. One line per leg; all entries of r68_all.csv, "
    "T=15 and 30 minutes. row,N,attempt,side,entry_utc = keys of the original entry. leg 1 = original entry/stop/target. "
    "BUY uses Bid, SELL Ask. 1m bars; stop first within a bar, then target, fill at the level. flat_exit: at leg entry+T, "
    "if the close of the last 1m bar before it is not in profit (buy <= leg entry, sell >=), out at that close "
    "(leg_out_utc = open time of that bar, as for all exits). Life end = signal_utc (r53_stops.csv) + 10 days; close of "
    "the last bar before it = life_end. Re-entry (after a flat_exit, bars opening at/after leg entry+T): first 1m CLOSE "
    "above (sell: below) the highest high (lowest low) of bars in [original entry_utc, latest flat-exit time = leg "
    "entry+T); leg_entry_utc = end of that bar, price = its close; stop = lowest low (highest high) of bars from the flat "
    "exit through the signal bar; same target; up to 3 legs. A signal bar is skipped if its stop distance would be 0; "
    "watching ends if a signal close is at/beyond the target. rr_ok: target distance >= 2 x stop distance (information, "
    "leg is recorded either way). touched_orig_stop: a bar in [original entry_utc, leg_entry_utc) reached the original "
    "stop_price (watching goes on regardless). after_base_out: leg_entry_utc is later than the r68_all base out_utc "
    "(drop these to read 'no leg may start after base out_utc').\n")


def leg(c, q, sg, start, price, stop, t_min, end):
    """start 以降の足でたどる。-> (出た足の開始時刻, 値段, 理由)"""
    px = c.px[sg]
    H, L, C = px.h.values, px.l.values, px.c.values
    i0, iend = c.at(start), c.at(end)
    assert i0 < iend
    check = start + t_min * MI
    checked = False
    for i in range(i0, iend):
        if not checked and c.T[i] >= np.datetime64(check):
            checked = True
            assert i > i0, (q.row, q.N, start, "no bar inside the first T minutes")
            if sg * (C[i - 1] - price) <= 1e-9:
                return pd.Timestamp(c.T[i - 1]), float(C[i - 1]), "flat_exit"
        if (L[i] <= stop) if sg > 0 else (H[i] >= stop):
            return pd.Timestamp(c.T[i]), float(stop), "stop"
        if (H[i] >= q.target) if sg > 0 else (L[i] <= q.target):
            return pd.Timestamp(c.T[i]), float(q.target), "target"
    return pd.Timestamp(c.T[iend - 1]), float(C[iend - 1]), "life_end"


def reentry(c, q, sg, flat, end):
    """-> (入る時刻, 値段, 損切り) か None。flat = 前の leg の entry+T。"""
    px = c.px[sg]
    H, L, C = px.h.values, px.l.values, px.c.values
    a, b, iend = c.at(q.t), c.at(flat), c.at(end)
    ext = H[a:b].max() if sg > 0 else L[a:b].min()
    worst = np.inf                                  # sg を掛けた値で一番悪い所
    for i in range(b, iend - 1):                    # 入った後に足が 1 本は要る
        worst = min(worst, sg * (L[i] if sg > 0 else H[i]))
        if sg * (C[i] - ext) <= 1e-9:
            continue
        price, stop = float(C[i]), float(sg * worst)
        if sg * (price - stop) * 100 < .05:
            continue
        if sg * (q.target - price) <= 1e-9:
            return None
        return pd.Timestamp(c.T[i]) + MI, price, stop
    return None


def one(c, q, t_min):
    sg = 1 if q.side.lower() == "buy" else -1
    px = c.px[sg]
    end = pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
    start, price, stop = q.t, float(q.entry_price), float(q.stop_price)
    out = []
    for n in range(1, MAX_LEGS + 1):
        t, p, why = leg(c, q, sg, start, price, stop, t_min, end)
        ok, risk, _, _ = picture_gate.check(sg, price, stop, q.target)
        seen = px.iloc[c.at(q.t):c.at(start)]
        touched = len(seen) and ((seen.l.min() <= q.stop_price) if sg > 0 else (seen.h.max() >= q.stop_price))
        r = {k: getattr(q, k) for k in K.KEYS}
        r.update(T=t_min, leg=n, leg_entry_utc=start, leg_entry_price=round(price, 5), leg_stop_price=round(stop, 5),
                 leg_stop_pips=risk, target=q.target, rr_ok="yes" if ok else "no", leg_out_utc=t,
                 leg_out_price=round(p, 5), leg_reason=why, touched_orig_stop="yes" if touched else "no",
                 after_base_out="yes" if start > pd.Timestamp(q.out_utc) else "no")
        out.append(r)
        if why != "flat_exit" or n == MAX_LEGS:
            break
        nxt = reentry(c, q, sg, start + t_min * MI, end)
        if nxt is None:
            break
        start, price, stop = nxt
    return out


def entries():
    d = pd.read_csv(TAB / "r68_all.csv", comment="#", usecols=K.USE + ["out_utc"])
    s = pd.read_csv(TAB / "r53_stops.csv", comment="#", usecols=["row", "N", "signal_utc"])
    d = d.merge(s, on=["row", "N"], how="left", validate="many_to_one")
    assert len(d) == 152 and d.signal_utc.notna().all()
    d["t"] = pd.to_datetime(d.entry_utc)
    return d


def log(s):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")
    print(s)


def main():
    t0 = time.time()
    c = K.R.Ctx()
    assert c.T[-1] < np.datetime64("2024-02-01")
    t1 = time.time()
    d = entries()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(d)
    out = [r for q in d.head(n).itertuples(index=False) for t in TS for r in one(c, q, t)]
    t2 = time.time()
    if n < len(d):
        log(f"estimate: load {t1 - t0:.1f}s, {n} rows {t2 - t1:.2f}s -> 152 rows about {(t2 - t1) * len(d) / n:.1f}s")
        return
    o = pd.DataFrame(out)
    with open(TAB / "r73_reentry.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE)
        o.to_csv(fh, index=False)
    log(f"reentry done {t2 - t0:.1f}s legs per T {o.groupby('T').size().to_dict()}")
    log("rows per T,leg " + str(o.groupby(["T", "leg"]).size().to_dict()))
    log("rows per T,leg with after_base_out=no " + str(o[o.after_base_out == "no"].groupby(["T", "leg"]).size().to_dict()))


if __name__ == "__main__":
    main()
