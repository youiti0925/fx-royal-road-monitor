"""実験。観測専用 / READY通知不可 / 売買未使用。手順KC(PREREG_ROYAL1.md 追記 41 の 41C):波形をそのまま読む。数字は全部 AI の仮。
波形:時刻 t までに閉じた足の終値(Bid)4 本。1 分足 120・5 分足 96・15 分足 96・1 時間足 72。値 = (終値 − t までに閉じた最後の 1 分足の終値) ÷ (5 分足 ATR20 × √(足の分÷5))、±20 で切る。
  ATR20 = 直近 20 本の真の値幅の平均。足が足りない・窓が 4 日を超える穴をまたぐ・直前の 1 分足が 3 分より古い時刻は除く。履歴は 2022-01-01 から、使う時刻は 2022-02-11 から。
型:長さ 9(−1 が 6 個・+2 が 3 個、84 通り)× 間隔 1・2・4・8 × 4 本 × 境目 2 個 = 2,688。強さ d = (型の値 > b の割合) − (型の値 < −b の割合)。
  b は前の年の波形(上下の両方)の型の値の分位(0.5〜0.95 の乱数)。種 20270141。上下を裏返すと d の符号が反対になるので、定数項なしの足し算の式は
  「裏返した道のりも学びに入れる」のと同じで、P(上|−x) = 1 − P(上|x) がぴったり成り立つ。
的:t 以後の最初の 1 分足の始値(3 分以内)から、15 分足 ATR20 の 1 つ分、上と下のどちらへ先に着くか(Bid の高値・安値)。同じ足で両方・着く前に 60 分超の途切れ(週末も)は除く。
学ぶ:前の年の 15 分おきの時刻。時間順に 5 つに分け、試す組の前後 5 日は学ばない。L2 の強さ C は分けた試しの log loss が一番小さい物。
C1:主の場面の入る時刻の、入る向きの見込み(前の年はその時期を学んでいない組の式、後の年は前の年全部の式)。境目 = 前の年の主の場面の上から 3 分の 1。
C2:境目 = 前の年の分けた試しの max(p, 1−p) の上位 1%。後の年の 15 分おきで超えたら次の 1 分の始値で入る(買い Ask・売り Bid)。損切り 1 つ分・利確 2 つ分(15 分足 ATR20)。
  持っている間は入らない。週末はまたいで持つ。窓で損切りを越えたら始値、同じ足で両方なら損切り(royal_engine と同じ)。期間の終わりまで着かない回は数えない。
使い方
  python3 -B step_kc_wave.py --学ぶ          前の年だけ読む(1 回)-> tables/step_kc_model.npz・step_kc_fixed.json・step_kc_oof.csv.gz・step_kc_main_prev.csv
  python3 -B step_kc_wave.py --答え合わせ    1 回だけ。門(step_ja_learn.gates)を通る。oudo1/ の包みから呼ぶ:step_kc_wave.main(["--答え合わせ"])"""
import hashlib
import itertools
import json
import os
import sys
import warnings
from pathlib import Path
sys.dont_write_bytecode = True
os.environ.setdefault("OMP_NUM_THREADS", "2"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/kc")
MINS = lambda s: int(np.datetime64(str(s)[:16], "m").astype(np.int64))
HIST, START, SPLIT, END = (MINS(x + "T00:00") for x in ("2022-01-01", "2022-02-11", "2023-02-01", "2024-02-01"))
DAY, HOLE, GAP, STALE = 1440, 4 * 1440, 60, 3
PX = ["BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow"]
SERIES = ((1, 120), (5, 96), (15, 96), (60, 72))
SEED = 20270141
CFG = dict(step=15, dil=(1, 2, 4, 8), nbias=2, Cs=(1e-6, 3e-6, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3), purge=5 * DAY, folds=5, top=0.01, flips=4000)
KERN = np.full((84, 9), -1.0, np.float32)
for _i, _c in enumerate(itertools.combinations(range(9), 3)): KERN[_i, list(_c)] = 2.0
OUT = {k: TAB / v for k, v in (("model", "step_kc_model.npz"), ("fixed", "step_kc_fixed.json"), ("oof", "step_kc_oof.csv.gz"), ("main", "step_kc_main_prev.csv"),
                               ("ans", "step_kc_answer.json"), ("c1", "step_kc_c1_picks.csv"), ("c2", "step_kc_c2_trades.csv"))}
INPUTS = [Path(__file__).resolve()]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stop_if(bad, why):
    if bad: raise SystemExit("止まる: " + why)


def read_m1(end):
    """end より前の 1 分足だけ。後の行は読んですぐ捨てる。-> {"t": 分, 各値段}"""
    f = WORK / f"m1_{end}.npz"
    if not f.exists():
        parts, cut = [], pd.Timestamp(np.datetime64(end, "m"))
        for y in (2022, 2023, 2024):
            if pd.Timestamp(year=y, month=1, day=1) >= cut: break
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime"] + PX, chunksize=20000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < cut).values
                x = ch.loc[keep, PX].copy(); x["t"] = t[keep].values; parts.append(x)
                if not keep.all(): break
        x = pd.concat(parts).sort_values("t").drop_duplicates("t")
        m = x.t.values.astype("datetime64[m]").astype(np.int64); use = (m >= HIST) & (m < end)
        WORK.mkdir(parents=True, exist_ok=True); np.savez(f, t=m[use], **{k: x[k].values[use] for k in PX})
    return dict(np.load(f))


class Book:
    def __init__(self, m1):
        self.m1, self.t, self.bars = m1, m1["t"], {}
        for m in (1, 5, 15, 60):
            g = self.t // m; first = np.flatnonzero(np.r_[True, g[1:] != g[:-1]]); last = np.r_[first[1:] - 1, len(g) - 1]
            h, l, c = np.maximum.reduceat(m1["BidHigh"], first), np.minimum.reduceat(m1["BidLow"], first), m1["BidClose"][last]
            s = g[first] * m; pc = np.r_[c[0], c[:-1]]
            tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
            atr = pd.Series(tr).rolling(20).mean().to_numpy()
            hole = np.r_[0, np.cumsum(np.diff(s) > HOLE)]            # i 番の足までの穴の数
            self.bars[m] = (s, c, atr, hole)

    def waves(self, T):
        """T = 時刻(分)の列。-> (使える印, [4 本の波形], 5 分 ATR, 15 分 ATR)。使えない行の値は 0。"""
        T = np.asarray(T, np.int64)
        j = np.searchsorted(self.t, T - 1, "right") - 1
        ok = (j >= 0) & (T - 1 - self.t[np.maximum(j, 0)] <= STALE)
        c0 = self.bars[1][1][np.maximum(j, 0)]
        ks = {}
        for m in (1, 5, 15, 60): ks[m] = np.searchsorted(self.bars[m][0], T - m, "right") - 1
        for m, n in SERIES:
            s, c, atr, hole = self.bars[m]; k = ks[m]; first = k - n + 1
            ok &= first >= 0
            kk, ff = np.maximum(k, 0), np.maximum(first, 0)
            ok &= (hole[kk] == hole[ff]) & (T - s[kk] <= HOLE)
        a5 = self.bars[5][2][np.maximum(ks[5], 0)]; a15 = self.bars[15][2][np.maximum(ks[15], 0)]
        ok &= (ks[15] >= 20) & (ks[5] >= 20) & (a5 > 1e-9) & (a15 > 1e-9)
        a5 = np.where(a5 > 1e-9, a5, 1.0)
        W = []
        for m, n in SERIES:
            c = self.bars[m][1]; idx = np.maximum(ks[m][:, None] + np.arange(1 - n, 1), 0)
            x = np.clip((c[idx] - c0[:, None]) / (a5 * np.sqrt(m / 5))[:, None], -20, 20)
            W.append(np.where(ok[:, None], x, 0).astype(np.float32))
        return ok, W, a5, a15


def conv(x, d):
    """x = (行, 長さ)。-> (行, 位置, 84)"""
    n = x.shape[1] - 8 * d
    V = np.stack([x[:, i * d:i * d + n] for i in range(9)], axis=2)
    return V @ KERN.T


def make_bias(W, cfg):
    rng = np.random.default_rng(SEED); pick = rng.choice(len(W[0]), min(300, len(W[0])), replace=False); B = []
    for x in W:
        for d in cfg["dil"]:
            C = np.abs(conv(x[pick], d)).reshape(-1, 84)
            C = C[rng.choice(len(C), min(4000, len(C)), replace=False)]          # |値| の分位 = 上下両方を混ぜた分布の分位
            u = rng.uniform(0.0, 0.9, (cfg["nbias"], 84))                        # 元の分位 0.5〜0.95 は |値| の 0〜0.9
            S = np.sort(C, axis=0)
            B.append(np.take_along_axis(S, (u * (len(S) - 1)).astype(int), axis=0).astype(np.float32))
    return np.stack(B)                                                          # (4 本 × 間隔, 境目, 84)


def features(W, B, cfg, chunk=1000):
    N = len(W[0]); out = np.empty((N, B.shape[0] * B.shape[1] * 84), np.float32)
    for a in range(0, N, chunk):
        parts, q = [], 0
        for x in W:
            for d in cfg["dil"]:
                C = conv(x[a:a + chunk], d)
                for b in B[q]: parts.append((C > b).mean(1, dtype=np.float32) - (C < -b).mean(1, dtype=np.float32))
                q += 1
        out[a:a + chunk] = np.hstack(parts)
    return out


def labels(book, T, width, limit):
    """-> (y: 1 上が先 / 0 下が先 / nan 除く, 着いた時刻)。limit 以後の足は無い物とする。"""
    t, o, h, l = book.t, book.m1["BidOpen"], book.m1["BidHigh"], book.m1["BidLow"]
    brk = np.flatnonzero(np.diff(t) > GAP) + 1; n = int(np.searchsorted(t, limit))
    y = np.full(len(T), np.nan); at = np.zeros(len(T), np.int64)
    for i, (T0, A) in enumerate(zip(T, width)):
        e = int(np.searchsorted(t, T0))
        if e >= n or t[e] - T0 > STALE or not A > 0: continue
        q = np.searchsorted(brk, e, "right"); seg = min(int(brk[q]) if q < len(brk) else len(t), n)
        up, dn, a, step = o[e] + A, o[e] - A, e, 240
        while a < seg:
            z = min(a + step, seg); u = h[a:z] >= up - 1e-9; v = l[a:z] <= dn + 1e-9; w = np.flatnonzero(u | v)
            if len(w):
                k = int(w[0])
                if u[k] != v[k]: y[i], at[i] = float(u[k]), t[a + k]
                break
            a, step = z, step * 4
    return y, at


def fit(D, y, C):
    sd = np.sqrt((D.astype(np.float64) ** 2).mean(0))          # 上下の両方を入れると平均は 0
    sd = np.where(sd > 1e-6, sd, np.inf).astype(np.float32)
    m = LogisticRegression(C=C, fit_intercept=False, max_iter=300, tol=1e-5).fit(D / sd, y)
    return (m.coef_[0] / sd).astype(np.float64)


def proba(D, w):
    return 1 / (1 + np.exp(-(D @ w.astype(np.float32)).astype(np.float64)))


def logloss(y, p):
    p = np.clip(p, 1e-9, 1 - 1e-9); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def grid(book, a, b, cfg):
    T = np.arange((a + cfg["step"] - 1) // cfg["step"] * cfg["step"], b, cfg["step"])
    j = np.searchsorted(book.t, T - 1, "right") - 1
    return T[(j >= 0) & (T - 1 - book.t[np.maximum(j, 0)] <= STALE)]


def learn(book, main_T, main_sg, cfg, say=lambda *a: None):
    """前の年だけ。main_T・main_sg = 前の年の主の場面の時刻と向き(勝ち負けは受け取らない)。"""
    T = grid(book, START, SPLIT, cfg); ok, W, _a5, a15 = book.waves(T)
    T, a15, W = T[ok], a15[ok], [x[ok] for x in W]
    B = make_bias(W, cfg); D = features(W, B, cfg); del W
    y, at = labels(book, T, a15, SPLIT)
    lab = np.flatnonzero(~np.isnan(y))                       # 着いた時刻は SPLIT より前だけ
    folds = np.array_split(lab, cfg["folds"]); starts = np.array([T[f[0]] for f in folds])
    say("時刻", len(T), "的のある時刻", len(lab), "型", D.shape[1])
    trains = [lab[(T[lab] < T[f[0]] - cfg["purge"]) | (T[lab] > T[f[-1]] + cfg["purge"])] for f in folds]
    table, best = [], None
    for C in cfg["Cs"]:
        ws, p = [], np.full(len(T), np.nan)
        which = np.clip(np.searchsorted(starts, T, "right") - 1, 0, len(folds) - 1)
        for k, tr in enumerate(trains):
            ws.append(fit(D[tr], y[tr], C)); m = which == k; p[m] = proba(D[m], ws[k])
        ll = logloss(y[lab], p[lab]); table.append((C, ll)); say("C", C, "log loss", round(ll, 6))
        if best is None or ll < best[0]: best = (ll, C, ws, p, which)
    ll, C, ws, p, which = best
    final = fit(D[lab], y[lab], C)
    okm, Wm, _, _ = book.waves(main_T); Dm = features(Wm, B, cfg) if len(main_T) else np.zeros((0, D.shape[1]), np.float32)
    mk = np.clip(np.searchsorted(starts, main_T, "right") - 1, 0, len(folds) - 1); pm = np.full(len(main_T), np.nan)
    for k in range(len(folds)):
        m = (mk == k) & okm
        if m.any(): pm[m] = proba(Dm[m], ws[k])
    side = np.where(main_sg > 0, pm, 1 - pm)
    thr1 = float(np.quantile(side[okm], 2 / 3))
    thr2 = float(np.quantile(np.maximum(p, 1 - p), 1 - cfg["top"]))
    info = dict(時刻=len(T), 的のある時刻=len(lab), C=C, 分けた試しのlogloss=ll, 五分のlogloss=float(np.log(2)), 差=float(np.log(2) - ll),
                強さごと=[dict(C=c, logloss=v) for c, v in table], C1の境目=thr1, C2の境目=thr2, 主の場面=len(main_T), 主で波形が無い=int((~okm).sum()))
    oof = pd.DataFrame({"t_分": T, "p_上": p.round(6), "先に上": y})
    return info, B, final, oof, pm, side


def c2_trades(book, T, p, width, thr):
    """後の年。-> 1 回 1 行。持っている間は入らない。"""
    t = book.t; m1 = book.m1; free = -1; rows = []; left = 0
    for i in np.flatnonzero(np.maximum(p, 1 - p) >= thr - 1e-12):
        T0 = T[i]
        if T0 < free: continue
        e = int(np.searchsorted(t, T0))
        if e >= len(t) or t[e] - T0 > STALE: continue
        s = 1 if p[i] > 0.5 else -1; A = float(width[i])
        E = m1["AskOpen"][e] if s > 0 else m1["BidOpen"][e]
        o, bad, good = (m1[k] for k in (("BidOpen", "BidLow", "BidHigh") if s > 0 else ("AskOpen", "AskHigh", "AskLow")))
        stop, tp = E - s * A, E + s * 2 * A; a, step, hit = e, 1440, None
        while a < len(t):
            z = min(a + step, len(t)); w = np.flatnonzero((s * (bad[a:z] - stop) <= 1e-9) | (s * (good[a:z] - tp) >= -1e-9))
            if len(w): hit = a + int(w[0]); break
            a, step = z, step * 4
        if hit is None: left += 1; break                        # 終わりまで持つので、その後は入らない
        if s * (bad[hit] - stop) <= 1e-9: x = min(stop, o[hit]) if s > 0 else max(stop, o[hit])
        else: x = tp
        rows.append(dict(t_分=int(T0), 向き=s, 入る値段=E, 出た値段=x, 出た分=int(t[hit]), R=float(s * (x - E) / A), 幅=A)); free = int(t[hit]) + 1
    return pd.DataFrame(rows, columns=["t_分", "向き", "入る値段", "出た値段", "出た分", "R", "幅"]), left


def weeks(T):
    return pd.to_datetime(np.asarray(T).astype("datetime64[m]")).strftime("%G-%V").to_numpy()


def judge_c1(T, side, R, thr, perms=10000):
    """38A と同じ:週のかたまりの順を並べ替えて、選んだ側 − ほかの側の片側の割合。"""
    sys.path.insert(0, str(CODE)); import step_fq_hint_join as f
    k = ~np.isnan(side) & ~np.isnan(R); T, side, R = T[k], side[k], R[k]; o = np.argsort(T, kind="stable"); T, side, R = T[o], side[o], R[o]
    sel = side >= thr - 1e-12; n = int(sel.sum()); out = dict(回=len(R), 選んだ回=n, 選ばなかった回=len(R) - n)
    if not 0 < n < len(R): return out | dict(片側の割合=None)
    diff = R[sel].mean() - R[~sel].mean(); P = f.perm_index(weeks(T), "日の並び", perms, 20270138)
    S = R[P] @ sel.astype(float); null = S / n - (R.sum() - S) / (len(R) - n)
    return out | dict(選んだ平均=float(R[sel].mean()), ほかの平均=float(R[~sel].mean()), 差=float(diff), 片側の割合=float((1 + (null >= diff - 1e-12).sum()) / (1 + perms)))


def judge_c2(T, R, flips):
    """週ごとの合計の符号を裏返して、平均 > 0 の片側の割合。"""
    if not len(R): return dict(回=0, 片側の割合=None)
    _, ix = np.unique(weeks(T), return_inverse=True); S = np.bincount(ix, weights=R)
    F = np.random.default_rng(SEED).integers(0, 2, (flips, len(S))) * 2.0 - 1
    return dict(回=len(R), 週=len(S), 平均=float(np.mean(R)), 片側の割合=float((1 + (F @ S >= S.sum() - 1e-9).sum()) / (1 + flips)))


# ---------------- 本物 ----------------
def main_scenes(later):
    """主の場面の id・向き・入る時刻だけ(勝ち負けの列は読まない)。later で年を選ぶ。"""
    X = pd.read_csv(TAB / "ROYAL1_TRADES.csv.gz", usecols=["id", "向き", "入る時刻", "組"], dtype=str, comment="#")
    X = X[X["組"] == "主"]; T = np.array([MINS(s) for s in X["入る時刻"]]); m = (T >= SPLIT) & (T < END) if later else (T >= START) & (T < SPLIT)
    o = np.argsort(T[m], kind="stable")
    return X.id.to_numpy()[m][o], np.where(X["向き"].to_numpy()[m][o] == "買い", 1, -1), T[m][o]


def do_learn():
    stop_if(OUT["fixed"].exists() or OUT["ans"].exists(), "もう固定してある(1 回だけ)")
    book = Book(read_m1(SPLIT)); ids, sg, T = main_scenes(False)
    info, B, w, oof, pm, side = learn(book, T, sg, CFG, lambda *a: print(*a, flush=True))
    np.savez_compressed(OUT["model"], w=w, B=B)
    oof.to_csv(OUT["oof"], index=False, compression="gzip")
    pd.DataFrame({"id": ids, "t_分": T, "向き": sg, "p_上": pm.round(6), "入る向きの見込み": side.round(6)}).to_csv(OUT["main"], index=False)
    info["指紋"] = {p.name: sha(p) for p in INPUTS + [OUT["model"], OUT["oof"], OUT["main"]]}
    OUT["fixed"].write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=1)); print("固定の指紋", sha(OUT["fixed"]))


def do_answer():
    stop_if(OUT["ans"].exists(), "答え合わせはもうやってある(1 回だけ)")
    stop_if(not OUT["fixed"].exists(), "先に --学ぶ")
    info = json.loads(OUT["fixed"].read_text(encoding="utf-8"))
    now = {p.name: sha(p) for p in INPUTS + [OUT["model"], OUT["oof"], OUT["main"]]}
    bad = [k for k, v in info["指紋"].items() if now.get(k) != v]
    stop_if(bool(bad), f"固定した後に中身が替わった {bad}")
    sys.path.insert(0, str(CODE)); import step_ja_learn as L
    L.gates()
    z = np.load(OUT["model"]); w, B = z["w"], z["B"]
    with open(OUT["ans"], "x", encoding="utf-8") as h:        # 先に場所を取る。途中で落ちても 2 回目は開けない
        book = Book(read_m1(END)); ids, sg, T = main_scenes(True)
        X = pd.read_csv(TAB / "ROYAL1_TRADES.csv.gz", usecols=["id", "入る値段", "出た値段", "損切り"], comment="#").set_index("id").loc[ids]
        E, x, st = (pd.to_numeric(X[k], errors="coerce").to_numpy(float) for k in ("入る値段", "出た値段", "損切り"))
        R = sg * (x - E) / np.abs(E - st)
        ok, W, _, _ = book.waves(T); pm = np.where(ok, proba(features(W, B, CFG), w), np.nan); side = np.where(sg > 0, pm, 1 - pm)
        r1 = judge_c1(T, side, R, info["C1の境目"]) | dict(波形が無い=int((~ok).sum()))
        G = grid(book, SPLIT, END, CFG); ok, W, _, a15 = book.waves(G); G, a15, W = G[ok], a15[ok], [v[ok] for v in W]
        q = proba(features(W, B, CFG), w)
        tr, left = c2_trades(book, G, q, a15, info["C2の境目"])
        r2 = judge_c2(tr["t_分"].to_numpy(), tr.R.to_numpy(float), CFG["flips"]) | dict(着かないまま終わった=left, 買い=int((tr["向き"] > 0).sum()))
        res = dict(C1=r1, C2=r2, 固定の指紋=sha(OUT["fixed"]))
        h.write(json.dumps(res, ensure_ascii=False, indent=1))
    pd.DataFrame({"id": ids, "入る向きの見込み": side.round(6), "選んだ": np.where(side >= info["C1の境目"] - 1e-12, "○", "×")}).to_csv(OUT["c1"], index=False)
    tr.to_csv(OUT["c2"], index=False)
    print("答え合わせは", OUT["ans"], "に書いた(絵を開いてから読む)")


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if a == ["--学ぶ"]: do_learn()
    elif a == ["--答え合わせ"]: do_answer()
    else: raise SystemExit("--学ぶ か --答え合わせ")


if __name__ == "__main__":
    main()
