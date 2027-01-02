"""実験。観測専用 / 売買未使用。手順OS8 の足し 2: 照らしで見つかった K23・K38・K39 の 7 件(今の表を作るプログラムが使っている数)を v6 の一覧へ足す。1 回だけ。勝ち負けは読まない。
python3 -B step_os8_add2.py"""
import re
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import pandas as pd

H = Path(__file__).resolve().parents[1]; D = H / "draft_count"
rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False, comment="#")
S = "research_pdca/v7_scenes/code/"
# (紙の組, 紙の文, 一覧の項目, 中身, 今使っている行, 根拠の書き添え, 普通の言葉)
NEW = [
    ("11", "線の帯は4時間足60本・1時間足240本の山谷で作り、3 pips未満は±1.5 pips。", "役割の帯の作り方",
     "直近の4時間足60本と1時間足240本の山谷。普段の値幅の半分以内の先端は同じ帯。幅3pips未満は中心±1.5pips",
     "step_ap_table.py:38,45; step_as_table.py:89", "3回以上などの4条件は資料(K23)にあるが、この数は資料に無い",
     "線の帯は、4時間のろうそく60本と1時間のろうそく240本の折り返しから作り、幅が3 pipsより狭い時は上下1.5 pipsに広げます。"),
    ("11", "値段の差が0.0006円未満の同じ種類の線は、一番早い抜けた時刻を使う。", "同じ抜けとまとめる値段差",
     "値段の差0.0006円未満の同じ種類の行は同じ線として、一番早い抜けた時刻を使う",
     "step_af_table.py:90", "資料に数は無い",
     "値段の差が0.0006円より小さい同じ種類の線は1本とみなし、一番早く抜けた時刻を使います。"),
    ("12", "線の触れは、6時間ぶんでひとまとまりにする(4時間足は2本)。", "線の触れのまとまり",
     "固まりの最初の足から6時間ぶん(15分24本・1時間6本・4時間2本)より後なら新しい固まり",
     "step_af_table.py:28; step_bc2_table.py:46,50", "資料に数は無い",
     "線に何度も触れた時は、6時間ぶんを1回の触れのまとまりにします(4時間のろうそくは2本)。"),
    ("11", "触れの間に離れた幅が普段の値幅の2倍に届かなければ、同じ1回に数える。", "触れを分ける離れ",
     "次の固まりまでの終値が線から普段の値幅の2.0倍以上離れなければ同じ1回",
     "step_bc5_table.py:43; step_bc4_table.py:43", "資料に数は無い",
     "値段が線から普段の値幅の2倍離れないうちは、何度触れても1回と数えます。"),
    ("12", "線の抜けは、2時間以内(15分足8本)の行き来をまとめて1回にする。", "線の抜けの回数のまとめ",
     "側が替わった足は、前に数えた足から2時間ぶん(15分8本・1時間2本・4時間は毎回)より後なら別の1回",
     "step_bc3_table.py:36; step_af_table.py:27", "抜け3回未満は資料(K23)。2時間でまとめる事は資料に無い",
     "線を行ったり来たりした時は、2時間以内の分をまとめて1回の抜けと数えます。"),
    ("13", "旗の柱は、普段の値幅の0.8倍で描く折れ線で、170本前から探す。", "旗の柱の探し方",
     "旗の最初の点より前の一番新しい逆側の点(0.8ATRの折れ線・左右3本・最初の点の170本前の足から)",
     "step_ds_cols.py:94; step_dr_cols.py:107-111", "前のアプリから移した値(AI)。資料・所有者の言葉に数は無い",
     "旗の形の棒の部分は、普段の値幅の0.8倍より大きい折り返しを結んだ線で、170本前から探します。"),
    ("13", "型の点を確かめる折れ線は、普段の値幅の0.8倍以上の動きで描く。", "型の点を照らす骨組みの動きの幅",
     "型の点を照らす骨組み(左右2本)は、値段差が0.8ATR未満の逆向きの点を飛ばす",
     "step_fs4.py:144; ../../wave2/code/old_port.py:138", "前のアプリから移した値(AI)。所有者の「前のアプリも確認して」は数を決めていない",
     "型の点を確かめる時は、普段の値幅の0.8倍より小さい折り返しは数えません。"),
]


def main():
    v6p = D / "ASSUMPTIONS_v6.csv"; head = v6p.read_text(encoding="utf-8").splitlines()[0]; v6 = rd(v6p)
    assert not (v6["item"] == NEW[0][2]).any(), "もう足した"
    where = lambda w: "; ".join(S + x for x in w.split("; "))
    for _g, s, *_x in NEW: assert len(s) <= 60 and not re.search(r"K\d|決め\d|追記", s), (len(s), s)
    add = pd.DataFrame([{**dict.fromkeys(v6.columns, ""), "item": it, "value": val, "basis": "ai_assumption", "where_used": where(w), "比べた列": "数えていない", "出どころ": f"{memo}。今の表(step_tr3_cols / step_fs12_cols)が使っている"} for _g, _s, it, val, w, memo, _p in NEW])
    v6 = pd.concat([v6, add], ignore_index=True)
    v6p.write_text(head + "\n" + v6.to_csv(index=False), encoding="utf-8")

    asm = rd(D / "owner_sheet_v6_assump.csv"); n = int(asm["仮のid"].str.startswith("V").sum())
    ids = [f"V{n + 1 + j:02d}" for j in range(len(NEW))]
    for i, (g, _s, it, val, w, _m, _p) in zip(ids, NEW): asm.loc[len(asm)] = [i, it, val, g, "AI の仮", "", where(w)]
    asm.to_csv(D / "owner_sheet_v6_assump.csv", index=False)
    n_all = len(asm); n_ai = int(asm["分け"].str.startswith("AI").sum())

    sheet = (D / "OWNER_SHEET_v6.md").read_text(encoding="utf-8"); lst = (D / "OWNER_SHEET_v6_list.md").read_text(encoding="utf-8")
    old_text = (sheet + lst).splitlines()
    rest = int(re.search(r"全部書きました\((\d+)個\)", sheet)[1]); sheet2 = sheet.replace(f"({rest}個)", f"({rest + len(NEW)}個)")
    L = lst.splitlines()
    m = re.search(r"仮は(\d+)個で、資料かあなたの言葉で決まる物は(\d+)個、私\(AI\)が決めた物は(\d+)個", lst)
    k = next(i for i, s in enumerate(L) if m[0] in s)
    L[k] = L[k].replace(m[0], f"仮は{n_all}個で、資料かあなたの言葉で決まる物は{n_all - n_ai}個、私(AI)が決めた物は{n_ai}個")
    for group in ("11", "12", "13"):
        a = next(i for i, s in enumerate(L) if s.startswith(group + ". "))
        b = next(i for i in range(a, len(L)) if L[i] == "")
        L[b:b] = ["   ・" + s for g, s, *_x in NEW if g == group]
    lst2 = "\n".join(L) + "\n"
    assert len(sheet2) <= 1200
    (D / "OWNER_SHEET_v6.md").write_text(sheet2, encoding="utf-8"); (D / "OWNER_SHEET_v6_list.md").write_text(lst2, encoding="utf-8")

    T = (sheet2 + lst2).splitlines(); mp = rd(D / "owner_sheet_v6_map.csv"); at = 0; got = []
    for r in mp.to_dict("records"):
        s = old_text[int(r["紙の行"]) - 1]; assert s == r["紙の文"]
        new = s.replace(f"({rest}個)", f"({rest + len(NEW)}個)")
        if m[0] in s: new = L[k]; r["数の出どころ"] = f"n_all={n_all} n_doc={n_all - n_ai} n_ai={n_ai}@owner_sheet_v6_assump.csv"
        if f"({rest}個)" in s: r["数の出どころ"] = f"rest={rest + len(NEW)}@紙の ・ と 資 の行の数"
        at = T.index(new, at); r["紙の行"], r["紙の文"] = str(at + 1), new; got.append(r)
    for g, s, _it, _val, w, *_x in NEW:
        line = "   ・" + s
        got.append(dict(zip(mp.columns, [str(T.index(line) + 1), line, where(w), "", "", " ".join(re.findall(r"\d[\d.]*", s)), "手で見る", "数は owner_sheet_v6_links.csv で行と比べる"])))
    got.sort(key=lambda r: int(r["紙の行"]))
    pd.DataFrame(got, columns=mp.columns).to_csv(D / "owner_sheet_v6_map.csv", index=False)
    num = rd(D / "owner_sheet_v6_numbers.csv")
    for i, (g, _s, _it, val, w, *_x) in zip(ids, NEW):
        for x in dict.fromkeys(re.findall(r"\d[\d,]*(?:\.\d+)?", val)):
            num.loc[len(num)] = [where(w), x.replace(",", ""), val[:40], "AI の仮", "", where(w), i, g]
    num.to_csv(D / "owner_sheet_v6_numbers.csv", index=False)
    plain = (D / "OWNER_SHEET_v6_plain.md").read_text(encoding="utf-8")
    assert f"({rest}個)" in plain
    plain = plain.replace(f"({rest}個)", f"({rest + len(NEW)}個)") + "\n## 付け足し:細かい決め方のうち7つ(普通の言葉。どれも私(AI)が決めた数で、資料に数はありません)\n\n" + "".join(f"・{p}\n" for *_x, p in NEW)
    (D / "OWNER_SHEET_v6_plain.md").write_text(plain, encoding="utf-8")
    print("一覧", len(v6), "仮の表", n_all, "AI", n_ai, "足した文", len(NEW), "1枚目の字数", len(sheet2))


if __name__ == "__main__":
    main()
