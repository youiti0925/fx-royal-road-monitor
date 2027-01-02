"""実験。観測専用 / 売買未使用。勝ち負けは読まない・計算しない。
GB2 の K31・K36・K30・K29 を、文だけから別に計算し直す(作った係のプログラムは開いていない)。
足の区切りと ATR だけ step_ba_table.load() を使う。山谷・流れ・波・帯はここで文のとおりに作る。
python -B step_gb2_blind_b.py answer   -> scratchpad/gb2b/answers.csv(表は読まない)
python -B step_gb2_blind_b.py cut      -> 20 行で、入る時刻より後の足を消して同じか見る
文に無い読み方には「文に無い」と書いた。K36 は作り方の文が足りないので、大きく「文に無い」に寄っている。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
OUT = Path("/tmp/claude-0/s/297670254253/scratchpad/gb2b")
LAST20 = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()
H4 = np.timedelta64(4, "h")
PIP = .01


def load():
    sp = importlib.util.spec_from_file_location("ba_for_bars", HERE / "code/step_ba_table.py")
    A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
    _m1, _c, d = A.load()
    D = {tf: (np.asarray(d.end[tf], "datetime64[ns]"), *[np.asarray(a, float) for a in d.arr[tf]]) for tf in ("H4", "H1", "M15", "M5")}
    atr = {tf: (np.asarray(d.X["atr"][tf], float), int(d.off.get(tf, 0))) for tf in ("H4", "H1")}
    return D, atr


def n_at(D, tf, T):
    return int(np.searchsorted(D[tf][0], T, "right"))


def atr_at(D, atr, tf, T):
    a, off = atr[tf]
    return float(a[n_at(D, tf, T) - 1 - off])


def swings(h, l, k):
    """左 k 本より外(同じは不可)、右 k 本以上(同じは可)。"""
    n = len(h); hi = np.zeros(n, bool); lo = np.zeros(n, bool)
    for j in range(k, n - k):
        hi[j] = h[j] > h[j - k:j].max() and h[j] >= h[j + 1:j + k + 1].max()
        lo[j] = l[j] < l[j - k:j].min() and l[j] <= l[j + 1:j + k + 1].min()
    return hi, lo


def flow(o, h, l, c, k=5):
    """items_text_flow の「流れ」(1)-(3)。足ごとの (向き, 端の足)。"""
    hi, lo = swings(h, l, k); seq = []; st = 0; end = -1; out = []

    def add(kind, j):
        if seq and seq[-1][0] == kind:
            p = seq[-1][1]
            if (kind > 0 and h[j] > h[p]) or (kind < 0 and l[j] < l[p]): seq[-1] = (kind, j)
        else: seq.append((kind, j))

    for i in range(len(c)):
        j = i - k
        if j >= 0:
            if hi[j] and lo[j]:
                if c[j] > o[j]: add(-1, j); add(1, j)
                elif c[j] < o[j]: add(1, j); add(-1, j)
            elif hi[j]: add(1, j)
            elif lo[j]: add(-1, j)
        if st == 0:
            H = next((q for t, q in reversed(seq) if t > 0), None); L = next((q for t, q in reversed(seq) if t < 0), None)
            if H is not None and c[i] > h[H]: st, end = 1, i
            elif L is not None and c[i] < l[L]: st, end = -1, i
        elif st > 0:
            if h[i] > h[end]: end = i
            q = next((q for t, q in reversed(seq) if t < 0 and q < end), None)
            if q is not None and c[i] < l[q]: s = end; st, end = -1, s + int(np.argmin(l[s:i + 1]))
        else:
            if l[i] < l[end]: end = i
            q = next((q for t, q in reversed(seq) if t > 0 and q < end), None)
            if q is not None and c[i] > h[q]: s = end; st, end = 1, s + int(np.argmax(h[s:i + 1]))
        out.append((st, end))
    return out


def wave(D, FL, T):
    """波(向き, 始点の値段・時刻, 端の値段・時刻)。時刻は 5 分足の閉じた時刻。"""
    e4, o4, h4, l4, c4 = D["H4"]; e5, _o, h5, l5, _c = D["M5"]
    n4 = n_at(D, "H4", T); n5 = n_at(D, "M5", T)
    st, end = FL[n4 - 1]
    if st == 0: return None
    # 上向きに直して扱う(下向きは値段の符号を返す)
    H4_ = h4 if st > 0 else -l4; L4_ = l4 if st > 0 else -h4
    H5 = h5 if st > 0 else -l5; L5 = l5 if st > 0 else -h5

    def rng5(q):  # 4時間足 q の中の 5 分足(q == n4 は作りかけ)
        a = int(np.searchsorted(e5, e4[q - 1], "right"))
        b = int(np.searchsorted(e5, e4[q], "right")) if q < n4 else n5
        return a, min(b, n5)

    # 端: 流れの端の足から今までの一番先(端も 5 分足で見る)
    a, b = rng5(end)
    if a < b and e4[end] > e5[0]:
        k = a + int(np.argmax(H5[a:n5])); ev, et = float(H5[k]), e5[k]
        if H4_[end] > ev + 1e-9: ev, et = float(H4_[end]), e4[end]
    else:
        ev, et = float(H4_[end]), e4[end]
        if n5 and H5[:n5].max() > ev:
            k = int(np.argmax(H5[:n5])); ev, et = float(H5[k]), e5[k]
    ei = int(np.searchsorted(e4, et, "left"))  # 端の入っている 4 時間足
    # 始点: 端の足から前へ 4 時間足 250 本の中の一番低い所
    first = max(0, ei - 249)
    # 5分足の列(5分足より前は4時間足)を、時刻の順に並べる
    mask4 = (np.arange(len(e4)) >= first) & (e4 <= e5[0]) & (e4 < et)
    t = list(e4[mask4]); hh = list(H4_[mask4]); ll = list(L4_[mask4])
    a5 = int(np.searchsorted(e5, e4[first - 1], "right")) if first > 0 else 0
    b5 = int(np.searchsorted(e5, et, "right"))
    t = np.array(t + list(e5[a5:b5]), "datetime64[ns]"); hh = np.r_[hh, H5[a5:b5]]; ll = np.r_[ll, L5[a5:b5]]
    i = int(np.argmin(ll))
    # 始点の取り直し: 始点と端の間に、端より 0.11pips より先があれば、その後ろの一番低い所
    over = np.flatnonzero(hh[i + 1:-1] > ev + .11 * PIP)
    retaken = False
    if len(over):
        s = i + 1 + int(over[-1]) + 1
        i = s + int(np.argmin(ll[s:])); retaken = True
    return dict(st=st, sv=float(ll[i]), stime=t[i], ev=ev, etime=et, retaken=retaken)


def k31(D, atr, FL, T, sg, E):
    w = wave(D, FL, T)
    base = dict(K31="対象外", why="4時間足の波が入る向きに無い", lo=np.nan, hi=np.nan, sv=np.nan, stime="", ev=np.nan, etime="", dist=np.nan, retaken="")
    if w is None or w["st"] != sg: return base
    sv, ev = sg * w["sv"], sg * w["ev"]; R = sg * (ev - sv)
    a, b = ev - sg * .5 * R, ev - sg * .618 * R; lo, hi = min(a, b), max(a, b)
    dist = max(0., lo - E, E - hi)
    base.update(K31="×", lo=round(lo, 5), hi=round(hi, 5), sv=round(sv, 3), ev=round(ev, 3), stime=str(w["stime"])[:16], etime=str(w["etime"])[:16],
                dist=round(100 * dist, 1), retaken="取り直し" if w["retaken"] else "")

    def no(why):
        base["why"] = why; return base

    if R <= 0: return no("波の大きさが0")
    if (w["etime"] - w["stime"]) < H4: return no("波が4時間足1本より短い")
    e4, _o, _h, _l, c4 = D["H4"]; n4 = n_at(D, "H4", T)
    p = int(np.searchsorted(e4, w["etime"], "right")) if w["etime"] not in e4[:n4] else int(np.searchsorted(e4, w["etime"], "right"))
    if n4 > p and (sg * (ev - c4[p:n4])).max() / R > .786: return no("失効(終値で78.6%超)")
    e5, _o5, h5, l5, _c5 = D["M5"]; n5 = n_at(D, "M5", T); k = int(np.searchsorted(e5, w["etime"], "right"))
    if n5 <= k: return no("端の後の足が無い(50%に届いていない)")
    deep = (ev - l5[k:n5].min()) if sg > 0 else (h5[k:n5].max() - ev)
    if deep / R < .5: return no("50%に届いていない")
    e15, _o1, h15, l15, _c1 = D["M15"]; n15 = n_at(D, "M15", T)
    j = max(n15 - 24, int(np.searchsorted(e15, w["etime"], "right")))
    if not np.any((l15[j:n15] <= hi) & (h15[j:n15] >= lo)): return no("直近の15分足24本で帯に触れていない")
    if dist > .5 * atr_at(D, atr, "H4", T) + 1e-9: return no("帯まで4時間足ATRの半分より遠い")
    if (sg > 0 and E < lo - 1e-9) or (sg < 0 and E > hi + 1e-9): return no("帯の向こうへ抜けたまま")
    base.update(K31="○", why="帯の中" if dist == 0 else "帯に触れて返した")
    return base


def k36(D, atr, SW, T, sg, E):
    """役割が変わった帯。文にあるのは ①2度抑えられる ②力強く抜ける ③反対の役で止まる、1回の出入り、3pips、
    4時間足の窓60本、帯=ひげ先から実体の端、まとめ 0.5ATR、もみ合い 120本で4回、広い>4時間足ATR、近い=1時間足ATR1本。
    1時間足の窓・まとめ方・抜けの数え方は文に無い(ここの読み方)。"""
    e1, o1, h1, l1, c1 = D["H1"]; n = n_at(D, "H1", T)
    a1 = atr_at(D, atr, "H1", T); a4 = atr_at(D, atr, "H4", T); w = .03
    zones = []
    for tf in ("H4", "H1"):
        e, o, h, l, c = D[tf]; m = n_at(D, tf, T); hi_, lo_ = SW[tf]
        start = max(0, m - (60 if tf == "H4" else 240))
        for q in range(start, m - 5):
            if hi_[q]: zones.append([max(o[q], c[q]), h[q]])
            if lo_[q]: zones.append([l[q], min(o[q], c[q])])
    zones.sort()
    merged = []
    for z in zones:
        if merged and z[0] - merged[-1][1] <= .5 * a1 and max(merged[-1][1], z[1]) - merged[-1][0] <= a4: merged[-1][1] = max(merged[-1][1], z[1])
        else: merged.append(list(z))
    s = max(0, n - 240)
    cc = sg * c1[s:n]; top = (h1 if sg > 0 else -l1)[s:n]; bot = (l1 if sg > 0 else -h1)[s:n]
    res = []
    for lo, hi in merged:
        zl, zh = (lo, hi) if sg > 0 else (-hi, -lo)
        # 買いの形: 下から2度抑えられる -> 上へ抜ける -> 上から支える
        side = 0; inside = False; brokeup = False; holds = 0; brk = None; touched = False; lost = False
        for i in range(len(cc)):
            if brk is None:
                if cc[i] > zh + w:
                    if holds >= 2 and (cc[i] - zh >= a1 or (i + 3 < len(cc) and (cc[i + 1:i + 4] > zh).all())): brk = i
                    else: holds = 0 if holds < 2 else holds
                    inside = False; side = 1
                elif top[i] >= zl - w:
                    if not inside and side < 0: inside = True
                    if inside and cc[i] < zl: holds += 1; inside = False; side = -1
                    if not inside and cc[i] < zl: side = -1
                else:
                    if inside: holds += 1; inside = False
                    side = -1
            else:
                if cc[i] < zl - w: lost = True; break
                if i > brk and bot[i] <= zh + w and cc[i] >= zl - w: touched = True
        if brk is None or lost: continue
        mid = (zl + zh) / 2; sgn = np.sign(sg * c1[max(0, n - 120):n] - mid); sgn = sgn[sgn != 0]
        if int((np.diff(sgn) != 0).sum()) >= 4 or hi - lo > a4: continue
        dist = max(0., lo - E, E - hi)
        ahead = (sg > 0 and E < lo - w) or (sg < 0 and E > hi + w)
        if ahead: continue
        res.append((dist, lo, hi, touched, str(e1[s + brk])[:16]))
    if not res: return dict(K36="×", lo36=np.nan, hi36=np.nan, dist36=np.nan, brk36="")
    dist, lo, hi, touched, bt = min(res)
    ans = "まだ" if not touched else ("○" if dist <= a1 else "×")
    return dict(K36=ans, lo36=round(lo, 5), hi36=round(hi, 5), dist36=round(100 * dist, 1), brk36=bt)


def prepare(D):
    FL = flow(*D["H4"][1:])
    SW = {tf: swings(D[tf][2], D[tf][3], 5) for tf in ("H4", "H1")}
    return FL, SW


def one(D, atr, FL, SW, r, k33, near33):
    T = np.datetime64(r.入る時刻_utc, "ns"); sg = 1 if r.向き == "買い" else -1; E = float(r.入る値段)
    o = dict(id=r.id); o.update(k31(D, atr, FL, T, sg, E)); o.update(k36(D, atr, SW, T, sg, E))
    a1 = 100 * atr_at(D, atr, "H1", T); o["atr_h1_pips"] = round(a1, 2)
    ax = [o["K31"] == "○" and o["dist"] <= a1 + 1e-9, k33 == "○" and near33 == "○", o["K36"] == "○" and o["dist36"] <= a1 + 1e-9]
    o.update(ax1=int(ax[0]), ax2=int(ax[1]), ax3=int(ax[2]), n=int(sum(ax)), K30="○" if sum(ax) >= 2 else "×", K29="○" if sum(ax) == 3 else "×")
    return o


def rows():
    main = pd.read_csv(HERE / "tables/step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    fs = pd.read_csv(HERE / "tables/step_fs11_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)[["id", "K33_main", "軸_型の近さ"]]
    X = main.merge(fs, on="id", how="left")
    return X[~X.id.str.replace("_cf", "", regex=False).isin(LAST20)].reset_index(drop=True)


def cut_data(D, atr, T):
    C = {}
    for tf in D:
        m = n_at(D, tf, T); C[tf] = tuple(a[:m] for a in D[tf])
    A = {tf: (a[:n_at(D, tf, T) - off], off) for tf, (a, off) in atr.items()}
    return C, A


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    D, atr = load(); X = rows(); FL, SW = prepare(D)
    if sys.argv[1] == "answer":
        res = [one(D, atr, FL, SW, r, r.K33_main, r.軸_型の近さ) for r in X.itertuples(index=False)]
        pd.DataFrame(res).to_csv(OUT / "answers.csv", index=False)
        Y = pd.DataFrame(res); print(len(Y));
        for c in ("K31", "K36", "K30", "K29"): print(c, Y[c].value_counts().to_dict())
    else:
        A_ = pd.read_csv(OUT / "answers.csv")
        idx = np.random.RandomState(20270101).choice(len(X), 20, replace=False); bad = 0
        for i in idx:
            r = next(X.iloc[[i]].itertuples(index=False)); T = np.datetime64(r.入る時刻_utc, "ns")
            C, CA = cut_data(D, atr, T); F2, S2 = prepare(C)
            o = one(C, CA, F2, S2, r, r.K33_main, r.軸_型の近さ); ref = A_.iloc[i]
            for k, v in o.items():
                rv = ref[k]
                same = (pd.isna(rv) and (v == "" or (isinstance(v, float) and np.isnan(v)))) or str(rv) == str(v) or (isinstance(v, float) and abs(float(rv) - v) < 1e-6)
                if not same: bad += 1; print("違う", r.id, k, v, rv)
        print("後の足を消した 20 行の違い", bad, [X.id[i] for i in idx])
