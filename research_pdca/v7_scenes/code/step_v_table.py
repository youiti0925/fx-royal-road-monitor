"""実験。観測専用 / READY通知不可 / 売買未使用。手順V: 早い(一番近い守り)・抜け直し・もみ合い・大きい足の列と k36_v を足す(記録だけ。手順U までの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_v_table.py DIR 何本目 本数 秒 / python -B step_v_table.py DIR join"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


UT = _load("v7steput", HERE / "code/step_u_table.py")
T_ = UT.T_
ST, P, S, read, np, pd, I, END, CACHE = T_.ST, UT.P, UT.S, UT.read, UT.np, UT.pd, UT.I, UT.END, UT.CACHE
NEW = ["holds_n", "bars_break_to_hold_last", "rebreak", "rebreak_utc", "rebreak_holds", "above_share24", "range24_atr", "chop24", "break_bar_range_atr", "big_break", "k36_v"]
KINDS = ["○", "抜け直し後 ○", "戻された", "早い", "大きい足で抜けた", "もみ合い", "遠い", "まだ", "まだ(遠い)", "×"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順V の列(記録だけ。手順U までの列は変えない。×にする列は足していない。勝ち負けは計算していない)。\n"
        "# 数字(3本・1回・24時間・0.3〜0.7・5倍・12回)と決め方は全部 AI の仮の決め方。線は手順P と同じ「調べた線」。調べる線が無い行は k36_v=k36_t12(×)で、値は空。\n"
        "# holds_n=retest_held_t で数えた守りの数。bars_break_to_hold_last=抜けの足から、数えた守りのうち場面に一番近い物の足までの本数(線の足)。\n"
        "# rebreak=抜けた後に終値が元の側へ戻り、その後また抜けた側で閉じて、今もそのままなら 1。rebreak_utc=その一番新しい足が閉じた時刻。rebreak_holds=そこから数え直した守りの数(数え方は retest_held_t と同じ)。\n"
        "# above_share24=抜けの足より前の24時間ぶん(15分足96・1時間足24・4時間足6本)の終値のうち、線の値段より上の割合(売り買いで向きは変えない)。\n"
        "# range24_atr=同じ本数の(高値の最大−安値の最小)÷線の足のATR(抜けの足の1本前の値)。chop24=above_share24 が0.3〜0.7なら1。\n"
        "# break_bar_range_atr=抜けの足の(高値−安値)÷同じATR。big_break=5以上なら1。抜けの足がまだ閉じていない行は空。\n"
        "# k36_v: 「抜け直し後 ○」=rebreak=1 で、k36_r が×でなく cross_win_s<12、数え直した守り≥1、side_stops≥1、線が近い(k36_t12 が何でも。○とは別の名前)。\n"
        "#   次に k36_t12 が○の行: cross_after≥1「戻された」→ 一番近い守りが3本未満かつ守り1回「早い」→ big_break「大きい足で抜けた」→ chop24「もみ合い」→ ○。\n"
        "#   k36_t12 が「まだ」の行: big_break「大きい足で抜けた」→ chop24「もみ合い」→ まだ。ほかは k36_t12 のまま。当たった印は列に全部残る(k36_v は先の1つ)。\n")


def held_from(m, side, inband, Z, bk):
    """手順P の measure と同じ戻りの数え方を、抜けの足 bk からやり直す。"""
    held, away, ep = [], False, []

    def close(ep):
        if ep and not any(side[i] < -Z for i in ep) and side[ep[-1]] > 0: held.append(ep[0])
    for i in range(bk + 1, m["n"]):
        if not (inband[i] or side[i] < -Z): close(ep); ep = []; away = True
        elif away: ep.append(i)
    close(ep)
    return held


def detail(d, r, p, t):
    """線のある行の中身(絵でも使う)。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
    m, _b24, _old, after = UT.crosses(d, T, sg, r, (tf, i, px))
    at = lambda f: float(d.X["atr"][f][d.n_at(f, T) - 1 - d.off.get(f, 0)])
    atrS, atrL = at(r.tf), at(tf); atr0 = float(d.X["atr"][tf][m["bk"] - 1 - d.off.get(tf, 0)])
    _o, h, l, c = d.arr[tf]; Z = read.Z; side = sg * (c - px); bk, n = m["bk"], m["n"]
    inband = (l <= px + Z + 1e-9) & (h >= px - Z - 1e-9); touch = lambda j: bool(inband[j] or side[j] < -Z)
    raw = lambda j: px - float(l[j]) if sg > 0 else float(h[j]) - px
    cnt = lambda mm: ST.count(mm, side, touch, lambda j: raw(j) * atrL / atrS, atrL, 1.0)
    a1 = cnt(m); hold_bars = [m["held"][k - 1] for k in a1]
    rb, prev = None, 1
    for j in range(bk + 1, n):
        s = 1 if side[j] > Z else -1 if side[j] < -Z else 0
        if s == 1 and prev == -1: rb = j
        elif s == -1: rb = None
        prev = s or prev
    new_bars = []
    if rb is not None:
        m2 = dict(m, bk=rb, held=held_from(m, side, inband, Z, rb)); new_bars = [m2["held"][k - 1] for k in cnt(m2)]
    pre = slice(max(m["a"], bk - P.DAY[tf]), bk)
    share = float((c[pre] > px).mean()); rng = float(h[pre].max() - l[pre].min()) / atr0
    big = float(h[bk] - l[bk]) / atr0 if bk < n else None
    return dict(tf=tf, px=px, m=m, after=after, hold_bars=hold_bars, rb=rb, new_bars=new_bars, pre=pre, share=share, rng=rng, big=big)


def add(d, r, p, t):
    """r=45項目の行、p=手順P、t=手順U の行。"""
    o = {k: "" for k in NEW}; o["k36_v"] = t.k36_t12
    if p.p_line_src == "none": return o
    x = detail(d, r, p, t); bk = x["m"]["bk"]; n = len(x["hold_bars"]); last = x["hold_bars"][-1] - bk if n else ""
    chop = int(0.3 <= x["share"] <= 0.7); big = "" if x["big"] is None else int(x["big"] >= 5)
    rb = x["rb"]
    o.update(holds_n=n, bars_break_to_hold_last=last, rebreak=int(rb is not None), rebreak_utc="" if rb is None else str(d.end[x["tf"]][rb])[:19], rebreak_holds="" if rb is None else len(x["new_bars"]),
             above_share24=round(x["share"], 2), range24_atr=round(x["rng"], 2), chop24=chop, break_bar_range_atr="" if x["big"] is None else round(x["big"], 2), big_break=big)
    v = t.k36_t12
    if rb is not None and x["new_bars"] and t.k36_r != "×" and int(t.cross_win_s) < 12 and int(p.p_side_stops) >= 1 and t.near_now == "○": v = "抜け直し後 ○"
    elif v == "○" and int(t.cross_after) >= 1: v = "戻された"
    elif v == "○" and last < 3 and n == 1: v = "早い"
    elif v in ("○", "まだ") and big == 1: v = "大きい足で抜けた"
    elif v in ("○", "まだ") and chop: v = "もみ合い"
    o["k36_v"] = v
    return o


def sets():
    out = []
    for name, A, Pp, _Tt in UT.sets():
        p = HERE / f"tables/step_u_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        U = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(U.id) == list(A.id); out.append((name, A, Pp, U))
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
        for name, A, _Pp, U in sets():
            R = U.copy()
            for c in NEW: R[c] = [K[(name, i)][c] for i in range(len(A))]
            head = HEAD + ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "")
            text = head + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_v_131.csv").write_text(text)
            else: (HERE / f"tables/step_v_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            v = R.k36_v.value_counts().to_dict(); print(f"== {name} 行 {len(R)}", {k: v.get(k, 0) for k in KINDS})
            for w in ("○", "まだ"):
                q = R[(R.k36_t12 == w)]; f = lambda c: q[c].astype(str) == "1"
                print(f"  t12 {w} {len(q)}: chop {int(f('chop24').sum())} big {int(f('big_break').sum())} 両方 {int((f('chop24') & f('big_break')).sum())} rebreak {int(f('rebreak').sum())}")
