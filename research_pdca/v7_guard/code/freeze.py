"""実験。観測専用 / READY通知不可 / 売買未使用。D08(K52): 入る前に決めた損切り・利確に封をする。勝ち負けは計算しない。
freeze(rows, table) で 表(csv)と封(<表>.seal.json)を作る。封を git に入れた後、数える側は load_frozen(table) からだけ値を取る。
中身が1つでも変わる・封ごと作り直す・決めた時刻が入る足より後、のどれでも Stop で止まる。"""
import csv, hashlib, io, json, subprocess
from datetime import datetime
from pathlib import Path
from types import MappingProxyType

COLS = ("id", "side", "entry", "stop", "target", "decided_utc", "entry_bar_utc")
PRICES = ("entry", "stop", "target")
TFMT = "%Y-%m-%d %H:%M:%S"


class Stop(SystemExit):
    """封が合わない。数えてはいけない。"""


def seal_path(table):
    return Path(str(table) + ".seal.json")


def _check(r):
    if r["side"] not in ("買い", "売り"): raise Stop(f"K52: {r['id']} 向きが 買い/売り でない")
    for k in PRICES:
        v = float(r[k])
        if not (v == v and 0 < v < float("inf")): raise Stop(f"K52: {r['id']} {k} が値段でない")
    d, e = (datetime.strptime(r[k], TFMT) for k in ("decided_utc", "entry_bar_utc"))
    if d > e: raise Stop(f"K52: {r['id']} 決めた時刻 {r['decided_utc']} が入る足 {r['entry_bar_utc']} より後")


def freeze(rows, table):
    """rows: COLS の dict の列。既にある封は上書きしない。"""
    table = Path(table)
    if table.exists() or seal_path(table).exists(): raise Stop(f"K52: {table.name} はもうある。封は作り直さない")
    got = [{k: f"{float(r[k]):.5f}" if k in PRICES else str(r[k]) for k in COLS} for r in rows]
    ids = [r["id"] for r in got]
    if not ids or len(set(ids)) != len(ids): raise Stop("K52: 場面の番号が空か重なっている")
    for r in got: _check(r)
    buf = io.StringIO()
    w = csv.DictWriter(buf, COLS, lineterminator="\n"); w.writeheader(); w.writerows(got)
    data = buf.getvalue().encode("utf-8")
    table.write_bytes(data)
    seal_path(table).write_text(json.dumps(dict(sha256=hashlib.sha256(data).hexdigest(), rows=len(got)), sort_keys=True) + "\n", encoding="utf-8")


def _git(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True)


def _check_git(seal):
    """封は git に入っていて、入ってから一度も変わっていない事(作り直してコミットしても気付く)。"""
    seal = seal.resolve()
    log = _git(seal.parent, "log", "--format=%H", "--", seal.name)
    commits = log.stdout.decode().split()
    if log.returncode or not commits: raise Stop(f"K52: 封 {seal.name} が git に入っていない。コミットしてから数える")
    if _git(seal.parent, "rev-parse", "--is-shallow-repository").stdout.strip() != b"false":
        raise Stop("K52: git の履歴が途中で切れている(shallow)。最初の封と比べられない")
    now = seal.read_bytes()
    for c in commits:
        old = _git(seal.parent, "show", f"{c}:./{seal.name}")
        if old.returncode or old.stdout != now: raise Stop(f"K52: 封 {seal.name} が git の {c[:8]} の封と違う(作り直されたか、消された事がある)")


def load_frozen(table):
    """-> {場面の番号: 読み取り専用の値}。引数で点検を外すことはできない。"""
    table = Path(table); seal = seal_path(table)
    if not table.is_file() or not seal.is_file(): raise Stop(f"K52: {table.name} か封が無い")
    data = table.read_bytes(); s = json.loads(seal.read_text(encoding="utf-8"))
    if hashlib.sha256(data).hexdigest() != s["sha256"]: raise Stop(f"K52: {table.name} が封の後で変わっている")
    _check_git(seal)
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    if len(rows) != s["rows"]: raise Stop("K52: 行の数が封と違う")
    for r in rows: _check(r)
    return MappingProxyType({r["id"]: MappingProxyType({k: float(r[k]) if k in PRICES else r[k] for k in COLS}) for r in rows})
