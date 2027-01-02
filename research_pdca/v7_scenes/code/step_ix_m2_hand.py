"""実験。観測専用 / 売買未使用。手順IX(M9・M10・M16〜M22)の手の確かめ。部品を呼ばず、生の1分足から足を作り直して数え、表と比べる。
番号ごとに3場面(○×や値が偏らないように選ぶ。2022-06 以後=窓より前の足が要らない場面)。勝ち負けは読まない。
python3 -B step_ix_m2_hand.py
python3 -B step_ix_m2_hand.py changed  (直して値が変わった番号ごとに、変わった行から買い・売りを含む3場面)
python3 -B step_ix_m2_hand.py naoshi2  (直し 2 の 18・20・21: M16 の直した行の全部、三角の 35 行の線の値段を 2 点から数え直して M17・M20、M19 の直した行から買い・売り)
python3 -B step_ix_m2_hand.py naoshi3  (直し 3 の 29: M19 の替わった行の全部と、値段まで違う行)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
P = []
for y in (2022, 2023, 2024):
    for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"], chunksize=50000):
        t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); k = (t < pd.Timestamp("2024-02-01")).values
        x = ch.loc[k].drop(columns="DateTime"); x.columns = list("ohlc"); x.index = pd.DatetimeIndex(t[k]); P.append(x)
        if not k.all(): break
M1 = pd.concat(P).sort_index(); M1 = M1[~M1.index.duplicated()]
LAST20 = set(next(l for l in (Path(__file__).resolve().parents[1] / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:")).split(":", 1)[1].split())
assert len(LAST20) == 20, "最後に見る 20 場面が読めない"


def bars(tf, T):
    """T までに閉じた足。index = 閉じた時刻(UTC)。"""
    m = M1[M1.index < T]; n = dict(M1=1, M5=5, M15=15, H1=60, H4=240)[tf]
    if tf == "H4":                                           # NY の 17時から4時間ごと。金曜17時より後の足は除く
        m = m[m.index > T - pd.Timedelta(days=220)]
        ny = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
        start = (ny - pd.Timedelta(hours=17)).floor("4h") + pd.Timedelta(hours=17)
        g = m.groupby(start).agg(dict(o="first", h="max", l="min", c="last"))
        g = g[~((g.index.dayofweek == 4) & (g.index.hour >= 17))]
        end = (g.index + pd.Timedelta(hours=4)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        g.index = end
    else:
        m = m[m.index > T - pd.Timedelta(days=60)]
        g = m.groupby(m.index.floor(f"{n}min")).agg(dict(o="first", h="max", l="min", c="last")); g.index = g.index + pd.Timedelta(minutes=n)
    return g[g.index <= T]


def atr(b):
    pc = b.c.shift().fillna(b.c)
    return (np.maximum(b.h, pc) - np.minimum(b.l, pc)).ewm(alpha=1 / 14, adjust=False).mean()


def pivots(v, k, both=False):
    """高い方の山。左 k 本より高く、右 k 本以上(both=True は同じ値も両側で認める)。右 k 本が閉じた物だけ。"""
    out = []
    for j in range(k, len(v) - k):
        l, r = v[j - k:j].max(), v[j + 1:j + k + 1].max()
        if (v[j] >= l if both else v[j] > l) and v[j] >= r: out.append(j)
    return out


def kind(b, a, i, sg):
    """1本の型(手書き)。-> (入る向きの反転の足か, はらみ足(色も), 長いひげ)"""
    o, h, l, c = b.iloc[i]; po, ph, pl, pc = b.iloc[i - 1]; A = a.iloc[i]
    body, uw, lw = abs(c - o), h - max(o, c), min(o, c) - l; col = np.sign(c - o); big = h - l >= .5 * A - 1e-9
    pin = 0
    if big and lw >= .5 * A - 1e-9 and lw >= 2 * body - 1e-9 and lw >= 2 * uw: pin = 1
    elif big and uw >= .5 * A - 1e-9 and uw >= 2 * body - 1e-9 and uw >= 2 * lw: pin = -1
    eng = col if col and (pc - po) * col < 0 and max(o, c) >= max(po, pc) - 1e-9 and min(o, c) <= min(po, pc) + 1e-9 and body > abs(pc - po) and body >= .5 * A - 1e-9 else 0
    harami = h <= max(po, pc) + 1e-9 and l >= min(po, pc) - 1e-9 and col == sg
    wick, other = (lw, uw) if sg > 0 else (uw, lw)
    one = wick > body and wick >= .5 * A - 1e-9 and not (other > body and other >= .5 * A)
    strong = col == sg and body >= 2 * A
    return bool(pin == sg or eng == sg or one or harami or strong), bool(harami), bool(wick > body and wick >= .5 * A - 1e-9)


def naoshi2():
    X = rd("step_ix_m2.csv.gz"); M = rd("step_dw7_main.csv.gz"); bl = rd("step_bl_tri.csv.gz"); tc = rd("step_cx2_tri_confirmed.csv.gz")
    K = rd("step_gb5_cols.csv.gz"); bad = []; n = 0

    def same(m, i, hand, tab, note=""):
        nonlocal n
        n += 1; ok = str(hand) == str(tab)
        print(m, i, X.at[i, "向き"], "手", hand, "表", tab, "" if ok else "違う", note)
        if not ok: bad.append((m, i))

    for i in X.index[(X.M16 != X.M16_前2) & ~X.index.isin(LAST20)]:
        T = pd.Timestamp(M.at[i, "入る時刻_utc"]); sg = 1 if M.at[i, "向き"] == "買い" else -1
        b = bars("M5", T); v = b.l.values if sg > 0 else b.h.values; O = pivots(b.h.values if sg > 0 else -b.l.values, 2, both=True); Q = []
        for q in pivots(-v if sg > 0 else v, 2, both=True):
            if not Q or abs(v[q] - v[Q[-1]]) > 1e-9 or any(Q[-1] < o < q for o in O): Q.append(q)
        Q = Q[-2:]
        same("M16", i, "○" if sg * (v[Q[1]] - v[Q[0]]) > 1e-9 else "×", X.at[i, "M16"], f"{b.index[Q[0]]} {v[Q[0]]} → {b.index[Q[1]]} {v[Q[1]]}(前 {X.at[i, 'M16_前2']})")
    for i in X.index[(X.形 == "c_cf") & ~X.index.isin(LAST20)]:
        T = pd.Timestamp(M.at[i, "入る時刻_utc"]); sg = 1 if M.at[i, "向き"] == "買い" else -1
        k = i.split("_")[0]; r = bl.loc[k]; side = "upper" if tc.at[k, "確かめ_向き"] == "上" else "lower"
        tb = bars(r["tf"], T); cnt = lambda t: int((tb.index <= pd.Timestamp(t)).sum())
        a, z = cnt(r[f"{side}_a_t"]), cnt(r[f"{side}_b_t"]); pa, pz = float(r[f"{side}_a_px"]), float(r[f"{side}_b_px"])
        lp = pz + (pz - pa) / (z - a) * (len(tb) - z)
        same("線の値段", i, abs(lp - float(X.at[i, "M17_線の値段"])) <= .0015, True, f"手 {lp:.3f} 表 {X.at[i, 'M17_線の値段']}({side} の線。抜けた側の印 c_side={r['c_side']})")
        h1, h4 = bars("H1", T), bars("H4", T); A = atr(h1).iloc[-1]
        v = [h1.c.iloc[-20:].mean(), h1.c.iloc[-75:].mean(), h4.c.iloc[-20:].mean(), h4.c.iloc[-75:].mean()]
        if X.at[i, "M17"] != "": same("M17", i, sum(abs(x - lp) <= .25 * A + 1e-9 for x in v), X.at[i, "M17"])
        if X.at[i, "M20"] != "分からない":
            at = atr(h1); hit = False
            for q in range(max(len(h1) - 250, 1), len(h1)):
                if sg * (h1.c.iloc[q] - h1.o.iloc[q]) < 1.5 * at.iloc[q] - 1e-9 or sg * (h1.c.iloc[q - 1] - h1.o.iloc[q - 1]) >= -1e-9: continue
                lo, hi = h1.l.iloc[q - 1], h1.h.iloc[q - 1]
                if not (sg * (h1.c.iloc[q:] - (lo if sg > 0 else hi)) < -1e-9).any() and lo - 1e-9 <= lp <= hi + 1e-9: hit = True
            same("M20", i, "○" if hit else "×", X.at[i, "M20"])
    rs = np.random.RandomState(7); ch = X[(X.M19 != X.M19_前2) & ~X.index.isin(LAST20)]
    print("M19 直した行", len(ch), ch.向き.value_counts().to_dict())
    for i in [i for s_ in ("買い", "売り") for i in rs.choice(ch.index[ch.向き == s_], min(3, int((ch.向き == s_).sum())), replace=False)]:
        a, b = X.at[i, "M19_波の始まりの時刻"], K.at[i, "K31_波の始まりの時刻"][:16]
        same("M19", i, "分からない" if a != b else X.at[i, "M19_前2"], X.at[i, "M19"], f"M19 の始まり {a} {X.at[i, 'M19_波の始まりの値段']} / 45項目 {b} {K.at[i, 'K31_波の始まりの値段']}")
    print("調べた", n, "違い", len(bad), bad)


def naoshi3():
    """直し 3 の 29: 直し 3 の前と答えが替わった行の全部と、値段まで違う行。表の波の始まり・終わりの時刻だけ借り、4時間足は生の1分足から作る。
    波の始まりの値段は、M19 の時刻の足と 45 項目の表の時刻の足の安値(売りは高値)で確かめる。"""
    X = rd("step_ix_m2.csv.gz"); K = rd("step_gb5_cols.csv.gz"); M = rd("step_dw7_main.csv.gz"); bad = []; cnt = {}
    rows = X.index[((X.M19 != X.M19_前3) | X.M19_理由.str.startswith("波の始まり")) & ~X.index.isin(LAST20)]
    for i in rows:
        T = pd.Timestamp(M.at[i, "入る時刻_utc"]); sg = 1 if M.at[i, "向き"] == "買い" else -1
        b = bars("H4", T); at = lambda t: int(np.searchsorted(b.index.values, np.datetime64(t[:16]), "left"))
        t1, t2 = X.at[i, "M19_波の始まりの時刻"], K.at[i, "K31_波の始まりの時刻"]
        p1, p2 = float(X.at[i, "M19_波の始まりの値段"]), float(K.at[i, "K31_波の始まりの値段"])
        ext = (b.l if sg > 0 else b.h).values
        # 時刻の書き方は足の区切りで違うので、その前後 1 本の端に値段がある事を見る
        near = lambda t, p: any(abs(ext[j] - p) <= .0015 for j in range(max(at(t) - 1, 0), min(at(t) + 2, len(b))))
        start_ok = near(t1, p1)
        if abs(p1 - p2) > 5e-4: ans = "分からない"; note = f"値段が違う M19 {p1} / 45項目 {p2}"
        else:
            s, z = at(t1), at(X.at[i, "M19_波の終わりの時刻"])
            v = b.h.values if sg > 0 else -b.l.values
            j = [q for q in pivots(v, 5) if q < s][-1]; seg = (sg * b.c.iloc[s:z + 1]).max()
            ans = "○" if seg > v[j] + 1e-9 else "×"
            note = f"始まり {p1} = {p2}({t1} / {t2[:16]}) 足の端にある {start_ok} 前の山谷 {b.index[j]} {sg * v[j]:.3f} 波の一番先の終値 {sg * seg:.3f}"
        ok = ans == X.at[i, "M19"] and start_ok
        cnt[(M.at[i, "向き"], ans)] = cnt.get((M.at[i, "向き"], ans), 0) + 1
        print("M19", i, M.at[i, "向き"], "手", ans, "表", X.at[i, "M19"], "" if ok else "違う", note)
        if not ok: bad.append(i)
    print("調べた", len(rows), cnt, "違い", len(bad), bad)


def main():
    X = rd("step_ix_m2.csv.gz"); M = rd("step_dw7_main.csv.gz"); k47 = rd("step_k47_facts.csv.gz")
    X = X[~X.index.isin(LAST20)]                   # 最後に見る 20 場面は手の答えに使わない(直し 3 の 31)
    late = X[X.入る時刻_utc >= "2022-06-01"]
    rs = np.random.RandomState(7)

    def pick(col, n=3):
        v = late[(late[col] != "") & ~late[col].isin(["分からない", "対象外"])]
        if v[col].nunique() < 2: return list(rs.choice(v.index, n, replace=False))
        ids = [rs.choice(v[v[col] == val].index) for val in sorted(v[col].unique())][:n]
        while len(ids) < n: ids.append(rs.choice(v.index.difference(ids)))
        return ids

    bad = []
    only = sys.argv[1:] == ["changed"]
    if only:
        def pick(col, n=3):
            v = X[(X[col] != X[col + "_前"]) & (X[col] != "") & ~X[col].isin(["分からない", "対象外"])]
            if not len(v): return []
            ids = [rs.choice(v[v.向き == s].index) for s in ("買い", "売り") if (v.向き == s).any()]
            while len(ids) < n: ids.append(rs.choice(v.index.difference(ids)))
            return ids

    def check(m, i, hand, note=""):
        same = str(hand) == X.at[i, m]
        print(m, i, X.at[i, "向き"], "手", hand, "表", X.at[i, m], "" if same else "違う", note)
        if not same: bad.append((m, i))

    for m in ("M9", "M10", "M16", "M17", "M18", "M19", "M20", "M21", "M22"):
        for i in pick(m):
            r = M.loc[i]; T = pd.Timestamp(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
            if m == "M9":
                k = k47.loc[i]; w = "上" if sg > 0 else "下"
                if k["日_流れ"] == "様子見" or k["日_形"] == "レンジ・崩れ": ans = "○" if k["4時間_流れ"] == w else "×"
                else: ans = "○" if k["日_流れ"] == w and k["4時間_流れ"] == w else "×"
                check(m, i, ans, f"日 {k['日_流れ']}/{k['日_形']} 4時間 {k['4時間_流れ']} 向き {r['向き']}"); continue
            if m == "M10":
                b = bars("H4", T); cnt = 0; txt = []
                for w in (2, 5, 10):
                    H = pivots(b.h.values, w)[-2:]; L = pivots(-b.l.values, w)[-2:]
                    up = sg * (b.h.iloc[H[1]] - b.h.iloc[H[0]]) > 1e-9 and sg * (b.l.iloc[L[1]] - b.l.iloc[L[0]]) > 1e-9; cnt += up
                    txt.append(f"{w}:山{b.h.iloc[H[0]]:.3f}→{b.h.iloc[H[1]]:.3f} 谷{b.l.iloc[L[0]]:.3f}→{b.l.iloc[L[1]]:.3f}")
                check(m, i, cnt, " ".join(txt)); continue
            if m == "M16":
                b = bars("M5", T); v = b.l.values if sg > 0 else b.h.values; Q = []
                O = pivots(b.h.values if sg > 0 else -b.l.values, 2, both=True)
                for q in pivots(-v if sg > 0 else v, 2, both=True):       # 同じ値で間に反対の山(谷)が無いとなりの谷は1つにまとめる(古い方)
                    if not Q or abs(v[q] - v[Q[-1]]) > 1e-9 or any(Q[-1] < o < q for o in O): Q.append(q)
                Q = Q[-2:]
                check(m, i, "○" if sg * (v[Q[1]] - v[Q[0]]) > 1e-9 else "×", f"{b.index[Q[0]]} {v[Q[0]]} → {b.index[Q[1]]} {v[Q[1]]}"); continue
            lp = float(X.at[i, "M17_線の値段"])
            if m == "M17":
                h1, h4 = bars("H1", T), bars("H4", T); A = atr(h1).iloc[-1]
                v = [h1.c.iloc[-20:].mean(), h1.c.iloc[-75:].mean(), h4.c.iloc[-20:].mean(), h4.c.iloc[-75:].mean()]
                check(m, i, sum(abs(x - lp) <= .25 * A + 1e-9 for x in v), f"線 {lp} ATR {A:.3f} 平均 {[round(x, 3) for x in v]}"); continue
            if m == "M18":
                b = bars("H1", T); a = atr(b); tip = b.l if sg > 0 else b.h
                tw = any(abs(tip.iloc[j] - tip.iloc[j - 1]) <= .1 * a.iloc[j] + 1e-9 for j in (-2, -1))
                K = [kind(b, a, j, sg) for j in (-3, -2, -1)]
                check(m, i, "○" if tw or any(k[1] or k[2] for k in K) else "×", f"毛抜き{tw} はらみ{[k[1] for k in K]} ひげ{[k[2] for k in K]} 端{tip.iloc[-3:].tolist()}"); continue
            if m == "M19":
                b = bars("H4", T); s = int(np.searchsorted(b.index.values, np.datetime64(X.at[i, "M19_波の始まりの時刻"]), "left")); z = int(np.searchsorted(b.index.values, np.datetime64(X.at[i, "M19_波の終わりの時刻"]), "left"))
                v = b.h.values if sg > 0 else -b.l.values
                j = [q for q in pivots(v, 5) if q < s][-1]; seg = (sg * b.c.iloc[s:z + 1]).max()
                check(m, i, "○" if seg > v[j] + 1e-9 else "×", f"始まり {X.at[i,'M19_波の始まりの時刻']} 前の山谷 {b.index[j]} {sg*v[j]:.3f} 波の一番先の終値 {sg*seg:.3f}"); continue
            if m == "M20":
                b = bars("H1", T); a = atr(b); ok = False; hit = None
                for k in range(max(len(b) - 250, 1), len(b)):
                    if sg * (b.c.iloc[k] - b.o.iloc[k]) < 1.5 * a.iloc[k] - 1e-9 or sg * (b.c.iloc[k - 1] - b.o.iloc[k - 1]) >= -1e-9: continue
                    lo, hi = b.l.iloc[k - 1], b.h.iloc[k - 1]
                    if (sg * (b.c.iloc[k:] - (lo if sg > 0 else hi)) < -1e-9).any(): continue
                    if lo - 1e-9 <= lp <= hi + 1e-9: ok = True; hit = (str(b.index[k - 1]), lo, hi)
                check(m, i, "○" if ok else "×", f"線 {lp} 帯 {hit}"); continue
            if m == "M21":
                b = bars("M5", T); hi = (sg * b.h if sg > 0 else -b.l).values; lo = (b.l if sg > 0 else -b.h).values; cl = (sg * b.c).values; n = len(b)
                Q = [q for q in pivots(hi, 2, both=True) if q >= n - 500]
                if Q and n - 1 - Q[-1] >= 2 and cl[-1] > hi[Q[-1]] + 1e-9: p, t = Q[-1], n - 1
                else: p, t = next((Q[k - 1], Q[k]) for k in range(len(Q) - 1, 0, -1) if hi[Q[k]] > hi[Q[k - 1]] + 1e-9 and Q[k] - Q[k - 1] >= 2)
                J = list(range(p + 1, t))
                for e, first in ((p, False), (t, True)):             # 両端の足の中は1分足の順番で
                    z = M1[(M1.index >= b.index[e] - pd.Timedelta("5min")) & (M1.index < b.index[e])]
                    if len(z) < 2: continue
                    ih, il = (z.h.values.argmax(), z.l.values.argmin()) if sg > 0 else (z.l.values.argmin(), z.h.values.argmax())
                    if (il < ih) if first else (il > ih): J.append(e)
                j = min(sorted(J), key=lambda q: lo[q]); broke = (cl[j + 1:] < lo[j] - 1e-9).any()
                check(m, i, "×" if broke else "○", f"押し安値/戻り高値 {sg*lo[j]:.3f} {b.index[j]} 表の値 {X.at[i,'M21_値段']}"); continue
            if m == "M22":
                got = []
                for tf in ("M1", "M5", "M15"):
                    b = bars(tf, T); got.append(kind(b, atr(b), -1, sg)[0])
                check(m, i, "○" if any(got) else "×", f"1分/5分/15分 {got}")
    print("違い", len(bad), bad)


if __name__ == "__main__":
    {"naoshi2": naoshi2, "naoshi3": naoshi3}.get("".join(sys.argv[1:]), main)()
