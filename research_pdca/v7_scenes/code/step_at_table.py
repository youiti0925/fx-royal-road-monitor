"""実験。観測専用 / READY通知不可 / 売買未使用。手順AT: 手順AS の列は全部そのまま。K36 の ○× の出し方の列を足すだけ(入る・見送るは決めない)。行は減らさない。勝ち負けは数えない。
数字と決め方は全部 AI の仮の決め方。使うのはその時刻より前の閉じた足だけ。
k36_v7=帯の答えの決め方は k36_v6 と同じ。行の答えに選ぶ帯だけを変える: 今の値段を含む帯(帯の下の端〜上の端。±3pips は足さない)か、値段の後ろ側(買いは下、売りは上)の帯のうち、一番近い物(近さの順は v6 と同じ)。値段の前にある帯は候補にしない。候補が無い行は「×(候補なし)」。
recross_after_break=k36_v7 の帯の強い抜けの足から今まで、1時間足の終値が帯の向こう側(抜ける前の側)へ越えた回数(帯の中の終値は数えない。抜けた側に戻ってまた越えたら2回)。抜けが無い行は空。答えには使わない。
k36_v7_pm3(係が足した記録の列)=「含む」を±3pips 込みにした時の k36_v7。
python -B step_at_table.py part 名前 i n / merge"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("v7stepats", HERE / "code/step_as_table.py")
O, G, S, read, np, pd, END, TAB, CACHE, Z, EPS = P.O, P.G, P.S, P.read, P.np, P.pd, P.END, P.TAB, P.CACHE, P.Z, P.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_at")
NONE = "×(候補なし)"
ANS = P.ANS + (NONE,)


def candidates(L, now, sg, margin=0.0):
    return [s for s in L if (now >= s["lo"] - margin - EPS if sg > 0 else now <= s["hi"] + margin + EPS)]


def recross(d, T, sg, lo, hi, bi):
    if bi is None: return ""
    x = d.arr["H1"][3][bi:d.n_at("H1", T)]; broken, n = True, 0
    for v in x:
        pre = v < lo - EPS if sg > 0 else v > hi + EPS
        if broken and pre: n, broken = n + 1, False
        elif (v > hi + EPS if sg > 0 else v < lo - EPS): broken = True
    return n


def read_all(d, T, sg):
    """-> (足す列, 帯の一覧(v6 の近い順), v7 の帯, single の帯, v6 の列)"""
    new6, L, _rep, single, _n5 = P.read_all(d, T, sg); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    C = candidates(L, now, sg); rep = C[0] if C else None; v = None if rep is None else rep["v6"]
    C3 = candidates(L, now, sg, Z); g = lambda k: "" if v is None else v[k]; kt = lambda k: "" if k is None else str(d.end["H1"][k])[:16]
    new = dict(k36_v7=NONE if v is None else v["ans"], recross_after_break="" if rep is None else recross(d, T, sg, rep["lo"], rep["hi"], v["bi"]),
               k36v7_tf="" if rep is None else rep["tf"], k36v7_lo="" if rep is None else round(rep["lo"], 3), k36v7_hi="" if rep is None else round(rep["hi"], 3),
               k36v7_cross=g("cross"), k36v7_cross_zone=g("cross_zone"), k36v7_cross_near=g("cross_near"), k36v7_dist_now_pips=g("dist_now"), k36v7_hold_age_h1=g("age"), k36v7_leave_pips=g("leave"),
               k36v7_width_atr=g("watr"), k36v7_brk_t="" if v is None or v["brk_t"] is None else str(v["brk_t"])[:16], k36v7_stop_t="" if v is None else kt(v["kr"]),
               k36_v7_pm3=C3[0]["v6"]["ans"] if C3 else NONE)
    return new, L, rep, single, new6


def source_table(name):
    A = G.read_tab(TAB / ("step_as_131.csv" if name == "131" else f"step_as_{name}.csv.gz"))
    return A[A.time_utc < END].reset_index(drop=True)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c); rows = []
        for k, r in enumerate(list(source_table(name).itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; new, _L, _a, _b, n6 = read_all(d, T, sg)
            assert n6["k36_v6"] == r.k36_v6, ("v6 が変わった", r.id)
            rows.append(dict(id=r.id, **new))
            if k % 150 == 0: assert read_all(O.cut(d, T), T, sg)[0] == new, ("先の足を使っている", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        counts, keys = [], []
        for name, label in O.NAMES:
            A = source_table(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            V = pd.DataFrame(rows).set_index("id").loc[list(A.id)].reset_index(drop=True)
            R = pd.concat([A, V], axis=1); assert R[A.columns].equals(A) and len(R) == len(A) and R.columns.is_unique
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AT: 手順AS の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_at_131.csv").write_text(text)
            else: (TAB / f"step_at_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for col in ("k36_v7", "k36_v7_pm3"):
                for a in ANS: add(col, a, R[R[col] == a])
            for a in P.ANS:
                for b in ANS: add("k36_v6→v7", f"{a} → {b}", R[(R.k36_v6 == a) & (R.k36_v7 == b)])
            add("k36_v6→v7", "変わった行", R[R.k36_v6 != R.k36_v7])
        pd.DataFrame(counts).to_csv(TAB / "step_at_counts.csv", index=False)
