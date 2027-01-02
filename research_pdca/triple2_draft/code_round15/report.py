"""round15: features.md と docs/research/round15/index.html を作る。数は features.csv / rank.csv / all13.csv から。"""
import html
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd
from analyze import OUT, apply, tally
from check import FOUR, TWO

PAGE = Path(__file__).resolve().parents[3] / "docs/research/round15/index_features.html"
d = pd.read_csv(OUT / "features.csv", encoding="utf-8-sig")
al = pd.read_csv(OUT / "all13.csv", encoding="utf-8-sig")
u = d[d.used].reset_index(drop=True)
rank = pd.read_csv(OUT / "rank.csv", encoding="utf-8-sig")


def num(x):
    return f"{x:.0f}" if abs(x) >= 20 else f"{x:.2f}".rstrip("0").rstrip(".") or "0"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def keepdrop(rs, s):
    t = tally(s, apply(s, rs))
    g, m, b = t["まとも"], t["あやしい"], t["おかしい"]
    return [f"{g[0]} / {g[1]}", f"{b[1] - b[0]} / {b[1]}", f"{m[1] - m[0]} / {m[1]}"]


def scenes(rs):
    out = []
    for lad, name in (("L0", "4時間足の組"), ("L1", "1時間足の組"), ("L3", "15分足の組")):
        a = al[al.ladder == lad].reset_index(drop=True)
        out.append([name, a.scene.nunique(), a[apply(a, rs)].scene.nunique()])
    return out


rank_rows = []
for n, r in enumerate(rank.itertuples(), 1):
    note = "" if r.same_way else "(理由と逆向き。当てにしない)"
    if r.feature == "mid_higher_low":
        cond = "切り上がっている"
    else:
        thr = str(int(r.thr) + 1) if "bars" in r.feature else num(r.thr)     # 本数は整数(26.5 以上 = 27 以上)
        cond = f"{thr} {r.dir}{note}"
    rank_rows.append([n, r.name, num(r.med_good), num(r.med_bad), cond, f"{r.keep_good} / {r.n_good}", f"{r.drop_bad} / {r.n_bad}"])
RANK = (["順", "測った物", "まともの真ん中", "おかしいの真ん中", "1本の線で分けるなら(残す方)", "まともが残る", "おかしいが落ちる"], rank_rows)

four_names = ["底(天井)の足から、入る足まで 27 本以上", "底へ向かう動き(直前の中くらい足12本の値幅)が、ふだんの1本の 12 倍以下",
              "戻りの最後の動きで、1本が占める割合が 85% 以下", "戻りの深さが 73.5% 以下"]
two_names = ["底(天井)の足から、入る足まで 27 本以上", "底へ向かう動き(直前の中くらい足6本の値幅)が、ふだんの1本の 5.7 倍以下"]
prop = [["条件1つ(本数 27 以上)"] + keepdrop(FOUR[:1], u), ["条件2つ"] + keepdrop(TWO, u), ["条件4つ"] + keepdrop(FOUR, u)]
PROP = (["組み合わせ", "まともが残る", "おかしいが落ちる", "あやしいが落ちる"], prop)
ALLROWS = (PROP[0], [["条件1つ"] + keepdrop(FOUR[:1], d), ["条件2つ"] + keepdrop(TWO, d), ["条件4つ"] + keepdrop(FOUR, d)])
SC = (["組", "13回目の場面", "4つを通る場面"], scenes(FOUR))
depth = []
for g in ("端に触れただけ", "38.2-50", "50-61.8", "61.8超"):
    s = u[u.depth_group == g]
    depth.append([g] + [int((s.verdict == v).sum()) for v in ("まとも", "あやしい", "おかしい")])
DEPTH = (["戻りの深さ(%)", "まとも", "あやしい", "おかしい"], depth)
hl = [[lab] + [f"{int(((u.verdict == v) & (u.mid_higher_low == x)).sum())}" for v in ("まとも", "あやしい", "おかしい")]
      for x, lab in ((1, "切り上がっていた"), (0, "まだだった"))]
HL = (["中くらいの足の安値(売りは高値の切り下げ)", "まとも", "あやしい", "おかしい"], hl)

HEAD = """# 15 回目: まともに見える入りは、形の何が違うか

勝ち負けは計算していません。判断の時より後の足は使っていません。所有者は未確認です。
「まとも・あやしい・おかしい」は **AI の点検役の目** です。所有者の目ではありません。"""

FIRST = f"""## 数字を先に

- 目の判定は 126 件。同じ入りが2回見られた物を1つにすると **100 件**(まとも 27、あやしい 46、おかしい 27)。
- 一番よく分かれたのは **待った長さ**。「底(天井)を付けてから何本で入ったか」は、まともの真ん中が 39 本、おかしいが 15 本。
- 「27 本以上」の条件1つだけで、まとも 27 件中 24 件が残り、おかしい 27 件中 23 件が落ちます。
- 条件を4つ重ねると、まとも 23 / 27 が残り、おかしい 27 / 27 が落ちます。あやしいは 46 件中 20 件が残ります。
- **この「全部落ちる」は、出来すぎです。** 同じ 54 件に合わせて線を選んだからです。判定をでたらめに入れ替えても、同じ選び方で、おかしい役が真ん中で 19 / 27、多い時は 25 / 27 落ちました。
- 1件ずつ抜いて、残りで線を選び直して確かめると、まともは 17 / 27 しか残りません(おかしいは 24 / 27 落ちる)。**新しい場面では、上の数より悪くなります。**"""

PROPTXT = "4つ:\n\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(four_names, 1)) + "\n\n2つだけ(これでも近い結果):\n\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(two_names, 1))

WARN = """- 本当に効いているのは1つ目(待った本数)だけです。2〜4つ目は、1つでそれぞれ数件を落とすだけで、数字(12・85%・73.5%)はこの 54 件に合わせた物です。資料の根拠はありません。**AI の仮定です。**
- 27 本は、4時間足の組では約7時間、1時間足の組では約2時間、15分足の組では約30分です。
- 点検役は理由に「止まった時間が短い」とよく書いていました。だから時間で分かれるのは、ある程度当たり前です。所有者が同じ見方かは、分かりません。
- 12 回目の目は甘く、13・14 回目の目はきびしいです。同じ入りで判定が違う物が 5 件ありました(後の回の判定を使いました)。
- 13 回目と 14 回目の目は、同じ AI の流れで、前の判定に合わせた所があります。別々の確かめではありません。"""

NOSEP = """- ひげの長さ、入る値段とネックの遠さ、週の始まりからの時間、波の端からの日数は、1本の線ではほとんど分かれませんでした。
- 理由に書かれていた「ひげ」「ネックから遠い」「週明け」は、場面を1つずつ見れば当たっていても、数の線1本では分けられません。
- 「中くらいの足の安値が切り上がった」は、おかしい物にはほとんど無い(2 / 27)。でも、まともの半分(14 / 27)にもありません。必ずの条件にすると、まともが半分消えます。"""

HOW = """## 測り方(短く)

- 対象: ドル円の1分足から作った足(2022年1月〜2025年6月)。どの値も、入ると決めた足までで計算。
- 「ふだんの1本の値幅」は、直前の14本の値幅の平均の取り方(これまでの回と同じ)。
- 「戻りの最後の動き」は、底の手前の、中くらいの足の一番新しい山(左右3本)から底まで。山が無ければ大きい波の端から。
- 「形の長さ」は、1回目の底の足から入る足まで。12 回目の場面の表には1回目の底が無いので空欄。
- 「まっすぐさ」の本数 3・6・12 は AI が決めた物です。
- 表の「真ん中」は中央の値。線はまともと おかしい だけで選び、あやしいは数えるだけにしました。"""

READ = """## 読んだ物・読んでいない物

- 読んだ: 作業の決まり、失敗の記録、13・14 回目のまとめ、12・13・14 回目の目の判定(全部)、入る所の調べのまとめ(頭の数行だけ。ほとんど読んでいない)、14 回目の入りを決めるコード(全部)、14 回目の数えるコード(前半)。
- 読んでいない: 絵(今回は1枚も開いていない)、所有者の決定の記録、資料の必須項目の一覧、所有者の資料そのもの、元のスライド 2 つ。**元の教材は未読。**"""

md = "\n\n".join([
    HEAD, FIRST,
    "## 案(条件は多くて4つ)\n\n" + PROPTXT, "同じ入りを1つにした 100 件:\n\n" + table(*PROP), "126 件のまま数えた場合:\n\n" + table(*ALLROWS),
    "13 回目の場面の全部(判定の無い物も含む)に4つを当てると、残る数:\n\n" + table(*SC),
    "### 気を付けること\n\n" + WARN,
    "## 測った物を、分かれ方の良い順に\n\n" + table(*RANK) + "\n\n順は「まともが残る割合」と「おかしいが落ちる割合」の平均です。126 件のままでも、上の3つの顔ぶれは同じでした(順は少し入れ替わります)。",
    "### 分かれなかった物\n\n" + NOSEP,
    "## 戻りの深さ(件)\n\n" + table(*DEPTH), "## 中くらいの足の向き(件)\n\n" + table(*HL),
    HOW, READ, "1件ずつの値は `features.csv`(`used` が True の行が 100 件)。コードは `code_round15/`。"]) + "\n"
(OUT / "features.md").write_text(md, encoding="utf-8")


def inline(s):
    s = html.escape(s)
    parts = s.split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))


def to_html(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        x = lines[i]
        if x.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append([c.strip() for c in lines[i].strip("|").split("|")]); i += 1
            rows = ["<tr>" + "".join(f"<th>{inline(c)}</th>" for c in block[0]) + "</tr>"]
            rows += ["<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in block[2:]]
            out.append('<div class="t"><table>' + "".join(rows) + "</table></div>")
            continue
        if x.startswith("#"):
            n = len(x) - len(x.lstrip("#"))
            out.append(f"<h{n}>{inline(x[n:].strip())}</h{n}>")
        elif x.startswith("- ") or x[:3] in ("1. ", "2. ", "3. ", "4. "):
            out.append(f"<p class='li'>{inline(x[2:] if x.startswith('- ') else x)}</p>")
        elif x:
            out.append(f"<p>{inline(x.replace('`', ''))}</p>")
        i += 1
    return "\n".join(out)


PAGE.parent.mkdir(parents=True, exist_ok=True)
body = to_html(md.split("1件ずつの値は")[0])
PAGE.write_text(f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>15回目: まともな入りの形</title>
<style>body{{font-family:sans-serif;max-width:860px;margin:0 auto;padding:12px;line-height:1.7}}
.t{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px}}td,th{{border:1px solid #999;padding:3px 8px;text-align:left}}
p.li{{margin:4px 0 4px 1em}}h1{{font-size:21px}}h2{{font-size:18px}}</style></head><body>
{body}
</body></html>
""", encoding="utf-8")
print(md)
