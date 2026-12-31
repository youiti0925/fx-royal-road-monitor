"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 76 回:r68_all の 152 回で「+1R の後、山から X*R 戻したら出る。その山を終値で越えたら入り直す」を 1 分足でたどり、
1 本ずつ(leg)の表を作る。合計・勝ち数・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r76_reentry.py [件数(時間の見積り用。表は書かない)]"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r69_cols as K                                                         # noqa: E402
import r73_reentry as R73                                                    # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = K.TAB, K.MI
LOG = Path("/tmp/claude-0/s/297670254253/scratchpad/r76w/progress.log")
XS = (1.0, 1.5, 2.0)
MAX_LEGS = 4
EPS = 1e-6
NOTE = "".join("# " + s + "\n" for s in (
    "experiment only / not traded / AI-assumed. No costs, no sums. One line per entry of r68_all.csv x X x leg. BUY uses "
    "Bid, SELL Ask; pips = 0.01; R = the ORIGINAL stop_pips in every leg. 1m bars.",
    "row,N,attempt,side,entry_utc = keys of the original entry. X = give-back in R. leg = 1 (original entry and stop) "
    "to 4. leg_entry_utc / leg_entry_price = for re-entries the end of the signal bar and its close. leg_stop_price / "
    "leg_stop_pips = this leg's fixed stop and its distance. target = the original target price (all legs).",
    "rr_ok = yes if target distance >= 2 x stop distance. A leg with rr_ok=no is still walked and recorded, but no leg "
    "follows it (drop these rows if such a re-entry is not to be taken).",
    "Exit (r75 trail rule): armed from the bar AFTER the leg's first bar reaching +1R above its own entry; level = peak "
    "of the leg's earlier bars - X*R; reached -> out at the level (before that bar's new high, the target and a farther "
    "stop). If the fixed stop is at or nearer than the level, the stop applies. Otherwise stop first within a bar, then "
    "target; fill at the level.",
    "leg_out_utc = open time of the exit bar. leg_out_price. leg_reason = stop / target / trail / life_end (life end = "
    "signal_utc of r53_stops.csv + 10 days, close of the last bar before it, as r73_reentry.py).",
    "leg_peak_r = best favourable move from this leg's entry, in R, written 0 if none. On a trail or stop exit bar the "
    "favourable side is not counted; on a target exit bar it is the target.",
    "Re-entry (only after reason=trail): first 1m CLOSE above (sell: below) the peak that was in force at the trail exit "
    "(highest high / lowest low of the leg's bars before the exit bar), bars opening after the exit bar, within the same "
    "life. leg_stop_price of the new leg = lowest low (highest high) from the trail exit bar through the signal bar. A "
    "signal bar with 0 stop distance is skipped; watching ends if a signal close is at/beyond the target.",
    "chain_end = filled on the last leg of each entry x X: exit (stop/target/life_end), rr_no, max_legs, no_reentry "
    "(trail exit, no signal within life), at_target (the signal close was at/beyond the target).",
    "trail_gap_pips = for reason=trail, how far the exit bar's open was already beyond the level (0 if not).",
    "touched_orig_stop = yes if a bar in [original entry_utc, leg_entry_utc) reached the original stop_price "
    "(watching goes on regardless). after_base_out = yes if leg_entry_utc is later than the r68_all out_utc.",
))


def leg(c, q, sg, start, price, stop, x, end):
    """-> (出た足の番号, 値段, 理由, 山R, その時の山の値段, すき間pips)"""
    px = c.px[sg]
    O, H, L, C = (px[k].values for k in "ohlc")
    i0, iend = c.at(start), c.at(end)
    assert i0 < iend
    sp = float(q.stop_pips)
    r_of = lambda p: sg * (p - price) * 100 / sp
    peak, ext, armed = 0.0, None, False
    for i in range(i0, iend):
        fav_p, bad_p = (H[i], L[i]) if sg > 0 else (L[i], H[i])
        stopped = (bad_p <= stop) if sg > 0 else (bad_p >= stop)
        if armed:
            level = peak - x
            lp = price + sg * level * sp / 100
            if r_of(bad_p) <= level + 1e-9 and sg * (lp - stop) > 1e-7:
                return i, float(lp), "trail", peak, ext, round(max(float(sg * (lp - O[i]) * 100), 0.0), 1)
        if stopped:
            return i, float(stop), "stop", peak, ext, ""
        if (fav_p >= q.target) if sg > 0 else (fav_p <= q.target):
            return i, float(q.target), "target", max(peak, r_of(q.target)), ext, ""
        peak = max(peak, r_of(fav_p))
        ext = fav_p if ext is None or sg * (fav_p - ext) > 0 else ext
        armed = armed or r_of(fav_p) >= 1 - EPS
    return iend - 1, float(C[iend - 1]), "life_end", peak, ext, ""


def reentry(c, q, sg, out_i, ext, end):
    """-> (入る時刻, 値段, 損切り)、または理由の文字。"""
    px = c.px[sg]
    H, L, C = px.h.values, px.l.values, px.c.values
    bad = L if sg > 0 else H
    worst = sg * bad[out_i]                          # sg を掛けた値で一番悪い所
    for i in range(out_i + 1, c.at(end) - 1):        # 入った後に足が 1 本は要る
        worst = min(worst, sg * bad[i])
        if sg * (C[i] - ext) <= 1e-9:
            continue
        price, stop = float(C[i]), float(sg * worst)
        if sg * (price - stop) * 100 < .05:
            continue
        if sg * (q.target - price) <= 1e-9:
            return "at_target"
        return pd.Timestamp(c.T[i]) + MI, price, stop
    return "no_reentry"


def one(c, q, x):
    sg = 1 if q.side.lower() == "buy" else -1
    px = c.px[sg]
    end = pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
    start, price, stop = q.t, float(q.entry_price), float(q.stop_price)
    out = []
    for n in range(1, MAX_LEGS + 1):
        i, p, why, peak, ext, gap = leg(c, q, sg, start, price, stop, x, end)
        ok, risk, _, _ = picture_gate.check(sg, price, stop, q.target)
        seen = px.iloc[c.at(q.t):c.at(start)]
        touched = len(seen) and ((seen.l.min() <= q.stop_price) if sg > 0 else (seen.h.max() >= q.stop_price))
        r = {k: getattr(q, k) for k in K.KEYS}
        r.update(X=x, leg=n, leg_entry_utc=start, leg_entry_price=round(price, 5), leg_stop_price=round(stop, 5),
                 leg_stop_pips=risk, target=q.target, rr_ok="yes" if ok else "no", leg_out_utc=pd.Timestamp(c.T[i]),
                 leg_out_price=round(p, 5), leg_reason=why, leg_peak_r=round(float(peak), 2), chain_end="",
                 trail_gap_pips=gap, touched_orig_stop="yes" if touched else "no",
                 after_base_out="yes" if start > pd.Timestamp(q.out_utc) else "no")
        out.append(r)
        if why != "trail":
            r["chain_end"] = "exit"
        elif not ok:
            r["chain_end"] = "rr_no"
        elif n == MAX_LEGS:
            r["chain_end"] = "max_legs"
        else:
            nxt = reentry(c, q, sg, i, ext, end)
            if isinstance(nxt, str):
                r["chain_end"] = nxt
            else:
                start, price, stop = nxt
                continue
        if not ok:
            r["chain_end"] = "rr_no"
        break
    return out


def log(s):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")
    print(s)


def check(o, d):
    """1 本目が r75_giveback(届いた回)と r68_all(届かない回)に一致するか。"""
    g = pd.read_csv(TAB / "r75_giveback.csv", comment="#")
    base = d.set_index(K.KEYS)
    for x in XS:
        a = o[(o.X == x) & (o.leg == 1)].set_index(K.KEYS)
        assert len(a) == 152
        gg = g.set_index(K.KEYS)
        for k, r in a.iterrows():
            sg = 1 if k[3].lower() == "buy" else -1
            pips = sg * (r.leg_out_price - base.loc[k].entry_price) * 100
            if k in gg.index:
                w = gg.loc[k]
                assert abs(pips - w[f"trail{x:.1f}_out_pips"]) < .051 and r.leg_reason == w[f"trail{x:.1f}_reason"], (k, x)
                assert (r.leg_out_utc - pd.Timestamp(k[4])) / MI == w[f"trail{x:.1f}_min"], (k, x)
            else:
                assert r.leg_reason == base.loc[k].reason and r.leg_out_utc == pd.Timestamp(base.loc[k].out_utc), (k, x)


def main():
    t0 = time.time()
    c = K.R.Ctx()
    assert c.T[-1] < np.datetime64("2024-02-01")
    t1 = time.time()
    d = R73.entries()
    extra = pd.read_csv(TAB / "r68_all.csv", comment="#", usecols=K.KEYS + ["out_price", "reason"])
    d = d.merge(extra, on=K.KEYS, validate="one_to_one")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(d)
    out = [r for q in d.head(n).itertuples(index=False) for x in XS for r in one(c, q, x)]
    t2 = time.time()
    if n < len(d):
        log(f"estimate: load {t1 - t0:.1f}s, {n} rows {t2 - t1:.2f}s -> 152 rows about {(t2 - t1) * len(d) / n:.1f}s")
        return
    o = pd.DataFrame(out)
    check(o, d)
    with open(TAB / "r76_reentry.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE)
        o.to_csv(fh, index=False)
    log(f"reentry done {time.time() - t0:.1f}s rows {len(o)}; leg 1 matches r75_giveback / r68_all")
    log("rows per X,leg " + str(o.groupby(["X", "leg"]).size().to_dict()))
    log("rows per X,leg with rr_ok=yes " + str(o[o.rr_ok == "yes"].groupby(["X", "leg"]).size().to_dict()))


if __name__ == "__main__":
    main()
