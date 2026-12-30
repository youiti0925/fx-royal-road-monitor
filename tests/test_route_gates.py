"""The two owner-quoted openings added 2026-12-30 must not open without the owner's real words."""
import sys, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import conditions_gate, looked_gate

ROOT = Path(__file__).resolve().parents[1]


def _route(tmp_path, quote, msg="M507"):
    (tmp_path / "ITEMS.csv").write_text("id,x\n" + "".join(f"S{i:02d},a\n" for i in range(1, 7)), encoding="utf-8")
    (tmp_path / "CONDITIONS_USED.csv").write_text(
        "id,in_reading,note,requirement\n" + "".join(f"S{i:02d},in,,a\n" for i in range(1, 7)), encoding="utf-8")
    (tmp_path / "OWNER_ROUTE.csv").write_text(f"items_file,message,quote\nITEMS.csv,{msg},{quote}\n", encoding="utf-8")


def test_route_items_need_real_owner_words(tmp_path):
    _route(tmp_path, "AI が書いた許可の文です")
    bad, _ = conditions_gate.check(tmp_path)
    assert bad
    _route(tmp_path, "現状は分けた方が効果が見やすいからね")
    bad, banner = conditions_gate.check(tmp_path)
    assert not bad and "別ルート" in banner


def test_without_route_file_core_items_apply(tmp_path):
    _route(tmp_path, "現状は分けた方が効果が見やすいからね")
    (tmp_path / "OWNER_ROUTE.csv").unlink()
    bad, _ = conditions_gate.check(tmp_path)
    assert any("K0" in b for b in bad)


def test_no_trades_counted_only_with_owner_words(tmp_path):
    pic = ROOT / "docs/research/scalp_bb1m/L01.png"
    h = hashlib.sha256(pic.read_bytes()).hexdigest()
    (tmp_path / "LOOKED.csv").write_text(
        "name,picture,sha256,enter,reason\nT1,docs/research/scalp_bb1m/L01.png," + h
        + ",no,利確の線まで 0.1 pips しかなく入る余地がないと見えた\n", encoding="utf-8")
    assert looked_gate.check(tmp_path, ["T1"])[0]
    (tmp_path / "OWNER_COUNT_NO.csv").write_text("message,quote\nM497,AI が書いた文です\n", encoding="utf-8")
    assert looked_gate.check(tmp_path, ["T1"])[0]
    (tmp_path / "OWNER_COUNT_NO.csv").write_text("message,quote\nM497,良いよ全部出せばいいよ\n", encoding="utf-8")
    bad, banner = looked_gate.check(tmp_path, ["T1"])
    assert not bad and "入らない」1 枚" in banner
