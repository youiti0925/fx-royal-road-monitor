"""段階 4 のテスト用: 小さい実データで表を作る。"""

from __future__ import annotations

from pathlib import Path

from fx_monitor.research.table import build_tables
from tests.helpers.realdata import small_real


def build_small(state_dir: Path):
    """state_dir/discovery に表を作る。区分はテスト用にすべて発見期間とする。"""
    m5, h1 = small_real()
    return build_tables(m5, h1, "DISCOVERY", Path(state_dir) / "discovery",
                        split_fn=lambda t: "DISCOVERY")
