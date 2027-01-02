"""実験。観測専用 / READY通知不可 / 売買未使用。手順S: K36 の列 k36_s・k36_s3・k36_s_nostop を足す(記録だけ。手順P・R の列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_s_table.py DIR 何本目 本数 秒 / python -B step_s_table.py DIR join"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


R_ = _load("v7stepr", HERE / "code/step_r_table.py")
P = R_.P
L, B, S, read, np, pd, I, END = P.L, P.B, P.S, P.read, P.np, P.pd, P.I, P.END
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順S の列(記録だけ。手順P・R の列は変えない。勝ち負けは計算していない)。\n"
        "# 数字(1.0倍・0.5倍・5回・3回・前後4本・0.25倍)と決め方は全部 AI の仮の決め方。線は手順P と同じ「調べた線」。調べる線が無い行は×。\n"
        "# retest_held_s=手順R の数える「守った」(元の側へのひげが場面の足ATRの0.5倍以内)のうち、その前に線の足の終値が抜けた向きへ 1.0×場面の足ATR 以上離れた物だけ。\n"
        "#   数えた後は、もう一度 1.0×ATR 以上離れるまで次を数えない。離れたかは抜けの足の終値から見る。ATR は場面の時刻の値。retest_held_s05 は離れる幅を 0.5×ATR にした案。\n"
        "# s_counted / s05_counted=数えた「守」の番号(手順P の守N と同じ順)。\n"
        "# cross_win_s=線の足の数える範囲全部(15分足960・1時間足240・4時間足60本)で終値が帯の反対側へ移った回数。抜けの足の前後4本は除く。\n"
        "# k36_s: ×=k36_r が× か cross_win_s≥6 / held_s≥1 の行は side_stops≥1 が無ければ×、あれば近いと○・遠いと「遠い」 / held_s=0 は近いと「まだ」・遠いと「まだ(遠い)」。\n"
        "#   指示に無い「held_s≥1 で side_stops=0」は×にした。k36_s3=cross のしきいを3(×は≥4)。k36_s_nostop=side_stops を求めない。\n"
        "# k29_s*=k31_now(手順M)・K33・k36_s* が○で、3つとも線まで0.25×4時間足ATR以内。k29_n_*=そのうち○で近い物の数。\n")
VAR = dict(s=(5, True), s3=(3, True), s_nostop=(5, False))
COLS = ["p_line_src", "p_tf", "p_px", "p_side_stops", "k36_r", "line_dist_pips", "near_now", "retest_held_s", "s_counted", "retest_held_s05", "s05_counted", "cross_win_s",
        "k36_s", "k36_s3", "k36_s_nostop", "k29_s", "k29_n_s", "k29_s3", "k29_n_s3", "k29_s_nostop", "k29_n_s_nostop"]


def count(m, side, touch, bar_out, atr, K):
    """手順P の戻り(続く足)を順に作り直し、離れてから守った物の番号を返す。"""
    held, away, ep, eps = [], False, [], []
    for i in range(m["bk"] + 1, m["n"]):
        if not touch(i):
            if ep: eps.append(ep)
            ep = []; away = True
        elif away: ep.append(i)
    if ep: eps.append(ep)
    armed, pos, got, k = False, m["bk"], [], 0
    for ep in eps:
        armed = armed or any(side[j] >= K * atr - 1e-9 for j in range(pos, ep[0])); pos = ep[-1] + 1
        if not any(side[i] < -read.Z for i in ep) and side[ep[-1]] > 0:
            assert m["held"][k] == ep[0]; k += 1
            if armed and max(bar_out(i) for i in ep) <= R_.PEN * atr + 1e-9: got.append(k); armed = False
    assert k == len(m["held"])
    return got


def add(d, r, mm, p, q):
    """r=45項目の行、mm=手順M、p=手順P、q=手順R の行。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d)); lim = R_.NEARK * near + 1e-9
    o = {k: "" for k in COLS}; o.update(p_line_src="none", k36_r=q.k36_r, k36_s="×", k36_s3="×", k36_s_nostop="×"); extra = None
    if p.p_line_src != "none":
        src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
        _u, z = P.latest(d, T, tf, i, px); m = P.measure(d, T, sg, tf, px, z)
        stf = r.tf; atr = float(d.X["atr"][stf][d.n_at(stf, T) - 1 - d.off.get(stf, 0)])
        _o, h, l, c = d.arr[tf]; Z = read.Z; side = sg * (c - px)
        touch = lambda j: bool((l[j] <= px + Z + 1e-9 and h[j] >= px - Z - 1e-9) or side[j] < -Z)
        bar_out = lambda j: px - float(l[j]) if sg > 0 else float(h[j]) - px
        a1, a05 = count(m, side, touch, bar_out, atr, 1.0), count(m, side, touch, bar_out, atr, 0.5)
        cr, prev = 0, 0
        for j in range(m["a"], m["n"]):
            s = 1 if side[j] > Z else -1 if side[j] < -Z else 0
            if s and prev and s != prev and abs(j - m["bk"]) > R_.EXB: cr += 1
            prev = s or prev
        dist = float(q.line_dist_pips); nn = q.near_now == "○"; stops = int(p.p_side_stops)
        o.update(p_line_src=src, p_tf=tf, p_px=round(px, 3), p_side_stops=stops, line_dist_pips=dist, near_now=q.near_now, retest_held_s=len(a1), s_counted=" ".join(map(str, a1)),
                 retest_held_s05=len(a05), s05_counted=" ".join(map(str, a05)), cross_win_s=cr)
        for k, (th, need) in VAR.items():
            if q.k36_r == "×" or cr >= th + 1: v = "×"
            elif a1: v = "×" if need and stops < 1 else "○" if nn else "遠い"
            else: v = "まだ" if nn else "まだ(遠い)"
            o[f"k36_{k}"] = v
    a_ok = mm.k31_now == "○" and float(mm.k31_dist_pips) <= lim
    b_ok = r.K33 == "○" and float(mm.neck_dist_pips) <= lim
    for k in VAR:
        c_ok = o[f"k36_{k}"] == "○"; o[f"k29_n_{k}"] = int(a_ok) + int(b_ok) + int(c_ok); o[f"k29_{k}"] = I.yn(a_ok and b_ok and c_ok)
    return o


def sets():
    out = []
    for name, A, M, Q in R_.sets():
        p = HERE / f"tables/step_r_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        Rr = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(Rr.id) == list(A.id); out.append((name, A, M, Q, Rr))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); folder.mkdir(exist_ok=True); parts = folder / "parts"; parts.mkdir(exist_ok=True)
    cache = Path("/tmp/claude-0/s/297670254253/scratchpad/stepl")           # 読むだけ(前の手順で作った足のキャッシュ)
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        S_ = {name: [list(x.itertuples()) for x in v] for name, *v in sets()}
        todo = [(name, i) for name, v in S_.items() for i in range(len(v[0]))][k::n]
        if all(t in K for t in todo): print("part", k, "終わり済み"); raise SystemExit
        m1, c = S.load(cache); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in K: continue
            if time.time() - start > budget: break
            K[(name, i)] = add(d, *[v[i] for v in S_[name]])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        import gzip
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name, A, M, Q, Rr in sets():
            R = pd.DataFrame([dict(id=r.id, time_utc=r.time_utc, side=r.side, tf=r.tf, K33=r.K33, k31_now=m.k31_now, **K[(name, i)]) for i, (r, m) in enumerate(zip(A.itertuples(), M.itertuples()))])
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_s_131.csv").write_text(text)
            else: (HERE / f"tables/step_s_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            print(f"== {name} 行 {len(R)}")
            for k in VAR:
                v = R[f"k36_{k}"].value_counts().to_dict()
                print(f"  k36_{k}", [v.get(x, 0) for x in ["○", "遠い", "まだ", "まだ(遠い)", "×"]], "k29 ○", int((R[f"k29_{k}"] == "○").sum()), "2つ", int((R[f"k29_n_{k}"] == 2).sum()))
            q = R[R.p_line_src != "none"]; cr = pd.to_numeric(q.cross_win_s)
            print("  cross 中央", cr.median(), "≥6", int((cr >= 6).sum()), "/", len(q), "| held_s≥1", int((pd.to_numeric(q.retest_held_s) >= 1).sum()), "s05≥1", int((pd.to_numeric(q.retest_held_s05) >= 1).sum()))
