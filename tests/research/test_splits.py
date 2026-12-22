import json
from pathlib import Path

from fx_monitor.market import clock
from fx_monitor.research import splits as S
from tests.helpers.realdata import real_h1, real_m5

ROOT = Path(__file__).resolve().parents[2]


def test_boundaries_are_ny_sunday_17():
    for t in (S.T_DISCOVERY_START, S.T_VALIDATION_START):
        d = clock.local_dt(t, clock.NY)
        assert (d.weekday(), d.hour, d.minute, d.second) == (6, 17, 0, 0)
    assert S.T_DISCOVERY_START == 1791147600
    assert S.T_VALIDATION_START == 1795989600


def test_split_counts_real():
    m5 = real_m5()
    names = [S.split_of(t) for t in m5.t_close.tolist()]
    assert names.count("WARMUP") == 846
    assert names.count("DISCOVERY") == 11358
    assert names.count("VALIDATION") == 4744
    weeks = {"DISCOVERY": set(), "VALIDATION": set()}
    for t, n in zip(m5.t_close.tolist(), names):
        if n in weeks:
            weeks[n].add(S.week_id(t))
    assert len(weeks["DISCOVERY"]) == 8
    assert len(weeks["VALIDATION"]) == 4
    assert int(m5.t_close[-1]) == S.T_DATA_END


def test_truncate_for_discovery_reads_no_validation_bar():
    m5, h1 = S.truncate_for_discovery(real_m5(), real_h1())
    assert int(m5.t_close[-1]) <= S.T_VALIDATION_START
    assert int(h1.t_close[-1]) <= S.T_VALIDATION_START
    assert len(m5) == 846 + 11358


def test_splits_prereg_file_matches():
    path = ROOT / "research_state/c1/prereg/splits_c1.json"
    assert path.read_text(encoding="utf-8") == S.splits_json()
    assert json.loads(S.splits_json())["validation_start"] == S.T_VALIDATION_START
