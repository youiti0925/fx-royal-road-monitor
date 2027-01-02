"""実験。観測専用 / 売買未使用。平易な紙を所有者の質問に合わせて並べ直す(前の版は OWNER_SHEET_v6_plain_v1.md)。中身と数は変えない。1 回だけ。
python3 -B step_os8_plain2.py"""
import collections
import re
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "draft_count"
Q = "この数字で 1 回数えてよいですか。"
# 見出し -> 文の始まり(前の版の付け足し 1〜3 の・の文)
GROUPS = [
    ("線", ["値段の差が0.0006円", "線に何度も触れた時", "値段が線から普段の値幅の2倍", "線で値段が止まった", "一瞬だけ長いひげ", "線は、2回以上触れたか"]),
    ("帯", ["線の帯は、4時間"]),
    ("型(山と谷の形)", ["旗の形の棒", "型の点を確かめる時は", "型の点を確かめる時の山と谷", "三角などの型は", "三角や旗は"]),
    ("線を抜ける・抜けた後", ["線を行ったり来たり", "1時間のろうそく4本", "三角の形を抜けた場面", "急に下げた幅"]),
    ("資料にある決まりと、そのちょうどの時", ["線を抜けた後の戻りが1回か2回", "大きい波が半分から", "ドル円が158円以上", "壁までの距離が"]),
]


def main():
    old = (D / "OWNER_SHEET_v6_plain_v1.md").read_text(encoding="utf-8")
    top, extra = old.split("## 付け足し", 1)
    top = top.rstrip()
    assert top.count(Q) == 1 and top.endswith(Q); top = top[:-len(Q)].rstrip()
    ask = next(l for l in top.splitlines() if l.startswith("お願い:"))
    how = ("\n\n「数える」とは:\n見つけた場面の全部に、もし入っていたらどうなったかを1回だけ計算することです。\nどの決まりに当てはまった時に勝つのかを見るためです。\n"
           "全部の場面で売買するという意味ではありません。本当に入る場面は、この後で絞ります。")
    top = top.replace(ask, ask + how)
    m = "(ただし同じ期間は、前の作り方で何度も数えています)。"; assert top.count(m) == 1
    top = top.replace(m, m + "同じ期間を何度も見ているので、今回良い数字が出ても、割り引いて(控えめに)見る必要があります。")
    bullets = [l for l in extra.splitlines() if l.startswith("・")]
    assert len(bullets) == len(set(bullets)), "同じ文が 2 回ある"
    out, used = [top, "", "## 細かい決め方のうち、言葉で書いておく物", "", "「資料」と書いた物と、3番目より後の条件の一部のほかは、私(AI)が決めた数です。"], []
    out[-1] = "「(資料)」と書いた物は資料にある決まりです(「ちょうど」の扱いは私が決めた物もあります)。壁の「3倍」も資料の数で、ちょうどの時の扱いだけ私が決めました。ほかは私(AI)が決めた数で、資料に数はありません。"
    for name, starts in GROUPS:
        out += ["", f"### {name}"]
        for s in starts:
            hit = [b for b in bullets if b[1:].startswith(s)]; assert len(hit) == 1, (s, hit)
            out.append(hit[0]); used.append(hit[0])
    assert sorted(used) == sorted(bullets), set(bullets) - set(used)
    new = "\n".join(out + ["", Q]) + "\n"
    num = lambda t: collections.Counter(re.findall(r"\d[\d,.]*\d|\d", t))
    lost, added = num(old) - num(new), num(new) - num(old)
    assert new.count(Q) == 1
    (D / "OWNER_SHEET_v6_plain.md").write_text(new, encoding="utf-8")
    lp = D / "OWNER_SHEET_v6_list.md"; lst = lp.read_text(encoding="utf-8")
    note = "(注:158円の所は、資料に「158超」と「158-162の帯」の2つの書き方がある。下の端の158を含む読みにした。今の場面の一番高い買いは151.452円なので、どちらでも答えは同じ。)"
    if note not in lst: lp.write_text(lst + note + "\n", encoding="utf-8")
    print("文", len(bullets), "字数", len(new), "消えた数", dict(lost), "増えた数", dict(added))


if __name__ == "__main__":
    main()
