"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC(D41 K23): 使う線ごとに v6(手順AF)と同じ数え方で4条件を当てる。勝ち負けは計算しない。止める条件は足さない。行は減らさない。
線: a=場面の線(手順AF の値そのまま) / b=進む先の一番近い壁(K10 の決まり。日足・週足の山谷と1円のキリ番) / c1h・c4h=まだ終値で越えられていない1時間足・4時間足の山谷(手順AV) / cyen=先の1円のキリ番 /
d=役割が替わった線(K36 の k36_v7 の帯。抜けた時刻があり、割れた でない行だけ。値段は帯のまん中)。斜めの線は対象外のまま。
「今の値段」=時刻より前に閉じた最後の5分足の終値(入る値段がまだ無いので。AI の仮)。数える足=その線の足。日足・週足の山谷は4時間足、キリ番は1時間足(AI の仮)。
壁・利確の線は抜けていないので「今の抜け」=今の時刻(そこまでの全部を数える)。d は抜けた時刻が「今の抜け」(AI の仮)。
別の案の列: bc_bh1_*=壁を1時間足で数える / bc_dedge_*=役割の帯の手前の端(買いは上端・売りは下端)。bc_dnow_*=役割の線を今の時刻まで数える(絵 BC06 を見た後に足した。AI の仮)。この3つは「どれかの線」の答えに入れない。
python -B step_bc_table.py time | part 名前 i n | merge | check"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AF = _load("v7stepbcaf", HERE / "code/step_af_table.py")
AV = _load("v7stepbcav", HERE / "code/step_av_table.py")
S, read, np, pd, I, END, CACHE = AF.S, AF.read, AF.np, AF.pd, AF.I, AF.END, AF.CACHE
ST = AF.M.ST
TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bc")
LINES = ("a", "b", "c1h", "c4h", "cyen", "d")
ALT = ("bh1", "dedge", "dnow")
NAME = dict(a="場面の線", b="先の一番近い壁(K10)", c1h="利確の線の候補・1時間足の山谷(越えられていない)", c4h="利確の線の候補・4時間足の山谷(越えられていない)",
            cyen="利確の線の候補・1円のキリ番", d="役割が替わった線(K36)", bh1="別の案: 壁を1時間足で数える", dedge="別の案: 役割の帯の手前の端", dnow="別の案: 役割の線を今まで数える(抜けた後の行き来も入る)")
NAMES = ("halfyear", "2y_extra")
FIVE = np.timedelta64(5, "m")


def rows_of(name):
    A = AF.read_tab(TAB / f"step_af_{name}.csv.gz"); V = AF.read_tab(TAB / f"step_av_{name}.csv.gz")
    A = A[A.time_utc < END].reset_index(drop=True); V = V[V.time_utc < END].reset_index(drop=True)
    assert list(A.id) == list(V.id) and list(A.time_utc) == list(V.time_utc) and list(A.side) == list(V.side)
    return A, V


def wall(d, T, sg, now):
    """items の k10 と同じ選び方。入る値段の代わりに今の値段。-> (値段, 名前, 数える足)"""
    pool = [(sg * (m["px"] - now), m["px"], m["name"], "H4") for m in ST.dw_swings(d, T) if sg * (m["px"] - now) > 0]
    yen = float(np.floor(now + 1e-9) + 1 if sg > 0 else np.ceil(now - 1e-9) - 1)
    pool.append((sg * (yen - now), yen, "1円のキリ番", "H1"))
    _, p, nm, tf = min(pool, key=lambda q: (q[0], q[2]))
    return float(p), nm, tf


def lines_of(d, T, sg, role):
    """role=(k36v7_tf, lo, hi, brk_t, k36_v8)。-> {線: (tf, px, line_t か None, 呼び名)}"""
    now = AV.now_price(d, T); out = {}
    p, nm, tf = wall(d, T, sg, now); out["b"] = (tf, p, None, nm); out["bh1"] = ("H1", p, None, nm)
    for k, kind, tf in (("c1h", "t_h1_alive", "H1"), ("c4h", "t_h4", "H4")):
        x = AV.candidate(d, T, sg, kind)
        if x is not None: out[k] = (tf, x["px"], None, "越えられていない山谷")
    out["cyen"] = ("H1", float(np.floor(now + 1e-9) + 1 if sg > 0 else np.ceil(now - 1e-9) - 1), None, "1円のキリ番")
    rtf, lo, hi, brk, ans = role
    if brk and ans != "割れた":
        lo, hi, bt = float(lo), float(hi), np.datetime64(brk, "ns"); assert bt <= T
        out["d"] = (rtf, round((lo + hi) / 2, 4), bt, f"帯 {lo:.3f}〜{hi:.3f}"); out["dedge"] = (rtf, hi if sg > 0 else lo, bt, f"帯 {lo:.3f}〜{hi:.3f} の手前の端")
        out["dnow"] = (rtf, out["d"][1], None, f"帯 {lo:.3f}〜{hi:.3f}")
    return out


def score(d, T, tf, px, line_t, sg, memo=None):
    key = (tf, round(px, 4), line_t)
    if memo is not None and key in memo: return memo[key]
    cols, _, _ = AF.v6(d, T, tf, px, sg, T + FIVE if line_t is None else line_t)
    got = (tuple(cols[f"k23_c{n}"] for n in (1, 2, 3, 4)), cols["k23_stops"], cols["k23_breaks"])
    if memo is not None: memo[key] = got
    return got


def one(d, r, v):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; out = dict(id=r.id, time_utc=r.time_utc, side=r.side)
    L = lines_of(d, T, sg, (v.k36v7_tf, v.k36v7_lo, v.k36v7_hi, v.k36v7_brk_t, v.k36_v8))
    if r.k23_tf: L["a"] = (r.k23_tf, float(r.k23_px), np.datetime64(r.k23_line_t, "ns"), "場面の水平の線")
    memo = {}
    for k in LINES + ALT:
        cols = [f"bc_{k}_{c}" for c in ("px", "tf", "name", "c1", "c2", "c3", "c4", "n", "stops", "breaks")]
        if k not in L: out.update(dict.fromkeys(cols, "")); continue
        tf, px, lt, nm = L[k]; f, st, br = score(d, T, tf, px, lt, sg, memo)
        out.update(zip(cols, (round(px, 4), tf, nm) + f + (sum(x == "○" for x in f), st, br)))
    have = [k for k in LINES if out[f"bc_{k}_n"] != ""]
    full = [k for k in have if out[f"bc_{k}_n"] == 4]
    out["bc_K23_v6"] = r.K23
    out["bc_K23_old"] = r.K23_old
    out["bc_K23_a3"] = "対象外" if out["bc_a_n"] == "" else I.yn(out["bc_a_n"] >= 3)
    out["bc_K23_any4"] = I.yn(bool(full))
    out["bc_K23_any4_lines"] = "+".join(full)
    out["bc_K23_any4_noyen"] = I.yn(any(not (k == "cyen" or (k == "b" and out["bc_b_name"] == "1円のキリ番")) for k in full))
    out["bc_lines_n"] = len(have)
    return out


def load():
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; return read.prep(c)


def cut(d, T):
    """T までに閉じた足だけの写し(先の足を見ていない事の確かめ用)。"""
    arr = {t: tuple(x[:d.n_at(t, T)] for x in d.arr[t]) for t in d.arr}; end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}
    atr = {t: a[:max(0, d.n_at(t, T) - d.off.get(t, 0))] for t, a in d.X["atr"].items()}
    x = read.D(arr, end, atr); x.off = d.off; return x


def count_reasons():
    out = []
    T = {n: AF.read_tab(TAB / f"step_bc_{n}.csv.gz") for n in NAMES}; T["both"] = pd.concat(list(T.values()))
    for src, X in T.items():
        for k in LINES + ALT:
            q = X[X[f"bc_{k}_n"] != ""]; F = np.array([(q[f"bc_{k}_c{n}"] == "×").values for n in (1, 2, 3, 4)]).T
            n = (4 - F.sum(1)).astype(int); assert (n == q[f"bc_{k}_n"].astype(int).values).all()
            row = dict(source=src, line=k, name=NAME[k], rows=len(X), with_line=len(q), **{f"n{i}": int((n == i).sum()) for i in range(5)})
            for i in range(4):
                row[f"c{i + 1}_batsu"] = int(F[:, i].sum()); row[f"c{i + 1}_only"] = int((F[:, i] & (F.sum(1) == 1)).sum())
            pat = pd.Series(["+".join(str(i + 1) for i in range(4) if f[i]) for f in F if f.any()]).value_counts()
            row["top_batsu_sets"] = " / ".join(f"{a}:{b}" for a, b in pat.head(4).items())
            br = pd.to_numeric(q[f"bc_{k}_breaks"]); st = pd.to_numeric(q[f"bc_{k}_stops"])
            row.update(stops_median=float(st.median()), breaks_median=float(br.median()))
            out.append(row)
    C = pd.DataFrame(out); C.to_csv(TAB / "step_bc_reasons.csv", index=False)
    print(C[C.source == "both"].drop(columns=["name", "source"]).T.to_string(header=False))
    ans = []
    for src, X in T.items():
        for col in ("bc_K23_v6", "bc_K23_old", "bc_K23_a3", "bc_K23_any4", "bc_K23_any4_noyen"):
            ans.append(dict(source=src, column=col, rows=len(X), maru=int((X[col] == "○").sum()), batsu=int((X[col] == "×").sum()), other=int((~X[col].isin(["○", "×"])).sum())))
    P = pd.DataFrame(ans); P.to_csv(TAB / "step_bc_counts.csv", index=False); print(P.to_string(index=False))
    X = T["both"]; print("any4 の内訳(線の組)", X.bc_K23_any4_lines.value_counts().head(12).to_dict())
    print("any4 が○でその線が1本ごと", {k: int(X.bc_K23_any4_lines.str.split("+").apply(lambda l: k in l).sum()) for k in LINES})
    print("壁の種類", X.bc_b_name.value_counts().to_dict()); print("線の本数", X.bc_lines_n.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd in ("time", "part"):
        d = load()
        name, i, n = ("2y_extra", 0, 137) if cmd == "time" else (sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
        A, V = rows_of(name); rows = []; t0 = time.time()
        p = WORK / f"{name}_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() and cmd == "part" else []
        pairs = list(zip(A.itertuples(), V.itertuples()))[i::n]
        for r, v in pairs[len(done):]:
            done.append(one(d, r, v))
            if cmd == "part" and time.time() - t0 > 100: break
        if cmd == "part": p.write_bytes(pickle.dumps(done))
        print(name, i, len(done), "/", len(pairs), f"{time.time() - t0:.1f}秒")
    elif cmd == "merge":
        for name in NAMES:
            A, V = rows_of(name)
            rows = [x for p in sorted(WORK.glob(f"{name}_*of*.pkl")) for x in pickle.loads(p.read_bytes())]
            X = pd.DataFrame(rows).set_index("id").loc[list(A.id)].reset_index()
            assert len(X) == len(A) and X.id.is_unique
            for n in (1, 2, 3, 4):
                on = A.k23_tf != ""; assert (X[f"bc_a_c{n}"][on].values == A[f"k23_c{n}"][on].values).all(), "手順AF と違う"
            assert (X.bc_a_n[A.k23_tf != ""].astype(str).values == A.k23_n_ok[A.k23_tf != ""].values).all()
            for k, c in (("c1h", "t_h1_alive_px"), ("c4h", "t_h4_px")):
                assert ((pd.to_numeric(X[f"bc_{k}_px"], errors="coerce") - pd.to_numeric(V[c], errors="coerce")).abs().fillna(0) < 1e-3).all() and ((X[f"bc_{k}_px"] == "") == (V[c] == "")).all(), k
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BC。id と time_utc で他の項目の表と合わせる。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            (TAB / f"step_bc_{name}.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
            print(name, len(X), "場面の線は手順AFと全部同じ")
        count_reasons()
    else:
        d = load(); rng = np.random.default_rng(20270101); bad = []; n_done = 0
        for name in NAMES:
            A, V = rows_of(name); X = AF.read_tab(TAB / f"step_bc_{name}.csv.gz")
            for i in rng.choice(len(A), 15, replace=False):
                r = list(A.iloc[[i]].itertuples())[0]; v = list(V.iloc[[i]].itertuples())[0]
                T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; e = cut(d, T); assert all(x.max() <= T for x in e.end.values() if len(x))
                new7 = AV.U.A.read_all(e, T, sg)[0]; k8 = AV.U.read_all(e, T, sg)[0]["k36_v8"]
                io_ = __import__("io"); cols = ["k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t"]
                made = AF.read_tab(io_.StringIO(pd.DataFrame([{**{c: new7[c] for c in cols}, "k36_v8": k8}]).to_csv(index=False))).iloc[0]
                k36 = [c for c in cols + ["k36_v8"] if made[c] != getattr(v, c)]
                mv = type("V", (), {c: made[c] for c in cols + ["k36_v8"]})
                got = pd.DataFrame([one(e, r, mv)]); got = AF.read_tab(__import__("io").StringIO(got.to_csv(index=False)))
                want = X[X.id == r.id].reset_index(drop=True)
                diff = [c for c in want.columns if want[c].iat[0] != got[c].iat[0]]
                if diff or k36: bad.append((r.id, diff, k36))
                n_done += 1
        print("足を時刻で切って作り直した行", n_done, "違う行", bad)
