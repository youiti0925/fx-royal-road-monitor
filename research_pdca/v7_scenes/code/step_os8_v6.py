"""実験。観測専用 / 売買未使用。手順OS8: v5 の紙と一覧に、後から増えた AI の決めを足して v6 を作る(前の版は読むだけ)。勝ち負けは読まない。
python3 -B step_os8_v6.py"""
import io
import re
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import pandas as pd

H = Path(__file__).resolve().parents[1]; D = H / "draft_count"
rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False, comment="#")
TWO = "TWO_RULES_DECISIONS_BY_DESIGNER.csv"; PRE = "draft_count/PREREG_clean.md"

# 一覧に足す決め: (元の番号, 項目, 中身, 紙の番号)
NEW = [
    (28, "抜けを確かめる足の種類", "5分足だけで見る", "16"),
    (32, "今の値段に使う物", "買値や売値の終値でなく、入る値段を使う(帯の中か外かを見る所)", "11"),
    (34, "流れがはっきりしているか", "場面の足の高安の流れと山谷の形が同じ向き(上か下)なら合格。向きは問わない", "16"),
    (47, "役割が変わった帯の選び方", "重なる帯をまとめず1本ずつ見て、1本でも条件がそろえば合格。代表は入る値段に一番近い帯(同じなら狭い方)", "16"),
    (48, "三角で戻りがまだ無い時の反転の足", "不合格でなく「まだ」にする", "16"),
    (49, "帯の端ちょうどの終値", "小数のまま比べる(整数に直さない)", "11"),
    (50, "帯で止まった回数の数え始め", "使う抜けより前に抜けて戻っていたら、戻りの後から数え直す。2回未満は不合格", "16"),
    (51, "日足の役割が変わった帯", "ほかの足の帯と同じ決まりを全部当てる(足と値幅は日足)", "16"),
    (52, "反転の足の長さの比べ方", "体とひげは0.0001円の整数で比べる", "16"),
    (53, "見る型の選び方", "抜けだけでなく形も合う型を先に選ぶ。終わった三角は先に外す。無ければ今の順", "16"),
    (54, "すぼまる2本の線の中", "型として見ている2本の線がすぼまり、まだ抜けず間に居る時は収束の中と数える", "16"),
    (55, "逆向きの型のまだと不合格", "味方と同じ。まだ抜けていない首の型にも形の条件を当て、抜け失敗は不合格", "16"),
    (56, "割れた帯", "割れたかを先に見て、割れた帯は近い線に入れない。三角の平らな辺の4時間足の山谷は左右5本", "16"),
    (57, "利確の前後の大きい線", "利確の前後3 pipsに、まだ越えられていない1時間足の山谷(左右5本)があっても合格", "16"),
    (60, "収束の中と数える三角", "形が合う三角だけ収束の中と数える", "16"),
    (61, "ちょうどの値段・同じ距離の時", "ちょうど0.001円の差は超えたに数えない。帯が同じ距離なら値段の低い帯を代表にする", "11"),
    (62, "プログラムにだけあった細かい決め", "戻りの先・波の向きと端・日足の波・戻りの取り方・止まったの幅などを文に書き写した(値は変えない。写した中身は1つずつ照らしていない)", "16"),
    (63, "前の抜けを探し始める所", "帯の山谷が確定する前でも、見る本数の初めから探す", "16"),
    (64, "線から離れたを見る足", "確かめた足か後の足の終値が帯の外にある時。戻りはその足より後から数える。無ければまだ", "16"),
    (65, "1回の止まりのまとめ方", "3本より近い触れは1回。切る前の全部の足で一度だけまとめる", "16"),
    (66, "使う抜けを探し始める所", "抜けと抜け返しも、見る本数の初めから探す(入る時刻までの足だけ)", "16"),
    ("A25", "持つ量の上限", "1回に持つ量は元手の25倍まで。抑えない数も横に並べる", "18"),
    ("A4週", "まとめ方(週)", "1週ごとと4週ごとの2通りで見て、まぐれの疑いが強く出る方を使う", "31"),
    ("A20週", "週が少ない時", "週が20に足りない時は、傾きと必要な数を出さない", "31"),
    ("A30回", "年の回数が少ない時", "どちらかの年が30回に足りない時は、傾きと必要な数を出さない", "31"),
]
# 紙に足す文: (紙の番号の組, 文, 元の文書, 中身の番号)
PAPER = [
    ("16", "支えの帯は1本ずつ見て、抜ける前に2回以上止まった物だけ。割れた帯は使わない。", TWO, [47, 50, 56]),
    ("16", "型は形が合う物を先に選ぶ。収束は形の合う三角だけ。三角の戻り前は「まだ」。", TWO, [53, 60, 48]),
    ("16", "抜けの確かめは5分足。利確の前後3 pipsの大きい線も数える。ひげは0.0001円まで比べる。", TWO, [28, 57, 52]),
    ("18", "1回に持つ量は元手の25倍まで。抑えない数も横に並べて出す。", PRE, ["A25"]),
    ("31", "成績のぶれは、1週ごとと4週ごとの2通りで見て、まぐれの疑いが強い方を使う。", PRE, ["A4週"]),
    ("31", "週が20に足りないか、どちらかの年が30回に足りない時は、傾きと必要な数を出さない。", PRE, ["A20週", "A30回"]),
]
PRE_KEY = {"A25": "25 倍", "A4週": "4 週でまとめた確率", "A20週": "回数が足りない時", "A30回": "回数が足りない時"}


def main():
    out_files = [D / f for f in ("ASSUMPTIONS_v6.csv", "OWNER_SHEET_v6.md", "OWNER_SHEET_v6_list.md", "owner_sheet_v6_assump.csv", "owner_sheet_v6_map.csv", "owner_sheet_v6_numbers.csv")]
    assert not any(f.exists() for f in out_files), "v6 がもうある"
    two = pd.read_csv(H / TWO, dtype=str, keep_default_na=False).set_index("番号")
    assert set(two.index) == {str(i) for i in range(1, 67)}
    pre = (H / PRE).read_text(encoding="utf-8").splitlines()
    pre_no = {k: next(i for i, s in enumerate(pre, 1) if w in s) for k, w in PRE_KEY.items()}
    for _, s, _, _ in PAPER: assert len(s) <= 60 and not re.search(r"K\d|決め\d|追記", s), (len(s), s)
    for r in NEW: assert not re.search(r"K\d|決め\d|追記", r[1] + r[2]), r

    # 一覧
    v5 = rd(D / "ASSUMPTIONS_v5.csv"); add = rd(D / "assumptions_add_350.csv"); assert len(add) == 9 and list(add.columns) == list(v5.columns)
    rows = []
    for n, item, val, _ in NEW:
        src = f"{TWO} 番号{n}(状態: {two.at[str(n), '状態'][:20]})" if isinstance(n, int) else f"{PRE}:{pre_no[n]}"
        where = TWO if isinstance(n, int) else f"{PRE}:{pre_no[n]}"
        rows.append(dict(zip(v5.columns, [item, val, "ai_assumption", "", where, "", "数えていない", "", "", src])))
    v6 = pd.concat([v5, add, pd.DataFrame(rows, columns=v5.columns)], ignore_index=True)
    head = (D / "ASSUMPTIONS_v5.csv").read_text(encoding="utf-8").splitlines()[0]; assert head.startswith("#")
    (D / "ASSUMPTIONS_v6.csv").write_text("# 下書き(手順OS8)。v5 の全行 + assumptions_add_350 の 9 行 + 後から増えた決め。勝ち負けは読んでいない。所有者の OK は無い。\n" + v6.to_csv(index=False), encoding="utf-8")

    # 紙の番号つきの仮の表
    asm = rd(D / "owner_sheet_v5_assump.csv")
    add_no = ["16", "16", "17", "17", "17", "17", "11", "11", "11"]       # add350 の 9 行が入る紙の組
    extra = [dict(zip(asm.columns, [f"V{i:02d}", r["item"], r["value"], add_no[i - 1], "AI の仮", "", r["出どころ"]])) for i, r in enumerate(add.to_dict("records"), 1)]
    ids = {}
    for j, ((n, item, val, no), r) in enumerate(zip(NEW, rows), 10):
        ids[n] = f"V{j:02d}"; extra.append(dict(zip(asm.columns, [ids[n], item, val, no, "AI の仮", "", r["where_used"]])))
    asm6 = pd.concat([asm, pd.DataFrame(extra, columns=asm.columns)], ignore_index=True)
    assert asm6["仮のid"].is_unique
    n_all = len(asm6); n_ai = int(asm6["分け"].str.startswith("AI").sum()); n_doc = n_all - n_ai

    # 紙
    sheet = (D / "OWNER_SHEET_v5.md").read_text(encoding="utf-8"); lst = (D / "OWNER_SHEET_v5_list.md").read_text(encoding="utf-8")
    old_rest = int(re.search(r"全部書きました\((\d+)個\)", sheet)[1]); n0 = len((sheet + lst).splitlines())
    sheet6 = sheet.replace("OWNER_SHEET_v5_list.md", "OWNER_SHEET_v6_list.md").replace(f"({old_rest}個)", f"({old_rest + len(PAPER)}個)")
    L = lst.splitlines()
    m = re.search(r"仮は(\d+)個で、資料かあなたの言葉で決まる物は(\d+)個、私\(AI\)が決めた物は(\d+)個", lst)
    k = next(i for i, s in enumerate(L) if m[0] in s)
    L[k] = L[k].replace(m[0], f"仮は{n_all}個で、資料かあなたの言葉で決まる物は{n_doc}個、私(AI)が決めた物は{n_ai}個")
    for group in ("16", "18", "31"):
        a = next(i for i, s in enumerate(L) if s.startswith(group + ". "))
        b = next(i for i in range(a, len(L)) if L[i] == "")
        L[b:b] = ["   ・" + s for g, s, _, _ in PAPER if g == group]
    lst6 = "\n".join(L) + "\n"
    text = sheet6 + lst6
    assert len(text.splitlines()) == n0 + len(PAPER) and len(PAPER) <= 6
    assert len(sheet6) <= 1200 and text.count("この数字で 1 回数えてよいですか。") == 1 and "？" not in text
    (D / "OWNER_SHEET_v6.md").write_text(sheet6, encoding="utf-8"); (D / "OWNER_SHEET_v6_list.md").write_text(lst6, encoding="utf-8")
    asm6.to_csv(D / "owner_sheet_v6_assump.csv", index=False)

    # 対応表(v5 の行は紙の行の番号を振り直す)
    mp = rd(D / "owner_sheet_v5_map.csv"); T = text.splitlines(); old = (sheet + lst).splitlines(); at = 0; got = []
    for r in mp.to_dict("records"):
        s = old[int(r["紙の行"]) - 1]; assert s == r["紙の文"], r["紙の行"]
        new = s.replace("OWNER_SHEET_v5_list.md", "OWNER_SHEET_v6_list.md").replace(f"({old_rest}個)", f"({old_rest + len(PAPER)}個)")
        if m[0] in s:
            new = L[k]; r["数の出どころ"] = f"n_all={n_all} n_doc={n_doc} n_ai={n_ai}@owner_sheet_v6_assump.csv"
        if f"({old_rest}個)" in s: r["数の出どころ"] = f"rest={old_rest + len(PAPER)}@紙の ・ と 資 の行の数"
        at = T.index(new, at); r["紙の行"], r["紙の文"] = str(at + 1), new; got.append(r)
    for g, s, doc, ns in PAPER:
        line = "   ・" + s
        where = f"{doc}:番号{'・'.join(map(str, ns))}" if doc == TWO else f"{doc}:{pre_no[ns[0]]}"
        got.append(dict(zip(mp.columns, [str(T.index(line) + 1), line, where, "", "", " ".join(re.findall(r"\d[\d.]*", s)), "手で見る", "プログラムの行は結んでいない"])))
    got.sort(key=lambda r: int(r["紙の行"]))
    pd.DataFrame(got, columns=mp.columns).to_csv(D / "owner_sheet_v6_map.csv", index=False)

    # 数の表
    num = rd(D / "owner_sheet_v5_numbers.csv"); more = []
    for (n, item, val, no), r in zip(NEW, rows):
        for x in dict.fromkeys(re.findall(r"\d+(?:\.\d+)?", val) or ["(選び方)"]):
            src = f"{TWO}:番号{n}" if isinstance(n, int) else f"{PRE}:{pre_no[n]}"
            more.append(dict(zip(num.columns, [src, x, val[:40], "AI の仮", "", r["where_used"], ids[n], no])))
    for i, r in enumerate(add.to_dict("records"), 1):
        for x in dict.fromkeys(re.findall(r"\d+(?:\.\d+)?", r["value"]) or ["(選び方)"]):
            more.append(dict(zip(num.columns, [f"draft_count/assumptions_add_350.csv:{i}", x, r["value"][:40], "AI の仮", "", r["出どころ"], f"V{i:02d}", add_no[i - 1]])))
    pd.concat([num, pd.DataFrame(more, columns=num.columns)], ignore_index=True).to_csv(D / "owner_sheet_v6_numbers.csv", index=False)
    print("一覧", len(v5), "->", len(v6), "| 仮の表", len(asm), "->", n_all, "AI", n_ai, "| 紙の行", n0, "->", len(text.splitlines()), "| 1枚目の字数", len(sheet6), "| 足した文の長さ", [len(p[1]) for p in PAPER])


if __name__ == "__main__":
    main()
