"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 77 回:r73 の T=30 の形(30 分で勝っていなければ出る、入り直し)に「+B*R まで行ったら損切りを入値へ」だけを足して、
1 本ずつ(leg)の表を作る。合計・勝ち数・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r77_be.py [件数(時間の見積り用。表は書かない)]"""
import io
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
LOG = Path("/tmp/claude-0/s/297670254253/scratchpad/r77w/progress.log")
T = 30
BS = (None, 2, 3, 4)
NOTE = "".join("# " + s + "\n" for s in (
    "experiment only / not traded / AI-assumed. No costs, no sums. One line per entry of r68_all.csv x B x leg.",
    "Base form = r73_reentry.py with T=30, unchanged (B=none reproduces r73_reentry.csv T=30, asserted). BUY Bid, SELL "
    "Ask; 1m bars. Columns row..after_base_out as in r73_reentry.csv (see its comment lines).",
    "B = none,2,3,4. Within any leg, after a bar whose favourable extreme is >= B x R above the leg entry (R = that "
    "leg's own stop distance), from the NEXT bar the stop is the leg entry price: a bar touching it gives "
    "leg_reason=be at that price (checked before the target and before the farther original stop). The 30-minute "
    "flat_exit is unchanged and is checked first at its time. No re-entry after be.",
    "leg_peak_r = best favourable move from the leg entry in this leg's own R (0 if none). The favourable side of a "
    "stop or be exit bar is not counted; a target exit bar counts as the target.",
    "be_gap_pips (be only) = how far the exit bar's open was already beyond the entry price (fill still at entry).",
    "be_then_target (be only) = yes if a later bar (after the be bar, within the life) reached the original target, "
    "whether or not the stop was touched before it.",
    "be_then_stop (be only) = yes if the leg's original stop price was reached BEFORE the target (the be bar itself "
    "included for the stop, since price goes through entry first; same later bar: stop first). So 'target first' = "
    "be_then_target yes and be_then_stop no.",
    "Life end = signal_utc + 10 days; data at or after 2024-02-01 is not read.",
))


def leg(c, q, sg, start, price, stop, b, end):
    """-> (出た足の番号, 値段, 理由, 山R, +B*R に届いた足の番号 or None)。b=None は r73 の leg と同じ。"""
    px = c.px[sg]
    O, H, L, C = (px[k].values for k in "ohlc")
    i0, iend = c.at(start), c.at(end)
    assert i0 < iend
    risk = sg * (price - stop)
    r_of = lambda p: sg * (p - price) / risk
    check = start + T * MI
    checked, peak, armed = False, 0.0, None
    for i in range(i0, iend):
        if not checked and c.T[i] >= np.datetime64(check):
            checked = True
            assert i > i0, (q.row, q.N, start, "no bar inside the first T minutes")
            if sg * (C[i - 1] - price) <= 1e-9:
                return i - 1, float(C[i - 1]), "flat_exit", peak, armed
        fav, bad = (H[i], L[i]) if sg > 0 else (L[i], H[i])
        if armed is not None and ((bad <= price) if sg > 0 else (bad >= price)):
            return i, float(price), "be", peak, armed
        if (bad <= stop) if sg > 0 else (bad >= stop):
            return i, float(stop), "stop", peak, armed
        if (fav >= q.target) if sg > 0 else (fav <= q.target):
            return i, float(q.target), "target", max(peak, r_of(q.target)), armed
        peak = max(peak, r_of(fav))
        if b is not None and armed is None and r_of(fav) >= b - 1e-6:
            armed = i
    return iend - 1, float(C[iend - 1]), "life_end", peak, armed


def after_be(c, q, sg, out_i, stop, end):
    """-> (後で利確に届いたか, 利確より先に元の損切りに届いたか)。"""
    px = c.px[sg]
    H, L = px.h.values, px.l.values
    a, iend = out_i + 1, c.at(end)
    hs = (L[out_i:iend] <= stop) if sg > 0 else (H[out_i:iend] >= stop)
    ht = (H[a:iend] >= q.target) if sg > 0 else (L[a:iend] <= q.target)
    ts = out_i + int(np.argmax(hs)) if hs.any() else None
    tt = a + int(np.argmax(ht)) if ht.any() else None
    return "yes" if tt is not None else "no", "yes" if ts is not None and (tt is None or ts <= tt) else "no"


def one(c, q, b):
    sg = 1 if q.side.lower() == "buy" else -1
    px = c.px[sg]
    end = pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
    start, price, stop = q.t, float(q.entry_price), float(q.stop_price)
    out = []
    for n in range(1, R73.MAX_LEGS + 1):
        i, p, why, peak, _ = leg(c, q, sg, start, price, stop, b, end)
        ok, risk, _, _ = picture_gate.check(sg, price, stop, q.target)
        seen = px.iloc[c.at(q.t):c.at(start)]
        touched = len(seen) and ((seen.l.min() <= q.stop_price) if sg > 0 else (seen.h.max() >= q.stop_price))
        r = {k: getattr(q, k) for k in K.KEYS}
        r.update(T=T, leg=n, leg_entry_utc=start, leg_entry_price=round(price, 5), leg_stop_price=round(stop, 5),
                 leg_stop_pips=risk, target=q.target, rr_ok="yes" if ok else "no", leg_out_utc=pd.Timestamp(c.T[i]),
                 leg_out_price=round(p, 5), leg_reason=why, touched_orig_stop="yes" if touched else "no",
                 after_base_out="yes" if start > pd.Timestamp(q.out_utc) else "no",
                 B="none" if b is None else b, leg_peak_r=round(float(peak), 2), be_gap_pips="",
                 be_then_target="", be_then_stop="")
        if why == "be":
            r["be_gap_pips"] = round(max(float(sg * (price - px.o.values[i]) * 100), 0.0), 1)
            r["be_then_target"], r["be_then_stop"] = after_be(c, q, sg, i, stop, end)
        out.append(r)
        if why != "flat_exit" or n == R73.MAX_LEGS:
            break
        nxt = R73.reentry(c, q, sg, start + T * MI, end)
        if nxt is None:
            break
        start, price, stop = nxt
    return out


def log(s):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")
    print(s)


def check_base(o):
    old = pd.read_csv(TAB / "r73_reentry.csv", comment="#")
    old = old[old["T"] == T].reset_index(drop=True)
    buf = io.StringIO()
    o[o.B == "none"][list(old.columns)].to_csv(buf, index=False)
    buf.seek(0)
    pd.testing.assert_frame_equal(pd.read_csv(buf), old, check_exact=True)
    return len(old)


def main():
    t0 = time.time()
    c = K.R.Ctx()
    assert c.T[-1] < np.datetime64("2024-02-01")
    t1 = time.time()
    d = R73.entries()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(d)
    out = [r for q in d.head(n).itertuples(index=False) for b in BS for r in one(c, q, b)]
    t2 = time.time()
    if n < len(d):
        log(f"estimate: load {t1 - t0:.1f}s, {n} rows {t2 - t1:.2f}s -> 152 rows about {(t2 - t1) * len(d) / n:.1f}s")
        return
    o = pd.DataFrame(out)
    m = check_base(o)
    with open(TAB / "r77_be.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE)
        o.to_csv(fh, index=False)
    log(f"be done {time.time() - t0:.1f}s rows {len(o)}; B=none equals r73_reentry.csv T=30 exactly ({m} rows)")
    log("rows per B " + str(o.groupby("B", sort=False).size().to_dict()))
    log("be legs per B " + str(o[o.leg_reason == "be"].groupby("B").size().to_dict()))


if __name__ == "__main__":
    main()
