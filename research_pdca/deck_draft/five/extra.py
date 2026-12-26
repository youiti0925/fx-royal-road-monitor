"""絵と数を見て足した確かめ。成績は計算しない。判断の足より後は読まない。
 1 損切りの値段が、この押し(直前の山から判断の足まで)の中でまだ付いていないか
 2 移動平均の「上向き」を1本でなく w 本で見た時の数
 4 移動平均の「タッチ」を、線を幅より深く突き抜けていない物に限った時の数
 5 線の抜けを CORE K28(終値が ATR×0.3 以上先・次の足も続く)にした時の数
 3 線に数えた抜けの足が、本当に線を下から上へ越えているか
    python extra.py   (scan.py の後)"""
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import five as F
from scan import G, HIGHER, TABLES, rr_to_top


def main():
    book = F.Book(F.load_m1())
    nd, nw = F.calendar(book.m1)
    P = F.BASE
    rows, cross = [], []
    for tf in ("M15", "M5"):
        x = pd.read_csv(TABLES / f"moments_{tf}.csv.gz")
        untraded, slope, near = np.zeros(len(x), bool), np.zeros(len(x), bool), np.zeros(len(x), bool)
        for j, r in enumerate(x.itertuples()):
            D = book.side(tf, r.side)
            untraded[j] = D.l[r.swing:r.i + 1].min() > D.l[r.p] - P["stop"] * D.a[r.p]
            slope[j] = D.ema[r.i] > D.ema[r.i - P["w"]]
            near[j] = D.l[r.p] >= D.ema[r.p] - P["tol"] * D.a[r.i]
        strong = np.zeros(len(x), bool)
        for j, r in enumerate(x.itertuples()):
            if r.g2_flip:
                D = book.side(tf, r.side)
                level, q, brk = F.flip_line(D, r.p, r.i, P)
                strong[j] = D.c[brk] - level >= 0.3 * D.a[brk] and D.c[brk + 1] > D.c[brk]
        x = x.assign(untraded=untraded, k28=x.g2_flip & strong, ma5=x.g3_ma & slope, manear=x.g3_ma & near)
        x["rr_top"] = rr_to_top(book, tf, P, x)
        x5 = x.assign(n=1 + x[["g2_flip", "ma5", "g4_osc", "g5_pa"]].sum(axis=1))
        x6 = x.assign(n=1 + x[["g2_flip", "manear", "g4_osc", "g5_pa"]].sum(axis=1))
        x7 = x.assign(n=1 + x[["k28", "g3_ma", "g4_osc", "g5_pa"]].sum(axis=1))
        for label, base in (("そのまま(scan_counts と同じ)", x), ("損切りがまだ付いていない", x[x.untraded]),
                            ("損切り未到達+移動平均は5本で上向き", x5[x5.untraded]),
                            ("損切り未到達+移動平均は突き抜けなし", x6[x6.untraded]),
                            ("損切り未到達+線の抜けは K28", x7[x7.untraded])):
            for name, m in (("5つ全部", base.n == 5), ("4つ以上", base.n >= 4), ("3つ以上", base.n >= 3)):
                d = base[m]
                e = d.drop_duplicates(["side", "p"])
                op = len(e.drop_duplicates(["side", "swing"]))
                ok = d[d.rr_top >= 2].drop_duplicates(["side", "swing"])
                rows.append(dict(足=tf, 上位足=HIGHER[tf], 条件=label, 根拠=name, 入り=len(e), 別々の機会=op, 入り_一日=round(len(e) / nd, 3),
                                 入り_週=round(len(e) / nw, 2), 機会_一日=round(op / nd, 3), 機会_週=round(op / nw, 2),
                                 前の山まで2倍以上の機会=len(ok), 二倍以上_週=round(len(ok) / nw, 2)))
        for name in ("all_five", "four_or_more"):
            f = TABLES / f"{name}_{tf}.csv"
            a = pd.read_csv(f, encoding="utf-8-sig")
            a["stop_untraded"] = [bool(book.side(tf, r.side).l[r.swing:r.i + 1].min() > book.side(tf, r.side).l[r.p] - P["stop"] * book.side(tf, r.side).a[r.p]) for r in a.itertuples()]
            a["ma_up_over_w"] = [bool(book.side(tf, r.side).ema[r.i] > book.side(tf, r.side).ema[r.i - P["w"]]) for r in a.itertuples()]
            a["ma_not_pierced"] = [bool(book.side(tf, r.side).l[r.p] >= book.side(tf, r.side).ema[r.p] - P["tol"] * book.side(tf, r.side).a[r.i]) for r in a.itertuples()]
            a.to_csv(f, index=False, encoding="utf-8-sig")
        d = x[x.g2_flip]
        bad = 0
        for r in d.itertuples():
            D = book.side(tf, r.side)
            level, q, brk = F.flip_line(D, r.p, r.i, P)
            bad += not (D.c[brk - 1] <= level < D.c[brk] and q + P["k"] < brk < r.p)
        cross.append(dict(足=tf, 線を数えた足=len(d), 抜けの足が線を越えていない=bad))
    pd.DataFrame(rows).to_csv(TABLES / "scan_checked.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(cross).to_csv(TABLES / "break_bar_check.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False))
    print(cross)


if __name__ == "__main__":
    main()
