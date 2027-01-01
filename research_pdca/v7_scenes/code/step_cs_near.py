"""実験。観測専用 / READY通知不可 / 売買未使用。手順CS: PREREG_ROYAL1 追記8 の「似ている場面」。1 場面と表し方を渡すと、似ている順の 20 個を返す。勝ち負けは読まない。
追記8 の決まり: 入る時刻が 24 時間以上前で、今の入る時刻までに終わっている場面。同じ日は 1 つ。似ている順に 20 個。同じ点の中では新しい方から。
追記8 に文が無くて AI が決めた所(仮):
 相手は線の場面 2,377 だけ(三角は絵だけ、なので混ぜない)。同じ日 = 入る時刻の UTC の日。言葉の点 = 5 つの言葉のうち同じ場所で同じ言葉の数。
 A と B が同じ足の場面は、骨組みと言葉で比べない(言葉は同じ点から作るため)。
 「終わりの時刻」は呼ぶ側が表(id -> 時刻)で渡す。本物の終わりの時刻はここでは計算しない。
python3 -B step_cs_near.py words / count / check"""
import gzip
import importlib.util
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7csq", HERE / "code/step_cq_build.py")
np, pd, TAB, NS = Q.np, Q.pd, Q.TAB, Q.NS
WORDS = TAB / "step_cs_words.csv.gz"
METHODS = ("骨組み", "勢い", "向き", "言葉")             # 追記8 の 4 つ
EXTRA = ("勢い重み", "勢い1分", "言葉2倍境")             # 参考の列
N, PRE = 20, 24
H24 = np.timedelta64(24, "h")


def pre_word(v, lo, hi):
    return "横ばい" if abs(v) < lo else ("急な" if abs(v) >= hi else "ゆるい") + ("上げ" if v > 0 else "下げ")


def words():
    """言葉に足す「手前」の 1 語: A の足の 24 本前の終値 → A の足の終値 ÷ A の足の 5分足ATR。三角は始めの点の手前。"""
    _m1, _c, d = Q.A.load(); I = Q.inputs(); end = d.end["M5"]; c = d.arr["M5"][3]; atr = d.X["atr"]["M5"]
    old = Q.read("step_cq_ways.csv.gz").set_index("id"); out = []
    for i, q in I["main"].iterrows():
        sg = 1 if q["side"] == "買い" else -1; tri = q["形"] == "c"
        t = I["tri"].start_t[i] if tri else I["pts"].A_t[i]
        o = dict(id=i, 形="三角" if tri else "線", A_t=t, pre_move="", pre_word="", pre_word2="", pre_flag="", words5="", words5_2="")
        a = int(np.searchsorted(end, NS(t), "left")) if t else -1
        if a >= PRE:
            assert end[a] == NS(t) and end[a] <= NS(q["入る時刻_utc"])
            v = float(sg * (c[a] - c[a - PRE]) / atr[a])
            o.update(pre_move=f"{v:.3f}", pre_word=pre_word(v, 1.5, 4), pre_word2=pre_word(v, 3, 8), pre_flag=Q.flag(end, a - PRE, a, 5))
            if old.words[i]: o.update(words5=f"{o['pre_word']} → {old.words[i]}", words5_2=f"{o['pre_word2']} → {old.words[i]}")
        out.append(o)
    R = pd.DataFrame(out)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CS: 言葉の「手前」の 1 語。pre_word は境 1.5・4、pre_word2 は 3・8。区切りは AI の仮。code/step_cs_near.py\n"
    WORDS.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), "手前の足が足りない", int((R.pre_word == "").sum()), "印", R.pre_flag.replace("", "なし").value_counts().to_dict())
    for f in ("線", "三角"):
        g = R[R.形 == f]
        for col, w, name in (("pre_word", "words5", "境1.5・4"), ("pre_word2", "words5_2", "境3・8")):
            v = g[g[w] != ""][w].value_counts()
            print(f, name, "手前の語", g[col].value_counts().to_dict(), "| 言葉の種類", len(v), "1回だけの行", int((v == 1).sum()), "一番多い並び", f"{v.index[0]} {v.iloc[0]}")


class Near:
    """線の場面だけ。scores(i, 表し方) は全部の線の場面との点。near() が追記8 の決まりで 20 個。"""

    def __init__(self, ways=None, pre=None, points=None, base=None):
        CO = _load("v7csco", HERE / "code/step_co_find.py")
        W = Q.read("step_cq_ways.csv.gz") if ways is None else ways
        P = Q.read("step_cs_words.csv.gz") if pre is None else pre
        W = W[W.形 == "線"].reset_index(drop=True); P = P.set_index("id").loc[W.id]
        self.ids = W.id.values.astype(str); self.pos = {v: k for k, v in enumerate(self.ids)}
        self.t = pd.to_datetime(W.入る時刻_utc).values.astype("datetime64[m]"); self.day = self.t.astype("datetime64[D]")
        self.X = {"勢い": W[Q.M5C].replace("", "nan").values.astype(float), "勢い1分": W[Q.M1C].replace("", "nan").values.astype(float)}
        self.X["勢い重み"] = self.X["勢い"]
        self.weight = {"勢い": np.ones(Q.N5), "勢い重み": np.r_[np.ones(Q.N5 - 6), 2 * np.ones(6)], "勢い1分": np.ones(Q.N1)}
        self.dir = np.array([list(a + b) for a, b in zip(W.pos_str, W.slope_str)])
        self.words = {n: np.array([(s.split(" → ") if s else [""] * 5) for s in P[c]]) for n, c in (("言葉", "words5"), ("言葉2倍境", "words5_2"))}
        self.no_ab = (W.skel_ok == "○").values
        self.has_words = self.no_ab & (P.words5.values != "")
        # 骨組み: step_co_find(= step_cj_find の式)の 4 組。0% の基準は固定の数(2023-01-31 までの行から)
        L = CO.CJF["Lines"]() if points is None else points
        self.L = L; col = np.array([{v: k for k, v in enumerate(L.ids)}[i] for i in self.ids])
        self.sk = {n: x[col] for n, x in L.X.items()}
        flat = np.flatnonzero((self.t < np.datetime64(Q.CUT)) & ~np.isnan(self.X["勢い"]).any(1) & ~np.isnan(self.X["勢い1分"]).any(1))
        g = np.random.default_rng(1); a, b = flat[g.integers(0, len(flat), (2, 20000))]
        self.base = {n: self._dist(n, x[a], x[b]).mean() for n, x in self.X.items()} if base is None else base

    def _dist(self, n, a, b):
        return (np.abs(a - b) * self.weight[n]).sum(-1) / self.weight[n].sum()

    def usable(self, method):
        if method == "骨組み": return self.no_ab
        if method.startswith("言葉"): return self.has_words
        if method in ("向き", "新しい"): return np.ones(len(self.ids), bool)
        return ~np.isnan(self.X[method]).any(1)

    def scores(self, i, method):
        """骨組み・勢いは %、向きは 12 個のうち同じ数、言葉は 5 個のうち同じ数。"""
        j = self.pos[i]
        if method == "新しい": return np.zeros(len(self.ids))     # 追記11: 似ているかを見ない(全部同点 → 新しい順)
        if method == "骨組み":
            L = self.L
            return sum(L.PW[n] * 100 * (1 - np.sqrt(((x - x[j]) ** 2 * L.W).sum(1)) / L.base[n]) for n, x in self.sk.items())
        if method == "向き": return (self.dir == self.dir[j]).sum(1).astype(float)
        if method.startswith("言葉"): return (self.words[method] == self.words[method][j]).sum(1).astype(float)
        x = self.X[method]; return 100 * (1 - self._dist(method, x, x[j]) / self.base[method])

    def near(self, i, method, ends, n=N):
        """ends: 終わりの時刻の表(pd.Series id -> 時刻。無い id は「まだ終わっていない」)。-> [(id, 点)]。今の場面が比べられない時は None。"""
        j = self.pos[i]
        if not self.usable(method)[j]: return None
        if getattr(self, "_ends", None) is not ends:
            self._ends = ends; self._e = pd.to_datetime(ends.reindex(self.ids)).values.astype("datetime64[m]")
        e = self._e
        ok = self.usable(method) & (self.t <= self.t[j] - H24) & ~np.isnat(e) & (e <= self.t[j])
        k = np.flatnonzero(ok); v = np.round(self.scores(i, method)[k], 6)           # 丸めるのは、足し算の最後の桁の差で同じ点の順が変わるため
        order = np.lexsort((self.ids[k], -self.t[k].astype(np.int64), -v))           # 点が高い順、同じ点は新しい方
        _u, first = np.unique(self.day[k][order], return_index=True)                 # 同じ日は一番上の 1 つ
        take = order[np.sort(first)][:n]
        return [(str(self.ids[k[z]]), float(v[z])) for z in take]


def fake_ends():
    """点検用の作り物: 入った 6 時間後に終わった事にする。"""
    m = Q.read("step_bp_main.csv").set_index("id")
    return pd.to_datetime(m["入る時刻_utc"]) + pd.Timedelta("6h")


def count():
    T0 = time.time(); S = Near(); ends = fake_ends()
    print(f"作り物の終わりの時刻(入って6時間後)。線の場面 {len(S.ids)}")
    for m in METHODS + EXTRA:
        short = none = 0; by = {"2022": 0, "2023": 0}
        for i in S.ids:
            g = S.near(i, m, ends)
            if g is None: none += 1
            elif len(g) < N:
                short += 1; by["2022" if S.t[S.pos[i]] < np.datetime64(Q.CUT) else "2023"] += 1
        print(m, "20個に足りない", short, by, "今の場面が比べられない", none)
    print(f"{time.time() - T0:.0f}秒")


# ---------------- 点検 ----------------
def mirror_tables():
    """値段を上下にひっくり返し(300 − 値段)、買いと売りを入れ替えて、表し方を作り直す。"""
    _m1, _c, d = Q.A.load(); m1 = _m1
    m = m1.copy()
    for s in ("Bid", "Ask"):
        m[s + "Open"], m[s + "Close"] = 300 - m1[s + "Open"], 300 - m1[s + "Close"]
        m[s + "High"], m[s + "Low"] = 300 - m1[s + "Low"], 300 - m1[s + "High"]
    I = Q.inputs(); I["main"] = I["main"].copy(); I["main"]["side"] = I["main"]["side"].map({"買い": "売り", "売り": "買い"})
    class D:
        end, off, X = d.end, d.off, d.X
        arr = {tf: (300 - v[0], 300 - v[2], 300 - v[1], 300 - v[3]) for tf, v in d.arr.items()}
    pm = Q.prep_m1(m)
    W = pd.DataFrame([Q.row(D, pm, I, i) for i in I["main"].index]).astype(str)
    return d, D, I, W


def check():
    T0 = time.time(); S = Near(); ends = fake_ends()
    lines = S.ids[np.random.RandomState(20270112).choice(len(S.ids), 100, replace=False)]
    full = {(i, m): S.near(i, m, ends) for i in lines for m in METHODS}
    ids = lambda g: None if g is None else [a for a, _ in g]
    # (1) 後の場面を全部消す(0%の基準の数は固定のまま)
    W = Q.read("step_cq_ways.csv.gz"); P = Q.read("step_cs_words.csv.gz"); bad = 0
    early = {}
    for i in lines:
        ti = S.t[S.pos[i]]
        C = Near.__new__(Near); C.__dict__.update(S.__dict__); C.__dict__.pop("_ends", None)
        keep = S.t <= ti
        C.ids = S.ids[keep]; C.pos = {v: k for k, v in enumerate(C.ids)}; C.t = S.t[keep]; C.day = S.day[keep]; C.dir = S.dir[keep]; C.no_ab = S.no_ab[keep]; C.has_words = S.has_words[keep]
        C.X = {n: x[keep] for n, x in S.X.items()}; C.words = {n: x[keep] for n, x in S.words.items()}; C.sk = {n: x[keep] for n, x in S.sk.items()}
        for m in METHODS: bad += ids(C.near(i, m, ends[ends.index.isin(C.ids)])) != ids(full[i, m])
        # 参考: 骨組みの 0% の基準も、今より前の行だけで作り直した時
        L = S.L; before = np.flatnonzero(pd.to_datetime(L.pts.set_index("id").loc[L.ids, "T"]).values < ti)
        if len(before) > 200:
            g = np.random.default_rng(1); a, b = before[g.integers(0, len(before), (2, 20000))]
            C2 = Near.__new__(Near); C2.__dict__.update(S.__dict__); C2.__dict__.pop("_ends", None)
            class L2: PW, W = L.PW, L.W; base = {n: np.sqrt(((x[a] - x[b]) ** 2 * L.W).sum(1)).mean() for n, x in L.X.items()}
            C2.L = L2; g2, g1 = ids(C2.near(i, "骨組み", ends)), ids(full[i, "骨組み"])
            if g1 is not None: early[i] = len(set(g1) - set(g2))
    v = np.array(list(early.values()))
    print("(1) 後の場面を全部消す: 100場面×4 で違い", bad)
    print(f"    参考: 骨組みの0%の基準も今より前の行だけで作り直すと、20個が変わる場面 {int((v > 0).sum())}/{len(v)}、入れ替わる数 平均 {v.mean():.2f}・最大 {int(v.max())}")
    # (2) 買い売りを返す
    d, D, I, Wm = mirror_tables()
    base = Q.read("step_cq_ways.csv.gz"); cols = Q.M5C + Q.M1C + ["pos_str", "slope_str", "words", "skel_ok"]
    dif = {c: int((base[c] != Wm[c]).sum()) for c in ("pos_str", "slope_str", "words", "skel_ok")}
    num = np.nanmax(np.abs(base[Q.M5C + Q.M1C].replace("", "nan").values.astype(float) - Wm[Q.M5C + Q.M1C].replace("", "nan").values.astype(float)))
    cm = d.arr["M5"][3]; Pm = P.copy(); k = 0
    for r, q in enumerate(P.itertuples(index=False)):
        if q.pre_move == "": continue
        a = int(np.searchsorted(d.end["M5"], NS(q.A_t), "left")); sg = 1 if I["main"].side[q.id] == "買い" else -1
        v = float(sg * (D.arr["M5"][3][a] - D.arr["M5"][3][a - PRE]) / d.X["atr"]["M5"][a])
        Pm.iat[r, P.columns.get_loc("words5")] = "" if q.words5 == "" else f"{pre_word(v, 1.5, 4)} → {Wm.words[r]}"
        k += abs(v - float(q.pre_move)) > .0011
    # 骨組み: 表の値段と線を返して、位置・大きさ・角度を作り直す
    L = S.L; p = L.pts.loc[L.ids]; sgm = np.where(p.side == "買い", -1.0, 1.0); u = p.unit_pips.astype(float).values / 100
    y = np.stack([np.round(sgm * ((300 - p[f"{n}_px"].astype(float).values) - (300 - p[f"{n}_line_px"].astype(float).values)) / u, 6) for n in "ABCD"], 1)
    old = np.stack([p[f"{n}_pos"].astype(float).values for n in "ABCD"], 1)
    pos_dif = float(np.abs(y - old)[p.src.values == "行"].max())
    M = Near(ways=Wm, pre=Pm, points=L, base=S.base)
    bad = sum(ids(M.near(i, m, ends)) != ids(full[i, m]) for i in lines for m in ("勢い", "向き", "言葉"))
    print("(2) 買い売りを返して作り直す: 表の違う行", dif, "勢いの数の差 最大", float(num), "手前の語の数の違い", k, "| 100場面×3(勢い・向き・言葉)で違う", bad)
    print(f"    骨組み: 返した値段と線から作り直した線からの位置と表の差 最大 {pos_dif:.3f} 本分(表は値段を小数3桁に丸めてある)")
    # (3) 別の書き方
    bad = other(lines, full, ends)
    print("(3) 別の書き方 100場面×4 で違い", bad)
    print(f"{time.time() - T0:.0f}秒")


def other(lines, full, ends):
    """表の字を読んで、素のループで同じ 20 個を作る。"""
    rd = lambda f: {r["id"]: r for r in Q.read(f).to_dict("records")}
    W, P, C = rd("step_cq_ways.csv.gz"), rd("step_cs_words.csv.gz"), rd("step_co_points.csv.gz")
    allc = [r for r in Q.read("step_co_points.csv.gz").to_dict("records") if r["src"] == "行"]
    t = {i: pd.Timestamp(r["入る時刻_utc"]) for i, r in W.items() if r["形"] == "線"}
    e = {i: ends[i] for i in t}
    root = lambda v: (1 if v > 0 else -1 if v < 0 else 0) * abs(v) ** .5
    groups = ((.3, ("B_pos", "C_pos", "D_pos"), root), (.25, ("AB_size", "BC_size", "CD_size"), root), (.3, ("AB_angle", "BC_angle", "CD_angle"), float),
              (.15, ("AB_bars", "BC_bars", "CD_bars"), lambda v: float(np.log2(max(v, 1)))))
    feat = lambda r: [[f(float(r[c])) for c in cols] for _p, cols, f in groups]
    old = [k for k, r in enumerate(allc) if pd.Timestamp(r["T"]) < pd.Timestamp(Q.CUT)]
    g = np.random.default_rng(1); a, b = g.integers(0, len(old), (2, 20000)); F = [feat(r) for r in allc]
    dist = lambda x, y: sum(w * (p - q) ** 2 for w, p, q in zip((.3, .35, .35), x, y)) ** .5
    base = [sum(dist(F[old[i]][n], F[old[j]][n]) for i, j in zip(a, b)) / 20000 for n in range(4)]
    FF = {i: feat(C[i]) for i in t if C[i]["ok"] == "○"}
    mom = {i: [float(W[i][c]) for c in Q.M5C] for i in t if "" not in [W[i][c] for c in Q.M5C]}
    flat = [i for i in t if t[i] < pd.Timestamp(Q.CUT) and i in mom and "" not in [W[i][c] for c in Q.M1C]]
    flat_all = [i for i in W if W[i]["形"] == "線" and i in flat]
    g = np.random.default_rng(1); a, b = g.integers(0, len(flat_all), (2, 20000))
    mbase = sum(sum(abs(x - y) for x, y in zip(mom[flat_all[i]], mom[flat_all[j]])) / 24 for i, j in zip(a, b)) / 20000
    ok = {"骨組み": lambda i: W[i]["skel_ok"] == "○", "勢い": lambda i: i in mom, "向き": lambda i: True, "言葉": lambda i: W[i]["skel_ok"] == "○" and P[i]["words5"] != ""}
    score = {"骨組み": lambda i, j: sum(gr[0] * 100 * (1 - dist(FF[i][n], FF[j][n]) / base[n]) for n, gr in enumerate(groups)),
             "勢い": lambda i, j: 100 * (1 - sum(abs(x - y) for x, y in zip(mom[i], mom[j])) / 24 / mbase),
             "向き": lambda i, j: sum(x == y for x, y in zip(W[i]["pos_str"] + W[i]["slope_str"], W[j]["pos_str"] + W[j]["slope_str"])),
             "言葉": lambda i, j: sum(x == y for x, y in zip(P[i]["words5"].split(" → "), P[j]["words5"].split(" → ")))}
    bad = 0; h24 = pd.Timedelta("24h")
    for i in lines:
        i = str(i)
        for m in METHODS:
            if not ok[m](i): bad += full[i, m] is not None; continue
            cand = [(-round(score[m](i, j), 6), -t[j].value, j) for j in t if t[j] <= t[i] - h24 and e[j] <= t[i] and ok[m](j)]
            got, days = [], set()
            for _s, _t, j in sorted(cand):
                if t[j].date() in days: continue
                days.add(t[j].date()); got.append(j)
                if len(got) == N: break
            bad += got != [a for a, _ in full[i, m]]
    return bad


if __name__ == "__main__":
    dict(words=words, count=count, check=check)[sys.argv[1]]()
