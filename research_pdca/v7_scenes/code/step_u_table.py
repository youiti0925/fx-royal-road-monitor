"""実験。観測専用 / READY通知不可 / 売買未使用。手順U: cross_before24・cross_old・cross_after・bars_break_to_hold・k36_u の列を足す(記録だけ。手順T までの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_u_table.py DIR 何本目 本数 秒 / python -B step_u_table.py DIR join"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T_ = _load("v7stept", HERE / "code/step_t_table.py")
P, L, B, S, read, np, pd, I, END = T_.P, T_.L, T_.B, T_.S, T_.read, T_.np, T_.pd, T_.I, T_.END
CACHE = T_.CACHE                                                            # 読むだけ(前の手順で作った足のキャッシュ)
EARLY = 3
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順U の列(記録だけ。手順T までの列は変えない。勝ち負けは計算していない)。\n"
        "# 数字(24時間・3本・12回)と決め方は全部 AI の仮の決め方。線は手順P と同じ「調べた線」。調べる線が無い行は k36_u=×で、値は空。\n"
        "# またぎ=線の足の終値が帯の外で反対側へ移った回数。cross_before24=抜けの足より前の24時間ぶんの本数(15分足96・1時間足24・4時間足6本)の中。cross_old=それより前(数える範囲の初めから)。前後4本は外していない。\n"
        "# cross_after=抜けの足より後、今の足までに、終値が元の側へ戻った回数(抜けた側→元の側の向きだけ)。\n"
        "# bars_break_to_hold=抜けの足から、retest_held_t で数えた最初の守りの(線に触れた最初の)足までの本数。線の足で。守りが無ければ空。\n"
        "# k36_u=k36_t12 と同じ。ただし k36_t12 が○の行で、cross_after≥1 なら「戻された」、そうでなく bars_break_to_hold<3 なら「早い」(どちらも×にはしない)。両方当たる行は「戻された」。\n")
NEW = ["cross_before24", "cross_old", "cross_after", "bars_break_to_hold", "k36_u"]
KINDS = ["○", "戻された", "早い", "遠い", "まだ", "まだ(遠い)", "×"]


def crosses(d, T, sg, r, src_tf_px):
    """(m, 抜け前24時間のまたぎ, それより前のまたぎ, 抜けた後に元の側へ戻った足)。"""
    tf, i, px = src_tf_px; _u, z = P.latest(d, T, tf, i, px); m = P.measure(d, T, sg, tf, px, z)
    c = d.arr[tf][3]; side = sg * (c - px); Z = read.Z; bk, n = m["bk"], m["n"]
    state = lambda j: 1 if side[j] > Z else -1 if side[j] < -Z else 0
    pre, prev = [], 0
    for j in range(m["a"], bk):
        s = state(j)
        if s and prev and s != prev: pre.append(j)
        prev = s or prev
    after, prev = [], 1
    for j in range(bk + 1, n):
        s = state(j)
        if s == -1 and prev == 1: after.append(j)
        prev = s or prev
    cut = bk - P.DAY[tf]
    return m, [j for j in pre if j >= cut], [j for j in pre if j < cut], after


def add(d, r, p, t):
    """r=45項目の行、p=手順P、t=手順T の行。"""
    o = dict(cross_before24="", cross_old="", cross_after="", bars_break_to_hold="", k36_u=t.k36_t12)
    if p.p_line_src == "none": return o
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
    m, b24, old, after = crosses(d, T, sg, r, (tf, i, px))
    got = str(t.t_counted).split(); gap = m["held"][int(got[0]) - 1] - m["bk"] if got else ""
    o.update(cross_before24=len(b24), cross_old=len(old), cross_after=len(after), bars_break_to_hold=gap)
    if t.k36_t12 == "○": o["k36_u"] = "戻された" if after else "早い" if gap < EARLY else "○"
    return o


def sets():
    out = []
    for name, A, _Q, _Rr, _Sx in T_.sets():
        def rd(step):
            p = HERE / f"tables/step_{step}_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
            X = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(X.id) == list(A.id); return X
        out.append((name, A, rd("p"), rd("t")))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "parts"; parts.mkdir(parents=True, exist_ok=True)
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        S_ = {name: [list(x.itertuples()) for x in v] for name, *v in sets()}
        todo = [(name, i) for name, v in S_.items() for i in range(len(v[0]))][k::n]
        if all(t in K for t in todo): print("part", k, "終わり済み"); raise SystemExit
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in K: continue
            if time.time() - start > budget: break
            K[(name, i)] = add(d, *[v[i] for v in S_[name]])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        import gzip
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name, A, _Pp, Tt in sets():
            R = Tt.copy()
            for c in NEW: R[c] = [K[(name, i)][c] for i in range(len(A))]
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_u_131.csv").write_text(text)
            else: (HERE / f"tables/step_u_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            v = R.k36_u.value_counts().to_dict(); print(f"== {name} 行 {len(R)} k36_u", {k: v.get(k, 0) for k in KINDS})
            t = R[R.k36_t12 == "○"]; num = lambda c: pd.to_numeric(t[c])
            print("  t12○", len(t), "after≥1", int((num("cross_after") >= 1).sum()), "gap<3", int((num("bars_break_to_hold") < EARLY).sum()), "両方", int(((num("cross_after") >= 1) & (num("bars_break_to_hold") < EARLY)).sum()))
