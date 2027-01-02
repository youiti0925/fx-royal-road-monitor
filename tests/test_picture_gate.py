"""利確が損切りの 2 倍に足りない場面を「入る」と描かせない(所有者 M543・M544)。"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as g  # noqa: E402


def test_target_nearer_than_stop_is_no_entry():
    assert g.headline(1, 143.855, 143.640, 144.000).startswith("見送り")
    assert "入る" not in g.entry_label(1, 143.855, 143.640, 144.000)


def test_edges_and_sell_side():
    assert g.check(1, 140.0, 139.9, 140.2)[0]
    assert not g.check(1, 140.0, 139.9, 140.19)[0]
    assert g.check(-1, 140.0, 140.1, 139.8)[0]
    with pytest.raises(ValueError):
        g.check(1, 140.0, 140.1, 140.2)


def test_new_picture_scripts_use_the_gate():
    legacy = set((ROOT / "tests/picture_gate_legacy.txt").read_text(encoding="utf-8").split())
    bad = []
    for f in (ROOT / "research_pdca").rglob("*.py"):
        s = f.read_text(encoding="utf-8", errors="ignore")
        if "savefig" in s and "損切り" in s and "picture_gate" not in s:
            if str(f.relative_to(ROOT)) not in legacy:
                bad.append(str(f.relative_to(ROOT)))
    assert not bad, f"picture_gate を使っていない絵のスクリプト: {bad}"


def test_ai_eye_keeps_reason_as_written():
    """M767:理由は LOOKED.csv と 1 字も変えない。行が無ければ「見ていない」。"""
    looked = {"A": ("no", "近い、 下に線"), "B": ("yes", "底が 2 つ")}
    assert g.ai_eye(looked, "A") == ("AI の目:入らない(近い、 下に線)", True)
    assert g.ai_eye(looked, "B") == ("AI の目:入る(底が 2 つ)", False)
    assert g.ai_eye(looked, "C") == ("AI の目:見ていない", False)
