"""Auditor step 2: own M1 reader and own trade simulation for one pair (all its originals, both targets).
Reads only data/ohlc/fxcm_m1/<PAIR>_m1_2022..2025 and stops reading at 2025-07-01."""
import subprocess, sys, io
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
pair = sys.argv[1]; PIP = 0.01 if pair.endswith("JPY") else 0.0001
TFSEC = {"M15": 900, "H1": 3600, "H4": 14400}
fr = []
for y in (2022, 2023, 2024, 2025):
    f = ROOT/"data/ohlc/fxcm_m1"/f"{pair}_m1_{y}.csv.gz"
    cmd = f"zcat {f}" + (" | awk -F, 'NR>1 && substr($1,1,2)>=\"07\"{exit} {print}'" if y == 2025 else "")
    x = pd.read_csv(io.BytesIO(subprocess.run(cmd, shell=True, capture_output=True).stdout))
    x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); fr.append(x)
m = pd.concat(fr).drop_duplicates("t").sort_values("t").reset_index(drop=True)
assert m.t.max() < pd.Timestamp("2025-07-01"), m.t.max()
ts = m.t.values; bo, bh, bl, bc = (m[c].values for c in ("BidOpen","BidHigh","BidLow","BidClose"))
ao, ah, al, ac = (m[c].values for c in ("AskOpen","AskHigh","AskLow","AskClose"))
print(pair, "M1 rows", len(m), m.t.min(), m.t.max(), "median spread pips", round(float(np.median(ao-bo))/PIP, 2))
NY = ZoneInfo("America/New_York")
def fri_close_utc(t):
    """Friday 17:00 New York of the trading week that contains UTC time t (a week runs Sun 17:00 to Fri 17:00 NY)."""
    loc = pd.Timestamp(t).tz_localize("UTC").tz_convert(NY)
    d = (loc + pd.Timedelta(hours=7)).normalize()          # trading day label
    fri = d - pd.Timedelta(days=d.weekday()) + pd.Timedelta(days=4)
    return pd.Timestamp(fri.tz_localize(None) + pd.Timedelta(hours=17), tz=NY).tz_convert("UTC").tz_localize(None)
d = pd.read_csv(HERE/"a1_scored.csv"); g = d[d.pair == pair]
rows = []
for r in g.itertuples():
    sc = pd.Timestamp(r.t_decision_utc); sec = TFSEC[r.tf]
    # key check: P must be the last bid close before the decision time; the decision bar holds only earlier minutes
    j = int(np.searchsorted(ts, np.datetime64(sc)))
    p_m1 = bc[j-1]; in_bar = ts[j-1] >= np.datetime64(sc - pd.Timedelta(seconds=sec))
    i = j
    base = dict(image=r.image, P_ok=bool(abs(p_m1 - r.P) < 1e-9 and in_bar), stop_side_ok=bool(r.side*(r.P-r.stop) > 0))
    if i >= len(ts) or (ts[i] - np.datetime64(sc)) > np.timedelta64(60, "m"):
        rows.append({**base, "skip": "no_bar"}); continue
    fc = fri_close_utc(ts[i]); op = fc - pd.Timedelta(days=5)
    if not (op + pd.Timedelta(hours=2) <= pd.Timestamp(ts[i]) < fc - pd.Timedelta(hours=2)):
        rows.append({**base, "skip": "week_edge"}); continue
    side = int(r.side); entry = ao[i] if side > 0 else bo[i]; risk = side*(entry - r.stop)
    if risk <= 0:
        rows.append({**base, "skip": "beyond_stop"}); continue
    dl = np.datetime64(sc + pd.Timedelta(seconds=3*int(r.width)*sec))
    wk_end = int(np.searchsorted(ts, np.datetime64(fc + pd.Timedelta(hours=6))))  # first bar of the next week
    out = dict(base, skip="", entry_time=pd.Timestamp(ts[i]), entry=entry, risk_pips=risk/PIP, delay_s=(ts[i]-np.datetime64(sc))/np.timedelta64(1,"s"))
    for tr in (1.0, 1.5):
        target = entry + side*tr*risk; k = i; px = None
        while True:
            if k >= wk_end or k >= len(ts):                # week (or data) ended: last bar's close
                k = min(wk_end, len(ts)) - 1; px, why = (bc[k] if side > 0 else ac[k]), "week_end"; break
            if ts[k] >= dl:                                 # deadline: this bar's open
                px, why = (bo[k] if side > 0 else ao[k]), "time"; break
            lo, hi, opn = (bl[k], bh[k], bo[k]) if side > 0 else (al[k], ah[k], ao[k])
            if (side > 0 and lo <= r.stop) or (side < 0 and hi >= r.stop):
                px, why = (min(r.stop, opn) if side > 0 else max(r.stop, opn)), "stop"; break
            if (side > 0 and hi >= target) or (side < 0 and lo <= target):
                px, why = target, "target"; break
            k += 1
        gross = side*(px - entry)/PIP
        out[f"R{tr}"] = (gross - 0.3)/(risk/PIP); out[f"why{tr}"] = why; out[f"exit{tr}"] = pd.Timestamp(ts[k])
    rows.append(out)
o = pd.DataFrame(rows); o.to_csv(HERE/f"a2_{pair}.csv", index=False)
print("n", len(o), "P_ok", int(o.P_ok.sum()), "stop_side_ok", int(o.stop_side_ok.sum()), "skips", o.skip.value_counts().to_dict())
print("entry delay s: max", o.delay_s.max(), "share 0:", (o.delay_s == 0).mean().round(3), "| last exit", max(o["exit1.0"].max(), o["exit1.5"].max()))
