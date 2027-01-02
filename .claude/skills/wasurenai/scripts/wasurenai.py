#!/usr/bin/env python3
"""忘れない仕組み。プロジェクトの memory/ に記録し、Claude Code の hook から動く。標準の Python だけで動く。

  init [--stages 作る,確かめる,使う]      このプロジェクトに入れる(何度やっても壊れない)
  open                                     終わっていない事
  find 言葉…                               言葉・実験・約束を探す
  handle W12 --kind 質問 --before W3|なし [--note …]   言葉 1 つの扱いを書く
  later "やる事" --when 段階 --word W12     頼み・「後で」を一覧に入れる(--when 今 なら今やる事)
  done T3 --proof "どこを見れば分かるか"    終わった事にする
  drop T3 --word W20                       やめる(利用者がやめると言った言葉が要る)
  stage [段階]                             今の段階を見る・進める
  run --name 名前 --cond 条件 [--data ファイル]… -- コマンド…   実験を記録しながら動かす
  note E3 --result … --cause … --next … [--pic 絵]…            結果・原因・次の対策を書く
  show E3 / rerun E3                       取り出す/その時のプログラムに戻して動かし直し、同じ結果か比べる
  check                                    足りない記録を出す
"""
import argparse
import csv
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ME = Path(__file__).resolve()
ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or (ME.parent.parent if ME.parent.name == "memory" else Path.cwd())).resolve()
M = ROOT / "memory"
WORDS, TODO, HANDLED, STAGE, HANDOFF, RULES, EXP = (M / x for x in ("WORDS.md", "TODO.csv", "HANDLED.csv", "STAGE.txt", "HANDOFF.md", "RULES.md", "experiments"))
STOPS, KEEP = M / ".stops", M / "data"   # KEEP = git に入っていないデータの控え
T_COLS = ["id", "state", "when", "what", "word", "proof"]
H_COLS = ["word", "kind", "before", "note"]
KINDS = ("頼み", "後で", "決まり", "質問", "感想", "答え")
HANDOFF_MAX, MAX_STOPS = 9000, 3
# 利用者の言葉ではない、システムからの知らせ
NOTICE = re.compile(r"^\s*(<task-notification|<agent-message|<github-webhook|<wake|<cross-session|\[SYSTEM NOTIFICATION|\[Cross-session|Another Claude session sent|Tool loaded\.)")
SECRET = re.compile(r"sk-[\w-]{16,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[\w-]{10,}|AIza[\w-]{30,}|-----BEGIN[^-]*PRIVATE KEY-----.*?-----END[^-]*PRIVATE KEY-----", re.S)
HEAD = re.compile(r"(?m)^===== W(\d+) \|[^\n]*\n")


def git(*a, **k):
    return subprocess.run(["git", *a], cwd=k.pop("cwd", ROOT), capture_output=True, text=True, **k)


def in_git():
    return git("rev-parse", "--is-inside-work-tree").returncode == 0


def rows(p):
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(p, cols, rs):
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rs)


def words():
    """{番号: 原文}"""
    t = WORDS.read_text(encoding="utf-8") if WORDS.exists() else ""
    hs = list(HEAD.finditer(t))
    return {int(h[1]): re.sub(r"(?m)^\\(=====)", r"\1", t[h.end():hs[i + 1].start() if i + 1 < len(hs) else len(t)]).strip() for i, h in enumerate(hs)}


def num(s, letter):
    m = re.fullmatch(letter + r"(\d+)", s.strip(), re.I)
    if not m:
        sys.exit(f"{s}: {letter}12 のように書く")
    return int(m[1])


def stages():
    """1 行目 = 今の段階、2 行目 = 段階の順"""
    ls = STAGE.read_text(encoding="utf-8").splitlines()
    return ls[0].strip(), [x.strip() for x in ls[1].split(",")]


# ---------- 探す ----------
def grams(s):
    s = re.sub(r"[\s、。？！?!「」・/（）(),.]+", "", s.lower())
    return Counter(s[i:i + 2] for i in range(len(s) - 1)) or Counter([s])


def terms(s):
    """中身のある言葉(漢字・カタカナ・英数の続き)"""
    return set(re.findall(r"[一-龥]{2,}|[ァ-ヴー]{2,}|[a-z0-9]{2,}", s.lower()))


def alike(query, docs, top=10, low=0.05):
    """字の並びの近さ + 同じ珍しい言葉の数で、近い順に番号を返す。同じ短い言葉は新しい 1 つだけ。"""
    gs = {n: grams(t) for n, t in docs.items()}
    df = Counter(x for g in gs.values() for x in g)

    def vec(c):
        v = {x: k * math.log((2 + len(docs)) / (1 + df[x])) for x, k in c.items()}
        size = math.sqrt(sum(a * a for a in v.values())) or 1
        return {x: a / size for x, a in v.items()}
    q, got, seen = vec(grams(query)), [], set()
    ts = {n: terms(t) for n, t in docs.items()}
    tf = Counter(x for t in ts.values() for x in t)
    rare = {x for x in terms(query) if tf[x] <= max(3, len(docs) * 0.05)}
    for n, g in gs.items():
        got.append((sum(a * q.get(x, 0) for x, a in vec(g).items()) + 0.1 * len(rare & ts[n]), n))
    out = []
    for s, n in sorted(got, reverse=True):
        key = re.sub(r"\s", "", docs[n])
        if s >= low and key not in seen:
            seen.add(key)
            out.append(n)
    return out[:top]


def cut(s, n=300):
    s = " / ".join(s.splitlines())
    return s if len(s) <= n else s[:n] + "…(続きは memory/WORDS.md)"


def line(r):
    return f"{r['id']} [{r['state']}|{r['when']}] {r['what']}({r['word']})"


def live():
    return [r for r in rows(TODO) if r["state"] not in ("済", "やめた")]


# ---------- hook ----------
def hook(data):
    text = re.sub(r"(?s)<system-reminder>.*?</system-reminder>", "", data.get("prompt") or "").strip()
    if not text or NOTICE.match(text) or not M.exists():
        return
    text = SECRET.sub("[秘密の鍵らしいので消した]", text)
    old = words()
    n = max(old, default=0) + 1
    body = re.sub(r"(?m)^(=====)", r"\\\1", text)
    with WORDS.open("a", encoding="utf-8") as f:
        f.write(f"\n===== W{n} | {datetime.datetime.now():%Y-%m-%d %H:%M} =====\n{body}\n")
    STOPS.write_text("0")
    near = alike(text, old)
    print(f"[忘れない仕組み] 今の言葉を W{n} として原文のまま記録した。")
    if near:
        print("前にも近い話をしている。先に読み、初めて聞いたように答えない:")
        print("\n".join(f"  W{k}「{cut(old[k])}」" for k in near))
    else:
        print("近い昔の話は自動では見つからない。ありそうなら find で言い方を変えて探す。")
    now, _ = stages()
    ts = live()
    print(f"終わっていない事 {len(ts)}(今の段階:{now}):")
    close = set(alike(text, {r["id"]: r["what"] + " " + " ".join(old.get(int(x[1:]), "") for x in r["word"].split()) for r in ts}, 5, 0.08))
    print("\n".join("  " + line(r) for r in ts if r["state"] == "中" or r["when"] == now or r["id"] in close) or "  今の段階の物・近い物は無い")
    near_e = alike(text, {e["id"]: e["name"] + e["cond"] + e.get("result", "") for e in exps()}, 3, 0.12)
    if near_e:
        print("近い実験(show で全部出る):" + "、".join(near_e))
    print(f"返事を終える前に:handle W{n} を書く。頼み・「後で」なら later で一覧に入れる。")


def start():
    if not M.exists():
        return
    print("== 忘れない仕組み:作業の前に読む ==")
    for p in (HANDOFF, RULES):
        print(f"--- {p.relative_to(ROOT)}\n{p.read_text(encoding='utf-8').strip()}" if p.exists() else f"{p.name} が無い")
    print("--- 終わっていない事\n" + ("\n".join(map(line, live())) or "無し"))
    ws = words()
    print("--- 利用者の最近の言葉(原文)\n" + "\n".join(f"W{n}「{cut(ws[n], 500)}」" for n in sorted(ws)[-15:]))
    print("使い方:python3 memory/wasurenai.py(何も付けない)。分からない事は、推測せず find で探す。")


def problems():
    out, ws, hs = [], words(), {r["word"]: r for r in rows(HANDLED)}
    ids = {f"W{n}" for n in ws}
    linked = {w for r in rows(TODO) for w in r["word"].split()}
    for n in sorted(ws):
        r = hs.get(f"W{n}")
        if not r:
            out.append(f"W{n}「{cut(ws[n], 40)}」の扱いが無い。handle で書く。")
        elif r["kind"] in ("頼み", "後で") and f"W{n}" not in linked:
            out.append(f"W{n} は {r['kind']} なのに一覧に無い。later で入れる。")
    now, order = stages()
    for r in live():
        if r["state"] == "後で" and r["when"] in order and order.index(r["when"]) <= order.index(now):
            out.append(f"「後で」の時が来た:{line(r)}。始める(later と同じ文で --when 今)か、利用者に言う。")
        if not set(r["word"].split()) <= ids:
            out.append(f"{r['id']}: もとの言葉の番号が無い。")
    for e in exps():
        lack = [k for k, j in (("結果", "result"), ("原因", "cause"), ("次の対策", "next")) if not e.get(j)]
        if lack:
            out.append(f"{e['id']}({e['name']}): {'・'.join(lack)}が無い。note で書く。分からないなら「分からない」と書く。")
    t = HANDOFF.read_text(encoding="utf-8") if HANDOFF.exists() else ""
    if "(まだ書いていない)" in t or not t:
        out.append("memory/HANDOFF.md を書いていない。")
    if len(t) > HANDOFF_MAX:
        out.append(f"HANDOFF.md が {len(t)} 字。足さずに、今の状態だけに書き直す({HANDOFF_MAX} 字まで)。")
    return out


def stop(data):
    """足りない物がある間、返事を終わらせない。直せない時に止まり続けないよう 3 回まで。"""
    if not M.exists():
        return 0
    n = int(STOPS.read_text() or 0) if data.get("stop_hook_active") and STOPS.exists() else 0
    bad = problems()
    if not bad or n >= MAX_STOPS:
        return 0
    STOPS.write_text(str(n + 1))
    print("忘れない仕組みの点検。直してから返事を終える:\n" + "\n".join(bad[:20]), file=sys.stderr)
    return 2


# ---------- 実験 ----------
def exps():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(EXP.glob("E*/record.json"), key=lambda p: int(p.parent.name[1:]))]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def put(e):
    (EXP / e["id"] / "record.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def get(i):
    p = EXP / i.upper() / "record.json"
    if not p.exists():
        sys.exit(f"{i} は見つからない")
    return json.loads(p.read_text(encoding="utf-8"))


def snapshot(d):
    """今のプログラム = 最後のコミット + まだコミットしていない変更(新しいファイルも。.gitignore の物は除く)。
    本人の作業や git の index には触らない。"""
    base = git("rev-parse", "HEAD").stdout.strip()
    with tempfile.TemporaryDirectory() as t:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(t) / "index")}
        for a in (["read-tree", "HEAD"], ["add", "-A", "--", ".", ":(exclude)memory"]):
            r = git(*a, env=env)
            if r.returncode:
                sys.exit("今のプログラムを控えられない:" + r.stderr)
        r = subprocess.run(["git", "diff", "--cached", "--binary", "HEAD", "--", ".", ":(exclude)memory"], cwd=ROOT, capture_output=True, env=env)
    if r.returncode:
        sys.exit("変更を控えられない")
    (d / "changes.patch").write_bytes(r.stdout)
    return base


def execute(cmd, cwd):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(cwd)}
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    return r.returncode, r.stdout


def run(a):
    if not a.cmd:
        sys.exit("-- の後に動かすコマンドを書く")
    if not in_git() or git("rev-parse", "HEAD").returncode:
        sys.exit("git のコミットが 1 つも無いと、後で戻れない。先に git init とコミットをする。")
    data = {}
    for x in a.data:
        p = (ROOT / x).resolve()
        if not p.is_file() or ROOT not in p.parents:
            sys.exit(f"{x}: プロジェクトの中のファイルではない")
        data[str(p.relative_to(ROOT))] = sha(p)
    for f, h in data.items():                # git に無いデータは、後で変わっても戻れるように控える
        if git("ls-files", "--error-unmatch", "--", f).returncode and git("check-ignore", "-q", "--", f).returncode == 0 and not (KEEP / h).exists():
            KEEP.mkdir(exist_ok=True)
            shutil.copy2(ROOT / f, KEEP / h)
            print(f"データ {f} の控えを memory/data/ に置いた(git には入れない。この機械の外にも残すなら、別に保管する)")
    n = max((int(e["id"][1:]) for e in exps()), default=0) + 1
    d = EXP / f"E{n}"
    d.mkdir(parents=True)
    e = {"id": f"E{n}", "name": a.name, "cond": a.cond, "when": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "cmd": a.cmd, "data": data,
         "commit": snapshot(d), "result": "", "cause": "", "next": "", "pics": []}
    e["exit"], out = execute(a.cmd, ROOT)
    (d / "output.txt").write_bytes(out)
    put(e)
    sys.stdout.write(out.decode("utf-8", "replace"))
    print(f"\n[{e['id']}] 記録した(終わり方 {e['exit']})。次に note {e['id']} で結果・原因・次の対策を書く。")
    return e["exit"]


def show(i):
    e = get(i)
    for k, j in (("名前", "name"), ("日時", "when"), ("条件", "cond"), ("結果", "result"), ("原因", "cause"), ("次の対策", "next")):
        print(f"{k}: {e.get(j) or '書いていない'}")
    print("コマンド:", " ".join(e["cmd"]), "\nプログラム:", e["commit"][:10], "+ changes.patch", "\nデータ:", ", ".join(e["data"]) or "書いていない", "\n絵:", ", ".join(e["pics"]) or "無い")
    print(f"出た文字: memory/experiments/{e['id']}/output.txt")


def rerun(i):
    """別の場所に、その時のプログラムを作って動かす。今の作業には触らない。"""
    e = get(i)
    d = EXP / e["id"]
    if git("cat-file", "-e", e["commit"] + "^{commit}").returncode:
        sys.exit(f"元のコミット {e['commit'][:10]} がここに無い。git fetch --unshallow などで取ってから、もう一度。")
    tmp = Path(tempfile.mkdtemp(prefix="wasurenai-"))
    w = tmp / "w"
    try:
        r = git("worktree", "add", "--detach", str(w), e["commit"])
        if r.returncode:
            sys.exit("戻せない:" + r.stderr)
        if (d / "changes.patch").stat().st_size:
            r = git("apply", "--binary", "--whitespace=nowarn", str(d / "changes.patch"), cwd=w)
            if r.returncode:
                sys.exit("その時の変更を戻せない:" + r.stderr)
        for f, h in e["data"].items():            # 戻したプログラムの中 → 控え → 今のファイル の順に、その時と同じ物を探す
            if (w / f).is_file() and sha(w / f) == h:
                continue
            src = next((x for x in (KEEP / h, ROOT / f) if x.is_file() and sha(x) == h), None)
            if not src:
                print(f"注意: データ {f} の、その時と同じ物が見つからない。同じ結果にはならないかもしれない")
                src = ROOT / f if (ROOT / f).is_file() else None
            if src:
                (w / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, w / f)
        code, out = execute(e["cmd"], w)
    finally:
        git("worktree", "remove", "--force", str(w))
        shutil.rmtree(tmp, ignore_errors=True)
    sys.stdout.write(out.decode("utf-8", "replace"))
    same = code == e["exit"] and out == (d / "output.txt").read_bytes()
    if not same:
        (d / "rerun_output.txt").write_bytes(out)
    print(f"\n[{e['id']}] " + ("前と全く同じ結果" if same else f"前と違う。memory/experiments/{e['id']}/ の output.txt(前)と rerun_output.txt(今)を比べる"))
    return 0 if same else 1


# ---------- 入れる ----------
def init(order):
    settings = ROOT / ".claude/settings.json"
    s = {}
    if settings.exists():
        try:
            s = json.loads(settings.read_text(encoding="utf-8"))
        except ValueError:
            sys.exit(".claude/settings.json が読めない。先に直す(上書きはしない)。")
    EXP.mkdir(parents=True, exist_ok=True)
    if ME != (M / "wasurenai.py").resolve():
        shutil.copy2(ME, M / "wasurenai.py")
    for p, t in ((WORDS, "# 利用者の言葉(原文。自動で足される。要約しない・消さない)\n"), (STAGE, f"{order[0]}\n{','.join(order)}\n"),
                 (RULES, "# 利用者が言った決まり(言われたその場で、原文と W 番号を付けて足す)\n"),
                 (HANDOFF, "# 引き継ぎ(足さずに書き直す。今の状態だけ)\n(まだ書いていない)\n\n## 目標\n## 今の本当の状態(できていない事から)\n## 次にやる事\n## やってはいけない事\n## どこを見るか\n"),
                 (M / ".gitignore", ".stops\n__pycache__/\ndata/\nrerun_output.txt\n")):
        if not p.exists():
            p.write_text(t, encoding="utf-8")
    for p, c in ((TODO, T_COLS), (HANDLED, H_COLS)):
        if not p.exists():
            save(p, c, [])
    for event, mode in (("SessionStart", "start"), ("UserPromptSubmit", "hook"), ("Stop", "stop")):
        cmd = f'python3 -B "$CLAUDE_PROJECT_DIR"/memory/wasurenai.py {mode}'
        ev = s.setdefault("hooks", {}).setdefault(event, [])
        if not any(h.get("command") == cmd for g in ev for h in g.get("hooks", [])):
            ev.append({"hooks": [{"type": "command", "command": cmd}]})
    settings.parent.mkdir(exist_ok=True)
    settings.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("入れた:memory/ と .claude/settings.json。次に HANDOFF.md を書く。")
    if in_git() and git("check-ignore", "-q", "memory/WORDS.md").returncode == 0:
        print("注意: memory/ が .gitignore で外れている。このままでは別の場所に残らない。")


def main(argv):
    extra = []
    if "--" in argv:
        k = argv.index("--")
        argv, extra = argv[:k], argv[k + 1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="do")
    c = {x: sub.add_parser(x) for x in "init open find handle later done drop stage run note show rerun check hook start stop".split()}
    c["init"].add_argument("--stages", default="作る,確かめる,使う")
    c["find"].add_argument("q", nargs="+")
    c["handle"].add_argument("w")
    c["handle"].add_argument("--kind", required=True, choices=KINDS)
    c["handle"].add_argument("--before", required=True)
    c["handle"].add_argument("--note", default="")
    c["later"].add_argument("what")
    c["later"].add_argument("--when", required=True)
    c["later"].add_argument("--word", required=True)
    for x, o in (("done", "--proof"), ("drop", "--word")):
        c[x].add_argument("t")
        c[x].add_argument(o, required=True)
    c["stage"].add_argument("to", nargs="?")
    for o in ("--name", "--cond"):
        c["run"].add_argument(o, required=True)
    c["run"].add_argument("--data", action="append", default=[])
    c["note"].add_argument("e")
    for o in ("--result", "--cause", "--next"):
        c["note"].add_argument(o)
    c["note"].add_argument("--pic", action="append", default=[])
    c["show"].add_argument("e")
    c["rerun"].add_argument("e")
    a = p.parse_args(argv)
    a.cmd = extra
    if a.do in ("hook", "stop"):
        d = json.load(sys.stdin)
        return stop(d) if a.do == "stop" else hook(d)
    if a.do == "start":
        return start()
    if a.do == "init":
        return init([x.strip() for x in a.stages.split(",") if x.strip()])
    if not a.do:
        return p.print_help()
    if not STAGE.exists():
        sys.exit("まだ入れていない。先に init。")
    ws, ts, (now, order) = words(), rows(TODO), stages()
    if a.do == "open":
        print("\n".join(map(line, live())) or "終わっていない事は無い")
    elif a.do == "find":
        q = " ".join(a.q)
        hit = [n for n in ws if all(x in ws[n] for x in a.q)]
        for n in hit + [n for n in alike(q, ws) if n not in hit]:
            print(f"W{n}「{cut(ws[n])}」")
        for r in ts:
            if any(x in r["what"] for x in a.q):
                print(line(r))
        es = {e["id"]: e for e in exps()}
        tx = {i: json.dumps(e, ensure_ascii=False) for i, e in es.items()}
        he = [i for i in tx if all(x in tx[i] for x in a.q)]
        for i in he + [i for i in alike(q, tx) if i not in he]:
            print(f"{i} {es[i]['name']} → {es[i]['result'] or '結果なし'}")
    elif a.do == "handle":
        n = num(a.w, "W")
        if n not in ws:
            sys.exit(f"W{n} は無い")
        b = a.before.strip()
        if b != "なし" and not all(x in ws and x < n for x in (num(y, "W") for y in re.split(r"[,\s]+", b))):
            sys.exit("--before は、それより前の W 番号か「なし」")
        save(HANDLED, H_COLS, [r for r in rows(HANDLED) if r["word"] != f"W{n}"] + [{"word": f"W{n}", "kind": a.kind, "before": b, "note": a.note}])
    elif a.do == "later":
        w = [f"W{num(x, 'W')}" for x in re.split(r"[,\s]+", a.word.strip())]
        if not all(int(x[1:]) in ws for x in w):
            sys.exit("--word の番号が無い")
        if a.when != "今" and a.when not in order:
            sys.exit(f"--when は「今」か、段階の名前:{'、'.join(order)}")
        new = {"state": "中" if a.when == "今" else "後で", "when": now if a.when == "今" else a.when, "what": a.what, "proof": ""}
        same = [r for r in live() if r["what"] == a.what]
        if same:
            ts = [({**r, **new, "word": " ".join(dict.fromkeys(r["word"].split() + w))} if r["id"] == same[0]["id"] else r) for r in ts]
        else:
            ts.append({"id": f"T{max((int(r['id'][1:]) for r in ts), default=0) + 1}", "word": " ".join(w), **new})
        save(TODO, T_COLS, ts)
        print(line(next(r for r in ts if r["what"] == a.what and r["state"] not in ("済", "やめた"))))
    elif a.do in ("done", "drop"):
        r = next((r for r in ts if r["id"] == a.t.upper()), None) or sys.exit(f"{a.t} は無い")
        if a.do == "drop" and num(a.word, "W") not in ws:
            sys.exit("やめると言った言葉の番号が無い")
        r["state"], r["proof"] = ("済", a.proof) if a.do == "done" else ("やめた", a.word)
        save(TODO, T_COLS, ts)
        print(line(r))
    elif a.do == "stage":
        if a.to:
            if a.to not in order:
                sys.exit("段階の名前:" + "、".join(order))
            STAGE.write_text(f"{a.to}\n{','.join(order)}\n", encoding="utf-8")
        print("今の段階:", a.to or now, "/ 順:", " → ".join(order))
    elif a.do == "run":
        return run(a)
    elif a.do == "note":
        e = get(a.e)
        for k in ("result", "cause", "next"):
            if getattr(a, k):
                e[k] = getattr(a, k)
        for x in a.pic:
            if not (ROOT / x).exists():
                sys.exit(f"絵 {x} が無い")
        e["pics"] = list(dict.fromkeys(e["pics"] + a.pic))
        put(e)
    elif a.do == "show":
        show(a.e)
    elif a.do == "rerun":
        return rerun(a.e)
    elif a.do == "check":
        bad = problems()
        print("\n".join(bad) or "足りない記録は無い")
        return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
