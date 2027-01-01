"""実験。観測専用 / READY通知不可 / 売買未使用。手順AS: 手順AR の列は全部そのまま。K36 の答えの出し方の列を足すだけ(入る・見送るは決めない)。行は減らさない。勝ち負けは数えない。
数字と決め方は全部 AI の仮の決め方。帯は v3a の帯。使うのはその時刻より前の閉じた足だけ。
強い抜け: 候補は v3a の2つの決まり(5分足/1時間足4本)。抜ける前の側(帯±3pips の向こう)に終値がある1時間足が、その足より前にある物だけ。一番新しい「抜ける前の側の終値」が同じ候補は1回の抜けと見て、最初の足を使う(抜けた側から戻って跳ねた足は数え直さない)。
戻って止まった足: 手順AR と同じ(はっきり離れた後)。
k36_v6 の帯の答え: ×(抜け無し、または抜ける前の止め2回未満) → もみ合い(cross_zone≧4) → 広い(幅が4時間足ATRの1.0倍より大) → 割れた / まだ / ○(戻って止まった足がある)。
k36_v6s: k36_v6 の ○ のうち hold_from_near と hold_reject が両方○の物だけ○、他は「ゆるい○」。
行の答え: 今の値段に一番近い帯の答え(帯の中は0pips。同じなら帯の中心が近い方、4時間足、下の帯の順)。
cross=帯そのもの、cross_zone=帯の上下に今の1時間足ATR1つ分を足した高さを、前の120本の終値がまたいだ回数。cross_near(係が足した記録だけの列。答えには使わない)=帯を上下に ATR1つ分まで 1pip ずつずらした時の cross の一番多い数。
dist_now_pips=今の値段−帯の手前の端(抜けた側が＋、帯の中や向こうは 0 か −)。hold_age_h1=戻って止まった足の後の1時間足の本数。leave_pips=抜けの足から今まで、帯の手前の端から一番遠くまで行った pips。
k36_single=4時間足の帯のうち抜ける前の1時間足の止めが1回以下の物を「4時間足の山谷そのものが1回の止め」として帯にし、k36_v6 と同じ決まりで出した答え(一番近い帯。そういう帯が無い行は空)。k36_v6 には混ぜない。
python -B step_as_table.py part 名前 i n / merge"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


R_ = _load("v7stepasr", HERE / "code/step_ar_table.py")
Q = R_.Q
O, G, S, read, np, pd, END, TAB, CACHE, Z, EPS = R_.O, R_.G, R_.S, R_.read, R_.np, R_.pd, R_.END, R_.TAB, R_.CACHE, R_.Z, R_.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_as")
MOMI, WIDE, CROSS_N = R_.MOMI, R_.WIDE, R_.CROSS_N
ANS = ("○", "ゆるい○", "まだ", "割れた", "もみ合い", "広い", "×")


def break_v6(d, T, tf, lo, hi, first, sg):
    """-> (抜けの足の終わりの時刻, 決まりの名) か (None, "")。"""
    _o, _h, _l, c = d.arr["H1"]; n1 = d.n_at("H1", T); e1 = d.end["H1"]; edge = hi if sg > 0 else lo; conf = d.end[tf][first + read.WING[tf]]
    n5 = d.n_at("M5", T); o5, _h5, _l5, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]; a0 = max(d.n_at("M5", conf), 1); C = []
    if a0 < n5 - 1:
        op, cl = sg * o5, sg * c5; thr = sg * edge + read.BREAK_ATR * a5[a0:n5 - 1]
        for z in np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr)):
            z = a0 + int(z)
            if ((sg * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - EPS).any():
                C.append((int(np.searchsorted(e1, d.end["M5"][z], "left")), d.end["M5"][z], "5分足"))
    h0 = max(d.n_at("H1", conf), 1)
    if h0 < n1 - 3:
        b = sg * (c[h0 - 1:n1] - edge) > Z + EPS
        C += [(h0 + int(i), e1[h0 + int(i)], "1時間足4本") for i in np.flatnonzero(~b[:-4] & b[1:-3] & b[2:-2] & b[3:-1] & b[4:])]
    old = np.flatnonzero((c[:n1] < lo - Z - EPS) if sg > 0 else (c[:n1] > hi + Z + EPS))
    K = []
    for bi, t, by in C:
        k = int(np.searchsorted(old, bi, "left")) - 1
        if k >= 0: K.append((int(old[k]), bi, t, by))
    if not K: return None, ""
    last = max(x[0] for x in K); _L, _bi, t, by = min((x for x in K if x[0] == last), key=lambda x: (x[1], x[2]))
    return t, by


def count_cross(x, lo, hi):
    side = np.where(x > hi + EPS, 1, np.where(x < lo - EPS, -1, 0)); side = side[side != 0]
    return int((np.diff(side) != 0).sum())


def band_v6(d, T, sg, s, atr4, first, need_stops=True):
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); lo, hi = s["lo"], s["hi"]; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    t, by = break_v6(d, T, s["tf"], lo, hi, first, sg)
    bi = None if t is None else int(np.searchsorted(d.end["H1"], t, "left"))
    a = d.tf_a[s["tf"]]
    stops = Q.answer(d, T, s["tf"], lo, hi, a, sg, bi, 2)[1]
    v = R_.band_v5(d, T, sg, dict(s, brk_t=t, stops=stops if need_stops else max(stops, 2)), atr4)
    atr1 = float(Q.atr_h1(d)[n1 - 1]); x = c[max(0, n1 - CROSS_N):n1]
    zone = count_cross(x, lo - atr1, hi + atr1)
    near = max(count_cross(x, lo + k / 100, hi + k / 100) for k in range(-int(atr1 * 100), int(atr1 * 100) + 1))
    base = v["base"]; z = v["z"]; kr = v["kr"]
    ans = "×" if base == "×" else "もみ合い" if zone >= MOMI else "広い" if (hi - lo) * 100 / atr4 > WIDE + EPS else base
    ans_s = "ゆるい○" if ans == "○" and not (z["hold_from_near"] == "○" and z["hold_reject"] == "○") else ans
    leave = ""
    if bi is not None:
        if bi < n1: hh, ll = h[bi:n1], l[bi:n1]
        else:                                                                     # 抜けた5分足の1時間足がまだ閉じていない
            n5 = d.n_at("M5", T); i5 = int(np.searchsorted(d.end["M5"][:n5], t, "left")); hh, ll = d.arr["M5"][1][i5:n5], d.arr["M5"][2][i5:n5]
        leave = round(100 * (float(hh.max()) - hi if sg > 0 else lo - float(ll.min())), 1)
    return dict(ans=ans, ans_s=ans_s, base=base, brk_t=t, by=by, bi=bi, stops=stops, gone=v["gone"], kr=kr, cross=v["cross"], cross_zone=zone, cross_near=near, atr1=atr1,
                width=v["width"], watr=v["watr"], z=z, dist_now=round(100 * (now - hi if sg > 0 else lo - now), 1), age="" if kr is None else n1 - 1 - kr, leave=leave)


def read_all(d, T, sg):
    """-> (v6 の列, 帯の一覧(近い順、s["v6"] と 4時間足の止め1回以下は s["single"]), v6 の帯, single の帯, v5 の列)"""
    o, new5, L, rep5 = R_.read_all(d, T, sg); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    atr4 = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
    Zs = {tf: Q.A.zones(d, T, tf, look) for tf, look in (("H4", 60), ("H1", read.LEVEL_LOOK["H1"]))}
    d.tf_a = {tf: Zs[tf][1] for tf in Zs}
    for s in L:
        first = next(q for lo, hi, q in Zs[s["tf"]][0] if lo == s["lo"] and hi == s["hi"])
        s["v6"] = band_v6(d, T, sg, s, atr4, first)
        s["single"] = band_v6(d, T, sg, s, atr4, first, False) if s["tf"] == "H4" and s["v6"]["stops"] < 2 else None
    L = sorted(L, key=lambda s: (s["dist_pips"], abs((s["lo"] + s["hi"]) / 2 - now), s["tf"] != "H4", s["lo"]))
    rep = L[0] if L else None; single = next((s for s in L if s["single"] is not None), None)
    v = None if rep is None else rep["v6"]; kt = lambda k: "" if k is None else str(d.end["H1"][k])[:16]; g = lambda key: "" if v is None else v[key]
    new = dict(k36_v6=v["ans"] if v else "×", k36_v6s=v["ans_s"] if v else "×", k36_single="" if single is None else single["single"]["ans"],
               cross=g("cross"), cross_zone=g("cross_zone"), cross_near=g("cross_near"), dist_now_pips=g("dist_now"), hold_age_h1=g("age"), leave_pips=g("leave"),
               k36v6_tf="" if rep is None else rep["tf"], k36v6_lo="" if rep is None else round(rep["lo"], 3), k36v6_hi="" if rep is None else round(rep["hi"], 3),
               k36v6_width=g("width"), k36v6_width_atr=g("watr"), k36v6_stops=g("stops"), k36v6_brk_t="" if v is None or v["brk_t"] is None else str(v["brk_t"])[:16],
               k36v6_gone_t="" if v is None else kt(v["gone"]), k36v6_stop_t="" if v is None else kt(v["kr"]),
               k36v6_hold_from_near="" if v is None else v["z"]["hold_from_near"], k36v6_hold_reject="" if v is None else v["z"]["hold_reject"],
               k36single_lo="" if single is None else round(single["lo"], 3), k36single_hi="" if single is None else round(single["hi"], 3))
    return new, L, rep, single, new5


def source_table(name):
    return G.read_tab(TAB / ("step_ar_131.csv" if name == "131" else f"step_ar_{name}.csv.gz"))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        A = source_table(name); assert A.time_utc.max() < END and A.time_utc.min() >= "2022-02-11"; rows = []
        for k, r in enumerate(list(A.itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; new, _L, _a, _b, n5 = read_all(d, T, sg)
            assert n5["k36_v5"] == r.k36_v5, ("v5 が変わった", r.id)
            rows.append(dict(id=r.id, **new))
            if k % 150 == 0: assert read_all(O.cut(d, T), T, sg)[0] == new, ("先の足を使っている", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        counts = []
        for name, label in O.NAMES:
            A = source_table(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            V = pd.DataFrame(rows).set_index("id").loc[list(A.id)].reset_index(drop=True)
            R = pd.concat([A, V], axis=1); assert R[A.columns].equals(A) and len(R) == len(A) and R.columns.is_unique
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AS: 手順AR の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_as_131.csv").write_text(text)
            else: (TAB / f"step_as_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for col in ("k36_v6", "k36_v6s", "k36_single"):
                for a in ANS: add(col, a, R[R[col] == a])
            for a in ANS:
                for b in ANS: add("k36_v5→v6", f"{a} → {b}", R[(R.k36_v5 == a) & (R.k36_v6 == b)])
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_as_counts.csv", index=False)
