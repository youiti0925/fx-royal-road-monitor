"""python -B check.py : reproduction of ZT-hold / X0, cut-off check, band counts. No LT results."""
from lt import *
T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")

W = LTWorld(); W.check_no_lookahead(); W.check_no_lookahead_zt()
for y, (start, end, zt_, x0) in enumerate(((T0, MID_Y, 308, 767), (MID_Y, T1, -235, 317)), 1):
    lo, hi = np.searchsorted(W.t, start), np.searchsorted(W.t, end)
    got = (round(sum(x["pips"] for x in W.trades("ZT-hold", lo, hi))), round(W.vrides("H4", "X0", y).pips.sum()))
    assert got == (zt_, x0), (y, got)
    print("year", y, "reproduced ZT-hold", got[0], "X0", got[1])
print("cut-off check identical for", W.check_cutoff(), "random entries; signals", len(W.lt))

h = W.B["H4"]; S = W.S4
seen, born = set(), []
for k, bands in enumerate(S):
    for comp, *_ in bands:
        if not (set(comp) & seen): born.append(k)
        seen |= set(comp)
months = (pd.Timestamp(h["end"][-1]) - pd.Timestamp(h["start"][0])).days / 30.4375
count = np.array([len(b) for b in S[14:]])
hp = np.array([(hi - lo) / PIP for k in range(14, len(S)) for _, lo, hi, _ in S[k]])
ha = np.array([(hi - lo) / h["a"][k - 1] for k in range(14, len(S)) for _, lo, hi, _ in S[k]])
near = np.array([sum(1 for _, lo, hi, _ in S[k] if max(lo - h["c"][k - 1], h["c"][k - 1] - hi, 0) <= 3 * h["a"][k - 1]) for k in range(14, len(S))])
r = dict(lines_L1=sum(x["kind"] == "L1" for x in W.L), lines_L2=sum(x["kind"] == "L2" for x in W.L), bands_new=len(born),
         bands_per_month=round(len(born) / months, 1), alive_median=float(np.median(count)), alive_max=int(count.max()),
         within3atr_median=float(np.median(near)), one_line_share=round(float((hp == 0).mean()), 2),
         height_pips_median=round(float(np.median(hp))), height_pips_p90=round(float(np.percentile(hp, 90))), height_pips_max=round(float(hp.max())),
         height_atr_median=round(float(np.median(ha)), 2), height_atr_p90=round(float(np.percentile(ha, 90)), 2), height_atr_max=round(float(ha.max()), 2))
pd.DataFrame([r]).to_csv(HERE / "tables/bands_summary.csv", index=False)
print(r)
