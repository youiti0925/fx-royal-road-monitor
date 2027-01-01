"""実験。観測専用 / READY通知不可 / 売買未使用。手順BE の行ごとの計算(その時刻までの足だけ)。勝ち負けは計算しない。
python -B step_be_rows.py DIR 期間(halfyear|2y_extra) 何本目 本数 [秒]   -> DIR/be_期間_kofn.pkl(途中で止まっても同じ命令で続き)
中身: checks.facts(K47〜K50 の材料)、型の抜け、K18 の2つの印、K40 の前の形と端の離れ、K41 の向き、K39 前のアプリの波との比べ。"""
import ctypes
import importlib.util
import os
import pickle
import subprocess
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


M = _load("v7items45", HERE / "code/items45.py")
S, read, np, pd, C, I = M.S, M.read, M.np, M.pd, M.C, M.I
OLD = _load("d07old_ro", RP / "v7_guard/code/d07_old.py")          # 前のアプリ(test_rr)は呼ぶだけ
_raw_read = read.read_data
_RC = {}


def _cached_read(d, T):
    k = str(np.datetime64(T, "ns"))
    if k not in _RC:
        _RC.clear(); _RC[k] = _raw_read(d, T)
    return _RC[k]


read.read_data = _cached_read
_OLD = {}
DTW_C = """#include <math.h>
#include <stdlib.h>
double dtw(const double *a,int n,const double *b,int m){double *p=malloc((m+1)*sizeof(double)),*q=malloc((m+1)*sizeof(double)),*t;int i,j;
p[0]=0;for(j=1;j<=m;j++)p[j]=INFINITY;
for(i=1;i<=n;i++){q[0]=INFINITY;for(j=1;j<=m;j++){double d=fabs(a[i-1]-b[j-1]),v=p[j];if(q[j-1]<v)v=q[j-1];if(p[j-1]<v)v=p[j-1];q[j]=d+v;}t=p;p=q;q=t;}
double r=p[m]/(n+m);free(p);free(q);return r;}
"""


def fast_dtw(folder):
    """前のアプリの似た度の計算(純 Python で遅い)を、同じ式の C に差し替える。作る時に 300 回、元の式と値が同じか確かめる。"""
    so = Path(folder) / "dtw.so"
    if not so.exists():
        src = Path(folder) / f"dtw_{os.getpid()}.c"; src.write_text(DTW_C); tmp = src.with_suffix(".so")
        subprocess.run(["gcc", "-O2", "-ffp-contract=off", "-shared", "-fPIC", str(src), "-o", str(tmp), "-lm"], check=True); tmp.replace(so)
    f = ctypes.CDLL(str(so)).dtw; f.restype = ctypes.c_double
    P = ctypes.POINTER(ctypes.c_double)
    import src.fx.pattern_shape_matcher as psm                      # test_rr(d07_old が道を足している)
    slow = psm._dtw_distance

    def fast(a, b):
        if len(a) == 0 or len(b) == 0: return float("inf")
        a = np.ascontiguousarray(a, float); b = np.ascontiguousarray(b, float)
        return f(a.ctypes.data_as(P), len(a), b.ctypes.data_as(P), len(b))
    rng = np.random.default_rng(1)
    for _ in range(300):
        a, b = rng.random(int(rng.integers(1, 40))), rng.random(int(rng.integers(1, 40)))
        assert fast(a, b) == slow(a, b)
    psm._dtw_distance = fast


def _summary(Q, piv):
    same, oo, no = len(Q["same"]), len(Q["old_only"]), len(Q["new_only"])
    last = []                                                       # 直近の山と直近の谷が同じ点か
    for kind in "HL":
        p = [q for q, s, _ in Q["piv"] if s == kind]; q2 = [q for q, s in piv if s == kind]
        last.append(bool(p and q2 and max(p) == max(q2)))
    best = Q["best"] or {}
    return dict(same=same, old_only=oo, new_only=no, last2=all(last), old_kind=best.get("kind", ""),
                old_name=OLD.OLDJ.get(best.get("kind"), best.get("kind", "型なし")), old_status=best.get("status", ""),
                old_score=round(float(best.get("shape_score", 0) or 0), 2), scale=Q["scale"])


def old_new(d, R, T, tf):
    """前のアプリの波(test_rr)と新しい読みの山谷・型を、同じ閉じた足(最大1000本)で並べる(d07 と同じ作り)。
    前のアプリの一番短い段に足が足りない時は None。"""
    n = d.n_at(tf, T); key = (tf, n)
    if key not in _OLD:
        a = max(0, n - 1000)
        if n - a < OLD.SCALES["short"]:
            _OLD[key] = None
        else:
            o, h, l, c = (x[a:n].copy() for x in d.arr[tf])
            H, L = read.pivots(d, tf); k = read.WING[tf]
            piv = sorted([(q - a, "H") for q in H if a <= q and q + k <= n - 1] + [(q - a, "L") for q in L if a <= q and q + k <= n - 1])
            Q = OLD.compare(dict(o=o, h=h, l=l, c=c, end=d.end[tf][a:n].copy(), new=piv, wing=k, off=a))
            _OLD[key] = _summary(Q, piv)
    if _OLD[key] is None: return None
    got = dict(_OLD[key])
    pat = R["pattern"].get(tf); neck = R["neck"].get(tf); names = []
    if pat and pat["name"] not in ("なし", read.NO_NAME): names.append(pat["name"])
    if neck:
        for k in ("tops", "bottoms"):
            if neck[k]["name"] != "なし": names.append(neck[k]["name"])
    got["new_names"] = " / ".join(names) or ("型なし" if pat is not None else "型を出さない足")
    return got


def one(d, daily, r, rep):
    t = r.time_utc; T = np.datetime64(t, "ns"); sg = 1 if r.side == "買い" else -1; tf = r.tf
    R = read.read_data(d, T)
    o = dict(facts=C.facts(d, str(t).replace("T", " "), sg, tf, daily))
    x = dict(R=R, d=d, tf=tf, sg=sg)
    o["pattern_break"] = I._pattern_break(x)[0]
    e, word, line_tf = M.row_line(d, T, rep, sg)
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    o["line_tf"] = line_tf
    o["k18"] = I.k18_flags(xl) if rep.type == "1" else None
    a_old, _ = I.k40(xl, old=True); a_now, _ = I.k40(xl)
    m = I.k40_mark(xl)
    o["k40_old"], o["k40_now"] = a_old, a_now
    o["k40_gap_atr"] = None if m is None else round(float(m["atr"]), 4)
    o["k40_gap_pips"] = None if m is None else round(100 * m["gap"], 1)
    o["k40_cand"] = None if m is None else (m["tf"], m["t"], m["k"]["l"], m["k"]["h"])
    mo = _old_mark(xl)
    o["k40_old_gap_atr"] = mo
    tfj, k, _note = I.k41_bar(xl)
    o["k41_bar"] = (tfj, str(np.datetime64(k["time"], "m")), "・".join(k["names"]))
    o["k41_same_side"] = I.same_side(k["names"], sg)
    o["k39"] = {tf: old_new(d, R, T, tf), "H1": old_new(d, R, T, "H1")}
    return o


def _old_mark(xl):
    """前の形(抜けた足も数える)の○を出した足の、端と帯の離れ(ATR の倍)。○で無ければ None。"""
    sg = xl["sg"]; Z = I._zones(xl)
    if not Z: return None
    best = None
    for _end, _mins, _tfj, k in I.rev_bars(xl, old=True):
        tip = k["l"] if sg > 0 else k["h"]
        for lo, hi, _n in Z:
            if k["l"] <= hi + I.EPS and k["h"] >= lo - I.EPS:
                g = float(max(lo - tip, tip - hi, 0.0))
                if best is None or g < best: best = g
    return None if best is None else round(float(best / I.scene_atr(xl)), 4)


def table(suffix):
    T = pd.read_csv(HERE / f"tables/items45_{suffix}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    L = pd.read_csv(HERE / f"tables/scene_lines_{suffix}.csv", comment="#", low_memory=False, dtype=dict(type=str, a_t=str, b_t=str))
    L = L[L.after_outcome == "戻って返した"]
    return T, {k: g for k, g in L.groupby(["after_back_t", "side"], sort=False)}


def rep_line(groups, r):
    g = groups[(r.time_utc, r.side)]
    g = g[g.line_id == r.rep_line_id]
    return next(g.itertuples(index=False))


def save(p, K):
    tmp = p.with_suffix(".tmp"); tmp.write_bytes(pickle.dumps(K)); tmp.replace(p)


def main(folder, suffix, k, n, budget=1e9):
    T, groups = table(suffix)
    p = Path(folder) / f"be_{suffix}_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    done = set(K)                                                   # 分け方を変えて続ける時は、ほかの控えにある行も飛ばす
    for q in Path(folder).glob(f"be_{suffix}_*.pkl"):
        if q != p:
            try: done |= set(pickle.loads(q.read_bytes()))
            except (EOFError, pickle.UnpicklingError): pass
    todo = [r for r in list(T.itertuples(index=False))[k::n] if r.id not in done]
    print("残り", len(todo), flush=True)
    if not todo: return
    fast_dtw(folder)
    _, c = S.load(folder); d = read.prep(c); daily = M.data()["daily"]
    start = last = time.time(); did = 0
    for r in todo:
        if time.time() - start > budget: break
        K[r.id] = one(d, daily, r, rep_line(groups, r)); did += 1
        if time.time() - last > 120:
            save(p, K); last = time.time(); print(did, "/", len(todo), f"{(last - start) / did:.2f}秒/行", flush=True)
    save(p, K); print("終わり", did, f"{time.time() - start:.0f}秒", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]), int(a[3]), float(a[4]) if len(a) > 4 else 1e9)
