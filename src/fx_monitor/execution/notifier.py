"""画面かファイルに出すだけの通知 (CYCLE2_PLAN 4.5)。外部のサービスは無い。"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Protocol, TextIO

EVENTS: tuple[str, ...] = ("SIGNAL_TAKE", "SIGNAL_BLOCKED", "OPEN", "CLOSE", "DAY_LIMIT")


class Notifier(Protocol):
    def emit(self, text: str) -> None: ...


class ConsoleNotifier:
    def __init__(self, stream: TextIO | None = None) -> None:
        self.stream = stream

    def emit(self, text: str) -> None:
        print(text, file=self.stream if self.stream is not None else sys.stdout)


class FileNotifier:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def emit(self, text: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8", newline="") as f:
            f.write(" ".join(text.splitlines()) + "\n")


class NullNotifier:
    def emit(self, text: str) -> None:
        return None


def format_alert(event: str, payload: Mapping) -> str:
    """事実だけを書く。行動をうながす文は書かない。先頭は必ず [模擬]。"""
    if event not in EVENTS:
        raise ValueError(f"通知の種類が違います: {event!r}")
    when = datetime.fromtimestamp(int(payload["t"]), timezone.utc).strftime("%Y-%m-%d %H:%MZ")
    head = f"[模擬] {when} {payload.get('tf', '')} {payload.get('kind', '')}".rstrip()
    way = {"LONG": "買い方向", "SHORT": "売り方向"}.get(payload.get("side"), "")
    cur = {"JPY": "円", "USD": "ドル"}.get(payload.get("currency"), "")
    blocks = "・".join(payload.get("blocks") or ())
    if event == "SIGNAL_TAKE":
        return (f"{head} {way}のトリガ。関門: 通過。{payload['units'] / 10000:g} 万通貨、"
                f"損切り {payload['risk_pips']:.1f} pips（約 {payload['risk_account']:,.0f} {cur}）")
    if event == "SIGNAL_BLOCKED":
        return f"{head} {way}のトリガ。関門: 見送り（{blocks}）"
    if event == "OPEN":
        return (f"{head} {way}の模擬の持ち高を記録。約定 {payload['price']:.5f}、"
                f"{payload['units'] / 10000:g} 万通貨")
    if event == "CLOSE":
        return (f"{head} {way}の模擬の決済を記録。{payload['outcome']}、{payload['pips']:+.1f} pips、"
                f"{payload['r']:+.2f}R、損益 {payload['pnl_account']:+,.0f} {cur}")
    return f"{head} 1 日の上限に達したため、この取引日の残りは見送りになります（{blocks}）"
