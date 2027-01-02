"""足 k・向き side の因子 1 行を作る。行は絞り込まない。"""

from __future__ import annotations

import math
from typing import Literal

from fx_monitor.research.bar_factors import bar_factors
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.factor_groups import TECH_GROUPS, count_groups, group_votes
from fx_monitor.research.factor_registry import REGISTRY, factor_columns
from fx_monitor.research.level_factors import level_factors
from fx_monitor.structure.level_sets import levels_asof

_BAR_DEFS = tuple(fd for fd in REGISTRY if fd.scope == "BAR")
_COLUMNS = tuple(factor_columns(("BAR", "LEVEL", "GROUP")))


def align(direction: str | None, side: Literal["LONG", "SHORT"]) -> int | None:
    if direction is None:
        return None
    return int(direction == side or direction == "BOTH")


def _clean(v):
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, float):
        return float(v) if math.isfinite(v) else None
    return int(v)


def compute_factors(ctx: ResearchContext, tf: str, k: int,
                    side: Literal["LONG", "SHORT"]) -> dict[str, int | float | str | None]:
    bf = bar_factors(ctx, tf, k)
    row: dict[str, object] = {}
    for fd in _BAR_DEFS:
        fv = bf[fd.name]
        if fd.kind == "DIR":
            row[fd.columns[0]] = align(fv.direction, side)
            row[fd.columns[1]] = fv.direction
        elif fd.kind == "FLAG":
            row[fd.columns[0]] = align(fv.direction, side)
        else:
            row[fd.columns[0]] = fv.value

    key = ("levels", tf, k)
    ls = ctx.cache.get(key)
    if ls is None:
        ls = ctx.cache[key] = levels_asof(ctx.store, tf, k)
    data = ctx.store.tfs[tf]
    row.update(level_factors(ls.levels, float(data.bars.c[k]), float(data.atr[k]), side))
    row["lv_FIBR_separable"] = ls.fibr_separable
    row["lv_FIBE_separable"] = ls.fibe_separable

    votes = group_votes(row, level_prefix="lv")
    for group, v in votes.items():
        row[f"grp_{group}"] = v
    row["c_groups"], row["c_groups_known"] = count_groups(votes)
    row["c_groups_tech"], row["c_groups_tech_known"] = count_groups(votes, TECH_GROUPS)
    row["c_groups_placebo"] = count_groups(group_votes(row, level_prefix="lvp"), TECH_GROUPS)[0]
    return {col: _clean(row[col]) for col in _COLUMNS}
