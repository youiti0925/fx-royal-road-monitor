"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride57 の 139 回(入りは同じ)で「入ってすぐ逆へ来たら降りる」降り方を並べる。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride59_exits.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride57_state as st  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d59w")
PIP, M = st.PIP, st.M
VARS = ["X0", "E30", "E60", "E120", "F60", "E60R", "E60T"]

NOTE = """# experiment only / not traded / AI-assumed (観測専用). Rows and keys = dride57_state.csv (139). No totals. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask (chart side).
# Entry time and price (in_utc, in_price), stop, target and life end (time_utc + 10 days) are those of dride26_exits.csv. R = |in_price - stop_price|. "0.5R" levels are measured from in_price. Entry bar = the 1m bar labelled in_utc.
# <v>_pips: trade-direction (exit price - in_price) minus entry_spread_added_pips of dride57 (attempts 2-3), i.e. the same spread treatment as base_real_pips. <v>_reason. <v>_min: end of the (last) exit bar minus in_utc.
# Order inside one 1m bar: stop, then target, then the close-based rule. Stop/target fill at their level; rule exits at that 1m close.
# X0: original exit (stop / target / life_end); equals base_real_pips.
# E30 / E60 / E120: a clock-aligned 5m bar ENDING within 30 / 60 / 120 clock minutes after in_utc closes 0.5R or more against in_price -> out at that close (reason cut). No re-entry. Otherwise original exit.
# F60: if price never TOUCHED in_price + 0.5R (1m high BUY / low SELL) in the 1m bars ending within 60 minutes, and still open, out at the close of the last of those bars (reason no_move).
# E60R: after an E60 cut, the first later 5m close beyond in_price in the trade direction, before the life end, re-enters at that close (once). Real entry = close + spread (AskClose - BidClose of that 1m bar; SELL minus). New stop = that close - R (trade direction), target = the original price, same life end; walked from the next 1m bar. If that close is already at/over the target there is no re-entry. pips = first leg + second leg. reason "cut+<second reason>" if re-entered. E60R_n_re = 0/1. No other condition (the original stop may have been passed while waiting).
# E60T: E60 with a touch instead of a 5m close: during the bars ending within 60 minutes a stop sits at in_price - 0.5R (fill at that level, reason half_stop); afterwards the original stop again."""


class Data:
    def __init__(self):
        m1 = st.load()
        assert m1.index.max() < st.END
        self.T = m1.index
        self.px = {sg: tuple(m1[s + k].to_numpy() for k in ("High", "Low", "Close")) for sg, s in ((1, "Bid"), (-1, "Ask"))}
        self.spread = (m1.AskClose - m1.BidClose).to_numpy()
        bucket = m1.index.floor("5min")
        self.end5 = np.append(bucket[1:] != bucket[:-1], True)  # その 5 分の最後の 1 分足
        self.stop5 = bucket + pd.Timedelta("5min")
        self.m1 = m1


def trades():
    d = st.trades()
    t = pd.concat([pd.read_csv(st.TAB / f, comment="#", usecols=["row", "N", "time_utc"], parse_dates=["time_utc"])
                   for f in ("dride10_late.csv", "dride11_late.csv")]).drop_duplicates(["row", "N"])
    s = pd.read_csv(st.TAB / "dride57_state.csv", comment="#", parse_dates=["in_utc"],
                    usecols=st.KEY + ["entry_spread_added_pips", "base_real_pips"])
    d = d.merge(t, on=["row", "N"], how="left", validate="many_to_one").merge(s, on=st.KEY, validate="one_to_one")
    assert len(d) == 139 and d.time_utc.notna().all()
    return d


def trade(q, D):
    sg = 1 if q.side.upper() == "BUY" else -1
    hi, lo, cl = D.px[sg]
    at, e, stop, tgt = q.in_utc, float(q.in_price), float(q.stop_price), float(q.target_price)
    R = abs(e - stop)
    add = float(q.entry_spread_added_pips)
    i0 = D.T.get_loc(at)
    i1 = D.T.searchsorted(q.time_utc + pd.Timedelta("10D"))

    def fav(i):
        return hi[i] if sg > 0 else lo[i]

    def adv(i):
        return lo[i] if sg > 0 else hi[i]

    def within(i, minutes):
        return D.T[i] + M <= at + minutes * M

    def walk(start, stp, rule=None):
        """-> (足の位置, 値段, 理由)。rule(i) は足の終値で降りる時に理由を返す。"""
        for i in range(start, i1):
            if (adv(i) - stp) * sg <= 0:
                return i, stp, "stop"
            if (fav(i) - tgt) * sg >= 0:
                return i, tgt, "target"
            if rule:
                why = rule(i)
                if why:
                    return i, cl[i], why
        return i1 - 1, cl[i1 - 1], "life_end"

    def early(minutes):
        def rule(i):
            return ("cut" if D.end5[i] and D.stop5[i] <= at + minutes * M and D.stop5[i] > at
                    and (cl[i] - e) * sg <= -.5 * R + 1e-7 else None)
        return rule

    moved = [False]

    def no_move(i):
        moved[0] = moved[0] or (fav(i) - e) * sg >= .5 * R - 1e-7
        last = within(i, 60) and (i + 1 >= i1 or not within(i + 1, 60))
        return "no_move" if last and not moved[0] else None

    res = {}
    for name, rule in (("X0", None), ("E30", early(30)), ("E60", early(60)), ("E120", early(120)), ("F60", no_move)):
        i, px, why = walk(i0, stop, rule)
        res[name] = dict(i=i, price=px, reason=why, pips=(px - e) * sg / PIP - add)

    # E60R
    a = res["E60"]
    r = dict(a, n_re=0)
    if a["reason"] == "cut":
        for j in range(a["i"] + 1, i1):
            if D.end5[j] and (cl[j] - e) * sg > 1e-7:
                back = cl[j]
                if (back - tgt) * sg < 0:
                    real = back + sg * D.spread[j]
                    i, px, why = walk(j + 1, back - sg * R)
                    r = dict(i=i, price=px, reason="cut+" + why, pips=a["pips"] + (px - real) * sg / PIP, n_re=1,
                             re_i=j, re_price=back, rr2=(tgt - back) * sg >= 2 * R - 1e-7)
                break
    res["E60R"] = r

    # E60T
    half = e - sg * .5 * R
    out = None
    i = i0
    while i < i1 and within(i, 60):
        if (adv(i) - half) * sg <= 0:
            out = (i, half, "half_stop")
            break
        if (fav(i) - tgt) * sg >= 0:
            out = (i, tgt, "target")
            break
        i += 1
    i, px, why = out or walk(i, stop)
    res["E60T"] = dict(i=i, price=px, reason=why, pips=(px - e) * sg / PIP - add)
    for v in res.values():
        v["at"] = D.T[v["i"]]
        v["pips"] = round(float(v["pips"]), 2) + 0.0
        v["min"] = int((v["at"] + M - at) / M)
    return res


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = trades().iloc[:n]
    D = Data()
    print(f"exits: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows, bad, low_rr = [], 0, 0
    for k, q in enumerate(d.itertuples(index=False)):
        res = trade(q, D)
        x0 = res["X0"]
        bad += not (abs(x0["pips"] - q.base_real_pips) <= .011 and x0["at"] == q.out_utc_base
                    and abs(x0["price"] - q.out_price_base) < 6e-4 and x0["reason"] == q.reason_base)
        low_rr += res["E60R"]["n_re"] == 1 and not res["E60R"]["rr2"]
        r = {c: getattr(q, c) for c in st.KEY}
        for v in VARS:
            r.update({f"{v}_pips": res[v]["pips"], f"{v}_reason": res[v]["reason"], f"{v}_min": res[v]["min"]})
            if v == "E60R":
                r["E60R_n_re"] = res[v]["n_re"]
        rows.append(r)
        if (k + 1) % 35 == 0 or k + 1 == len(d):
            print(f"exits: {k + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else st.TAB) / "dride59_exits.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows), "X0 not equal to base (pips/time/price/reason):", int(bad),
          "re-entries with target < 2R:", int(low_rr), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
