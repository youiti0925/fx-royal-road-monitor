"""実験。観測専用 / READY通知不可 / 売買未使用。手順HB の照らし(HINT_PLAN_3.md の文から別の書き方で計算)。勝ち負けは読まない・作らない。
numpy の窓で場面ごとに 1 分足から足を作り直す。1 分足は USDJPY Bid 終値、2022-02-11〜2024-01-31 だけ。
文に無く、作った係の「決めた事」に合わせた所(AI の仮): B1 の比べる日=入る日より前の 1 分足 600 本以上の日 最大20日(5日以上)、
順位=(狭い+同じの半分)÷全部、4日超の穴・直前の足が3分より古い時は分からない。
nice -n 15 python3 -B step_hb_check.py [compare|future|mirror|tails]"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/bbhint")
BEG, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
HOLE = 4 * 1440
BCOL = ["B1", "B2", "B3", "B4", "B5", "B6"]; CCOL = ["C1", "C2", "C3"]
MIN = lambda s: int(np.datetime64(str(s)[:16], "m").astype(np.int64))


def load():
    f = WORK / "chk_usdjpy.npz"
    if not f.exists():
        ts, cs = [], []
        for y in (2022, 2023, 2024):
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose"], chunksize=20000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
                k = ((t >= BEG) & (t < END)).values
                ts.append(t.values[k].astype("datetime64[m]").astype(np.int64)); cs.append(ch.BidClose.values[k])
                if (t >= END).any(): break
        t = np.concatenate(ts); c = np.concatenate(cs); t, i = np.unique(t, return_index=True)
        WORK.mkdir(parents=True, exist_ok=True); np.savez(f, t=t, c=c[i])
    z = np.load(f)
    return z["t"], z["c"]


def bands(t, c, m, T, leak):
    """T までに閉じた m 分足の帯。-> (足の始まり, 終値, 真ん中, σ, 帯に使う最初の1分足の番号)。leak はわざと 1 本先まで読む版。"""
    hi = int(np.searchsorted(t, T + 1 if leak else T))
    lo = int(np.searchsorted(t, T - 60 * 1440))
    g = t[lo:hi] // m
    last = np.flatnonzero(np.r_[g[1:] != g[:-1], True]) if len(g) else np.array([], int)
    first = np.r_[0, last[:-1] + 1] if len(g) else last
    start = g[last] * m
    if not leak:
        k = start + m <= T; last, first, start = last[k], first[k], start[k]
    cl = c[lo:hi][last]
    if len(cl) < 20: return None
    w = swv(cl, 20)
    return start[19:], cl[19:], w.mean(1), w.std(1), lo + first[:len(w)]


def usable(t, T, b, nbar, leak):
    """直前 nbar 本の帯が使えるか。"""
    if b is None or len(b[1]) < nbar: return False
    hi = int(np.searchsorted(t, T + 1 if leak else T))
    if hi == 0 or T - 1 - t[hi - 1] > 3: return False
    a = int(b[4][-nbar])
    seg = t[max(a - 1, 0):hi]
    return not (np.diff(seg) > HOLE).any()


def b6(b, sg):
    _, _, mid, sd, _ = b
    opp = mid - sg * 2 * sd
    return -sg * (opp[-1] - opp[-7]) / sd[-1] if sd[-1] > 1e-12 else np.nan


def at_entry(t, c, days, T, sg, E, leak=False, drop_hole=True):
    o = dict.fromkeys(BCOL, np.nan); aux = {}
    b5m = bands(t, c, 5, T, leak); b15 = bands(t, c, 15, T, leak); h = bands(t, c, 60, T, leak)
    if usable(t, T, b15, 1, leak):
        start, _, mid, sd, first = b15
        prev = days[days < T // 1440][-20:]
        if len(prev) >= 5:
            wid = 4 * sd
            ok = np.isin(start // 1440, prev)
            # 4日超の穴をまたぐ帯は比べる側からも除く
            fi = first[ok]; si = np.searchsorted(t, start[ok])
            gaps = np.flatnonzero(np.diff(t) > HOLE) + 1
            ok2 = np.searchsorted(gaps, fi, "right") == np.searchsorted(gaps, si, "right")
            ref = wid[ok][ok2] if drop_hole else wid[ok]
            o["B1"] = ((ref < wid[-1] - 1e-9).sum() + 0.5 * (np.abs(ref - wid[-1]) <= 1e-9).sum()) / len(ref)
        if sd[-1] > 1e-12: o["B3"] = sg * (E - mid[-1]) / (2 * sd[-1])
        aux["sd15"] = sd[-1]
    if usable(t, T, b5m, 7, leak):
        sd = b5m[3]
        o["B2"] = sd[-1] / sd[-7] if sd[-7] > 1e-12 else np.nan
        o["B6"] = b6(b5m, sg)
        aux.update(sd5=sd[-1], sd5_6=sd[-7])
    if usable(t, T, h, 10, leak):
        _, cl, mid, sd, _ = h
        d = sg * (cl[-10:] - mid[-10:]); s = sd[-10:]
        o["B4"] = int((d > s + 1e-9).sum()) - int((d < -s - 1e-9).sum())
    if usable(t, T, h, 6, leak):
        _, _, mid, sd, _ = h
        o["B5"] = sg * (mid[-1] - mid[-6]) / sd[-1] if sd[-1] > 1e-12 else np.nan
        aux.update(sd60=sd[-1])
    return o, aux


def after(t, c, T, tau, sg, leak=False):
    o = dict.fromkeys(CCOL, np.nan); aux = {}
    b = bands(t, c, 5, tau, leak)
    if b is None: return o, aux
    if usable(t, tau, b, 7, leak): o["C1"] = b6(b, sg)
    if usable(t, tau, b, 1, leak):
        _, cl, mid, sd, _ = b
        if sd[-1] > 1e-12: o["C2"] = (sg * (cl[-1] - mid[-1]) - sd[-1]) / sd[-1]
        e = bands(t, c, 5, T, leak)
        if usable(t, T, e, 1, leak) and e[3][-1] > 1e-12:
            o["C3"] = sd[-1] / e[3][-1]
            aux = dict(sd=sd[-1], sd_entry=e[3][-1])
    return o, aux


def tables():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False,
                    usecols=["id", "向き", "組_合わせ", "入る時刻_utc", "入る値段"])
    M = M[M["組_合わせ"].isin(["主", "重ね"])].set_index("id", drop=False)
    B = pd.read_csv(TAB / "step_hb_ways3.csv.gz", comment="#").set_index("id", drop=False)
    C = pd.read_csv(TAB / "step_hb_after3.csv.gz", comment="#")
    H = pd.read_csv(TAB / "step_ha_after.csv.gz", comment="#", usecols=["id", "時点の種類", "時点_utc", "時点なし"])
    return M, B, C, H


def daylist(t):
    d, n = np.unique(t // 1440, return_counts=True)
    return d[n >= 600]


def num(v):
    return pd.to_numeric(v, errors="coerce")


def diff(mine, theirs):
    a = np.isnan(mine); b = np.isnan(theirs)
    with np.errstate(invalid="ignore"):
        return (a != b) | (~a & ~b & (np.abs(mine - theirs) > 0.5e-4 + 1e-6))


def compare():
    t, c = load(); days = daylist(t); M, B, C, H = tables()
    assert len(M) == len(B) and set(M.id) == set(B.id), (len(M), len(B))
    rows = []; ax = []
    for r in M.to_dict("records"):
        o, aux = at_entry(t, c, days, MIN(r["入る時刻_utc"]), 1 if r["向き"] == "買い" else -1, float(r["入る値段"]))
        rows.append(dict(id=r["id"], **o)); ax.append(dict(id=r["id"], **aux))
    X = pd.DataFrame(rows).set_index("id").loc[B.index]
    print("B 行", len(X))
    for k in BCOL:
        theirs = num(B[k]).values.astype(float); d = diff(X[k].values.astype(float), theirs)
        print(k, "違い", int(d.sum()), "分からない 自分/表", int(X[k].isna().sum()), int(np.isnan(theirs).sum()))
        for i in np.flatnonzero(d)[:3]: print("   ", B.index[i], B["入る時刻_utc"].iloc[i], "自分", X[k].iloc[i], "表", B[k].iloc[i])
    alt = np.array([at_entry(t, c, days, MIN(r["入る時刻_utc"]), 1 if r["向き"] == "買い" else -1, float(r["入る値段"]), drop_hole=False)[0]["B1"]
                    for r in M.loc[B.index].to_dict("records")], float)
    print("B1(穴をまたぐ幅も比べる側に入れる読み方) 違い", int(diff(alt, num(B.B1).values.astype(float)).sum()))
    X.to_csv(WORK / "chk_B.csv"); pd.DataFrame(ax).to_csv(WORK / "chk_Bsd.csv", index=False)
    main = M[M["組_合わせ"] == "主"]
    H = H[H.id.isin(main.id)].reset_index(drop=True)
    key = ["id", "時点の種類"]
    C = C.set_index(key); assert C.index.is_unique and set(C.index) == set(map(tuple, H[key].values)), (len(C), len(H))
    rows = []; bad_time = 0; ax = []
    for r in H.to_dict("records"):
        s = M.loc[r["id"]]; th = C.loc[(r["id"], r["時点の種類"])]
        have = isinstance(r["時点_utc"], str)
        bad_time += (str(th["時点_utc"]) != str(r["時点_utc"]))
        if have: o, aux = after(t, c, MIN(s["入る時刻_utc"]), MIN(r["時点_utc"]), 1 if s["向き"] == "買い" else -1)
        else: o, aux = dict.fromkeys(CCOL, np.nan), {}
        rows.append(dict(id=r["id"], 時点の種類=r["時点の種類"], **o)); ax.append(dict(id=r["id"], 時点の種類=r["時点の種類"], **aux))
    Y = pd.DataFrame(rows).set_index(key); C = C.loc[Y.index]
    print("C 行", len(Y), "時点の違い", int(bad_time))
    for k in CCOL:
        theirs = num(C[k]).values.astype(float); d = diff(Y[k].values.astype(float), theirs)
        print(k, "違い", int(d.sum()), "分からない(時点ありのうち) 自分/表", int((Y[k].isna() & C["時点_utc"].notna()).sum()), int((np.isnan(theirs) & C["時点_utc"].notna().values).sum()))
        for i in np.flatnonzero(d)[:3]: print("   ", Y.index[i], C["時点_utc"].iloc[i], "自分", Y[k].iloc[i], "表", C[k].iloc[i])
    Y.to_csv(WORK / "chk_C.csv"); pd.DataFrame(ax).to_csv(WORK / "chk_Csd.csv", index=False)


def other():
    """作った係の関数(照らしが終わった後に呼ぶだけ)。"""
    import step_hb_ways3 as W
    return W


def same(a, b):
    try: return abs(float(a) - float(b)) <= 1e-4 + 1e-9
    except (TypeError, ValueError): return a == b


def sample(n, seed):
    M, B, C, H = tables(); rs = np.random.RandomState(seed)
    E = M.iloc[rs.choice(len(M), n, replace=False)].to_dict("records")
    P = H[H.id.isin(M.id[M["組_合わせ"] == "主"]) & H["時点_utc"].notna()]
    return M, E, P.iloc[rs.choice(len(P), n, replace=False)].to_dict("records")


def future():
    W = other(); t, c = load(); days = daylist(t); M, E, P = sample(50, 7); full = W.Book(t, c)
    sg_ = lambda r: 1 if r["向き"] == "買い" else -1
    def shifted(T): return np.where(t >= T, c + 10, c)
    n = dict.fromkeys(["表の係の版", "自分の版", "自分の1本先読み版", "表の係の版_直前の1本も壊す"], 0)
    for r in E:
        T, sg, px = MIN(r["入る時刻_utc"]), sg_(r), float(r["入る値段"]); x = shifted(T)
        a = W.entry(full, T, sg, px); n["表の係の版"] += any(a[k] != v for k, v in W.entry(W.Book(t, x), T, sg, px).items())
        n["表の係の版_直前の1本も壊す"] += any(a[k] != v for k, v in W.entry(W.Book(t, shifted(T - 1)), T, sg, px).items())
        for key, lk in (("自分の版", False), ("自分の1本先読み版", True)):
            u = np.array([at_entry(t, z, days, T, sg, px, leak=lk)[0][k] for z in (c, x) for k in BCOL], float).reshape(2, -1)
            n[key] += not np.array_equal(u[0], u[1], equal_nan=True)
    print("入る時 50 場面、答えが変わった場面数", n)
    n = dict.fromkeys(n, 0)
    for p in P:
        r = M.loc[p["id"]]; T, tau, sg = MIN(r["入る時刻_utc"]), MIN(p["時点_utc"]), sg_(r); x = shifted(tau)
        a = W.after(full, T, tau, sg); n["表の係の版"] += any(a[k] != v for k, v in W.after(W.Book(t, x), T, tau, sg).items())
        n["表の係の版_直前の1本も壊す"] += any(a[k] != v for k, v in W.after(W.Book(t, shifted(tau - 1)), T, tau, sg).items())
        for key, lk in (("自分の版", False), ("自分の1本先読み版", True)):
            u = np.array([after(t, z, T, tau, sg, leak=lk)[0][k] for z in (c, x) for k in CCOL], float).reshape(2, -1)
            n[key] += not np.array_equal(u[0], u[1], equal_nan=True)
    print("時点 50 件、答えが変わった件数", n)


def mirror():
    W = other(); t, c = load(); days = daylist(t); M, E, P = sample(30, 11); m = 300 - c; a = W.Book(t, c); b = W.Book(t, m)
    bad = {k: [0, 0] for k in BCOL + CCOL}
    for r in E:
        T, sg, px = MIN(r["入る時刻_utc"]), 1 if r["向き"] == "買い" else -1, float(r["入る値段"])
        u, v = W.entry(a, T, sg, px), W.entry(b, T, -sg, 300 - px)
        x, y = at_entry(t, c, days, T, sg, px)[0], at_entry(t, m, days, T, -sg, 300 - px)[0]
        for k in BCOL:
            bad[k][0] += not same(u[k], v[k]); bad[k][1] += not np.isclose(x[k], y[k], rtol=0, atol=1e-6, equal_nan=True)
    for p in P:
        r = M.loc[p["id"]]; T, tau, sg = MIN(r["入る時刻_utc"]), MIN(p["時点_utc"]), 1 if r["向き"] == "買い" else -1
        u, v = W.after(a, T, tau, sg), W.after(b, T, tau, -sg)
        x, y = after(t, c, T, tau, sg)[0], after(t, m, T, tau, -sg)[0]
        for k in CCOL:
            bad[k][0] += not same(u[k], v[k]); bad[k][1] += not np.isclose(x[k], y[k], rtol=0, atol=1e-6, equal_nan=True)
    print("裏返し 30 場面(B)・30 件(C)の違い [表の係の版, 自分の版]", bad)


def tails():
    M, B, C, H = tables()
    def show(name, df, col, den):
        v = num(df[col]); d = df[v.notna()].assign(v=v.dropna()).sort_values("v", kind="stable")
        k = int(np.ceil(len(d) * 0.005))
        s = f"{name} n={len(d)} 端{k}行ずつ"
        if den:
            z = num(d[den]); s += f" | {den} 全体の最小/まん中 {z.min():.3f}/{z.median():.3f} 端の行の最小 下{z.iloc[:k].min():.3f} 上{z.iloc[-k:].min():.3f}"
        print(s)
        for lab, part in (("下", d.head(5)), ("上", d.tail(5))):
            print("  ", lab, " ".join(f"{r['id']}:{r['v']:.3f}" + (f"/{float(r[den]):.2f}" if den else "") for r in part.to_dict("records")))
    for col, den in (("B1", "B1_今の幅pips"), ("B2", "B2_6本前の幅pips"), ("B3", "B3_σpips"), ("B4", None), ("B5", "B5_σpips"), ("B6", "B6_σpips")):
        show(col, B.reset_index(drop=True), col, den)
    for p in ("P1", "P2"):
        g = C[C["時点の種類"] == p]
        for col, den in (("C1", "C1_σpips"), ("C2", "C2_σpips"), ("C3", "C3_入る時の幅pips")):
            show(p + " " + col, g, col, den)


if __name__ == "__main__":
    {"compare": compare, "future": future, "mirror": mirror, "tails": tails}[sys.argv[1]]()
