"""round33: 段ごとの数。python steps33.py。成績は計算しない。"""
import itertools

import lib33 as B
from lib33 import pd, np
import rules33 as Q

OUT = B.OUT


def cfg(rules, rows=("end", "s_end"), **kw):
    return {**Q.BASE, "rules": rules, "rows": rows, **kw}


def add(rules, *new, drop=()):
    return tuple(k for k in rules if k not in drop) + new


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = Q.Ctx(Q.load_book())
    s0 = Q.choose(ctx, Q.BASE)
    ref = pd.read_csv(B.HERE.parent / "round31/scenes_req.csv", encoding="utf-8-sig")
    assert Q.count(s0) == "15 / 23" and list(s0.time) == list(ref.sort_values(["time", "side"]).time) and np.allclose(s0.entry, ref.sort_values(["time", "side"]).entry)
    print("reproduced round31: 15 / 23")
    steps, chain = [], [("0 round31 の再現", cfg(Q.OLD, ("old", "s_old")))]
    r = Q.OLD
    chain.append(("1 波の端の直し", cfg(r)))
    r = add(r, "K27_H4")
    chain.append(("3a 抜けのしるし(上の足と同じ向き)", cfg(r)))
    r = add(r, "K23")
    chain.append(("3b 水平の線の4つのふるい", cfg(r)))
    r = add(r, "K48")
    chain.append(("3c 迷うなら入らない", cfg(r)))
    r = add(r, "K50_Q3")
    chain.append(("3d 上と下の足が同じ向き", cfg(r)))
    r = add(r, "K49N", drop=("K49",))
    chain.append(("3e 指標の票では通れない", cfg(r)))
    chain.append(("4 戻り2回は点にする(=主の版)", cfg(r, ("free", "s_end"))))
    assert set(r) == set(Q.NEW)
    prev = None
    for name, c in chain:
        d = Q.choose(ctx, c)
        k = Q.keys(d)
        steps.append(dict(step=name, scenes=len(Q.scenes(d)), entries=len(d),
                          removed=len(prev - k) if prev is not None else "", added=len(k - prev) if prev is not None else ""))
        prev = k
        d.to_csv(OUT / f"step_{name.split()[0]}.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(steps).to_csv(OUT / "steps.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(steps).to_string(index=False), flush=True)

    # 段を1つだけ(端の直し済みの round31 に足す)、別の読み
    one = [("端の直しだけ", cfg(Q.OLD)),
           ("+抜けのしるし(上の足)", cfg(add(Q.OLD, "K27_H4"))),
           ("+抜けのしるし(上の足+値動きが小さくなる:AIの仮定)", cfg(add(Q.OLD, "K27_H4", "K27_SHRINK"))),
           ("+水平の線の4ふるい(必須)", cfg(add(Q.OLD, "K23"))),
           ("+迷うなら入らない", cfg(add(Q.OLD, "K48N"))),
           ("+迷うなら入らない(指標を除く読み)", cfg(add(Q.OLD, "K48_NOIND"))),
           ("+上と下の足(15分)", cfg(add(Q.OLD, "K50_Q3"))),
           ("+上と下の足(1時間の読み)", cfg(add(Q.OLD, "K50_Q3H1"))),
           ("指標の票では通れない(指標でない3つ)", cfg(add(Q.OLD, "K49N", drop=("K49",)))),
           ("指標は2+指標1でもよい(ゆるい読み)", cfg(add(Q.OLD, "K49_2", drop=("K49",)))),
           ("戻り2回は点にするだけ", cfg(Q.OLD, ("free", "s_end")))]
    rows = [dict(item=n, count=Q.count(Q.choose(ctx, c))) for n, c in one]
    # 主の版から1つ外す / 別の読みに差し替える
    m = Q.MAIN
    for name, k in (("抜けのしるし(上の足)", "K27_H4"), ("水平の線の4ふるい", "K23"), ("迷うなら入らない", "K48"),
                    ("上と下の足", "K50_Q3"), ("指標の直し(丸ごと)", "K49N")):
        rows.append(dict(item="主の版から外す: " + name, count=Q.count(Q.choose(ctx, {**m, "rules": add(m["rules"], drop=(k,))}))))
    for name, new, old in (("上と下の足=1時間の読み", "K50_Q3H1", "K50_Q3"), ("指標ゆるい読み", "K49_2", "K49N")):
        rows.append(dict(item="主の版で差し替え: " + name, count=Q.count(Q.choose(ctx, {**m, "rules": add(m["rules"], new, drop=(old,))}))))
    for k in m["rules"]:
        if k not in ("K27_H4", "K23", "K48", "K50_Q3", "K49N"):
            rows.append(dict(item="主の版から外す: " + k, count=Q.count(Q.choose(ctx, {**m, "rules": add(m["rules"], drop=(k,))}))))
    pd.DataFrame(rows).to_csv(OUT / "single.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False), flush=True)

    # 読みの組み合わせ(主の版と、端の直しだけの版)
    grid, month, diff = [], {}, []
    for base_name, base in (("主の版(言葉どおり全部)", Q.MAIN), ("端の直しだけ(round31の決まり)", cfg(Q.OLD))):
        for sell4h, target, zone, line in itertools.product((False, True), ("wave", "near"), (B.ZONE_WIDE, B.ZONE_NARROW), ("3点", "所有者の線")):
            rows_ = (base["rows"][0], "s_end" if line == "3点" else "o_end")
            d = Q.choose(ctx, {**base, "rows": rows_, "sell4h": sell4h, "target": target, "zone": zone})
            tag = f"{'売り4h' if sell4h else '売り同じ'}|{'波の端' if target == 'wave' else '手前の山谷'}|{'38-79' if zone == B.ZONE_WIDE else '50-62'}|{line}"
            f = Q.scenes(d)
            mon = f.time.astype(str).str[:7].value_counts()
            grid.append(dict(base=base_name, sell="4時間足に合わせる" if sell4h else "買いと同じ", target="波の端" if target == "wave" else "手前の山谷",
                             zone="38.2-78.6" if zone == B.ZONE_WIDE else "50-61.8", line=line, scenes=len(f), entries=len(d),
                             buy=int((f.side == "long").sum()), sell_n=int((f.side == "short").sum()), per_month=round(len(f) / 42, 2),
                             zero_months=sum(1 for x in Q.MONTHS if x not in mon)))
            month[base_name[:3] + "|" + tag] = mon.reindex(Q.MONTHS, fill_value=0)
    pd.DataFrame(grid).to_csv(OUT / "readings.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(month).to_csv(OUT / "monthly.csv", encoding="utf-8-sig")
    print(pd.DataFrame(grid).to_string(index=False))
