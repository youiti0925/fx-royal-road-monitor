"""実験。観測専用 / 売買未使用。手順OS8 の足し: v6 の細かい一覧(紙の番号の組)に、文が無かった番号と決め 67・PREREG_ROYAL1 の追記 27 を足す。1 回だけ。勝ち負けは読まない。
python3 -B step_os8_add.py"""
import re
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import pandas as pd

H = Path(__file__).resolve().parents[1]; D = H / "draft_count"
rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False, comment="#")
TWO = "TWO_RULES_DECISIONS_BY_DESIGNER.csv"; ROYAL = "PREREG_ROYAL1.md"
# (番号, 紙の組, 文)
LINES = [
    (18, "11", "斜めの線の近さは、今の足の終値でなく、入る値段から測る。"),
    (32, "11", "帯の中か外かを見る「今の値段」は、入る値段を使う。"),
    (49, "11", "帯の端ちょうどの終値は、丸めずに小数のまま比べる。"),
    (58, "11", "隣り合う2本の足の山谷は、1回の触れと数える。"),
    (61, "11", "0.001円ちょうどの差は超えたにしない。同じ距離の帯は値段の低い方。"),
    (34, "16", "流れが明確かは、流れと山谷の形が同じ向きなら合格。向きは問わない。"),
    (51, "16", "日足の役割が変わった帯にも、ほかの足の帯と同じ決まりを全部当てる。"),
    (62, "16", "プログラムにだけあった細かい決めは、文に書き写した(値は変えない)。"),
    (63, "16", "帯の前の抜けは、帯の山谷が決まる前も含め、見る本数の初めから探す。"),
    (64, "16", "線から離れたは、確かめた足か後の足が、帯の外で閉じた時。"),
    (65, "16", "止まりは3本より近い触れを1回とし、切る前の足で一度だけまとめる。"),
    (66, "16", "使う抜けも、見る本数の初めから探す(入る時刻までの足だけ)。"),
    ("add9", "16", "抜けた後、帯の外で1本閉じれば離れたと数える(離れた幅は問わない)。"),
    (67, "16", "場面の足が2つある時は、使う線の足1つで帯の幅も戻りの深さも測る。"),
    ("add4", "17", "中央銀行は、米の利上げは円安、日銀の引き締めは円高と読む。"),
    ("A27", "31", "比べる形も、日ごとと4週ごとの大きい方で出し、回数が足りなければ出さない。"),
]
NONUM = {18: "測り始める所の選び方だけ", 32: "使う値段の選び方だけ", 34: "合格にする形の選び方だけ", 49: "比べ方の選び方だけ", 51: "ほかの帯の決まりをそのまま当てる",
         62: "コードの中身を文に写すだけで値は変えない", 63: "探し始める所の選び方だけ", 64: "どの足で見るかの選び方だけ", 66: "探し始める所の選び方だけ",
         67: "どの足の幅を使うかの選び方だけ", "add4": "向きの読み方。20日は別の行にある", "add9": "幅の数字を足さないという決め", "A27": "数は前の決まりと同じ(下の行にある)"}


def main():
    v6p = D / "ASSUMPTIONS_v6.csv"; head = v6p.read_text(encoding="utf-8").splitlines()[0]; v6 = rd(v6p)
    assert "数の印" not in v6.columns, "もう足した"
    two = pd.read_csv(H / TWO, dtype=str, keep_default_na=False).set_index("番号")
    royal = (H / ROYAL).read_text(encoding="utf-8").splitlines()
    at27 = next(i for i, s in enumerate(royal, 1) if s.startswith("## 追記 27"))
    for _, _, s in LINES: assert len(s) <= 60 and not re.search(r"K\d|決め\d|追記", s), (len(s), s)
    new_rows = [
        ("場面の足が2つある時の普段の幅", "使う線の足1つだけを、帯の幅・反転の足・戻りの深さで使う", TWO, f"{TWO} 番号67(状態: {two.at['67', '状態']})"),
        ("比べる形の確率と幅の出し方", "選び直し10,000回・種20270102・両側。日ごとと4週ごとの確率は大きい方、90%の幅は広い方。確かめる年が20週か30回に足りなければ出さない。4つの比べは数の分だけ厳しくした5%", f"{ROYAL}:{at27}", f"{ROYAL} 追記27"),
    ]
    add = pd.DataFrame([dict(zip(v6.columns, [a, b, "ai_assumption", "", c, "", "数えていない", "", "", d])) for a, b, c, d in new_rows])
    v6 = pd.concat([v6, add], ignore_index=True)
    # 追記 27 と同じ数の行には、場所だけ足す
    same = v6["item"].isin(["選び直しの回数と幅", "まとめ方(週)", "週が少ない時", "年の回数が少ない時"]); assert int(same.sum()) == 4, int(same.sum())
    v6.loc[same, "出どころ"] = v6.loc[same, "出どころ"] + f" / {ROYAL}:{at27}(追記27 でも同じ数)"
    # 数の印
    items = {18: "近さの測り方・急な値動き・使う日", 32: "今の値段に使う物", 34: "流れがはっきりしているか", 49: "帯の端ちょうどの終値", 51: "日足の役割が変わった帯", 62: "プログラムにだけあった細かい決め",
             63: "前の抜けを探し始める所", 64: "線から離れたを見る足", 66: "使う抜けを探し始める所", 67: "場面の足が2つある時の普段の幅", "A27": "比べる形の確率と幅の出し方"}
    add350 = rd(D / "assumptions_add_350.csv")
    items |= {"add4": add350.iloc[3]["item"], "add9": add350.iloc[8]["item"]}
    v6["数の印"] = ""
    for k, why in NONUM.items():
        m = v6["item"] == items[k]; assert m.sum() >= 1, (k, items[k])
        v6.loc[m, "数の印"] = (v6.loc[m, "数の印"] + (" / " if k == 18 else "") + ("斜めの線の近さは" if k == 18 else "") + f"数なし: {why}").str.strip()
    v6p.write_text(head + "\n" + v6.to_csv(index=False), encoding="utf-8")

    asm = rd(D / "owner_sheet_v6_assump.csv"); n = int(asm["仮のid"].str.startswith("V").sum())
    ids = [f"V{n + 1:02d}", f"V{n + 2:02d}"]
    for i, (a, b, c, _d), no in zip(ids, new_rows, ["16", "31"]):
        asm.loc[len(asm)] = [i, a, b, no, "AI の仮", "", c]
    asm.to_csv(D / "owner_sheet_v6_assump.csv", index=False)
    n_all = len(asm); n_ai = int(asm["分け"].str.startswith("AI").sum())

    sheet = (D / "OWNER_SHEET_v6.md").read_text(encoding="utf-8"); lst = (D / "OWNER_SHEET_v6_list.md").read_text(encoding="utf-8")
    old_text = (sheet + lst).splitlines()
    rest = int(re.search(r"全部書きました\((\d+)個\)", sheet)[1]); sheet2 = sheet.replace(f"({rest}個)", f"({rest + len(LINES)}個)")
    L = lst.splitlines()
    m = re.search(r"仮は(\d+)個で、資料かあなたの言葉で決まる物は(\d+)個、私\(AI\)が決めた物は(\d+)個", lst)
    k = next(i for i, s in enumerate(L) if m[0] in s)
    L[k] = L[k].replace(m[0], f"仮は{n_all}個で、資料かあなたの言葉で決まる物は{n_all - n_ai}個、私(AI)が決めた物は{n_ai}個")
    for group in ("11", "16", "17", "31"):
        a = next(i for i, s in enumerate(L) if s.startswith(group + ". "))
        b = next(i for i in range(a, len(L)) if L[i] == "")
        L[b:b] = ["   ・" + s for _, g, s in LINES if g == group]
    lst2 = "\n".join(L) + "\n"
    assert len(sheet2) <= 1200
    (D / "OWNER_SHEET_v6.md").write_text(sheet2, encoding="utf-8"); (D / "OWNER_SHEET_v6_list.md").write_text(lst2, encoding="utf-8")

    T = (sheet2 + lst2).splitlines(); mp = rd(D / "owner_sheet_v6_map.csv"); at = 0; got = []
    for r in mp.to_dict("records"):
        s = old_text[int(r["紙の行"]) - 1]; assert s == r["紙の文"]
        new = s.replace(f"({rest}個)", f"({rest + len(LINES)}個)")
        if m[0] in s: new = L[k]; r["数の出どころ"] = f"n_all={n_all} n_doc={n_all - n_ai} n_ai={n_ai}@owner_sheet_v6_assump.csv"
        if f"({rest}個)" in s: r["数の出どころ"] = f"rest={rest + len(LINES)}@紙の ・ と 資 の行の数"
        at = T.index(new, at); r["紙の行"], r["紙の文"] = str(at + 1), new; got.append(r)
    for key, g, s in LINES:
        line = "   ・" + s
        src = f"{ROYAL}:{at27}" if key == "A27" else f"draft_count/assumptions_add_350.csv:{key[3:]}" if str(key).startswith("add") else f"{TWO}:番号{key}"
        got.append(dict(zip(mp.columns, [str(T.index(line) + 1), line, src, "", "", " ".join(re.findall(r"\d[\d.]*", s)), "手で見る", "数は owner_sheet_v6_links.csv で行と比べる(数の無い文は比べない)"])))
    got.sort(key=lambda r: int(r["紙の行"]))
    pd.DataFrame(got, columns=mp.columns).to_csv(D / "owner_sheet_v6_map.csv", index=False)
    num = rd(D / "owner_sheet_v6_numbers.csv")
    for i, (a, b, c, d), no in zip(ids, new_rows, ["16", "31"]):
        for x in dict.fromkeys(re.findall(r"\d[\d,]*(?:\.\d+)?", b) or ["(選び方)"]):
            num.loc[len(num)] = [c, x.replace(",", ""), b[:40], "AI の仮", "", c, i, no]
    num.to_csv(D / "owner_sheet_v6_numbers.csv", index=False)
    print("一覧", len(v6), "仮の表", n_all, "AI", n_ai, "足した文", len(LINES), "1枚目の字数", len(sheet2), "数なしの行", int((v6["数の印"] != "").sum()))


if __name__ == "__main__":
    main()
