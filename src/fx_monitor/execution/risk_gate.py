"""リスク関門 (CYCLE2_PLAN 4.4)。止めることしかできない。入力は台帳から計算して渡す。"""

from __future__ import annotations

from dataclasses import dataclass

from fx_monitor.execution.ledger import Ledger
from fx_monitor.market import clock

_EPS = 1e-9
_RECORD_ONLY = ("EVENT_UNKNOWN",)  # 記録するだけで止めない


@dataclass(frozen=True)
class GateLimits:
    daily_loss_r: float = -2.0  # 取引日 (NY 17:00 区切り) の合計 R がこれ以下
    weekly_loss_r: float = -5.0
    max_consecutive_losses: int = 3
    max_open_positions: int = 1
    max_spread_mult: float = 3.0
    require_spread: bool = True


@dataclass(frozen=True)
class RiskState:
    t: int
    r_today: float
    r_week: float
    consecutive_losses_today: int
    open_positions: int
    spread_pips: float | None
    base_spread_pips: float
    s_event_block: bool | None
    data_ok: bool


@dataclass(frozen=True)
class BlockReason:
    code: str
    message: str


@dataclass(frozen=True)
class GateResult:
    allow: bool
    first_block: str | None
    blocks: tuple[BlockReason, ...]


def state_from_ledger(ledger: Ledger, t: int, *, spread_pips: float | None,
                      base_spread_pips: float, s_event_block: bool | None,
                      data_ok: bool) -> RiskState:
    day0 = clock.trading_day_start(t)
    week0 = clock.trading_week_start(t)
    closed = [p for p in ledger.closed_trades() if p["fill"]["fill_t"] <= t]
    today = [p for p in closed if p["fill"]["fill_t"] >= day0]
    streak = 0
    for p in reversed(today):
        if not p["r"] < 0:
            break
        streak += 1
    return RiskState(
        t=t,
        r_today=float(sum(p["r"] for p in today)),
        r_week=float(sum(p["r"] for p in closed if p["fill"]["fill_t"] >= week0)),
        consecutive_losses_today=streak,
        open_positions=len(ledger.open_positions()),
        spread_pips=spread_pips,
        base_spread_pips=base_spread_pips,
        s_event_block=s_event_block,
        data_ok=data_ok,
    )


def evaluate(state: RiskState, limits: GateLimits = GateLimits()) -> GateResult:
    blocks: list[BlockReason] = []

    def add(code: str, message: str) -> None:
        blocks.append(BlockReason(code, message))

    if not state.data_ok:
        add("DATA", "足のデータがつながっていません")
    if state.s_event_block is True:
        add("EVENT_S", "重要な発表の前後です")
    elif state.s_event_block is None:
        add("EVENT_UNKNOWN", "発表の表の範囲外で、分かりません (記録だけ)")
    if state.spread_pips is None:
        if limits.require_spread:
            add("SPREAD_MISSING", "スプレッドが分かりません")
    elif state.spread_pips > state.base_spread_pips * limits.max_spread_mult + _EPS:
        add("SPREAD", "スプレッドが広すぎます")
    if state.r_today <= limits.daily_loss_r:
        add("DAILY_LOSS", "1 日の損失の上限に達しました")
    if state.r_week <= limits.weekly_loss_r:
        add("WEEKLY_LOSS", "1 週の損失の上限に達しました")
    if state.consecutive_losses_today >= limits.max_consecutive_losses:
        add("CONSECUTIVE_LOSSES", "今日の連敗が上限に達しました")
    if state.open_positions >= limits.max_open_positions:
        add("MAX_OPEN", "持っている数が上限です")
    stopping = [b.code for b in blocks if b.code not in _RECORD_ONLY]
    return GateResult(not stopping, stopping[0] if stopping else None, tuple(blocks))
