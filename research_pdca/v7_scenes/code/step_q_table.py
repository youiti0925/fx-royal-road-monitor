"""実験。観測専用 / READY通知不可 / 売買未使用。手順Q: K36 の○の付け方を3案の列で並べる(手順Pの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_q_table.py DIR 何本目 本数 秒 / python -B step_q_table.py DIR join"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("v7stepp", HERE / "code/step_p_table.py")
O = P.O
L, B, S, read, np, pd, I, END = P.L, P.B, P.S, P.read, P.np, P.pd, P.I, P.END
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順Q の列(記録だけ。手順P の列は変えない。勝ち負けは計算していない)。\n"
        "# 数字(2回・2本・1回・4本・0.25倍)と決め方は全部 AI の仮の決め方。side_stops などは手順P の列と同じ線・同じ定義。調べる線が無い行は×。\n"
        "# q_age_scene=一番新しい強い抜けを含む「場面の足」(表の tf。5分か15分)より後の、閉じた場面の足の本数。\n"
        "# k36_q_a=○: (side_stops≥2 または retest_held≥2) かつ retest_fail=0 かつ chop24_ex≤2 / まだ: q_age_scene≤4 かつ held=0 かつ fail=0 かつ chop24_ex≤2 / ほかは×。\n"
        "# k36_q_b=○: retest_held≥2 かつ fail=0 かつ chop24_ex≤2(抜ける前の止めは見ない)。まだ と × は a と同じ決め方。\n"
        "# k36_q_c=a の○の条件で、fail は1回まで許す(1回の時は held が fail より2以上多い)。まだ と × は a と同じ。\n"
        "# k29_q_*=k31_now(手順M)・K33・k36_q_* が○で、3つとも今の値段から4時間足ATRの0.25倍以内。k29_n_q_*=そのうち○で近い物の数。\n")


def q3(side, held, fail, chop, age):
    base = (side >= 2 or held >= 2) and chop <= 2
    wait = age <= 4 and held == 0 and fail == 0 and chop <= 2
    ok = dict(a=base and fail == 0, b=held >= 2 and fail == 0 and chop <= 2, c=base and (fail == 0 or (fail == 1 and held - fail >= 2)))
    return {k: "○" if v else "まだ" if wait else "×" for k, v in ok.items()}


def add(d, r, mm, p):
    """r=手順Oの列つきの行、mm=手順M、p=手順P の行。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    o = dict(q_age_scene="", k36_q_a="×", k36_q_b="×", k36_q_c="×"); dist = None
    if p.p_line_src != "none":
        src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
        _u, z = P.latest(d, T, tf, i, px); stf = r.tf; age = max(d.n_at(stf, T) - 1 - O.tfbar(d, stf, z), 0)
        a = q3(int(p.p_side_stops), int(p.p_retest_held), int(p.p_retest_fail), int(p.p_chop24_ex), age)
        o.update(q_age_scene=age, **{f"k36_q_{k}": v for k, v in a.items()})
        dist = round(100 * abs(float(d.arr["M5"][3][d.n_at("M5", T) - 1]) - px), 1)
    lim = .25 * near + 1e-9
    a_ok = mm.k31_now == "○" and float(mm.k31_dist_pips) <= lim
    b_ok = r.K33 == "○" and float(mm.neck_dist_pips) <= lim
    for k in "abc":
        c_ok = o[f"k36_q_{k}"] == "○" and dist <= lim
        o[f"k29_n_q_{k}"] = int(a_ok) + int(b_ok) + int(c_ok); o[f"k29_q_{k}"] = I.yn(a_ok and b_ok and c_ok)
    return o


def sets():
    out = []
    for name, A, M in P.sets():
        p = HERE / f"tables/step_p_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        Q = B.read_csv(p); assert list(Q.id) == list(A.id); out.append((name, A, M, Q))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "q_parts"; parts.mkdir(exist_ok=True)
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        S_ = {name: (list(A.itertuples()), list(M.itertuples()), list(Q.itertuples())) for name, A, M, Q in sets()}
        todo = [(name, i) for name, v in S_.items() for i in range(len(v[0]))][k::n]
        if all(t in K for t in todo): print("part", k, "終わり済み"); raise SystemExit
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in K: continue
            if time.time() - start > budget: break
            K[(name, i)] = add(d, S_[name][0][i], S_[name][1][i], S_[name][2][i])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        import gzip
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name, A, M, Q in sets():
            R = pd.DataFrame([dict(id=r.id, time_utc=r.time_utc, side=r.side, tf=r.tf, K33=r.K33, k31_now=m.k31_now,
                                   **{c: getattr(q, c) for c in ["p_line_src", "p_tf", "p_px", "p_side_stops", "p_chop24_ex", "p_retest_held", "p_retest_fail", "p_break_age", "k36_p"]}, **K[(name, i)])
                              for i, (r, m, q) in enumerate(zip(A.itertuples(), M.itertuples(), Q.itertuples()))])
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_q_131.csv").write_text(text)
            else: (HERE / f"tables/step_q_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            print(f"== {name} 行 {len(R)}")
            for k in "abc":
                print(f"  k36_q_{k}", R[f"k36_q_{k}"].value_counts().to_dict(), f"| k29_q_{k} ○", int((R[f"k29_q_{k}"] == "○").sum()), "2つだけ", int((R[f"k29_n_q_{k}"] == 2).sum()))
            print("  a○ のうち side_stops だけ(held<2)", int(((R.k36_q_a == "○") & (pd.to_numeric(R.p_retest_held, errors="coerce") < 2)).sum()),
                  "そのうち held=0", int(((R.k36_q_a == "○") & (pd.to_numeric(R.p_retest_held, errors="coerce") == 0)).sum()), "| c○でa○でない", int(((R.k36_q_c == "○") & (R.k36_q_a != "○")).sum()))
