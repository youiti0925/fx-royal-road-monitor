import numpy as np

from fx_monitor.research.context import build_context
from fx_monitor.research.triggers import find_triggers
from fx_monitor.structure.asof import build_store, truncate_inputs
from tests.helpers.realdata import small_ctx, small_real


def test_triggers_truncation_invariant():
    m5, h1 = small_real()
    full = {tf: find_triggers(small_ctx(), tf) for tf in ("M5", "M15")}
    rng = np.random.default_rng(0)
    for i in rng.integers(2000, 4000, size=10).tolist():
        cut = build_context(build_store(*truncate_inputs(m5, h1, i)))
        for tf in ("M5", "M15"):
            want = [t for t in full[tf] if t.t_close_k <= int(m5.t_close[i])]
            assert want
            assert find_triggers(cut, tf) == want
