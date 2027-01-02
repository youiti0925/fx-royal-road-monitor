"""決まりを替える時、前に試してやめた案かどうかを先に見る(F791)。"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("past_item", ROOT / "scripts/past_item.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


def test_real_decisions_say_what_was_tried_before():
    assert P.undecided((ROOT / P.DECISIONS).read_text(encoding="utf-8")) == []


def test_missing_record_is_caught():
    row = "83,幅,K40,替える,{},0,BD,t,済"
    assert P.undecided(row.format("資料 K40")) == ["83"]
    assert P.undecided(row.format("資料 K40。前の記録:304")) == []
    assert P.undecided(row.format("資料 K40。前の記録:なし")) == []
    assert P.undecided("75,幅,K40,替える,資料,0,BD,t,済") == []          # 前の番号には求めない


def test_finds_the_idea_that_was_dropped():
    """今回見落とした 2 つが、この道具で本当に出てくるか"""
    assert any("304" in x and "途中の足" in x for x in P.find("K40", ["近さ"], width=400))
    assert any("314" in x or "平ら" in x for x in P.find("K38", ["平ら"]))


def test_item_number_is_not_mixed(tmp_path):
    (tmp_path / "docs/research").mkdir(parents=True)
    (tmp_path / "docs/research/FIX_HISTORY.md").write_text("## 1. a\n- K4 の幅\n- K40 の幅\n", encoding="utf-8")
    assert len(P.find("K4", ["幅"], root=tmp_path)) == 1
