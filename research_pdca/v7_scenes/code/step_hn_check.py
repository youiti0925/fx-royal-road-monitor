"""実験。観測専用 / 売買未使用。手順HN の別の書き方(pandas の時刻の並び)で主の9列(直し1の後)を200行計算し、違いの数を出す。勝ち負けは読まない。
python3 -B step_hn_check.py [秒]"""
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

TAB = Path(__file__).resolve().parents[1] / "tables"; WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/hn")
UNK = "分からない"
MAIN = ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9"]


def frames():
    F = {}
    for p in ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD"):
        z = np.load(WORK / f"{p}.npz")
        F[p] = pd.DataFrame({k: z[k] for k in "ohlca"}, index=pd.Index(z["t"], name="t"))
    for p, b in (("GBPJPY", "GBPUSD"), ("AUDJPY", "AUDUSD")):
        F[p] = (F[b].c * F["USDJPY"].c).dropna().to_frame("c")
    n = pd.Series(F["USDJPY"].index // 1440).value_counts()
    return F, sorted(n[n >= 600].index)


F, DAYS = frames()
NORM = {}


def normal(p, L, day):
    if (p, L, day) not in NORM:
        bd = [d for d in DAYS if d < day][-20:]
        if len(bd) < 20 or day - bd[0] > 45: NORM[p, L, day] = None
        else:
            c = F[p].c; vals = []
            for d in bd:
                now = c.loc[d * 1440:d * 1440 + 1439]
                ref = c.reindex(now.index - L, method="ffill", tolerance=3)
                vals.append(np.abs(now.values - ref.values))
            v = np.concatenate(vals); v = v[~np.isnan(v)]
            NORM[p, L, day] = float(np.median(v)) if len(v) >= 9600 else None
    return NORM[p, L, day]


def span(p, T, L):
    c = F[p].c.loc[T - 400 * 60:T - 1]
    if not len(c) or c.index[-1] < T - 4: return None
    tk = c.index[-1]; old = c.loc[:tk - L]
    if not len(old) or old.index[-1] < tk - L - 3: return None
    w = c.loc[old.index[-1]:tk]
    return w if len(w) - 1 >= 0.8 * L else None


def newext(c, t, sg):
    prev = c.loc[t - 60:t - 1]
    if len(prev) < 48: return None
    return sg * c.loc[t] > (sg * prev).max() + 1e-9


ROLL = {}


def roll(p, sg):
    """-> (前60分の足の数が足りる所だけの最大, 端を更新したか)。pandas の時間の窓で作る。"""
    if (p, sg) not in ROLL:
        c = sg * F[p].c
        x = pd.Series(c.values, index=pd.to_datetime(c.index.values.astype("datetime64[m]")))
        m = x.rolling("60min", closed="left", min_periods=48).max()
        m = pd.Series(m.values, index=c.index)
        ROLL[p, sg] = (m, c > m + 1e-9)
    return ROLL[p, sg]


def calc(r, start_t):
    T = int(np.datetime64(r["入る時刻_utc"][:16], "m").astype(np.int64)); sg = 1 if r["向き"] == "買い" else -1; day = T // 1440
    E, S, G = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
    out = {k: UNK for k in MAIN}
    u = F["USDJPY"].loc[T - 3000:T - 1]; fresh = len(u) and u.index[-1] >= T - 4
    # H1(直し1): ドルの分 = −(4組の対数の動きの和)/5、円の分 = ドル円の動き − ドルの分
    ws = [span(p, T, 15) for p in ("USDJPY", "EURUSD", "GBPUSD", "AUDUSD")]
    if all(w is not None for w in ws):
        lj, le, lg, la = [float(np.log(w.iloc[-1] / w.iloc[0])) for w in ws]
        usd = -(-lj + le + lg + la) / 5; yen = lj - usd
        a_, b_ = sg * usd > 1e-12, sg * yen > 1e-12
        out["H1"] = {(True, True): "両方", (True, False): "ドルだけ", (False, True): "円だけ", (False, False): "どちらも逆"}[a_, b_]
    # H2(直し1)
    end = int(np.datetime64(start_t["B"][:16], "m").astype(np.int64)) if r["形"] == "e2" else None
    lo, hi = (end - 5, end) if r["形"] == "e2" else (start_t["C"] - start_t["tf"], T)
    bar = F["USDJPY"].loc[lo:min(hi, T) - 1]
    if len(bar):
        tb = (bar.h if sg > 0 else -bar.l).idxmax(); w1 = min(tb + 15, T - 1); got = 0
        for p in ("EURJPY", "GBPJPY", "AUDJPY"):
            n_, flag = roll(p, sg)
            q = n_.loc[tb - 15:w1]
            if len(q) < 0.8 * (w1 - tb + 16) or q.isna().any(): got = None; break
            got += bool(flag.loc[q.index].any())
        if got is not None: out["H2"] = got
    # H3(直し1)
    sp = (F["USDJPY"].a - F["USDJPY"].c) * 100
    bd = [d_ for d_ in DAYS if d_ < day][-20:]
    now = sp.loc[T - 15:T - 1]
    if fresh and len(now) >= 12 and len(bd) == 20 and day - bd[0] <= 45:
        v = [sp.loc[d_ * 1440 + T % 1440 - 15:d_ * 1440 + T % 1440 - 1] for d_ in bd]
        v = [x.mean() for x in v if len(x) >= 12]
        if len(v) >= 15 and np.median(v) > 1e-9: out["H3"] = now.mean() / np.median(v)
    # H4(直し1)
    s_ = start_t["C"]
    if s_ <= T - 3 and fresh:
        before = u.loc[:s_ - 1]
        if len(before) and before.index[-1] >= s_ - 4:
            path = u.c.loc[before.index[-1]:]
            if not ((T - s_) - (len(path) - 1) > 10):
                best = sg * path.iloc[0]; last = s_; longest = 0
                for t, v in path.iloc[1:].items():
                    if sg * v > best + 1e-9:
                        best = sg * v; longest = max(longest, t + 1 - last); last = t + 1
                out["H4"] = max(longest, T - last) / (T - s_)
    # H5, H6
    w = span("USDJPY", T, 30)
    if w is not None:
        path = w.diff().abs().sum()
        if path > 1e-9: out["H5"] = sg * (w.iloc[-1] - w.iloc[0]) / path
        b = F["USDJPY"].loc[w.index[1]:w.index[-1]]; body = sg * (b.c - b.o)
        f_, r_ = body[body > 1e-9], body[body < -1e-9]
        if len(f_) and len(r_): out["H6"] = (f_.sum() / len(f_)) / (-r_.sum() / len(r_))
    # H7
    if fresh:
        x = F["USDJPY"].loc[T - 600:(T // 5) * 5 - 1]
        m5 = x.groupby(x.index // 5).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        if len(x) >= 70 and len(m5) >= 15:
            pc = m5.c.shift(); tr = np.maximum(m5.h, pc) - np.minimum(m5.l, pc); step = tr.iloc[-14:].mean() / 2
            if step > 0:
                c = F["USDJPY"].c.loc[T - 1440:T - 1].values; base = c[0]; k = 0; seq = []
                for v in c[1:]:
                    n = int(np.floor((v - base) / step - k + 1e-7))
                    if n >= 1: seq += [1] * n; k += n
                    else:
                        n = int(np.floor(k - (v - base) / step + 1e-7))
                        if n >= 1: seq += [-1] * n; k -= n
                if len(seq) >= 6: out["H7"] = sum(1 for v in seq[-6:] if v * sg > 0)
    # H8(直し1)
    c = F["USDJPY"].c.loc[:T - 1]
    if fresh and len(c) >= 1440:
        c = c.iloc[-1440:]
        if c.index[-1] - c.index[0] <= 5 * 1440:
            d_ = (sg * (c - E)).round(6); gain = round(sg * (G - E), 6); risk = round(sg * (E - S), 6)
            nt = int(d_.between(0, gain, inclusive="right").sum()); ns = int(d_.between(-risk, 0, inclusive="left").sum())
            if ns: out["H8"] = (nt / (sg * (G - E))) / (ns / (sg * (E - S)))
    # H9
    if fresh:
        a = u.loc[T - 15:]; b = u.loc[T - 240:]
        if len(a) >= 12 and len(b) >= 192 and (b.h - b.l).median() > 1e-9: out["H9"] = (a.h - a.l).median() / (b.h - b.l).median()
    return out


def main(budget):
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    M = rd("step_dw6_main.csv.gz"); X = rd("step_hn_ways.csv.gz").set_index("id")
    P = rd("step_co_points.csv.gz"); Q = P[P.src == "行"].set_index("id"); C, Bt = Q.C_t, Q.B_t
    tri = rd("step_bl_tri.csv.gz").set_index("id"); Bk, TFB = tri.c_break_t, tri.tf
    mins = lambda v: int(np.datetime64(v[:16], "m").astype(np.int64))
    pick = list(np.random.RandomState(3102).choice(M.id.values, 200, replace=False))
    p = WORK / "check.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M = M.set_index("id", drop=False); t0 = time.time()
    for i in pick:
        if i in done: continue
        if time.time() - t0 > budget: break
        r = M.loc[i].to_dict()
        if r["形"] == "e2": x = dict(C=mins(C[i]), B=Bt[i], tf=0)
        else: j = i.replace("_cf", ""); x = dict(C=mins(Bk[j]), B="", tf={"M5": 5, "M15": 15, "H1": 60}[TFB[j]])
        o = calc(r, x); bad = []
        for k in MAIN:
            a, b = o[k], X.at[i, k]
            if a == UNK or b == UNK: same = a == b
            elif k == "H1": same = a == b
            else: same = abs(float(a) - float(b)) <= 0.0011
            if not same: bad.append((k, str(a), b))
        done[i] = bad
    p.write_bytes(pickle.dumps(done))
    from collections import Counter
    print("別の書き方", len(done), "/ 200 行、違う行", sum(bool(v) for v in done.values()), dict(Counter(k for v in done.values() for k, *_ in v)))
    for i, v in list((i, v) for i, v in done.items() if v)[:8]: print(i, v)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 45)
