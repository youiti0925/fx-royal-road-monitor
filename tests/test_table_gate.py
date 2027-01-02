"""数える表の門(scripts/table_gate.py)が、前にあった失敗をわざと入れた表で止まるか。"""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("table_gate", ROOT / "scripts/table_gate.py")
G = importlib.util.module_from_spec(_s)
_s.loader.exec_module(G)


def put(p, rows):
    with p.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, list(rows[0])); w.writeheader(); w.writerows(rows)
    return p


def make(tmp, table=None, **change):
    src = put(tmp / "src.csv", [dict(id="A", v="○"), dict(id="B", v="×"), dict(id="C", v="○")])
    row = dict(column="K14", where="", source=str(src), source_column="v", key="id", sha256=G.sha(src), one_answer_reason="")
    put(tmp / G.LIST, [dict(row, **change)])
    return put(tmp / "t.csv", table or [dict(id="A", K14="○"), dict(id="B", K14="×"), dict(id="C", K14="○")])


def test_good_table_passes(tmp_path):
    assert G.check(tmp_path, make(tmp_path))[0] == []


def test_old_value_left_in_the_table_is_caught(tmp_path):
    t = make(tmp_path, [dict(id="A", K14="○"), dict(id="B", K14="○"), dict(id="C", K14="○")])
    assert any("値が違う 1 行(例 B)" in b for b in G.check(tmp_path, t)[0])


def test_source_changed_after_the_join_is_caught(tmp_path):
    t = make(tmp_path); put(tmp_path / "src.csv", [dict(id="A", v="○"), dict(id="B", v="×"), dict(id="C", v="×")])
    assert any("変わっている" in b for b in G.check(tmp_path, t)[0])


def test_column_with_one_answer_needs_a_reason(tmp_path):
    T = [dict(id="A", K14="○"), dict(id="C", K14="○")]
    assert any("全部「○」" in b for b in G.check(tmp_path, make(tmp_path, T))[0])
    assert G.check(tmp_path, make(tmp_path, T, one_answer_reason="場面を選ぶ時に、この条件が○の線だけを取っているため"))[0] == []


def test_column_without_a_source_is_caught(tmp_path):
    t = make(tmp_path, [dict(id="A", K14="○", K15="○"), dict(id="B", K14="×", K15="×"), dict(id="C", K14="○", K15="○")])
    assert any(b.startswith("K15") for b in G.check(tmp_path, t)[0])


def test_empty_value_is_caught(tmp_path):
    t = make(tmp_path, [dict(id="A", K14="○"), dict(id="B", K14=""), dict(id="C", K14="○")])
    assert any("空の値" in b for b in G.check(tmp_path, t)[0])


def test_no_record_stops(tmp_path):
    assert "が無い" in G.check(tmp_path, put(tmp_path / "t.csv", [dict(id="A", K14="○")]))[0][0]
