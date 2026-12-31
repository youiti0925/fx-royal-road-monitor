"""実験。観測専用 / READY通知不可 / 売買未使用。手順R: K36 の列 k36_r を足す(手順P・Q の列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_r_table.py DIR 何本目 本数 秒 / python -B step_r_table.py DIR join"""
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
L, B, S, read, np, pd, I, END = P.L, P.B, P.S, P.read, P.np, P.pd, P.I, P.END
PEN, NEARK, EXB = 0.5, 0.25, 4                              # AI の仮の決め方
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順R の列(記録だけ。手順P・Q の列は変えない。勝ち負けは計算していない)。\n"
        "# 数字(0.5倍・前後4本・0.25倍・2回・2本)と決め方は全部 AI の仮の決め方。線は手順P と同じ「調べた線」。調べる線が無い行は×。\n"
        "# retest_held_r=手順P の「守った」の戻りのうち、戻りの足(帯に触れた続く足)のひげが線から元の側へ、場面の足(表の tf)の今の ATR の 0.5 倍より大きく出た物を数えない。\n"
        "# r_dropped=数えなかった「守」の番号(絵の守N と同じ順)。\n"
        "# chop24_r=直前24時間の終値のまたぎから、抜けの足の前後4本(線の足)の中の物を除いた数。\n"
        "# line_dist_pips=今の値段(閉じた5分足)と線の差。near_now=それが4時間足ATRの0.25倍以内。\n"
        "# k36_r=○: held_r≥2・fail=0・chop24_r≤2・near_now / 遠い: 同じで near_now でない / まだ: held_r<2・fail=0・chop24_r≤2(本数は問わない) / ×: ほか。\n"
        "# k29_r=k31_now(手順M)・K33・k36_r が○で、3つとも線まで0.25×4時間足ATR以内(手順Q と同じ幅)。k29_n_r=そのうち○で近い物の数。\n")
COLS = ["p_line_src", "p_tf", "p_px", "p_retest_held", "retest_held_r", "r_dropped", "p_retest_fail", "p_chop24_ex", "chop24_r", "line_dist_pips", "near_now", "k36_r", "k29_r", "k29_n_r"]


def add(d, r, mm, p):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    o = {k: "" for k in COLS}; o.update(p_line_src="none", k36_r="×"); lim = NEARK * near + 1e-9; dist = None
    if p.p_line_src != "none":
        src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
        _u, z = P.latest(d, T, tf, i, px); m = P.measure(d, T, sg, tf, px, z)
        assert (len(m["held"]), len(m["fail"]), len(m["chop_ex"])) == (int(p.p_retest_held), int(p.p_retest_fail), int(p.p_chop24_ex)), r.id
        stf = r.tf; atr = float(d.X["atr"][stf][d.n_at(stf, T) - 1 - d.off.get(stf, 0)])
        _o, h, l, c = d.arr[tf]; Z = read.Z; side = sg * (c - px)
        touch = lambda j: bool((l[j] <= px + Z + 1e-9 and h[j] >= px - Z - 1e-9) or side[j] < -Z)
        dropped = []
        for k, s in enumerate(m["held"], 1):
            j, out = s, 0.0
            while j < m["n"] and touch(j): out = max(out, px - float(l[j]) if sg > 0 else float(h[j]) - px); j += 1
            if out > PEN * atr + 1e-9: dropped.append(k)
        held = len(m["held"]) - len(dropped); fail = len(m["fail"]); chop = len([j for j in m["chop"] if abs(j - m["bk"]) > EXB])
        dist = round(100 * abs(float(d.arr["M5"][3][d.n_at("M5", T) - 1]) - px), 1); nn = dist <= lim
        ans = ("○" if nn else "遠い") if held >= 2 and not fail and chop <= 2 else "まだ" if held < 2 and not fail and chop <= 2 else "×"
        o.update(p_line_src=src, p_tf=tf, p_px=round(px, 3), p_retest_held=len(m["held"]), retest_held_r=held, r_dropped=" ".join(map(str, dropped)), p_retest_fail=fail,
                 p_chop24_ex=len(m["chop_ex"]), chop24_r=chop, line_dist_pips=dist, near_now=I.yn(nn), k36_r=ans)
    a_ok = mm.k31_now == "○" and float(mm.k31_dist_pips) <= lim
    b_ok = r.K33 == "○" and float(mm.neck_dist_pips) <= lim
    c_ok = o["k36_r"] == "○"
    o["k29_n_r"] = int(a_ok) + int(b_ok) + int(c_ok); o["k29_r"] = I.yn(a_ok and b_ok and c_ok)
    return o


def sets():
    out = []
    for name, A, M in P.sets():
        p = HERE / f"tables/step_p_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        Q = B.read_csv(p); assert list(Q.id) == list(A.id); out.append((name, A, M, Q))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "r_parts"; parts.mkdir(exist_ok=True)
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
            R = pd.DataFrame([dict(id=r.id, time_utc=r.time_utc, side=r.side, tf=r.tf, K33=r.K33, k31_now=m.k31_now, **K[(name, i)]) for i, (r, m) in enumerate(zip(A.itertuples(), M.itertuples()))])
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_r_131.csv").write_text(text)
            else: (HERE / f"tables/step_r_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            v = R.k36_r.value_counts().to_dict()
            print(f"== {name} 行 {len(R)} k36_r", {k_: v.get(k_, 0) for k_ in ["○", "遠い", "まだ", "×"]}, "| k29_r ○", int((R.k29_r == "○").sum()), "2つだけ", int((R.k29_n_r == 2).sum()))
            q = R[R.p_line_src != "none"]; hp = pd.to_numeric(q.p_retest_held); hr = pd.to_numeric(q.retest_held_r)
            print("  守を外した行", int((hr < hp).sum()), "/ 線のある行", len(q), "| chop24_r が chop_ex より少ない", int((pd.to_numeric(q.chop24_r) < pd.to_numeric(q.p_chop24_ex)).sum()), "多い", int((pd.to_numeric(q.chop24_r) > pd.to_numeric(q.p_chop24_ex)).sum()),
                  "| まだの内 held_r=0/1", [int(((q.k36_r == "まだ") & (hr == k_)).sum()) for k_ in (0, 1)], "まだで near", int(((q.k36_r == "まだ") & (q.near_now == "○")).sum()))
