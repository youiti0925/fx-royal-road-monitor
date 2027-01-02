"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC の5回目(D41 K23): ひげの除き方だけ直した列。勝ち負けは計算しない。行は減らさない。前の列は全部そのまま。数字は全部 AI の仮。
除くのは「一瞬のひげ」の止めだけ: 触れた組の触れが1件で、帯に届いた(または越えた)足が最初の足1本だけ(その1本前の足も帯に届いていない)、その足の終値が元の側の帯の外に戻り、
通り過ぎた幅が その1本前の足の ATR(線の足)×1.0(nowick1)または ×0.5(nowick05)を超える。2本以上かけて付けた山谷は除かない。
both=除いた後に bc4 と同じ sep ×2.0 でまとめる。n=4条件の○の数(止めは both、抜けは bc3 の breaks_all)。
python -B step_bc5_table.py part 名前 i n / merge / check 名前"""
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


T4 = _load("v7stepbc5t4", HERE / "code/step_bc4_table.py")
T3, N, B, AF, AV, read, np, pd, I, TAB, LINES, KS = T4.T3, T4.N, T4.B, T4.AF, T4.AV, T4.read, T4.np, T4.pd, T4.I, T4.TAB, T4.LINES, T4.KS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bc5")
WS = (("1", 1.0), ("05", 0.5))


def instant(d, tf, px, C, x, mult):
    """一瞬のひげか。"""
    if len(x["touches"]) != 1: return False
    _, h, l, c = d.arr[tf]; f, s = x["first"], x["pre"]
    reach = lambda i: (l[i] <= px + read.Z) if s > 0 else (h[i] >= px - read.Z)
    if not s * (c[f] - px) > read.Z or (f > 0 and reach(f - 1)) or (f + 1 < C["n"] and reach(f + 1)): return False
    over = (px - l[f]) if s > 0 else (h[f] - px)
    return bool(over > mult * d.X["atr"][tf][max(0, f - 1 - d.off.get(tf, 0))])


def count5(d, T, tf, px, line_t, sg, stf):
    m = N.measure(d, T, tf, px, sg, line_t); C = m["C"]; q = I.score4(d, T, tf, px); ball, _ = T3.breaks_all(d, tf, px, C); o, info = {}, {}
    for k, _ in KS:
        ok = [c for c in m["clusters"] if c["why"][k] == ""]
        for name, mult in WS:
            drop = [c for c in ok if instant(d, tf, px, C, c, mult)]; now = [c for c in ok if c not in drop]
            g = T4.merge_sep(d, tf, px, now, stf, 2.0)
            o[f"stops_nowick{name}_{k}"] = len(now); o[f"stops_both{name}_{k}"] = len(g); o[f"n_{name}_{k}"] = sum([q["f"][0], len(g) >= 3, q["f"][2], ball < 3])
            info[(name, k)] = (g, drop)
    return o, info


COLS = [f"{c}{n}_{k}" for k, _ in KS for n, _ in WS for c in ("stops_nowick", "stops_both", "n_")]


def one(d, r, v):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; out = dict(id=r.id); L = N.lines2(d, T, sg, r, v); memo = {}
    for k in LINES:
        o = None
        if k in L:
            tf, px, lt = L[k][:3]; stf = L["a"][0] if "a" in L else tf; key = (tf, round(px, 4), lt, stf)
            if key not in memo: memo[key] = count5(d, T, tf, px, lt, sg, stf)[0]
            o = memo[key]
        out.update({f"bc5_{k}_{c}": "" if o is None else o[c] for c in COLS})
    yen = B.wall(d, T, sg, AV.now_price(d, T))[1] == "1円のキリ番"
    for name, _ in WS:
        for key, _ in KS:
            t = f"{name}_{key}"; full = [k for k in LINES if k in L and out[f"bc5_{k}_n_{t}"] == 4]
            out[f"bc5_K23_v_{t}"] = "対象外" if "a" not in L else I.yn(out[f"bc5_a_n_{t}"] == 4)
            out[f"bc5_K23_a3_{t}"] = "対象外" if "a" not in L else I.yn(out[f"bc5_a_n_{t}"] >= 3)
            out[f"bc5_K23_any4_{t}"] = I.yn(bool(full)); out[f"bc5_K23_any4_lines_{t}"] = "+".join(full)
            out[f"bc5_K23_any4_noyen_{t}"] = I.yn(any(not (k == "cyen" or (k == "b" and yen)) for k in full))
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
            Old = AF.read_tab(TAB / f"step_bc4_{name}.csv.gz")
            W = pd.DataFrame([x for p in sorted(WORK.glob(f"{name}_*of*.pkl")) for x in pickle.loads(p.read_bytes())]).set_index("id").loc[list(Old.id)].reset_index()
            W = AF.read_tab(io.StringIO(W.to_csv(index=False))); X = pd.concat([Old, W.drop(columns="id")], axis=1)
            assert list(Old.id) == list(W.id) and X[Old.columns].equals(Old)
            for k in LINES:
                q = X[X[f"bc2_{k}_c1"] != ""]
                for key, _ in KS:
                    s = q[f"bc2_{k}_stops_{key}"].astype(int); a = q[f"bc5_{k}_stops_nowick1_{key}"].astype(int); b = q[f"bc5_{k}_stops_nowick05_{key}"].astype(int)
                    assert (b <= a).all() and (a <= s).all() and (q[f"bc5_{k}_stops_both1_{key}"].astype(int) <= a).all()
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BC の5回目。前の列はそのまま、bc5_ が5回目。数字は AI の仮。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            (TAB / f"step_bc5_{name}.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0)); Xs.append(X); print(name, len(X), len(X.columns))
        X = pd.concat(Xs, ignore_index=True); yes = lambda c: int((X[c] == "○").sum())
        for key, _ in KS:
            for label, old in (("v", "bc3_K23_v_all"), ("a3", "bc3_K23_a3_all"), ("any4", "bc3_K23_any4_all"), ("any4_noyen", "bc3_K23_any4_noyen_all")):
                ans.append(dict(k=key, answer=label, before=yes(f"{old}_{key}"), bc4_x20=yes(f"bc4_K23_{label}_20_{key}"), wick1=yes(f"bc5_K23_{label}_1_{key}"), wick05=yes(f"bc5_K23_{label}_05_{key}")))
            for k in LINES:
                q = X[X[f"bc2_{k}_c1"] != ""]; cnt = lambda c: int((q[c] == "4").sum()); g3 = lambda c: int((q[c].astype(int) >= 3).sum())
                rows.append(dict(k=key, line=k, before=cnt(f"bc3_{k}_n_all_{key}"), bc4_x20=cnt(f"bc4_{k}_n_20_{key}"), wick1=cnt(f"bc5_{k}_n_1_{key}"), wick05=cnt(f"bc5_{k}_n_05_{key}"),
                                 stops3_before=g3(f"bc2_{k}_stops_{key}"), stops3_nowick1=g3(f"bc5_{k}_stops_nowick1_{key}"), stops3_nowick05=g3(f"bc5_{k}_stops_nowick05_{key}"), stops3_both1=g3(f"bc5_{k}_stops_both1_{key}")))
        P, R = pd.DataFrame(ans), pd.DataFrame(rows); P.to_csv(TAB / "step_bc5_counts.csv", index=False); R.to_csv(TAB / "step_bc5_lines.csv", index=False); print(P.to_string(index=False)); print(R.to_string(index=False))
    else:
        d = B.load(); rng = np.random.default_rng(20270105); bad = []; done = 0; name = sys.argv[2]
        A, V = B.rows_of(name); X = AF.read_tab(TAB / f"step_bc5_{name}.csv.gz")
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
