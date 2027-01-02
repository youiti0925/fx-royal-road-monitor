"""条件の一覧 round44/conditions.csv。39回目の表を土台に、直した所と足した所を書く。引用は元の文にあるかを確かめる。  python cond44.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parents[1]
d = pd.read_csv(ROOT / "round39/conditions.csv", encoding="utf-8-sig").fillna("")
d["round44"] = "主の表"


def at(start):
    hit = d.index[d.condition.str.startswith(start)]
    assert len(hit) == 1, (start, len(hit))
    return hit[0]


def fix(start, **kw):
    i = at(start)
    for k, v in kw.items():
        d.loc[i, k] = v


fix("4時間足が同じ向き", condition="4時間足が同じ向き。向きは、押し安値・戻り高値を終値で割るまで同じ(山と谷は左右5本)", label="資料+所有者",
    quote="CORE K50: 全て YES でない場合は WAIT/HOLD に倒す。 / M166: あってる", reading="直し1。M166 は4時間足の絵(案イ)への答え。下の足の組にも4時間足を使うのはAI")
fix("週足・日足がはっきり逆", reading="向きの作り方は前の回のまま(山2つ・谷2つ+割れで反転)。M166の式にした版は別の行")
fix("反転の形(二重", reading="直し2。三尊は首を2点の線にする(下の行)。二重・三重・小さい山は前のまま")
fix("根拠が2つ以上", reading="直し2: C3 の根拠Bは、底が頭と同じ高さの時だけ。手前の高い谷だけでは三尊にしない")
for s in ("細かい版=1時間足の波を1分足", "利確=一番近い", "帯 50〜61.8%", "4時間足が逆でない", "大きい確認の足", "手数料の差",
          "形の端も帯50〜61.8%", "組をまたぐ機会", "2024-04-29", "別の機会: 同じ向き"):
    fix(s, round44="主の表では使わない(記録)")
fix("別の版: 最後の上げだけ", round44="別表A")
fix("帯 38.2〜78.6%", round44="別表C", quote="M162: 帯の少し外でもよい", label="AIの仮定", reading="別表C。「少し」の幅は所有者が未回答")

M162 = "M162: 帯の少し外でもよい"
new = [
    ("直し2", "三尊(逆三尊)の首は、2つの押し安値(戻り高値)を結ぶ線。終値でATR×0.3抜けて成立", "資料", "doctrine_v7: ネックラインは2つの押し安値を結ぶ。 / 実体クローズでブレイクされて初めて成立とみなす。", "買いは山2つを結ぶ", "主の表"),
    ("直し2", "三尊の形ができている時は、1点の線(C2・C3)の抜けでは入らない", "資料", "CORE K33: a pattern candidate without the neckline break is not an axis and not an entry.", "形の決め方と当て方はAI", "主の表"),
    ("直し2", "山と谷を交互に並べ、頭の両どなりの谷を肩、間の山を首の点にする", "AIの仮定", "", "code_round42/finder42.py と同じ(仮定の一覧 C05)", "主の表"),
    ("直し2", "肩は頭より ATR×0.5 超高い(0.5以内なら二重・三重の底とみる)", "AIの仮定", "CORE K34: 2山の安値差はATRの0.5倍以内が目安。", "K34 は二重の底の文。三尊の肩の数字は資料に無い(K35)", "主の表"),
    ("直し2", "三尊の損切りは右の肩の外 ATR×0.5", "資料+所有者", "doctrine_v7: SLは右肩の山の少し上。 / M164: ATRの0.5倍", "形の端の帯(38.2〜61.8%)は頭で見る", "主の表"),
    ("直し2", "三尊は左の肩から抜けまで12〜136本、両肩の間6本以上", "AIの仮定", "", "136は前の回に調べた値、12と6はAI", "主の表"),
    ("直し2", "首の点は両どなりの肩より上(買いの向き)。肩より下の首は三尊にしない", "AIの仮定", "", "三尊の図の形そのもの。文は資料に無い", "主の表"),
    ("直し2", "右の肩の後の最初の抜けだけ。戻りの線は形の長さより先へ伸ばさない", "AIの仮定", "", "旗・三角の線と同じ決まり", "主の表"),
    ("数え方・点", "首の線1本につき、抜け1回・戻り1回まで", "依頼の指示", "", "", "主の表"),
    ("別の行", "週足・日足の向きも M166 の式にする", "AIの仮定", "M166: あってる", "答えは4時間足の絵だけ", "別の行"),
    ("別表B", "向きを波の1つ上の足で見る(1時間の波→4時間、30分・15分→1時間、5分→15分)", "AIの仮定", "M171: 同じ見方(波・フィボ・型・転換ライン)を、足を 1 段ずつ下げてやる。", "M171 の文はAIが書き所有者が返した。かっこの中に「向き」は無い", "別表B"),
    ("別表C", "押しの深さ・形の端・反転の足の帯を78.6%まで", "AIの仮定", M162, "幅は未決", "別表C"),
    ("ほかの通貨", "ユーロ円・ユーロドル・ポンドドル・豪ドルを数える", "未決", "M162: Q8・Q9 通貨ペアと時間足: ドル円、5分足", "所有者に確認中(ほかの通貨を見てよいか)", "通貨の表"),
    ("ほかの通貨", "円でない通貨は値段を100倍して読む(10円の節目は1000pipsの節目になる)。158〜162円の決まりはドル円だけ", "AIの仮定", "CORE K05: 介入リスク水準への近接度 (USD/JPY 158-162帯等)", "", "通貨の表"),
    ("ほかの通貨", "指標は米の物+円は日銀、ユーロは ECB、ポンドは BOE(豪の指標は表に無い)", "AIの仮定", "CORE K03: 発表直後60分は新規エントリー禁止が原則", "豪ドルは豪の指標を見ていない", "通貨の表"),
    ("ほかの通貨", "重なり: 同じドルの向きは1時間(4時間)以内を1つ。ユーロ円は別", "依頼の指示", "", "", "通貨の表"),
    ("数の見方", "利確までの日数の目安 = 利確までの距離 ÷ 入る前の波の速さ(週末を除く)", "AIの仮定", "", "持つ時間ではない。入った後の値動きは見ていない", "目安"),
]
d = pd.concat([d, pd.DataFrame(new, columns=["group", "condition", "label", "quote", "reading", "round44"])], ignore_index=True)

# 引用の確かめ
core = (REPO / "research_pdca/materials/CORE.csv").read_text(encoding="utf-8-sig").replace('""', '"')
doc = (REPO / "docs/doctrine_v7.md").read_text(encoding="utf-8")
own = (REPO / "research_pdca/materials/owner_messages.txt").read_text(encoding="utf-8")
dec = (REPO / "research_pdca/materials/owner_decisions.md").read_text(encoding="utf-8")
bad = []
for _, r in d[d.index >= len(d) - len(new)].iterrows():
    for part in [p for p in r.quote.split(" / ") if p]:
        head, _, body = part.partition(": ")
        if not body:
            head, body = "", part
        src = core if head.startswith("CORE") else doc if head.startswith("doctrine") else own + dec if head.startswith("M1") else core + doc
        if body not in src:
            bad.append((r.condition, part))
print("新しい行で元の文に見つからない引用:", bad)
assert set(d.label) <= {"資料", "所有者", "調べて決めた", "AIの仮定", "資料+所有者", "未決", "依頼の指示", "所有者(三尊だけ資料)", "所有者(4時間足の答えを持ち込み)",
                        "所有者(4時間足の絵を持ち込み)", "所有者(線の端の答えを持ち込み)", "資料(届いたか)・未決(入る値の外の幅)"}, set(d.label)
(ROOT / "round44").mkdir(exist_ok=True)
d.to_csv(ROOT / "round44/conditions.csv", index=False, encoding="utf-8-sig")
print(len(d), d.label.value_counts().to_dict())
