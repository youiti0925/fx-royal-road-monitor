"""表の 1 行目に注意書き(# の行)があっても、門は表を読んで、理由を言って止まる(2026-12-30)。
# で行を隠しても通らない(隠した項目は「行がない」で止まる)。"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate  # noqa: E402

SRC = ROOT / "research_pdca/v6_three_ways/CONDITIONS_USED.csv"


def _folder(tmp_path, text):
    (tmp_path / "CONDITIONS_USED.csv").write_text(text, encoding="utf-8")
    return tmp_path


def test_comment_line_is_skipped_and_gate_reads_rows(tmp_path):
    text = SRC.read_text(encoding="utf-8")
    assert text.startswith("#")
    bad, _ = conditions_gate.check(_folder(tmp_path, text))
    assert not any("行がない" in b for b in bad)


def test_hiding_a_row_with_hash_still_stops(tmp_path):
    lines = SRC.read_text(encoding="utf-8").split("\n")
    lines = [("#" + l) if l.startswith("K03,") else l for l in lines]
    bad, _ = conditions_gate.check(_folder(tmp_path, "\n".join(lines)))
    assert any(b.startswith("K03: 行がない") for b in bad)


def test_part_item_without_owner_exemption_stops(tmp_path):
    lines = SRC.read_text(encoding="utf-8").split("\n")
    lines = [l.replace("K03,in,", "K03,part,", 1) if l.startswith("K03,in,") else l for l in lines]
    bad, _ = conditions_gate.check(_folder(tmp_path, "\n".join(lines)))
    assert any(b.startswith("K03: part") for b in bad)
