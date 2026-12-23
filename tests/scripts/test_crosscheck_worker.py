"""scripts/crosscheck_legacy.py の子の側と、通しの実行 (CYCLE2_PLAN 5.4)。"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "crosscheck_legacy.py"
LEGACY = Path("/home/user/youiti0925/test")


def _imported(node: ast.AST) -> list[str]:
    names: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Import):
            names += [a.name for a in sub.names]
        elif isinstance(sub, ast.ImportFrom):
            names.append(sub.module or "")
    return names


def test_end_to_end_small(tmp_path):
    if not (LEGACY / "src" / "fx" / "backtest_engine.py").is_file():
        pytest.skip("旧アプリのクローンがありません")
    out = tmp_path / "cross.md"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--legacy-root", str(LEGACY), "--max-bars", "800",
         "--out", str(out)], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout + done.stderr
    text = out.read_text(encoding="utf-8")
    listed = text.split("## 違いの一覧")[1].split("## (A)")[0]
    assert re.findall(r"^(\d+)\. ", listed, re.M) == [str(i) for i in range(1, 11)]
    assert "## (A) シグナル" in text and "## (B) 取引" in text and "| SAME |" in text
    assert "暫定" in text
    # 一致率は読むだけで、値は決めつけない
    assert re.search(r"シグナルの一致率: \d+\.\d+%", text)


def test_worker_no_fx_monitor():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    worker = next(n for n in tree.body
                  if isinstance(n, ast.FunctionDef) and n.name == "run_worker")
    module_level = ast.Module(
        body=[n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))],
        type_ignores=[])
    for node in (worker, module_level):
        assert not [m for m in _imported(node) if m.split(".")[0] == "fx_monitor"]
    assert "fx.backtest_engine" in _imported(worker)
