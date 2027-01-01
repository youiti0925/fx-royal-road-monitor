"""実験。観測専用 / READY通知不可 / 売買未使用。手順AU: 手順AT の列は全部そのまま。K36 の ○× の出し方の列を足すだけ(入る・見送るは決めない)。行は減らさない。勝ち負けは数えない。
数字と決め方は全部 AI の仮の決め方。使うのはその時刻より前の閉じた足だけ。
k36_v8=k36_v7 の答えが○の時、今の値段が行の答えの帯から 1時間足ATR1つ以内(帯の中は0)なら「○」、それより離れていれば「○(離れた)」。他の答えは k36_v7 のまま。
k36_v7_w200=4時間足の山谷を探す窓を直近60本から200本に変えただけの k36_v7(1時間足の窓240本と他の決まりは同じ)。k36_v8_w200=それを k36_v8 と同じ分け方にした物。
flip_mid_120=直近120本の1時間足の終値が、行の答えの帯(k36_v7 の帯)のまん中の値段を上→下・下→上に行き来した回数(ちょうどまん中の終値は数えない)。flip_mid_120_w200=同じ数を w200 の帯で(係が足した列)。どちらも答えには使わない。
python -B step_au_table.py part 名前 i n / merge"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("v7stepaut", HERE / "code/step_at_table.py")
P = A.P; Q = P.Q
O, G, S, read, np, pd, END, TAB, CACHE, Z, EPS = A.O, A.G, A.S, A.read, A.np, A.pd, A.END, A.TAB, A.CACHE, A.Z, A.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_au")
NONE, FAR = A.NONE, "○(離れた)"
ANS = ("○", FAR) + A.ANS[1:]


def bands(d, T, sg, look4):
    """4時間足の窓を look4 本にした帯の一覧(近い順)。帯ごとの答えは手順AS の band_v6。"""
    now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); atr4 = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
    Zs = {tf: Q.A.zones(d, T, tf, look) for tf, look in (("H4", look4), ("H1", read.LEVEL_LOOK["H1"]))}
    d.tf_a = {tf: Zs[tf][1] for tf in Zs}; L = []
    for tf in ("H4", "H1"):
        for lo, hi, first in Zs[tf][0]:
            dist = 100 * max(lo - now, now - hi, 0.0)
            if dist > atr4 + EPS: continue
            s = dict(tf=tf, lo=lo, hi=hi, dist_pips=dist, a=Zs[tf][1]); s["v6"] = P.band_v6(d, T, sg, s, atr4, first); L.append(s)
    L.sort(key=lambda s: (s["dist_pips"], abs((s["lo"] + s["hi"]) / 2 - now), s["tf"] != "H4", s["lo"]))
    return L


def split(ans, s, now):
    if ans != "○": return ans
    return "○" if 100 * max(s["lo"] - now, now - s["hi"], 0.0) <= 100 * s["v6"]["atr1"] + EPS else FAR


def flips(d, T, s):
    if s is None: return ""
    n1 = d.n_at("H1", T); x = d.arr["H1"][3][max(0, n1 - 120):n1]; mid = (s["lo"] + s["hi"]) / 2
    side = np.sign(np.where(np.abs(x - mid) <= EPS, 0.0, x - mid)); side = side[side != 0]
    return int((np.diff(side) != 0).sum())


def read_all(d, T, sg):
    """-> (足す列, v7 の帯の一覧, v7 の帯, single, w200 の帯の一覧, w200 の帯, v6 の列, v7 の列)"""
    new7, L, rep, single, new6 = A.read_all(d, T, sg); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    for s in L: s["a"] = d.tf_a[s["tf"]]
    W = bands(d, T, sg, 200); C = A.candidates(W, now, sg); w = C[0] if C else None; v = None if w is None else w["v6"]
    ans7 = NONE if v is None else v["ans"]; g = lambda k: "" if v is None else v[k]
    new = dict(k36_v8=split(new7["k36_v7"], rep, now), k36_v7_w200=ans7, k36_v8_w200=split(ans7, w, now), flip_mid_120=flips(d, T, rep), flip_mid_120_w200=flips(d, T, w),
               k36w200_tf="" if w is None else w["tf"], k36w200_lo="" if w is None else round(w["lo"], 3), k36w200_hi="" if w is None else round(w["hi"], 3),
               k36w200_dist_now_pips=g("dist_now"), k36w200_hold_age_h1=g("age"), k36w200_cross=g("cross"), k36w200_cross_zone=g("cross_zone"), k36w200_width_atr=g("watr"),
               k36w200_brk_t="" if v is None or v["brk_t"] is None else str(v["brk_t"])[:16])
    return new, L, rep, single, W, w, new6, new7


def source_table(name):
    X = G.read_tab(TAB / ("step_at_131.csv" if name == "131" else f"step_at_{name}.csv.gz"))
    return X[X.time_utc < END].reset_index(drop=True)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c); rows = []
        for k, r in enumerate(list(source_table(name).itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; new, *_x, n7 = read_all(d, T, sg)
            assert n7["k36_v7"] == r.k36_v7, ("v7 が変わった", r.id)
            rows.append(dict(id=r.id, **new))
            if k % 150 == 0:
                assert read_all(O.cut(d, T), T, sg)[0] == new, ("先の足を使っている", r.id)
                now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); C = A.candidates(bands(d, T, sg, 60), now, sg)      # 窓60本で作り直すと v7 と同じ
                assert (C[0]["v6"]["ans"] if C else NONE) == r.k36_v7, ("窓60本が v7 と違う", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        counts = []
        for name, label in O.NAMES:
            X = source_table(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            V = pd.DataFrame(rows).set_index("id").loc[list(X.id)].reset_index(drop=True)
            R = pd.concat([X, V], axis=1); assert R[X.columns].equals(X) and len(R) == len(X) and R.columns.is_unique
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AU: 手順AT の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_au_131.csv").write_text(text)
            else: (TAB / f"step_au_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for col in ("k36_v8", "k36_v7_w200", "k36_v8_w200"):
                for a in ANS: add(col, a, R[R[col] == a])
            for col in ("k36_v8", "k36_v8_w200"):
                for a in A.ANS:
                    for b in ANS: add(f"k36_v7→{col[4:]}", f"{a} → {b}", R[(R.k36_v7 == a) & (R[col] == b)])
                add(f"k36_v7→{col[4:]}", "変わった行", R[R.k36_v7 != R[col]])
            add("k36_v7→v7_w200", "変わった行", R[R.k36_v7 != R.k36_v7_w200])
        pd.DataFrame(counts).to_csv(TAB / "step_au_counts.csv", index=False)
