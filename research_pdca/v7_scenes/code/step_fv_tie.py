"""実験・観測専用。勝ち負けは読まない。手順FV: read.pivots が落とす同じ値段の山谷(1時間足・4時間足)を足した時に、項目の材料が変わる行を数える。
元のファイルは変えない(このプログラムの中で read.pivots を差し替える)。1段目 = 流れの列(全部の足)と、落ちた山谷の確定から10日の主+重ねの行の材料。
python3 -B code/step_fv_tie.py run 秒(途中を保存) / report"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fv")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("fv_db", "step_db_tri.py"); np, pd = A.np, A.pd
_m1, _c, d0 = A.A.load(); read = A.CY.read; assert str(_m1.t.max()) < "2024-02-01"
d1 = read.D(d0.arr, d0.end, d0.X["atr"]); d1.off = d0.off; ORIG = read.pivots          # read.prep は同じ物を返すので、覚えを持たない別の入れ物を作る
assert d1 is not d0 and d1.memo is not d0.memo


def dropped(d, tf):
    """check_pivot_tie_by_designer と同じ決め方。-> [(+1 山/-1 谷, 足, 確定した時刻, 値段)]"""
    w = read.WING[tf]; end = np.asarray(d.end[tf], "datetime64[ns]"); P = ORIG(d, tf); out = []
    for s, (sg, x) in enumerate(((1, d.arr[tf][1]), (-1, d.arr[tf][2]))):
        v = sg * np.asarray(x, float); S = set(P[s])
        for j in range(w, len(v) - w):
            if v[j] >= v[j - w:j].max() and v[j] >= v[j + 1:j + w + 1].max() and v[j - w:j].max() == v[j] and j not in S and not any(q in S and v[q] == v[j] for q in range(j - w, j + w + 1)):
                out.append((sg, j, end[j + w], sg * v[j]))
    return out


MISS = {tf: dropped(d0, tf) for tf in ("H1", "H4")}


def patched(d, tf):
    H, L = ORIG(d, tf)
    if d is not d1 or tf not in MISS: return H, L
    return H | {j for s, j, _t, _p in MISS[tf] if s > 0}, L | {j for s, j, _t, _p in MISS[tf] if s < 0}


read.pivots = patched
assert all(len(patched(d1, tf)[0] - patched(d0, tf)[0]) + len(patched(d1, tf)[1] - patched(d0, tf)[1]) == len(MISS[tf]) > 0 for tf in MISS), "差し替えが効いていない"
v6h = read.v6h


def line_of_side(c, tf, up, n, N, alive):
    """v6h.line_of_side と同じ決まり。違いは ATR を足の番号に合わせるだけ(1時間足・4時間足は ATR の列が前の足の分だけ短い。元のままだと番号がはみ出る)。"""
    def f():
        o, h, l, cl = c.arr[tf]; sign = 1 if up else -1
        px = h if up else l; y = sign * px; yc = sign * cl
        L = v6h.local(c, tf, up); L = L[(L >= n - N) & (L <= n - 3)]
        if len(L) < 4: return None
        tol = .25 * float(c.X["atr"][tf][n - 1 - c.off.get(tf, 0)])
        s = int(L[np.argmax(y[L])]); best = None
        for e in L:
            e = int(e)
            if abs(e - s) < 20: continue
            a, b = min(s, e), max(s, e); sl = (y[b] - y[a]) / (b - a); touches = []
            for i in L[(L >= a + 4) & (L <= b - 4)]:
                if abs(y[i] - (y[a] + sl * (i - a))) <= tol and (not touches or i - touches[-1] >= 4): touches.append(int(i))
            if len(touches) < 2: continue
            z = n if alive else b + 1
            if (yc[a:z] > y[a] + sl * (np.arange(a, z) - a) + .001).any(): continue
            key = (abs(sl), len(touches), b)
            if best is None or key > best[0]: best = (key, (a, float(px[a]), b, float(sign * sl), touches))
        return None if best is None else best[1]
    return c.m(("sl", tf, up, n, N, alive), f)


v6h.line_of_side = line_of_side
K40 = _load("fv_bs", "step_bs_k40.py")
assert K40.read is read or hasattr(K40.read, "pivots")
K40.read.pivots = patched


def norm(x):
    if isinstance(x, dict): return {k: norm(v) for k, v in sorted(x.items(), key=lambda q: str(q[0]))}
    if isinstance(x, (list, tuple)): return [norm(v) for v in x]
    if isinstance(x, set): return sorted(norm(v) for v in x)
    if isinstance(x, np.ndarray): return norm(x.tolist())
    if isinstance(x, (np.floating, float)): return round(float(x), 6)
    if isinstance(x, (np.integer,)): return int(x)
    return str(x) if not isinstance(x, (int, str, type(None), bool)) else x


# 材料の名前 -> (関数, その材料を使いうる項目)
FUNCS = {f"波の端と戻りの帯 {tf}": (lambda d, T, tf=tf: read.wave_big(d, tf, T), "K09 K31 K40") for tf in ("H1", "H4")}
FUNCS.update({f"形と崩れ {tf}": (lambda d, T, tf=tf: read.shape_info(d, T, tf), "K07 K13 K15 K27") for tf in ("H1", "H4")})
FUNCS.update({f"上の足の山谷 {tf}": (lambda d, T, tf=tf: read.upper_swings(d, T, tf), "K23 K40 K10") for tf in ("H1", "H4")})
FUNCS["水平の線"] = (lambda d, T: read.levels(d, T, raw=True), "K10 K23 K22")
FUNCS["4時間足の線"] = (lambda d, T: K40.h4_px(d, T), "K40 K09")
for tf in ("H1", "H4"):
    FUNCS[f"斜めの線 {tf}"] = (lambda d, T, tf=tf: read.slants(d, T, tf), "K17 K18 K22 K23")
    FUNCS[f"首の線 {tf}"] = (lambda d, T, tf=tf: read.necks(d, T, tf), "K22 K25")
    FUNCS[f"型 {tf}"] = (lambda d, T, tf=tf: read.pattern(d, T, tf), "K25 K17")


def series():
    out = {}
    for tf in ("H1", "H4"):
        for nm, f in (("流れ", lambda d: read.flow_series(d, tf)),) + ((("押さえた流れ", lambda d: read.h4_held(d)),) if tf == "H4" else ()):
            a, b = f(d0), f(d1); diff = np.flatnonzero(a[0] != b[0])
            out[f"{nm} {tf}"] = [str(d0.end[tf][j])[:16] for j in diff]
    return out


def rows():
    B = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False); B = B[B["組_合わせ"].isin(["主", "重ね"])]
    times = [(t, tf) for tf, v in MISS.items() for _s, _j, t, _p in v]; out = []
    for r in B.to_dict("records"):
        T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        near = [(t, tf) for t, tf in times if t <= T <= t + np.timedelta64(10, "D")]
        if near: out.append((r, T, near))
    return out, len(B)


def run(budget):
    WORK.mkdir(parents=True, exist_ok=True); p = WORK / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, total = rows(); t0 = last = time.time()
    TF = pd.read_csv(TAB / "step_bm_items.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")["tf"].to_dict()
    TF.update({k + "_cf": v for k, v in pd.read_csv(TAB / "step_db_tri_both.csv.gz", comment="#", dtype=str).set_index("id")["tf"].to_dict().items()})
    assert all(r["id"] in TF for r, _T, _n in R), "足の分からない行"
    for r, T, near in R:
        if r["id"] in done: continue
        if time.time() - t0 > float(budget): break
        diff = []
        for nm, (f, items) in FUNCS.items():
            if nm.split()[0] in ("斜めの線", "首の線", "型") and nm.split()[1] != {"1時間足": "H1", "4時間足": "H4"}.get(TF[r["id"]], TF[r["id"]]): continue          # 場面の足の線だけ
            if norm(f(d0, T)) != norm(f(d1, T)): diff.append(nm)
        done[r["id"]] = diff
        if time.time() - last > 15: p.write_bytes(pickle.dumps(done)); last = time.time(); print(len(done), "/", len(R), flush=True)
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def report():
    import collections
    done = pickle.loads((WORK / "run.pkl").read_bytes()); R, total = rows(); S = series()
    print("落ちた山谷", {tf: len(v) for tf, v in MISS.items()}, "主+重ね", total, "確定から10日の行", len(R), "調べた", len(done))
    print("流れの列が変わる足", {k: (len(v), v[:3], v[-1:]) for k, v in S.items()})
    c = collections.Counter(n for v in done.values() for n in v); print("材料が変わる行", sum(bool(v) for v in done.values()), dict(c))


WANT = "K07 K09 K10 K13 K14 K15 K17 K18 K22 K23 K25 K27 K31 K40".split()


def items(budget):
    """2段目: 同じ行で read_data を作り直し、項目の関数(items.py の今の物)の答えを 落ちた山谷あり/なし で比べる。5分足・15分足の両方の場面の足で。"""
    B = _load("fv_ba", "step_ba_table.py"); I = B.M.I
    assert I.read.pivots is patched or I.read is read
    I.read.pivots = patched; I.v6h.line_of_side = line_of_side
    funcs = {**I.FUNCS, **I.FUNCS2}; p = WORK / "items.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, _total = rows(); t0 = last = time.time()

    def ans(k, x):
        try: return funcs[k](x)[0]
        except Exception as e: return "誤り:" + type(e).__name__
    for r, T, near in R:
        if r["id"] in done: continue
        if time.time() - t0 > float(budget): break
        sg = 1 if r["向き"] == "買い" else -1; out = []; n = 0
        R0, R1 = I.read.read_data(d0, T), I.read.read_data(d1, T)
        for tf in ("M5", "M15"):
            for k in WANT:
                if k not in funcs: continue
                a, b = ans(k, dict(R=R0, d=d0, tf=tf, sg=sg)), ans(k, dict(R=R1, d=d1, tf=tf, sg=sg)); n += not a.startswith("誤り")
                if a != b: out.append((r["id"], k, tf, a, b, str(max(t for t, _f in near))[:16]))
        done[r["id"]] = (out, n)
        if time.time() - last > 15: p.write_bytes(pickle.dumps(done)); last = time.time(); print(len(done), "/", len(R), flush=True)
    p.write_bytes(pickle.dumps(done))
    diff = [q for v in done.values() for q in v[0]]
    print("済", len(done), "/", len(R), "比べた答え", sum(v[1] for v in done.values()), "変わる答え", len(diff), "行", len({q[0] for q in diff}), "関数のある項目", [k for k in WANT if k in funcs])
    if len(done) == len(R):
        with open(TAB / "step_fv_tie.csv", "w", encoding="utf-8") as f:
            f.write(f"# 実験・観測専用。手順FV: 落ちた山谷(1時間足13・4時間足2)を足して答えが変わる行。主+重ねのうち確定から10日の{len(R)}行を調べた。変わる行 {len({q[0] for q in diff})}。code/step_fv_tie.py items\n")
            f.write("id,項目,場面の足,前の答え,足した後の答え,落ちた山谷の時刻\n")
            for q in diff: f.write(",".join(q) + "\n")


if __name__ == "__main__":
    dict(run=run, report=report, items=items)[sys.argv[1]](*sys.argv[2:])
