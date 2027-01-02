"""研究用の因子表を作る (計画 4.7)。ファイルを読んで書くだけ。"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Sequence

from fx_monitor.market.bars import load_ohlc_csv
from fx_monitor.market.events import load_history_events
from fx_monitor.research.table import build_tables, file_sha256

_M5 = "data/ohlc/yf_eurusd_m5_60d_20261222.csv"
_H1 = "data/ohlc/yf_eurusd_h1_730d_20261222.csv"
_EVENTS = "owner_inputs/history_events.csv"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="research_build", description="第 1 周の因子表を作ります")
    p.add_argument("--split", required=True, choices=("DISCOVERY", "VALIDATION"))
    p.add_argument("--state", default="research_state/c1")
    p.add_argument("--m5", default=_M5)
    p.add_argument("--h1", default=_H1)
    p.add_argument("--events", default=_EVENTS)
    p.add_argument("--force-revalidate", metavar="理由", default=None,
                   help="検証をやり直す理由 (記録に残ります)")
    return p


def _fail(text: str) -> int:
    print(text)
    return 2


def _read_log(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _append_log(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    state = Path(args.state)
    events_path = Path(args.events)
    coverage = events_path.with_name(events_path.stem + "_coverage.json")
    inputs = [Path(args.m5), Path(args.h1)]
    inputs += [p for p in (events_path, coverage) if p.exists()]
    missing = [str(p) for p in inputs[:2] if not p.exists()]
    if missing:
        return _fail(f"入力ファイルがありません: {', '.join(missing)}")
    if args.force_revalidate is not None:
        if args.split != "VALIDATION" or not args.force_revalidate.strip():
            return _fail("--force-revalidate は検証の時に、空でない理由を付けて使います")

    if args.split == "VALIDATION":
        cand_path = state / "prereg" / "candidates_c1.json"
        if not cand_path.exists():
            return _fail("候補ファイルがありません。先に発見期間の報告を作ってください")
        candidates = json.loads(cand_path.read_text(encoding="utf-8"))["candidates"]
        log_path = state / "validation_log.jsonl"
        log = _read_log(log_path)
        record = {"run": len(log) + 1,
                  "candidates_sha256": hashlib.sha256(cand_path.read_bytes()).hexdigest(),
                  "inputs": {p.name: file_sha256(p) for p in inputs}}
        if not candidates:
            _append_log(log_path, {**record, "reason": "候補なし"})
            print("候補なしのため、検証は計算しません")
            return 0
        if log and args.force_revalidate is None:
            return _fail("検証は実行済みです。やり直すには --force-revalidate \"理由\" を付けてください")
        # 計算の前に記録する (途中で止まっても 1 回と数える)
        _append_log(log_path, {**record, "reason": args.force_revalidate or "初回"})

    events = load_history_events(events_path, coverage)
    m5 = load_ohlc_csv(Path(args.m5), "M5")
    h1 = load_ohlc_csv(Path(args.h1), "H1")
    print(f"{args.split} の表を作ります（暫定）", flush=True)
    result = build_tables(m5, h1, args.split, state / args.split.lower(), events=events,
                          progress=True, input_files=inputs)
    m = result.manifest
    print(f"トリガ {result.n_triggers} 件、結果 {result.n_outcomes} 行、カレンダー "
          f"{m['calendar_status']}")
    for name, info in sorted(m["files"].items()):
        print(f"  {name}: {info['rows']} 行 {info['bytes']} バイト sha256 {info['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
