"""模擬の発注口 (CYCLE2_PLAN 4.5)。約定は研究のシミュレータとコストの前提をそのまま使う。

渡された足より先は見ない。ネットワークに触れない。乱数を使わない。
"""

from __future__ import annotations

from typing import Mapping, Protocol, Sequence

import numpy as np

from fx_monitor.execution.fills import ExecutionFill
from fx_monitor.market.bars import BarArray
from fx_monitor.market.events import Event
from fx_monitor.research import sim
from fx_monitor.research.costs import CostModel, spread_pips
from fx_monitor.research.exits import ExitSpec
from fx_monitor.research.triggers import Trigger

_SYMBOL = "EURUSD"


class Gateway(Protocol):
    name: str

    def open(self, trig: Trigger, spec: ExitSpec,
             bars: BarArray) -> "tuple[ExecutionFill, sim.SimResult] | sim.SimResult": ...

    def poll(self, position: Mapping,
             bars: BarArray) -> "tuple[ExecutionFill, sim.SimResult] | None": ...


def _window(trig: Trigger, bars: BarArray) -> tuple[BarArray, int]:
    """速さのため、トリガの足の少し前からにする。(足, その中の ENTRY の足の番号)。"""
    e = int(np.searchsorted(bars.t, trig.t_close_k, side="left"))
    start = max(0, e - 3)
    return bars.slice(start, len(bars)), e - start


class SimGateway:
    name = "sim"

    def __init__(self, cost: CostModel, cost_tag: str, pip: float,
                 events: Sequence[Event] = ()) -> None:
        self.cost = cost
        self.cost_tag = cost_tag
        self.pip = pip
        self.events = tuple(events)
        self._seq = 0

    def _simulate(self, bars: BarArray, trig: Trigger, spec: ExitSpec) -> sim.SimResult:
        return sim.simulate(bars, trig, spec, self.cost, self.pip, events=self.events,
                            cost_tag=self.cost_tag)

    def _fill(self, side: str, action: str, expected: float, actual: float, units: int,
              bid: float | None, t_spread: int, fill_t: int) -> ExecutionFill:
        self._seq += 1
        sp = spread_pips(t_spread, self.cost, self.events)
        ask = None if bid is None else bid + sp * self.pip
        return ExecutionFill(_SYMBOL, side, action, float(expected), float(actual), int(units),
                             bid, ask, float(sp), f"SIM-{self._seq}", int(fill_t), int(fill_t),
                             int(fill_t))

    def open(self, trig: Trigger, spec: ExitSpec,
             bars: BarArray) -> tuple[ExecutionFill, sim.SimResult] | sim.SimResult:
        window, e = _window(trig, bars)
        res = self._simulate(window, trig, spec)
        if res.outcome in ("NO_ENTRY", "UNEVALUABLE") or res.entry is None:
            return res
        o = float(window.o[e])
        return self._fill(trig.side, "OPEN", o, res.entry, 0, o, res.entry_t, res.entry_t), res

    def poll(self, position: Mapping,
             bars: BarArray) -> tuple[ExecutionFill, sim.SimResult] | None:
        """position は trig・spec・units を持つ。まだ決済していなければ None。"""
        trig, spec = position["trig"], position["spec"]
        window, e = _window(trig, bars)
        res = self._simulate(window, trig, spec)
        if res.outcome not in sim.CLOSED:
            return None
        i = e + res.bars_held - 1
        bid = None
        if res.outcome == "STOP":
            expected = res.stop
        elif res.outcome == "TARGET":
            expected = res.target
        else:  # 時間切れ・週末: 足の値 (金曜の締めだけ始値)
            at_open = res.outcome == "WEEKEND" and res.reason == "FRIDAY"
            bid = expected = float(window.o[i] if at_open else window.c[i])
        fill = self._fill(trig.side, "CLOSE", expected, res.exit, position["units"], bid,
                          int(window.t[i]), res.exit_t)
        return fill, res
