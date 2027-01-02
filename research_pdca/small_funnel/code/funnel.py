"""5分足で入る小さい波の段ごとの数(じょうご)。scan.py の決まりを同じ順で書き直して、どの決まりで消えたかを数える。
scan.py の結果と同じになることを assert で確かめる。どの判定も判断の足(抜けの次の足)まで。勝ち負けは見ない。
使い方: python funnel.py H1|M15"""
import sys

from base import *
import numpy as np

# 段の名前: (番号順の決まり, 出どころ)
NEXT = ("抜けの次の足が同じ向きで続く", "資料 K28")
MARGIN = ("終値が首を ATR×0.3 以上抜ける(P.margin)", "資料 K28")
DB = [("閉じた山(左右3本)の首を終値が越える足(幅なしも含む)", "AI kp=型の山谷の本数"), MARGIN, NEXT,
      ("首の山と抜けの足の間に1本以上", "AI(作り)"),
      ("右の底が左右2本の確定した谷(rpiv)", "AI rpiv"),
      ("抜けの足の安値が右の底を下回らない", "AI(作り)"),
      ("押しの始まりと首の間に左の谷(左右3本)がある", "AI kp"),
      ("首が型の中で一番高い(neckmax)", "AI neckmax"),
      ("左の底が首までで一番安い(leftlow)", "AI leftlow"),
      ("2つの底の差が ATR×0.5 以内(tol)", "資料 K34"),
      ("左の底は押しの始まりより上の足1本以上後(gap)", "AI gap"),
      ("右の底から抜けまでが型の幅の1.0倍以内(ext)", "AI ext"),
      ("その首の最初の抜け(first)", "AI first")]
IHS = [("抜けの次の足が続く足(首の山が押しの後にある)", "資料 K28 / AI kp"),
       ("右肩が左右2本の確定した谷(rpiv)", "AI rpiv"), ("首2の手前に頭の候補の谷(直近6個)", "AI kp・heads"),
       ("首2より高い所が型に無い", "AI neckmax"), ("頭が右肩より ATR×0.5 以上低い(head)", "AI head"),
       ("頭が首2までで一番安い", "AI leftlow"), ("左肩と首1の組がある", "AI kp(作り)"),
       ("頭が2つの首の間で一番安い(headmin)", "AI headmin"), ("左肩が一番安く、頭が ATR×0.5 以上下", "AI head・leftlow"),
       ("首が両肩より上", "AI(作り)"), ("左肩は押しの始まりより上の足1本以上後(gap)", "AI gap"), ("右肩から抜けまでが幅の1.0倍以内(ext)", "AI ext"),
       ("斜めの首を終値が ATR×0.3 以上抜ける", "資料 K28"), ("首の線が両肩より上・最初の抜け", "AI first")]
AFTER = [("損切りにもう触れていない・損の幅がある", "AI(作り)"), ("押しが終わっていない(高値を超えていない)", "AI(作り。押しの定義)"),
         ("利益が損の2倍以上(利確=押しが始まった高値)", "資料 K56(倍率)/ AI 利確の置き場所"),
         ("指標の前後60分でない", "資料 K03"), ("逆向きの急な値動き ATR×3 が直近に無い", "資料 K06(本数はAI)"), ("158〜162円の買いでない", "資料 K05")]


def db_ranks(sh, t, top):
    """1本の足 t について (進んだ一番先の段, その時の点)。段 = 通った決まりの数。"""
    L, p, kp = sh.L, sh.p, sh.p["kp"]
    ph = sh.ph[np.searchsorted(sh.ph, top, side="right"):np.searchsorted(sh.ph, t - kp, side="right")]
    best, info = 0, None
    m = p["margin"]

    def up(k, **pts):
        nonlocal best, info
        if k > best:
            best, info = k, pts

    for N in ph[::-1]:
        N = int(N)
        lv = L.h[N]
        raw = L.c[t] > lv and L.c[t - 1] <= lv
        wide = L.c[t] > lv + m * L.a[t] and L.c[t - 1] <= lv + m * L.a[t - 1]
        if not (raw or wide):
            continue
        up(1, N=N)
        if not wide:
            continue
        up(2, N=N)
        if not sh.cont(t):
            continue
        up(3, N=N)
        if N + 1 >= t:
            continue
        R = N + 1 + int(np.argmin(L.l[N + 1:t]))
        up(4, N=N, R=R)
        if not sh.confirmed(R, t):
            continue
        up(5, N=N, R=R)
        if L.l[t] < L.l[R]:
            continue
        up(6, N=N, R=R)
        pl = sh.pl[np.searchsorted(sh.pl, top, side="right"):np.searchsorted(sh.pl, N)]
        for A in pl[::-1]:
            A = int(A)
            q = dict(N=N, R=R, A=A)
            up(7, **q)
            if p["neckmax"] and L.h[A + 1:t].max() > lv:
                break
            up(8, **q)
            if p["leftlow"] and L.l[A] > L.l[A:N + 1].min():
                continue
            up(9, **q)
            if abs(L.l[A] - L.l[R]) > p["tol"] * L.a[R]:
                continue
            up(10, **q)
            if sh.own[A] - sh.own[top] < p["gap"]:
                continue
            up(11, **q)
            if t - R > p["ext"] * (R - A):
                continue
            up(12, **q)
            if sh.broke_before(N, t, lambda i, v=lv: v + 0 * i):
                break
            up(13, **q)
    return best, info


def ihs_rank(sh, t, top):
    L, p, kp = sh.L, sh.p, sh.p["kp"]
    N2s = sh.ph[np.searchsorted(sh.ph, top, side="right"):np.searchsorted(sh.ph, t - kp, side="right")][-10:]
    if not len(N2s) or not sh.cont(t):
        return 0
    best = 1
    lows = sh.pl[np.searchsorted(sh.pl, top, side="right"):np.searchsorted(sh.pl, t - kp, side="right")]
    for N2 in N2s[::-1]:
        N2 = int(N2)
        if N2 + 1 >= t:
            continue
        R = N2 + 1 + int(np.argmin(L.l[N2 + 1:t]))
        if L.l[t] < L.l[R] or not sh.confirmed(R, t):
            continue
        best = max(best, 2)
        for Hd in lows[-p["heads"]:]:
            Hd = int(Hd)
            if not (Hd < N2 and sh.ispl[Hd]):
                continue
            best = max(best, 3)
            if p["neckmax"] and L.h[Hd:t].max() > L.h[N2]:
                continue
            best = max(best, 4)
            if not L.l[Hd] < L.l[R] - p["head"] * L.a[R]:
                continue
            best = max(best, 5)
            if p["leftlow"] and L.l[Hd] > L.l[Hd:N2 + 1].min():
                continue
            best = max(best, 6)
            for A in lows[:np.searchsorted(lows, Hd)][::-1][:10]:
                A = int(A)
                N1 = A + int(np.argmax(L.h[A:Hd + 1]))
                if not (A < N1 < Hd) or not sh.isph[N1]:
                    continue
                best = max(best, 7)
                if p["headmin"] and L.l[Hd] > L.l[N1:N2 + 1].min():
                    continue
                best = max(best, 8)
                if (p["leftlow"] and L.l[A] > L.l[A:N1 + 1].min()) or not L.l[Hd] < L.l[A] - p["head"] * L.a[A]:
                    continue
                best = max(best, 9)
                if min(L.h[N1], L.h[N2]) <= max(L.l[A], L.l[R]):
                    continue
                best = max(best, 10)
                if sh.own[A] - sh.own[top] < p["gap"]:
                    continue
                best = max(best, 11)
                if t - R > p["ext"] * (R - A):
                    continue
                best = max(best, 12)
                g = (L.h[N2] - L.h[N1]) / (N2 - N1)
                line = lambda i, y=L.h[N1], x=N1, g=g: y + g * (i - x)
                if not sh.breaks_at(t, line):
                    continue
                best = max(best, 13)
                if not (line(A) > L.l[A] and line(R) > L.l[R]) or sh.broke_before(N2, t, line):
                    continue
                best = 14
    return best


def main(htf):
    mk = market()
    days = mk.span()[0]
    ltf = "M5"
    news = F.News("USDJPY")
    ev = []          # 足ごとの段(反転の型)
    after = []       # 型が見つかった後の行
    rets = []        # 戻りで入るの段
    line_rows, dirs = [], []
    for s in (1, -1):
        sh = S.Shapes(mk, htf, ltf, s, dict(S.P), news)
        hl = S.Lines(mk, htf, ltf, s, dict(S.P), news, "htf")
        hl.run()
        sh.lives = hl.found
        L, p = sh.L, sh.p
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        idx = np.arange(max(first, 1), len(L.c) - 1)
        okv = sh.ok[sh.j[idx + 1]]
        have = (sh.top[idx] >= 0) & (sh.low[idx] >= 0)
        hour = pd.DatetimeIndex(L.t[idx])
        dirs.append(pd.DataFrame(dict(t=hour, side=s, ok=okv, pull=okv & have)))
        breaks = []
        for t in idx[okv & have]:
            t = int(t)
            top, low = int(sh.top[t]), int(sh.low[t])
            k, info = db_ranks(sh, t, top)
            ki = ihs_rank(sh, t, top)
            if k or ki:
                ev.append(dict(side=s, t=t, top=top, db=k, ihs=ki, time=str(pd.Timestamp(L.t[t])), **(info or {})))
            if not sh.cont(t):
                continue
            h1, h2 = sh.inverse_hs(t, top, low), sh.double_bottoms(t, top, low)
            assert (h2 is not None) == (k == len(DB)), (t, k)
            assert (h1 is not None) == (ki == len(IHS)), (t, ki)
            hit = h1 or h2
            if hit:
                e = t + 1
                r = sh.shape_row("reversal", "break", e, hit, top, low, t)
                after.append(dict(side=s, t=t, top=top, etype="break", row=r, time=str(pd.Timestamp(L.t[t]))))
                if r:
                    breaks.append((t, e, hit, top, low))
        # 戻りで入る
        for t, e, hit, top, low in breaks:
            line, stop0 = hit["line"], hit["stop_ref"] - p["buf"] * L.a[e]
            left, limit, out, row = False, t + int(max(p["rwait"] * hit["width"], 1)), "wait", None
            for u in range(t + 1, min(limit + 1, len(L.c))):
                lv, a = line(u), L.a[u]
                if L.l[u] <= stop0:
                    out = "stop"
                elif L.c[u] < lv - p["margin"] * a:
                    out = "neck"
                elif L.h[u] > L.h[top]:
                    out = "over"
                elif not sh.ok[sh.j[u]]:
                    out = "dir"
                if out != "wait":
                    break
                if left and L.l[u] <= lv + p["touch"] * a and L.c[u] > lv and L.c[u] > L.o[u] and L.c[u] > L.c[u - 1]:
                    row = sh.shape_row("reversal", "return", u, hit, top, low, t)
                    out = "hit"
                    break
                if L.l[u] > lv + p["away"] * a:
                    left = True
            if out == "wait" and not left:
                out = "noleave"
            rets.append(dict(side=s, t=t, top=top, out=out, width=hit["width"]))
            if out == "hit":
                after.append(dict(side=s, t=t, top=top, etype="return", row=row, time=str(pd.Timestamp(L.t[t]))))
        assert len(sh.run("reversal")) == sum(1 for a in after if a["side"] == s and a["row"])
        line_rows.append(line_funnel(mk, htf, ltf, s, news))
    pd.to_pickle(dict(ev=pd.DataFrame(ev), after=after, rets=pd.DataFrame(rets), lines=line_rows,
                      dirs=pd.concat(dirs), days=days), CACHE / f"funnel_{htf}.pkl")


def line_funnel(mk, htf, ltf, s, news):
    """(3) 線に戻る。線1本ごとに、進んだ一番先の段を数える。"""
    obj = S.Lines(mk, htf, ltf, s, dict(S.P), news, "htf")
    A, L, p = obj.A, obj.L, obj.p
    k, m, n = p["lk"], p["margin"], len(A.c)
    highs, _ = D.pivots(A.h, A.l, k)
    first_t = np.datetime64(D.COUNT_FROM)
    c = dict(pivots=int((A.t[highs] >= first_t).sum()))
    nxt = np.r_[(A.c[1:] > A.c[:-1]) & (A.c[1:] > A.o[1:]), False]
    wide = 0
    for q in highs:
        if A.t[q] < first_t:
            continue
        u = np.arange(q + k, min(q + p["look"], n - 1))
        wide += bool(len(u) and ((A.c[u] > A.h[q] + m * A.a[u]) & (A.c[u - 1] <= A.h[q] + m * A.a[u - 1]) & nxt[u]).any())
    c["broken"] = wide
    sets = [x for x in obj.setups() if A.t[x["i"]] >= first_t]
    c["setups"] = len(sets)
    obj2 = S.Lines(mk, htf, ltf, s, dict(S.P), news, "htf")
    rows = obj2.run()
    c["rows"] = rows
    # 線ごと: 離れて戻ったか、反発の足が出たか(run と同じ順)
    H = obj.Hb
    st = dict(touched=0, candle=0)
    for u0 in sets:
        i, lv, aH = u0["i"], u0["lv"], u0["a"]
        start = int(np.searchsorted(L.t, H.end[i + 1]))
        end = int(np.searchsorted(L.end, H.end[min(i + 1 + p["wait"], len(H.end) - 1)], side="right"))
        x = int(np.searchsorted(L.t, H.t[i]))
        if start <= x or start >= len(L.c):
            continue
        departed = bool(A.h[i:i + 2].max() >= lv + p["depart"] * aH)
        touched = candle = False
        last = None
        for u in range(start, min(end, len(L.c))):
            a = L.a[u]
            if L.c[u] < lv - p["back"] * aH:
                break
            if departed and L.l[u] <= lv + p["touch"] * a:
                touched, last = True, u
            elif L.h[u] >= lv + p["depart"] * aH:
                departed = True
            if last is not None and u - last <= p["bounce"] and L.c[u] > lv and F.candle(L, u):
                candle = True
        st["touched"] += touched
        st["candle"] += candle
    c.update(st)
    return c


if __name__ == "__main__":
    main(sys.argv[1])
