"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC の2回目(D41 K23): 反転回数の数え方。勝ち負けは計算しない。止める条件は足さない。行は減らさない。前の bc_ の列は全部そのまま。
止めの固まり=v6 と同じ6時間のまとめ(ただし v6 の通り抜けの決まりは使わず、全部の触れをまとめる)。数える固まり=来る前と離れた後の終値が帯の外で線の同じ側にあり、
その両方で線から ATR×k 以上離れた事がある(ATR は数える足の、固まりの最初の触れの足の値)。来る前・離れた後を見る範囲=終値が線の反対側へ抜けるまで、または前・次の固まりまで(k=0.5 と 1.0。AI の仮)。
最後の固まりで、今の時刻までに k まで離れても抜けてもいない物は数えず「途中」。
抜け: 数え始めの足は v6 と同じ。その足が帯の中の時は、その前で最後に帯の外にあった側を「元の側」にする(AI の仮)。2時間で1つは同じ。
役割の線(d)は今の時刻まで数える。抜けた時刻までの形は bc2_dbrk_*(別の案)。bh1・dedge も別の案で、「どれかの線」の答えに入れない。
python -B step_bc2_table.py part 名前 i n / merge / check"""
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


B = _load("v7stepbc2b", HERE / "code/step_bc_table.py")
AF, AV, read, np, pd, I, TAB, END = B.AF, B.AV, B.read, B.np, B.pd, B.I, B.TAB, B.END
AT = AF.AT
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bc2")
LINES = ("a", "b", "c1h", "c4h", "cyen", "d")
ALT = ("bh1", "dedge", "dbrk")
KS = (("k05", .5), ("k10", 1.0))


def lines2(d, T, sg, r, v):
    """-> {線: (tf, px, line_t か None, 呼び名)}。d と dedge は今まで数える。"""
    L = B.lines_of(d, T, sg, (v.k36v7_tf, v.k36v7_lo, v.k36v7_hi, v.k36v7_brk_t, v.k36_v8))
    if r.k23_tf: L["a"] = (r.k23_tf, float(r.k23_px), np.datetime64(r.k23_line_t, "ns"), "場面の水平の線")
    L.pop("dnow", None)
    if "d" in L:
        L["dbrk"] = L["d"]; L["d"] = L["d"][:2] + (None, L["d"][3]); L["dedge"] = L["dedge"][:2] + (None, L["dedge"][3])
    return L


def measure(d, T, tf, px, sg, line_t):
    """-> dict(clusters=[{first,last,touches,why{k}}], breaks, flips, old_breaks, C)"""
    C = AT.count(d, T, tf, px, sg, T + B.FIVE if line_t is None else line_t); a, n, to = C["a"], C["n"], C["to"]
    cl = d.arr[tf][3]; base = max(0, a - read.LEVEL_LOOK[tf]); x = cl[base:n] - px
    side = np.where(x > read.Z, 1, np.where(x < -read.Z, -1, 0)); dist = np.abs(x); w = AF.W6[tf]
    groups = []
    for i, s in C["touches"]:
        if i >= to: continue
        if not groups or i - groups[-1][0][0] > w: groups.append([])
        groups[-1].append((i, s))

    def reach(seg_side, seg_dist):
        """近い方から並んだ足。-> (最初に帯の外に出た側, その側の一番遠い幅, 反対側へ抜けたか)"""
        nz = np.flatnonzero(seg_side != 0)
        if not len(nz): return 0, 0.0, False
        s = seg_side[nz[0]]; opp = np.flatnonzero(seg_side == -s); end = opp[0] if len(opp) else len(seg_side)
        return int(s), float(seg_dist[:end][seg_side[:end] == s].max()), bool(len(opp))
    clusters = []
    for j, g in enumerate(groups):
        f, l = g[0][0], g[-1][0]; lo = groups[j - 1][-1][0] + 1 if j else base; hi = groups[j + 1][0][0] if j + 1 < len(groups) else n
        pre, dpre, _ = reach(side[lo - base:f - base][::-1], dist[lo - base:f - base][::-1])
        post, dpost, crossed = reach(side[l + 1 - base:hi - base], dist[l + 1 - base:hi - base])
        atr = float(d.X["atr"][tf][max(0, f - d.off.get(tf, 0))]); last = j == len(groups) - 1
        why = {}
        for key, k in KS:
            need = k * atr - 1e-9
            if pre and post == -pre: why[key] = "通"
            elif not pre or dpre < need: why[key] = "浅前"
            elif post == pre and dpost >= need: why[key] = ""
            elif last and not crossed: why[key] = "途中"
            elif crossed: why[key] = "通"
            else: why[key] = "浅後"
        clusters.append(dict(first=f, last=l, touches=g, why=why, pre=pre, post=post, dpre=dpre / atr, dpost=dpost / atr))
    # 抜け: 数え始めは v6 と同じ
    per = AF.PERH[tf]

    def keep(i, s):
        y = cl[i:min(i + max(int(per), 1), to)] - px; return not bool((s * y < -read.Z).any())
    st = [i for i, s in C["touches"] if i < to and keep(i, s)]
    frm = st[0] - 1 if st else a

    def flips(prev):
        got = []
        for i in range(max(frm, base), to):
            s = side[i - base]
            if s:
                if prev and s != prev: got.append((i, int(s)))
                prev = s
        return got

    def nclus(got):
        start, k, num = None, 0, {}
        for i, _ in got:
            if start is None or i - start > int(2 * per): k += 1; start = i
            num[i] = k
        return k, num
    back = side[:max(0, frm - base)]; back = back[back != 0]
    inside = frm >= base and side[frm - base] == 0
    new = flips(int(back[-1]) if inside and len(back) else 0)
    breaks, num = nclus(new)
    return dict(C=C, clusters=clusters, breaks=breaks, flip_no=num, old_breaks=nclus(flips(0))[0], frm=frm)


def score2(d, T, tf, px, line_t, sg, memo):
    key = (tf, round(px, 4), line_t)
    if key not in memo:
        m = measure(d, T, tf, px, sg, line_t); q = I.score4(d, T, tf, px)
        o = dict(c1=I.yn(q["f"][0]), c3=I.yn(q["f"][2]), breaks=m["breaks"], c4=I.yn(m["breaks"] < 3), breaks_changed=int(m["breaks"] != m["old_breaks"]))
        for k, _ in KS:
            s = sum(c["why"][k] == "" for c in m["clusters"])
            o[f"stops_{k}"] = s; o[f"c2_{k}"] = I.yn(s >= 3); o[f"mid_{k}"] = "途中" if m["clusters"] and m["clusters"][-1]["why"][k] == "途中" else ""
            o[f"n_{k}"] = sum([q["f"][0], s >= 3, q["f"][2], m["breaks"] < 3])
        memo[key] = o
    return memo[key]


COLS = ["c1", "c3", "breaks", "c4", "breaks_changed"] + [f"{c}_{k}" for k, _ in KS for c in ("stops", "c2", "mid", "n")]


def one(d, r, v):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; out = dict(id=r.id)
    L = lines2(d, T, sg, r, v); memo = {}
    for k in LINES + ALT:
        o = score2(d, T, *L[k][:3], sg, memo) if k in L else None
        out.update({f"bc2_{k}_{c}": "" if o is None else o[c] for c in COLS})
    for key, _ in KS:
        have = [k for k in LINES if k in L]; full = [k for k in have if out[f"bc2_{k}_n_{key}"] == 4]
        yen = B.wall(d, T, sg, AV.now_price(d, T))[1] == "1円のキリ番"
        out[f"bc2_K23_v_{key}"] = "対象外" if "a" not in L else I.yn(out[f"bc2_a_n_{key}"] == 4)
        out[f"bc2_K23_a3_{key}"] = "対象外" if "a" not in L else I.yn(out[f"bc2_a_n_{key}"] >= 3)
        out[f"bc2_K23_any4_{key}"] = I.yn(bool(full)); out[f"bc2_K23_any4_lines_{key}"] = "+".join(full)
        out[f"bc2_K23_any4_noyen_{key}"] = I.yn(any(not (k == "cyen" or (k == "b" and yen)) for k in full))
    return out


def report():
    X = pd.concat([AF.read_tab(TAB / f"step_bc2_{n}.csv.gz").assign(source=n) for n in B.NAMES], ignore_index=True)
    rows = []
    for src, q0 in list(X.groupby("source")) + [("both", X)]:
        for k in LINES + ALT:
            q = q0[q0[f"bc2_{k}_c1"] != ""]
            old = {"d": "dnow", "dbrk": "d"}.get(k, k)
            row = dict(source=src, line=k, with_line=len(q), old_column=f"bc_{old}", old_maru=int((q0[f"bc_{old}_n"] == "4").sum()),
                       breaks_changed=int((q[f"bc2_{k}_breaks_changed"] == "1").sum()), old_c2=int((q[f"bc_{old}_c2"] == "○").sum()), old_c4=int((q[f"bc_{old}_c4"] == "○").sum()), new_c4=int((q[f"bc2_{k}_c4"] == "○").sum()))
            for key, _ in KS:
                row[f"maru_{key}"] = int((q[f"bc2_{k}_n_{key}"] == "4").sum()); row[f"c2_{key}"] = int((q[f"bc2_{k}_c2_{key}"] == "○").sum()); row[f"mid_{key}"] = int((q[f"bc2_{k}_mid_{key}"] == "途中").sum())
            rows.append(row)
    R = pd.DataFrame(rows); R.to_csv(TAB / "step_bc2_lines.csv", index=False)
    print(R[R.source == "both"].drop(columns="source").set_index("line").T.to_string())
    ans = []
    for src, q in list(X.groupby("source")) + [("both", X)]:
        for name, old, new in (("場面の線4つ全部", "bc_K23_v6", "bc2_K23_v"), ("a3", "bc_K23_a3", "bc2_K23_a3"), ("any4", "bc_K23_any4", "bc2_K23_any4"), ("any4_noyen", "bc_K23_any4_noyen", "bc2_K23_any4_noyen")):
            ans.append(dict(source=src, answer=name, rows=len(q), old=int((q[old] == "○").sum()), new_k05=int((q[f"{new}_k05"] == "○").sum()), new_k10=int((q[f"{new}_k10"] == "○").sum())))
    P = pd.DataFrame(ans); P.to_csv(TAB / "step_bc2_counts.csv", index=False); print(P.to_string(index=False))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "part":
        d = B.load(); name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); A, V = B.rows_of(name)
        p = WORK / f"{name}_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else []
        pairs = list(zip(A.itertuples(), V.itertuples()))[i::n]; t0 = time.time()
        for r, v in pairs[len(done):]:
            done.append(one(d, r, v))
            if time.time() - t0 > 100: break
        p.write_bytes(pickle.dumps(done)); print(name, i, len(done), "/", len(pairs), f"{time.time() - t0:.1f}秒")
    elif cmd == "merge":
        for name in B.NAMES:
            Old = AF.read_tab(TAB / f"step_bc_{name}.csv.gz")
            rows = [x for p in sorted(WORK.glob(f"{name}_*of*.pkl")) for x in pickle.loads(p.read_bytes())]
            N = AF.read_tab(io.StringIO(pd.DataFrame(rows).set_index("id").loc[list(Old.id)].reset_index().to_csv(index=False)))
            X = pd.concat([Old, N.drop(columns="id")], axis=1); assert list(Old.id) == list(N.id) and X[Old.columns].equals(Old)
            for k in ("a", "b", "c1h", "c4h", "cyen"):
                assert (X[f"bc_{k}_c1"] == X[f"bc2_{k}_c1"]).all() and (X[f"bc_{k}_c3"] == X[f"bc2_{k}_c3"]).all(), k
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BC の2回目。bc_ の列は1回目のまま、bc2_ の列が2回目。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            (TAB / f"step_bc2_{name}.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
            print(name, len(X), "列", len(X.columns))
        report()
    else:
        d = B.load(); rng = np.random.default_rng(20270102); bad = []; done = 0
        for name in B.NAMES:
            A, V = B.rows_of(name); X = AF.read_tab(TAB / f"step_bc2_{name}.csv.gz")
            for i in rng.choice(len(A), 15, replace=False):
                r = list(A.iloc[[i]].itertuples())[0]; v = list(V.iloc[[i]].itertuples())[0]
                T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; e = B.cut(d, T); assert all(x.max() <= T for x in e.end.values() if len(x))
                new7 = AV.U.A.read_all(e, T, sg)[0]; k8 = AV.U.read_all(e, T, sg)[0]["k36_v8"]
                cols = ["k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t"]
                made = AF.read_tab(io.StringIO(pd.DataFrame([{**{c: new7[c] for c in cols}, "k36_v8": k8}]).to_csv(index=False))).iloc[0]
                mv = type("V", (), {c: made[c] for c in cols + ["k36_v8"]})
                got = AF.read_tab(io.StringIO(pd.DataFrame([one(e, r, mv)]).to_csv(index=False))); want = X[X.id == r.id].reset_index(drop=True)
                diff = [c for c in got.columns if want[c].iat[0] != got[c].iat[0]]
                if diff: bad.append((r.id, diff))
                done += 1
        print("足を時刻で切って作り直した行", done, "違う行", bad)
