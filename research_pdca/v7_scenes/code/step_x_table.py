"""実験。観測専用 / READY通知不可 / 売買未使用。手順X: chop_x・big_x・old_break の列と k36_x を足す(記録だけ。手順W までの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_x_table.py DIR 何本目 本数 秒 / python -B step_x_table.py DIR join"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


WT = _load("v7stepxwt", HERE / "code/step_w_table.py")
VT, P, S, read, np, pd, I, END, CACHE, ONCE = WT.VT, WT.P, WT.S, WT.read, WT.np, WT.pd, WT.I, WT.END, WT.CACHE, WT.ONCE
NEW = ["chop_x", "big_bar_dir", "big_bar_bars_before_break", "big_x", "bars_break_to_now", "old_break", "k36_x"]
KINDS = ["○", "抜け直し後 ○", "戻された", "早い", "古い抜け(○)", "古い抜け(抜け直し後 ○)", "古い抜け(まだ)", "もみ合い", "大きい足", "遠い", "まだ", ONCE, "まだ(遠い)", "×"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順X の列(記録だけ。手順W までの列は変えない。×にする列は足していない。勝ち負けは計算していない)。数字と決め方は全部 AI の仮の決め方。\n"
        "# chop_x=chop_share=1 なら1。それ以外は cross_before24≥3、または cross_before24=2 かつ 上にいた割合(丸める前)が0.1より上で0.9より下、の時だけ1。\n"
        "# big_bar_*=big_bar24 の条件に合う足のうち、下の(ii)に当たる足(抜けに近い方)。無ければ一番大きい足。同じ向き=その足の始値→終値が抜けと同じ向き。bars_before_break=抜けの足の何本前か(線の足)。\n"
        "# big_x=(i) big_break_w=1、または (ii) big_bar24 の条件に合う足が抜けと同じ向きで抜けの足の1〜4本前にある。\n"
        "# bars_break_to_now=抜けの足が閉じた後、場面の時刻までに閉じた15分足の本数。old_break=96より多ければ1。\n"
        "# k36_x: 遠い・×は前のまま。抜け直し後○でない○の行は 戻された→早い を先に見る。次に holds_n=0(抜け直し後○は数え直した守り)の行は まだ / まだ(1 回戻された) / まだ(遠い)。\n"
        "#   次に ○・抜け直し後○・守りがある まだ の行: old_break「古い抜け(元の答え)」→ chop_x「もみ合い」→ big_x「大きい足」→ 抜け直し後○ → ○(まだ の行は まだ)。守りがある まだ(遠い) は まだ(遠い) のまま。\n")


def bars(d, r, p):
    x = WT.pre_bars(d, r, p); tf, m = x["tf"], x["m"]; bk, n = m["bk"], m["n"]; sg = 1 if r.side == "買い" else -1
    T = np.datetime64(r.time_utc, "ns"); o, h, l, c = d.arr[tf]
    atr = d.X["atr"][tf]; off = d.off.get(tf, 0); a = max(m["a"], bk - P.DAY[tf])
    hits = [j for j in range(a, bk) if (h[j] - l[j]) / atr[j - 1 - off] >= 5 and (h[j] - l[j]) / x["rng"] >= .5]
    near = [j for j in hits if (c[j] - o[j]) * sg > 0 and bk - j <= 4]
    pick = near[-1] if near else max(hits, key=lambda j: (h[j] - l[j]) / atr[j - 1 - off]) if hits else None
    e = np.asarray(d.end["M15"]); now = int(((e > d.end[tf][bk]) & (e <= T)).sum()) if bk < n else 0
    return dict(tf=tf, m=m, hits=hits, near=near, pick=pick, now=now, o=o, c=c, sg=sg)


def add(d, r, p, w):
    """r=45項目の行、p=手順P、w=手順W の行。"""
    o = {k: "" for k in NEW}; o["k36_x"] = w.k36_w
    if p.p_line_src == "none": return o
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near_ = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    px = P.pick(d, T, sg, r, near_)[3]
    y = bars(d, r, p); j = y["pick"]; bk = y["m"]["bk"]
    c = d.arr[y["tf"]][3]; share = float((c[max(y["m"]["a"], bk - P.DAY[y["tf"]]):bk] > px).mean()); assert round(share, 2) == float(w.above_share24), (r.id, share, w.above_share24)
    cross = int(w.cross_before24)
    chop = int(w.chop_share == "1" or cross >= 3 or (cross == 2 and .1 < share < .9))
    big = int(w.big_break_w == "1" or bool(y["near"])); old = int(y["now"] > 96)
    o.update(chop_x=chop, big_x=big, bars_break_to_now=y["now"], old_break=old,
             big_bar_dir="" if j is None else "同じ向き" if (y["c"][j] - y["o"][j]) * sg > 0 else "逆", big_bar_bars_before_break="" if j is None else bk - j)
    rebreak = w.k36_v == "抜け直し後 ○"
    v = "抜け直し後 ○" if rebreak else w.k36_t12
    holds = int(w.rebreak_holds) if rebreak else int(w.holds_n)
    if v == "○" and int(w.cross_after) >= 1: v = "戻された"
    elif v == "○" and int(w.bars_break_to_hold_last) < 3 and holds == 1: v = "早い"
    elif v in ("○", "まだ", "抜け直し後 ○", "まだ(遠い)") and holds == 0:
        if v != "まだ(遠い)": v = ONCE if int(w.cross_after) >= 1 and w.rebreak_holds in ("", "0") else "まだ"
    elif v in ("○", "まだ", "抜け直し後 ○"):
        if old: v = f"古い抜け({v})"
        elif chop: v = "もみ合い"
        elif big: v = "大きい足"
    o["k36_x"] = v
    return o


def sets():
    out = []
    for name, A, Pp, _V in WT.sets():
        p = HERE / f"tables/step_w_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        W = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(W.id) == list(A.id); out.append((name, A, Pp, W))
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
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name, A, _Pp, W in sets():
            R = W.copy()
            for c in NEW: R[c] = [K[(name, i)][c] for i in range(len(A))]
            head = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD
            text = head + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_x_131.csv").write_text(text)
            else: (HERE / f"tables/step_x_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            n = R.k36_x.value_counts().to_dict(); assert set(n) <= set(KINDS), n
            print(f"== {name} 行 {len(R)}", {k: n.get(k, 0) for k in KINDS})
            back = R[(R.k36_w != "○") & (R.k36_x == "○")]; out = R[(R.k36_w == "○") & (R.k36_x != "○")]
            print("  ○に戻った", len(back), back.k36_w.value_counts().to_dict(), " ○から外れた", len(out), out.k36_x.value_counts().to_dict())
