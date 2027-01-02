import shutil

import pytest

from fx_monitor.research import report as R
from fx_monitor.research.analysis import cell

HEADS = ["## 0. 最初に読む所", "### なぜ暫定なのか", "### データの欠点", "### 勝率だけでは増えない",
         "### 見つかったこと／見つからなかったこと", "### 測れなかったこと"]


@pytest.fixture(scope="module")
def text(small_state):
    return R.render_report(small_state[0])


def test_report_mandatory_blocks(text):
    lines = text.splitlines()
    pos = [lines.index(h) for h in HEADS]
    assert pos == sorted(pos)
    for n in range(1, 11):
        assert any(x.startswith(f"## {n}. ") for x in lines)


def test_report_never_says_forbidden_words(text):
    for word in R.FORBIDDEN_WORDS:
        assert word not in text


def test_every_section_says_provisional(text):
    lines = text.splitlines()
    heads = [i for i, x in enumerate(lines) if x.startswith("## ")]
    assert len(heads) == 11
    assert all(lines[i + 1] == R.PROVISIONAL_LINE for i in heads)


def test_win_rate_never_alone(text):
    lines = text.splitlines()
    headers = [lines[i - 1] for i, x in enumerate(lines) if x.startswith("|---")]
    with_rate = [h for h in headers if "勝率" in h]
    assert with_rate
    for h in with_rate:
        assert "損益分岐" in h and "件数" in h and "期待値" in h


def test_yen_example():
    s = R.yen_example(0.05, -0.02, 0.12)
    for part in ("+2,500 円", "−1,000 円", "+6,000 円"):
        assert part in s
    assert "件数不足" in R.yen_example(None, None, None)


def test_insufficient_shown_as_text():
    rows = [{"r": 1.0, "pips": 10.0, "t_close_k": i, "week_id": 0, "day_id": i} for i in range(29)]
    cells = R._stat(cell(rows, 8.0))
    assert cells == ["29", "件数不足", "件数不足", "件数不足"]


def test_report_deterministic(small_state, text):
    assert R.render_report(small_state[0]) == text


def test_validation_section_states_not_run(text):
    body = text.split("## 9. ")[1].split("## 10. ")[0]
    assert "未実施" in body


def test_report_with_validation_and_repeat_warning(small_state, tmp_path):
    state = tmp_path / "state"
    shutil.copytree(small_state[0], state)
    (state / "validation_log.jsonl").write_text(
        '{"run": 1, "reason": "初回"}\n{"run": 2, "reason": "テスト"}\n', encoding="utf-8")
    body = R.render_report(state).split("## 9. ")[1]
    assert "警告" in body and "2 回" in body and "テスト" in body
