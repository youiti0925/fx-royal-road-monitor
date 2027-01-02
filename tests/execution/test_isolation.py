"""execution/ が隔離されていることの検査 (CYCLE2_PLAN 4.11)。"""

import ast
import hashlib
import re
import subprocess
import sys

from fx_monitor.live.safety_guard import FORBIDDEN_SUBSTRINGS
from tests.helpers.c2 import _ROOT

SRC = _ROOT / "src"
EXEC = SRC / "fx_monitor/execution"
WORKFLOW = _ROOT / ".github/workflows/safety_lint.yml"
# git show 786f3e0 の時点の 4 つのパターンをつないだ値
PATTERNS_SHA = "135cf497b969d72ea2402c886d56f04b2de1a4742ff8c6755b98a8394fec1368"
LIVE_RX = (r"environment\s*=\s*[\"']live[\"']|fxtrade|LIVE_TRADING|"
           r"[\"']live[\"']\s*:\s*[\"']https?")
NET_RX = (r"^\s*(import|from)\s+(requests|urllib|http|socket|httpx|aiohttp|websocket|smtplib|"
          r"subprocess)\b")


def _imports(path, root):
    """import しているモジュール名 (相対は絶対に直す)。"""
    parts = list(path.relative_to(root).with_suffix("").parts)
    out = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                head = parts[:len(parts) - node.level]
                base = ".".join(head + ([base] if base else []))
            out += [base] + [f"{base}.{a.name}" for a in node.names]
    return out


def test_nothing_outside_imports_execution():
    files = [(p, SRC) for p in SRC.rglob("*.py") if EXEC not in p.parents]
    files += [(p, _ROOT) for p in (_ROOT / "scripts").rglob("*.py")]
    assert files
    hits = [str(p) for p, root in files
            if any(m.startswith("fx_monitor.execution") for m in _imports(p, root))]
    assert hits == []


def test_single_execution_dir():
    assert [p for p in SRC.rglob("execution") if p.is_dir()] == [EXEC]


def test_no_network_or_live_strings():
    for path in EXEC.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(LIVE_RX, text), path
        assert not re.search(NET_RX, text, re.M), path
        assert not re.search(r"\b(time\.time|datetime\.now|os\.environ|getenv)\b", text), path


def test_no_forbidden_module_names():
    for folder in (EXEC, _ROOT / "tests/execution"):
        for path in folder.rglob("*.py"):
            assert not any(w in path.name.lower() for w in FORBIDDEN_SUBSTRINGS), path


def _python(code):
    return subprocess.run([sys.executable, "-c", code], cwd=_ROOT, capture_output=True,
                          text=True)


def test_guard_passes_with_execution_loaded():
    out = _python("import fx_monitor.execution.cli, fx_monitor.live; "
                  "fx_monitor.live.assert_safe_environment()")
    assert out.returncode == 0, out.stderr


def test_research_never_loads_execution():
    out = _python(
        "import sys\n"
        "import fx_monitor.tools.research2_build, fx_monitor.tools.research2_report\n"
        "import fx_monitor.tools.research_build\n"
        "assert not [m for m in sys.modules if m.startswith('fx_monitor.execution')]\n")
    assert out.returncode == 0, out.stderr


def _workflow():
    return WORKFLOW.read_text(encoding="utf-8")


def test_workflow_patterns_unchanged():
    text = re.sub(r"\\\n\s*", " ", _workflow())
    patterns = re.findall(r'grep -rn -E "((?:[^"\\]|\\.)*)"', text)
    assert len(patterns) == 4
    assert hashlib.sha256("".join(patterns).encode()).hexdigest() == PATTERNS_SHA
    first = next(line for line in text.splitlines() if 'grep -rn -E "' in line)
    assert first.count("--exclude-dir=execution") == 1


def test_workflow_has_three_new_steps():
    text = _workflow()
    for name in ("Isolation - nothing outside execution/ imports it",
                 "Isolation - only one execution directory",
                 "Forbid real-money / network paths inside execution/"):
        assert f"- name: {name}" in text


def test_safety_guard_untouched():
    out = subprocess.run(
        ["git", "diff", "786f3e0", "--", "src/fx_monitor/live/safety_guard.py",
         "tests/test_safety_lint_c1.py"], cwd=_ROOT, capture_output=True, text=True, check=True)
    assert out.stdout == ""
