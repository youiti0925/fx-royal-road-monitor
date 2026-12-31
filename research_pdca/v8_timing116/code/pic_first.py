"""別ルートの「絵が先」の門(所有者 M657「絵でみてる？」 M663 M664「何回言わせるの？」)。王道の門(scripts/looked_gate.py)とは別。
別ルートで勝ち負けを数えるスクリプトは、最初に require("数える回の名前") を呼ぶ。
tables/LOOKED_ALT.csv(count,picture,panel,enter,note)に、その回の行が 24 以上あり、絵のファイルがあり、note が 1 行ずつ違う文で書いてある時だけ通る。
絵は、入った所・損切り・利確・降りた所を描いた 1 回ずつの絵である事(trade_pics.py が作る)。AI 本人が開いて書く。"""
import csv, os, sys
R = "/home/user/fx-royal-road-monitor/"
def require(count, need=24):
    p = R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"
    rows = [r for r in csv.DictReader(open(p, encoding="utf-8"))] if os.path.exists(p) else []
    rows = [r for r in rows if r["count"] == count]; bad = []
    if len(rows) < need: bad.append(f"見た絵の記録が {len(rows)} 行({need} 行いる)")
    if any(not os.path.exists(R + r["picture"]) for r in rows): bad.append("絵のファイルが無い行がある")
    if any(len(r["note"].strip()) < 8 for r in rows) or len({r["note"] for r in rows}) < len(rows): bad.append("見えた事が空か、同じ文の使い回し")
    if any(r["enter"] not in ("yes", "no") for r in rows): bad.append("入るか(yes/no)が無い行がある")
    if bad: sys.exit(f"[pic_first] 止めた({count}): " + " / ".join(bad) + "。先に trade_pics.py で絵を作り、開いて、LOOKED_ALT.csv に書く。")
    print(f"[pic_first] {count}: 絵 {len(rows)} 回を見た記録あり(この絵だけ見て入る {sum(r['enter']=='yes' for r in rows)}・入らない {sum(r['enter']=='no' for r in rows)})")
