"""首の2つ目の読みで増えた入りの中身。首より先に出た足が、ひげだけか、終値も出たか。右の底より前に首より先の足が残っていないか。
抜けの足より後は見ない。使い方: python neck2.py 作業フォルダ"""
from build import *
m, F, ST = get(TMP)
for lad in ("M15>M1", "M5>M1", "H1>M5", "M15>M5"):
    lt = lad.split(">")[1]; a, b = (pd.read_pickle(TMP / f"{lad.replace('>', '-')}_{n}.pkl") for n in ("now", "afterR")); V = {"long": R.flip(F[lt], 1), "short": R.flip(F[lt], -1)}
    have = set(zip(a[a.ok].side, a[a.ok].time)); b = b[b.ok & (b.method == "reversal")]; new = b[[k not in have for k in zip(b.side, b.time)]]; r = dict(n=len(b), new=len(new), before=0, none=0, wick=0, close=0, far=0, far_line=0); over = []
    for x in b.itertuples():
        L = V[x.side]; ihs = x.pattern == "IHS"; Q, t, A, N = int(x.p_R), int(x.brk), int(x.p_A), int(x.p_N); lv = L.h[int(x.p_N2)] if ihs else L.h[N]; r["before"] += L.h[(int(x.p_Hd) if ihs else A + 1):Q + 1].max() > lv
    for x in new.itertuples():
        L = V[x.side]; ihs = x.pattern == "IHS"; Q, t, N = int(x.p_R), int(x.brk), int(x.p_N); lv = L.h[int(x.p_N2)] if ihs else L.h[N]; u = np.arange(Q + 1, t)
        if not len(u) or L.h[u].max() <= lv: r["none"] += 1; continue      # 別の点の型に替わった物
        o, c, at = L.h[u], L.c[u], L.a[u]; over.append((o.max() - lv) / L.a[t]); g = (L.h[int(x.p_N2)] - L.h[N]) / (x.p_N2 - N) if ihs else 0; f = L.h[N] + g * (u - N)
        k = "far" if (c > lv + .3 * at).any() else "close" if (c > lv).any() else "wick"; r[k] += 1; r["far_line"] += bool((c > f + .3 * at).any())
    q = max(1, r["wick"] + r["close"] + r["far"]); print(lad, "2つ目の読みの入り(反転)", r["n"], "右の底まで(底の足も)に首より先の足が残る", r["before"], "| 増えた", r["new"], "首より先の足なし", r["none"], "ひげだけ", r["wick"], f"{r['wick'] / q:.0%}", "終値も先(0.3未満)", r["close"], f"{r['close'] / q:.0%}", "終値がATR0.3以上先(次の足が続かない)", r["far"], f"{r['far'] / q:.0%}", "うち引いた首の線からも0.3以上", r["far_line"], "| 出た幅ATR 真ん中・9割", np.round(np.percentile(over, [50, 90]), 2))
