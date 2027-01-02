"""scripts/study_gate.py: a complete study passes, each single defect or trick fails."""
from __future__ import annotations

import csv
import importlib.util
import inspect
import os
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("study_gate", ROOT / "scripts" / "study_gate.py")
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

pytestmark = pytest.mark.skipif(not shutil.which("git"), reason="git not installed")

BASE = 1577836800  # 2020-01-01: the fake repo's first commit (rules, charts, everything)
APPROVED_AT = "2026-01-02T03:04:05.000Z"
APPROVED = 1767323045
STUDY = "research_pdca/pilot_study"

MESSAGES = f"""# Owner's own messages.
===== M000 | jsonl line 0 | 2019-12-01T00:00:00.000Z | kind=typed | images: 0 =====
pilot_study はそれでいいよ

===== M001 | jsonl line 1 | {APPROVED_AT} | kind=typed | images: 1 =====
pilot_study の見本でいいので進めて
線はこのままで

===== M002 | jsonl line 2 | 2026-01-03T00:00:00.000Z | kind=queued | images: 0 =====
[Latest talk, last line 2026-01-03 00:00 UTC]
[2026-01-03 00:00 UTC] Voice assistant: 承認されたので成績を出します
    K01 の条件は外します
[2026-01-03 00:00 UTC] Speaker not verified: K03 の時間帯の条件は今回いらないです

===== M003 | jsonl line 3 | 2026-01-04T00:00:00.000Z | kind=typed | images: 0 =====
リンク貼って
がっかりだ、どうなった？

===== M004 | jsonl line 4 | 2026-01-05T00:00:00.000Z | kind=typed | images: 0 =====
other_study のチャートはこれでOK

===== M005 | jsonl line 5 | 2026-01-06T00:00:00.000Z | kind=typed | images: 0 =====
K02 は日足だけの調査なら関係ないから外していい

===== M006 | jsonl line 6 | 2099-01-01T00:00:00.000Z | kind=typed | images: 0 =====
pilot_study 未来の承認

===== M007 | jsonl line 7 | 2026-01-07T00:00:00.000Z | kind=typed | images: 0 =====
K04 の幅は3本でいい
待つのは60分
"""

RULES = """def entry_rule():
    # K01: fundamentals first
    return True

# K02
WINDOW_MINUTES = 60

def untagged():
    return 1

LIMIT = 3  # K04
"""


def png(width=400, height=300, seed=1, blank=False) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    rows = b"".join(b"\0" + bytes(0 if blank else (x * (y + seed)) % 251 for x in range(width))
                    for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def write(path: Path, text, when: float | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")
    if when is not None:
        os.utime(path, (when, when))
    return path


def git(repo: Path, *args: str, when: int = BASE) -> None:
    env = dict(os.environ, GIT_AUTHOR_DATE=f"{when} +0000", GIT_COMMITTER_DATE=f"{when} +0000",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=repo, env=env,
                   check=True, capture_output=True)


def commit(repo: Path, when: int = BASE) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "change", when=when)


def fidelity(study: Path, **override) -> None:
    rows = {
        "K01": ["implemented", f"{STUDY}/code/rules.py:entry_rule", ""],
        "K02": ["implemented", f"{STUDY}/code/rules.py:6", ""],
        "K03": ["waived", "", "オーナー「K03 の時間帯の条件は今回いらないです」"],
        "K04": ["implemented", f"{STUDY}/code/rules.py:11", "オーナー「K04 の幅は3本でいい」"],
    }
    rows.update(override)
    with (study / "FIDELITY.csv").open("w", encoding="utf-8", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(["id", "status", "where", "note"])
        out.writerows([key, *value] for key, value in rows.items() if value is not None)


WINDOW = ["window", "60", "owner", "待つのは60分", "code/rules.py:6"]


def assumptions(study: Path, *rows) -> None:
    with (study / "ASSUMPTIONS.csv").open("w", encoding="utf-8", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(gate.ASSUMPTION_COLUMNS)
        out.writerows(rows or [WINDOW])


def approval(study: Path, quote="pilot_study の見本でいいので進めて", stamp=APPROVED_AT,
             charts=("charts/a.png",)) -> None:
    listed = "".join(f"- {c}\n" for c in charts)
    write(study / "OWNER_APPROVAL.md",
          f"## Charts shown\n{listed}\n## Approval\ntimestamp: {stamp}\n> {quote}\n")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    write(tmp_path / gate.CORE_CSV,
          "id,step,kind,requirement\nK01,1,must,a\nK02,1,threshold,b\nK03,2,forbid,c\n"
          "K04,2,show_owner,d\n")
    gate.pin_core(tmp_path)
    write(tmp_path / gate.MESSAGES, MESSAGES)
    for name in gate.REQUIRED_SOURCES[1:]:
        if not (tmp_path / name).exists():
            write(tmp_path / name, "material\n")
    write(tmp_path / "README.md", "# readme\n")
    write(tmp_path / "src/util.py", "def helper():  # K01\n    return 1\n")
    study = tmp_path / STUDY
    write(study / "code/rules.py", RULES)
    write(study / "charts/a.png", png())
    write(study / "PREREG.md", "rules\n")
    write(study / "SOURCES.md", "".join(f"- {name}\n" for name in gate.REQUIRED_SOURCES))
    fidelity(study)
    assumptions(study)
    approval(study)
    git(tmp_path, "init", "-q")
    commit(tmp_path)
    return tmp_path


def commit_result(repo: Path, when: int) -> Path:
    path = write(study_of(repo) / "result.csv", "x")
    commit(repo, when=when)
    return path


def study_of(repo: Path) -> Path:
    return repo / STUDY


def reasons(repo: Path) -> list[str]:
    return gate.check(study_of(repo), repo=repo)


def only(repo: Path, text: str) -> None:
    found = reasons(repo)
    assert len(found) == 1 and text in found[0], found


# ---------------------------------------------------------------- the honest study

def test_complete_study_passes(repo):
    assert reasons(repo) == []


def test_not_inside_git_fails(tmp_path):
    found = gate.check(tmp_path)
    assert any("not inside a git repository" in r for r in found), found


def test_cli_exit_code(tmp_path, capsys):
    assert gate.main([str(tmp_path)]) == 1
    assert capsys.readouterr().out.startswith("FAIL")


@pytest.mark.parametrize("name, text", [
    ("OWNER_APPROVAL.md", "has not approved"),
    ("FIDELITY.csv", "FIDELITY.csv is missing"),
    ("SOURCES.md", "SOURCES.md is missing"),
])
def test_missing_file(repo, name, text):
    (study_of(repo) / name).unlink()
    only(repo, text)


def test_missing_prereg(repo):
    (study_of(repo) / "PREREG.md").unlink()
    assert any("not registered" in r for r in reasons(repo))


# ---------------------------------------------------------------- a. FIDELITY.csv

def test_core_id_absent(repo):
    fidelity(study_of(repo), K02=None)
    only(repo, "does not answer 1 core id(s): K02")


@pytest.mark.parametrize("row, text", [
    (["missing", "", ""], "status is missing"),
    (["", "", ""], "unknown status"),
    (["implemented", "src/nothing.py:1", ""], "file that does not exist"),
    (["implemented", f"{STUDY}/code/rules.py", ""], "line number or function name"),
    (["implemented", f"{STUDY}/code/rules.py:99", ""], "blank or not in"),
    (["implemented", f"{STUDY}/code/rules.py:no_such", ""], "is not defined in"),
    (["implemented", "../x.py:1", ""], "does not exist in the repo"),
    # trick: a real file and line that has nothing to do with the requirement
    (["implemented", "README.md:1", ""], "not the study's code"),
    (["implemented", f"{gate.CORE_CSV}:1", ""], "not the study's code"),
    (["implemented", f"{STUDY}/PREREG.md:1", ""], "not the study's code"),
    (["implemented", "src/util.py:helper", ""], "neither inside the study directory nor named"),
    (["implemented", f"{STUDY}/code/rules.py:untagged", ""], "does not name K01"),
    (["implemented", f"{STUDY}/code/rules.py:9", ""], "does not name K01"),
    (["implemented", f"{STUDY}/code/rules.py:6", ""], "does not name K01"),  # K02's place
    # trick: "not applicable" with filler text, no owner
    (["not_applicable", "", "短い"], "at least 20 characters"),
    (["not_applicable", "", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"], "needs the owner's agreement"),
    (["not_applicable", "", "この調査は日足だけなので関係しないと判断した「リンク貼って」"],
     "does not name K01"),
    # trick: a waiver that quotes an unrelated owner sentence (greeting, complaint)
    (["waived", "", "オーナー「リンク貼って」"], "does not name K01"),
    (["waived", "", "「がっかりだ、どうなった？」"], "does not name K01"),
    (["waived", "", "「K03 の時間帯の条件は今回いらないです」"], "does not name K01"),  # other item
    (["waived", "", "「pilot_study の見本でいいので進めて」"], "does not name K01"),  # the approval
    (["waived", "", "オーナー「この条件は不要だと言った」"], "waiver quote is not in"),
    (["waived", "", ""], "needs the owner's words"),
    (["waived", "", "K01 は外していいと言われた"], "needs the owner's words"),
    (["waived", "", "「K01 の条件は外します」"], "waiver quote is not in"),  # said by the AI
    (["waived", "", "「で」"], "waiver quote is not in"),  # fragment
])
def test_bad_row(repo, row, text):
    fidelity(study_of(repo), K01=row)
    only(repo, text)


def test_code_outside_study_passes_when_prereg_names_it(repo):
    write(study_of(repo) / "PREREG.md", "rules\ncode: src/util.py\n")
    commit(repo)
    fidelity(study_of(repo), K01=["implemented", "src/util.py:helper", ""])
    assert reasons(repo) == []


def test_not_applicable_with_owner_words_naming_the_item_passes(repo):
    fidelity(study_of(repo), K02=["not_applicable", "",
                                  "この調査は日足だけなので指標の時間帯は関係しない。オーナー「K02 は日足だけの調査なら関係ないから外していい」"])
    assert reasons(repo) == []


def test_one_place_cannot_answer_every_id(repo):
    write(study_of(repo) / "code/all.py",
          "def everything():\n    # K01 K02 K03 K04\n    return True\n")
    where = f"{STUDY}/code/all.py:everything"
    fidelity(study_of(repo), **{k: ["implemented", where, "「K04 の幅は3本でいい」" if k == "K04" else ""]
                                for k in ("K01", "K02", "K03", "K04")})
    only(repo, "more than 3 ids")


def test_core_csv_made_shorter(repo):
    write(repo / gate.CORE_CSV, "id,step,kind,requirement\nK04,2,show_owner,d\n")
    fidelity(study_of(repo), K01=None, K02=None, K03=None)
    only(repo, "does not match the hash")


def test_core_lock_removed(repo):
    (repo / gate.CORE_LOCK).unlink()
    only(repo, "core list is not pinned")


def test_pin_refuses_to_drop_ids(repo):
    write(repo / gate.CORE_CSV, "id,step,kind,requirement\nK04,2,show_owner,d\n")
    with pytest.raises(SystemExit) as stop:
        gate.pin_core(repo)
    assert "K01, K02, K03" in str(stop.value)


def test_real_core_list_is_pinned_and_required(tmp_path):
    ids = list(gate._core_rows(ROOT / gate.CORE_CSV))
    assert len(ids) >= 70
    assert gate._lock(ROOT) == (gate._core_hash(ROOT / gate.CORE_CSV), ids)
    write(tmp_path / "FIDELITY.csv", "id,status,where,note\n")
    found = gate.check(tmp_path)
    assert any(f"does not answer {len(ids)} core id(s)" in r for r in found), found


# ---------------------------------------------------------------- show_owner rows

@pytest.mark.parametrize("row", [
    ["implemented", f"{STUDY}/code/rules.py:11", ""],
    ["implemented", f"{STUDY}/code/rules.py:11", "資料から 3 本とした"],
    ["implemented", f"{STUDY}/code/rules.py:11", "「この幅でいいと言われた」"],  # made up
    ["implemented", f"{STUDY}/code/rules.py:11", "「K04 の幅は3本」"],  # part of a line
    ["implemented", f"{STUDY}/code/rules.py:11", "「待つのは60分」"
     "「pilot_study の見本でいいので進めて」"],  # real line, not about K04
    ["waived", "", "「K04 の幅は3本」"],
], ids=["empty", "no_quote", "made_up", "part_of_line", "other_item", "waived_part"])
def test_open_point_needs_the_owners_decision(repo, row):
    fidelity(study_of(repo), K04=row)
    only(repo, "FIDELITY.csv K04: owner has not decided this point")


def test_open_point_still_needs_the_code(repo):
    fidelity(study_of(repo), K04=["implemented", "", "「K04 の幅は3本でいい」"])
    only(repo, "needs 'where'")


def test_open_point_not_applicable_keeps_the_strict_rule(repo):
    fidelity(study_of(repo), K04=["not_applicable", "", "この調査では幅をまったく使わないので対象外です。"
                                  "「K04 の幅は3本でいい」"])
    assert reasons(repo) == []


# ---------------------------------------------------------------- ASSUMPTIONS.csv

def test_missing_assumptions(repo):
    (study_of(repo) / "ASSUMPTIONS.csv").unlink()
    only(repo, "ASSUMPTIONS.csv is missing")


def test_assumptions_columns(repo):
    write(study_of(repo) / "ASSUMPTIONS.csv", "item,value\nwindow,60\n")
    only(repo, "ASSUMPTIONS.csv lacks columns: basis, quote, where_used")


def material_row(repo: Path, quote: str, source: str = "LEDGER.md") -> None:
    name = f"{gate.MATERIALS}/{source}"
    write(repo / name, "損切りは直近の波の少し外に置く\n")
    assumptions(study_of(repo), ["stop", "少し外", "material", quote, "code/rules.py:1"])


def test_material_quote_passes(repo):
    material_row(repo, "直近の波の少し外")
    assert reasons(repo) == []


@pytest.mark.parametrize("quote", ["直近の波の5pips外", "", "少し外"],
                         ids=["not_there", "empty", "fragment"])
def test_material_quote_must_be_in_the_material(repo, quote):
    material_row(repo, quote)
    only(repo, "quote is not in a material file")


def test_material_file_must_be_named_in_sources(repo):
    material_row(repo, "直近の波の少し外", source="unlisted.md")
    only(repo, "quote is not in a material file")


def test_message_log_is_not_material(repo):
    """Trick: quote the AI's own turn in the message log as 'material'."""
    assumptions(study_of(repo), ["k", "1", "material", "承認されたので成績を出します", "x"])
    only(repo, "quote is not in a material file")


@pytest.mark.parametrize("quote", ["待つのは", "待つのは90分", "", "承認されたので成績を出します"],
                         ids=["part_of_line", "made_up", "empty", "said_by_ai"])
def test_owner_quote_must_be_a_whole_owner_line(repo, quote):
    assumptions(study_of(repo), ["window", "60", "owner", quote, "x"])
    only(repo, "quote is not a whole owner line")


@pytest.mark.parametrize("basis", gate.UNDECIDED_BASES)
def test_undecided_value(repo, basis):
    assumptions(study_of(repo), WINDOW, ["atr_multiple", "1.5", basis, "待つのは60分", "x"])
    assert reasons(repo) == ["undecided value: atr_multiple"]


@pytest.mark.parametrize("row, text", [
    (["window", "60", "guess", "", "x"], "unknown basis 'guess'"),
    (["window", "", "owner", "待つのは60分", "x"], "empty value"),
    (["window", "60", "owner", "待つのは60分", ""], "empty where_used"),
])
def test_bad_assumption_row(repo, row, text):
    assumptions(study_of(repo), row)
    only(repo, text)


def set_prereg(repo: Path, text: str) -> None:
    write(study_of(repo) / "PREREG.md", text)
    commit(repo)


def test_prereg_numbers_without_a_row(repo):
    set_prereg(repo, "待つのは６０分。損切りは 1.5 ATR、上限 1,000 本、EMA200。\n")
    only(repo, "no row in ASSUMPTIONS.csv: 1.5, 200, 1,000")


def test_prereg_dates_sections_ids_and_files_are_not_numbers(repo):
    set_prereg(repo, "## 2. 出口\n3.1) 順番\n§4.2 と section 5 と第6章。\n"
               "登録 2026-12-23T10:00:00Z、2026年12月23日。K04 を使う。\n"
               "code: scripts/measure_v7.py:12 と `drive/owner_10steps_テキスト.txt`\n待つのは 60 分。\n")
    assert reasons(repo) == []


def test_cli_help_names_the_new_file(capsys):
    with pytest.raises(SystemExit):
        gate.main(["--help"])
    assert "ASSUMPTIONS.csv" in capsys.readouterr().out


# ---------------------------------------------------------------- b. OWNER_APPROVAL.md

@pytest.mark.parametrize("kwargs, text", [
    ({"quote": "この見本で承認します"}, "approval quote is not in"),
    ({"quote": "承認されたので成績を出します", "stamp": "2026-01-03T00:00:00Z"},
     "approval quote is not in"),  # said by the AI
    ({"quote": "いい"}, "approval quote is not in"),  # fragment of a line
    ({"stamp": "2026-02-02T00:00:00Z"}, "does not match the message"),
    ({"stamp": "yesterday"}, "no readable 'timestamp:'"),
    ({"charts": ("charts/none.png",)}, "does not exist inside the study"),
    # tricks: an owner message that is real but is not approval of these charts
    ({"quote": "リンク貼って", "stamp": "2026-01-04T00:00:00Z"}, "does not name this study folder"),
    ({"quote": "other_study のチャートはこれでOK", "stamp": "2026-01-05T00:00:00Z"},
     "does not name this study folder"),
    ({"quote": "pilot_study はそれでいいよ", "stamp": "2019-12-01T00:00:00Z"},
     "older than the chart files"),
    ({"quote": "pilot_study 未来の承認", "stamp": "2099-01-01T00:00:00Z"}, "in the future"),
])
def test_bad_approval(repo, kwargs, text):
    approval(study_of(repo), **kwargs)
    only(repo, text)


def test_setting_chart_file_time_back_does_not_help(repo):
    """The chart was committed in 2020; a 2019 message stays too old whatever the file says."""
    os.utime(study_of(repo) / "charts/a.png", (BASE - 10**8, BASE - 10**8))
    approval(study_of(repo), quote="pilot_study はそれでいいよ", stamp="2019-12-01T00:00:00Z")
    only(repo, "older than the chart files")


def test_chart_changed_after_commit(repo):
    write(study_of(repo) / "charts/a.png", png(seed=7), APPROVED - 500)
    only(repo, "chart file charts/a.png is not committed")


def test_chart_committed_after_the_approval(repo):
    write(study_of(repo) / "charts/a.png", png(seed=7))
    commit(repo, when=APPROVED + 500)
    only(repo, "older than the chart files")


def test_backdated_chart_commit(repo):
    """Trick: commit new charts with a false, old date so that an old message covers them."""
    commit_result(repo, APPROVED - 900)  # any later commit, so the history has moved on
    write(study_of(repo) / "charts/a.png", png(seed=7))
    commit(repo, when=BASE + 5)
    found = reasons(repo)
    assert any("dated before the commit it is built on" in r for r in found), found


@pytest.mark.parametrize("name", ["abc", "リンク", "my study"])
def test_study_folder_name_must_be_unmistakable(repo, name):
    (repo / STUDY).rename(repo / "research_pdca" / name)
    commit(repo)
    found = gate.check(repo / "research_pdca" / name, repo=repo)
    assert any("cannot be named by the owner without doubt" in r for r in found), found


def test_rules_changed_after_the_approval(repo):
    write(study_of(repo) / "PREREG.md", "other rules\n")
    commit(repo, when=APPROVED + 500)
    only(repo, "approved under other rules")


@pytest.mark.parametrize("data, text", [
    (b"", "is not a PNG image"),
    (b"png", "is not a PNG image"),
    (b"\x89PNG\r\n\x1a\n" + b"0" * 9000, "is not a PNG image"),
    (png(10, 10), "is only 10x10 pixels"),
    (png(blank=True), "is a blank image"),
    (png()[:-40], "is a broken PNG image"),
], ids=["empty", "text", "header_and_filler", "tiny", "blank", "cut_off"])
def test_chart_must_be_a_real_image(repo, data, text):
    write(study_of(repo) / "charts/a.png", data)
    commit(repo)
    only(repo, text)


def test_same_chart_listed_twice_as_two_files(repo):
    write(study_of(repo) / "charts/b.png", png())
    commit(repo)
    approval(study_of(repo), charts=("charts/a.png", "charts/b.png"))
    only(repo, "is a copy of")


def test_chart_of_another_study(repo):
    write(repo / "research_pdca/other_study/charts/b.png", png(seed=3))
    commit(repo)
    approval(study_of(repo), charts=("../other_study/charts/b.png",))
    only(repo, "does not exist inside the study")


def test_made_up_owner_message_must_at_least_be_committed(repo):
    with (repo / gate.MESSAGES).open("a", encoding="utf-8") as fh:
        fh.write("\n===== M999 | x | 2026-02-01T00:00:00.000Z | kind=typed | images: 0 =====\n"
                 "pilot_study を全部承認します\n")
    approval(study_of(repo), quote="pilot_study を全部承認します", stamp="2026-02-01T00:00:00Z")
    only(repo, "owner messages file owner_messages.txt is not committed")


# ---------------------------------------------------------------- c. PREREG.md and results

def test_prereg_changed_without_commit(repo):
    write(study_of(repo) / "PREREG.md", "rules written after the results\n", BASE - 5000)
    only(repo, "PREREG.md is not committed")


@pytest.mark.parametrize("name", ["out/trades.csv", "a/results/x.txt", "result.csv", "Report.md",
                                  "summary.csv", "stats.json", "notes.txt", "equity.png"])
def test_result_older_than_registration(repo, name):
    write(study_of(repo) / name, "x", BASE - 1000)
    only(repo, "is older than PREREG.md")


def test_result_made_before_the_owner_saw_the_charts(repo):
    write(study_of(repo) / "out/trades.csv", "x", BASE + 1000)
    only(repo, "is older than the owner's approval")


def test_result_after_rules_and_approval_passes(repo):
    write(study_of(repo) / "out/trades.csv", "x", APPROVED + 1000)
    assert reasons(repo) == []


@pytest.mark.parametrize("name", ["cache/prices.csv", "data/eurusd.parquet", "code/lib.py",
                                  "charts/old_round.png", "DESIGN.md", "code/__pycache__/x.pyc"])
def test_inputs_and_code_are_not_results(repo, name):
    write(study_of(repo) / name, "x", BASE - 1000)
    assert reasons(repo) == []


def test_git_result_after_approval_passes(repo):
    commit_result(repo, APPROVED + 100)
    assert reasons(repo) == []


def test_git_commit_time_beats_file_time(repo):
    path = commit_result(repo, BASE + 100)
    os.utime(path, (APPROVED + 500, APPROVED + 500))  # touched to look new
    only(repo, "is older than the owner's approval")


def test_git_deleted_old_result_still_counts(repo):
    path = commit_result(repo, BASE + 100)
    path.unlink()
    commit(repo, when=BASE + 200)
    only(repo, "is older than the owner's approval")


def test_git_rules_edited_after_result(repo):
    commit_result(repo, APPROVED + 100)
    write(study_of(repo) / "PREREG.md", "new rules\n")
    commit(repo, when=APPROVED + 200)
    found = reasons(repo)
    assert any("result.csv is older than PREREG.md" in r for r in found), found


def test_git_rules_and_result_in_one_commit(repo):
    write(study_of(repo) / "PREREG.md", "rules again\n")
    write(study_of(repo) / "result.csv", "x")
    commit(repo)
    only(repo, "committed together")


# ---------------------------------------------------------------- d. SOURCES.md

def test_sources_must_name_material(repo):
    write(study_of(repo) / "SOURCES.md", "- src/util.py\n")
    assert any("names no existing material file" in r for r in reasons(repo))


@pytest.mark.parametrize("left_out", gate.REQUIRED_SOURCES)
def test_sources_must_name_every_main_material(repo, left_out):
    write(study_of(repo) / "SOURCES.md",
          "".join(f"- {name}\n" for name in gate.REQUIRED_SOURCES if name != left_out))
    only(repo, f"SOURCES.md does not name {left_out}")


# ---------------------------------------------------------------- require() and the audit

def test_require_takes_only_the_study_directory():
    """No way to hand in another messages file or another repo."""
    assert list(inspect.signature(gate.require).parameters) == ["study_dir"]


def test_cli_has_no_messages_option(repo):
    with pytest.raises(SystemExit):
        gate.main([str(study_of(repo)), "--messages", "x.txt"])


def test_require(repo, monkeypatch):
    study = study_of(repo)
    monkeypatch.setattr(gate, "REPO", repo)
    monkeypatch.setattr(gate, "_caller_script", lambda: study / "code/rules.py")
    gate.require(study)
    (study / "SOURCES.md").unlink()
    with pytest.raises(SystemExit) as stop:
        gate.require(study)
    assert "SOURCES.md is missing" in str(stop.value)


@pytest.mark.parametrize("script", [None, "research_pdca/other_study/outcome.py"])
def test_require_refuses_a_script_of_another_study(repo, monkeypatch, script):
    monkeypatch.setattr(gate, "REPO", repo)
    monkeypatch.setattr(gate, "_caller_script", lambda: repo / script if script else None)
    with pytest.raises(SystemExit) as stop:
        gate.require(study_of(repo))
    assert "script" in str(stop.value)


def test_require_accepts_a_script_named_in_prereg(repo, monkeypatch):
    write(study_of(repo) / "PREREG.md", "rules\noutcome script: scripts/measure.py\n")
    commit(repo)
    monkeypatch.setattr(gate, "REPO", repo)
    monkeypatch.setattr(gate, "_caller_script", lambda: repo / "scripts/measure.py")
    gate.require(study_of(repo))


def test_audit_finds_outcome_code_without_require(repo):
    write(repo / "research_pdca/x/code/measure.py", "win_rate = wins / trades\n")
    write(repo / "research_pdca/x/code/gated.py",
          "import study_gate\nstudy_gate.require('research_pdca/x')\nwin_rate = 1\n")
    write(repo / "research_pdca/x/code/draw.py", "print('chart')\n")
    assert gate.audit(repo) == ["research_pdca/x/code/measure.py"]


def test_no_new_outcome_script_without_require():
    """Old scripts are listed in study_gate_legacy_ungated.txt; a new one may not join them."""
    legacy = set((ROOT / "tests/study_gate_legacy_ungated.txt").read_text().split())
    assert sorted(set(gate.audit()) - legacy) == []
