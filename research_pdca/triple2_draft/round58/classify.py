"""門の不合格理由を1行ずつ仕分けて reasons.csv を作る。読むのは HEAD の書類と vary.csv・effects.csv だけ。成績なし。
使い方(リポジトリの根で): python research_pdca/triple2_draft/round58/classify.py <小の門の出力> <大の門の出力>"""
import csv, io, subprocess, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
def head(p): return subprocess.check_output(["git", "show", "HEAD:" + p], cwd=ROOT).decode("utf-8-sig")
def rows(p): return list(csv.DictReader(io.StringIO(head(p))))

# ---- (a) 資料にその言葉がある
A = {
 ("s","A15"): ("docs/doctrine_v7.md:220「78.6% を実体で抜けた外側 (それ以上戻すとトレンド失効)」","大の W11 と同じ引用。波の終わりと読むのは AI という前の点検の指摘が残る"),
 ("s","A41"): ("docs/doctrine_v7.md:44「60分以内の高インパクト指標」","幅そのものは K04 で所有者がまだ決める(同じ資料の428行は30分)"),
}
# ---- (b) 資料が求めない AI の決まり・列・切り替えを消す: (何をするか, 効き目)
SIZE = "形の大きさ・長さの制限を消す。所有者が○を付けた24枚にも長さ・幅の制限は無い"
UP = "round56: 上限(A27・A30・A46・P05)を外すと 小の波の端 321→356、近い線 200→220、大 版1 12→13、版2 9→10"
B = {
 ("s","A26"): (SIZE,"vary.csv(328回の版): 0.5→328(±0)、1.5→327。無しは未計測"),
 ("s","A27"): (SIZE,UP), ("s","A30"): (SIZE,UP), ("s","A46"): (SIZE,UP), ("b","P05"): (SIZE+"(抜けを待つ上限も無くなる)",UP),
 ("s","A29"): (SIZE,"vary.csv: 4・12本でも±0"), ("s","A45"): (SIZE,"vary.csv: 8本±0、24本-3"),
 ("s","A44"): (SIZE,"vary.csv: 4本-6、10本+9。無しは未計測"),
 ("b","P03"): (SIZE,"前の版(11場面): 3・4本は場面同じ。無しは未計測"),
 ("b","P04"): (SIZE,"前の版(11場面): 0〜16本はどちらでも同じ"),
 ("s","A90"): ("「三尊がある時は1点の線で入らない」を消す","vary.csv: off で +17"),
 ("s","A91"): ("「首が一度抜けていた二番底は使わない」を消す","vary.csv: off で +5"),
 ("s","A100"): ("旗・三角の線を根拠の線に数えるのをやめる(K17 の直しにもなる)","round56: 小の波の端 321→314、近い線 200→194(減る)"),
 ("s","A77"): ("同じ組の「1時間に1回」を消す(A82 は残る)","vary.csv: -1(切)で +1"),
 ("s","A81"): ("「首の線1本につき1回」を消す","round56: 変化なし(321/200)"),
 ("s","A133"): ("使っていない切り替えを消す(今も off)","変化なし"),
 ("b","X01b"): ("使っていない切り替えを消す(既定は切)","変化なし"),
 ("s","A132"): ("「上限は無し」の行と切り替えを消す(数が無い)","変化なし"),
 ("s","A108"): ("何も落とさない決まりを消す","変化なし(行の note: 今は落とす回が無い)"),
 ("s","A114"): ("「三回の底」の名前付けを消す","入りの数は変わらない"),
 ("b","N49"): ("古い行を直して消す(戻りは E15 で作ってある。抜けの幅は E01)","変化なし(コードの確かめが要る)"),
 ("b","C03"): ("記録だけの穴の印を消す","変化なし"), ("b","N41"): ("記録だけの列を消す","変化なし"),
 ("b","N42"): ("記録だけの列を消す","変化なし"), ("b","R05"): ("AI が足した「1回目だけの表」を消す","変化なし"),
 ("b","C07"): ("「同じ日の反対向きには入らない」を消す","round56: 大 版1 12→12"),
 ("b","LL01"): ("最後の波の版をこの調査の外へ出す(M168 の記録は N55 の列で残る)","大の表の数は変わらない(別の表)"),
 ("b","LL02"): ("同上","同上"), ("b","LL03"): ("同上","同上"),
}
# ---- (c) 所有者の質問ごと
Q = {
 "Q1":{"s":"A02 A04 A05 A06 A08 A101 A102 A103 A03 B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B15 B16 B17 B18 B19 B20 B21 B22 B23",
       "b":"D02 D03 D04 D05 D06 D09 D11 H01 H02 H03 H04 H05 H06 H07 H08 H09 H10 H11 T01 T02 T03 T04 T05 T06 R01 R02 E14b"},
 "Q2":{"s":"A86 A104 A118 A119 A123 B13","b":"D10 S02 P14"},
 "Q3":{"s":"A12 A13 A14 A16 A116 A117 A121","b":"W07 W09 W10 W11b W13 W14 W15 W17 N55 C04 C05"},
 "Q4":{"s":"A33 A35","b":"Z01 Z02 N47"},
 "Q5":{"s":"A47 A48 A96 A110 A120","b":"W03 W05 N34 N35 V01"},
 "Q6":{"s":"A19 A20 A21 A23 A24 A25 A28 A31 A106 A111 A112 A129 A135 A137","b":"P02 P07 P11 P12 P16 SH1 SH2 SH3 SH4 SH5 SH6 SH7 N61 N63"},
 "Q7":{"s":"A36 A37 A38 A39 A84 A97 A105 A107 A122 A128 A134 A136 A138 A92 A69 A70",
       "b":"E02 E07 E09 E10 E11 E12 E15 E16 N24 N25 N52 N50 N60 N62 N64 N65"},
 "Q8":{"s":"A79 A80 A82 A83","b":"C01 C02 C06"},
 "Q9":{"s":"A53 A54 A55 A58 A59 A60 A61 A63 A64 A130","b":"N01 N02 N05 N06 N09 N10 N11 N40 N46 N51"},
 "Q10":{"s":"A65 A68 A94 A113 A125 A127","b":"N19 N20 N22 N54"},
 "Q11":{"s":"A50 A52 A89","b":"N14 N44 N45"},
 "Q12":{"s":"A71 A72 A73 A109 A124 A131","b":"N28 N29 N30 N31b N32 N36 N37 N48"},
}
# 大の調査は N50〜N54 の番号が2回ずつある。文で分ける
DUP = {"N50 避ける":("a",None),"N51 すぐ先":("Q11",),"N52 ためを":("Q7",),"N53 反転の足":("Q10",),"N54 包み足":("Q10",),
       "N50 次の足":("Q7",),"N51 逆側":("Q9",),"N52 戻りの深さ":("Q7",),"N53 旗の反対":("b",),"N54 形ができて":("b",)}
# ---- FIDELITY: (区分, 質問/手順, すること)
F = {
 "K01":("d","build","公開データで金利などの列を作る(読み方は所有者に確かめる)。作らないなら所有者が K01 を外すと言う必要"),
 "K02":("d","build","要人発言・臨時会合を公式ページから表に足し、足りない期間を旗で示す"),
 "K04":("c","Q11","指標の前後は60分か30分か"),
 "K08":("c","Q5","禁止の項目。上の足を決めて(K12)、逆の入りを0にする"),
 "K11":("c","Q5","M164 で答え済み。言葉に番号が無いので、番号入りでもう一度"),
 "K12":("c","Q5","どれが上の足か、食い違う時どれに従うか"),
 "K15":("c","Q5","ダウの向きと同じだけに入る(M176「買いを探す」とぶつかる)"),
 "K16":("c","Q3","山谷の大きさ(足ごと)を絵で決める"),
 "K17":("d","build","旗の線を根拠に数えるのをやめる(A100)か、所有者の線の決まりを当てる"),
 "K19":("c","Q9","線に触れた幅・優先"),"K21":("c","Q9","実体を横切る線を捨てるか"),
 "K22":("d","build","数えた線だけを描く。別の点検役が確かめる(直し中)"),
 "K23":("d","build","4つの答えを線ごとに出し、成績付けか足切りかを書く"),
 "K25":("d","build","所有者の絵の場面を試験にする。大は今の作りで見分けられない。絵に日付が無い"),
 "K26":("c","Q9","チャネル線の抜けと「売りが強くなる」の測り方"),
 "K27":("e","Q7","3つ目の「線の先の損切りのたまり」は注文の資料が無い。代わりの測り方を認めるか、外すか"),
 "K28":("d","build","壁の抜けの丸めを直し、別の点検役が確かめる"),
 "K30":("d","Q4","根拠Aを 50〜61.8% だけで数える(N47 を消す)。版1の13回中4回が根拠1つになる(前の版)。深い所も良いなら所有者の言葉が要る"),
 "K31":("d","build","小: 波と帯を描いた絵。大: 資料の帯に直す(版1 17→14 前の版)か Q4 の答え"),
 "K32":("c","Q3","どの波にフィボを引くか(大は M168 で答え済み、番号が無い)"),
 "K35":("c","Q6","三尊の形の数字。24枚の○は左右5本の古い絵"),
 "K37":("c","Q9","3つの根拠が重なる幅"),
 "K39":("d","final","形の点を付けた最終の絵と、前のアプリとの比べを作る"),
 "K42":("d","build","確認の足(実体ATR×1.0)を必須にする。大 版1 17→7、版2 13→6(前の版)。小は未計測"),
 "K43":("d","build","作ってある。56回目の点検は大 K43 は可。印を付ける"),
 "K44":("c","Q12","指標が決め手にならないようにする(K49 の5軸とぶつかる)"),
 "K45":("d","build","使わない指標は「使わない」と書き、MACD は相場の状態で読む"),
 "K46":("c","Q12","指標の設定"),
 "K47":("d","build","丸めの小さい間違いを直し、点検役が確かめる"),
 "K48":("d","build","反対が1つでもあれば入らない。大 版1 17→12(前の版)。小は指標だけが反対になれる"),
 "K50":("d","Q5","6つの質問の列を作る。3番(上と下が同じ向き)は大で M176 とぶつかる"),
 "K51":("c","Q12","3つの一覧の合わせ方"),
 "K55":("c","Q2","M164 で答え済み。番号が無いので、番号入りでもう一度(どの足の ATR かも)"),
 "K58":("c","Q2","利確の優先・持っている間・ロットと危険"),
 "K59":("d","final","振り返りの表を結果から自動で埋めるコード。結果の前は中身が空(点検役が認めるか不明)"),
 "K60":("c","approve","承認の言葉に K60 と調査の名前を入れる"),
 "K61":("d","final","最終の絵を1枚ずつ大きく見て書く"),
 "K62":("d","final","元のスライド2つと残りの資料を読み、AI の足した物の一覧を出し直す"),
 "K63":("d","register","PREREG.md を登録して指紋を出す"),
 "K66":("c","Q13","「損益分岐70%」の意味"),
 "K70":("c","Q13","通貨・足・楽天の費用の確認"),
}
STEP_OF_Q = "owner"
vary = {}
for r in rows("research_pdca/small_wave/data/vary.csv"):
    vary.setdefault(r["id"], []).append(f'{r["value"]}→{int(r["diff"]):+d}')
qmap = {(s, i): q for q, d in Q.items() for s, ids in d.items() for i in ids.split()}

out = []
for s, study, path in (("s", "small_wave", sys.argv[1]), ("b", "big_wave", sys.argv[2])):
    ass = rows(f"research_pdca/{study}/ASSUMPTIONS.csv")
    core = {r["id"]: r["kind"] for r in csv.DictReader(open(ROOT / "research_pdca/materials/CORE.csv", encoding="utf-8-sig"))}
    byname = {r["item"]: r for r in ass}
    for line in open(path, encoding="utf-8"):
        if not line.startswith("- "):
            continue
        reason = line[2:].rstrip("\n")
        rec = dict(study=study, reason=reason, id="", kind="", category="", group="", step="", action="", effect="")
        if reason.startswith("undecided value: "):
            name = reason.split(": ", 1)[1]
            i = name.split()[0]
            rec.update(id=i, kind="assumption")
            dup = next((v for k, v in DUP.items() if s == "b" and name.startswith(k)), None)
            note = byname[name]
            eff = ("vary.csv(328回の版): " + " / ".join(vary[i])) if s == "s" and i in vary else (note.get("sensitivity") or "不明")
            if dup and dup[0] == "a":
                rec.update(category="a", step="1", action="資料の一覧に直す(ECB・英中銀も避ける): K02 の文「FOMC, BOJ/ECB/BOE, CPI, PCE, NFP, GDP」(CORE.csv。AI がまとめた必須一覧)", effect="不明(小の逆の試しは +2)")
            elif dup and dup[0] == "b":
                rec.update(category="b", step="1", action="使っていない切り替え・繰り返しの行を消す", effect="変化なし")
            elif (s, i) in A:
                rec.update(category="a", step="1", action="material にする: " + A[s, i][0] + "。" + A[s, i][1], effect="変化なし")
            elif (s, i) in B:
                rec.update(category="b", step="1", action=B[s, i][0], effect=B[s, i][1])
            else:
                q = dup[0] if dup else qmap.get((s, i))
                if not q: print("UNMAPPED", study, name); q = "?"
                rec.update(category="c", group=q, step="owner", action="所有者の答え(whole line)を basis=owner で引く", effect=eff)
        elif reason.startswith("FIDELITY.csv "):
            k = reason.split()[1].rstrip(":")
            cat, grp, what = F[k]
            step = {"build": "2", "final": "5", "register": "6", "approve": "7"}.get(grp, "owner")
            rec.update(id=k, kind=core[k], category=cat, group=grp if grp.startswith("Q") else "", step=step, action=what)
        elif reason.startswith("PREREG.md"):
            rec.update(category="d", step="6", action="全部決まった後に PREREG.md を書いて登録(コミット)")
        elif reason.startswith("OWNER_APPROVAL.md"):
            rec.update(category="c", group="approve", step="7", action="最終の絵を見せ、調査の名前(small_wave / big_wave)を含む所有者の言葉を記録")
        else:
            raise SystemExit("unclassified " + reason)
        out.append(rec)

with open(HERE / "reasons.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
for study in ("small_wave", "big_wave"):
    r = [x for x in out if x["study"] == study]
    print(study, len(r), dict(sorted(Counter(x["category"] for x in r).items())))
    print("  step", dict(sorted(Counter(x["step"] for x in r).items())))
    print("  q", dict(Counter(x["group"] for x in r if x["group"])))
    print("  assumption cats", dict(Counter(x["category"] for x in r if x["kind"] == "assumption")))
    print("  fidelity cats", dict(Counter(x["category"] for x in r if x["id"].startswith("K") )))
