"""通貨ペアのメタ情報 (pip 幅)。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SymbolMeta:
    symbol: str
    pip: float


_SYMBOLS: dict[str, SymbolMeta] = {"EURUSD": SymbolMeta("EURUSD", 0.0001)}


def symbol_meta(symbol: str = "EURUSD") -> SymbolMeta:
    """未登録の通貨ペアは KeyError。"""
    return _SYMBOLS[symbol]
