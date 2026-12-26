from fx_monitor.research import table as T
from fx_monitor.research.factor_registry import factor_columns
from fx_monitor.research.triggers import find_triggers
from fx_monitor.structure.asof import build_store
from fx_monitor.research.context import build_context
from tests.helpers.realdata import small_real


def test_fmt_value():
    assert T.fmt_value(None) == ""
    assert T.fmt_value(True) == "1"
    assert T.fmt_value(0.1 + 0.2) == "0.3"
    assert T.fmt_value(1.10008) == "1.10008"
    assert T.fmt_value(3) == "3"


def test_csv_gz_roundtrip_and_deterministic_bytes(tmp_path):
    cols = ["a", "b", "c"]
    rows = [[1, None, "X_P10_10"], [-2.5, 1e-05, "a,b"]]
    T.write_csv_gz(tmp_path / "1.csv.gz", cols, rows)
    T.write_csv_gz(tmp_path / "2.csv.gz", cols, rows)
    assert (tmp_path / "1.csv.gz").read_bytes() == (tmp_path / "2.csv.gz").read_bytes()
    got_cols, got = T.read_csv_gz(tmp_path / "1.csv.gz")
    assert got_cols == cols and len(got) == 2
    assert got[0] == {"a": 1, "b": None, "c": "X_P10_10"}
    assert got[1] == {"a": -2.5, "b": 1e-05, "c": "a,b"}


def test_build_small(small_state):
    state, result, _ = small_state
    cols, trig = T.read_csv_gz(state / "discovery/triggers.csv.gz")
    want = list(T.TRIGGER_META_COLS) + factor_columns(("TRIGGER", "BAR", "LEVEL", "GROUP"))
    assert cols == want
    o_cols, outs = T.read_csv_gz(state / "discovery/outcomes.csv.gz")
    assert o_cols == list(T.OUTCOME_COLS)
    assert len(outs) == len(trig) * 22 == result.n_outcomes
    assert len({t["id"] for t in trig}) == len(trig) == result.n_triggers
    assert all(t["t_family"] and t["t_source"] and t["t_origin"] for t in trig)
    lines = (state / "discovery/baseline.csv").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 + 20 + 4
    joined = T.load_joined(state / "discovery", "X_P10_10")
    assert len(joined) == len(trig)
    assert "exit_stop" in joined[0] and joined[0]["stop"] is not None


def test_rows_never_dropped(small_state):
    state, _, _ = small_state
    ctx = build_context(build_store(*small_real()))
    found = [t for tf in ("M5", "M15") for t in find_triggers(ctx, tf)]
    _, trig = T.read_csv_gz(state / "discovery/triggers.csv.gz")
    assert {t.id for t in found} == {t["id"] for t in trig}
    assert any(t["dup_of"] for t in trig)
    _, outs = T.read_csv_gz(state / "discovery/outcomes.csv.gz")
    seen = {o["outcome"] for o in outs}
    assert {"NO_ENTRY", "UNEVALUABLE"} <= seen


def test_unknown_stays_empty(small_state):
    state, _, _ = small_state
    cols, rows = T.read_csv_gz_raw(state / "discovery/triggers.csv.gz")
    i, j = cols.index("f_ev_clear60"), cols.index("x_calendar_status")
    assert rows
    assert {r[i] for r in rows} == {""}
    assert {r[j] for r in rows} == {"UNKNOWN"}
