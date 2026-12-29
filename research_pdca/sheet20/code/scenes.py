"""python -B scenes.py : rebuild eye_test2's 269 candidates from the M1 files, check them against its saved key, pick 20. 実験.
Writes ../tables/scenes.csv (no outcome column). Draws nothing, counts no result."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]
sys.path.insert(0, str(R / "research_pdca/zone_shape/code"))
import numpy as np, pandas as pd
import zs, own                                   # zone_shape detector (unchanged), independent M1 loader
from part3 import bars, compute, group

KEY = R / "research_pdca/eye_test2/answers/score_all/answers_all_rows.csv"


def main():
    m = own.load(); m = m[(m.t >= pd.Timestamp("2022-02-11")) & (m.t < pd.Timestamp("2024-02-01"))].reset_index(drop=True)
    g = m.groupby(m.t.dt.floor("5min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    b = {k: g[k].values for k in "ohlc"}
    b["start"] = g.index.values.astype("datetime64[ns]"); b["end"] = (g.index + pd.Timedelta("5min")).values.astype("datetime64[ns]")
    pc = np.r_[b["c"][0], b["c"][:-1]]; tr = np.maximum(b["h"], pc) - np.minimum(b["l"], pc)
    a = np.full(len(tr), np.nan); v = tr[0]
    for i in range(len(tr)):
        v = tr[i] if i == 0 else v + (tr[i] - v) / 14
        if i >= 13: a[i] = v
    b["a"] = a
    sig = zs.detect(b, "LS"); assert len(sig) == 560, len(sig)
    B = bars(); WV = compute(B); t = m.t.values; C = []
    for s in sorted(sig, key=lambda s: s["end"]):
        g_, pct, _ = group(B["H4"], WV["R3x"], b, s, s["side"])
        if g_ in ("no wave", "against the wave") or not -1e-9 <= pct <= 78.6 + 1e-9: continue
        i = int(np.searchsorted(t, s["end"]))
        if i >= len(t): continue
        px = max(m.AskOpen.values[i], m.BidOpen.values[i] + 0.004) if s["side"] > 0 else m.BidOpen.values[i]     # spread floor 0.4 pip, as zone_shape
        if s["side"] * (px - s["stop"]) <= 0: continue
        st = b["start"]
        C.append(dict(T=pd.Timestamp(s["end"]), side=s["side"], p1=float(s["p1"]), p2=float(s["p2"]), neck=float(s["neck"]), entry=float(px),
                      stop=float(s["stop"]), t1=pd.Timestamp(st[s["i1"]]), tn=pd.Timestamp(st[s["iN"]]), t2=pd.Timestamp(st[s["i2"]]), entry_time=pd.Timestamp(t[i])))
    K = pd.read_csv(KEY, parse_dates=["time_utc"])
    total = round(float(K.mech_pips.sum()))
    print("rebuilt candidates", len(C), "| key rows", len(K), "| key mechanical sum", total)
    assert len(C) == 269 and len(K) == 269 and total == 1434
    K = K.set_index("time_utc"); bad = []
    for c in C:
        r = K.loc[c["T"]]
        assert (1 if r.real_side == "buy" else -1) == c["side"] and abs(r.neck - c["neck"]) < 1e-9 and abs(r.p1 - c["p1"]) < 1e-9
        d = (abs(r.p2 - c["p2"]), abs(r.mech_stop - c["stop"]), abs(r.mech_entry - c["entry"]))
        if not (d[0] < 1e-9 and d[1] < 2e-3 and d[2] < 1e-9): bad.append((str(c["T"]), d))
    print("differences from the key", len(bad), bad[:8]); assert not bad
    pick = np.sort(np.random.default_rng(20261229).choice(len(C), 20, replace=False))
    rows = [dict(id=f"s{n:02d}", candidate_no=int(k) + 1, decision_utc=str(c["T"]), decision_jst=str(c["T"] + pd.Timedelta("9h")),
                 side="buy" if c["side"] > 0 else "sell", extreme1=round(c["p1"], 3), extreme2=round(c["p2"], 3), neckline=round(c["neck"], 3),
                 entry=round(c["entry"], 3), stop=repr(c["stop"]), extreme1_bar_utc=str(c["t1"]), neck_bar_utc=str(c["tn"]),
                 extreme2_bar_utc=str(c["t2"]), entry_minute_utc=str(c["entry_time"])) for n, (k, c) in enumerate(((k, C[k]) for k in pick), 1)]
    (HERE / "tables").mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(HERE / "tables/scenes.csv", index=False)
    for r in rows: print(r["id"], r["decision_jst"], r["side"], r["entry_minute_utc"] != r["decision_utc"])


main()
