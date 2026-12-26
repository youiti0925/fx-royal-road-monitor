"""別の表: はっきりした箱のレンジの端で、RSI 70/30 の逆張り(10枚目・14枚目)。
所有者はこれを手法として頼んでいない。回数だけ。成績は計算しない。判断の足より後の足は読まない。
    python range_fade.py"""
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import five as F

TABLES = F.HERE / "tables"
TABLES.mkdir(exist_ok=True)
R = dict(touch=2, rsi=30, tol=0.5, stop=0.5)


def signals(D, P, Q):
    """1回の呼び出しで「下の端で買う」側。上の端で売る側は s=-1 の配列。
    箱 = 確定した直近の山 touch 個と谷 touch 個。山どうし・谷どうしが tol 内、山と谷が交互、最初の点から終値が箱の外に出ていない。"""
    k, n = P["k"], Q["touch"]
    marks = sorted([(int(j), "H") for j in D.sh] + [(int(j), "L") for j in D.sl])
    out = []
    at = 0
    seq = []
    for i in range(300, len(D.c)):
        while at < len(marks) and marks[at][0] + k <= i:
            j, kind = marks[at]
            at += 1
            price = D.h[j] if kind == "H" else D.l[j]
            if seq and seq[-1][0] == kind:
                if (price > seq[-1][2]) if kind == "H" else (price < seq[-1][2]):
                    seq[-1] = (kind, j, price)
            else:
                seq.append((kind, j, price))
            del seq[:-12]
        if not D.rsi[i] <= Q["rsi"] or len(seq) < 2 * n:
            continue
        last = seq[-2 * n:]
        hs = [x[2] for x in last if x[0] == "H"]
        ls = [x[2] for x in last if x[0] == "L"]
        tol = Q["tol"] * D.a[i]
        if max(hs) - min(hs) > tol or max(ls) - min(ls) > tol:
            continue
        top, bot, start = max(hs), min(ls), last[0][1]
        if top - bot <= 2 * tol or not (D.l[i] <= bot + tol and D.c[i] >= bot - tol):
            continue
        seg = D.c[start:i + 1]
        if seg.max() > top + tol or seg.min() < bot - tol:
            continue
        entry, stop = D.c[i], min(bot, D.l[i]) - Q["stop"] * D.a[i]
        rr = (top - entry) / (entry - stop)
        out.append((i, start, top, bot, entry, stop, rr))
    return pd.DataFrame(out, columns=["i", "box", "top", "bottom", "entry", "stop", "rr"])


def one(book, tf, Q, nd, nw, **meta):
    parts = []
    for s in (1, -1):
        D = book.side(tf, s)
        x = signals(D, book.P, Q)
        if len(x):
            # 同じ端への同じ訪れ = 値段が箱の真ん中に戻るまで
            visit, mid_seen, prev, ids = 0, None, None, []
            for r in x.itertuples():
                if prev is None or (D.h[prev:r.i + 1] >= (r.top + r.bottom) / 2).any():
                    visit += 1
                ids.append(visit)
                prev = r.i
            x = x.assign(side="下の端で買い" if s > 0 else "上の端で売り", visit=ids, time=pd.to_datetime(D.end[x.i.values]))
            parts.append(x)
    if not parts:
        return dict(**meta, そろった足=0, 入り=0, 箱=0, 反対の端まで2倍以上=0), pd.DataFrame()
    x = pd.concat(parts)
    e = x.drop_duplicates(["side", "visit"])
    ok = e[e.rr >= 2]
    return dict(**meta, そろった足=len(x), 入り=len(e), 箱=len(x.drop_duplicates(["side", "box"])), 反対の端まで2倍以上=len(ok),
                入り_一日=round(len(e) / nd, 3), 入り_週=round(len(e) / nw, 2), 二倍以上_週=round(len(ok) / nw, 2)), e


def main():
    m1 = F.load_m1()
    book = F.Book(m1)
    nd, nw = F.calendar(m1)
    rows = []
    for tf in ("M15", "M5"):
        for name, change in [("元の値", {})] + [(f"{k}={v}", {k: v}) for k, vals in (("touch", (3,)), ("tol", (0.3, 1.0)), ("rsi", (25, 35))) for v in vals]:
            row, e = one(book, tf, dict(R, **change), nd, nw, 足=tf, 変えた値=name, 注="所有者はこの手法を頼んでいない")
            rows.append(row)
            if name == "元の値":
                e.to_csv(TABLES / f"range_fade_{tf}.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(rows).to_csv(TABLES / "range_fade_counts.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
