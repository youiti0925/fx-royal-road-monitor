"""Verifier: compare independent EURUSD H1 same-pair chain with the operator's stored result; own hit rates and baselines."""
import pickle, sys
import numpy as np, pandas as pd
OUT = "/home/user/fx-royal-road-monitor/research_pdca/waveform/out/"
PAIR = sys.argv[1] if len(sys.argv) > 1 else "EURUSD"; P = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"].index(PAIR)
I = pickle.load(open(f"indep_{PAIR}_H1_A.pkl", "rb"))
res = pickle.load(open(OUT + "run_H1.pkl", "rb"))
b = I["bars"]; ts = I["ts"]; C = b.c.values; ATR = b.atr.values
ob = res["bars"][PAIR]
print("bars equal:", len(ts) == len(ob["ts"]) and (ts == ob["ts"]).all(), "close max diff", np.abs(C - ob["c"]).max(), "atr max diff", np.nanmax(np.abs(ATR - ob["atr"])))
r = res["q"]["A", PAIR]; g = r["grid"]
ot = r["t"][g]
print("query sets equal:", np.array_equal(ot, I["q_t"]), len(ot), len(I["q_t"]))
lp, le = res["lib_pair"], res["lib_e"]
same = 0; diffsets = 0; mxs = 0.0; ncnt = []
onb = r["nb"][g]; osc = r["score"][g]
for k in range(len(ot)):
    mine = I["lib_e"][I["nb"][k]]
    theirs = le[onb[k][onb[k] >= 0]]
    ncnt.append(len(mine))
    if set(mine) == set(theirs): same += 1
    else: diffsets += 1
    if len(mine) == len(theirs): mxs = max(mxs, np.abs(np.sort(I["sc"][k]) - np.sort(osc[k][:len(mine)])).max())
print("neighbour sets identical:", same, "different:", diffsets, "max score diff", mxs, "min neighbours", min(ncnt))
# own prediction table
q_t = I["q_t"]; M = (ts[q_t].astype("datetime64[M]") - np.datetime64("2022-01", "M")).astype(int)
rng = np.random.default_rng(7)
rows = []
for h in (6, 12, 24):
    ok = q_t + h < len(C)
    t = q_t[ok]
    act = np.sign(C[t + h] - C[t])
    up = np.array([(C[I["lib_e"][nb] + h] > C[I["lib_e"][nb]]).mean() for nb, o in zip(I["nb"], ok) if o])
    dn = np.array([(C[I["lib_e"][nb] + h] < C[I["lib_e"][nb]]).mean() for nb, o in zip(I["nb"], ok) if o])
    nn = np.array([len(nb) for nb, o in zip(I["nb"], ok) if o])
    mom = np.sign(C[t] - C[t - 60])
    zl = np.array([(C[x] - C[x - 59:x + 1].mean()) for x in t]); mr = -np.sign(zl)
    cut = I["cut"][ok]
    rup = np.array([(C[I["lib_e"][rng.integers(0, c, 30)] + h] > C[I["lib_e"][rng.integers(0, c, 30)]]).mean() for c in cut])  # placeholder (overwritten below)
    rd = []
    for c in cut:
        e = I["lib_e"][rng.integers(0, c, 30)]; f = C[e + h] - C[e]; rd.append(((f > 0).mean(), (f < 0).mean()))
    rd = np.array(rd); rdir = np.sign(rd[:, 0] - rd[:, 1]); rside = rd.max(1)
    d = np.sign(up - dn); side = np.maximum(up, dn)
    print(f"h={h}: queries {len(t)}, went up {100*(act>0).sum()/(act!=0).sum():.1f}%")
    for name, th in (("maj", .5), (">=60", .6), (">=65", .65), (">=70", .7)):
        m = (side >= th - 1e-9) & (d != 0) & (nn >= 20) & (act != 0)
        hit = (act[m] == d[m]).mean()
        mm = m & (mom != 0); mo = (act[mm] == mom[mm]).mean()
        mm = m & (mr != 0); mrh = (act[mm] == mr[mm]).mean()
        m2 = (rside >= th - 1e-9) & (rdir != 0) & (act != 0); rh = (act[m2] == rdir[m2]).mean()
        # random direction on the SAME queries (expected ~ 50)
        print(f"   {name:5s} n={m.sum():5d} bias hit {100*hit:.1f}  momentum {100*mo:.1f}  mean-rev {100*mrh:.1f}  random-neigh(own bucket) {100*rh:.1f} (n={m2.sum()})  always-up {100*(act[m]>0).mean():.1f}")
    pickle.dump(dict(t=t, d=d, side=side), open(f"sig_{PAIR}_h{h}.pkl", "wb"))
