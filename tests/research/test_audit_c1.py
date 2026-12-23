"""監査で見つかった 3 つの問題の回帰テスト。"""

import shutil

import numpy as np
import pytest

from fx_monitor.research import audit_c1 as AU
from fx_monitor.research import report as R
from fx_monitor.research.baseline import bar_outcome_table, matched_candidates
from fx_monitor.research.triggers import find_triggers
from tests.helpers.realdata import small_ctx


def _all(t: int) -> str:
    return "DISCOVERY"


@pytest.fixture(scope="module")
def audited(small_state, tmp_path_factory):
    state = tmp_path_factory.mktemp("audit") / "state"
    shutil.copytree(small_state[0], state)
    audit = AU.compute_audit(small_ctx(), state, _all)
    return state, audit, AU.render_audited(state)


def test_h1_pool_excludes_only_own_neighbourhood():
    ctx = small_ctx()
    tbl = bar_outcome_table(ctx, "M5", "X_P10_10")
    real = [t for t in find_triggers(ctx, "M5") if t.source == "REAL" and t.kind == "B1_TOUCH"]
    own = AU.own_candidates(ctx, "M5", real, tbl, _all)
    old = matched_candidates(ctx, "M5", real, tbl, _all)
    reps = [t for t in real if t.dup_of is None]
    assert set(own) == set(old)
    other_bars = {t.k for t in real}
    near_other = 0
    for t in reps:
        assert not np.any(np.abs(own[t.id] - t.k) <= 3)
        assert set(old[t.id].tolist()) <= set(own[t.id].tolist())
        near_other += len(other_bars & set(own[t.id].tolist()))
    assert near_other > 0


def test_h1_unmeasurable_rule():
    assert AU.measurable(20, 0)
    assert not AU.measurable(19, 0)
    assert not AU.measurable(500, 1)


def test_h1_original_reproduces_stored_baseline(audited):
    state, audit, _ = audited
    stored = AU.json.loads((state / "discovery/summary.json").read_text(encoding="utf-8"))["H1"]
    by_key = {(b["tf"], b["kind"]): b["original"] for b in audit["h1"]}
    checked = 0
    for r in stored:
        if r["exp_r_mean"] is not None:
            assert by_key[(r["tf"], r["kind"])]["exp_r_mean"] == pytest.approx(r["exp_r_mean"])
            checked += 1
    assert checked


def _rows():
    rows = []
    for day in range(10):
        for i in range(40):
            side = "LONG" if i % 2 else "SHORT"
            rows.append({"tf": "M5", "side": side, "r": 1.0 if (i + day) % 3 else -1.0,
                         "pips": 1.0, "t_close_k": day * 100 + i, "week_id": day // 5,
                         "day_id": day, "f_alias": int(side == "SHORT"), "d_alias": "SHORT",
                         "f_ok": (i // 2) % 2, "d_ok": "LONG" if i % 4 < 2 else "SHORT",
                         "f_flag": int(side == "SHORT")})
    return rows


def test_side_alias_is_unmeasurable():
    rows = _rows()
    assert AU.side_confounded(rows, "f_alias")
    assert not AU.side_confounded(rows, "f_ok")
    assert not AU.side_confounded(rows, "f_flag")  # d_ の無い列は向きの因子ではない
    strat = AU.stratified_lift(rows, "f_alias", 4.0)
    assert strat["LONG"]["n1"] == 0 and strat["SHORT"]["n0"] == 0
    assert strat["LONG"]["diff"] is None and strat["SHORT"]["diff"] is None


def test_report_states_single_trend_and_mde(audited):
    _, audit, text = audited
    sec0 = text.split("## 0. ")[1].split("## 1. ")[0]
    assert "相場です" in sec0 and "より小さい差" in sec0 and "「無い」という意味ではありません" in sec0
    for n in (6, 7):
        assert "相場です" in text.split(f"## {n}. ")[1].split("## ")[0]
    assert "向きの因子を売り・買い別に見る" in text
    assert "## 11. 監査で見つかった問題と修正" in text
    assert audit["market"]["pips"] != 0


def test_mde_formula():
    assert AU.mde(0.05, 0.05) == pytest.approx(0.140, abs=0.001)
    assert AU.family_mde([(None, None)]) is None


def test_audited_report_rules(audited):
    state, _, text = audited
    lines = text.splitlines()
    heads = [i for i, x in enumerate(lines) if x.startswith("## ")]
    assert len(heads) == 12
    assert all(lines[i + 1] == R.PROVISIONAL_LINE for i in heads)
    assert not any(w in text for w in R.FORBIDDEN_WORDS)
    assert AU.render_audited(state) == text
