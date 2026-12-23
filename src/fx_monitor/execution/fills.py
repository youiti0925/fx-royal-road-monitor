"""約定の監査記録 (CYCLE2_PLAN 4.5)。時刻は epoch 秒、スプレッドは pips。"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from fx_monitor.market.symbol import symbol_meta


@dataclass(frozen=True)
class ExecutionFill:
    symbol: str
    side: str  # 持ち高の向き "LONG" | "SHORT"
    action: str  # "OPEN" | "CLOSE"
    expected_price: float
    actual_price: float
    units: int
    bid: float | None
    ask: float | None
    spread_pips: float | None
    order_id: str
    request_t: int
    response_t: int
    fill_t: int

    @property
    def slippage_pips(self) -> float:
        """不利な方向が正。"""
        buying = (self.side == "LONG") == (self.action == "OPEN")
        diff = self.actual_price - self.expected_price
        return (diff if buying else -diff) / symbol_meta(self.symbol).pip

    @property
    def latency_s(self) -> int:
        return self.response_t - self.request_t

    def to_dict(self) -> dict:
        return {**asdict(self), "slippage_pips": self.slippage_pips, "latency_s": self.latency_s}
