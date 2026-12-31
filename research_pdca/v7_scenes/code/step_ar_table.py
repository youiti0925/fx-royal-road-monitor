"""実験。観測専用 / READY通知不可 / 売買未使用。手順AR: 手順AQ の列は全部そのまま。列 k36_v5 を足すだけ(K36 の答えの出し方。入る・見送るは決めない)。行は減らさない。勝ち負けは数えない。
数字と決め方は全部 AI の仮の決め方(見た絵に合わせて変えていない)。帯は v3a の帯。使うのはその時刻より前の閉じた足だけ。帯ごとの答え:
1. 戻って来た足=抜けの足より後で、1時間足の全体が帯(±3pips)の外(抜けた側)に出て、終値が帯の端からその足の1時間足ATR(14本)×LEAVE 以上離れた足が1本ある(=はっきり離れた)。
   その足より後で v3a と同じ条件(高値か安値が帯に入り、終値が抜けた側、前の足の終値が反対側の端+3pips を越えていない)を満たす一番新しい1時間足だけ。抜けの足そのものと離れる前の押しは数えない。無ければ「まだ」。
2. 割れた・×(抜け無し、または抜ける前の止めが2回未満)は v3a の決まりのまま(戻って来た足は 1 の足)。
3. またいだ回数=その時刻より前の1時間足120本で、終値が帯の上と下を入れ替わった回数(帯の中の終値は数えない)。MOMI 回以上なら「もみ合い」(×の帯は×のまま)。
4. 帯の幅(±3pips は入れない)が今の4時間足ATR×WIDE より大きければ「広い」(×の帯は×のまま。もみ合いを先に見る)。
5. ○=戻って来た足があり、手前から・手前半分で終値・抜けの後の行き来≦1・本数≦24 が全部そろう帯。そろわなければ「ゆるい○」(○に数えない)。
行の答え=帯の答えを ○→ゆるい○→まだ→割れた→もみ合い→広い→× の順で一番良い物。k36_v5_cross / k36_v5_width(pips) / k36_v5_width_atr / k36v5_* はその答えの帯(×の行は空)。
python -B step_ar_table.py part 名前 i n / merge"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7steparq", HERE / "code/step_aq_table.py")
O, G, S, read, np, pd, END, TAB, CACHE, Z, EPS = Q.O, Q.G, Q.S, Q.read, Q.np, Q.pd, Q.END, Q.TAB, Q.CACHE, Q.Z, Q.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ar")
LEAVE, MOMI, WIDE, CROSS_N = 1.0, 4, 1.0, 120
V5 = ("○", "ゆるい○", "まだ", "割れた", "もみ合い", "広い", "×")


def band_v5(d, T, sg, s, atr4):
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); lo, hi = s["lo"], s["hi"]
    bi = None if s["brk_t"] is None else int(np.searchsorted(d.end["H1"], s["brk_t"], "left"))
    inb = lambda x: (x >= lo - Z - EPS) & (x <= hi + Z + EPS)
    gone, kr, broke = None, None, False
    if bi is not None and bi + 1 < n1:
        a = bi + 1; atr = Q.atr_h1(d)[a:n1]
        out = (h[a:n1] < lo - Z - EPS) & (c[a:n1] <= lo - LEAVE * atr + EPS) if sg < 0 else (l[a:n1] > hi + Z + EPS) & (c[a:n1] >= hi + LEAVE * atr - EPS)
        if out.any():
            gone = a + int(np.flatnonzero(out)[0]); j = gone + 1
            if sg < 0: r = inb(h[j:n1]) & (c[j:n1] < lo - EPS) & (c[j - 1:n1 - 1] <= hi + Z + EPS)
            else: r = inb(l[j:n1]) & (c[j:n1] > hi + EPS) & (c[j - 1:n1 - 1] >= lo - Z - EPS)
            if r.any(): kr = j + int(np.flatnonzero(r)[-1])
        back = (c[a:n1] > hi + Z + EPS) if sg < 0 else (c[a:n1] < lo - Z - EPS)
        broke = bool(back[(0 if kr is None else kr + 1 - a):].any())
    wrong = (now > hi + Z + EPS) if sg < 0 else (now < lo - Z - EPS)
    base = "×" if bi is None or s["stops"] < 2 else "割れた" if broke or wrong else "○" if kr is not None else "まだ"
    x = c[max(0, n1 - CROSS_N):n1]; side = np.where(x > hi + EPS, 1, np.where(x < lo - EPS, -1, 0)); side = side[side != 0]
    cross = int((np.diff(side) != 0).sum()); watr = (hi - lo) * 100 / atr4
    z = Q.zone_cols(d, T, sg, dict(s, kr=kr), atr4)
    good = base == "○" and z["hold_from_near"] == "○" and z["hold_reject"] == "○" and z["cross_after"] <= 1 and z["hold_age_h1"] <= 24
    ans = "×" if base == "×" else "もみ合い" if cross >= MOMI else "広い" if watr > WIDE + EPS else base if base != "○" else "○" if good else "ゆるい○"
    return dict(ans=ans, base=base, gone=gone, kr=kr, cross=cross, width=round((hi - lo) * 100, 1), watr=round(watr, 2), z=z)


def read_all(d, T, sg):
    """-> (v4 の列, v5 の列, 帯の一覧(順は v3a、帯ごとの v5 は s["v5"]), v5 の代表の帯)"""
    o, L = Q.read_all(d, T, sg)
    atr4 = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
    for s in L: s["v5"] = band_v5(d, T, sg, s, atr4)
    rep = min(L, key=lambda s: (V5.index(s["v5"]["ans"]), s["dist_pips"], s["tf"] != "H4", s["lo"]), default=None)
    ans = rep["v5"]["ans"] if rep else "×"
    if ans == "×": rep = None
    v = None if rep is None else rep["v5"]; kt = lambda k: "" if k is None else str(d.end["H1"][k])[:16]
    new = dict(k36_v5=ans, k36_v5_cross="" if v is None else v["cross"], k36_v5_width="" if v is None else v["width"], k36_v5_width_atr="" if v is None else v["watr"],
               k36v5_tf="" if rep is None else rep["tf"], k36v5_lo="" if rep is None else round(rep["lo"], 3), k36v5_hi="" if rep is None else round(rep["hi"], 3),
               k36v5_gone_t="" if v is None else kt(v["gone"]), k36v5_stop_t="" if v is None else kt(v["kr"]))
    return o, new, L, rep


def source_table(name):
    return G.read_tab(TAB / ("step_aq_131.csv" if name == "131" else f"step_aq_{name}.csv.gz"))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        A = source_table(name); assert A.time_utc.max() < END; rows = []
        for k, r in enumerate(list(A.itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; o, new, _L, _r = read_all(d, T, sg)
            assert o["k36_v4"] == r.k36_v4, ("v4 が変わった", r.id)
            rows.append(dict(id=r.id, **new))
            if k % 150 == 0: assert read_all(O.cut(d, T), T, sg)[1] == new, ("先の足を使っている", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        counts = []
        for name, label in O.NAMES:
            A = source_table(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            V = pd.DataFrame(rows).set_index("id").loc[list(A.id)].reset_index(drop=True)
            R = pd.concat([A, V], axis=1); assert R[A.columns].equals(A) and len(R) == len(A)
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AR: 手順AQ の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_ar_131.csv").write_text(text)
            else: (TAB / f"step_ar_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for a in V5: add("k36_v5", a, R[R.k36_v5 == a])
            for a in ("○", "ゆるい○", "まだ", "割れた", "×"):
                for b in V5: add("k36_v4→v5", f"{a} → {b}", R[(R.k36_v4 == a) & (R.k36_v5 == b)])
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_ar_counts.csv", index=False); print(C.to_string(index=False))
