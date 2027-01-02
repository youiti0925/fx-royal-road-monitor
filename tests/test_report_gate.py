import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from report_gate import problems  # noqa: E402

OWNER = "===== M1 | 約束どおりに全部やって =====\n読む所を作り直す\n"


def test_the_actual_bad_sentence_is_caught():
    assert len(problems("約束どおり 131 回全部を調べました。", OWNER, 25)) == 2


def test_header_text_is_not_an_owner_quote():
    assert problems("頼まれたとおり直しました「約束どおりに全部やって」", OWNER, 0)


def test_real_quote_and_old_program_note_pass():
    assert not problems("頼まれたとおり「読む所を作り直す」を進めています。", OWNER, 25)
    assert not problems("131 回は、直す前のプログラムが見つけた場面です。", OWNER, 25)


def test_quoting_the_mistake_passes():
    assert not problems("前の「約束どおり」は間違いでした。", OWNER, 25)


def run(**data):
    return subprocess.run([sys.executable, "-B", str(ROOT / "scripts/report_gate.py")], input=json.dumps(data), text=True, capture_output=True)


def test_hook_blocks_once_and_is_registered(tmp_path):
    bad = "約束どおり全部調べました。"
    assert run(last_assistant_message=bad).returncode == 2
    assert run(last_assistant_message=bad, stop_hook_active=True).returncode == 0
    t = tmp_path / "t.jsonl"
    t.write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": bad}]}}))
    assert run(transcript_path=str(t)).returncode == 2
    hooks = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]
    assert "report_gate.py" in json.dumps(hooks["Stop"])


def test_results_must_say_which_method():
    """所有者 M730。名前の無い結果と、紛らわしい「別ルート」を止める。"""
    from report_gate import name_problems as np
    assert np("最初は +3,990 pips でした。")
    assert np("| 期間 | 結果 |\n|---|---|\n| 前 | 21% +3,990 pips |")
    assert np("【王道】の話です。\n\n確かめは −1,501 pips でした。")
    assert np("別ルートは止めています。")
    assert not np("【ボリンジャー】の結果です。\n\n| 前 | 21% +3,990 pips |")
    assert not np("【線と箱】48 回で 32% +358 pips")
    assert not np("45 項目は止めています。前の「別ルート」という名前をやめます。")


def test_inside_words_and_unread_results_are_stopped(tmp_path):
    """所有者 M731。"""
    import os
    from report_gate import care_problems as cp
    for bad in ("D61 を直しました", "K25 は終わり", "手順 CK が終わった", "dride85 の結果"):
        assert cp(bad, tmp_path), bad
    st = tmp_path / ".claude/state"
    st.mkdir(parents=True)
    (st / "inbox.jsonl").write_text("x")
    res = "【王道】10 回で 3 勝 7 敗"
    assert cp(res, tmp_path)
    (st / "reader_ok").write_text("x")
    os.utime(st / "inbox.jsonl", (1, 1))
    assert not cp(res, tmp_path)
    assert not cp("45 項目は止めています。", tmp_path)
