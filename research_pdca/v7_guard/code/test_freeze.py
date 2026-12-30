"""実験。観測専用 / READY通知不可 / 売買未使用。freeze.py の試験。値は作り物だけ。python -B test_freeze.py [作業フォルダ]
一時の git を作って試す(この repo には何も書かない・コミットしない)。"""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import freeze                                                # noqa: E402

ROWS = [dict(id="T001", side="買い", entry=100.000, stop=99.900, target=100.300, decided_utc="2000-01-03 00:00:00", entry_bar_utc="2000-01-03 00:05:00"),
        dict(id="T002", side="売り", entry=100.500, stop=100.600, target=100.200, decided_utc="2000-01-03 01:00:00", entry_bar_utc="2000-01-03 01:00:00")]


def git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                    "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false", *a], check=True, capture_output=True)


def fresh(base, name, commit=True):
    d = Path(base) / name; d.mkdir(); git(d, "init", "-q")
    freeze.freeze(ROWS, d / "plan.csv")
    if commit: git(d, "add", "."); git(d, "commit", "-qm", "seal")
    return d / "plan.csv"


def stops(f):
    try: f()
    except freeze.Stop as e: return str(e)
    return ""


def edit(p, old, new):
    s = p.read_text(encoding="utf-8"); assert old in s; p.write_text(s.replace(old, new, 1), encoding="utf-8")


def reseal(p):
    data = p.read_bytes()
    freeze.seal_path(p).write_text(json.dumps(dict(sha256=hashlib.sha256(data).hexdigest(), rows=data.count(b"\n") - 1), sort_keys=True) + "\n", encoding="utf-8")


def main(base):
    res = []
    def case(name, tamper, must=True, commit=True):
        p = fresh(base, f"c{len(res)}", commit); tamper(p)
        msg = stops(lambda: freeze.load_frozen(p)); ok = bool(msg) == must
        res.append(ok); print("PASS" if ok else "FAIL", name, "->", msg or "読めた")
    case("何も変えない(読める)", lambda p: None, must=False)
    case("1 損切りを 0.1 pip 動かす", lambda p: edit(p, "99.90000", "99.89900"))
    case("2 利確を動かす", lambda p: edit(p, "100.30000", "100.35000"))
    case("3 決めた時刻を遅らせる", lambda p: edit(p, "2000-01-03 00:00:00", "2000-01-03 00:10:00"))
    case("4 行を消す", lambda p: p.write_text("".join(p.read_text(encoding="utf-8").splitlines(True)[:-1]), encoding="utf-8"))
    case("5 行を足す", lambda p: p.open("a", encoding="utf-8").write("T003,買い,1.00000,0.90000,1.20000,2000-01-03 02:00:00,2000-01-03 02:05:00\n"))
    def whole(p):
        edit(p, "99.90000", "99.80000"); reseal(p)
    case("6 表も封も書き換える(未コミット)", whole)
    def whole_commit(p):
        whole(p); git(p.parent, "add", "."); git(p.parent, "commit", "-qm", "again")
    case("6b 書き換えてコミットし直す", whole_commit)
    def remake(p):
        p.unlink(); freeze.seal_path(p).unlink(); freeze.freeze([dict(ROWS[0], stop=99.8), ROWS[1]], p)
    case("6c 消して freeze() し直す", remake)
    case("封が git に入っていない", lambda p: None, commit=False)
    late = [dict(ROWS[0], decided_utc="2000-01-03 00:05:01")]
    for name, f in (("決めた時刻が入る足より後は封をしない", lambda: freeze.freeze(late, Path(base) / "late.csv")),
                    ("ある封は上書きしない", lambda: freeze.freeze(ROWS, Path(base) / "c0/plan.csv"))):
        msg = stops(f); res.append(bool(msg)); print("PASS" if msg else "FAIL", name, "->", msg)
    p = fresh(base, "ro"); got = freeze.load_frozen(p)
    try: got["T001"]["stop"] = 0; ro = False
    except TypeError: ro = True
    res.append(ro); print("PASS" if ro else "FAIL", "読んだ値は書き換えられない")
    print(f"{sum(res)}/{len(res)} PASS")
    return all(res)


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(dir=sys.argv[1] if len(sys.argv) > 1 else None)
    try: ok = main(tmp)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if ok else 1)
