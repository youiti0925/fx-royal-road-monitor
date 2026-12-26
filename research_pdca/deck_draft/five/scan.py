"""逆向きの数え方: 15分足と5分足の全部の足で、上位足の向きの側だけ、5つ・4つ・3つの根拠がそろう場面を数える。
成績は計算しない。判断の足より後の足は読まない。
    python scan.py                 ドル円(幅を変えた数も)
    python scan.py pairs           ほかの4通貨(回数だけ。所有者に確認中)
"""
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import five as F

HERE = F.HERE
TABLES = HERE / "tables"
TABLES.mkdir(exist_ok=True)
HIGHER = dict(M15="H4", M5="H1")          # 17枚目の例は 4時間足→15分足。5分足→1時間足は AI
G = ("g2_flip", "g3_ma", "g4_osc", "g5_pa")
NAMES = dict(g2_flip="線", g3_ma="移動平均", g4_osc="オシレーター", g5_pa="値動き")


def moments(book, tf, htf, P):
    """各足 i: p = 直近 w 本の一番の端。上位足の向きの側だけ。ダウ(=1つ)に加えて2つ以上ある足の表。"""
    hb = book.bar(htf)
    state, ext = book.dow(htf)
    out = []
    for s in (1, -1):
        D = book.side(tf, s, P)
        n = np.searchsorted(hb.end.values, D.end, side="right")
        w = P["w"]
        for i in range(300, len(D.c)):
            m = n[i] - 1
            if m < 0 or state[m] != s:
                continue
            p = i - w + 1 + int(np.argmin(D.l[i - w + 1:i + 1]))
            flip = F.flip_line(D, p, i, P)
            flags = (flip is not None, F.ma_touch(D, p, i, P), F.oscillator(D, p, i, P)[0], F.price_action(D, p, i, P) is not None)
            k = 1 + sum(flags)
            if k < 3:
                continue
            h = np.searchsorted(D.sh, p - P["k"])          # p より前に確定した入る足の山
            top_i = int(D.sh[h - 1]) if h else 0
            out.append((s, i, p, top_i, int(ext[m]), k, *flags))
    return pd.DataFrame(out, columns=["side", "i", "p", "swing", "hwave", "n", *G])


def levels(x):
    """組ごとの行。入り = 同じ端(p)で最初にそろった足。"""
    for name, f in (("5つ全部", x.n == 5), ("ちょうど4つ", x.n == 4), ("ちょうど3つ", x.n == 3), ("4つ以上", x.n >= 4), ("3つ以上", x.n >= 3)):
        yield name, x[f]


def count_rows(x, nd, nw, **meta):
    rows = []
    for name, d in levels(x):
        e = d.drop_duplicates(["side", "p"])
        op = len(e.drop_duplicates(["side", "swing"]))
        coarse = len(e.drop_duplicates(["side", "hwave"]))
        rows.append(dict(**meta, 根拠=name, そろった足=len(d), 入り=len(e), 別々の機会=op, 上位足の波で数えた機会=coarse,
                         入り_一日=round(len(e) / nd, 3), 入り_週=round(len(e) / nw, 2),
                         機会_一日=round(op / nd, 3), 機会_週=round(op / nw, 2)))
    return rows


def rr_to_top(book, tf, P, x):
    """入り = 判断の足の終値、損切り = 端の ATR×0.5 外、利確 = 押しの前の山。比が2以上かだけ(届いたかは見ない)。"""
    out = []
    for r in x.itertuples():
        D = book.side(tf, r.side, P)
        entry, stop = D.c[r.i], D.l[r.p] - P["stop"] * D.a[r.p]
        top = D.h[r.swing:r.p + 1].max()
        out.append((top - entry) / (entry - stop) if entry > stop else np.nan)
    return np.array(out)


def main():
    m1 = F.load_m1()
    book = F.Book(m1)
    nd, nw = F.calendar(m1)
    rows, singles, rrs = [], [], []
    variants = [("元の値", {})] + [(f"{k}={v}", {k: v}) for k, vals in (
        ("tol", (0.1, 0.5, 1.0)), ("w", (3, 10)), ("pa", ("pin", "pin,engulf")), ("osc", ("cross",)),
        ("pin", (1.5, 3.0)), ("div", (30, 120)), ("look", (100, 500)), ("ema", (20,)), ("k", (3, 8))) for v in vals]
    for tf in ("M15", "M5"):
        for htf in ("H4", "H1"):
            main_pair = htf == HIGHER[tf]
            for name, change in (variants if main_pair else variants[:1]):
                P = dict(F.BASE, **change)
                bk = F.Book(m1, P) if "k" in change else book
                bk._b = book._b
                x = moments(bk, tf, htf, P)
                rows += count_rows(x, nd, nw, 足=tf, 上位足=htf, 主=main_pair, 変えた値=name)
                print(tf, htf, name, len(x), flush=True)
                if main_pair and name == "元の値":
                    x = x.assign(time=[pd.Timestamp(bk.side(tf, r.side, P).end[r.i]) for r in x.itertuples()])
                    x.to_csv(TABLES / f"moments_{tf}.csv.gz", index=False)
                    e = x[x.n >= 3].drop_duplicates(["side", "p", "n"]).copy()
                    e["rr_top"] = rr_to_top(bk, tf, P, e).round(2)
                    for label, d in levels(e):
                        d = d.drop_duplicates(["side", "p"])
                        ok = d[d.rr_top >= 2]
                        rrs.append(dict(足=tf, 上位足=htf, 根拠=label, 入り=len(d), 前の山まで2倍以上_入り=len(ok),
                                        別々の機会=len(ok.drop_duplicates(["side", "swing"])), 一日=round(len(ok.drop_duplicates(["side", "swing"])) / nd, 3),
                                        週=round(len(ok.drop_duplicates(["side", "swing"])) / nw, 2)))
                    e[e.n == 5].to_csv(TABLES / f"all_five_{tf}.csv", index=False, encoding="utf-8-sig")
                    e4 = x[x.n >= 4].drop_duplicates(["side", "p"])
                    e4.to_csv(TABLES / f"four_or_more_{tf}.csv", index=False, encoding="utf-8-sig")
        # 根拠1つずつが、向きのある足の何割で出るか
        D_rows = []
        P = F.BASE
        state = book.dow(HIGHER[tf])[0]
        hend = book.bar(HIGHER[tf]).end.values
        tot, hit = 0, np.zeros(4)
        for s in (1, -1):
            D = book.side(tf, s)
            n = np.searchsorted(hend, D.end, side="right") - 1
            for i in range(300, len(D.c)):
                if n[i] < 0 or state[n[i]] != s:
                    continue
                p = i - P["w"] + 1 + int(np.argmin(D.l[i - P["w"] + 1:i + 1]))
                tot += 1
                hit += (F.flip_line(D, p, i, P) is not None, F.ma_touch(D, p, i, P), F.oscillator(D, p, i, P)[0], F.price_action(D, p, i, P) is not None)
        singles.append(dict(足=tf, 上位足=HIGHER[tf], 向きのある足=tot, **{NAMES[g] + "_割合": round(v / tot, 4) for g, v in zip(G, hit)}))
    pd.DataFrame(rows).to_csv(TABLES / "scan_counts.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(rrs).to_csv(TABLES / "scan_rr.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(singles).to_csv(TABLES / "scan_each_ground.csv", index=False, encoding="utf-8-sig")


def pairs():
    rows = []
    for pair in ("EURJPY", "EURUSD", "GBPUSD", "AUDUSD"):
        m1 = F.load_m1(pair)
        book = F.Book(m1)
        nd, nw = F.calendar(m1)
        for tf in ("M15", "M5"):
            x = moments(book, tf, HIGHER[tf], F.BASE)
            rows += count_rows(x, nd, nw, 注="所有者に確認中(ほかの通貨を見てよいか)", 通貨=pair, 足=tf, 上位足=HIGHER[tf])
            print(pair, tf, len(x), flush=True)
    pd.DataFrame(rows).to_csv(TABLES / "scan_pairs.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    pairs() if sys.argv[1:] == ["pairs"] else main()
