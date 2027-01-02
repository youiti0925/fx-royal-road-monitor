"""round40: 今の作り(T0)が、週に何回分の機会を、どの段で失うか。big_wave の choose と同じ順で数え、最後が 44回・15 と合うことを確かめる。
「別々の機会」= 同じ押し(向きと波の端)か、同じ向きで4時間以内は1つ。成績は計算しない。 python funnel40.py -> funnel.csv"""
import lib40 as B
from lib40 import F, Q, Rc, np, pd
import gen40 as N
import tab40 as T
from common import pivot_flags


def free_patterns(X):
    """波も帯も見ない、5分足の二番底(天井)だけ: 同じ高さ(ATR×0.5)の谷2つ(6本以上離れる)→ 間の山を終値で ATR×0.3 抜ける(12〜136本)。"""
    h, l, c, a = X.h, X.l, X.c, X.a
    hi, lo = pivot_flags(h, l, F.PIVOT)
    sh, sl = np.nonzero(hi)[0], np.nonzero(lo)[0]
    out = {}
    for x, p2 in enumerate(sl):
        for p1 in sl[:x][::-1]:
            if p2 - p1 > F.MAXLEN:
                break
            if p2 - p1 < F.GAP or not abs(l[p1] - l[p2]) <= F.SAME * a[p1]:
                continue
            if l[p1:p2 + 1].min() < min(l[p1], l[p2]):
                break
            q = sh[np.searchsorted(sh, p1 + 1):np.searchsorted(sh, p2)]
            if not len(q):
                continue
            nb = int(q[np.argmax(h[q])])
            seg = slice(p2 + F.PIVOT, min(p1 + F.MAXLEN, len(c) - 1) + 1)
            go = np.nonzero(c[seg] >= h[nb] + F.BRK * a[seg])[0]
            if len(go):
                t = seg.start + int(go[0])
                if t - p1 >= F.MINLEN and l[p2:t + 1].min() >= min(l[p1], l[p2]) - F.STOP * a[t] and (c[nb + 1:t] < h[nb] + F.BRK * a[nb + 1:t]).all():
                    out[nb] = t
            break
    return out


def waves(X):
    starts, pulls = set(), {}
    for t in range(1, len(X.c)):
        w = X.wave(t)
        if w is None or X.daily[w.jd] == "down" or w.i0 >= w.e4:
            continue
        starts.add(w.i0)
        r = (w.end - X.l[t]) / (w.end - w.start)
        pulls[(w.i0, w.e5)] = max(pulls.get((w.i0, w.e5), 0), r)
    return starts, pulls


def main():
    K = N.Kit("USDJPY")
    book, rows, wk = K.book, K.big_rows, len(B.WEEKS)
    out = []

    def put(step, sep, entries=None, note=""):
        out.append(dict(段=step, 別々の数=sep, 週に=round(sep / wk, 3), 入りの行=entries if entries is not None else "", 週1回に対して=f"{100 * sep / wk:.0f}%", 週3回に対して=f"{100 * sep / wk / 3:.0f}%", メモ=note))
        print(out[-1], flush=True)

    free = sum(len(free_patterns(K.leg[s])) for s in (1, -1))
    put("形: どこでもよい(5分足の二番底・二番天井だけ)", free, note="波も帯も見ない数")
    big = {s: waves(K.big[s]) for s in (1, -1)}
    leg = {s: waves(K.leg[s]) for s in (1, -1)}
    put("波全体: 別々の大きい波(始まりで数える)", sum(len(v[0]) for v in big.values()), note="端から4時間足250本(約2か月)の中の一番端から引く")
    put("波全体: 38.2%まで戻った押し", sum(r >= .382 for v in big.values() for r in v[1].values()), note="1つの押しを1つの機会と数える限り、約30が上限(日足が逆の時を除いた数。下の46は除く前)")
    put("波全体: 50%まで戻った押し", sum(r >= .5 for v in big.values() for r in v[1].values()))
    put("最後の波(4時間足の1つの上げ下げ): 別々の波", sum(len(v[0]) for v in leg.values()), note="比べる数。今の作りは使っていない")
    put("最後の波: 38.2%まで戻った押し", sum(r >= .382 for v in leg.values() for r in v[1].values()))
    put("最後の波: 50%まで戻った押し", sum(r >= .5 for v in leg.values() for r in v[1].values()))

    def sep(d):
        return T.groups(d)
    d = rows
    put("波全体の押しの中で形が抜けた・戻った(帯は見ない)", sep(d), len(d))
    z = d[(d.retrace >= F.ZONE[0]) & (d.retrace <= F.ZONE[1])]
    put("同じ。帯 38.2〜78.6% の中", sep(z), len(z))
    back = d.kind.isin(Rc.RETURNS)
    d = pd.concat([d[back], Q.next_bar(book, d[~back].reset_index(drop=True))], ignore_index=True).astype({k: int for k in ("i", "brk_i", "end_i", "low_i", "wave_end_h4")})
    d = Q.higher_zone(d)
    put("＋次の足も続く・日足が逆でない", sep(d), len(d))
    d = Q.line_stop(book, d)
    d = d[[not Q.dead(book, r) for r in d.itertuples()]]
    put("＋損切りに触れた形は終わり", sep(d), len(d))
    d = d.assign(g1=d.wave_end, g_tf="H4", g_bar=d.wave_end_h4, g_name="大きい波の端")
    names = {"K03": "指標の前後60分を外す", "K05": "158〜162円の買いを外す", "K06": "急な値動きを外す", "K10": "すぐ先の壁", "K25": "せばまる線の中を外す",
             "K27": "抜けの前のため", "K30": "根拠2つ以上", "K40": "帯の中の反転の足", "K49": "5つの見方のうち3つ以上", "K50": "6つの質問(1・2・5・6番)"}
    alone = {k: int(sum(rule(r, K.J.record(r), True) for r in d.itertuples())) for k, rule in Q.RULES.items()}
    n0 = len(d)
    for k, rule in Q.RULES.items():
        before = sep(d)
        d = d[np.array([rule(r, K.J.record(r), True) for r in d.itertuples()], bool)]
        put(f"＋{names[k]}({k})", sep(d), len(d), note=f"この決まりだけなら {alone[k]}/{n0} 行が残る")
    f = K.J.choose()
    put("＋1つの押しに型ごと1回・利確が損切りの2倍以上 = 今の作り", sep(f), len(f), note="1つのネックで抜け1回・戻り1回までにすると別の表")
    assert len(f) == 44 and len(Q.scenes(f)) == 15, (len(f), len(Q.scenes(f)))
    pd.DataFrame(out).to_csv(B.OUT / "funnel.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
