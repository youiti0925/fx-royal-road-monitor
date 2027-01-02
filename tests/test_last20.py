"""最後に 1 回だけ見る 20 場面(FINAL20B.md)が、見た記録・絵の一覧に先に出ていないか(F717 F808)。
最後の確かめを始める時は、FINAL20B.md に「始めた:日付」の行を足す(足すまでは止まる)。"""
import glob
import re
from pathlib import Path

R = Path(__file__).resolve().parents[1]
S = R / "research_pdca/v7_scenes"
PAT = re.compile(r"(?<![A-Za-z0-9])(?:R|X|BL)\d{4}(?!\d)")


def reserved(text):
    line = next(x for x in text.splitlines() if x.startswith("- 20 場面:"))
    return set(PAT.findall(line))


def leaks(ids, files):
    out = []
    for f in files:
        got = ids & set(PAT.findall(Path(f).read_text(encoding="utf-8", errors="ignore")))
        out += [f"{Path(f).name}: {' '.join(sorted(got))}"] if got else []
    return out


def watched():
    f = glob.glob(str(S / "tables/LOOK_*.csv")) + glob.glob(str(S / "tables/DEFECT_LOOK*.csv")) + glob.glob(str(S / "tables/step_fy_list*.csv"))
    f += glob.glob(str(S / "tables/step_bn_owner6.csv")) + [str(R / "docs/research/FIX_HISTORY.md"), str(S / "TWO_RULES_DECISIONS_BY_DESIGNER.csv")]
    return [x for x in f if Path(x).name != "LOOKED.csv"]


def test_reserved_is_twenty():
    assert len(reserved((S / "FINAL20B.md").read_text(encoding="utf-8"))) == 20


def test_reserved_not_seen_before_the_last_check():
    text = (S / "FINAL20B.md").read_text(encoding="utf-8")
    if re.search(r"^- 始めた:\d{4}-\d\d-\d\d", text, re.M):
        return
    bad = leaks(reserved(text), watched())
    assert not bad, "最後に見る 20 場面が先に出ている: " + " / ".join(bad)


def test_a_leak_is_caught(tmp_path):
    p = tmp_path / "LOOK_X.csv"
    p.write_text("picture,item,id\na.png,K09,X3106\nb.png,K09,X31060\n", encoding="utf-8")
    assert leaks({"X3106", "X1188"}, [p]) == ["LOOK_X.csv: X3106"]


def test_the_worker_hint_names_them():
    import sys
    sys.path.insert(0, str(R / "scripts"))
    import mistakes
    assert "X3106" in mistakes.last20("v7_scenes の絵を作る") and mistakes.last20("天気を調べる") == ""


def wrong_reader(src):
    """FINAL20B.md を読む行のうち、三角(BL)を拾わない読み方(F832)。"""
    return [x.strip()[:120] for x in src.splitlines() if "FINAL20B.md" in x and "findall(" in x and "BL" not in x]


def test_every_tool_reads_the_triangles_too():
    bad = [f"{Path(f).name}: {x}" for f in glob.glob(str(S / "code/*.py")) for x in wrong_reader(Path(f).read_text(encoding="utf-8"))]
    assert not bad, "最後の 20 場面の読み方が三角を落としている: " + " / ".join(bad)
    assert wrong_reader('A = re.findall(r"X\\d{4}", (H / "FINAL20B.md").read_text())')


def test_the_last_look_tool_uses_the_same_twenty():
    """描く道具の FINAL が、ここの 20 と同じか(本文に出てくる古い番号が混じって、数だけ 20 になっていた。F832)。"""
    import ast
    src = (S / "code/step_f20_pics.py").read_text(encoding="utf-8")
    env = {"re": re, "HERE": S, "Path": Path}
    for n in ast.parse(src).body:
        names = {t.id for t in n.targets if isinstance(t, ast.Name)} if isinstance(n, ast.Assign) else set()
        if names & {"FINAL", "FINAL_LINE"}:
            exec(compile(ast.Module([n], []), "f20", "exec"), env)
    assert {x.replace("_cf", "") for x in env["FINAL"]} == reserved((S / "FINAL20B.md").read_text(encoding="utf-8"))
