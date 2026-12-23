"""範囲の申告つきイベント表 (CYCLE2_PLAN 1.2)。

申告した期間と区分の中だけを「分かっている」とする。外は不明 (None) で、「イベントなし」とは読まない。
コードはイベントの行を作らない。
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from fx_monitor.market.events import (
    NO_CALENDAR,
    Event,
    EventCalendar,
    _epoch,
    event_s_block,
    event_tier,
)

COVERAGE_SCHEMA: int = 1
_DECL_KEYS = ("file", "start_utc", "end_utc", "tiers", "source", "compiled_by", "compiled_on",
              "owner_verified", "note")
_TIERS = ("S", "A", "B")
_CURRENCIES = ("USD", "EUR")
_DAY_S = 86400
_NONE_MIN = 1440.0


@dataclass(frozen=True)
class CoverageDecl:
    file: str
    start: int  # epoch 秒 (含む)
    end: int  # epoch 秒 (含まない)
    tiers: tuple[str, ...]
    source: str
    compiled_by: str
    compiled_on: str
    owner_verified: bool
    note: str


def _intervals(decls: tuple[CoverageDecl, ...], tier: str) -> list[tuple[int, int]]:
    """tier を含む申告の [start, end) を、重なる・接するものをつないで返す。"""
    out: list[tuple[int, int]] = []
    for a, b in sorted((d.start, d.end) for d in decls if tier in d.tiers):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


@dataclass(frozen=True)
class CoveredCalendar:
    events: tuple[Event, ...]  # (ts_utc, currency, name) の昇順
    decls: tuple[CoverageDecl, ...]  # ファイルが存在した申告だけ
    missing_files: tuple[str, ...]

    def covered(self, tier: str, t0: int, t1: int) -> bool:
        return any(a <= t0 and t1 < b for a, b in _intervals(self.decls, tier))

    def events_in(self, tier: str, t0: int, t1: int) -> tuple[Event, ...]:
        return tuple(e for e in self.events if e.tier == tier and t0 <= e.ts_utc <= t1)


EMPTY_CALENDAR = CoveredCalendar((), (), ())


def load_coverage(path: Path) -> tuple[CoverageDecl, ...]:
    path = Path(path)
    if not path.exists():
        return ()
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != COVERAGE_SCHEMA:
        raise ValueError(f"範囲の申告の schema_version が違います: {path}")
    out: list[CoverageDecl] = []
    for d in data["declarations"]:
        lack = [k for k in _DECL_KEYS if k not in d]
        if lack:
            raise ValueError(f"範囲の申告にキーがありません: {', '.join(lack)}")
        tiers = tuple(d["tiers"])
        if not tiers or not set(tiers) <= set(_TIERS):
            raise ValueError(f"区分の指定が違います: {d['tiers']!r}")
        start, end = _epoch(d["start_utc"]), _epoch(d["end_utc"])
        if not start < end:
            raise ValueError(f"期間の指定が違います: {d['file']}")
        out.append(CoverageDecl(d["file"], start, end, tiers, d["source"], d["compiled_by"],
                                d["compiled_on"], bool(d["owner_verified"]), d["note"]))
    return tuple(out)


def load_covered_calendar(owner_dir: Path = Path("owner_inputs"),
                          coverage_path: Path | None = None) -> CoveredCalendar:
    owner_dir = Path(owner_dir)
    path = owner_dir / "event_coverage.json" if coverage_path is None else Path(coverage_path)
    decls = load_coverage(path)
    if not decls:
        return EMPTY_CALENDAR
    used: list[CoverageDecl] = []
    missing: list[str] = []
    seen: set[tuple[int, str, str]] = set()
    events: list[Event] = []
    for d in decls:
        p = owner_dir / d.file
        if not p.exists():
            missing.append(d.file)
            continue
        used.append(d)
        with open(p, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for n, r in enumerate(rows, start=2):
            source = (r.get("source") or "").strip()
            if not source:
                raise ValueError(f"出典 (source) が空の行があります: {p} の {n} 行目")
            currency = r["currency"].strip().upper()
            if currency not in _CURRENCIES:
                continue
            impact = r["impact"].strip().upper()
            name = r["name"].strip()
            ts = _epoch(r["ts_utc"])
            tier = event_tier(name, currency, impact)
            if not (d.start <= ts < d.end and tier in d.tiers):
                continue
            key = (ts, currency, name.lower())
            if key in seen:
                continue
            seen.add(key)
            events.append(Event(ts, currency, impact, name, source,
                                (r.get("checked_by") or "").strip(), tier))
    events.sort(key=lambda e: (e.ts_utc, e.currency, e.name))
    return CoveredCalendar(tuple(events), tuple(used), tuple(missing))


def legacy_calendar(cal: CoveredCalendar) -> EventCalendar:
    """第 1 周の形 (ctx.events) に渡す。区分 S の区間が 1 つの時だけ「分かっている」。"""
    spans = _intervals(cal.decls, "S")
    if len(spans) != 1:
        return NO_CALENDAR
    a, b = spans[0]
    return EventCalendar("SOURCED_HISTORY", tuple(e for e in cal.events if e.tier == "S"), a, b)


def _kind(name: str) -> str:
    low = name.lower()
    if "non-farm" in low:
        return "NFP"
    if "cpi" in low:
        return "CPI"
    if "fomc" in low or "federal funds" in low:
        return "FOMC"
    if any(w in low for w in ("main refinancing", "monetary policy statement", "ecb press")):
        return "ECB"
    return "NONE"


def _regime(since: float, to: float) -> str:
    if since < 120:
        return "POST_2H"
    if to <= 120:
        return "PRE_2H"
    if since < _NONE_MIN:
        return "POST_DAY"
    if to < _NONE_MIN:
        return "EVENT_DAY_PRE"
    return "CLEAR"


def event_factors(cal: CoveredCalendar, asof_t: int) -> dict[str, object]:
    """区分 S だけ。前後 24 時間が範囲内でなければ値は None。"""
    cov = cal.covered("S", asof_t - _DAY_S, asof_t + _DAY_S)
    out: dict[str, object] = {"x_ev2_cov_s": int(cov), "f_ev2_s_clear": None,
                              "x_ev2_min_to_next_s": None, "x_ev2_min_since_s": None,
                              "x_ev2_regime": None, "x_ev2_kind_near": None}
    if not cov:
        return out
    near = cal.events_in("S", asof_t - _DAY_S, asof_t + _DAY_S)
    ahead = [e.ts_utc - asof_t for e in near if e.ts_utc >= asof_t]
    behind = [asof_t - e.ts_utc for e in near if e.ts_utc <= asof_t]
    to_next = min(ahead) / 60 if ahead else _NONE_MIN
    since = min(behind) / 60 if behind else _NONE_MIN
    out["f_ev2_s_clear"] = int(not event_s_block(asof_t, [e for e in cal.events if e.tier == "S"]))
    out["x_ev2_min_to_next_s"] = float(to_next)
    out["x_ev2_min_since_s"] = float(since)
    out["x_ev2_regime"] = _regime(since, to_next)
    # 同じ距離なら時刻の早い方 (near は時刻の昇順で、min は最初を返す)
    out["x_ev2_kind_near"] = (_kind(min(near, key=lambda e: abs(e.ts_utc - asof_t)).name)
                              if near else "NONE")
    return out


def coverage_summary(cal: CoveredCalendar) -> dict:
    by_tier: dict[str, int] = {}
    for e in cal.events:
        by_tier[e.tier] = by_tier.get(e.tier, 0) + 1
    return {
        "declarations": [{"file": d.file, "start": d.start, "end": d.end, "tiers": list(d.tiers),
                          "source": d.source, "compiled_by": d.compiled_by,
                          "compiled_on": d.compiled_on, "owner_verified": d.owner_verified,
                          "note": d.note} for d in cal.decls],
        "missing_files": list(cal.missing_files),
        "n_events": len(cal.events),
        "n_by_tier": by_tier,
        "owner_verified": bool(cal.decls) and all(d.owner_verified for d in cal.decls),
    }
