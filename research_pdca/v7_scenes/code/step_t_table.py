"""実験。観測専用 / READY通知不可 / 売買未使用。手順T: retest_held_t・ひげ・飛び・k36_t6/t9/t12 の列を足す(記録だけ。手順P・R・S の列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_t_table.py DIR 何本目 本数 秒 / python -B step_t_table.py DIR join"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


ST = _load("v7steps", HERE / "code/step_s_table.py")
R_, P = ST.R_, ST.P
L, B, S, read, np, pd, I, END, O = P.L, P.B, P.S, P.read, P.np, P.pd, P.I, P.END, P.O
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/stepl")              # 読むだけ(前の手順で作った足のキャッシュ)
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順T の列(記録だけ。手順P・R・S の列は変えない。勝ち負けは計算していない)。\n"
        "# 数字(1.0倍・0.5倍・6/9/12回・5倍・24時間・0.25倍)と決め方は全部 AI の仮の決め方。線は手順P と同じ「調べた線」。調べる線が無い行は×で、値は空。\n"
        "# retest_held_t=手順S と同じ数え方で、「離れた」の幅だけ 1.0×線の足のATR(場面の時刻の値。15分足の線なら15分足ATR)。retest_held_t05=0.5倍の案。retest_held_t15=幅を15分足ATRにした案。\n"
        "#   元の側へのひげの限度は手順R・S のまま(場面の足ATRの0.5倍)。t_counted=数えた「守」の番号。\n"
        "# wick_break_pips=抜けの足(線の足)が線の元の側(抜けた向きの反対)へ出た幅。wick_hold_pips=retest_held_t で数えた戻りの足の、同じ側へ出た幅の最大。\n"
        "# hold_bar_range_atr=数えた戻りの足の(高値−安値)の最大÷15分足ATR(場面の時刻の値)。\n"
        "# gap_before=抜けの5分足を含む15分足より前の96本(24時間ぶん)に、(高値−安値)か前の終値からの始値の飛びが、その直前の15分足ATRの5倍以上の足があれば○。gap_before_max=その倍率の最大。\n"
        "# k36_t6/t9/t12: ×=k36_r が× か cross_win_s≥6/9/12。ほかは k36_s と同じ(retest_held_t を使う。held≥1 で side_stops=0 は×、近いと○・遠いと「遠い」、held=0 は「まだ」「まだ(遠い)」)。\n")
TH = dict(t6=6, t9=9, t12=12)
COLS = ["p_line_src", "p_tf", "p_px", "p_side_stops", "k36_r", "k36_s", "line_dist_pips", "near_now", "cross_win_s", "retest_held_s", "retest_held_t", "t_counted", "retest_held_t05", "retest_held_t15",
        "wick_break_pips", "wick_hold_pips", "hold_bar_range_atr", "gap_before", "gap_before_max", "k36_t6", "k36_t9", "k36_t12"]


def add(d, r, p, q, s):
    """r=45項目の行、p=手順P、q=手順R、s=手順S の行。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    o = {k: "" for k in COLS}; o.update(p_line_src="none", k36_r=q.k36_r, k36_s=s.k36_s, k36_t6="×", k36_t9="×", k36_t12="×")
    if p.p_line_src == "none": return o
    src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
    _u, z = P.latest(d, T, tf, i, px); m = P.measure(d, T, sg, tf, px, z)
    at = lambda f: float(d.X["atr"][f][d.n_at(f, T) - 1 - d.off.get(f, 0)])
    atrS, atrL, atr15 = at(r.tf), at(tf), at("M15")
    _o, h, l, c = d.arr[tf]; Z = read.Z; side = sg * (c - px); bk = m["bk"]
    touch = lambda j: bool((l[j] <= px + Z + 1e-9 and h[j] >= px - Z - 1e-9) or side[j] < -Z)
    raw = lambda j: px - float(l[j]) if sg > 0 else float(h[j]) - px
    # ST.count は「離れた」と「ひげの限度」に同じ atr を使うので、ひげの側を比で直して限度は場面の足ATRのままにする
    cnt = lambda atr, K: ST.count(m, side, touch, lambda j: raw(j) * atr / atrS, atr, K)
    a1 = cnt(atrL, 1.0)
    bars = []
    for k in a1:
        j = m["held"][k - 1]
        while j < m["n"] and touch(j): bars.append(j); j += 1
    o5 = d.arr["M15"]; b = O.tfbar(d, "M15", z); off = d.off.get("M15", 0); big = 0.0
    for j in range(max(b - 96, off + 1), b):
        size = max(float(o5[1][j] - o5[2][j]), abs(float(o5[0][j] - o5[3][j - 1])))
        big = max(big, size / float(d.X["atr"]["M15"][j - 1 - off]))
    nn = q.near_now == "○"; stops = int(p.p_side_stops); cr = int(s.cross_win_s)
    o.update(p_line_src=src, p_tf=tf, p_px=round(px, 3), p_side_stops=stops, line_dist_pips=float(q.line_dist_pips), near_now=q.near_now, cross_win_s=cr, retest_held_s=int(s.retest_held_s),
             retest_held_t=len(a1), t_counted=" ".join(map(str, a1)), retest_held_t05=len(cnt(atrL, 0.5)), retest_held_t15=len(cnt(atr15, 1.0)),
             wick_break_pips=round(100 * max(raw(bk), 0), 1) if bk < m["n"] else "", wick_hold_pips=round(100 * max(max(raw(j) for j in bars), 0), 1) if bars else "",
             hold_bar_range_atr=round(max(float(h[j] - l[j]) for j in bars) / atr15, 2) if bars else "", gap_before=I.yn(big >= 5), gap_before_max=round(big, 2))
    for k, th in TH.items():
        if q.k36_r == "×" or cr >= th: v = "×"
        elif a1: v = "×" if stops < 1 else "○" if nn else "遠い"
        else: v = "まだ" if nn else "まだ(遠い)"
        o[f"k36_{k}"] = v
    return o


def sets():
    out = []
    for name, A, _M, Q, Rr in ST.sets():
        p = HERE / f"tables/step_s_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        Sx = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(Sx.id) == list(A.id); out.append((name, A, Q, Rr, Sx))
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
        for name, A, _Q, _Rr, _Sx in sets():
            R = pd.DataFrame([dict(id=r.id, time_utc=r.time_utc, side=r.side, tf=r.tf, **K[(name, i)]) for i, r in enumerate(A.itertuples())])
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_t_131.csv").write_text(text)
            else: (HERE / f"tables/step_t_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            print(f"== {name} 行 {len(R)}")
            for k in TH:
                v = R[f"k36_{k}"].value_counts().to_dict(); print(f"  k36_{k}", [v.get(x, 0) for x in ["○", "遠い", "まだ", "まだ(遠い)", "×"]])
            q = R[R.p_line_src != "none"]; num = lambda c: pd.to_numeric(q[c], errors="coerce")
            print("  線のある行", len(q), "線の足", q.p_tf.value_counts().to_dict(), "| held≥1 s/t/t05/t15", [int((num(c) >= 1).sum()) for c in ["retest_held_s", "retest_held_t", "retest_held_t05", "retest_held_t15"]])
            print("  gap_before ○", int((q.gap_before == "○").sum()), "| 中央 wick_break", num("wick_break_pips").median(), "wick_hold", num("wick_hold_pips").median(), "range_atr", num("hold_bar_range_atr").median())
