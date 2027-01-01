"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC の4回目(D41 K23): 止めの数え方の小さい追加。勝ち負けは計算しない。止める条件は足さない。行は減らさない。前の列は全部そのまま。数字は全部 AI の仮。
stops_sepM: 数えた止め(bc2 の k=0.5/1.0)を時刻順に見て、前の止めの最後の足より後、次の止めの最初の足より前の終値が、線から 場面の線の足のATR×M 以上離れていれば別の1回、無ければ同じ1回(M=1.5/2.0/3.0)。
  ATR は前の止めの最初の足の時刻の値。場面の線が無い行は、その線の足の ATR。離れる側はどちらでもよい。
stops_sepown20: 同じ数え方で、ATR をその線の足にした別の案(M=2.0)。
stops_nowick: ひげが線を通り過ぎた幅(bc3 の over)が その線の足の ATR×1.0 を超えた止めを除く。
stops_bothM: 先に nowick で除き、残りを sepM でまとめる。n_M=4条件の○の数(止めは bothM、抜けは bc3 の breaks_all)。
python -B step_bc4_table.py part 名前 i n / merge / check 名前"""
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


T3 = _load("v7stepbc4t3", HERE / "code/step_bc3_table.py")
N, B, AF, AV, read, np, pd, I, TAB = T3.N, T3.B, T3.AF, T3.AV, T3.read, T3.np, T3.pd, T3.I, T3.TAB
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bc4")
LINES, KS = T3.LINES, T3.KS
MS = (("15", 1.5), ("20", 2.0), ("30", 3.0))
WICK = 1.0


def atr_at(d, tf, t_end):
    return float(d.X["atr"][tf][max(0, d.n_at(tf, t_end) - 1 - d.off.get(tf, 0))])


def merge_sep(d, tf, px, stops, stf, m):
    """-> 別の止めの組の list(各組は cluster の list)。"""
    cl = d.arr[tf][3]; out = []
    for c in stops:
        if out:
            p = out[-1][-1]; gap = np.abs(cl[p["last"] + 1:c["first"]] - px)
            if not (len(gap) and gap.max() >= m * atr_at(d, stf, d.end[tf][p["first"]]) - 1e-9):
                out[-1].append(c); continue
        out.append([c])
    return out


def count4(d, T, tf, px, line_t, sg, stf):
    m = N.measure(d, T, tf, px, sg, line_t); C = m["C"]; q = I.score4(d, T, tf, px); ball, _ = T3.breaks_all(d, tf, px, C); o, info = {}, dict(m=m, ball=ball)
    for k, _ in KS:
        ok = [c for c in m["clusters"] if c["why"][k] == ""]
        now = [c for c in ok if T3.overshoot(d, tf, px, C, c) <= WICK]
        o[f"stops_nowick_{k}"] = len(now)
        for name, mult in MS:
            o[f"stops_sep{name}_{k}"] = len(merge_sep(d, tf, px, ok, stf, mult))
            g = merge_sep(d, tf, px, now, stf, mult); o[f"stops_both{name}_{k}"] = len(g); info[(name, k)] = g
            o[f"n_{name}_{k}"] = sum([q["f"][0], len(g) >= 3, q["f"][2], ball < 3])
        o[f"stops_sepown20_{k}"] = len(merge_sep(d, tf, px, ok, tf, 2.0))
        info[("drop", k)] = [c for c in ok if c not in now]
    return o, info


COLS = [f"{c}_{k}" for k, _ in KS for c in ["stops_nowick", "stops_sepown20"] + [f"{x}{n}" for n, _ in MS for x in ("stops_sep", "stops_both", "n_")]]
COLS = [c.replace("n__", "n_") for c in COLS]


def one(d, r, v):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; out = dict(id=r.id); L = N.lines2(d, T, sg, r, v); memo = {}
    for k in LINES:
        o = None
        if k in L:
            tf, px, lt = L[k][:3]; stf = L["a"][0] if "a" in L else tf; key = (tf, round(px, 4), lt, stf)
            if key not in memo: memo[key] = count4(d, T, tf, px, lt, sg, stf)[0]
            o = memo[key]
        out.update({f"bc4_{k}_{c}": "" if o is None else o[c] for c in COLS})
    yen = B.wall(d, T, sg, AV.now_price(d, T))[1] == "1円のキリ番"
    for name, _ in MS:
        for key, _ in KS:
            t = f"{name}_{key}"; full = [k for k in LINES if k in L and out[f"bc4_{k}_n_{t}"] == 4]
            out[f"bc4_K23_v_{t}"] = "対象外" if "a" not in L else I.yn(out[f"bc4_a_n_{t}"] == 4)
            out[f"bc4_K23_a3_{t}"] = "対象外" if "a" not in L else I.yn(out[f"bc4_a_n_{t}"] >= 3)
            out[f"bc4_K23_any4_{t}"] = I.yn(bool(full)); out[f"bc4_K23_any4_lines_{t}"] = "+".join(full)
            out[f"bc4_K23_any4_noyen_{t}"] = I.yn(any(not (k == "cyen" or (k == "b" and yen)) for k in full))
    return out


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "part":
        t0 = time.time(); name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); A, V = B.rows_of(name)
        p = WORK / f"{name}_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else []
        pairs = list(zip(A.itertuples(), V.itertuples()))[i::n]
        if len(done) < len(pairs):
            d = B.load()
            for r, v in pairs[len(done):]:
                done.append(one(d, r, v))
                if time.time() - t0 > 55: break
            p.write_bytes(pickle.dumps(done))
        print(name, i, len(done), "/", len(pairs))
    elif cmd == "merge":
        Xs, ans, rows = [], [], []
        for name in B.NAMES:
            Old = AF.read_tab(TAB / f"step_bc3_{name}.csv.gz")
            W = pd.DataFrame([x for p in sorted(WORK.glob(f"{name}_*of*.pkl")) for x in pickle.loads(p.read_bytes())]).set_index("id").loc[list(Old.id)].reset_index()
            W = AF.read_tab(io.StringIO(W.to_csv(index=False))); X = pd.concat([Old, W.drop(columns="id")], axis=1)
            assert list(Old.id) == list(W.id) and X[Old.columns].equals(Old)
            for k in LINES:
                q = X[X[f"bc2_{k}_c1"] != ""]
                for key, _ in KS:
                    s = q[f"bc2_{k}_stops_{key}"].astype(int)
                    assert all((q[f"bc4_{k}_stops_{c}_{key}"].astype(int) <= s).all() for c in ("nowick", "sep15", "sep20", "sep30", "both20"))
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BC の4回目。前の列はそのまま、bc4_ が4回目。数字は AI の仮。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            (TAB / f"step_bc4_{name}.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0)); Xs.append(X); print(name, len(X), len(X.columns))
        X = pd.concat(Xs, ignore_index=True); yes = lambda c: int((X[c] == "○").sum())
        for key, _ in KS:
            for label, old in (("v", "bc3_K23_v_all"), ("a3", "bc3_K23_a3_all"), ("any4", "bc3_K23_any4_all"), ("any4_noyen", "bc3_K23_any4_noyen_all")):
                ans.append(dict(k=key, answer=label, before=yes(f"{old}_{key}"), **{f"x{n}": yes(f"bc4_K23_{label}_{n}_{key}") for n, _ in MS}))
            for k in LINES:
                q = X[X[f"bc2_{k}_c1"] != ""]; cnt = lambda c: int((q[c] == "4").sum()); g3 = lambda c: int((q[c].astype(int) >= 3).sum())
                rows.append(dict(k=key, line=k, before=cnt(f"bc3_{k}_n_all_{key}"), **{f"x{n}": cnt(f"bc4_{k}_n_{n}_{key}") for n, _ in MS}, stops3_before=g3(f"bc2_{k}_stops_{key}"),
                                 stops3_nowick=g3(f"bc4_{k}_stops_nowick_{key}"), stops3_sep20=g3(f"bc4_{k}_stops_sep20_{key}"), stops3_sepown20=g3(f"bc4_{k}_stops_sepown20_{key}"), stops3_both20=g3(f"bc4_{k}_stops_both20_{key}")))
        P, R = pd.DataFrame(ans), pd.DataFrame(rows); P.to_csv(TAB / "step_bc4_counts.csv", index=False); R.to_csv(TAB / "step_bc4_lines.csv", index=False); print(P.to_string(index=False)); print(R.to_string(index=False))
    else:
        d = B.load(); rng = np.random.default_rng(20270104); bad = []; done = 0; name = sys.argv[2]
        A, V = B.rows_of(name); X = AF.read_tab(TAB / f"step_bc4_{name}.csv.gz")
        for i in rng.choice(len(A), 15, replace=False):
            r = list(A.iloc[[i]].itertuples())[0]; v = list(V.iloc[[i]].itertuples())[0]
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; e = B.cut(d, T); assert all(x.max() <= T for x in e.end.values() if len(x))
            new7 = AV.U.A.read_all(e, T, sg)[0]; k8 = AV.U.read_all(e, T, sg)[0]["k36_v8"]; cols = ["k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t"]
            made = AF.read_tab(io.StringIO(pd.DataFrame([{**{c: new7[c] for c in cols}, "k36_v8": k8}]).to_csv(index=False))).iloc[0]
            mv = type("V", (), {c: made[c] for c in cols + ["k36_v8"]})
            got = AF.read_tab(io.StringIO(pd.DataFrame([one(e, r, mv)]).to_csv(index=False))); want = X[X.id == r.id].reset_index(drop=True)
            diff = [c for c in got.columns if want[c].iat[0] != got[c].iat[0]]
            if diff: bad.append((r.id, diff))
            done += 1
        print(name, "足を時刻で切って作り直した行", done, "違う行", bad)
