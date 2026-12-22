from pathlib import Path

from fx_monitor.research.exits import EXITS, PRIMARY_EXIT, exit_by_id, exits_json

ROOT = Path(__file__).resolve().parents[2]


def test_exit_list_fixed():
    assert [e.exit_id for e in EXITS] == [
        "X_RR1", "X_RR2", "X_P5_5", "X_P10_10", "X_A05_05", "X_A10_10", "X_A10_05", "X_A20_10",
        "X_RR1_T6", "X_RR1_T12", "X_RR1_T24", "X_A10_10_T6", "X_A10_10_T12", "X_A10_10_T24",
        "X_P10_10_T12", "X_P10_10_T24", "X_P2_2", "X_P3_3", "X_P6_3"]
    assert sum(e.status == "COMPUTED" for e in EXITS) == 16
    assert [e.exit_id for e in EXITS if e.status == "STATIC_UNEVALUABLE"] == [
        "X_P2_2", "X_P3_3", "X_P6_3"]
    a = exit_by_id("X_A10_05")
    assert (a.stop_val, a.target_val) == (0.5, 1.0)
    p = exit_by_id("X_P6_3")
    assert (p.stop_val, p.target_val) == (3.0, 6.0)


def test_exits_prereg_file_matches():
    path = ROOT / "research_state/c1/prereg/exits_c1.json"
    assert path.read_text(encoding="utf-8") == exits_json()
    assert PRIMARY_EXIT == "X_P10_10"
