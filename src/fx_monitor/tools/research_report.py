"""研究の報告を作る (計画 4.7)。候補ファイルは無い時だけ書く。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from fx_monitor.research.analysis import run_discovery, run_validation, select_candidates
from fx_monitor.research.report import write_report


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="research_report", description="第 1 周の報告を作ります")
    p.add_argument("--state", default="research_state/c1")
    p.add_argument("--out", default="docs/research/report_c1.md")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    state = Path(args.state)
    if not (state / "discovery" / "manifest.json").exists():
        print("発見期間の表がありません。先に research_build --split DISCOVERY を実行してください")
        return 2
    print("発見期間を集計します（暫定）", flush=True)
    summary = run_discovery(state)
    cand_path = state / "prereg" / "candidates_c1.json"
    if cand_path.exists():
        print("候補ファイルは既にあるので書き換えません")
    else:
        cand_path.parent.mkdir(parents=True, exist_ok=True)
        cand_path.write_text(json.dumps({"candidates": select_candidates(summary)},
                                        ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                             encoding="utf-8")
    candidates = json.loads(cand_path.read_text(encoding="utf-8"))["candidates"]
    print(f"候補 {len(candidates)} 件")
    if (state / "validation" / "manifest.json").exists():
        run_validation(state, candidates)
        print("検証期間を集計しました")
    write_report(state, Path(args.out))
    print(f"報告を書きました: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
