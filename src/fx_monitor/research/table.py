"""因子表 (計画 4.4)。1 行 = 1 トリガ。結果は別の表で 1 行 = (トリガ, 出口, コスト設定)。

行は消さない。出力に時刻・ホスト名・所要時間を入れない。
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Callable, Iterable, Literal, Mapping, Sequence

import numpy as np

from fx_monitor.market.bars import BarArray, quality_summary
from fx_monitor.market.events import NO_CALENDAR, EventCalendar
from fx_monitor.research import params as P
from fx_monitor.research.baseline import (BASELINE_EXITS, BaselineStats, all_bars_stats,
                                          bar_outcome_table, baseline_stats)
from fx_monitor.research.context import build_context
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.exits import EXITS, SENS_EXITS
from fx_monitor.research.factor_registry import factor_columns
from fx_monitor.research.factors import compute_factors
from fx_monitor.research.sim import CLOSED, mark_overlap, simulate
from fx_monitor.research.splits import day_id, split_of, truncate_for_discovery, week_id
from fx_monitor.research.triggers import KINDS, find_triggers
from fx_monitor.structure.asof import build_store

TRIGGER_META_COLS: tuple[str, ...] = (
    "id", "kind", "tf", "side", "source", "k", "t_close_k", "split", "week_id", "day_id",
    "dup_of", "object_id", "level_price", "stop", "atr_pips", "timeout_t")
OUTCOME_COLS: tuple[str, ...] = (
    "trigger_id", "exit_id", "cost_tag", "outcome", "reason", "entry_t", "entry", "stop", "target",
    "exit_t", "exit", "pips", "r", "risk_pips", "bars_held", "ambiguous", "mfe_pips", "mae_pips",
    "overlap")
BASELINE_COLS: tuple[str, ...] = tuple(f.name for f in fields(BaselineStats))
COST_TAG_SEQ: tuple[str, ...] = ("x1", "zero", "x2")
TABLE_FILES: tuple[str, ...] = ("triggers.csv.gz", "outcomes.csv.gz", "baseline.csv")
_INT = re.compile(r"-?\d+\Z")
_FLOAT = re.compile(r"-?(\d+\.\d*(e[+-]?\d+)?|\d+e[+-]?\d+)\Z")


@dataclass(frozen=True)
class BuildResult:
    split: str
    out_dir: Path
    n_triggers: int
    n_outcomes: int
    manifest: dict


def fmt_value(v: object) -> str:
    if v is None:
        return ""
    if isinstance(v, (bool, np.bool_)):
        return "1" if v else "0"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return repr(round(float(v), 10))
    return str(v)


def parse_value(s: str) -> object:
    if s == "":
        return None
    if _INT.match(s):
        return int(s)
    if _FLOAT.match(s):
        return float(s)
    return s


def _write_rows(f, columns: Sequence[str], rows: Iterable[Sequence[object]]) -> int:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(columns)
    n = 0
    for row in rows:
        writer.writerow([fmt_value(v) for v in row])
        n += 1
    return n


def write_csv_gz(path: Path, columns: Sequence[str], rows: Iterable[Sequence[object]]) -> None:
    with open(path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="") as f:
                _write_rows(f, columns, rows)


def read_csv_gz_raw(path: Path) -> tuple[list[str], list[list[str]]]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        columns = next(reader)
        return columns, list(reader)


def read_csv_gz(path: Path) -> tuple[list[str], list[dict[str, object]]]:
    columns, rows = read_csv_gz_raw(path)
    return columns, [{c: parse_value(v) for c, v in zip(columns, row)} for row in rows]


def join_row(trigger: Mapping[str, object], outcome: Mapping[str, object]) -> dict[str, object]:
    """トリガの全列 + 結果の列。結果の stop はトリガの stop と別の名前 exit_stop にする。"""
    row = dict(trigger)
    for key, v in outcome.items():
        row["exit_stop" if key == "stop" else key] = v
    return row


def load_joined(state_dir: Path, exit_id: str, cost_tag: str = "x1") -> list[dict[str, object]]:
    """state_dir は表のある区分のフォルダ (…/discovery など)。"""
    state_dir = Path(state_dir)
    _, triggers = read_csv_gz(state_dir / "triggers.csv.gz")
    by_id = {t["id"]: t for t in triggers}
    columns, rows = read_csv_gz_raw(state_dir / "outcomes.csv.gz")
    i_exit, i_cost = columns.index("exit_id"), columns.index("cost_tag")
    out = []
    for row in rows:
        if row[i_exit] == exit_id and row[i_cost] == cost_tag:
            res = {c: parse_value(v) for c, v in zip(columns, row)}
            out.append(join_row(by_id[res["trigger_id"]], res))
    return out


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _bars_sha256(bars: BarArray) -> str:
    h = hashlib.sha256()
    for a in (bars.t, bars.o, bars.h, bars.l, bars.c):
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


def _params() -> dict:
    return {name: getattr(P, name) for name in sorted(dir(P)) if name.isupper()}


def build_tables(m5: BarArray, h1: BarArray, split: Literal["DISCOVERY", "VALIDATION"],
                 out_dir: Path, *, events: EventCalendar = NO_CALENDAR,
                 split_fn: Callable[[int], str] | None = None, progress: bool = False,
                 input_files: Sequence[Path] | None = None) -> BuildResult:
    if split not in ("DISCOVERY", "VALIDATION"):
        raise ValueError(f"区分が違います: {split}")
    # 1. 発見期間は検証期間の足に触れない
    if split == "DISCOVERY" and split_fn is None:
        m5, h1 = truncate_for_discovery(m5, h1)
    of = split_of if split_fn is None else split_fn

    def say(text: str) -> None:
        if progress:
            print(text, flush=True)

    ctx = build_context(build_store(m5, h1), events=events)
    pip = ctx.pip
    m5b = ctx.store.tfs["M5"].bars
    usable = ctx.usable_events()

    # 3. トリガ
    found: dict[str, list] = {}
    trigs: list = []
    for tf in P.TRIGGER_TFS:
        found[tf] = find_triggers(ctx, tf)
        mine = [t for t in found[tf] if of(t.t_close_k) == split]
        trigs.extend(mine)
        say(f"  {tf}: トリガ {len(mine)} 件")
    trigs.sort(key=lambda t: (t.tf, t.k, t.source, t.kind, t.side, t.id))
    by_id = {t.id: t for t in trigs}
    if len(by_id) != len(trigs):
        raise ValueError("トリガの id が重複しています")

    # 4. トリガの表
    columns = list(TRIGGER_META_COLS) + factor_columns(("TRIGGER", "BAR", "LEVEL", "GROUP"))
    factor_cache: dict[tuple, dict] = {}

    def trigger_row(t) -> list[object]:
        key = (t.tf, t.k, t.side)
        fac = factor_cache.get(key)
        if fac is None:
            fac = factor_cache[key] = compute_factors(ctx, t.tf, t.k, t.side)
        meta = {name: getattr(t, name, None) for name in TRIGGER_META_COLS}
        meta.update(split=split, week_id=week_id(t.t_close_k), day_id=day_id(t.t_close_k))
        row = {**fac, **dict(t.attrs), **meta}
        return [row.get(c) for c in columns]

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv_gz(out_dir / "triggers.csv.gz", columns, (trigger_row(t) for t in trigs))
    factor_cache.clear()
    say("  トリガの表を書きました")

    # 5. 結果の表
    results = []
    for t in trigs:
        for spec in EXITS:
            if spec.status != "COMPUTED":
                continue
            tags = COST_TAG_SEQ if spec.exit_id in SENS_EXITS else ("x1",)
            for tag in tags:
                results.append(simulate(m5b, t, spec, COST_TAGS[tag], pip, events=usable,
                                        cost_tag=tag))
    results = mark_overlap(results, by_id)
    write_csv_gz(out_dir / "outcomes.csv.gz", OUTCOME_COLS,
                 ([getattr(r, c) for c in OUTCOME_COLS] for r in results))
    say(f"  結果の表を書きました ({len(results)} 行)")

    # 6. ランダム基準
    base_rows: list[list[object]] = []
    for tf in P.TRIGGER_TFS:
        t_close = ctx.store.tfs[tf].bars.t_close.tolist()
        mask = np.array([of(x) == split for x in t_close], dtype=bool)
        real = [t for t in found[tf] if t.source == "REAL"]
        for exit_id in BASELINE_EXITS:
            tbl = bar_outcome_table(ctx, tf, exit_id)
            # 本物側は主要統計と同じ行 (代表・重なりなし・損益が確定)
            real_r = {r.trigger_id: r.r for r in results
                      if r.exit_id == exit_id and r.cost_tag == "x1" and r.outcome in CLOSED
                      and not r.overlap and by_id[r.trigger_id].tf == tf
                      and by_id[r.trigger_id].source == "REAL"
                      and by_id[r.trigger_id].dup_of is None}
            for kind in KINDS:
                stats = baseline_stats(ctx, tf, kind, real, real_r, tbl, of)
                base_rows.append([getattr(stats, c) for c in BASELINE_COLS])
            every = all_bars_stats(tbl, mask)
            row = dict.fromkeys(BASELINE_COLS)
            row.update(kind="ALL_BARS", tf=tf, exit_id=exit_id, n_matched=every["n"],
                       win_rate_mean=every["win_rate"], exp_r_mean=every["exp_r"],
                       exp_pips_mean=every["exp_pips"])
            base_rows.append([row[c] for c in BASELINE_COLS])
        say(f"  {tf}: ランダム基準を計算しました")
    with open(out_dir / "baseline.csv", "w", encoding="utf-8", newline="") as f:
        _write_rows(f, BASELINE_COLS, base_rows)

    # 8. manifest
    if input_files is None:
        inputs = {"m5_bars": _bars_sha256(m5), "h1_bars": _bars_sha256(h1)}
    else:
        inputs = {Path(p).name: file_sha256(p) for p in input_files}
    rows_of = {"triggers.csv.gz": len(trigs), "outcomes.csv.gz": len(results),
               "baseline.csv": len(base_rows)}
    manifest = {
        "split": split, "inputs": inputs, "n_m5": len(m5), "n_h1": len(h1),
        "n_triggers": len(trigs), "n_outcomes": len(results),
        "files": {name: {"sha256": file_sha256(out_dir / name),
                         "bytes": (out_dir / name).stat().st_size, "rows": rows_of[name]}
                  for name in TABLE_FILES},
        "params": _params(), "calendar_status": events.status,
        "exits": [e.exit_id for e in EXITS if e.status == "COMPUTED"],
        "cost_tags": list(COST_TAG_SEQ),
        "quality": {"m5": quality_summary(m5, pip), "h1": quality_summary(h1, pip)},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8")
    return BuildResult(split, out_dir, len(trigs), len(results), manifest)
