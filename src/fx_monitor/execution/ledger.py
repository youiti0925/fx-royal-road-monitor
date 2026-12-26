"""追記専用の台帳 (CYCLE2_PLAN 4.3)。JSONL。各行は前の行の sha256 を持つ。時計は読まない。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping

SCHEMA: str = "ledger.1"
TYPES: tuple[str, ...] = ("RUN_START", "SIGNAL", "OPEN", "CLOSE", "MARK_DAY", "RUN_END")
_ZERO = "0" * 64


class LedgerError(ValueError):
    pass


def _canonical(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)


def _digest(seq: int, prev: str, type_: str, payload: object) -> str:
    body = {"seq": seq, "prev_sha256": prev, "type": type_, "payload": payload}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _scan(path: Path) -> tuple[list[dict], int | None]:
    """(正しく読めた行, 最初に壊れている seq)。"""
    data = Path(path).read_bytes()
    lines = data.split(b"\n")
    tail = lines.pop()  # 正しいファイルは改行で終わる
    if tail:
        lines.append(tail)
    records: list[dict] = []
    prev = _ZERO
    for seq, line in enumerate(lines, start=1):
        try:
            rec = json.loads(line.decode("utf-8"))
            ok = (set(rec) == {"seq", "prev_sha256", "type", "payload", "sha256"}
                  and rec["seq"] == seq and rec["prev_sha256"] == prev
                  and rec["sha256"] == _digest(seq, prev, rec["type"], rec["payload"])
                  and line.decode("utf-8") == _canonical(rec))
        except (ValueError, TypeError, KeyError):
            ok = False
        if not ok:
            return records, seq
        records.append(rec)
        prev = rec["sha256"]
    if tail:  # 最後の行に改行が無い (書きかけ)
        return records, len(lines)
    return records, None


def verify_chain(path: Path) -> tuple[bool, int | None]:
    _, broken = _scan(Path(path))
    return broken is None, broken


class Ledger:
    def __init__(self, path: Path | None) -> None:
        """path が None ならメモリだけ (dry-run)。"""
        self.path = None if path is None else Path(path)
        self._records: list[dict] = []
        if self.path is not None and self.path.exists():
            records, broken = _scan(self.path)
            if broken is not None:
                raise LedgerError(f"台帳の連鎖が壊れています (seq {broken}): {self.path}")
            self._records = records

    def append(self, type_: str, payload: Mapping) -> dict:
        if type_ not in TYPES:
            raise LedgerError(f"台帳の種類が違います: {type_!r}")
        seq = len(self._records) + 1
        prev = self._records[-1]["sha256"] if self._records else _ZERO
        clean = json.loads(_canonical(dict(payload)))
        rec = {"seq": seq, "prev_sha256": prev, "type": type_, "payload": clean,
               "sha256": _digest(seq, prev, type_, clean)}
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8", newline="") as f:
                f.write(_canonical(rec) + "\n")
        self._records.append(rec)
        return rec

    def records(self, type_: str | None = None) -> list[dict]:
        return [r for r in self._records if type_ is None or r["type"] == type_]

    def closed_trades(self) -> list[dict]:
        return sorted((r["payload"] for r in self.records("CLOSE")),
                      key=lambda p: p["fill"]["fill_t"])

    def open_positions(self) -> list[dict]:
        closed = {r["payload"]["position_id"] for r in self.records("CLOSE")}
        return [r["payload"] for r in self.records("OPEN")
                if r["payload"]["position_id"] not in closed]

    def balance(self) -> float:
        start = self.records("RUN_START")
        base = float(start[0]["payload"]["account"]["balance"]) if start else 0.0
        return base + sum(float(r["payload"]["pnl_account"]) for r in self.records("CLOSE"))
