import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review_gate as g


def w(p, cols, rows):
    with open(p, "w", encoding="utf-8", newline="") as f:
        c = csv.writer(f); c.writerow(cols); c.writerows(rows)


def test_review_gate(tmp_path):
    assert g.check(tmp_path, None) == []
    w(tmp_path / "TRADES_r1.csv", ["name"], [["a"], ["b"]])
    assert g.check(tmp_path, None)                      # cannot pretend to be the first round
    assert g.check(tmp_path, "r1")                      # no review file
    w(tmp_path / "REVIEW_r1.csv", ["name", *g.COLS], [["a", *["x"] * 9]])
    assert any("b" in s for s in g.check(tmp_path, "r1"))
    w(tmp_path / "REVIEW_r1.csv", ["name", *g.COLS], [["a", *["x"] * 9], ["b", *["x"] * 8, ""]])
    assert g.check(tmp_path, "r1") == ["b: pre_match が空"]
    with pytest.raises(SystemExit):
        g.require(tmp_path, "r1")
    w(tmp_path / "REVIEW_r1.csv", ["name", *g.COLS], [["a", *["x"] * 9], ["b", *["x"] * 9]])
    assert g.check(tmp_path, "r1") == []
