"""先を見ていないかの試験。4つの一覧×6組から、買い・売り、抜け・戻りをくじで選び、判断の時より後の1分足を作り物に替えて、
study の core_rows.add と asmaterial.columns をそのまま動かし、足された列を全部比べる。使い方: python lookahead.py studyの出力"""
import sys
from pathlib import Path
from multiprocessing import Pool
sys.dont_write_bytecode = True; ME = Path(__file__).resolve().parent; sys.path.insert(0, str(ME.parents[1] / "code"))
import numpy as np, pandas as pd, data as D, core_rows as C, asmaterial as A
G = Path(sys.argv[1]); REAL = D.read_m1("USDJPY")


def fake(T, seed):
    w = REAL.copy(); g = np.random.default_rng(seed); k = (w.t >= T).values; n = int(k.sum()); s = 1 if seed % 2 else -1; c0 = w.c.values[~k][-1]
    c = c0 + s * np.r_[np.linspace(0, 6, min(240, n)), np.full(max(0, n - 240), 6.)] + np.cumsum(g.normal(0, .004, n)); o = np.r_[c0, c[:-1]]
    for a, v in (("o", o), ("c", c), ("h", np.maximum(o, c) + .02), ("l", np.minimum(o, c) - .02), ("ac", c + .01)): w.loc[k, a] = v
    return D.Market(m1=w)


def job(a):
    n, row, shapes, base = a; T = pd.Timestamp(row.t_end.iloc[0]); mk = fake(T, n); new = A.columns(mk, C.add(mk, row[base], shapes)); return n, new


if __name__ == "__main__":
    got = pd.read_pickle(G / "m51/core_rows_lists.pkl"); al = pd.concat(got.values(), ignore_index=True); base = list(al.columns[:al.columns.get_loc("atr_ltf")]); base += [c for c in ("y0", "slope", "a_i", "b_i", "brk_i", "q_h1", "q_h2", "q_l1", "q_l2") if c not in base]
    lists = pd.read_pickle(G / "m51/mainline2_lists.pkl"); shapes = C.shapes_of(lists); mk = D.Market(m1=REAL); g = np.random.default_rng(1111); pick = []
    for (s, l), x in al.groupby(["source", "ladder"]):
        for et in (True, False):
            y = x[(x.etype == "break") == et]
            if len(y): pick.append(y.index[int(g.integers(len(y)))])
    d = al.loc[pick].reset_index(drop=True); d["t_end"] = [mk.bars(r.ladder.split(">")[1]).end[int(r.i)] for r in d.itertuples()]; full = A.columns(mk, d); cols = [c for c in full if c not in base + ["t_end", "source"]]; print("入り", len(d), "列", len(cols), d.groupby("ladder").size().to_dict(), d.side.value_counts().to_dict(), d.etype.value_counts().to_dict())
    with Pool(2) as p: out = p.map(job, [(n, d.iloc[[n]].reset_index(drop=True), shapes, base) for n in range(len(d))], chunksize=1)
    bad = {}; miss = set()
    for n, new in out:
        for c in cols:
            if c not in new: miss.add(c); continue
            u, v = full[c].iloc[n], new[c].iloc[0]; same = (pd.isna(u) and pd.isna(v)) or (u == v) or (isinstance(u, (int, float, np.number)) and np.isclose(float(u), float(v), rtol=1e-9, atol=1e-9))
            if not same: bad.setdefault(c, []).append((full.ladder[n], full.time[n], u, v))
    print("後の値段で変わった列", {k: (len(v), v[:2]) for k, v in bad.items()} or 0, "| 試せなかった列", sorted(miss))
