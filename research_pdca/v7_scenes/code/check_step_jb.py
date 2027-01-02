"""実験。観測専用 / 売買未使用。step_jb_states・step_jb_exit の確かめ。本物の勝ち負け・降りた後の損益は出さない(違いの数だけ)。
python3 -B check_step_jb.py hand | random 始め 終わり | total | cut 作り物|本物 | mirror | other"""
import importlib.util
import json
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("jb_exit", CODE / "step_jb_exit.py"); X = importlib.util.module_from_spec(sp); sys.modules["jb_exit"] = X; sp.loader.exec_module(X)
S, B = X.S, X.B
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/jb")
T0 = pd.Timestamp("2001-03-05 10:00")
N = len(X.FEATS)


def flat_model(b0=0.0, **coef):
    return dict(mean=[0.0] * N, sd=[1.0] * N, b=[coef.get(f, 0.0) for f in X.FEATS], b0=b0)


# ---------------- 手の答え ----------------
def make(bars, sp=0.0):
    """bars = 5 分足 [(o, h, l, c)]。1 分足は o, h, l, c, c の順に 5 本。前に 100.000 の平らな 30 本。"""
    rows = []
    for j, (o, h, l, c) in enumerate([(100, 100, 100, 100)] * 30 + bars):
        for m, (a, b_, d, e) in enumerate([(o, o, o, o), (o, h, o, h), (h, h, l, l), (l, max(l, c), l, c), (c, c, c, c)]):
            t = T0 + pd.Timedelta(minutes=5 * (j - 30) + m)
            rows.append(dict(t=t, BidOpen=a, BidHigh=b_, BidLow=d, BidClose=e, AskOpen=a + sp, AskHigh=b_ + sp, AskLow=d + sp, AskClose=e + sp))
    return B.足(pd.DataFrame(rows).round({c: 6 for c in rows[0] if c != "t"}))


def path(*closes, o0=100.0, extra=None):
    """終値の並びから足を作る(始値 = 前の終値、高値・安値 = 始値と終値の大きい方・小さい方)。extra = {番号: dict(h=, l=)}。"""
    out, o = [], o0
    for i, c in enumerate(closes):
        e = (extra or {}).get(i, {})
        out.append((o, e.get("h", max(o, c)), e.get("l", min(o, c)), c)); o = c
    return out


def hand():
    at = lambda j: str(T0 + pd.Timedelta(minutes=5 * j))[:16]
    buy = lambda: B.場面(1, T0, 100.0, 99.90, 100.30, id="H")
    sell = lambda: B.場面(-1, T0, 100.0, 100.10, 99.70, id="H")
    hold, half = flat_model(-20.0 + 40), flat_model(0.0)     # p≒1(降りない) と p=0.5(pl>1.0 で降りる)
    re_bars = path(100.05, 100.12, 100.11, 100.10, 100.09, 100.10, 100.11, 100.14, 100.14, 100.32,
                   extra={2: dict(l=100.10), 3: dict(l=100.09), 4: dict(l=100.08), 5: dict(l=100.09), 6: dict(l=100.10)})
    low2 = path(100.05, 100.12, 100.11, 100.10, 100.09, 100.10, 100.11, 100.14, 100.14, 100.32,
                extra={2: dict(l=100.06), 3: dict(l=100.04), 4: dict(l=100.02), 5: dict(l=100.04), 6: dict(l=100.06)})
    dead = path(100.05, 100.12, 100.11, 100.14, 100.14, 100.32, extra={2: dict(l=99.89)})
    # 名前, 足, 場面, 式, 形, 出る時刻(5 分足の番号。None=見ない), 値段, R, 理由
    E = [
        ("1 I325 2本内側", make(path(100.10, 100.10, 100.05, 100.05, 100.06, 100.06)), buy(), hold, "I325", at(4), 100.05, .5, "I325"),
        ("2 I325 外へ出ない→利確", make(path(100.0, 100.0, 100.0, 100.31, 100.31)), buy(), hold, "主", None, 100.30, 3.0, "利確"),
        ("3 I325 また外で数え直し", make(path(100.10, 100.02, 100.12, 100.03, 100.03, 100.03)), buy(), hold, "I325", at(5), 100.03, .3, "I325"),
        ("4 I328 半分→真ん中割れ", make(path(100.10, 100.04, 99.98, 99.98, 99.98)), buy(), hold, "I328", at(3), None, .1, "I328残り"),
        ("5 I328 同じ足で全部", make(path(100.10, 99.95, 99.95)), buy(), hold, "I328", at(2), 99.95, -.5, "I328残り"),
        ("6 JB 見込みで降りる", make(path(100.05, 100.12, 100.11, 100.11)), buy(), half, "JB", at(2), 100.12, 1.2, "見込み"),
        ("7 JB 持って利確", make(path(100.05, 100.09, 100.09, 100.31, 100.31)), buy(), half, "JB", None, 100.30, 3.0, "利確"),
        ("8 入り直して利確 1.2+16/7", make(re_bars), buy(), half, "JB再", None, 100.30, 1.2 + 16 / 7, "入り直し利確"),
        ("9 2倍に足りず入らない", make(low2), buy(), half, "JB再", at(2), 100.12, 1.2, "見込み"),
        ("10 元の損切りが先→打ち切り", make(dead), buy(), half, "JB再", at(2), 100.12, 1.2, "見込み"),
        ("11 売り・差 2pips", make(path(99.93, 99.86, 99.87, 99.87), sp=.02), sell(), half, "JB", at(2), 99.88, 1.2, "見込み"),
    ]
    bad = 0
    for name, 足, sc, model, form, t, px, R, why in E:
        r = X.run_one(足, sc, model)[form]
        got = (None if r["出た時刻"] is None else str(pd.Timestamp(r["出た時刻"]))[:16], r["値段"], r["R"], r["理由"])
        ok = (t is None or got[0] == t) and (px is None or abs(got[1] - px) < 1e-6) and got[2] is not None and abs(got[2] - R) < 1e-6 and got[3] == why
        bad += not ok
        print(name, "合う" if ok else f"違う {got} 入り直し={r.get('入り直し')}")
    print(f"手の答え {len(E)} 例、違い {bad}")


# ---------------- 作り物の場面 ----------------
def walk(seed, n, sp=.006):
    R = np.random.RandomState(seed); t = pd.date_range("2001-01-07 22:00", periods=int(n * 1.5) + 5000, freq="1min")
    t = t[(t + pd.Timedelta("2h")).dayofweek < 5][:n]
    c = 110 + np.cumsum(R.normal(0, .008, n)); o = np.r_[110, c[:-1]]
    h = np.maximum(o, c) + np.abs(R.normal(0, .005, n)); l = np.minimum(o, c) - np.abs(R.normal(0, .005, n))
    d = {"t": t}
    for k, v in (("Open", o), ("High", h), ("Low", l), ("Close", c)): d["Bid" + k] = np.round(v, 3); d["Ask" + k] = np.round(v + sp, 3)
    return B.足(pd.DataFrame(d))


def scenes_on(足, n, seed, lo=2000, hi=None):
    R = np.random.RandomState(seed); hi = 足.n - 4000 if hi is None else hi; out = []
    for i, k in enumerate(np.sort(R.choice(np.arange(lo, hi), n, replace=False))):
        s = int(R.choice([1, -1])); E = float(足.p["AskOpen" if s > 0 else "BidOpen"][k]); w = float(R.uniform(.07, .15))
        out.append(B.場面(s, 足.t[k], E, round(E - s * w, 3), round(E + s * w * float(R.uniform(2, 3)), 3), id=f"G{i:04d}"))
    return out


def random(a, b):
    WORK.mkdir(parents=True, exist_ok=True); t0 = time.time()
    for seed in range(int(a), int(b)):
        p = WORK / f"rand_{seed}.json"
        if p.exists(): continue
        if time.time() - t0 > 75: break
        足 = walk(seed, 150000); half = 足.n // 2
        pre = scenes_on(足, 220, seed + 1, 2000, half - 3000); post = scenes_on(足, 220, seed + 2, half, 足.n - 3000)
        cut = B.足(足.df.iloc[:half])
        m = X.learn(cut, pre, S.表(cut, pre))
        _, J = X.answer(足, post, m)
        p.write_text(json.dumps(J, ensure_ascii=False), encoding="utf-8")
    print("済", len(list(WORK.glob("rand_*.json"))))


def total():
    A = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(WORK.glob("rand_*.json"))]
    for k in ("JB", "JB再", "I325", "I328"):
        fail = sum(j[k]["答え"] != "合格" for j in A); half = sum(j[k]["差の平均"] > 0 and j[k]["p"] <= .05 for j in A)
        print(f"{k}: でたらめ {len(A)} 回で合格しない {fail}({100 * fail / len(A):.1f}%)。差>0 かつ 5% 以下(合計の条件なし) {half}")


# ---------------- 先を壊す ----------------
def broken(足, T, seed):
    """始まりが T 以後の 1 分足の値段をでたらめにする。"""
    d = 足.df.copy(); m = (d.t >= T).values; n = int(m.sum()); R = np.random.RandomState(seed)
    o = 足.df.BidOpen.values[m][0] + np.cumsum(R.normal(0, .08, n)); c = o + R.normal(0, .08, n)
    for k, v in (("Open", o), ("High", np.maximum(o, c) + .1), ("Low", np.minimum(o, c) - .1), ("Close", c)):
        d.loc[m, "Bid" + k] = np.round(v, 3); d.loc[m, "Ask" + k] = np.round(v + .01, 3)
    return B.足(d)


def seen(足, sc, model, T):
    """T までに分かる物: 行、降りる判断の時刻、T より前の約定、入り直しの合図と T より前の入り直し。"""
    log = {}; g = X.run_one(足, sc, model, log)
    rows = [r for r in S.行(足, sc) if np.datetime64(r["time_utc"].replace(" ", "T")) <= T]
    out = dict(行=rows, 判断={k: [str(x) for x in v if x <= T] for k, v in log.items()},
               約定={k: [(str(p["時刻"]), round(p["値段"], 6), p["理由"], p["割合"]) for p in r["部分"] if p["時刻"] < T] for k, r in g.items()})
    o = g["JB再"]["入り直し"]
    out["合図"] = None if not o or o["合図"] is None or o["合図"] > T else (str(o["合図"]), o["状態"] if o["時刻"] < T else None, o["損切り"] if o["時刻"] < T else None)
    return out


TEST_MODEL = flat_model(0.2, pl=-.3, best=-.4, band_pos=-.5, dip_dist=.3, against=-.6, since_high=-.2, push_chg=.2)


def cut(kind):
    rng = np.random.RandomState(11)
    if kind == "本物":
        all_ = B.主の場面(); df = S.load_df()
        pick = [all_[i] for i in rng.choice(len(all_), 60, replace=False)]
        def get(sc):
            t = pd.Timestamp(sc.入る時刻); return B.足(df[(df.t >= t - pd.Timedelta("6D")) & (df.t < t + pd.Timedelta("20D"))])
    else:
        base = walk(5, 60000); pick = scenes_on(base, 60, 6, hi=base.n - 6000); get = lambda sc: base
    bad = n = 0; had = dict(行=0, 判断=0, 合図=0)
    for sc in pick:
        足 = get(sc); k0 = 足.index(sc.入る時刻)
        g = X.run_one(足, sc, TEST_MODEL)
        end = g["JB再"]["出た時刻"] or g["主"]["出た時刻"]
        k1 = int(np.searchsorted(足.t, end)) if end is not None else k0 + 2000
        k = int(rng.randint(k0 + 1, max(k1, k0 + 3) + 30)); T = 足.t[k - k % 1]
        a = seen(足, sc, TEST_MODEL, T); b_ = seen(broken(足, pd.Timestamp(T), int(k)), sc, TEST_MODEL, T)
        n += 1; bad += a != b_
        had["行"] += bool(a["行"]); had["判断"] += any(a["判断"].values()); had["合図"] += a["合図"] is not None
    print(f"{kind}: 壊した回数 {n}、違い {bad}(行があった {had['行']}・降りる判断があった {had['判断']}・入り直しの合図があった {had['合図']})")


# ---------------- 上下を裏返す ----------------
def mirror():
    足 = walk(9, 80000, sp=0.0); S_ = scenes_on(足, 200, 10)
    bad = rows_bad = 0; had = dict(JB=0, 入り直し=0, I325=0, I328=0)
    for sc in S_:
        m足, msc, A = B.mirror(足, sc)
        a, b_ = X.run_one(足, sc, TEST_MODEL), X.run_one(m足, msc, TEST_MODEL)
        d = False
        for k in a:
            x, y = a[k], b_[k]
            d |= (x["理由"] != y["理由"]) or (str(x["出た時刻"]) != str(y["出た時刻"])) or not np.isclose(x["R"] or 0, y["R"] or 0, atol=1e-5)
            d |= x["値段"] is not None and (y["値段"] is None or abs(2 * A - y["値段"] - x["値段"]) > 1e-5)
        bad += bool(d)
        p, q = pd.DataFrame(S.行(足, sc)), pd.DataFrame(S.行(m足, msc))
        rows_bad += len(p) != len(q) or (len(p) > 0 and not np.allclose(p[list(X.FEATS)], q[list(X.FEATS)], atol=1e-5))
        had["JB"] += a["JB"]["理由"] == "見込み"; had["入り直し"] += (a["JB再"]["入り直し"] or {}).get("状態") == "入る"
        had["I325"] += a["I325"]["理由"] == "I325"; had["I328"] += any(p_["理由"].startswith("I328") for p_ in a["I328"]["部分"])
    print(f"裏返し 200 場面: 降り方の違い {bad}、行の違い {rows_bad}(通った回 {had})")


# ---------------- 別の書き方 ----------------
def other():
    """土台を使わず 1 分足から作り直して、本物の表の行と、I325・I328・仮の式の降りる時刻を比べる。違いの数だけ出す。"""
    df = S.load_df(); t = df.t.values.astype("datetime64[ns]")
    g = df.groupby(df.t.dt.floor("5min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    end = (g.index + pd.Timedelta("5min")).values.astype("datetime64[ns]")
    o, h, l, c = (g[k].values for k in "ohlc")
    mid = g.c.rolling(20).mean().values; sd = g.c.rolling(20).std(ddof=0).values
    col = {k: df[k].values for k in df.columns if k != "t"}
    tab = pd.read_csv(X.TAB / "step_jb_states.csv.gz", dtype={"id": str}); by = dict(tuple(tab.groupby("id", sort=False)))
    足 = B.足(df); bad_rows = bad_n = cells = 0; bad = dict(I325=0, I328=0, 式=0); worst = {}
    for sc in B.主の場面():
        s, E = sc.s, sc.入る値段; W = abs(E - sc.損切り); k0 = int(np.searchsorted(t, sc.入る時刻))
        xo, xh, xl, xc = (col[("Bid" if s > 0 else "Ask") + x] for x in ("Open", "High", "Low", "Close"))
        good, worse = (xh, xl) if s > 0 else (xl, xh)
        te = None; a = k0
        while a < len(t):
            z = min(a + 3000, len(t))
            w = np.flatnonzero((s * (worse[a:z] - sc.損切り) <= 1e-6) | (s * (good[a:z] - sc.利確) >= -1e-6))
            if len(w): te = t[a + w[0]]; break
            a = z
        j0 = int(np.searchsorted(end, sc.入る時刻, "right")); j1 = len(end) if te is None else int(np.searchsorted(end, te, "right"))
        H = s * (h if s > 0 else l); L = s * (l if s > 0 else h)
        rows = []; push = []; last = j0; inb = agb = None; top = s * E; since = 0
        for j in range(j0, j1):
            kk = int(np.searchsorted(t, end[j]))
            if H[j] > top + 1e-9: top, since = H[j], 0
            else: since += 1
            d = s * (c[j] - o[j])
            if d > 1e-9: inb = d
            elif d < -1e-9: agb = -d
            p = j - 2
            if p >= j0 and H[p] > max(H[p - 1], H[p - 2]) and H[p] >= max(H[p + 1], H[p + 2]):
                push.append(H[p] - min(L[last:p + 1])); last = p
            val = s * xc[kk - 1]
            pv = next((q for q in range(j - 2, 1, -1) if L[q] <= min(L[q - 2], L[q - 1], L[q + 1], L[q + 2])), None)
            ext = good[k0:kk]; adv = worse[k0:kk]
            rows.append(dict(time_utc=str(end[j])[:16].replace("T", " "), pl=(val - s * E) / W,
                             best=max(s * ext) / W - s * E / W, worst=min(s * adv) / W - s * E / W, since_high=since,
                             push=push[-1] / W if push else 0, push_chg=(push[-1] - push[-2]) / W if len(push) > 1 else 0,
                             push_none=int(not push), chg_none=int(len(push) < 2), dip_dist=0 if pv is None else (val - L[pv]) / W, dip_none=int(pv is None),
                             to_tp=(s * sc.利確 - val) / W, to_stop=(val - s * sc.損切り) / W,
                             against=0.5 if inb is None and agb is None else (agb or 0) / ((agb or 0) + (inb or 0)),
                             band_pos=0 if not sd[j] > 1e-6 else s * (c[j] - mid[j]) / (2 * sd[j]), band_width=4 * sd[j] / W))
        mine = pd.DataFrame(rows); have = by.get(sc.id)
        if have is None or not rows or len(have) != len(mine) or list(have.time_utc) != list(mine.time_utc):
            bad_n += not (have is None and not rows)
        else:
            diff = np.abs(have[list(X.FEATS)].values - mine[list(X.FEATS)].values) > 2e-4
            cells += int(diff.sum()); bad_rows += int(diff.any(1).sum())
            for f, v in zip(X.FEATS, diff.sum(0)):
                if v: worst[f] = worst.get(f, 0) + int(v)
        # 降りる判断の時刻
        first = {}
        out = False; inside = 0; half = False; got328 = []; done = False
        for j in range(j0, j1):
            dd = s * (c[j] - mid[j]); o2 = dd > 2 * sd[j] + 1e-9
            if "I325" not in first:
                if o2: out, inside = True, 0
                elif out:
                    inside += 1
                    if inside >= 2: first["I325"] = end[j]
        out = False
        for j in range(j0, j1):
            dd = s * (c[j] - mid[j])
            if dd > 2 * sd[j] + 1e-9: out = True; continue
            if not out: continue
            if dd < -1e-9: got328.append(end[j]); break
            if not half: half = True; got328.append(end[j])
        exp = dict(I325=[first["I325"]] if "I325" in first else [], I328=got328, 式=[])
        if have is not None:
            for r in have.to_dict("records"):
                p = X.prob(TEST_MODEL, r)
                if p * (r["pl"] + r["to_tp"]) - (1 - p) < r["pl"]: exp["式"] = [np.datetime64(r["time_utc"].replace(" ", "T"), "ns")]; break
        for name, form in (("I325", X.i325_form), ("I328", X.i328_form), ("式", lambda sc_, log: X.jb_form(TEST_MODEL, sc_, log))):
            log = []; B.走らせる(足, sc, form(sc, log))
            bad[name] += [str(x)[:16] for x in log] != [str(x)[:16] for x in exp[name]]
    print(f"別の書き方 1693 場面・表 {len(tab)} 行: 行の数や時刻が違う場面 {bad_n}、値が違う行 {bad_rows}(升 {cells} {worst})、降りる時刻が違う場面 {bad}")


if __name__ == "__main__":
    {"hand": hand, "random": random, "total": total, "cut": cut, "mirror": mirror, "other": other}[sys.argv[1]](*sys.argv[2:])
