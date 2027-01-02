"""EXPERIMENT (実験). Must-pass of ../PREREG_v3.md (version H). python -B td3.py"""
from td2 import *

m, m5 = load(); B, S = prepare(m5); M = Market(m, m5)
legs = legs_of(S)
sigs = resolve2(generate2(S, legs, body=0.5)[0], M)
H1 = S[1]["b"]["H1"]
NOW = pd.Timestamp("2022-05-31 00:00")          # 09:00 JST
day = [x for x in sigs if x["v"] == "E-retest" and x["s"] == 1 and pd.Timestamp("2022-05-30 15:00") <= x["T"] < pd.Timestamp("2022-05-31 15:00")]
for x in day:
    j = x["i"]
    print("H signal entry", jst(x["T"]), round(x["entry"], 3), "stop", round(x["stop"], 3), "T1", round(x["T1"], 3), "T2", round(x["T2"], 3), "RR", round(x["rr"], 2),
          "| confirm bar", jst(H1["start"][j])[5:16], "body pips", round(float(H1["c"][j] - H1["o"][j]) * 100, 1), "min", round(float(0.5 * x["A"]) * 100, 1))
ok = [x for x in day if abs(x["T"] - NOW) <= pd.Timedelta("1h") and abs(x["stop"] - 127.34) <= .10 and x["T1"] == x["T1m"]
      and abs(x["T2"] - 131.35) <= .10 and x["valid"] and x["rr"] >= 2]
print("MUST-PASS v3:", "OK" if ok else "FAIL")
