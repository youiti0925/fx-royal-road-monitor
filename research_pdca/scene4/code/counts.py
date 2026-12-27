"""F1/F2/F5/F6 counts (recognition only). Needs run.py pickles. No trade outcomes anywhere."""
import pickle, sys
from features import *

SIZE = dict(D="big", H4="big", H1="small", M15="small")
WK = WEEKS[1] + WEEKS[2]


def load_(mode, wtf):
    return pickle.load(open(SCRATCH / f"s4_{mode}_{wtf}.pkl", "rb"))


def merged(rows, size):
    """scene3's merge of the two frames of one size: same direction, within 4 h (1 h) and 20 pips, other frame = one."""
    pool = sorted((r["time"], r["d"], r["price"], r["wtf"]) for r in rows if SIZE[r["wtf"]] == size)
    win = np.timedelta64(4 if size == "big" else 1, "h"); one = []
    for x in pool:
        if not any(x[0] - y[0] <= win and x[1] == y[1] and abs(x[2] - y[2]) <= .2 and x[3] != y[3] for y in one[-20:]):
            one.append(x)
    return one


if __name__ == "__main__":
    f1, F, msa_rows = [], {"old": [], "new": []}, []
    for mode in ("old", "new"):
        for wtf in ("D", "H4", "H1", "M15"):
            sc, en = load_(mode, wtf); rb = B[RT[wtf]]
            strict = sum(p["short"] <= 1e-9 for p in en)
            f1.append(dict(reading=mode, wave=wtf, enter=len(en), reached_line=strict, not_reached=len(en) - strict,
                           median_short_pips_of_not_reached=round(float(np.median([p["short"] for p in en if p["short"] > 1e-9] or [0])) * 100, 1),
                           passed_scenes=sum(p["out"] in ("passed", "pass_then_closed_back", "flip") and not p["mirror"] for p in sc), bounce_scenes=sum(p["out"] == "bounce" for p in sc)))
            for p in sorted(en, key=lambda p: p["entry"]):
                x = feat(wtf, p)
                F[mode].append(dict(wtf=wtf, time=rb["start"][p["entry"]], d=x["d"], price=rb["c"][p["entry"]], entry_bar=p["entry"], touch_bar=p["r"],
                                    mirror=p["mirror"], broken=x["broken"], out=p["out"], short_pips=round(p["short"] * 100, 1), D=x["dirs"]["D"], H4=x["dirs"]["H4"], cls=x["cls"], turn=x["turn"], turn_age=x["turn_age"],
                                    **{f"q{n+1}": v for n, v in enumerate(x["k50"])}, k50_ok=x["k50_ok"], fib=x["g3"]["fib"], pat=x["g3"]["pat"], flip=x["g3"]["flip"], n3=x["n3"],
                                    rr=x["rr"], rr_react=x["rr_react"], wall_near=x["wall_near"], wall_any_near=x["wall_any_near"],
                                    **{"msa_" + k: x["msa_" + k] for k in "ABC"}))
            if mode == "new":
                for kind, pool in (("all touch scenes", [(p["r"], p["d"]) for p in sc]), ("enter points", [(p["r"], p["edir"]) for p in en])):
                    for k in "ABC":
                        n = sum(np.any((SIG[RT[wtf]][k, d] >= r) & (SIG[RT[wtf]][k, d] <= r + NR)) for r, d in pool)
                        msa_rows.append(dict(wave=wtf, frame=RT[wtf], scenes=kind, cand=k, n=len(pool), fired=int(n), pct=round(100 * n / max(len(pool), 1), 1)))
                for k in "ABC":
                    got = [p for p in en if np.any((SIG[RT[wtf]][k, p["edir"]] >= p["r"]) & (SIG[RT[wtf]][k, p["edir"]] <= p["r"] + NR))]
                    first = [int(SIG[RT[wtf]][k, p["edir"]][(SIG[RT[wtf]][k, p["edir"]] >= p["r"])][0]) - p["entry"] for p in got]
                    msa_rows.append(dict(wave=wtf, frame=RT[wtf], scenes="timing vs enter bar", cand=k, n=len(got), before=sum(v < 0 for v in first), same=sum(v == 0 for v in first), after=sum(v > 0 for v in first)))
            print(mode, wtf, len(en), flush=True)
    pd.DataFrame(f1).to_csv(HERE / "tables/f1_reach.csv", index=False)
    pd.DataFrame(msa_rows).to_csv(HERE / "tables/f6_timing.csv", index=False)
    for mode, rows in F.items():
        pd.DataFrame(rows).to_csv(HERE / f"tables/entries_{mode}.csv", index=False)
    pickle.dump(F, open(SCRATCH / "s4_feats.pkl", "wb"))

    cl = lambda r: r["cls"] != "x"
    rr2 = lambda r: r["rr"] >= 2
    everything = lambda r: cl(r) and r["k50_ok"] and r["n3"] >= 2 and rr2(r) and not r["wall_near"]
    FILT = [("all scenes (enter points)", lambda r: True),
            ("class a only", lambda r: r["cls"] == "a"), ("class b only", lambda r: r["cls"] == "b"), ("class c only", lambda r: r["cls"] == "c"), ("class none", lambda r: r["cls"] == "x"),
            ("class a/b/c", cl), ("grounds 2 of 3 or more", lambda r: r["n3"] >= 2), ("grounds 3 of 3", lambda r: r["n3"] == 3),
            ("K56 reward >= 2x", rr2), ("K50 five blocking questions yes", lambda r: r["k50_ok"]), ("no major daily wall within 3xATR", lambda r: not r["wall_near"]), ("side: no swing of any higher frame within 3xATR", lambda r: not r["wall_any_near"]),
            ("with all (class, K50, >=2 grounds, K56, wall)", everything),
            ("with all, 3 of 3", lambda r: everything(r) and r["n3"] == 3),
            ("side: with all but wall = any higher swing", lambda r: cl(r) and r["k50_ok"] and r["n3"] >= 2 and rr2(r) and not r["wall_any_near"]),
            ("side reading: class+K50+>=2 grounds+wall, stop on reaction ATR K56", lambda r: cl(r) and r["k50_ok"] and r["n3"] >= 2 and r["rr_react"] >= 2 and not r["wall_near"])]
    out = []
    for mode, rows in F.items():
        for name, f in FILT:
            keep = [r for r in rows if f(r)]
            row = dict(reading=mode, filter=name)
            for size in ("big", "small"):
                one = merged(keep, size)
                row[size + "_n"] = len(one); row[size + "_per_week"] = round(len(one) / WK, 2)
                for y in (1, 2): row[f"{size}_y{y}_per_week"] = round(sum(yr(x[0]) == y for x in one) / WEEKS[y], 2)
            out.append(row)
    g = pd.DataFrame(out); g.to_csv(HERE / "tables/f5_counts.csv", index=False); print(g.to_string(index=False))
    ch = []
    for mode, rows in F.items():
        for wtf in ("D", "H4", "H1", "M15"):
            rr = [r for r in rows if r["wtf"] == wtf]
            ch.append(dict(reading=mode, wave=wtf, n=len(rr), **{"cls_" + k: sum(r["cls"] == k for r in rr) for k in "abcx"},
                           x_opposite=sum(r["cls"] == "x" and (r["D"] == -r["d"] or r["H4"] == -r["d"]) for r in rr),
                           **{f"q{n}_yes": sum(bool(r[f"q{n}"]) for r in rr) for n in range(1, 7)}, k50_ok=sum(r["k50_ok"] for r in rr),
                           fib=sum(r["fib"] for r in rr), pat=sum(r["pat"] for r in rr), flip=sum(r["flip"] for r in rr), n3_2=sum(r["n3"] >= 2 for r in rr), n3_3=sum(r["n3"] == 3 for r in rr),
                           rr2=sum(r["rr"] >= 2 for r in rr), rr2_react=sum(r["rr_react"] >= 2 for r in rr), wall_near=sum(r["wall_near"] for r in rr), wall_any_near=sum(r["wall_any_near"] for r in rr),
                           cls_c_without_age_limit=sum(r["cls"] == "c" or (r["cls"] == "x" and r["broken"] and r["turn"] == r["d"]) for r in rr)))
    g = pd.DataFrame(ch); g.to_csv(HERE / "tables/f2_f5_by_frame.csv", index=False); print(g.T.to_string())
    print(pd.DataFrame(f1).to_string(index=False)); print(pd.DataFrame(msa_rows).to_string(index=False))
