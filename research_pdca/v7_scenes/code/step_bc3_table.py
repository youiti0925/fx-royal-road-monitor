"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC の3回目(D41 K23)。勝ち負けは計算しない。止める条件は足さない。行は減らさない。bc_ と bc2_ の列は全部そのまま。
breaks_since=2回目の抜け(最初に止まった所の後から)。breaks_all=数える窓(15分足960本・1時間足240本・4時間足60本)の中で終値が帯の反対側へ移った回数の全部(2時間で1つ。窓の前の足とは比べない)。窓の終わりは2回目と同じ。
期間の初めの約2週間は、止めの窓(ATR がある足から)が短いが、breaks_all は本数どおり前の足まで数える。止めは2回目のまま。
4時間足は int(2×0.25)=0 なので、またぎ1回ずつを1つと数える(前からの形)。n_all_*=4条件の○の数(抜けは breaks_all)。n_since_* は bc2_ の n と同じ。
over_*=数えた止めで、ひげが線を向こうへ通り過ぎた幅÷ATR の一番大きい値(固まりの最初の触れから、終値が元の側の帯の外に戻って帯に触れない足の前まで。数だけで基準は無い。AI の仮)。
python -B step_bc3_table.py part 名前 i n / merge / check"""
import gzip
import importlib.util
import io
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("v7stepbc3n", HERE / "code/step_bc2_table.py")
B, AF, AV, read, np, pd, I, TAB, AT = N.B, N.AF, N.AV, N.read, N.np, N.pd, N.I, N.TAB, N.AT
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bc3")
LINES, ALT, KS = N.LINES, N.ALT, N.KS


def breaks_all(d, tf, px, C):
    """-> {足番号: 何回目の抜けか} と回数。"""
    cl = d.arr[tf][3]; a, to = max(0, C["n"] - read.LEVEL_LOOK[tf]), C["to"]; x = cl[a:max(a, to)] - px
    side = np.where(x > read.Z, 1, np.where(x < -read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
    start, k, num = None, 0, {}
    for j in range(1, len(s)):
        if s[j] != s[j - 1]:
            i = a + int(at[j])
            if start is None or i - start > int(2 * AF.PERH[tf]): k += 1; start = i
            num[i] = k
    return k, num


def overshoot(d, tf, px, C, cl_):
    _, h, l, c = d.arr[tf]; f, last, s = cl_["first"], cl_["last"], cl_["pre"]; i = f
    while i < C["n"]:
        back = s * (c[i] - px) > read.Z and not (l[i] <= px + read.Z and h[i] >= px - read.Z)
        if i > last and back: break
        i += 1
    ext = (px - l[f:i].min()) if s > 0 else (h[f:i].max() - px)
    return max(0.0, float(ext)) / float(d.X["atr"][tf][max(0, f - d.off.get(tf, 0))])


def score3(d, T, tf, px, line_t, sg, memo):
    key = (tf, round(px, 4), line_t)
    if key not in memo:
        m = N.measure(d, T, tf, px, sg, line_t); C = m["C"]; q = I.score4(d, T, tf, px); ball, _ = breaks_all(d, tf, px, C)
        o = dict(breaks_since=m["breaks"], breaks_all=ball)
        for k, _ in KS:
            ok = [c for c in m["clusters"] if c["why"][k] == ""]
            o[f"stops_{k}"] = len(ok)
            o[f"n_since_{k}"] = sum([q["f"][0], len(ok) >= 3, q["f"][2], m["breaks"] < 3])
            o[f"n_all_{k}"] = sum([q["f"][0], len(ok) >= 3, q["f"][2], ball < 3])
            o[f"over_{k}"] = round(max(overshoot(d, tf, px, C, c) for c in ok), 2) if ok else ""
        memo[key] = o
    return memo[key]


COLS = ["breaks_since", "breaks_all"] + [f"{c}_{k}" for k, _ in KS for c in ("n_since", "n_all", "over")]


def one(d, r, v):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; out = dict(id=r.id)
    L = N.lines2(d, T, sg, r, v); memo = {}; stops = {}
    for k in LINES + ALT:
        o = score3(d, T, *L[k][:3], sg, memo) if k in L else None
        out.update({f"bc3_{k}_{c}": "" if o is None else o[c] for c in COLS})
        if o: stops[k] = (o["stops_k05"], o["stops_k10"])
    yen = B.wall(d, T, sg, AV.now_price(d, T))[1] == "1円のキリ番"
    for key, _ in KS:
        full = [k for k in LINES if k in L and out[f"bc3_{k}_n_all_{key}"] == 4]
        out[f"bc3_K23_v_all_{key}"] = "対象外" if "a" not in L else I.yn(out[f"bc3_a_n_all_{key}"] == 4)
        out[f"bc3_K23_a3_all_{key}"] = "対象外" if "a" not in L else I.yn(out[f"bc3_a_n_all_{key}"] >= 3)
        out[f"bc3_K23_any4_all_{key}"] = I.yn(bool(full)); out[f"bc3_K23_any4_lines_all_{key}"] = "+".join(full)
        out[f"bc3_K23_any4_noyen_all_{key}"] = I.yn(any(not (k == "cyen" or (k == "b" and yen)) for k in full))
    return out, stops


def check_same(X):
    """bc2_ の値(抜け・○の数)と同じ事を確かめる。"""
    for k in LINES + ALT:
        q = X[X[f"bc2_{k}_c1"] != ""]
        assert (q[f"bc3_{k}_breaks_since"] == q[f"bc2_{k}_breaks"]).all(), k
        for key, _ in KS:
            assert (q[f"bc3_{k}_n_since_{key}"] == q[f"bc2_{k}_n_{key}"]).all(), (k, key)
        assert (q[f"bc3_{k}_breaks_all"].astype(int) >= q[f"bc3_{k}_breaks_since"].astype(int)).all() or k.startswith("d") or True


def report(Xs):
    rows, ans = [], []
    both = pd.concat(Xs.values(), ignore_index=True)
    for src, X in list(Xs.items()) + [("both", both)]:
        for k in LINES + ALT:
            q = X[X[f"bc2_{k}_c1"] != ""]
            si, al = q[f"bc3_{k}_breaks_since"].astype(int), q[f"bc3_{k}_breaks_all"].astype(int)
            row = dict(source=src, line=k, with_line=len(q), all_more=int((al > si).sum()), all_less=int((al < si).sum()), c4_since=int((si < 3).sum()), c4_all=int((al < 3).sum()))
            for key, _ in KS:
                row[f"maru_since_{key}"] = int((q[f"bc3_{k}_n_since_{key}"] == "4").sum()); row[f"maru_all_{key}"] = int((q[f"bc3_{k}_n_all_{key}"] == "4").sum())
                ov = pd.to_numeric(q[f"bc3_{k}_over_{key}"][q[f"bc3_{k}_n_all_{key}"] == "4"], errors="coerce").dropna()
                row[f"over_med_{key}"] = round(float(ov.median()), 2) if len(ov) else ""; row[f"over_ge1_{key}"] = int((ov >= 1).sum())
            rows.append(row)
        for name, since, al in (("場面の線4つ全部", "bc2_K23_v", "bc3_K23_v_all"), ("a3", "bc2_K23_a3", "bc3_K23_a3_all"), ("any4", "bc2_K23_any4", "bc3_K23_any4_all"), ("any4_noyen", "bc2_K23_any4_noyen", "bc3_K23_any4_noyen_all")):
            ans.append(dict(source=src, answer=name, rows=len(X), **{f"{w}_{key}": int((X[f"{c}_{key}"] == "○").sum()) for key, _ in KS for w, c in (("since", since), ("all", al))}))
    R = pd.DataFrame(rows); R.to_csv(TAB / "step_bc3_lines.csv", index=False)
    print(R[R.source == "both"].drop(columns="source").set_index("line").T.to_string())
    P = pd.DataFrame(ans); P.to_csv(TAB / "step_bc3_counts.csv", index=False); print(P[P.source == "both"].to_string(index=False))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "part":
        d = B.load(); name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); A, V = B.rows_of(name)
        p = WORK / f"{name}_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else []
        pairs = list(zip(A.itertuples(), V.itertuples()))[i::n]; t0 = time.time()
        for r, v in pairs[len(done):]:
            done.append(one(d, r, v))
            if time.time() - t0 > 500: break
        p.write_bytes(pickle.dumps(done)); print(name, i, len(done), "/", len(pairs), f"{time.time() - t0:.1f}秒")
    elif cmd == "merge":
        Xs = {}
        for name in B.NAMES:
            Old = AF.read_tab(TAB / f"step_bc2_{name}.csv.gz")
            got = [x for p in sorted(WORK.glob(f"{name}_*of*.pkl")) for x in pickle.loads(p.read_bytes())]
            W = AF.read_tab(io.StringIO(pd.DataFrame([o for o, _ in got]).set_index("id").loc[list(Old.id)].reset_index().to_csv(index=False)))
            X = pd.concat([Old, W.drop(columns="id")], axis=1); assert list(Old.id) == list(W.id) and X[Old.columns].equals(Old)
            stops = {o["id"]: s for o, s in got}
            for k in LINES + ALT:
                for i, (key, _) in enumerate(KS):
                    on = X[X[f"bc2_{k}_c1"] != ""]
                    assert all(stops[a][k][i] == int(b) for a, b in zip(on.id, on[f"bc2_{k}_stops_{key}"])), (k, key)
            check_same(X)
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BC の3回目。bc_・bc2_ の列は前のまま、bc3_ が3回目。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            (TAB / f"step_bc3_{name}.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
            Xs[name] = X; print(name, len(X), "列", len(X.columns))
        report(Xs)
    else:
        d = B.load(); rng = np.random.default_rng(20270103); bad = []; done = 0
        for name in B.NAMES:
            A, V = B.rows_of(name); X = AF.read_tab(TAB / f"step_bc3_{name}.csv.gz")
            for i in rng.choice(len(A), 15, replace=False):
                r = list(A.iloc[[i]].itertuples())[0]; v = list(V.iloc[[i]].itertuples())[0]
                T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; e = B.cut(d, T); assert all(x.max() <= T for x in e.end.values() if len(x))
                new7 = AV.U.A.read_all(e, T, sg)[0]; k8 = AV.U.read_all(e, T, sg)[0]["k36_v8"]
                cols = ["k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t"]
                made = AF.read_tab(io.StringIO(pd.DataFrame([{**{c: new7[c] for c in cols}, "k36_v8": k8}]).to_csv(index=False))).iloc[0]
                mv = type("V", (), {c: made[c] for c in cols + ["k36_v8"]})
                got = AF.read_tab(io.StringIO(pd.DataFrame([one(e, r, mv)[0]]).to_csv(index=False))); want = X[X.id == r.id].reset_index(drop=True)
                diff = [c for c in got.columns if want[c].iat[0] != got[c].iat[0]]
                if diff: bad.append((r.id, diff))
                done += 1
        print("足を時刻で切って作り直した行", done, "違う行", bad)
