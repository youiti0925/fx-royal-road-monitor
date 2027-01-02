"""照らした表が別の中身に替わったら止まるか(F706)。作り物の入れ物で、わざと上書きして見る。"""
import gzip, importlib.util, os, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("vt", ROOT / "scripts/verified_tables.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)


def box(tmp_path):
    (tmp_path / "docs/research").mkdir(parents=True); root = str(tmp_path) + "/"; subprocess.run(["git", "init", "-q", root], check=True)
    (tmp_path / "a.csv.gz").write_bytes(gzip.compress(b"id,x\n1,2\n", mtime=1)); V.add("a.csv.gz", "違い 0", root, "t"); return tmp_path, root


def test_same_content_passes_even_if_recompressed(tmp_path):
    p, root = box(tmp_path); (p / "a.csv.gz").write_bytes(gzip.compress(b"id,x\n1,2\n", 1, mtime=9)); assert V.check(root) == []


def test_overwrite_and_missing_stop(tmp_path):
    p, root = box(tmp_path); (p / "a.csv.gz").write_bytes(gzip.compress(b"id,x\n1,3\n")); assert V.check(root)[0][:2] == ("a.csv.gz", "中身が違う")
    os.remove(p / "a.csv.gz"); assert V.check(root)[0][1] == "無い"


def test_staged_content_is_what_counts(tmp_path):
    p, root = box(tmp_path); good = (p / "a.csv.gz").read_bytes(); (p / "a.csv.gz").write_bytes(gzip.compress(b"fake\n")); subprocess.run(["git", "-C", root, "add", "a.csv.gz"], check=True)
    (p / "a.csv.gz").write_bytes(good); assert V.check(root) == [] and V.check(root, staged=True)[0][0] == "a.csv.gz"


def test_new_add_replaces_old(tmp_path):
    p, root = box(tmp_path); (p / "a.csv.gz").write_bytes(gzip.compress(b"new\n")); V.add("a.csv.gz", "作り直しを照らした", root, "t2"); assert V.check(root) == []


def test_commit_script_runs_the_check():
    s = (ROOT / "scripts/commit_checked.sh").read_text(encoding="utf-8"); assert s.index("verified_tables.py check --staged") < s.index("git commit")
