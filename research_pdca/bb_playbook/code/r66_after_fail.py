"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 66 回:第 59 回の入りが損切りになった後、値段がどう動いたかを反対側から測る表。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r66_after_fail.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB, CUT                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

CHECK = (30, 60, 120, 240, 480)
MI = pd.Timedelta(minutes=1)
KEYS = ["row", "N", "side", "attempt", "entry_utc", "entry_price", "stop_price"]
RULE = ("# experiment only / not traded / AI-assumed. One line per failed entry (r61_path.csv reason=stop, first of each "
        "side+entry_utc+stop_price). fail_utc = 1m bar in which the stop was hit; fail_price = stop_price (gaps ignored). "
        "Opposite side: sell uses Ask, buy uses Bid. range_far = highest Ask high (failed buy) / lowest Bid low (failed "
        "sell) of the 1m bars from entry_utc up to before fail_utc, plus the open of the fail bar (rest of that bar "
        "ignored). opp_stop = range_far +/- 1.0 pip. Walk uses 1m bars opening after fail_utc (the fail bar is not used) "
        "and before fail_utc+T. opp_fav_T >= 0, opp_adv_T <= 0, pips, opposite-side favourable positive; all T columns "
        "blank if fail_utc+T is past the data end 2024-02-01 or no bar. t_*_min = minutes from fail_utc to the end of "
        "the first such 1m bar within 480 min; 1R/2R = 1x/2x opp_stop_pips, only in bars before the opp_stop bar. UTC.\n")


def main():
    m1 = load()
    assert m1.t.max() < CUT
    T = m1.t.values
    px = {sg: tuple(m1[p + c].values for c in ("Open", "High", "Low", "Close")) for sg, p in ((1, "Bid"), (-1, "Ask"))}
    at = lambda ts: int(np.searchsorted(T, np.datetime64(ts)))
    d = pd.read_csv(TAB / "r61_path.csv", comment="#", usecols=KEYS + ["out_utc", "reason"])
    d = d[d.reason == "stop"].copy()
    d["_t"] = pd.to_datetime(d.entry_utc)
    d = d.sort_values(["_t", "row", "N", "attempt"], kind="stable").drop_duplicates(["side", "entry_utc", "stop_price"])
    rows = []
    for q in d.itertuples(index=False):
        opp = -1 if q.side.lower() == "buy" else 1          # 反対側の向き
        O, H, L, C = px[opp]
        entry, fail = pd.Timestamp(q.entry_utc), pd.Timestamp(q.out_utc)
        ie, j = at(entry), at(fail)
        assert pd.Timestamp(T[j]) == fail and j >= ie, (q.row, q.N)
        far = float(max(H[ie:j].max(initial=-np.inf), O[j]) if opp < 0 else min(L[ie:j].min(initial=np.inf), O[j]))
        fp = q.stop_price
        ostop = round(far - opp * .01, 5)
        risk = round(opp * (fp - ostop) * 100, 2)
        assert risk > 0, (q.row, q.N, fp, ostop)
        r = {k: getattr(q, k) for k in KEYS}
        r.update(fail_utc=q.out_utc, fail_price=fp, opp_side="buy" if opp > 0 else "sell", range_far=round(far, 5),
                 opp_stop=ostop, opp_stop_pips=risk, minutes_entry_to_fail=int((fail - entry) / MI))
        fav = 100 * opp * ((H if opp > 0 else L) - fp)
        adv = 100 * opp * ((L if opp > 0 else H) - fp)
        for t in CHECK:
            k = at(fail + t * MI)
            ok = fail + t * MI <= CUT and k > j + 1
            r[f"opp_fav_{t}"] = round(max(float(fav[j + 1:k].max()), 0.0), 2) if ok else None
            r[f"opp_adv_{t}"] = round(min(float(adv[j + 1:k].min()), 0.0), 2) if ok else None
            r[f"opp_close_{t}"] = round(float(opp * (C[k - 1] - fp) * 100), 2) if ok else None
        a, b = j + 1, at(fail + 480 * MI)
        mins = lambda i: int((pd.Timestamp(T[a + i]) + MI - fail) / MI)
        hit = np.flatnonzero(adv[a:b] <= -risk + 1e-6)
        r["t_opp_stop_min"] = mins(hit[0]) if len(hit) else None
        before = fav[a:a + hit[0]] if len(hit) else fav[a:b]
        for n in (1, 2):
            up = np.flatnonzero(before >= n * risk - 1e-6)
            r[f"t_opp_{n}R_min"] = mins(up[0]) if len(up) else None
        rows.append(r)
    o = pd.DataFrame(rows)
    for c in o.columns:
        if c.startswith("t_opp"):
            o[c] = o[c].astype("Int64")
    with open(TAB / "r66_after_fail.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        o.to_csv(fh, index=False)
    print("lines", len(o), "buy/sell failed", o.side.value_counts().to_dict(),
          "blank480", int(o.opp_close_480.isna().sum()))


if __name__ == "__main__":
    main()
