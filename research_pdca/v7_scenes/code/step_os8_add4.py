"""実験。観測専用 / 売買未使用。手順OS8 の足し 4: ちょうどの時の扱いと、158 円より上の扱いを v6 の一覧へ足し、平易な紙の言葉の説明を直す(数と意味は変えない)。1 回だけ。勝ち負けは読まない。
python3 -B step_os8_add4.py"""
import csv
import re
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import pandas as pd

H = Path(__file__).resolve().parents[1]; D = H / "draft_count"
rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False, comment="#")
S = "research_pdca/v7_scenes/code/"
AI = "AI の仮"; DOC = "資料"
# (紙の組, 紙の文, 一覧の項目, 中身, 今使っている行, 根拠の書き添え, 普通の言葉, 分け, 資料の引用)
NEW = [
    ("11", "キリ番などの壁までがちょうど普段の値幅の3倍なら、不合格。", "壁までの距離がちょうど3倍の時", "3×ATRより大きい時だけ合格。ちょうど同じは不合格", S + "step_dw6_k10.py:55", "3倍は資料。ちょうどの扱いは資料に無い",
     "壁までの距離がちょうど普段の値幅の3倍の時は、不合格にします。", AI, ""),
    ("11", "急な下げと上げが同じ大きさの時は、急落とする。", "急な下げと上げが同じ大きさの時", "下げが上げ以上なら急落(同じ大きさも急落)", S + "step_tr_k06k01.py:51", "資料に決めは無い",
     "急に下げた幅と上げた幅がまったく同じ時は、急落とみなします。", AI, ""),
    ("資", "円売り(買い)は158円以上で不合格。162円より上も同じ(資料の介入の帯)。", "介入の帯より上の値段", "値段が158.000以上の買いは不合格。上の端は置かず、162より上も不合格", "research_pdca/v7_guard/code/d05_06.py:138", "資料(doctrine_v7 252行目)",
     "ドル円が158円以上の時の買いは不合格です。162円を超えても同じです(資料)。", DOC, "158-162帯 = 介入警戒、162超 = 介入リスク極大。…介入リスク帯ではロング(円売り)を控え"),
]
OLD6 = NEW6 = "線の触れは6時間ぶんで1まとまり(4時間足だけは2本=8時間)。"
# 平易な紙の書き直し(数と意味は変えない)
PLAIN = [
    ("・利確=もうけて終わる値段。損切り=損して終わる値段\n", "・利確=もうけて終わる値段。損切り=損して終わる値段\n・合格・不合格=1つの決まりに当てはまる(合格)か、当てはまらない(不合格)か\n・印を付ける=入るのは止めず、後で分けて見られるように書き残すこと\n・味方・反対=その材料が、入る向き(買いか売り)を後押しするか、逆を向くか\n・線を抜ける=値段が線を越えて、反対側でろうそくが終わること\n・帯=1本の線ではなく、上下に幅を持たせた値段の範囲\n・ひげと実体=ろうそくの細い線の部分がひげ、太い部分(始めと終わりの値段の間)が実体\n・三角・旗=値段の山と谷を2本の線で結んだ時にできる形の名前\n"),
    ("「合図がばらばらなら入らない」とありますが、8つの合図が全部そろわなくても入り、そろったかを書き残すだけにしています。", "「合図がばらばらなら入らない」とあります。今は、8つの合図(買いか売りかを示す印)が全部そろわなくても入り、そろったかどうかを書き残すだけにしています。"),
    ("資料どおり「入らない」にすると:試した1,621場面で、入れる場面が0になります。", "資料どおり、そろわなければ入らないことにすると:試した1,621場面のうち、入れる場面が0になります。"),
    ("(「線を抜けたのが3回未満」に当てはまらない場面が1,191)", "(4つの条件のうち「その線が抜かれたのは3回未満」に当てはまらない場面が1,191)"),
    ("中心の線を抜けるのが2回目かそれより後です。", "その場面で一番もとにする線を抜けるのが、2回目かそれより後です。"),
    ("1本とみなし、一番早く抜けた時刻を使います。", "同じ線とみなし、その中で一番早く抜けた時刻を使います。"),
    ("三角を抜けた時と線の場面が、30分以内で値段も近ければ(普段の値幅の4分の1以内)、同じ1回とします。", "三角の形を抜けた場面と線を抜けた場面が、30分以内に起き、値段も近ければ(普段の値幅の4分の1以内)、同じ1回の機会として数えます。"),
    ("三角や旗は、2本の線が重なっている所が、ろうそく10本以上ある物だけ数えます。", "三角や旗は、2本の線が両方そろっている期間が、ろうそく10本以上ある物だけ数えます。"),
]


def main():
    v6p = D / "ASSUMPTIONS_v6.csv"; head = v6p.read_text(encoding="utf-8").splitlines()[0]; v6 = rd(v6p)
    assert not (v6["item"] == NEW[0][2]).any(), "もう足した"
    for s in [x[1] for x in NEW] + [NEW6]: assert len(s) <= 60 and not re.search(r"K\d|決め\d|追記", s), (len(s), s)
    add = pd.DataFrame([{**dict.fromkeys(v6.columns, ""), "item": it, "value": val, "basis": "ai_assumption" if k == AI else "doctrine", "quote": q, "where_used": w, "比べた列": "数えていない", "出どころ": f"{memo}。今の表が使っている"} for _g, _s, it, val, w, memo, _p, k, q in NEW])
    v6 = pd.concat([v6, add], ignore_index=True)
    v6p.write_text(head + "\n" + v6.to_csv(index=False), encoding="utf-8")

    asm = rd(D / "owner_sheet_v6_assump.csv"); n = int(asm["仮のid"].str.startswith("V").sum())
    ids = [f"V{n + 1 + j:02d}" for j in range(len(NEW))]
    for i, (g, _s, it, val, w, _m, _p, k, q) in zip(ids, NEW): asm.loc[len(asm)] = [i, it, val, g, k, q, w]
    asm.to_csv(D / "owner_sheet_v6_assump.csv", index=False)
    n_all = len(asm); n_ai = int(asm["分け"].str.startswith("AI").sum())

    sheet = (D / "OWNER_SHEET_v6.md").read_text(encoding="utf-8"); lst = (D / "OWNER_SHEET_v6_list.md").read_text(encoding="utf-8")
    assert OLD6 in lst
    old_text = (sheet + lst).splitlines()
    rest = int(re.search(r"全部書きました\((\d+)個\)", sheet)[1]); sheet2 = sheet.replace(f"({rest}個)", f"({rest + len(NEW)}個)")
    L = lst.replace(OLD6, NEW6).splitlines()
    m = re.search(r"仮は(\d+)個で、資料かあなたの言葉で決まる物は(\d+)個、私\(AI\)が決めた物は(\d+)個", lst)
    k = next(i for i, s in enumerate(L) if m[0] in s)
    L[k] = L[k].replace(m[0], f"仮は{n_all}個で、資料かあなたの言葉で決まる物は{n_all - n_ai}個、私(AI)が決めた物は{n_ai}個")
    for group in ("11",):
        a = next(i for i, s in enumerate(L) if s.startswith(group + ". "))
        b = next(i for i in range(a, len(L)) if L[i] == "")
        L[b:b] = ["   ・" + s for g, s, *_x in NEW if g == group]
    last = max(i for i, x in enumerate(L) if x.startswith("資"))
    n0 = int(re.match(r"資(\d+)", L[last])[1])
    L[last + 1:last + 1] = [f"資{n0 + j}. {x[1]}" for j, x in enumerate([x for x in NEW if x[0] == "資"], 1)]
    lst2 = "\n".join(L) + "\n"
    assert len(sheet2) <= 1200
    (D / "OWNER_SHEET_v6.md").write_text(sheet2, encoding="utf-8"); (D / "OWNER_SHEET_v6_list.md").write_text(lst2, encoding="utf-8")

    T = (sheet2 + lst2).splitlines(); mp = rd(D / "owner_sheet_v6_map.csv"); at = 0; got = []
    for r in mp.to_dict("records"):
        s = old_text[int(r["紙の行"]) - 1]; assert s == r["紙の文"]
        s = s.replace(OLD6, NEW6)
        new = s.replace(f"({rest}個)", f"({rest + len(NEW)}個)")
        if m[0] in s: new = L[k]; r["数の出どころ"] = f"n_all={n_all} n_doc={n_all - n_ai} n_ai={n_ai}@owner_sheet_v6_assump.csv"
        if f"({rest}個)" in s: r["数の出どころ"] = f"rest={rest + len(NEW)}@紙の ・ と 資 の行の数"
        at = T.index(new, at); r["紙の行"], r["紙の文"] = str(at + 1), new; got.append(r)
    for g, s, _it, _val, w, *_x in NEW:
        line = next(x for x in T if x.endswith(s))
        got.append(dict(zip(mp.columns, [str(T.index(line) + 1), line, w, "", "", " ".join(re.findall(r"\d[\d.]*", s)), "手で見る", "数は owner_sheet_v6_links.csv で行と比べる"])))
    got.sort(key=lambda r: int(r["紙の行"]))
    pd.DataFrame(got, columns=mp.columns).to_csv(D / "owner_sheet_v6_map.csv", index=False)
    num = rd(D / "owner_sheet_v6_numbers.csv")
    for i, (g, _s, _it, val, w, *_x) in zip(ids, NEW):
        for x in dict.fromkeys(re.findall(r"\d[\d,]*(?:\.\d+)?", val)):
            num.loc[len(num)] = [w, x.replace(",", ""), val[:40], "AI の仮", "", w, i, g]
    num.to_csv(D / "owner_sheet_v6_numbers.csv", index=False)
    plain = (D / "OWNER_SHEET_v6_plain.md").read_text(encoding="utf-8")
    assert f"({rest}個)" in plain
    plain = plain.replace(f"({rest}個)", f"({rest + len(NEW)}個)")
    for a, b in PLAIN: assert plain.count(a) == 1, a; plain = plain.replace(a, b)
    plain += "\n## 付け足し3:ちょうどの時の扱いと、158円より上\n\n" + "".join(f"・{x[6]}\n" for x in NEW)
    (D / "OWNER_SHEET_v6_plain.md").write_text(plain, encoding="utf-8")
    print("一覧", len(v6), "仮の表", n_all, "AI", n_ai, "足した文", len(NEW), "1枚目の字数", len(sheet2))


if __name__ == "__main__":
    main()
