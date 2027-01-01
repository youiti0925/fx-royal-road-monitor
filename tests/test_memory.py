"""忘れない仕組み(所有者 M725)。"""
import csv
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("memory", ROOT / "scripts/memory.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def make(tmp, state="後で", when="見て数える", now="45項目を直す", check=True, handoff="短い"):
    def put(name, text):
        p = tmp / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    put(m.OWNER, "===== M725 | typed =====\n後で利確の事を考えて\n")
    put(m.STAGE, now)
    put(m.HANDOFF, handoff)
    put("plan.md", "x")
    put(m.PROMISES, f"id,state,when,what,msgs,quote,place\nP01,{state},{when},利確,M725,後で利確の事を考えて,plan.md\n")
    put(m.CHECK, "msg,kind,promise,before,note\n" + ("M725,後で,P01,なし,計画を書く\n" if check else ""))
    return tmp


def test_real_files_are_clean():
    assert m.file_problems() == []


def test_clean_case(tmp_path):
    assert m.file_problems(make(tmp_path)) == []


def test_unfiled_message_stops(tmp_path):
    assert any("扱いを書いていない" in x for x in m.file_problems(make(tmp_path, check=False)))


def test_later_without_a_time_stops(tmp_path):
    assert any("いつやるか" in x for x in m.file_problems(make(tmp_path, when="そのうち")))


def test_later_comes_back_when_its_stage_starts(tmp_path):
    assert any("時が来た" in x for x in m.file_problems(make(tmp_path, now="見て数える")))


def test_made_up_quote_stops(tmp_path):
    make(tmp_path)
    p = tmp_path / m.PROMISES
    p.write_text(p.read_text(encoding="utf-8").replace("後で利確の事を考えて", "そんな事は言っていない"), encoding="utf-8")
    assert any("原文と合わない" in x for x in m.file_problems(tmp_path))


def test_fat_handoff_stops(tmp_path):
    assert any("書き直す" in x for x in m.file_problems(make(tmp_path, handoff="あ" * (m.HANDOFF_MAX + 1))))


def test_owner_words_are_kept_until_recorded(tmp_path):
    make(tmp_path)
    m.hook({"prompt": "新しい話をした"}, tmp_path)
    assert m.unrecorded(tmp_path) == ["新しい話をした"]
    with (tmp_path / m.OWNER).open("a", encoding="utf-8") as f:
        f.write("\n===== M726 | typed =====\n新しい話をした\n")
    assert m.unrecorded(tmp_path) == []


def test_notices_are_not_owner_words(tmp_path):
    make(tmp_path)
    for t in ("[SYSTEM NOTIFICATION - NOT USER INPUT]\nx", "<task-notification>x", "Another Claude session sent a message:\nx", "Tool loaded."):
        assert m.hook({"prompt": t}, tmp_path) is None
    assert m.unrecorded(tmp_path) == []


def test_finds_what_was_forgotten_before():
    """本当に忘れた 3 つの話。その時点までの言葉だけから、前に言った物が上に出る。"""
    msgs = m.messages()
    for now, want in ((722, {468, 332}), (721, {544, 343, 347}), (698, {675, 677})):
        past = {n: t for n, t in msgs.items() if n < now}
        assert want <= set(m.related(msgs[now], past)), now


def test_hooks_are_registered_and_run():
    s = (ROOT / ".claude/settings.json").read_text(encoding="utf-8")
    json.loads(s)
    assert "memory.py\\\" stop" in s or "memory.py stop" in s
    r = subprocess.run([ROOT / ".claude/hooks/every_turn.sh"], input=json.dumps({"prompt": "<task-notification>x"}),
                       capture_output=True, text=True)
    assert r.returncode == 0 and len(r.stdout) < 400


def test_later_rows_all_have_a_stage():
    for r in csv.DictReader((ROOT / m.PROMISES).open(encoding="utf-8", newline="")):
        assert r["state"] != "後で" or r["when"] in m.STAGES


def add(tmp, before):
    with (tmp / m.OWNER).open("a", encoding="utf-8") as f:
        f.write("\n===== M726 | typed =====\nまた利確の話\n")
    with (tmp / m.CHECK).open("a", encoding="utf-8") as f:
        f.write(f"M726,感想,,{before},答えた\n")
    return m.file_problems(tmp)


def test_must_write_which_old_words_were_read(tmp_path):
    for i, (b, ok) in enumerate((("", False), ("M999", False), ("M726", False), ("M725", True), ("なし", True))):
        d = tmp_path / str(i)
        d.mkdir()
        assert (add(make(d), b) == []) is ok, b


def test_rule_missing_from_build_cannot_hide(tmp_path):
    make(tmp_path)
    (tmp_path / m.RULES).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / m.RULES).write_text("1. 損切りは近く\n", encoding="utf-8")
    assert any("決まり 1" in x for x in m.file_problems(tmp_path))
    st = tmp_path / m.RULE_STATUS
    for row, ok in (("1,無い,,まだ", False), ("1,無い,P01,まだ", True), ("1,入っている,,nofile.py", False), ("1,入っている,,plan.md", True)):
        st.write_text("rule,state,promise,proof\n" + row + "\n", encoding="utf-8")
        assert (m.file_problems(tmp_path) == []) is ok, row


def test_stops_until_fixed_but_not_forever(tmp_path):
    make(tmp_path, check=False)
    assert m.stop({}, tmp_path) == 2
    got = [m.stop({"stop_hook_active": True}, tmp_path) for _ in range(4)]
    assert got == [2, 2, 0, 0]


def test_almost_every_message_finds_something():
    msgs = m.messages()
    late = [n for n in msgs if n >= 176 and n % 5 == 0]      # 抜き取り。全部だと 20 秒以上
    none = [n for n in late if not m.related(msgs[n], {k: v for k, v in msgs.items() if k < n})]
    assert len(none) < 0.05 * len(late)


def test_every_experiment_can_be_pulled_out():
    """結果の一覧に足したら、引き出す一覧も作り直してある(所有者 M727)。"""
    spec2 = importlib.util.spec_from_file_location("exp", ROOT / "scripts/exp.py")
    e = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(e)
    with e.OUT.open(encoding="utf-8", newline="") as f:
        assert [r["title"] for r in csv.DictReader(f)] == [t[:110] for _, t, _ in e.blocks()]
