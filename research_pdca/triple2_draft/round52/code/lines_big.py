"""点検(52回目): 大きい波の入りで根拠に数えた線(4時間足だけ)を1本ずつ見る。判断の足まで。成績は計算しない。"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE.parents[2] / "big_wave/code"))
import numpy as np, pandas as pd
import rules as Q, record as Rc, lines as L
BRK = 0.3


def crossings(c, y, a):
    st = n = 0
    for u, v, w in zip(c, np.broadcast_to(y, len(c)), a):
        now = 1 if u > v + BRK * w else (-1 if u < v - BRK * w else 0)
        n += bool(now and st and now != st)
        st = now or st
    return int(n), int(st)


def look(book, r, x):
    s = 1 if r.side == "long" else -1
    T = np.datetime64(pd.Timestamp(r.time))
    h4 = book.view(s, "H4", T); n = len(h4); e = s * r.entry
    o, c, a = (h4[k].values for k in "o c atr".split())
    out = dict(side=r.side, time=r.time, kind=r.kind, entry=r.entry, dir_h4=x["favour"]["H4"], axes=Q.axis_count(r, x), five=x["five"])
    ln = x["lines"]["support"]["final"]
    if ln:
        y = ln["ya"] + ln["slope"] * (np.arange(n) - ln["a"]); body = (np.minimum(o, c) < y) & (y < np.maximum(o, c))
        pt = max([ln["b"]] + ln["touches"])
        nb, side = crossings(c[ln["b"]:], y[ln["b"]:], a[ln["b"]:])
        out.update(sl_value=round(s * y[-1], 3), sl_wrong_side=bool(y[-1] > e), sl_bodies_between=int(body[ln["a"] + 1:ln["b"]].sum()),
                   sl_closed_under_after=int((c < y - BRK * a)[ln["b"] + 1:].sum()), sl_still_broken=side == -1, sl_inner=len(ln["touches"]),
                   sl_dist_atr=round((e - y[-1]) / a[-1], 2), sl_low_dist_atr=round((s * r.low - y[-1]) / a[-1], 2), sl_age=n - 1 - pt)
    hs, ls = L.swings(h4); first = max(0, n - L.PERIOD)
    pr = np.r_[h4.h.values[hs[hs >= first]], h4.l.values[ls[ls >= first]]]
    for k, p in (("neck", s * r.neck), ("stop", s * r.stop), ("goal", s * r.g1)):
        near = pr[np.abs(pr - p) <= L.SAME * a[-1]]; nb, side = crossings(c[first:], p, a[first:])
        out.update({f"{k}_touches": len(near), f"{k}_median": round(float(s * np.median(near)), 3) if len(near) else None, f"{k}_breaks": nb, f"{k}_last_side": side,
                    f"{k}_wrong_side": bool(len(near) and np.median(near) > e)})
    fl = []
    for z in x["flips"]:
        m = (z["lo"] + z["hi"]) / 2; nb, side = crossings(c[first:], m, a[first:])
        fl.append(dict(lo=round(s * z["lo"], 3), hi=round(s * z["hi"], 3), wrong_side=bool(e < z["lo"]), inside=bool(z["lo"] <= e < z["hi"]),
                       touches=int((np.abs(pr - m) <= L.SAME * a[-1]).sum()), breaks=nb, still_broken=side == -1))
    out["flips"] = json.dumps(fl, ensure_ascii=False)
    # 良い線だけで数え直す(word: 逆側・割れたままの線を外す)
    sl_ok = bool(ln) and not out["sl_wrong_side"] and not out["sl_still_broken"]
    st_ok = out["stop_touches"] >= 3 and not out["stop_wrong_side"] and out["stop_last_side"] != -1
    fl_ok = [f for f in fl if not f["wrong_side"] and not f["still_broken"]]
    line = bool(sl_ok or st_ok or fl_ok)
    axes = int(r.retrace >= Q.AXIS_A_FROM) + 1 + int(bool(fl_ok)); five = x["five"] - int(bool(x["line_below"])) + int(line)
    neck_ok = out["neck_touches"] >= 3
    out.update(code_line_below=x["line_below"], code_drawable=x["drawable"],
               q2_only_wrong=bool(x["drawable"] and not (line or neck_ok)), q2_only_neck=bool(x["drawable"] and not line and neck_ok),
               axes_word=axes, five_word=five, line_word=line, keep_word=bool(axes >= Q.AXES_MIN and five >= Q.FIVE_MIN and (line or neck_ok)),
               keep_word_line_needed=bool(axes >= Q.AXES_MIN and five >= Q.FIVE_MIN and line))
    if r.form == "hs":
        E = book.side[s]["E"]; n1, n2, q = int(r.neck1_i), int(r.neck_i), int(r.right_i)
        i = np.arange(n2 + 1, q + 1); yy = E.h.values[n1] + (E.h.values[n2] - E.h.values[n1]) / (n2 - n1) * (i - n1)
        out["neck_broken_early"] = int((E.c.values[i] >= yy + BRK * E.atr.values[i]).sum())
    return out


if __name__ == "__main__":
    J = Q.load()
    for name, sell in (("ver1", False), ("ver2", True)):
        d = J.choose(sell); print(name, len(d))
        t = pd.DataFrame([look(J.book, r, J.record(r)) for r in d.itertuples()])
        t.to_csv(OUT / f"lines_big_{name}.csv", index=False, encoding="utf-8-sig")
        if name == "ver1":
            print(t.T.to_string())
        else:
            print(t.keep_word.sum(), t.keep_word_line_needed.sum())
    for lab, kw in (("k28 on", {}), ("k28 off", dict(k28=False))):
        for sell in (False, True):
            d = J.choose(sell, **kw); print(lab, "ver2" if sell else "ver1", len(d), d.kind.value_counts().to_dict())
