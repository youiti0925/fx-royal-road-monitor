"""忘れないための仕組み(所有者 M725「忘れないような仕組み作ってから続けてくれ」、LESSONS 30)。

hook : 所有者の言葉が届いた時に動く。(1) 控えに残す (2) 昔の同じ話を出す (3) 後でやる事の一覧を出す
stop : 返事を終える時に動く。記録していない言葉・一覧に入れていない言葉・時が来た「後で」があれば止める
find : python3 -B scripts/memory.py find 勢い 利確   … 所有者の昔の言葉を探す
open : 終わっていない事の一覧
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = "research_pdca/materials/owner_messages.txt"
PROMISES = "docs/PROMISES.csv"      # 頼まれた事・後でやる事
CHECK = "docs/OWNER_CHECK.csv"      # 所有者の言葉 1 つごとの扱い(M725 から)
STAGE = "docs/STAGE.txt"            # 今の段階(下の STAGES の名前)
HANDOFF = "docs/HANDOFF.md"
DEFECTS = "docs/research/DEFECTS.csv"
INBOX = ".claude/state/inbox.jsonl"  # git に入れない控え
FIRST = 725
HANDOFF_MAX = 9000
STAGES = ["45項目を直す", "見て数える", "負けを調べる", "勢いの降り方", "王道の後", "取引の準備"]
STATES = ("後で", "中", "未", "答え待ち", "止めている", "済")
KINDS = ("頼み", "後で", "決まり", "質問", "感想", "答え")
NOTICE = re.compile(r"^\s*(<task-notification>|\[SYSTEM NOTIFICATION|Another Claude session sent|<agent-message|<github-webhook|Tool loaded\.|<wake )")


TOPICS = {  # 同じ話かどうかを決める言葉。言い方の違いは 1 つにまとめる
    "勢い": "勢い|ダラダラ持|撤退|すぐ降り", "利確": "利確", "損切り": "損切|すぐ切る", "2倍": "2 ?倍|２倍|同じ幅|利確幅|ポイントに差|位置は関係",
    "入り直し": "入り直|入りなお|しなおし|し直しもアリ|再度入", "入る所": "エントリー|入るタイミング|ここで入る|追いかけ", "線": "線|ライン",
    "三角": "三角|収縮", "ダマシ": "だまし|ダマシ", "フィボ": "フィボ|ﾎﾞﾅｯﾁ", "MSA": "(?i:msa|sma)|平均線|周期",
    "絵": "絵|画像|グラフ|チャート(見|み)", "45項目": "45 ?(項目|個)|条件", "並列": "並列", "止まるな": "止ま|とまって|うごけ|動いてな",
    "いつ終わる": "いつ(終|おわ|直)|時間(かか|かけ|使)|おわった", "忘れ": "忘れ|わすれ|何回も?言|何回か", "記録": "履歴|引き?継ぎ|残し|残せ|git",
    "目標": "目標|70 ?(%|パ)|元手|勝率", "不具合": "不具合|直(った|って|す|る)|増え", "別ルート": "別ルート|別のルート|合体",
    "ボリンジャー": "ボリンジャー", "スキャル": "スキャル|1日数回|一日数回|小さい波", "波形": "波形|骨組み|値動き", "モデル": "(?i:fable|sonnet|opus)|使用(量|料)",
    "嘘": "嘘|うそ|約束", "PC": "(?i:pc)|パソコン|取引|注文", "調査": "調べ|調査|(?i:youtube)", "後で": "後から|あとから|後でいい|なってから|なった後", "意味": "意味(わか|が|は|分)|どういう(意味|事)|？？"}


def flat(s):
    return re.sub(r"\s+", "", s)


def messages(root=ROOT):
    """{番号: 所有者の言葉}。見出しと AI の声は除く。"""
    text = (root / OWNER).read_text(encoding="utf-8")
    out = {}
    for part in re.split(r"(?m)^(?====== M\d+)", text)[1:]:
        head, _, body = part.partition("\n")
        out[int(re.search(r"M(\d+)", head)[1])] = "\n".join(
            x for x in body.splitlines() if x.strip() and "Voice assistant:" not in x)
    return out


def rows(root, name):
    p = root / name
    return list(csv.DictReader(p.open(encoding="utf-8", newline=""))) if p.exists() else []


def topics(s):
    return {k for k, v in TOPICS.items() if re.search(v, s)}


def words(s):
    """漢字とカタカナの続き(話の言葉に無い時の助け)。"""
    return set(re.findall(r"[一-龥々]{2,}|[ァ-ヴー]{3,}", s))


def related(query, msgs, top=8):
    """同じ話をしている昔の言葉。珍しい話・重なる話が多いほど上。同点は新しい方。"""
    tp, wd = {n: topics(t) for n, t in msgs.items()}, {n: words(t) for n, t in msgs.items()}
    def rare(table, x):
        return math.log(len(msgs) / (1 + sum(x in v for v in table.values())))
    qt, qw = topics(query), words(query)
    wt, ww = {x: rare(tp, x) for x in qt}, {x: rare(wd, x) for x in qw}
    got = []
    for n in msgs:
        if flat(msgs[n]) == flat(query):
            continue
        score = sum(wt[x] for x in qt & tp[n]) + 0.25 * sum(ww[x] for x in qw & wd[n])
        if qt & tp[n] or score >= 2:
            got.append((round(score / (1 + 0.1 * len(tp[n] - qt)), 2), n))
    return [n for _, n in sorted(got, reverse=True)[:top]]


def stage(root=ROOT):
    p = root / STAGE
    s = p.read_text(encoding="utf-8").strip() if p.exists() else ""
    return STAGES.index(s) if s in STAGES else -1


def due(r, now):
    """「後で」の時が来ているか。"""
    return r["state"] == "後で" and r["when"] in STAGES and STAGES.index(r["when"]) <= now


def line(r):
    return f"{r['id']} [{r['state']}|{r['when']}] {r['what']}({r['msgs']})"


def file_problems(root=ROOT):
    out, msgs = [], messages(root)
    ps = rows(root, PROMISES)
    ids = [r["id"] for r in ps]
    if len(ids) != len(set(ids)):
        out.append("PROMISES.csv の番号が重なっている。")
    now = stage(root)
    if now < 0:
        out.append(f"{STAGE} が無いか、決めた名前でない。")
    for r in ps:
        if r["state"] not in STATES:
            out.append(f"{r['id']}: state が決めた名前でない。")
        nums = [int(x) for x in re.findall(r"M(\d+)", r["msgs"])]
        if not nums or not any(flat(r["quote"]) in flat(msgs.get(n, "")) for n in nums) or len(flat(r["quote"])) < 4:
            out.append(f"{r['id']}: 所有者の言葉の原文と合わない。")
        if r["state"] == "後で" and r["when"] not in STAGES:
            out.append(f"{r['id']}: 「後で」なのに、いつやるかが決まっていない。")
        if r["state"] in ("済", "中", "後で") and not (root / r["place"].split(" ")[0]).exists():
            out.append(f"{r['id']}: 場所 {r['place']} が無い。")
        if due(r, now):
            out.append(f"{r['id']}: 時が来た。「中」にして始める:{r['what']}")
    checks = {int(re.sub(r"\D", "", r["msg"])): r for r in rows(root, CHECK)}
    for n in sorted(msgs):
        if n < FIRST:
            continue
        c = checks.get(n)
        if not c or c["kind"] not in KINDS or not c["note"].strip():
            out.append(f"M{n}: {CHECK} に扱いを書いていない。")
        elif c["kind"] in ("頼み", "後で") and not set(re.findall(r"P\d+", c["promise"])) & set(ids):
            out.append(f"M{n}: 頼み・後でなのに、PROMISES.csv の番号が無い。")
    d = root / DEFECTS
    if now == 0 and d.exists() and not re.search(r",open\s*$", d.read_text(encoding="utf-8"), re.M):
        out.append(f"不具合が 0 になった。{STAGE} を次の段階へ進める。")
    h = root / HANDOFF
    if h.exists() and len(h.read_text(encoding="utf-8")) > HANDOFF_MAX:
        out.append(f"{HANDOFF} が {HANDOFF_MAX} 字を超えた。足さずに書き直す(古い事は HANDOFF_OLD.md へ)。")
    return out


def inbox(root=ROOT):
    p = root / INBOX
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def unrecorded(root=ROOT):
    """控えにあるのに owner_messages.txt に無い言葉。"""
    have = flat((root / OWNER).read_text(encoding="utf-8"))
    return [x["text"] for x in inbox(root) if flat(x["text"]) not in have]


def is_notice(text):
    return not text.strip() or bool(NOTICE.match(text))


def hook(data, root=ROOT):
    text = re.sub(r"(?s)<system-reminder>.*?</system-reminder>", "", data.get("prompt") or "").strip()
    if is_notice(text):
        return None
    p = root / INBOX
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
    msgs = messages(root)
    out = ["== 所有者は前にも同じ話をしていないか(自動で探した原文。「初めて聞いた」ように答えない) =="]
    for n in related(text, msgs):
        out.append(f"M{n}「{' / '.join(msgs[n].splitlines())[:170]}」")
    if len(out) == 1:
        out.append("(似た言葉は見つからない。言い方を変えて scripts/memory.py find で探す)")
    ps = [r for r in rows(root, PROMISES) if r["state"] != "済"]
    out.append(f"== 終わっていない事 {len(ps)} 個(docs/PROMISES.csv)。今の段階:{STAGES[stage(root)]} ==")
    out += [line(r) for r in ps]
    out.append("返事の前にする事:今の言葉を owner_messages.txt に原文で足す → docs/OWNER_CHECK.csv に扱いを書く → 頼み・後でなら PROMISES.csv に足す。しないと返事を終われない。")
    return "\n".join(out)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "open"
    if mode == "find":
        msgs = messages()
        for n, t in msgs.items():
            if all(w in t for w in sys.argv[2:]):
                print(f"M{n}「{' / '.join(t.splitlines())[:300]}」")
    elif mode == "open":
        print("\n".join(line(r) for r in rows(ROOT, PROMISES) if r["state"] != "済"))
    elif mode == "check":
        bad = file_problems()
        print("\n".join(bad) or "問題なし")
        return bool(bad)
    elif mode == "hook":
        print(hook(json.load(sys.stdin)) or "")
    elif mode == "stop":
        data = json.load(sys.stdin)
        if data.get("stop_hook_active"):
            return 0
        bad = [f"所有者の言葉を記録していない:「{t[:60]}」" for t in unrecorded()] + file_problems()
        if bad:
            print("忘れない仕組みの点検(所有者 M725):\n" + "\n".join(bad), file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
