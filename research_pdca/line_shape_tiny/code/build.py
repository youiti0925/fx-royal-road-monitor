"""python -B build.py : reproduce small, build tiny, funnels, cache. EXPERIMENT."""
from tiny import *
import build as SB                                            # line_shape_small/code/build.py (funnel, bands)

if __name__ == "__main__":
    T = time.time()
    say = lambda x: print(f"[{time.time() - T:.0f}s] {x}", flush=True)
    base = W2(); bars = load_bars(("D", "H4", "M15", "H1")); say("minutes and bars loaded")
    small = slots(base, bars["H1"], bars["H4"], m5_bars())
    for name, a, want in (("breakout-mm-all", ("breakout", "mm"), (46, 88)), ("retest-mm-all", ("retest", "mm"), (18, 134))):
        x = [u for lo, hi in ends(small.t) for u in trades(small, *a, "all", lo, hi)]
        got = (len(x), round(sum(u["pips"] for u in x)))
        say(f"reproduce small {name} {got} (want {want})"); assert got == want
    fs = SB.funnel(small, "small (H1/H4 lines, M5)"); bs = SB.bands(small); say("small funnel")
    b1 = m1_bars(); say(f"M1 bars {len(b1['c'])}")
    tiny = slots(base, bars["M15"], bars["H1"], b1); say(f"tiny built: lines {len(tiny.L)}, signals {len(tiny.ls['M15'])}")
    for x in tiny.B.values():
        assert not len(x["end"]) or x["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    with open(CACHE, "wb") as fh: pickle.dump(tiny, fh)
    say("cached")
    ft = SB.funnel(tiny, "tiny (M15/H1 lines, M1)"); say("tiny funnel")
    f = pd.concat([fs, ft], axis=1); f.index = [i.replace("M5/M15 ", "") for i in f.index]
    f.to_csv(HERE / "tables/funnel.csv"); print(f.to_string())
    d = pd.DataFrame([bs, SB.bands(tiny)], index=["small", "tiny"]); d.to_csv(HERE / "tables/bands.csv"); print(d.to_string())
    say("done")
