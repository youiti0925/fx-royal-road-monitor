import pytest

from fx_monitor.execution.cli import main
from tests.helpers.c2 import _ROOT

_RANGE = ["--from", "2025-01-06", "--to", "2025-02-03"]


@pytest.fixture(autouse=True)
def _repo_root(monkeypatch):
    monkeypatch.chdir(_ROOT)


def _replay(*extra, rule="PR_LEVEL_RETEST_H1", span=None):
    return main(["replay", "--rule", rule, *(span or _RANGE), *extra])


def test_default_is_dry_run(tmp_path, capsys):
    path = tmp_path / "l.jsonl"
    assert _replay("--ledger", str(path), rule="PR_LEGACY_VOTE_H1") == 0
    assert not path.exists()
    out = capsys.readouterr().out
    for word in ("模擬", "本物のお金の発注経路はこのソフトにありません", "暫定", "損益分岐", "円",
                 "仮定", "成績の裏づけは無い"):
        assert word in out


def test_no_dry_run_writes_ledger(tmp_path, capsys):
    path = tmp_path / "l.jsonl"
    assert _replay("--no-dry-run", "--ledger", str(path)) == 0
    assert path.exists()
    assert main(["verify", "--ledger", str(path)]) == 0
    before = path.read_bytes()
    assert _replay("--no-dry-run", "--ledger", str(path)) == 2  # 空でない台帳には重ねない
    assert path.read_bytes() == before


@pytest.mark.parametrize("span", [("2026-08-01", "2026-09-01")])
def test_lockbox_range_refused(tmp_path, capsys, span):
    path = tmp_path / "l.jsonl"
    code = _replay("--no-dry-run", "--ledger", str(path), span=["--from", span[0], "--to", span[1]])
    assert code == 2 and not path.exists()
    assert "閉じています" in capsys.readouterr().err


def test_validation_range_refused_for_builtin(tmp_path, capsys):
    path = tmp_path / "l.jsonl"
    code = _replay("--no-dry-run", "--ledger", str(path),
                   span=["--from", "2026-02-01", "--to", "2026-03-01"])
    assert code == 2 and not path.exists()


def test_risk_pct_over_1_refused(capsys):
    assert _replay("--risk-pct", "1.5") == 2


def test_mode_live_not_a_choice(capsys):
    with pytest.raises(SystemExit) as exc:
        _replay("--mode", "live")
    assert exc.value.code == 2


def test_verify_detects_tamper(tmp_path, capsys):
    path = tmp_path / "l.jsonl"
    assert _replay("--no-dry-run", "--ledger", str(path)) == 0
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('"mode":"paper"', '"mode":"papex"'), encoding="utf-8",
                    newline="")
    assert main(["verify", "--ledger", str(path)]) == 4
    assert main(["verify", "--ledger", str(tmp_path / "none")]) == 2


def test_rules_lists_builtins(capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    for name in ("PR_LEGACY_VOTE_H1", "PR_LEVEL_RETEST_H1", "PR_LINE_TOUCH_HTF_H1"):
        assert name in out


def test_bad_rule_and_args(capsys):
    assert _replay(rule="NOPE") == 2
    assert _replay("--no-dry-run") == 2
    assert _replay("--notify", "file:x.txt") == 2
