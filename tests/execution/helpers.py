"""実行パッケージのテストの補助。"""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache

from fx_monitor.execution.ledger import Ledger
from fx_monitor.execution.mark_loop import load_context, replay
from fx_monitor.execution.risk import AccountSpec
from fx_monitor.execution.risk_gate import GateLimits
from fx_monitor.execution.rules import BUILTIN_RULES, PaperRule
from fx_monitor.research.c2.triggers_c2 import LEVEL_KINDS
from tests.helpers.c2 import _ROOT, small_h1_csv, small_p_h1

OWNER = _ROOT / "owner_inputs"
STATE = _ROOT / "research_state/c2"
RETEST = BUILTIN_RULES["PR_LEVEL_RETEST_H1"]
ALL_LEVELS = PaperRule("TEST_ALL_LEVELS", "P_H1", "H1", LEVEL_KINDS, exit_id="X_H20_20")
ACCOUNT = AccountSpec("JPY", 1_000_000.0, 0.005, 150.0)


def utc(text: str) -> int:
    return int(datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp())


def window() -> tuple[int, int]:
    p = small_p_h1()
    return p.t_discovery_start, p.t_validation_start


def run(rule=RETEST, *, ledger=None, limits=GateLimits(), account=ACCOUNT, h1=None,
        t_to=None):
    t_from, end = window()
    return replay(rule, small_p_h1(), m5_path=None, h1_path=h1 or small_h1_csv(), t_from=t_from,
                  t_to=t_to or end, account=account, limits=limits,
                  ledger=ledger if ledger is not None else Ledger(None), owner_dir=OWNER,
                  state_root=STATE)


@lru_cache(maxsize=None)
def cached(rule=RETEST):
    """テストは書き換えない。"""
    return run(rule)


@lru_cache(maxsize=None)
def small_ctx():
    return load_context(small_p_h1(), m5_path=None, h1_path=small_h1_csv(), t_to=window()[1],
                        owner_dir=OWNER)
