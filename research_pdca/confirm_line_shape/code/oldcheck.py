"""Old window: trades of this pipeline = run_cut2's trades, every cell, trade by trade."""
from period import *
for size in ("small", "tiny"):
    a = pd.read_csv(HERE / f"tables/old_trades_{size}.csv"); b = pd.read_csv(ROOT / f"research_pdca/run_cut2/tables/trades_{size}.csv")
    assert len(a) == len(b) and list(a.columns) == list(b.columns)
    pd.testing.assert_frame_equal(a, b, check_exact=False, atol=2e-3, rtol=0)
    print(size, "all cells identical to run_cut2:", len(a), "trade rows")
    for e, r in (("E1", "RC+N+W"), ("E2", "RC+N")):
        x = a[(a.entry_type == e) & (a.row == r)]
        print(f"  {size} {e} {r}: {len(x)} trades {x.pips.sum():+.0f} pips")
