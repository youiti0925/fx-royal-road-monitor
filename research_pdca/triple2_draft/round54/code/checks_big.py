"""54回目 点検役: 大きい波の全部の入り(版1・版2)を1件ずつ。数えた線の名前・値段、線の今の状態、形がこわれていないか。
判断の足より後は読まない。成績は計算しない。   python checks_big.py <collect.py の pickle のフォルダ>"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "big_wave/code"))
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import checks_small as K
import rules as Q

K.MIN["M5"] = 5


def own_h4(m, T):
    """自分で作った4時間足(ニューヨーク17時区切り)。T までに閉じた物だけ。"""
    m = m[m.index < T]
    key = (m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).floor("4h")
    g = m.groupby(key)
    d = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last(), t=g.o.apply(lambda v: v.index[0])))
    now = (pd.Timestamp(T).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).floor("4h")
    return d[d.index < now]


def state(d, s, level, start, need):
    """線の逆側へ終値で ATR0.3 以上 抜けたか。need: 次の足の続きも要る。戻り値: (今割れたままか, 割れた回数)。"""
    o, c = s * d.o.values, s * d.c.values
    y, now, n = np.broadcast_to(level, len(c)), 0, 0
    for j in range(start, len(c)):
        for k in (-1, 1):
            if k * (c[j] - y[j]) > 0.3 * d.a.values[j] and (not need or (j + 1 < len(c) and K.cont(o, c, j, k))):
                n += int(k < 0 and now >= 0)
                now = k
    return now < 0, n


def main():
    res = Path(sys.argv[1])
    new, old = (pickle.loads((res / f"b_{n}.pkl").read_bytes()) for n in ("all", "base"))
    m = K.m1()
    m5 = K.bars_of(m, "M5")
    J = Q.load()
    out = []
    for ver in ("ver1", "ver2"):
        d = J.choose(ver == "ver2")
        assert list(d.time) == list(new[ver].time)
        was = set(zip(old[ver].time, old[ver].side))
        for no, r in enumerate(d.itertuples(), 1):
            s = 1 if r.side == "long" else -1
            T = pd.Timestamp(r.time)
            x = J.record(r)
            h4 = own_h4(m, T)
            pc = h4.c.shift(1).fillna(h4.c)
            tr = np.maximum(h4.h - h4.l, np.maximum((h4.h - pc).abs(), (h4.l - pc).abs())).values
            a = np.full(len(h4), np.nan)
            a[13] = tr[:14].mean()
            for i in range(14, len(h4)):
                a[i] = (a[i - 1] * 13 + tr[i]) / 14
            h4["a"] = a
            study = J.book.view(s, "H4", np.datetime64(T))
            assert len(study) == len(h4) and np.allclose((s * h4.c).values, study.c.values), "4時間足が合わない"
            entry = s * r.entry
            first = max(0, len(h4) - Q.Rc.L.PERIOD)
            names, bad, lines_at = [], [], []

            def judge(name, level, start):
                now = level[-1] if np.ndim(level) else level
                lines_at.append(float(now))
                b1, _ = state(h4, s, level, start, True)
                b2, nb = state(h4, s, level, start, False)
                names.append(f"{name} {s * now:.3f}(入る値段から {(entry - now) * 100:.0f}pips 支え側、割れた回数{nb})")
                if now > entry: bad.append(name + ":逆側")
                if b1: bad.append(name + ":割れたまま")
                elif b2: bad.append(name + ":終値だけなら割れたまま")
                if abs(now - s * r.g1) < 0.5 * a[-1]: bad.append(name + ":利確の線")
            if x["slant_ok"]:
                ln = x["lines"]["support"]["final"]
                judge("斜めの線", ln["ya"] + ln["slope"] * (np.arange(len(h4)) - ln["a"]), ln["b"])
                names[-1] += f"[端 {h4.t.iloc[ln['a']]:%m/%d %H時}・{h4.t.iloc[ln['b']]:%m/%d %H時}、触れた{len(ln['touches'])}回、実体を横切る={ln['body']}]"
            for z in x["flips"]:
                judge("役目が逆の線", z["lo"], z["m"] + 1)
                names[-1] += f"[2回止まった {h4.t.iloc[z['a']]:%m/%d}・{h4.t.iloc[z['b']]:%m/%d}→抜け {h4.t.iloc[z['m']]:%m/%d}→反発 {h4.t.iloc[z['r']]:%m/%d}]"
            hs, ls = Q.Rc.L.swings(study)
            pr = np.r_[study.h.values[hs[hs >= first]], study.l.values[ls[ls >= first]]]
            for nm in x["level_ok"]:
                p = s * (r.neck if nm == "ネック" else r.stop3)
                near = pr[np.abs(pr - p) <= Q.Rc.L.SAME * study.atr.values[-1]]
                judge(f"{nm}の所の{len(near)}回止まった値段", float(np.median(near)), first)
            # 形(5分足)
            t, tb = int(r.i), int(r.brk_i)
            b = m5.iloc[:t + 1]
            assert b.index[-1] + pd.Timedelta(minutes=5) == T
            o, c, at = s * b.o.values, s * b.c.values, b.a.values
            h, l = (b.h.values, b.l.values) if s > 0 else (-b.l.values, -b.h.values)
            y = dict(ver=ver, no=no, time=r.time, side=r.side, kind=r.kind, form=r.form or r.shape, new=(r.time, r.side) not in was, entry=r.entry, stop=r.stop3, goal=r.g1,
                     lines=" / ".join(names), line_faults=" ".join(bad), axis_a=x["axis_a"], axis_c=x["axis_c"], h4_with=x["favour"]["H4"], d_with=x["favour"]["D"],
                     retrace=r.retrace, pattern_retrace=r.pattern_retrace, wave_start=r.wave_start, wave_end=r.wave_end)
            if r.kind in ("S", "T"):
                p, q, c1, c2 = (int(getattr(r, k)) for k in ("s", "b", "c1", "c2"))
                line = lambda i: h[p] + (h[q] - h[p]) / (q - p) * (np.asarray(i, float) - p)
                other = lambda i: l[c1] + (l[c2] - l[c1]) / (c2 - c1) * (np.asarray(i, float) - c1)
                k = np.arange(c1, t + 1)
                y["left_other_side"] = int((c[k] < other(k) - 0.3 * at[k]).sum())
                made, n0, sb = max(q, c2), q + 1, int(r.low_i)
            else:
                n1, n2 = int(r.neck1_i), int(r.neck_i)
                line = (lambda i: h[n1] + (h[n2] - h[n1]) / (n2 - n1) * (np.asarray(i, float) - n1)) if r.form == "hs" and n1 != n2 else (lambda i: h[n2] + 0.0 * np.asarray(i, float))
                made, n0 = int(r.low2_i), n2 + 1
                sb = int(r.right_i) if r.form == "hs" else int(r.anchor_i)
                y["shoulder_or_bottom_passed"] = bool((l[sb + 1:t + 1] < l[sb]).any())
                if r.form != "hs":
                    y["top_between"] = round(float((h[int(r.test1_i) + 1:made].max() - line(n2)) / at[t]), 2)
            k = np.arange(sb + 1, t + 1)
            y["stop_hit"] = bool((l[k] <= s * r.stop3).any() or (l[k] <= l[sb] - 0.5 * at[k]).any())
            k = np.arange(n0, tb)
            over = k[c[k] > line(k) + 0.3 * at[k]]
            y["used"] = sum(K.cont(o, c, j) for j in over)
            y["failed_bars"] = len(over)
            y["still_outside"] = bool(len(over) and (c[over[-1]:tb + 1] > line(np.arange(over[-1], tb + 1))).all())
            y["broke_ok"] = bool(c[tb] > line(tb) + 0.3 * at[tb] - 1e-6 and K.cont(o, c, tb))
            back = bool(c[tb] < o[tb] or c[tb] < c[tb - 1])
            y["prev_close_atr"] = round(float((c[tb - 1] - line(tb - 1)) / at[tb - 1]), 2)
            y["not_a_break"] = bool(back and y["prev_close_atr"] > 0.3)
            tip = l[sb]                                              # 形の一番端(損切りの元)。一番近い数えた線まで届いているか(pips)
            y["tip_to_line_pips"] = round(min((tip - v) * 100 for v in lines_at), 1) if lines_at else None
            y["wait_break"], y["wait_return"] = tb - made, t - tb
            if r.kind in ("B", "T"):
                k = np.arange(tb + 1, t)
                z = (line(k) - c[k]) / at[k]
                y["back_in_03"], y["back_in_worst"] = int((z > 0.3).sum()), round(float(z.max()), 2)
            out.append(y)
    x = pd.DataFrame(out)
    x.to_csv(HERE.parent / "checks_big.csv", index=False, encoding="utf-8-sig")
    print(x.drop(columns=["lines"]).to_string())
    for q in x[x.ver == "ver1"].itertuples():
        print(q.no, q.time, q.side, q.kind, "NEW" if q.new else "", "|", q.lines, "|", q.line_faults)
    gone = [z for z in zip(old["ver1"].time, old["ver1"].side) if z not in set(zip(new["ver1"].time, new["ver1"].side))]
    print("版1で消えた", gone)


if __name__ == "__main__":
    main()
