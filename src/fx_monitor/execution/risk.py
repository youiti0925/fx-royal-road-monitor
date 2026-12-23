"""枚数の計算 (CYCLE2_PLAN 4.2)。旧アプリの式の移植。損切りはトリガの構造の損切りを渡す。"""

from __future__ import annotations

import math
from dataclasses import dataclass

MAX_RISK_PCT: float = 0.01  # これを超える指定は拒否
DEFAULT_RISK_PCT: float = 0.005
_EPS = 1e-9


@dataclass(frozen=True)
class AccountSpec:
    currency: str  # "JPY" | "USD"
    balance: float  # 口座の通貨
    risk_pct: float = DEFAULT_RISK_PCT
    quote_to_account: float = 1.0  # 価格の通貨 1 単位 = 口座の通貨いくら (仮定の値)
    unit_step: int = 1000
    max_units: int = 100_000


@dataclass(frozen=True)
class RiskPlan:
    side: str  # "LONG" | "SHORT"
    entry: float
    stop: float
    take_profit: float
    units: int
    risk_pips: float
    risk_account: float
    reward_to_risk: float
    rejected: str | None


def position_size(capital: float, entry: float, stop: float, risk_pct: float = 0.01) -> float:
    """stop で損をする額が capital * risk_pct になる数量。"""
    if capital <= 0:
        raise ValueError("capital must be positive")
    if entry <= 0:
        raise ValueError("entry must be positive")
    distance = abs(entry - stop)
    if distance == 0:
        raise ValueError("entry and stop must differ")
    return capital * risk_pct / distance


def plan_trade_structural(side: str, entry: float, stop: float, take_profit: float,
                          account: AccountSpec, pip: float) -> RiskPlan:
    if side not in ("LONG", "SHORT"):
        raise ValueError(f"side が違います: {side!r}")
    dist = abs(entry - stop)
    rr = abs(take_profit - entry) / dist if dist > 0 else 0.0

    def result(units: int, rejected: str | None) -> RiskPlan:
        return RiskPlan(side, float(entry), float(stop), float(take_profit), units, dist / pip,
                        units * dist * account.quote_to_account, rr, rejected)

    if not account.risk_pct <= MAX_RISK_PCT:
        return result(0, "RISK_PCT_GT_MAX")
    if (side == "LONG" and stop >= entry) or (side == "SHORT" and stop <= entry):
        return result(0, "STOP_SIDE")
    if not (account.balance > 0 and account.risk_pct > 0):
        return result(0, "UNITS_LT_STEP")
    risk_amount = account.balance * account.risk_pct
    raw = position_size(account.balance / account.quote_to_account, entry, stop, account.risk_pct)
    # 浮動小数の誤差でちょうどの値が 1 段下がらないようにし、超えた時は 1 段下げる (切り上げない)
    steps = math.floor(raw / account.unit_step + _EPS)
    if steps * account.unit_step * dist * account.quote_to_account > risk_amount + _EPS:
        steps -= 1
    units = steps * account.unit_step
    if units < account.unit_step:
        return result(0, "UNITS_LT_STEP")
    if units > account.max_units:
        return result(0, "UNITS_GT_MAX")
    return result(int(units), None)
