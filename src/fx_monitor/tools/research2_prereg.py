"""第 2 周の事前登録を書く・照合する (CYCLE2_PLAN 1.9)。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from fx_monitor.research.c2.prereg_c2 import (
    PREREG_DIR,
    ROOT,
    check_prereg,
    prereg_files,
    prereg_hash,
)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="research2_prereg", description="第 2 周の事前登録")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="ファイルを書く")
    mode.add_argument("--check", action="store_true", help="生成結果と一致するか調べる")
    p.add_argument("--dir", default=str(ROOT / PREREG_DIR))
    return p


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    directory = Path(args.dir)
    if args.write:
        directory.mkdir(parents=True, exist_ok=True)
        for name, text in prereg_files().items():
            (directory / name).write_bytes(text.encode("utf-8"))
        print(f"書きました: {directory} (hash {prereg_hash(directory)[:12]})")
        return 0
    bad = check_prereg(directory)
    if bad:
        print("事前登録が生成結果と違います: " + ", ".join(bad))
        return 1
    print(f"一致しました (hash {prereg_hash(directory)[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
