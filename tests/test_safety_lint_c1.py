"""安全 lint のワークフローと同じ検査を pytest でも行う。禁止語はこのファイルに書かない。"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _workflow_checks() -> list[tuple[str, list[str]]]:
    text = (ROOT / ".github/workflows/safety_lint.yml").read_text(encoding="utf-8")
    text = re.sub(r"\\\n\s*", " ", text)  # 行の継続をつなぐ
    out = []
    for m in re.finditer(r'grep -rn -E "((?:[^"\\]|\\.)*)"([^;\n]*)', text):
        dirs = [tok for tok in m.group(2).split() if tok.startswith("src")]
        out.append((m.group(1), dirs))
    return out


def _new_package_files() -> list[Path]:
    return [
        p
        for pkg in ("market", "structure", "research")
        for p in sorted((ROOT / "src/fx_monitor" / pkg).rglob("*"))
        if p.suffix in (".py", ".json")
    ]


def test_new_packages_have_no_safety_lint_patterns():
    """計画の test_safety_lint_patterns_absent_in_src の代わりではない (DECISIONS C1-30)。

    新しい 3 パッケージだけを、ワークフローの 4 本の正規表現で検査する。
    """
    checks = _workflow_checks()
    assert len(checks) == 4
    files = _new_package_files()
    assert files
    hits = [
        f"{p.relative_to(ROOT)}:{no}"
        for pattern, _dirs in checks
        for p in files
        for no, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(pattern, line)
    ]
    assert hits == []


def test_new_packages_have_no_forbidden_imports():
    rx = re.compile(r"^\s*(import|from)\s+(pandas|scipy|requests|yfinance|urllib|hypothesis)", re.M)
    files = [p for p in _new_package_files() if p.suffix == ".py"]
    assert files
    assert [str(p) for p in files if rx.search(p.read_text(encoding="utf-8"))] == []
