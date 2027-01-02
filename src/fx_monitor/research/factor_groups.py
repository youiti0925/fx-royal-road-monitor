"""グループの成立と、その数 (追補 2.4.3)。過半数の規則と投票列は固定。"""

from __future__ import annotations

from typing import Literal, Mapping, Sequence

from fx_monitor.research.factor_registry import REGISTRY

COUNTED_GROUPS: tuple[str, ...] = ("TREND", "MEAN_REVERSION", "MOMENTUM", "STRUCTURE", "PATTERN",
                                   "LEVEL", "TIME", "VOLATILITY", "FUNDAMENTAL")
FUND_GROUP = "FUNDAMENTAL"
TECH_GROUPS: tuple[str, ...] = tuple(g for g in COUNTED_GROUPS if g != FUND_GROUP)

GROUP_VOTERS: dict[str, tuple[str, ...]] = {
    g: tuple(col for fd in REGISTRY if fd.voter and fd.group == g
             for col in fd.columns if col.startswith("f_"))
    for g in COUNTED_GROUPS
}


def group_votes(row: Mapping[str, object], *,
                level_prefix: Literal["lv", "lvp"] = "lv") -> dict[str, int | None]:
    out: dict[str, int | None] = {}
    for group in COUNTED_GROUPS:
        columns = (f"f_{level_prefix}_confl",) if group == "LEVEL" else GROUP_VOTERS[group]
        vals = [row[col] for col in columns if row.get(col) is not None]
        out[group] = None if not vals else int(sum(vals) / len(vals) >= 0.5)
    return out


def count_groups(votes: Mapping[str, int | None],
                 groups: Sequence[str] = COUNTED_GROUPS) -> tuple[int, int]:
    """(成立数, 判定できた数)。"""
    known = [votes[g] for g in groups if votes[g] is not None]
    return sum(1 for v in known if v == 1), len(known)
