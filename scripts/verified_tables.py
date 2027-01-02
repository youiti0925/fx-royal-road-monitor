"""AI 本人が照らした表の中身を、後から別の物に替えられたら止める。
2027-01-01、照らした表 2 つを、係の試験が仮の表で上書きし、気付かずコミットした(F706。コミット 782be0d)。
add  表 確かめた事 … 照らした直後に、中身の指紋を控える(同じ表は新しい行が生きる)
check [--staged]   … 控えた中身と今の中身(--staged は git に足した中身)が違えば、名前を出して終了コード 1
控えるのは AI 本人だけ。係は add しない。指紋は gz をほどいた中身で取る(縮め方の違いでは変わらない)。"""
import csv, datetime, gzip, hashlib, os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
TABLE = "docs/research/VERIFIED_TABLES.csv"
HEAD = ["table", "sha", "when_utc", "what"]


def sha(b):
    return hashlib.sha256(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).hexdigest()[:16]


def load(root=R):
    p = root + TABLE
    return {r["table"]: r for r in csv.DictReader(open(p, encoding="utf-8"))} if os.path.exists(p) else {}


def add(table, what, root=R, when=None):
    table = os.path.relpath(os.path.abspath(os.path.join(root, table)), root)
    if not what.strip(): raise SystemExit("確かめた事が空")
    h, new = sha(open(root + table, "rb").read()), not os.path.exists(root + TABLE)
    with open(root + TABLE, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new: w.writerow(HEAD)
        w.writerow([table, h, when or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), what])
    return h


def staged_bytes(table, root=R):
    r = subprocess.run(["git", "-C", root, "show", ":" + table], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def check(root=R, staged=False):
    """-> 違う表の一覧。今の表が無い・git に無い物も違いに数える(--staged で、まだ git に無い表は数えない)。"""
    bad = []
    for t, r in load(root).items():
        if staged:
            b = staged_bytes(t, root)
            if b is None: continue
        else:
            b = open(root + t, "rb").read() if os.path.exists(root + t) else None
        if b is None or sha(b) != r["sha"]: bad.append((t, "無い" if b is None else "中身が違う", r["when_utc"], r["what"]))
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["add"] and len(a) == 3: print(a[1], add(a[1], a[2]))
    elif a[:1] == ["check"]:
        bad = check(staged="--staged" in a)
        for t, w, d, x in bad: print(f"照らした表が替わっている: {t}({w})。{d} に確かめた事: {x}")
        print(f"照らした表 {len(load())} / 替わった物 {len(bad)}"); sys.exit(1 if bad else 0)
    else: sys.exit(__doc__)
