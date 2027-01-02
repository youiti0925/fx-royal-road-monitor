"""python -B oldcheck.py : old window through this pipeline = zone_shape's own tables, trade by trade."""
from common import *
T = HERE / "tables"
a = pd.read_csv(T / "old_trades.csv"); b = pd.read_csv(ROOT / "research_pdca/zone_shape/tables/trades.csv")
out = []
for name, rule, e, row in LISTS:
    if row != "RC+N": continue
    x = a[a["list"] == name].reset_index(drop=True); y = b[(b.rule == rule) & (b.entry_type == e)].reset_index(drop=True)
    cols = ["year", "entry_jst", "side", "band", "pct", "pips", "how", "i", "j", "signal_bar", "i1", "i2", "nd"]
    assert len(x) == len(y), (name, len(x), len(y))
    pd.testing.assert_frame_equal(x[cols], y[cols], check_exact=False, atol=2e-3, rtol=0, check_dtype=False)
    z = x[x.band == zs.ZONE]
    out.append(f"{name}: {len(x)} trade rows identical to zone_shape (all bands {x.pips.sum():+.0f} pips); zone {len(z)} trades {z.pips.sum():+.0f} pips")
r = pd.read_csv(T / "old_rows.csv"); o = pd.read_csv(ROOT / "research_pdca/zone_shape/tables/rows.csv")
for name, rule, e, row in LISTS:
    if row != "RC+N": continue
    for band in zs.BANDS + ("all",):
        for per in ("1", "2", "1+2"):
            x = r[(r["list"] == name) & (r.band == band) & (r.period.astype(str) == per)].iloc[0]
            y = o[(o.rule == rule) & (o.entry == e) & (o.band == band) & (o["filter"] == "all") & (o.period.astype(str) == per)].iloc[0]
            for k in ("trades", "net_pips", "rand_mean", "rand_p95", "p", "without_top5"):
                assert (pd.isna(x[k]) and pd.isna(y[k])) or abs(x[k] - y[k]) < 1e-6, (name, band, per, k, x[k], y[k])
    z = r[(r["list"] == name) & (r.band == zs.ZONE) & (r.period.astype(str) == "1+2")].iloc[0]
    out.append(f"{name}: all band/year cells identical incl. random mean / p95 / p; zone p {z.p}")
want = {("R3x E2a RC+N", "zone"): (59, 854), ("R3x E2 RC+N", "zone"): (28, 796), ("R3x E2a RC+N", "all"): (626, 501)}
for (name, w), (n, pips) in want.items():
    x = a[a["list"] == name]; x = x[x.band == zs.ZONE] if w == "zone" else x
    assert (len(x), round(x.pips.sum())) == (n, pips), (name, w, len(x), x.pips.sum())
out.append("required three numbers reproduced: 59/+854, 28/+796, 626/+501")
print("\n".join(out)); (T / "oldcheck.txt").write_text("\n".join(out) + "\n")
