"""直っていない不具合がある項目を「入っている」と書かせない(所有者 M546、LESSONS 25)。"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDIES = ["research_pdca/v6_three_ways/CONDITIONS_USED.csv"]  # 今動いている調査。新しい調査はここに足す


def test_no_item_is_in_while_its_defect_is_open():
    with open(ROOT / "docs/research/DEFECTS.csv", encoding="utf-8") as f:
        bad = {k for r in csv.DictReader(f) if r["status"] == "open" for k in re.findall(r"K\d\d", r["what"])}
    for p in STUDIES:
        rows = csv.reader(x for x in open(ROOT / p, encoding="utf-8") if not x.startswith("#"))
        wrong = [r[0] for r in rows if r and r[0] in bad and r[1] == "in"]
        assert not wrong, f"{p}: 不具合が残っているのに「入っている」: {wrong}"
