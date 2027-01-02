"""第 2 周の集計と報告 (CYCLE2_PLAN 3.8)。発見の集計 → 候補 → (候補があれば検証) → 報告。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from fx_monitor.research.c2.analysis_c2 import (
    read_log,
    run_discovery_c2,
    run_validation_c2,
    select_candidates_c2,
)
from fx_monitor.research.c2.prereg_c2 import ROOT
from fx_monitor.research.c2.profiles import P_H1, P_M5
from fx_monitor.research.c2.report_c2 import render_report_c2


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="research2_report", description="第 2 周の報告を作ります")
    p.add_argument("--state", default=str(ROOT / "research_state/c2"))
    p.add_argument("--out", default=str(ROOT / "docs/research/report_c2.md"))
    p.add_argument("--force-revalidate", action="store_true",
                   help="検証をやり直す (owner の指示がある時だけ)")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    root = Path(args.state)
    found = [p for p in (P_H1, P_M5)
             if (root / p.profile_id.lower() / "discovery" / "manifest.json").exists()]
    if not found:
        print("発見期間の表がありません。先に research2_build --split DISCOVERY を実行してください")
        return 2
    for profile in found:
        state = root / profile.profile_id.lower()
        print(f"{profile.profile_id}: 発見期間を集計します（暫定）", flush=True)
        summary = run_discovery_c2(state, profile)
        candidates = select_candidates_c2(summary, profile)
        print(f"{profile.profile_id}: 候補 {len(candidates)} 件")
        if not candidates:
            run_validation_c2(state, profile, candidates)
        elif not (state / "validation" / "manifest.json").exists():
            print(f"{profile.profile_id}: 検証の表がありません。research2_build --profile "
                  f"{profile.profile_id} --split VALIDATION の後で、もう一度実行してください")
        elif (any(r["result"] == "RUN" for r in read_log(state))
              and (state / "validation" / "summary.json").exists() and not args.force_revalidate):
            print(f"{profile.profile_id}: 検証は実行済みです（やり直しません）")
        else:
            run_validation_c2(state, profile, candidates, force=args.force_revalidate)
            print(f"{profile.profile_id}: 検証期間を 1 回評価しました")
    text = render_report_c2(root)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="")
    print(f"報告を書きました: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
