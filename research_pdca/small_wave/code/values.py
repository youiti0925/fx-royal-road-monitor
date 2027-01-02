"""決まりの数字と定義は全部 ../ASSUMPTIONS.csv の value 列から読む。コードに直接書かない。
SW_OVERRIDE(json {id: 文字列})は、数字を変えた時の回数を数える(vary.py)ためだけに使う。"""
import csv
import json
import os
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "ASSUMPTIONS.csv"
_override = json.loads(os.environ.get("SW_OVERRIDE") or "{}")


def _load():
    with open(PATH, encoding="utf-8-sig") as f:
        return {r["item"].split()[0]: r["value"].strip() for r in csv.DictReader(f)}


V = _load()
assert set(_override) <= set(V), set(_override) - set(V)
V.update(_override)


def text(key):
    return V[key]


def num(key):
    return float(V[key])


def whole(key):
    return int(V[key])


def nums(key):
    return tuple(float(x) for x in V[key].split(","))


def words(key):
    return tuple(x for x in V[key].split(",") if x)


def on(key):
    assert V[key] in ("on", "off"), (key, V[key])
    return V[key] == "on"


def assert_no_override():
    """成績の報告では、数字の差し替えを許さない。"""
    assert not os.environ.get("SW_OVERRIDE"), "SW_OVERRIDE を付けたまま報告は出せない"
    assert not os.environ.get("SW_PAIR"), "SW_PAIR(ほかの通貨を数えるだけの切り替え)を付けたまま報告は出せない"
