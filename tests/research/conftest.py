import pytest

from fx_monitor.research.analysis import run_discovery
from tests.helpers.research_small import build_small


@pytest.fixture(scope="session")
def small_state(tmp_path_factory):
    """(state_dir, BuildResult, summary)。全テストで 1 回だけ作る。テストは書き換えない。"""
    state = tmp_path_factory.mktemp("c1state")
    result = build_small(state)
    return state, result, run_discovery(state)
