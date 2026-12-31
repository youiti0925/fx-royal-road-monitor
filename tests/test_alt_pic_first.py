"""別ルート(research_pdca/v8_timing116)の「絵が先」(所有者 M657 M663 M664 M667〜M669、LESSONS 28)。
2026-12-31 より後に作る別ルートのスクリプトは、絵だけを作る物(名前が _pics.py で終わる)を除き、pic_first.require( を呼ばないと落ちる。
前からある物は tests/alt_pic_first_legacy.txt に並べてある(この一覧には足さない)。"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; CODE = ROOT / "research_pdca" / "v8_timing116" / "code"
LEGACY = set((ROOT / "tests" / "alt_pic_first_legacy.txt").read_text(encoding="utf-8").split())
FROZEN = 50  # 2026-12-31 に並べた数。増やさない

def test_legacy_list_is_frozen():
    assert len(LEGACY) == FROZEN, "alt_pic_first_legacy.txt に足してはいけない"

def test_new_alt_scripts_call_pic_first():
    bad = [p.name for p in sorted(CODE.glob("*.py")) if p.name not in LEGACY and p.name != "pic_first.py" and not p.name.endswith("_pics.py") and "pic_first.require(" not in p.read_text(encoding="utf-8")]
    assert not bad, f"絵を見た記録(pic_first.require)を呼んでいない: {bad}"

def test_gate_stops_without_record():
    import subprocess, sys
    r = subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, r'{CODE}'); import pic_first; pic_first.require('no_such_count_xyz')"], capture_output=True, text=True)
    assert r.returncode != 0 and "止めた" in (r.stderr + r.stdout)
