"""決まりの数字は、全部この調査の ASSUMPTIONS.csv の value の文から読む。コードに直接書かない。"""
import csv
import json
import os
import re
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "ASSUMPTIONS.csv"
with open(PATH, encoding="utf-8-sig") as f:
    ROWS = {r["item"].split()[0]: r["value"] for r in csv.DictReader(f)}
# 数を比べるためだけの差し替え(json {id: 文字列})。成績の報告では使えない(report.py)
_override = json.loads(os.environ.get("BW_OVERRIDE") or "{}")
assert set(_override) <= set(ROWS), set(_override) - set(ROWS)
ROWS.update(_override)


def on(item):
    assert ROWS[item] in ("on", "off"), (item, ROWS[item])
    return ROWS[item] == "on"


def nums(item, pattern):
    """value の文から pattern の組を全部取り出す。読めなければ止まる。"""
    found = re.search(pattern, ROWS[item])
    if not found:
        raise ValueError(f"{item}: 値が読めない: {ROWS[item]}")
    return tuple(float(x.replace(",", "")) for x in found.groups())


def num(item, pattern=r"([\d.]+)"):
    return nums(item, pattern)[0]


def whole(item, pattern=r"(\d+)"):
    return int(num(item, pattern))


def pct(item, pattern):
    return tuple(round(x / 100, 6) for x in nums(item, pattern))


def entry_tf(item):
    return f"M{int(nums(item, r'入る足=(\d+)分足')[0])}"


def dates(item):
    first, last = re.findall(r"\d{4}-\d\d-\d\d", ROWS[item])
    return first, last
