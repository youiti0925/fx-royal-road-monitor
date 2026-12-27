"""python -B check.py : wave at 20 random times with later minute data removed (../PREREG.md)."""
from wp import *
import own


def cut_bars(m, T):
    m = m[(m.t >= pd.Timestamp("2022-02-11")) & (m.t < T)].reset_index(drop=True)
    out = {}
    for tf in ("H4", "H1"):
        b = own.bars(m, tf)
        keep = np.asarray(pd.DatetimeIndex(b["end"]) <= T)
        if tf == "H4":
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        out[tf] = {k: v[keep] for k, v in b.items()}
    return out


B = bars(); W = compute(B); m = own.load()
rng = np.random.default_rng(123)
lines, bad = [], 0
for j in sorted(rng.choice(np.arange(500, len(B["H1"]["c"])), 20, replace=False)):
    T = pd.Timestamp(B["H1"]["end"][j])
    C = cut_bars(m, T); V = compute(C)
    assert C["H1"]["end"][-1] == B["H1"]["end"][j]
    for r in RULES:
        a, b = seen(B, W, r, int(j)), seen(C, V, r, len(C["H1"]["c"]) - 1)
        same = a == b
        bad += not same
        lines.append(f"{T} {r} {'same' if same else 'DIFFERENT'}")
lines.append(f"mismatches: {bad} of {len(lines)}")
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")
print(lines[-1])
