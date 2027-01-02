"""python -B part2.py : triple_dir small rows with L1 (H4, 2ATR). EXPERIMENT (../PREREG.md)."""
from lab import *


def main():
    C = td.Ctx("small"); W, m = C.W, C.m
    B = C.D.b
    S = labels(B["H4"]["c"], swings(B["H4"], "2ATR"))[0]
    assert (S["L0"] == np.array([s[0] for s in C.D.s["D1"]])).all()
    l1 = lambda s: int(at_ends(B, "H4", S["L1"], m["end"][s["i"]]))

    def get(e, keep, y):
        src = [s for s in C.S[e] if keep(s)]
        return td.frame(W, td.run(W, src, e, "RC+N", C.ev, C.hist, *C.E[y], C.m1))

    def line(name, got):
        out = []
        for y, d in ((1, got[0]), (2, got[1]), ("1+2", pd.concat(got))):
            p = d.pips.values.astype(float); n = len(p)
            out.append(dict(row=name, year=y, trades=n, wins=int((p > 0).sum()), losses=int((p <= 0).sum()), net_pips=round(float(p.sum()), 1),
                            per_trade=round(float(p.mean()), 2) if n else np.nan))
        return out

    d0 = lambda s: C.D.at("D1", m["end"][s["i"]])[0]
    for row, k, n, net in (("none", lambda s: True, 184, 34), ("D1", lambda s: d0(s) == s["side"], 65, -347)):
        d = pd.concat([get("E1", k, y) for y in (0, 1)])
        assert len(d) == n and round(float(d.pips.sum())) == net, (row, len(d), d.pips.sum())
        print(f"reproduced triple_dir small E1 {row}: {len(d)} trades {d.pips.sum():+.0f} pips")
    rows = []
    for e in td.ENTRIES:
        for name, k in (("no filter", lambda s: True),
                        ("L1 with", lambda s: l1(s) == s["side"]), ("L1 against", lambda s: l1(s) == -s["side"]),
                        ("L1 BRK", lambda s: abs(l1(s)) == 2), ("L1 none", lambda s: l1(s) == 0),
                        ("L0 with", lambda s: d0(s) == s["side"]), ("L0 against", lambda s: d0(s) == -s["side"]), ("L0 none", lambda s: d0(s) == 0)):
            rows += [dict(entry=e, **r) for r in line(name, [get(e, k, y) for y in (0, 1)])]
    T = pd.DataFrame(rows); T.to_csv(HERE / "tables/part2.csv", index=False)
    out = []
    for r in T.to_dict("records"):
        pt = "" if not r["trades"] else f", {r['per_trade']:+.2f}/trade"
        out.append(f"small {r['entry']} {r['row']} year {r['year']}: {r['trades']} trades, {r['wins']} wins {r['losses']} losses, net {r['net_pips']:+.0f} pips{pt}")
    for e in td.ENTRIES:
        for lab in ("L1", "L0"):
            v = []
            for y in (1, 2):
                g = T[(T.entry == e) & (T.year == y)].set_index("row")
                v.append(bool(g.loc[f"{lab} with"].per_trade > g.loc[f"{lab} against"].per_trade))
            out.append(f"small {e} {lab}: with beats against per trade: year1 {'yes' if v[0] else 'no'}, year2 {'yes' if v[1] else 'no'}")
    (HERE / "tables/part2.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
