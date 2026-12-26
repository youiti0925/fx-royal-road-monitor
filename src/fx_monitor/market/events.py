"""経済イベント (設計 7.3・追補 2.5.1 の縮小版 [C1-20])。

出典つきの表と、その表が対象期間を全部含むという申告の両方がある時だけ「分かっている」。
コードはイベントの行を作らない。
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, Sequence

Tier = Literal["S", "A", "B", "C", "HOLIDAY"]

S_BLOCK_PRE_MIN: int = 30
S_BLOCK_POST_MIN: int = 60
S_BLOCK_POST_LONG_MIN: int = 120
LONG_POST_WORDS: tuple[str, ...] = ("fomc", "federal funds rate", "main refinancing rate",
                                    "monetary policy statement", "press conference")

_S_USD = ("non-farm employment change", "cpi", "federal funds rate", "fomc statement",
          "fomc press conference")
_S_EUR = ("main refinancing rate", "monetary policy statement", "ecb press conference")
_A_WORDS = ("core pce price index", "ism manufacturing pmi", "ism services pmi", "retail sales",
            "advance gdp", "flash manufacturing pmi", "flash services pmi", "cpi flash estimate",
            "testifies")
_B_WORDS = ("unemployment claims", "jolts", "adp", "ifo", "zew", "meeting minutes")
_CURRENCIES = ("USD", "EUR")


@dataclass(frozen=True)
class Event:
    ts_utc: int
    currency: str
    impact: str
    name: str
    source: str
    checked_by: str
    tier: str


@dataclass(frozen=True)
class EventCalendar:
    status: Literal["SOURCED_HISTORY", "NOT_APPLIED"]
    events: tuple[Event, ...]
    cover_start: int | None
    cover_end: int | None


NO_CALENDAR = EventCalendar("NOT_APPLIED", (), None, None)


def _has(title: str, word: str) -> bool:
    return re.search(r"\b" + re.escape(word) + r"\b", title.lower()) is not None


def _has_any(title: str, words: Sequence[str]) -> bool:
    return any(_has(title, w) for w in words)


def event_tier(title: str, currency: str, impact: str) -> Tier:
    if impact == "HOLIDAY":
        return "HOLIDAY"
    if currency == "USD" and not _has(title, "adp") and _has_any(title, _S_USD):
        return "S"
    if currency == "EUR" and _has_any(title, _S_EUR):
        return "S"
    if currency in _CURRENCIES:
        if _has_any(title, _A_WORDS) or impact == "HIGH":
            return "A"
        if impact == "MEDIUM" or _has_any(title, _B_WORDS):
            return "B"
    return "C"


def _epoch(text: str) -> int:
    d = datetime.fromisoformat(text.strip())
    if d.tzinfo is None:
        raise ValueError(f"時刻にタイムゾーンがありません: {text!r}")
    return int(d.timestamp())


def load_history_events(
    path: Path = Path("owner_inputs/history_events.csv"),
    coverage_path: Path = Path("owner_inputs/history_events_coverage.json"),
) -> EventCalendar:
    path, coverage_path = Path(path), Path(coverage_path)
    if not path.exists():
        return NO_CALENDAR
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    events: list[Event] = []
    for n, r in enumerate(rows, start=2):
        if not (r.get("source") or "").strip():
            raise ValueError(f"出典 (source) が空の行があります: {path} の {n} 行目")
        currency = r["currency"].strip().upper()
        if currency not in _CURRENCIES:
            continue
        impact = r["impact"].strip().upper()
        name = r["name"].strip()
        events.append(Event(_epoch(r["ts_utc"]), currency, impact, name, r["source"].strip(),
                            (r.get("checked_by") or "").strip(),
                            event_tier(name, currency, impact)))
    if not events:
        return NO_CALENDAR
    events.sort(key=lambda e: (e.ts_utc, e.currency, e.name))

    if coverage_path.exists():
        cover = json.loads(coverage_path.read_text(encoding="utf-8"))
        if str(cover.get("source") or "").strip():
            return EventCalendar("SOURCED_HISTORY", tuple(events), _epoch(cover["start_utc"]),
                                 _epoch(cover["end_utc"]))
    return EventCalendar("NOT_APPLIED", tuple(events), None, None)


def calendar_status(cal: EventCalendar, t_utc: int) -> Literal["KNOWN", "UNKNOWN"]:
    if (cal.status == "SOURCED_HISTORY" and cal.cover_start is not None
            and cal.cover_end is not None and cal.cover_start <= t_utc < cal.cover_end):
        return "KNOWN"
    return "UNKNOWN"


def event_s_block(t_utc: int, events: Sequence[Event]) -> bool:
    """区分 S の 30 分前〜60 分後 (FOMC・ECB は 120 分後)。境界は含まない。"""
    for ev in events:
        if ev.tier != "S":
            continue
        m = (t_utc - ev.ts_utc) / 60
        post = S_BLOCK_POST_LONG_MIN if _has_any(ev.name, LONG_POST_WORDS) else S_BLOCK_POST_MIN
        if -S_BLOCK_PRE_MIN < m < post:
            return True
    return False
