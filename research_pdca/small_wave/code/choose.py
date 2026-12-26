"""通った行から、数える入りを選ぶ(形・押しごとの最初 → 1時間あけ → 首の線1本につき1回)と、足の組をまたぐ一覧。"""
import numpy as np
import pandas as pd

import values as V


def select(d, times):
    """d: 1つの足の組の通った行(作った順)。times: 入る足の始まりの時刻(首の点の名前に使う)。"""
    if not len(d):
        return d
    gap = pd.Timedelta(hours=V.num("A77"))
    out = []
    for e in ("抜け", "戻り"):
        x = d[d.etype == e]
        parts = []
        for f in V.words("A79"):
            y = x[x.form == f]
            if not len(y):
                continue
            y = y.sort_values(["i", "side"], kind="stable")
            if V.on("A80"):
                y = y.drop_duplicates(["side", "start_p", "end_i"])
            parts.append(y.drop_duplicates(["i", "side"]))
        if not parts:
            continue
        y = pd.concat(parts)
        y = y.assign(_t=pd.to_datetime(y.time)).sort_values(["_t", "side", "form", "ladder"], kind="stable")
        last, keep = {}, []
        for t, s in zip(y._t, y.side):
            ok = s not in last or t - last[s] > gap or V.num("A77") < 0
            keep.append(ok)
            if ok:
                last[s] = t
        out.append(y[keep])
    if not out:
        return d.iloc[:0]
    y = pd.concat(out)
    order = {e: n for n, e in enumerate(V.words("A78"))}           # 同じ足で抜けと戻り: 先に書いた方を残す
    y = y.sort_values(["_t", "side", "etype"], key=lambda c: c.map(order) if c.name == "etype" else c, kind="stable")
    y = y.drop_duplicates(["_t", "side"]).sort_values("_t", kind="stable")
    if V.on("A81"):
        neck = []
        for r in y.to_dict("records"):
            if r["form"] == "SH":
                pts = (r["s_i"], r["b_i"])
            elif r["form"] == "HS":
                pts = (r["hs_n1"], r["hs_n2"])
            else:
                pts = (r["a1"], None)
            neck.append((r["side"], r["etype"], *(None if p is None else str(times[int(p)]) for p in pts)))
        y = y[~pd.Series(neck, index=range(len(y))).duplicated().values]
    return y.drop(columns="_t").reset_index(drop=True)


def pool(per):
    """per: {組: 選んだ行}。足の組をまたいで、同じ向きで A82 時間以内は1つ。
    同じ時刻・同じ向きが2つの組にある時は、A83 の順で先の組を残す(並べ替えは全部 stable)。"""
    parts = [per[n] for n in V.words("A83") if n in per and len(per[n])]
    if not parts:
        return pd.DataFrame()
    d = pd.concat(parts, ignore_index=True)
    d["_t"] = pd.to_datetime(d.time)
    d["_rank"] = d.ladder.map({n: k for k, n in enumerate(V.words("A83"))})
    d = d.sort_values(["side", "_t", "_rank"], kind="stable")
    hours = pd.Timedelta(hours=V.num("A82"))
    keep, last = [], {}
    for side, t in zip(d.side, d._t):
        ok = side not in last or t - last[side] > hours
        keep.append(ok)
        if ok:
            last[side] = t
    d = d[keep].sort_values(["_t", "side", "_rank"], kind="stable")
    return d.drop(columns=["_t", "_rank"]).reset_index(drop=True)
