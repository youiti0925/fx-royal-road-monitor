"""日本語の報告 (CYCLE2_PLAN 3.8・3.9)。"""

from functools import lru_cache

from fx_monitor.research.c2.report_c2 import render_report_c2
from tests.helpers.c2 import built_h1, built_m5


@lru_cache(maxsize=None)
def _text() -> str:
    root = built_h1().parent
    assert built_m5().parent == root
    return render_report_c2(root)


def test_sections_and_honesty():
    text = _text()
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    assert [h.split(".")[0] for h in headings] == [f"## {i}" for i in range(9)]
    for word in ("暫定", "スワップ", "LOCKBOX", "損益分岐", "第 1 周からの変化", "owner 未確認"):
        assert word in text
    for word in ("確認済み", "保証"):
        assert word not in text


def test_provenance_comment_present():
    text = _text()
    assert text.count("<!-- provenance run_id=") == 2
    for profile in ("P_H1", "P_M5"):
        assert text.count(f"profile={profile} split=DISCOVERY") == 1


def test_no_wallclock():
    assert render_report_c2(built_h1().parent) == _text()
