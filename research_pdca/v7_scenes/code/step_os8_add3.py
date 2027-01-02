"""実験。観測専用 / 売買未使用。手順OS8 の足し 3: 数+何の数かの組の照らしで抜けていた物を v6 の一覧へ足し、触れのまとまりの文に 4時間足の事を書く。1 回だけ。勝ち負けは読まない。
python3 -B step_os8_add3.py"""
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
    ("14", "型の山谷は、5本の中の高安の差が普段の値幅の0.3倍以上の物だけ。", "型の点を照らす骨組みの目立ち",
     "5本の中の最安(高)値との差(目立ち)が0.3ATR以上の山谷だけ。窓は型の点の一番古い足の20本前から", S + "step_fb5.py:36; research_pdca/wave2/code/old_port.py:56,72", "前のアプリから移した値",
     "型の点を確かめる時の山と谷は、まわり5本の中で、普段の値幅の0.3倍より目立つ物だけを使います。", AI, ""),
    ("11", "線で止まったと数えるのは、普段の値幅の0.5倍以上戻った時。", "線で止まったと数える戻りの幅", "固まりの前後で線から普段の値幅の0.5倍以上の戻り(need=0.5×ATR)", S + "step_bc2_table.py:29", "資料に数は無い",
     "線で値段が止まったと数えるのは、普段の値幅の半分(0.5倍)以上はね返った時です。", AI, ""),
    ("11", "一瞬のひげ1本が線を普段の値幅の1.0倍より超えた触れは、止まりにしない。", "一瞬のひげを止まりから除く幅", "触れが1本だけのひげで、ひげが線を通り過ぎた幅が1.0×ATRを超え、終値が戻る物は除く", S + "step_bc5_table.py:24", "資料に数は無い",
     "一瞬だけ長いひげが線を普段の値幅の1.0倍より超えた時は、止まった回数に入れません。", AI, ""),
    ("12", "1時間足4本の終値が続けて線の向こうなら、抜けた時刻にする。", "役割の帯の抜けを1時間足で確かめる本数", "4本の終値が帯の端から3pipsを超えて向こう(5分足の強い抜けと並べて早い方)", S + "step_as_table.py:45,46", "資料に数は無い",
     "1時間のろうそく4本が続けて線の向こうで終われば、線を抜けたと数えます。", AI, ""),
    ("11", "三角の抜けと線の場面は、30分以内・値幅の0.25倍以内なら同じ出来事。", "三角の抜けと線を同じ出来事とみなす幅", "30分以内・線の値段差0.25×5分足ATR以内", S + "step_bn_events.py:19,20", "資料に数は無い",
     "三角を抜けた時と線の場面が、30分以内で値段も近ければ(普段の値幅の4分の1以内)、同じ1回とします。", AI, ""),
    ("13", "型の2本の線は、そろった後に上下それぞれ2点以上の触れがいる。", "型の2本の線に要る点の数", "2本がそろった後の点が上2点以上かつ下2点以上", S + "step_ds_cols.py:137; " + S + "step_cl_build.py:71", "資料に数は無い",
     "三角などの型は、上の線と下の線のどちらにも、2回以上の触れがある物だけにします。", AI, ""),
    ("13", "三角と旗は重なり10本以上で、上下に触れが1点以上ある物だけ。", "三角・旗の線の重なりの本数", "2本の線の始まりの遅い方から今まで10本以上。上下それぞれ1点以上の触れ", "research_pdca/v6/code/v6h.py:66", "資料に数は無い",
     "三角や旗は、2本の線が重なっている所が、ろうそく10本以上ある物だけ数えます。", AI, ""),
    ("11", "引ける線は、触れ2回以上か、幅の中の山谷2個以上の線。", "引ける線の条件(幅の中の山谷)", "触れ2回以上、または幅の中の山谷2個以上", S + "step_dq2_k20.py:46", "資料・所有者の言葉にこの数は見つからない",
     "線は、2回以上触れたか、線の近くに山か谷が2つ以上ある物を引けると数えます。", AI, ""),
    ("資", "抜けた後の戻りは1〜2回、深さは値幅の0.3〜1.0倍で合格(資料)。", "抜けた後の戻りの回数と深さ", "戻り1〜2回・深さ0.3〜1.0(場面の足の普段の値幅)", S + "step_fr6_cols.py:133", "資料(K43)の数",
     "線を抜けた後の戻りが1回か2回で、深さが普段の値幅の0.3倍から1.0倍なら合格です(資料)。", DOC, "depth ATR x0.3 to 1.0, one or two returns"),
    ("資", "根拠の帯は、直近の大きい波の50〜61.8%戻した所(資料)。", "戻りの帯の割合", "日足・4時間足の波(足1本以上)の50〜61.8%の帯", S + "step_gb2.py:71,469", "資料(K29・K31)の数",
     "大きい波が半分から61.8%戻った所を、入る理由の帯にします(資料)。", DOC, "Fibonacci 50-61.8% zone"),
]
OLD6 = "線の触れは、6時間ぶんでひとまとまりにする(4時間足は2本)。"
NEW6 = "線の触れは6時間ぶんで1まとまり(4時間足だけは2本=8時間)。"


def main():
    v6p = D / "ASSUMPTIONS_v6.csv"; head = v6p.read_text(encoding="utf-8").splitlines()[0]; v6 = rd(v6p)
    assert not (v6["item"] == NEW[0][2]).any(), "もう足した"
    for s in [x[1] for x in NEW] + [NEW6]: assert len(s) <= 60 and not re.search(r"K\d|決め\d|追記", s), (len(s), s)
    add = pd.DataFrame([{**dict.fromkeys(v6.columns, ""), "item": it, "value": val, "basis": "ai_assumption" if k == AI else "doctrine", "quote": q, "where_used": w, "比べた列": "数えていない", "出どころ": f"{memo}。今の表が使っている"} for _g, _s, it, val, w, memo, _p, k, q in NEW])
    m = v6["item"] == "線の触れのまとまり"; assert int(m.sum()) == 1; v6.loc[m, "value"] += "(4時間足だけは2本=8時間になる)"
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
    for group in ("11", "12", "13", "14"):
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
    o = "線に何度も触れた時は、6時間ぶんを1回の触れのまとまりにします(4時間のろうそくは2本)。"; assert o in plain
    plain = plain.replace(f"({rest}個)", f"({rest + len(NEW)}個)").replace(o, "線に何度も触れた時は、6時間ぶんを1回の触れのまとまりにします(4時間のろうそくだけは2本なので8時間になります)。")
    plain += "\n## 付け足し2:あとから見つかった決め方\n\n" + "".join(f"・{x[6]}{'' if x[7] == AI else ''}\n" for x in NEW)
    (D / "OWNER_SHEET_v6_plain.md").write_text(plain, encoding="utf-8")
    print("一覧", len(v6), "仮の表", n_all, "AI", n_ai, "足した文", len(NEW), "1枚目の字数", len(sheet2))


if __name__ == "__main__":
    main()
