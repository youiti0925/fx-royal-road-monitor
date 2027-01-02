"""python -B f.py pics | count   Reading F (PREREG addendum). EXPERIMENT."""
from count import *

B = Book(); W = B.W
ST = {s: W.f_state(s) for s in (1, -1)}


def passes(e):
    return bool(ST[e["s"]][e["i"]]) and W.f_low_ok(e["s"], e["i"], e["L"])


def pics():
    from pics import entry
    E = [e for e in W.signals() if passes(e)]
    rng = np.random.default_rng(1022)
    pick = sorted(rng.choice(len(E), min(8, len(E)), replace=False))
    for n, k in enumerate(pick, 1): entry(W, E[k], n, "f_", "読み方F")
    pd.DataFrame([dict(pic=f"f_entry_{n}", side=E[k]["s"], close_time=pd.Timestamp(W.end[E[k]["i"]])) for n, k in enumerate(pick, 1)]).to_csv(
        HERE / "tables/picture_scenes_f.csv", index=False)
    print("F signals", len(E), {y: sum(e["year"] == y for e in E) for y in (1, 2)})


def count():
    # why the old entries are removed, and the owner's picture
    E = W.signals()
    why = {"20 below 75": lambda e: not W.S[e["s"]]["s20"][e["i"]] > W.S[e["s"]]["s75"][e["i"]],
           "20 falling": lambda e: W.S[e["s"]]["s20"][e["i"]] < W.S[e["s"]]["s20"][e["i"]-3],
           "low through 75": lambda e: not W.f_low_ok(e["s"], e["i"], e["L"])}
    print("old", len(E), "removed", sum(not passes(e) for e in E), {k: sum(map(f, E)) for k, f in why.items()})
    scene = pd.read_csv(HERE / "tables/picture_scenes.csv")
    for r in scene[scene.side != 0].itertuples():
        e = next(e for e in E if e["s"] == r.side and pd.Timestamp(W.end[e["i"]]) == pd.Timestamp(r.close_time))
        print(r.pic, "F keeps" if passes(e) else "F removes", [k for k, f in why.items() if f(e)])
    out = []
    for kind in ("basic", "cluster"):
        for stop in ("S1", "S2", "S3"):
            for early in (None, "close"):
                for name, kw in (("old", {}), ("F", dict(keep=passes, state=ST, cand=W.f_low_ok)),
                                 ("removed", dict(keep=lambda e: not passes(e)))):
                    rows, _ = B.row(dict(kind=kind), stop, early, True, **kw)
                    out += [dict(reading=name, entry=kind, stop=stop, early_exit=early or "no", **d) for d in rows]
    D = pd.DataFrame(out); D.to_csv(HERE / "tables/rows_f.csv", index=False)
    old = pd.read_csv(HERE / "tables/rows.csv")
    old = old[(old.group == "main") & (old.flat_filter == "on")]
    m = D[D.reading == "old"].merge(old, on=["entry", "stop", "early_exit", "year"], suffixes=("", "_before"))
    print("old rows reproduced:", len(m), bool((m.pips == m.pips_before).all() and (m.entries == m.entries_before).all()))
    pd.set_option("display.width", 300)
    print(D[["reading", "entry", "stop", "early_exit", "year", "entries", "wins", "losses", "win_pct", "breakeven_pct", "pips", "yen", "per_week",
             "worst_pips", "maxdd_pips", "rand_mean", "rand_p95", "rand_p", "randw_mean", "randw_p"]].to_string(index=False))


if __name__ == "__main__":
    pics() if sys.argv[1] == "pics" else count()
