"""因子の計算が共有する入れ物。"""

from __future__ import annotations

from dataclasses import dataclass, field

from fx_monitor.market.events import NO_CALENDAR, Event, EventCalendar
from fx_monitor.research.costs import COST_AUTO, CostModel
from fx_monitor.structure.asof import BarStore
from fx_monitor.structure.indicators_series import IndicatorSeries, compute_indicators

IND_TFS: tuple[str, ...] = ("M5", "M15", "H1", "H4", "D1")


@dataclass
class ResearchContext:
    store: BarStore
    pip: float
    ind: dict[str, IndicatorSeries]
    events: EventCalendar
    cost: CostModel
    cache: dict = field(default_factory=dict)

    def usable_events(self) -> tuple[Event, ...]:
        """範囲の申告がない表の行は使わない。"""
        return self.events.events if self.events.status == "SOURCED_HISTORY" else ()


def build_context(store: BarStore, *, events: EventCalendar = NO_CALENDAR,
                  cost: CostModel = COST_AUTO) -> ResearchContext:
    ind = {tf: compute_indicators(store.tfs[tf].bars, store.tfs[tf].gap) for tf in IND_TFS}
    return ResearchContext(store, store.pip, ind, events, cost, {})


def htf_index(ctx: ResearchContext, tf: str, k: int, tf_h: str) -> int | None:
    return ctx.store.asof_index(tf_h, int(ctx.store.tfs[tf].bars.t_close[k]))
