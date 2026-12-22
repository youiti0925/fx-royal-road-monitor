"""コストの仮定 (設計 5.3・追補 2.7)。数字はすべて仮定で、実測ではない。"""

from __future__ import annotations

import dataclasses
import json
from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np

from fx_monitor.market import clock
from fx_monitor.market.events import Event

EVENT_SPREAD_WINDOW_S: int = 300


@dataclass(frozen=True)
class CostModel:
    spread_day_pips: float = 0.6
    spread_night_pips: float = 1.0
    spread_rollover_pips: float = 2.5
    slip_entry_pips: float = 0.2
    slip_stop_pips: float = 0.5
    multiplier: float = 1.0


ZERO_COST = CostModel(0.0, 0.0, 0.0, 0.0, 0.0, 1.0)
COST_AUTO = CostModel()
COST_X2 = dataclasses.replace(CostModel(), multiplier=2.0)
COST_TAGS: dict[str, CostModel] = {"x1": COST_AUTO, "zero": ZERO_COST, "x2": COST_X2}


def _is_rollover_spread(t_utc: int, events: Sequence[Event] | None) -> bool:
    d = clock.local_dt(t_utc, clock.NY)
    minute = d.hour * 60 + d.minute
    if 16 * 60 + 55 <= minute < 18 * 60 + 5:
        return True
    if d.weekday() == 6 and 17 * 60 <= minute < 19 * 60:
        return True
    for ev in events or ():
        if ((ev.tier in ("S", "A") or ev.impact == "HIGH")
                and abs(t_utc - ev.ts_utc) <= EVENT_SPREAD_WINDOW_S):
            return True
    return False


def _base_spread(hour_utc: int, cost: CostModel) -> float:
    return cost.spread_day_pips if 7 <= hour_utc < 20 else cost.spread_night_pips


def spread_pips(t_utc: int, cost: CostModel, events: Sequence[Event] | None = None) -> float:
    if _is_rollover_spread(int(t_utc), events):
        base = cost.spread_rollover_pips
    else:
        base = _base_spread((int(t_utc) // 3600) % 24, cost)
    return base * cost.multiplier


def spread_series(t: np.ndarray, cost: CostModel,
                  events: Sequence[Event] | None = None) -> np.ndarray:
    return np.array([spread_pips(x, cost, events) for x in np.asarray(t).tolist()],
                    dtype=np.float64)


def _round_trip(spread: float, cost: CostModel, stop_exit: bool) -> float:
    total = spread + cost.slip_entry_pips * cost.multiplier
    if stop_exit:
        total += cost.slip_stop_pips * cost.multiplier
    return total


def round_trip_cost_pips(cost: CostModel, t_utc: int, events: Sequence[Event] | None = None, *,
                         stop_exit: bool) -> float:
    return _round_trip(spread_pips(t_utc, cost, events), cost, stop_exit)


def breakeven_win_rate_net(target_pips: float, stop_pips: float, slip_stop_pips: float) -> float:
    loss = stop_pips + slip_stop_pips
    return loss / (target_pips + loss)


def cost_table_json(cost: CostModel = COST_AUTO) -> str:
    def row(spread: float) -> dict[str, float]:
        return {"spread_pips": spread,
                "round_trip_target_exit_pips": _round_trip(spread, cost, False),
                "round_trip_stop_exit_pips": _round_trip(spread, cost, True)}

    table = {
        "assumption": True,
        "note_ja": "仮定。ownerの口座の実測ではありません",
        "model": asdict(cost),
        "by_hour_utc": [{"hour": h, **row(_base_spread(h, cost) * cost.multiplier)}
                        for h in range(24)],
        "rollover": {
            **row(cost.spread_rollover_pips * cost.multiplier),
            "when_ja": "NY 16:55〜18:05、NY 日曜 17:00〜19:00、出典つきイベント "
                       "(区分 S・A または HIGH) の前後 5 分",
        },
    }
    return json.dumps(table, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
