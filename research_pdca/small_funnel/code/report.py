"""funnel.py・cont_funnel.py の出力を表にする。勝ち負けは計算しない。"""
from base import *
import numpy as np

import funnel as FN
import cont_funnel as CF

TB = HERE / "tables"


def pulls(d):
    return len(d[["side", "top"]].drop_duplicates()) if len(d) else 0


def add(rows, ladder, funnel, step, rule, source, d, prev, days):
    n = len(d)
    rows.append(dict(ladder=ladder, funnel=funnel, step=step, rule=rule, source=source, remaining=n,
                     removed_here="" if prev is None else prev - n, remaining_pullbacks=pulls(d),
                     remaining_per_day=round(n / days, 3), owner_goal=FN_GOAL))
    return n


FN_GOAL = GOAL
rows, lrows, rrows = [], [], []
for htf in ("H1", "M15"):
    lad = f"{htf}>M5"
    x = pd.read_pickle(CACHE / f"funnel_{htf}.pkl")
    days, ev = x["days"], x["ev"]
    dirs = x["dirs"]
    add(rows, lad, "0 前提", 0, "5分足の判断の足(向き2つ分=買いと売り)", "-", dirs.assign(top=0), None, days)
    rows[-1]["remaining_pullbacks"] = ""
    add(rows, lad, "0 前提", 1, "上の足の向きがその側", "資料 K08・所有者 M166", dirs[dirs.ok].assign(top=0), len(dirs), days)
    rows[-1]["remaining_pullbacks"] = ""
    add(rows, lad, "0 前提", 2, "押しがある(上の足の山の後の高値から下げた足がある)", "AI 押しの始まり",
        dirs[dirs.pull].assign(top=0), int(dirs.ok.sum()), days)
    rows[-1]["remaining_pullbacks"] = ""
    for col, names, label in (("db", FN.DB, "1 二番底(抜けで入る)"), ("ihs", FN.IHS, "2 逆三尊(抜けで入る)")):
        prev = None
        for k, (rule, src) in enumerate(names, 1):
            prev = add(rows, lad, label, k, rule, src, ev[ev[col] >= k], prev, days)
    c = pd.read_pickle(CACHE / f"cont_{htf}.pkl")
    prev = None
    for k, (rule, src) in enumerate(CF.CONT, 1):
        prev = add(rows, lad, "3 旗・三角(次の足が続く足の中で)", k, rule, src, c[c.k >= k], prev, days)
    # 型が見つかった後
    for et, label in (("break", "4 型が見つかった後: 抜けで入る"), ("return", "5 型が見つかった後: 戻りで入る")):
        a = [r for r in x["after"] if r["etype"] == et]
        d = pd.DataFrame([dict(side=r["side"], top=r["top"], **{"has": r["row"] is not None}, **(r["row"] and
                          {k: r["row"][k] for k in ("pull_over", "rr_top", "news", "fall", "band")} or {})) for r in a])
        prev = add(rows, lad, label, 0, "型が見つかった(逆三尊を先、同じ足は1件)", "-", d, None, days)
        m = d.has.values.copy()
        conds = [None, d.pull_over == 0, d.rr_top >= 2, d.news == 0, d.fall == 0, d.band == 0]
        for k, ((rule, src), cond) in enumerate(zip(FN.AFTER, conds), 1):
            if cond is not None:
                m = m & cond.values
            prev = add(rows, lad, label, k, rule, src, d[m], prev, days)
    # 戻りの内訳
    names = dict(noleave=("首から ATR×0.3 離れないまま待ち時間切れ", "AI away・rwait"), wait=("離れたが待ち時間内に戻らない/反発の足が出ない", "AI rwait・touch"),
                 stop=("損切りの値段に触れた", "AI(作り)"), neck=("終値が首を ATR×0.3 下回った", "AI margin の流用"),
                 over=("押しの始まりの高値を超えた", "AI(作り)"), dir=("上の足の向きが変わった", "資料 K08"), hit=("戻って反発した(入る候補)", "-"))
    r = x["rets"]
    for key, (rule, src) in names.items():
        rrows.append(dict(ladder=lad, outcome=rule, source=src, count=int((r.out == key).sum()),
                          share=round(float((r.out == key).mean()), 3), of_breaks=len(r), owner_goal=GOAL))
    # 線
    L = x["lines"]
    tot = lambda k: sum(c[k] for c in L)
    lr = pd.DataFrame([r for c in L for r in c["rows"]])
    seq = [("上の足の山(左右5本)の数", "AI lk", tot("pivots")),
           ("その山を、100本以内に終値で ATR×0.3 抜けて次の足も続く", "資料 K28 / AI look", tot("broken")),
           ("抜けた足ごとに線1本。2回以上止められた線で、前に抜かれていない", "資料 K36(2回) / AI ltol・1本だけ選ぶ", tot("setups")),
           ("抜けた後、ATR×1.0 離れてから48本以内に線へ戻る", "AI depart・wait・back", tot("touched")),
           ("戻りから3本以内に反転の足", "資料 K40・K41(足の種類) / AI bounce", tot("candle"))]
    prev = None
    for k, (rule, src, n) in enumerate(seq, 1):
        lrows.append(dict(ladder=lad, step=k, rule=rule, source=src, remaining=n, removed_here="" if prev is None else prev - n,
                          per_day=round(n / days, 3), owner_goal=GOAL))
        prev = n
    m = np.ones(len(lr), bool)
    for k, (rule, src, cond) in enumerate([("入りの行になる(1・2回目の戻りだけ、向きがその側、損の幅がある)", "AI 戻りの番号 / 資料 K08", None),
                                           (*FN.AFTER[1], "pull_over"), (*FN.AFTER[2], "rr"), (*FN.AFTER[3], "news"),
                                           (*FN.AFTER[4], "fall"), (*FN.AFTER[5], "band")], 6):
        if cond:
            m &= (lr.rr_top >= 2).values if cond == "rr" else (lr[cond] == 0).values
        lrows.append(dict(ladder=lad, step=k, rule=rule, source=src, remaining=int(m.sum()), removed_here=prev - int(m.sum()),
                          per_day=round(m.sum() / days, 3), owner_goal=GOAL))
        prev = int(m.sum())

save = lambda d, n: pd.DataFrame(d).to_csv(TB / n, index=False, encoding="utf-8-sig")
save(rows, "funnel_shapes.csv")
save(lrows, "funnel_line.csv")
save(rrows, "funnel_return.csv")
for n in ("funnel_shapes.csv", "funnel_line.csv", "funnel_return.csv"):
    print(n)
    print(pd.read_csv(TB / n).drop(columns=["owner_goal", "source"], errors="ignore").to_string(index=False))

# 合計(2組を合わせて重なりを除く)
fr = [pd.read_pickle(CACHE / f"{l[0]}_base.pkl") for l in LADDERS]
days = market().span()[0]
out = []
for label, frames in (("1h>5m", fr[:1]), ("15m>5m", fr[1:]), ("2組を合わせて", fr)):
    for mname, ms in (("反転の型", ("reversal",)), ("線に戻る", ("line_htf",)), ("旗・三角", ("cont_pull",)),
                      ("反転+線(点検した数)", NOFLAG), ("反転+線+旗", FLAG)):
        d = total(frames, ms)
        out.append(dict(ladder=label, method=mname, entries=len(d), opportunities=T.opps(d), entries_per_day=round(len(d) / days, 3),
                        opp_per_day=round(T.opps(d) / days, 3), days=days, owner_goal=GOAL))
save(out, "totals.csv")
print(pd.DataFrame(out).drop(columns="owner_goal").to_string(index=False))
