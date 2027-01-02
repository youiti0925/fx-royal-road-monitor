"""python -B build.py SIZE : world (reuse/build cache), self-check of the shape copy, signals, reproduction. EXPERIMENT."""
from e3 import *

WANT = {"big": None, "small": (46, 88), "tiny": (236, -721)}


def main(size):
    T = time.time(); say = lambda x: print(f"[{size} {time.time() - T:.0f}s] {x}", flush=True)
    if size == "big" and not (SCR / "e3_big_world.pkl").exists():
        base = W2(); bars = load_bars(("D", "H4", "M15", "H1"))
        W = slots(base, bars["H4"], bars["D"], bars["M15"])
        with open(SCR / "e3_big_world.pkl", "wb") as f: pickle.dump(W, f)
    W, _ = load(size); say("world loaded")
    line, b = W.B["H4"], W.B["M15"]
    for x in W.B.values(): assert not len(x["end"]) or x["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    assert W.t[-1] < np.datetime64("2024-02-01", "ns")
    mine = signals(line, b, W.S4, "LS")
    assert [KEY(x) for x in mine] == [KEY(x) for x in W.ls["M15"]], "shape copy differs from LS"
    say(f"self-check: my copy in LS mode = LS signals ({len(mine)})")
    S = dict(E2=[dict(s, k=k) for k, s in enumerate(W.ls["M15"])], E3=W.rt["M15"])
    d = {}
    for kind in ("E2a", "E1"):
        d[kind] = {}; S[kind] = signals(line, b, W.S4, kind, d[kind])
    E = ends(W.t)
    if size == "big":
        x = [u for lo, hi in E for u in trades(W, "breakout", "tp", "all", lo, hi)]
        got = (len(x), sum(u["pips"] > 0 for u in x), round(sum(u["pips"] for u in x))); say(f"reproduce LS-all-tp {got}"); assert got == (12, 9, 69)
        x = [u for lo, hi in E for u in run(W, S["E3"], "mm", lo, hi)]
        got = (len(x), round(sum(u["pips"] for u in x))); say(f"reproduce LS-retest-mm {got}"); assert got == (7, 86)
    else:
        x = [u for lo, hi in E for u in run(W, S["E2"], "mm", lo, hi)]
        got = (len(x), round(sum(u["pips"] for u in x))); say(f"reproduce E2-MM {got}"); assert got == WANT[size]
        x = [u for lo, hi in E for u in run(W, S["E3"], "mm", lo, hi)]
        say(f"E3-MM {(len(x), round(sum(u['pips'] for u in x)))}")
    say("signals " + str({k: len(v) for k, v in S.items()}) + " lost " + str(d))
    with open(SCR / f"e3_sig_{size}.pkl", "wb") as f: pickle.dump(S, f)


if __name__ == "__main__":
    main(sys.argv[1])
