"""監査後の値を計算して、報告を書き直す。research_report の後に実行する。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from fx_monitor.market.bars import load_ohlc_csv
from fx_monitor.market.events import load_history_events
from fx_monitor.research.audit_c1 import compute_audit, render_audited
from fx_monitor.research.context import build_context
from fx_monitor.research.splits import split_of, truncate_for_discovery
from fx_monitor.structure.asof import build_store
from fx_monitor.tools.research_build import _EVENTS, _H1, _M5


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="research_audit", description="監査後の報告を作ります")
    p.add_argument("--state", default="research_state/c1")
    p.add_argument("--out", default="docs/research/report_c1.md")
    p.add_argument("--m5", default=_M5)
    p.add_argument("--h1", default=_H1)
    p.add_argument("--events", default=_EVENTS)
    args = p.parse_args(argv)
    state = Path(args.state)
    if not (state / "discovery" / "summary.json").exists():
        print("要約がありません。先に research_report を実行してください")
        return 2
    events_path = Path(args.events)
    events = load_history_events(events_path,
                                 events_path.with_name(events_path.stem + "_coverage.json"))
    m5, h1 = truncate_for_discovery(load_ohlc_csv(Path(args.m5), "M5"),
                                    load_ohlc_csv(Path(args.h1), "H1"))
    ctx = build_context(build_store(m5, h1), events=events)
    compute_audit(ctx, state, split_of)
    Path(args.out).write_text(render_audited(state), encoding="utf-8")
    print(f"監査後の報告を書きました: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
