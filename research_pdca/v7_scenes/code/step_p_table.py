"""実験。観測専用 / READY通知不可 / 売買未使用。手順P: K36・K23 の線に、片側の止め・もみ合い・抜けた後の止められ方の列を足す(記録だけ。止める条件ではない)。
python -B step_p_table.py DIR 何本目 本数 秒 / python -B step_p_table.py DIR join"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


O = _load("v7stepo", HERE / "code/step_o_table.py")
L = O.L
B, S, read, np, pd, I, END = L.B, L.S, L.read, L.np, L.pd, L.I, L.END
DAY = dict(M15=96, H1=24, H4=6)                             # 24時間ぶんの本数(AI の仮の決め方)
GAP = 16
COLS = ["p_line_src", "p_tf", "p_px", "p_side_stops", "p_chop24", "p_chop24_ex", "p_far_before", "p_retest_held", "p_retest_fail", "p_break_age", "k36_p", "k36_p1", "k29_p", "k29_n_p"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順P の列(記録だけ。元の列は変えない。勝ち負けは計算していない)。16本・24時間・2回などの数字と決め方は AI の仮のもの。\n"
        "# p_line_src=調べた線: s2=k36_v_ep_s2 が選んだ線 / nearest=選んだ線が無い行は、4時間足ATR以内で一番新しい強い抜けが入る向きの水平の線のうち今の値段に一番近い物 / none=無い。\n"
        "# 帯=線の±3pips。元の側=抜ける前に値段が居た側。抜けの足=一番新しい強い5分足の抜けを含む、線の足。閉じた足だけ。\n"
        "# p_side_stops=数える範囲で抜けの足より前、ひげが帯に入り終値が元の側の足を、間16本以内で固まりにし、固まりの前後16本(抜けの足より前)に帯の反対側の終値が1本も無い固まりの数。\n"
        "# p_chop24=直前24時間ぶんの本数(15分足96・1時間足24・4時間足6)の足で、終値が帯の反対側へ移った回数。p_chop24_ex=抜けの足1本を除いて数えた数。\n"
        "# p_far_before=抜けの足より前の24時間ぶんで、終値が線から一番離れた幅÷抜けの直前の足のATR。\n"
        "# p_retest_held / fail=抜けの足の後、一度帯から離れてから、帯に触れた(か終値が元の側に入った)続く足を1回とする。終値が一度でも元の側(帯の外)なら fail、そうでなく最後の終値が抜けた側なら held。\n"
        "# p_break_age=抜けの足より後の、閉じた足の本数。k36_p=○: side_stops≥2・chop24_ex≤2・held≥1・fail=0 / まだ: 入る向きに抜けた線で held=0 / ほかは×。k36_p1 は side_stops≥1。\n"
        "# k29_p=k31_now_w3・K33・k36_p が○で、3つとも今の値段から4時間足ATRの0.25倍以内(k29_v_s2 の K36 を k36_p に替えた物)。k29_n_p=そのうち○で近い物の数。\n")


def pick(d, T, sg, r, near):
    """手順Oの絵と同じ「調べた線」。-> (元, tf, 山谷の足(off抜き), 値段) か None"""
    if r.k36v_px_s2 != "":
        tf = r.k36v_tf_s2; return "s2", tf, S.pivot_i(d, tf, r.k36v_bar_t_s2) - d.off.get(tf, 0), float(r.k36v_px_s2)
    n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1]); cand = []
    for k, tf in enumerate(("H4", "H1", "M15")):
        off = d.off.get(tf, 0); n = d.n_at(tf, T); h, l = d.arr[tf][1][off:n], d.arr[tf][2][off:n]; m = len(h); a = max(0, m - read.LEVEL_LOOK[tf]); w = read.WING[tf]
        for P, px in zip(read.pivots(d, tf), (h, l)):
            for q in sorted(P):
                i = q - off
                if a <= i and i + w <= m - 1:
                    dist = round(100 * abs(now - float(px[i])), 1)
                    if dist <= near + 1e-9: cand.append((dist, float(px[i]), k, len(cand), tf, i))
    for dist, lv, _k, _n, tf, i in sorted(cand):
        u, _z = latest(d, T, tf, i, lv)
        if u == sg: return "nearest", tf, i, lv
    return None


def latest(d, T, tf, i, lv):
    off = d.off.get(tf, 0); n5 = d.n_at("M5", T); a0 = max(d.n_at("M5", d.end[tf][off + i + read.WING[tf]]), 1)
    u = z = None
    for up in (1, -1):
        h = O.strong(d, n5, lv, up, a0)
        if h is not None and (z is None or h > z): u, z = up, h
    return u, z


def measure(d, T, sg, tf, px, z):
    off = d.off.get(tf, 0); n = d.n_at(tf, T); a = off + max(0, n - off - read.LEVEL_LOOK[tf]); _o, h, l, c = d.arr[tf]; Z = read.Z
    bk = min(O.tfbar(d, tf, z), n)                                       # 抜けの足がまだ閉じていなければ n
    side = sg * (c - px); inband = (l <= px + Z + 1e-9) & (h >= px - Z - 1e-9)
    # 片側だけの止め
    touch = [i for i in range(a, bk) if inband[i] and side[i] < 0]; grp = O.groups(touch); stops = []
    for g in sorted(set(grp)):
        m = [i for i, k in zip(touch, grp) if k == g]; lo, hi = max(a, m[0] - GAP), min(bk, m[-1] + GAP + 1)
        if not (side[lo:hi] > Z).any(): stops.append(m)
    # 直前24時間のまたぎ
    s24 = max(a, n - DAY[tf])
    def cross(idx):
        out = []; prev = 0
        for i in idx:
            s = 1 if side[i] > Z else -1 if side[i] < -Z else 0
            if s and prev and s != prev: out.append(i)
            prev = s or prev
        return out
    ch = cross(range(s24, n)); chx = cross([i for i in range(s24, n) if i != bk])
    pre = range(max(a, bk - DAY[tf]), bk); atr = float(d.X["atr"][tf][bk - 1 - off])
    far = max((abs(float(c[i]) - px) for i in pre), default=0.0) / atr
    # 抜けた後の戻り
    held, fail, away, ep = [], [], False, []
    def close(ep):
        if not ep: return
        if any(side[i] < -Z for i in ep): fail.append(ep[0])
        elif side[ep[-1]] > 0: held.append(ep[0])
    for i in range(bk + 1, n):
        t = bool(inband[i] or side[i] < -Z)
        if not t:
            close(ep); ep = []; away = True
        elif away: ep.append(i)
    close(ep)
    return dict(a=a, n=n, bk=bk, s24=s24, stops=stops, chop=ch, chop_ex=chx, far=far, held=held, fail=fail, age=max(n - 1 - bk, 0))


def answer(m, need):
    if len(m["stops"]) >= need and len(m["chop_ex"]) <= 2 and m["held"] and not m["fail"]: return "○"
    return "まだ" if not m["held"] else "×"


def add(d, r, mm):
    """r=45項目の行に手順Oの列を足した行、mm=手順M の列の行。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    o = {k: "" for k in COLS}; o.update(p_line_src="none", k36_p="×", k36_p1="×")
    got = pick(d, T, sg, r, near); dist = None
    if got:
        src, tf, i, px = got; u, z = latest(d, T, tf, i, px); assert u == sg, (r.id, u, sg)
        m = measure(d, T, sg, tf, px, z); dist = round(100 * abs(float(d.arr["M5"][3][d.n_at("M5", T) - 1]) - px), 1)
        o.update(p_line_src=src, p_tf=tf, p_px=round(px, 3), p_side_stops=len(m["stops"]), p_chop24=len(m["chop"]), p_chop24_ex=len(m["chop_ex"]), p_far_before=round(m["far"], 2),
                 p_retest_held=len(m["held"]), p_retest_fail=len(m["fail"]), p_break_age=m["age"], k36_p=answer(m, 2), k36_p1=answer(m, 1))
    lim = .25 * near + 1e-9
    a_ok = r.k31_now_w3 == "○" and float(mm.k31_dist_pips) <= lim
    b_ok = r.K33 == "○" and float(mm.neck_dist_pips) <= lim
    c_ok = o["k36_p"] == "○" and dist <= lim
    o["k29_n_p"] = int(a_ok) + int(b_ok) + int(c_ok); o["k29_p"] = I.yn(a_ok and b_ok and c_ok)
    return o


def sets():
    out = []
    for name, T, M in O.sets():
        p = HERE / f"tables/step_o_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        N = B.read_csv(p).drop(columns=["time_utc", "side", "K23", "K29", "K31", "K33", "K36", "k31_now"])
        A = T.merge(N, on="id", how="left"); assert list(A.id) == list(M.id)
        out.append((name, A, M))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "p_parts"; parts.mkdir(exist_ok=True)
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        S_ = {name: (list(A.itertuples()), list(M.itertuples())) for name, A, M in sets()}
        todo = [(name, i) for name, (A, M) in S_.items() for i in range(len(A))][k::n]
        if all(t in K for t in todo): print("part", k, "終わり済み"); raise SystemExit
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in K: continue
            if time.time() - start > budget: break
            K[(name, i)] = add(d, S_[name][0][i], S_[name][1][i])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        import gzip
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name, A, M in sets():
            R = pd.DataFrame([dict(id=r.id, time_utc=r.time_utc, side=r.side, K36=r.K36, k36_v_ep_s2=r.k36_v_ep_s2, K33=r.K33, **K[(name, i)]) for i, r in enumerate(A.itertuples())])
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_p_131.csv").write_text(text)
            else: (HERE / f"tables/step_p_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            print(f"== {name} 行 {len(R)} 線の元 {R.p_line_src.value_counts().to_dict()}")
            for c_ in ["k36_p", "k36_p1", "k29_p"]: print(" ", c_, R[c_].value_counts().to_dict())
            print("  k29 2つだけ", int((R.k29_n_p == 2).sum()), "| k36_p○の線の元", R[R.k36_p == "○"].p_line_src.value_counts().to_dict(), "| k36_p○ と s2 の答え", R[R.k36_p == "○"].k36_v_ep_s2.value_counts().to_dict())
            q = R[R.p_line_src != "none"]
            print("  線のある行", len(q), "side_stops 0/1/2以上", [int((pd.to_numeric(q.p_side_stops) == 0).sum()), int((pd.to_numeric(q.p_side_stops) == 1).sum()), int((pd.to_numeric(q.p_side_stops) >= 2).sum())],
                  "chop_ex≤2", int((pd.to_numeric(q.p_chop24_ex) <= 2).sum()), "held≥1", int((pd.to_numeric(q.p_retest_held) >= 1).sum()), "fail=0", int((pd.to_numeric(q.p_retest_fail) == 0).sum()), "age 0本", int((pd.to_numeric(q.p_break_age) == 0).sum()), "age中央", pd.to_numeric(q.p_break_age).median())
