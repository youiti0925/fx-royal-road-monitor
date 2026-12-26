"""打ち切り試験6件: 判断の時刻より後の1分足を全部消して読み直しても、同じ答えになるか。
走査の場面3件(絵の c1・c4・c5)と、今の一覧から種で選ぶ3件。    python truncate.py <head_*.pkl のフォルダ>"""
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import five as F
import lists
from charts import SEED, pick
from scan import HIGHER


def scan_answer(book, tf, s, i):
    """scan.moments と同じ手順で、足 i の答え。"""
    D, P = book.side(tf, s), book.P
    w = P["w"]
    p = i - w + 1 + int(np.argmin(D.l[i - w + 1:i + 1]))
    g = F.grounds(D, p, i, P)
    htf = HIGHER[tf]
    return dict(dow=book.state(htf, D.end[i]) == s, p=str(D.t[p]), line=g["g2_flip"], ma=g["g3_ma"], osc=g["g4_osc"], pa=g["g5_pa"],
                level=None if g["flip"] is None else round(g["flip"][0], 5), entry=round(float(D.c[i]), 5),
                stop=round(float(D.l[p] - P["stop"] * D.a[p]), 5))


def main(folder):
    m1 = F.load_m1()
    full = F.Book(m1)
    rows = []
    for n, (tf, r) in enumerate(pick(), 1):
        if n not in (1, 4, 5):
            continue
        s, i = int(r.side), int(r.i)
        T = pd.Timestamp(full.side(tf, s).end[i])
        cut = F.Book(F.load_m1(cut=T))
        a, b = scan_answer(full, tf, s, i), scan_answer(cut, tf, s, len(cut.side(tf, s).c) - 1)
        rows.append(dict(件=f"走査 c{n}", 判断の時刻=T, 残した1分足の最後=cut.m1.t.iloc[-1], 同じ=a == b, 中身=str(b)))
    es = [e for e in lists.entries(folder) if not e["list"].startswith("(")]
    for e in random.Random(SEED).sample(es, 3):
        T = e["time"]
        cut = F.Book(F.load_m1(cut=T))
        # 端の足の番号は、切った足でも同じ番号になる(前の足は変わらない)
        a, b = lists.evaluate(full, e), lists.evaluate(cut, e)
        rows.append(dict(件=e["list"], 判断の時刻=T, 残した1分足の最後=cut.m1.t.iloc[-1], 同じ=str(a) == str(b), 中身=str(b)))
    pd.DataFrame(rows).to_csv(F.HERE / "tables/truncation.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows)[["件", "判断の時刻", "残した1分足の最後", "同じ"]].to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
