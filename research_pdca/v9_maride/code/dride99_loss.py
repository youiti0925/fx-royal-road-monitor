"""別ルート dride99 の負けの分け(実験。売買に使わない)。形 A で損切りになった回を 1 回ずつ、
入ってから切られるまでの分・切られる前に有利へ動いた最大 pips・切られた後 240 分以内に 2 倍の所へ届いたか、で分ける(M681)。"""
import sys, csv, glob
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride99_blind")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
E_ = {r["name"]: r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride99_entries.csv", encoding="utf-8") if not l.startswith("#"))}
res = list(csv.DictReader(open(R + "research_pdca/v9_maride/tables/dride99_results.csv", encoding="utf-8")))
out = []
for o in res:
    if o["A"] != "損切り": continue
    r = E_[o["name"]]; buy = r["side"] == "買い"; e, s, t2, rp = float(r["A_entry"]), float(r["A_stop"]), float(r["A_two_r"]), float(r["A_R_pips"])
    t0 = pd.Timestamp(r["A_entry_utc"]); w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=240))]
    hi, lo = (w["BidHigh"], w["BidLow"]) if buy else (w["AskHigh"], w["AskLow"])
    hs = (lo <= s) if buy else (hi >= s); ts = hs.idxmax(); pre = w[w.index <= ts]; post = w[w.index > ts]
    fav = ((pre["BidHigh"].max() - e) if buy else (e - pre["AskLow"].min())) * 100
    later = bool(len(post) and ((post["BidHigh"].max() >= t2) if buy else (post["AskLow"].min() <= t2)))
    mins = int((ts - t0).total_seconds() // 60)
    kind = "切られた後に 2 倍の所へ届いた(向きは合っていた)" if later else ("半分以上進んでから戻された" if fav >= rp else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた"))
    out.append(dict(name=o["name"], side=o["side"], width=o["width"], ai=o["ai"], slope_with=o["slope_with"], stop_pips=rp, minutes=mins, best_before=round(fav, 1), reached_2x_later=later, kind=kind))
with open(R + "research_pdca/v9_maride/tables/dride99_losses.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o)
from collections import Counter
print(Counter(o["kind"] for o in out))
