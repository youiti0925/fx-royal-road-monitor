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
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = "research_pdca/materials/owner_messages.txt"
PROMISES = "docs/PROMISES.csv"      # 頼まれた事・後でやる事
RULES = "research_pdca/materials/OWNER_TRADE_RULES.md"
RULE_STATUS = "docs/RULE_STATUS.csv"  # 売買の決まりが、今の作りに入っているか
CHECK = "docs/OWNER_CHECK.csv"      # 所有者の言葉 1 つごとの扱い(M725 から)
STAGE = "docs/STAGE.txt"            # 今の段階(下の STAGES の名前)
HANDOFF = "docs/HANDOFF.md"
DEFECTS = "docs/research/DEFECTS.csv"
INBOX = ".claude/state/inbox.jsonl"  # git に入れない控え
STOPS = ".claude/state/stops"       # この返事で止めた回数
FIRST = 725
HANDOFF_MAX = 9000
STAGES = ["45項目を直す", "見て数える", "負けを調べる", "勢いの降り方", "王道の後", "取引の準備"]
STATES = ("後で", "中", "未", "答え待ち", "止めている", "済")
RULE_STATES = ("入っている", "一部", "無い", "未確認", "進め方")
MAX_STOPS = 3                       # 返事 1 回で止める回数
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
    "嘘": "嘘|うそ|約束", "PC": "(?i:pc)|パソコン|取引|注文", "調査": "調べ|調査|(?i:youtube)", "後で": "後から|あとから|後でいい|なってから|なった後", "意味": "意味|どういう|？？|(わか|分か)(ん|ら|り)|理解",
    "仕組み": "仕組み|対策|原因", "理由": "理由|根拠|なんで|なぜ|証明|理屈", "状況": "状況|どうなっ|現状|報告|何してる|なにしてる|進んで|結果",
    "儲け": "儲|利益|稼|pips|円", "データ": "データ|期間|年分|半年|一年|1年", "決めて": "意思|どう思|決め|任せ", "確認": "確認|確かめ|見本|サンプル|自分で見|見てる",
    "資料": "資料|教材|ﾊﾟﾜﾎﾟ|パワポ|pptx|PDF", "大きい波": "大きい(の|波|攻)|小さい(の|波)|週一|週3", "捨てた": "捨て|無断|消し|消す|外し|やめ",
    "逆": "逆", "レンジ": "レンジ|横ばい", "負け": "負け|勝ち|勝て", "返事": "返事|聞いてる|おい|^？", "説明": "見づら|わかりやす|ずらずら|表(って|で)|具体的|文字",
    "王道": "王道|テクニカル", "新しい事": "新しい|いろんな|他に|先入観|別の入り方", "PDCA": "(?i:pdca)", "予定": "スケジュール|計画|段階"}


# どの話にも付く言葉。中身の話(勢い・損切りなど)を押し出さないよう軽く見る
LIGHT = {"理由", "状況", "確認", "意味", "止まるな", "不具合", "忘れ", "負け", "決めて", "返事", "説明", "データ", "儲け"}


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


def grams(s):
    s = re.sub(r"[\s、。？！?!「」・/（）()]+", "", s.lower())
    return [s[i:i + 2] for i in range(len(s) - 1)]


def alike(query, msgs):
    """字の並びの近さ(0〜1)。話の言葉の表に無い言い方のため。"""
    gs = {n: Counter(grams(t)) for n, t in msgs.items()}
    df = Counter(x for g in gs.values() for x in g)
    def vec(c):
        v = {x: k * math.log((1 + len(msgs)) / (1 + df[x])) for x, k in c.items()}
        size = math.sqrt(sum(a * a for a in v.values())) or 1
        return {x: a / size for x, a in v.items()}
    q = vec(Counter(grams(query)))
    return {n: sum(a * q.get(x, 0) for x, a in vec(g).items()) for n, g in gs.items()}


def related(query, msgs, top=8):
    """同じ話をしている昔の言葉。珍しい話・重なる話が多いほど上。同点は新しい方。"""
    tp, wd = {n: topics(t) for n, t in msgs.items()}, {n: words(t) for n, t in msgs.items()}
    def rare(table, x):
        return math.log(len(msgs) / (1 + sum(x in v for v in table.values())))
    qt, qw = topics(query), words(query)
    wt, ww = {x: rare(tp, x) * (0.4 if x in LIGHT else 1) for x in qt}, {x: rare(wd, x) for x in qw}
    near = alike(query, msgs)
    got = []
    for n in msgs:
        if flat(msgs[n]) == flat(query):
            continue
        score = sum(wt[x] for x in qt & tp[n]) + 0.25 * sum(ww[x] for x in qw & wd[n]) + 6 * near[n]
        if qt & tp[n] or near[n] >= 0.12:
            got.append((round(score / (1 + 0.1 * len(tp[n] - qt)), 2), n))
    out, seen = [], set()
    for _, n in sorted(got, reverse=True):
        if flat(msgs[n]) not in seen:            # 同じ短い言葉は新しい 1 つだけ
            seen.add(flat(msgs[n]))
            out.append(n)
    return out[:top]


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
        b = c["before"].strip() if c else ""
        if c and n > FIRST and b != "なし" and not (re.findall(r"M(\d+)", b) and all(int(x) in msgs and int(x) < n for x in re.findall(r"M(\d+)", b))):
            out.append(f"M{n}: 前の同じ話(before)を書いていない。出てきた昔の言葉を読んで M 番号を書く。無ければ「なし」。")
    out += rule_problems(root, ps)
    d = root / DEFECTS
    if now == 0 and d.exists() and not re.search(r",open\s*$", d.read_text(encoding="utf-8"), re.M):
        out.append(f"不具合が 0 になった。{STAGE} を次の段階へ進める。")
    h = root / HANDOFF
    if h.exists() and len(h.read_text(encoding="utf-8")) > HANDOFF_MAX:
        out.append(f"{HANDOFF} が {HANDOFF_MAX} 字を超えた。足さずに書き直す(古い事は HANDOFF_OLD.md へ)。")
    return out


def rule_problems(root, ps):
    """記録はあるのに作りに入っていない決まりを、隠れさせない。"""
    p = root / RULES
    if not p.exists():
        return []
    want = {int(x) for x in re.findall(r"(?m)^(\d+)\. ", p.read_text(encoding="utf-8"))}
    have = {int(r["rule"]): r for r in rows(root, RULE_STATUS)}
    live = {r["id"] for r in ps if r["state"] != "済"}
    out = [f"決まり {n}: {RULE_STATUS} に、作りに入っているかを書いていない。" for n in sorted(want - set(have))]
    for n, r in sorted(have.items()):
        if r["state"] not in RULE_STATES:
            out.append(f"決まり {n}: state が決めた名前でない。")
        if r["state"] in ("一部", "無い", "未確認") and r["promise"] not in live:
            out.append(f"決まり {n}: 作りに全部は入っていないのに、終わっていない事の一覧に無い。")
        if r["state"] == "入っている" and not (root / r["proof"].split(" ")[0]).exists():
            out.append(f"決まり {n}: 入っている証拠のファイルが無い。")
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
    (root / STOPS).write_text("0")
    msgs = messages(root)
    out = ["== 所有者は前にも同じ話をしていないか(自動で探した原文。「初めて聞いた」ように答えない) =="]
    for n in related(text, msgs):
        out.append(f"M{n}「{' / '.join(msgs[n].splitlines())[:170]}」")
    if len(out) == 1:
        out.append("(似た言葉は見つからない。言い方を変えて scripts/memory.py find で探す)")
    ps = [r for r in rows(root, PROMISES) if r["state"] != "済"]
    qt = topics(text)
    now = [r for r in ps if r["state"] in ("中", "未", "答え待ち")]
    same = [r for r in ps if r not in now and qt & topics(r["what"] + r["quote"])]
    out.append(f"== 終わっていない事 {len(ps)} 個のうち、今の物と、この話に近い物(全部は memory.py open)。今の段階:{STAGES[stage(root)]} ==")
    out += [line(r) for r in now + same]
    rules = dict(re.findall(r"(?m)^(\d+)\. (.*)", (root / RULES).read_text(encoding="utf-8"))) if (root / RULES).exists() else {}
    gap = [r for r in rows(root, RULE_STATUS) if r["state"] in ("一部", "無い", "未確認")]
    out.append(f"== 売買の決まり {len(rules)} 個のうち、今の作りに全部は入っていない物 {len(gap)} 個。この話に近い物 ==")
    out += [f"決まり {r['rule']} [{r['state']}] {r['proof']}({r['promise']})" for r in gap if qt & topics(rules.get(r["rule"], ""))]
    out.append("返事の前にする事:今の言葉を owner_messages.txt に原文で足す → docs/OWNER_CHECK.csv に扱いと、前の同じ話の番号(before)を書く → 頼み・後でなら PROMISES.csv に足す。しないと返事を終われない。")
    return "\n".join(out)


def stop(data, root=ROOT):
    """直るまで止める。ただし 3 回まで(直せない時に止まり続けないため)。"""
    c = root / STOPS
    n = int(c.read_text() or 0) if c.exists() and data.get("stop_hook_active") else 0
    bad = [f"所有者の言葉を記録していない:「{t[:60]}」" for t in unrecorded(root)] + file_problems(root)
    if not bad or n >= MAX_STOPS:
        return 0
    c.parent.mkdir(parents=True, exist_ok=True)
    c.write_text(str(n + 1))
    print("忘れない仕組みの点検(所有者 M725):\n" + "\n".join(bad), file=sys.stderr)
    return 2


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
        return stop(json.load(sys.stdin))
    return 0


if __name__ == "__main__":
    sys.exit(main())
