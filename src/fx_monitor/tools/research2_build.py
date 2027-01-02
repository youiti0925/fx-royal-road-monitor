"""第 2 周の因子表を作る (CYCLE2_PLAN 3.8)。ファイルを読んで書くだけ。"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Sequence

from fx_monitor.research.c2.prereg_c2 import PREREG_DIR, ROOT, check_prereg
from fx_monitor.research.c2.profiles import PROFILES
from fx_monitor.research.c2.table_c2 import BUILD_SPLITS, build_tables_c2

_M5 = "data/ohlc/yf_eurusd_m5_60d_20261222.csv"
_H1 = "data/ohlc/yf_eurusd_h1_730d_20261222.csv"
STATE = "research_state/c2"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="research2_build", description="第 2 周の因子表を作ります")
    p.add_argument("--profile", required=True, choices=tuple(PROFILES))
    p.add_argument("--split", required=True, choices=BUILD_SPLITS)
    p.add_argument("--repo-root", default=str(ROOT))
    p.add_argument("--state", default=None)
    p.add_argument("--m5", default=None)
    p.add_argument("--h1", default=None)
    p.add_argument("--owner", default=None)
    return p


def _fail(text: str) -> int:
    print(text)
    return 2


def _dirty(repo: Path) -> str | None:
    """事前登録と src にコミットしていない変更があれば、その一覧。調べられない時も理由を返す。"""
    try:
        p = subprocess.run(["git", "status", "--porcelain", "--", PREREG_DIR, "src"], cwd=repo,
                           capture_output=True, text=True)
    except OSError as e:
        return str(e)
    if p.returncode != 0:
        return p.stderr.strip() or "git status に失敗しました"
    return p.stdout.strip() or None


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    repo = Path(args.repo_root)
    profile = PROFILES[args.profile]
    state = (Path(args.state) if args.state else repo / STATE) / args.profile.lower()
    if args.split == "VALIDATION":
        path = state / "discovery" / "candidates.json"
        if not path.exists() or not json.loads(path.read_text(encoding="utf-8"))["candidates"]:
            return _fail("候補がないので検証期間は開けません")
    dirty = _dirty(repo)
    if dirty:
        return _fail("事前登録か src にコミットしていない変更があります:\n" + dirty)
    prereg = repo / PREREG_DIR
    bad = check_prereg(prereg)
    if bad:
        return _fail("事前登録が生成結果と違います: " + ", ".join(bad))
    m5 = Path(args.m5) if args.m5 else repo / _M5
    h1 = Path(args.h1) if args.h1 else repo / _H1
    needed = [h1] + ([m5] if profile.base_tf == "M5" else [])
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        return _fail("入力ファイルがありません: " + ", ".join(missing))
    print(f"{args.profile} {args.split} の表を作ります（暫定）", flush=True)
    prov = build_tables_c2(profile, args.split, state / args.split.lower(), m5_path=m5,
                           h1_path=h1,
                           owner_dir=Path(args.owner) if args.owner else repo / "owner_inputs",
                           prereg_dir=prereg, repo_root=repo, progress=True)
    print(f"run_id {prov.run_id} git_sha {prov.git_sha} prereg {prov.prereg_hash[:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
