"""実験。観測専用 / READY通知不可 / 売買未使用。手順HB: ボリンジャーで見る列 B1〜B6(入る時)・C1〜C3(入った後、主だけ)。
決まり HINT_PLAN_3.md。数字は全部 AI の仮。勝ち負け・入った後の損得は読まない。
全部、その時点までに閉じた足(始まり+足の長さ <= 時点)だけ。1分足は 2022-02-11 〜 2024-01-31 の USDJPY の Bid。
決まりの文に無くて AI が決めた所:
 ・B1: 「直前20日」= 入る日より前の、1分足が600本以上ある日の後ろ20日。5日以上あれば出す。順位 = (今より狭い本数 + 同じ本数/2) ÷ 全本数。4日を超える穴をまたぐ帯は、今の側も比べる側も使わない。
 ・足が途中で欠けていても1本と数え、週末は飛ばして並べる。使う窓が4日を超える穴をまたぐ時、直前の1分足が3分より古い時は「分からない」。
 ・B4 の各足は、その足で終わる20本の帯と比べる。線ちょうどは外に数えない。
python3 -B step_hb_ways3.py build / check i n / break / stats"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/bbhint")
OUT = TAB / "step_hb_ways3.csv.gz"; OUT_C = TAB / "step_hb_after3.csv.gz"
UNK = "分からない"
MINS = lambda s: int(np.datetime64(str(s)[:16], "m").astype(np.int64))
START, STOP = MINS("2022-02-11T00:00"), MINS("2024-02-01T00:00")
HOLE = 4 * 1440
B = [f"B{k}" for k in range(1, 7)]
MID_B = ["B1_今の幅pips", "B1_今の足の始まり_utc", "B1_比べた日数", "B1_比べた本数", "B2_今の幅pips", "B2_6本前の幅pips",
         "B3_真ん中", "B3_σpips", "B4_外で閉じた_入る向き", "B4_外で閉じた_逆", "B5_真ん中", "B5_5本前の真ん中", "B5_σpips",
         "B6_反対の線", "B6_6本前の反対の線", "B6_σpips"]
HEAD = ["id", "形", "向き", "組_合わせ", "入る時刻_utc"]
C_HEAD = ["id", "形", "向き", "入る時刻_utc", "時点の種類", "時点_utc", "時点なし", "C1", "C2", "C3"]
MID_C = ["C1_反対の線", "C1_6本前の反対の線", "C1_σpips", "C2_終値", "C2_真ん中", "C2_σpips", "C3_時点の幅pips", "C3_入る時の幅pips"]


def read_m1():
    f = WORK / "usdjpy.npz"
    if not f.exists():
        parts = []
        for y in (2022, 2023, 2024):
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose"], chunksize=20000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < pd.Timestamp("2024-02-01")).values
                x = ch.loc[keep, ["BidClose"]].copy(); x["t"] = t[keep].values; parts.append(x)
                if not keep.all(): break
        x = pd.concat(parts).sort_values("t").drop_duplicates("t")
        m = x.t.values.astype("datetime64[m]").astype(np.int64); use = (m >= START) & (m < STOP)
        WORK.mkdir(parents=True, exist_ok=True); np.savez(f, t=m[use], c=x.BidClose.values[use])
    d = dict(np.load(f)); return d["t"], d["c"]


class Book:
    def __init__(self, t, c):
        self.t, self.c = t, c; self.bars = {}
        for m in (5, 15, 60):
            g = t // m; last = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); s = g[last] * m; cc = c[last]
            mid = np.full(len(cc), np.nan); sd = np.full(len(cc), np.nan)
            if len(cc) >= 20:
                w = np.lib.stride_tricks.sliding_window_view(cc, 20); mid[19:] = w.mean(axis=1); sd[19:] = w.std(axis=1)
            self.bars[m] = (s, cc, mid, sd)
        d, n = np.unique(t // 1440, return_counts=True); self.days = d[n >= 600]
        big = np.r_[0, np.cumsum(np.diff(self.bars[15][0]) > HOLE)]; i = np.arange(len(big)); self.cross15 = big != big[np.maximum(i - 19, 0)]  # 15分足の20本の窓が穴をまたぐか

    def at(self, m, T, back):
        """T までに閉じた最後の m 分足の番号。その back 本前の帯まで使えなければ None と理由。"""
        j = int(np.searchsorted(self.t, T - 1, "right")) - 1
        if j < 0 or T - 1 - self.t[j] > 3: return None, "直前の足が無い"
        s = self.bars[m][0]; k = int(np.searchsorted(s, T - m, "right")) - 1
        first = k - back - 19
        if first < 0: return None, f"{m}分足が足りない"
        if np.diff(np.r_[s[first:k + 1], T]).max() > HOLE: return None, "データの穴をまたぐ"
        return k, ""


def b6(bk, T, sg):
    k, e = bk.at(5, T, 6)
    if k is None: return None, e
    s, c, mid, sd = bk.bars[5]
    now, old = mid[k] - sg * 2 * sd[k], mid[k - 6] - sg * 2 * sd[k - 6]
    if not sd[k] > 1e-9: return None, "σが0"
    return (-sg * (now - old) / sd[k], now, old, sd[k]), ""


def entry(bk, T, sg, E):
    o = {c: UNK for c in B + MID_B}; why = []
    # B1
    k, e = bk.at(15, T, 0)
    if k is None: why.append("B1:" + e)
    else:
        s, c, mid, sd = bk.bars[15]; now = 4 * sd[k]; o["B1_今の幅pips"] = round(100 * now, 3); o["B1_今の足の始まり_utc"] = str(np.datetime64(int(s[k]), "m"))
        d = bk.days[bk.days < T // 1440][-20:]; o["B1_比べた日数"] = len(d)
        if len(d) < 5: why.append("B1:前の日が5日に足りない")
        else:
            a, b = np.searchsorted(s, [d[0] * 1440, (d[-1] + 1) * 1440])
            ref = 4 * sd[a:b][np.isin(s[a:b] // 1440, d) & ~bk.cross15[a:b]]; ref = ref[~np.isnan(ref)]; o["B1_比べた本数"] = len(ref)  # 4日を超える穴をまたぐ帯は、比べる側からも除く(F774)
            r = np.round(ref, 9); n0 = round(float(now), 9)
            o["B1"] = round(float(((r < n0).sum() + (r == n0).sum() / 2) / len(r)), 4)
    # B2
    k, e = bk.at(5, T, 6)
    if k is None: why.append("B2:" + e)
    else:
        sd = bk.bars[5][3]; o["B2_今の幅pips"] = round(400 * sd[k], 3); o["B2_6本前の幅pips"] = round(400 * sd[k - 6], 3)
        if sd[k - 6] > 1e-9: o["B2"] = round(float(sd[k] / sd[k - 6]), 4)
        else: why.append("B2:6本前の幅が0")
    # B3
    k, e = bk.at(15, T, 0)
    if k is None: why.append("B3:" + e)
    else:
        s, c, mid, sd = bk.bars[15]; o["B3_真ん中"] = round(float(mid[k]), 5); o["B3_σpips"] = round(100 * sd[k], 3)
        if sd[k] > 1e-9: o["B3"] = round(float(sg * (E - mid[k]) / (2 * sd[k])), 4)
        else: why.append("B3:σが0")
    # B4
    k, e = bk.at(60, T, 9)
    if k is None: why.append("B4:" + e)
    else:
        s, c, mid, sd = bk.bars[60]; z = sg * (c[k - 9:k + 1] - mid[k - 9:k + 1]); w = sd[k - 9:k + 1]
        up, dn = int((z - w > 1e-9).sum()), int((-z - w > 1e-9).sum())
        o.update({"B4": up - dn, "B4_外で閉じた_入る向き": up, "B4_外で閉じた_逆": dn})
    # B5
    k, e = bk.at(60, T, 5)
    if k is None: why.append("B5:" + e)
    else:
        s, c, mid, sd = bk.bars[60]; o.update({"B5_真ん中": round(float(mid[k]), 5), "B5_5本前の真ん中": round(float(mid[k - 5]), 5), "B5_σpips": round(100 * sd[k], 3)})
        if sd[k] > 1e-9: o["B5"] = round(float(sg * (mid[k] - mid[k - 5]) / sd[k]), 4)
        else: why.append("B5:σが0")
    # B6
    v, e = b6(bk, T, sg)
    if v is None: why.append("B6:" + e)
    else: o.update({"B6": round(float(v[0]), 4), "B6_反対の線": round(float(v[1]), 5), "B6_6本前の反対の線": round(float(v[2]), 5), "B6_σpips": round(100 * v[3], 3)})
    o["分からない理由"] = " / ".join(why)
    return o


def after(bk, T, tau, sg):
    o = {c: UNK for c in ["C1", "C2", "C3"] + MID_C}; why = []
    v, e = b6(bk, tau, sg)
    if v is None: why.append("C1:" + e)
    else: o.update({"C1": round(float(v[0]), 4), "C1_反対の線": round(float(v[1]), 5), "C1_6本前の反対の線": round(float(v[2]), 5), "C1_σpips": round(100 * v[3], 3)})
    s, c, mid, sd = bk.bars[5]
    k, e = bk.at(5, tau, 0)
    if k is None: why += ["C2:" + e, "C3:" + e]
    else:
        o.update({"C2_終値": round(float(c[k]), 5), "C2_真ん中": round(float(mid[k]), 5), "C2_σpips": round(100 * sd[k], 3), "C3_時点の幅pips": round(400 * sd[k], 3)})
        if sd[k] > 1e-9: o["C2"] = round(float(sg * (c[k] - mid[k]) / sd[k] - 1), 4)
        else: why.append("C2:σが0")
        k0, e0 = bk.at(5, T, 0)
        if k0 is None or not sd[k0] > 1e-9: why.append("C3:入る時の幅が出せない " + e0)
        else: o["C3_入る時の幅pips"] = round(400 * sd[k0], 3); o["C3"] = round(float(sd[k] / sd[k0]), 4)
    o["分からない理由"] = " / ".join(why)
    return o


def scenes():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return M[M["組_合わせ"].isin(["主", "重ね"])].reset_index(drop=True)


def points():
    return pd.read_csv(TAB / "step_ha_after.csv.gz", dtype=str, keep_default_na=False)


sign = lambda s: {"買い": 1, "売り": -1}[s]


def one(bk, r):
    o = {k: r[k] for k in HEAD}
    o.update(entry(bk, MINS(r["入る時刻_utc"]), sign(r["向き"]), float(r["入る値段"])))
    return o


def one_c(bk, r):
    o = {k: r[k] for k in C_HEAD[:7]}
    if r["時点なし"]: o["時点なし"] = "時点なし"; return o
    o.update(after(bk, MINS(r["入る時刻_utc"]), MINS(r["時点_utc"]), sign(r["向き"])))
    return o


def build():
    assert not OUT.exists() and not OUT_C.exists()
    bk = Book(*read_m1())
    M = scenes()
    X = pd.DataFrame([one(bk, r) for r in M.to_dict("records")], columns=HEAD + B + MID_B + ["分からない理由"])
    P = points(); main = set(M.id[M["組_合わせ"] == "主"]); assert set(P.id) == main, (len(set(P.id)), len(main))
    Y = pd.DataFrame([one_c(bk, r) for r in P.to_dict("records")], columns=C_HEAD + MID_C + ["分からない理由"])
    X.to_csv(OUT, index=False, compression="gzip"); Y.to_csv(OUT_C, index=False, compression="gzip")
    print(X.shape, X["組_合わせ"].value_counts().to_dict(), "c_cf", int((X["形"] == "c_cf").sum()), Y.shape)


# ---- 別の書き方(pandas。時点より後の1分足を消してから作る)----
def frames(s, T, m):
    g = s.groupby(s.index // m).last(); g = g[(g.index + 1) * m <= T]
    return g, g.rolling(20).mean(), g.rolling(20).std(ddof=0)


def other_entry(s, days, T, sg, E):
    s = s.iloc[s.index.searchsorted(T - 45 * 1440):s.index.searchsorted(T)]
    c5, m5, d5 = frames(s, T, 5); c15, m15, d15 = frames(s, T, 15); c60, m60, d60 = frames(s, T, 60)
    d = [q for q in days if q < T // 1440][-20:]
    v = {}
    if len(d) >= 5:
        w = (4 * d15)[np.isin(d15.index * 15 // 1440, d)].dropna().round(9); n = round(4 * d15.iloc[-1], 9)
        v["B1"] = ((w < n).sum() + 0.5 * (w == n).sum()) / len(w)
    v["B2"] = d5.iloc[-1] / d5.iloc[-7]
    v["B3"] = sg * (E - m15.iloc[-1]) / (2 * d15.iloc[-1])
    z = (sg * (c60 - m60)).tail(10); w = d60.tail(10)
    v["B4"] = int((z > w + 1e-9).sum()) - int((z < -w - 1e-9).sum())
    v["B5"] = sg * (m60.iloc[-1] - m60.iloc[-6]) / d60.iloc[-1]
    opp = m5 - sg * 2 * d5
    v["B6"] = -sg * (opp.iloc[-1] - opp.iloc[-7]) / d5.iloc[-1]
    return v


def other_after(s, T, tau, sg):
    s = s.iloc[s.index.searchsorted(tau - 20 * 1440):s.index.searchsorted(tau)]
    c5, m5, d5 = frames(s, tau, 5); opp = m5 - sg * 2 * d5
    d0 = frames(s[s.index < T], T, 5)[2].iloc[-1]
    return dict(C1=-sg * (opp.iloc[-1] - opp.iloc[-7]) / d5.iloc[-1], C2=(sg * (c5.iloc[-1] - m5.iloc[-1]) - d5.iloc[-1]) / d5.iloc[-1], C3=d5.iloc[-1] / d0)


def check(part, n):
    t, c = read_m1(); s = pd.Series(c, index=t); cnt = s.groupby(s.index // 1440).size(); days = list(cnt[cnt >= 600].index)
    X = pd.read_csv(OUT, dtype=str, keep_default_na=False); M = scenes().set_index("id")
    Y = pd.read_csv(OUT_C, dtype=str, keep_default_na=False); bad = []; cells = 0
    for r in X.iloc[part::n].to_dict("records"):
        v = other_entry(s, days, MINS(r["入る時刻_utc"]), sign(r["向き"]), float(M.at[r["id"], "入る値段"]))
        for k in B:
            if r[k] == UNK: continue
            cells += 1
            if k not in v or not abs(float(r[k]) - v[k]) <= 2e-4: bad.append((r["id"], k, r[k], v.get(k)))
    for r in Y.iloc[part::n].to_dict("records"):
        if r["時点なし"]: continue
        v = other_after(s, MINS(r["入る時刻_utc"]), MINS(r["時点_utc"]), sign(r["向き"]))
        for k in ("C1", "C2", "C3"):
            if r[k] == UNK: continue
            cells += 1
            if not abs(float(r[k]) - v[k]) <= 2e-4: bad.append((r["id"], r["時点の種類"], k, r[k], v[k]))
    print("別の書き方", part, "/", n, "照らした値", cells, "違い", len(bad), bad[:5])


def brk():
    t, c = read_m1(); bk = Book(t, c); M = scenes(); P = points(); P = P[P["時点なし"] == ""]
    rs = np.random.RandomState(3103); bad = 0
    def broken(T):
        a = int(np.searchsorted(t, T - 60 * 1440)); b = int(np.searchsorted(t, T))
        cc = c[a:b + 3000].copy(); cc[b - a:] = 50 + 100 * rs.rand(len(cc) - (b - a))
        return Book(t[a:b + 3000], cc)
    for r in M.iloc[rs.choice(len(M), 150, replace=False)].to_dict("records"):
        bad += one(broken(MINS(r["入る時刻_utc"])), r) != one(bk, r)
    for r in P.iloc[rs.choice(len(P), 150, replace=False)].to_dict("records"):
        bad += one_c(broken(MINS(r["時点_utc"])), r) != one_c(bk, r)
    print("後の足を壊した 300 行、違う行", bad)


def stats():
    rd = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    X = rd(OUT.name); Y = rd(OUT_C.name)
    num = lambda s: pd.to_numeric(s, errors="coerce")
    def summary(name, s):
        v = num(s); unk = int(v.isna().sum()); v = v.dropna(); q = v.quantile([.25, .5, .75]).round(3).tolist()
        top = v.value_counts(normalize=True)
        print(f"{name} 行{len(s)} 分からない{unk} 四分位{q} 最小{v.min()} 最大{v.max()} 種類{v.nunique()} 一番多い値{top.index[0]}が{top.iloc[0]:.1%}")
    for k in B:
        summary(k, X[k]); 
        for g in ("主", "重ね"): summary(f"  {k} {g}", X.loc[X["組_合わせ"] == g, k])
    print("B 理由", X["分からない理由"][X["分からない理由"] != ""].str.split(" / ").explode().value_counts().to_dict())
    for p in ("P1", "P2"):
        h = Y[(Y["時点の種類"] == p) & (Y["時点なし"] == "")]; print(p, "時点なし", int(((Y["時点の種類"] == p) & (Y["時点なし"] != "")).sum()))
        for k in ("C1", "C2", "C3"): summary(f"{p} {k}", h[k])
        print(p, "理由", h["分からない理由"][h["分からない理由"] != ""].str.split(" / ").explode().value_counts().to_dict())
    H = rd("step_hn_ways.csv.gz").set_index("id"); J = rd("step_hj_ways2.csv.gz").set_index("id")
    ids = X.id; assert ids.isin(H.index).all() and ids.isin(J.index).all()
    assert (H.loc[ids, "入る時刻_utc"].values == X["入る時刻_utc"].values).all() and (J.loc[ids, "入る時刻_utc"].values == X["入る時刻_utc"].values).all()
    one_h = lambda s: s.map({"両方": 1, "ドルだけ": 0, "円だけ": 0, "どちらも逆": 0})
    T = pd.DataFrame({"H1(両方=1)": one_h(H.loc[ids, "H1"]).values})
    for k in range(2, 10): T[f"H{k}"] = num(H.loc[ids, f"H{k}"]).values
    for k in range(1, 10): T[f"J{k}"] = num(J.loc[ids, f"J{k}"]).values
    for k in B: T[k] = num(X[k]).values
    for label, mask in (("主+重ね", np.ones(len(X), bool)), ("主", (X["組_合わせ"] == "主").values)):
        C = T[mask].corr(method="spearman"); cs = list(C.columns)
        pr = [(a, b, round(C.at[a, b], 3)) for i, a in enumerate(cs) for b in cs[i + 1:] if abs(C.at[a, b]) > 0.6]
        print("相関 |r|>0.6", label, pr)
        print(" B の一番大きい相手", {k: max(((c, round(C.at[k, c], 2)) for c in cs if c != k), key=lambda z: abs(z[1])) for k in B})
    for p in ("P1", "P2"):
        h = Y[(Y["時点の種類"] == p) & (Y["時点なし"] == "")]
        A = rd("step_ha_after.csv.gz"); A = A[A["時点の種類"] == p].set_index("id").loc[h.id]
        T2 = pd.DataFrame({k: num(h[k]).values for k in ("C1", "C2", "C3")})
        T2["A1(両方=1)"] = one_h(A.A1).values
        for k in ("A2", "A4", "A5", "A6", "記録_もうけ割る損切り幅"): T2[k] = num(A[k]).values
        C = T2.corr(method="spearman"); cs = list(C.columns)
        print("相関", p, "|r|>0.6", [(a, b, round(C.at[a, b], 3)) for i, a in enumerate(cs) for b in cs[i + 1:] if abs(C.at[a, b]) > 0.6 and (a[0] == "C" or b[0] == "C")])
        print(" C の一番大きい相手", {k: max(((c, round(C.at[k, c], 2)) for c in cs if c != k), key=lambda z: abs(z[1])) for k in ("C1", "C2", "C3")})


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "build": build()
    elif a == "check": check(int(sys.argv[2]), int(sys.argv[3]))
    elif a == "break": brk()
    else: stats()
