from exits import *
P = paths("USDJPY", ["fxcm_m1_old"]); B = pd.Timestamp("2016-06-24")
for n, tp, sl in (("time only", 1e9, 1e9), ("tp8 sl30", 8, 30)):
    s = sim(P, tp, sl); print(n, "| that day", s.get(B).round(1), "| all", st(s), "\n   without it", st(s.drop(B)))
