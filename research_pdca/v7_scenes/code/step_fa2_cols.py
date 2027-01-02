"""実験。観測専用 / READY通知不可 / 売買未使用。手順FA2: K31_main(3通り)・K31_端・K09_main・K14_main。入る時刻。勝ち負けは読まない。step_fa_cols は変えない。
python -B step_fa2_cols.py part DIR i n 秒 | merge DIR | cut DIR i n 秒 | check DIR 秒"""
import gzip
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("fa_main", "step_fa_cols.py")
S, read, np, pd, BD = A.S, A.read, A.np, A.pd, A.BD
OK, NG, NA = "○", "×", "対象外"
MIN = dict(M5=5, M15=15)
HEAD = "# 実験。観測専用 / 売買未使用。手順FA2。全行。入る時刻。勝ち負けは計算していない。決め方 ../notes/step_fa.md の FA2\n"


def base():
    rows = A.base(); fa = A.rd("step_fa_cols.csv.gz").set_index("id")
    I = A.rd("step_ck_items.csv.gz").set_index("id"); TR = A.rd("step_cx2_trirows5.csv.gz").set_index("id")
    RS = A.rd("step_ck_reasons.csv.gz"); W = {(r.id, r.item): r.numbers for r in RS.itertuples() if r.item in ("K09", "K14")}
    for r in rows:
        i = r["id"]; src = TR if r["形"] == "c_cf" else I
        r["K31_new"] = fa.at[i, "K31_new"]; r["K31_why"] = fa.at[i, "K31_why"]
        r["K09"] = src.at[i, "K09"] if i in src.index else ""
        r["K09_why"] = W.get((i, "K09"), "") if r["形"] != "c_cf" else ""
        m = re.search(r"押し安値/戻り高値 ([\d.]*)\(", W.get((i, "K14"), "")); r["K14_px_why"] = m[1] if m and r["形"] == "e2" else None
    return rows


def level(d, T, tf, sg, fine):  # K14
    """step_bi3_table.level の作り。fine=True は両端の足の中を1分足の順番で見る(read.pull の inside と同じ決まり)。
    -> (値段, 足 j, 終値で割った最初の足 or None) か None"""
    n = d.n_at(tf, T); _, h, l, c = d.arr[tf]
    hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(q for q in read.pivots(d, tf)[0 if sg > 0 else 1] if q + read.WING[tf] <= n - 1 and q >= n - 500)
    got = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + 1e-9: got = (P[-1], n - 1)
    else:
        for i in range(len(P) - 1, 0, -1):
            p, t = P[i - 1], P[i]
            if hi[t] > hi[p] + 1e-9 and t - p >= 2: got = (p, t); break
    if got is None or got[1] - got[0] < 2: return None
    p, t = got

    def inside(j, first):
        a = d.n_at("M1", d.end[tf][j] - np.timedelta64(MIN[tf], "m")); z = d.n_at("M1", d.end[tf][j])
        if z - a < 2: return False
        _, h1, l1, _c = d.arr["M1"]
        i_hi, i_lo = (int(np.argmax(h1[a:z])), int(np.argmin(l1[a:z]))) if sg > 0 else (int(np.argmin(l1[a:z])), int(np.argmax(h1[a:z])))
        return i_lo < i_hi if first else i_lo > i_hi

    J = ([p] if fine and inside(p, False) else []) + list(range(p + 1, t)) + ([t] if fine and inside(t, True) else [])
    j = min(J, key=lambda k: lo[k]); v = float(lo[j])
    br = np.flatnonzero(cl[j + 1:n] < v - 1e-9)
    return sg * v, int(j), (j + 1 + int(br[0])) if len(br) else None


def k14_pack(d, tf, q):
    if q is None: return dict(ans="分からない", px="", t="", brk="")
    return dict(ans=NG if q[2] is not None else OK, px=round(q[0], 3), t=str(d.end[tf][q[1]])[:16], brk="" if q[2] is None else str(d.end[tf][q[2]])[:16])


def wave_part(d, T, sg):
    w = read.wave_big(d, "H4", T)
    if w["dir"] == 0 or not w.get("ok"): return "読めない", ""
    if w["dir"] != sg: return "逆", ""
    return "同じ", int(w["edge"])


def both(d, T, sg, tf):
    return k14_pack(d, tf, level(d, T, tf, sg, False)), k14_pack(d, tf, level(d, T, tf, sg, True))


def one(d, r, ctx):
    T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1; o = dict(id=r["id"])
    # K31
    kind, edge = wave_part(d, T, sg)
    if kind != "同じ":
        main, why = NA, "戻りを測る4時間足の波が入る向きに無い(" + ("波が読めない" if kind == "読めない" else "波の向きが逆") + ")"
    elif r["K31_new"] == OK: main, why = OK, "今の値段が帯の中か、帯に触れて返した"
    else: main, why = NG, "波はあるが帯に居ない: " + r["K31_why"]
    o.update(K31_main=main, K31_main_理由=why, K31_端="" if main == NA else ("○" if edge else "×"))
    # K09
    add = main == OK
    names = r["K09_why"].replace("届いた線: ", "").replace("無し", "")
    o.update(K09_main=OK if add else r["K09"], K09_前=r["K09"], K09_main_届いた物=("、".join(x for x in (names, "4時間足の戻りの帯") if x) if add else names),
             K09_前は帯だけ="○" if r["K09"] == OK and r["K09_why"] == "届いた線: 無し" else "")
    # K14。場面の足
    if r["形"] != "e2":
        tf = r["tf"]; old, new = both(d, T, sg, tf); how = "三角の足"
    else:
        got = {f: both(d, T, sg, f) for f in ("M5", "M15")}
        match = [f for f in got if r["K14_px_why"] is not None and str(got[f][0]["px"]) == (str(float(r["K14_px_why"])) if r["K14_px_why"] else "")]
        if len(match) == 1: tf, how = match[0], "まとめの文の値段"
        elif len(match) == 2 and all((got["M5"][k]["ans"], got["M5"][k]["px"]) == (got["M15"][k]["ans"], got["M15"][k]["px"]) for k in (0, 1)): tf, how = r["tf"], "5分足と15分足が同じ"
        elif r["K14_px_why"] is None: tf, how = r["tf"], "まとめに値が無い行"
        elif ctx is None: tf, how = r["tf"], "要作り直し"
        else: tf, how = ctx.tf(d, r), "場面の足を作り直し"
        old, new = got[tf]
    o.update(K14_足=tf, K14_足の決め方=how, K14_main=new["ans"], K14_前の作り=old["ans"], K14_main_値段=new["px"], K14_前の値段=old["px"],
             K14_main_山谷の足=new["t"], K14_main_割った足=new["brk"], K14_main_理由=(
                 f"{tf}の両端の足の中を1分足の順番で見て{'安値' if sg > 0 else '高値'}を足した: {old['px']}→{new['px']}" if old["px"] != new["px"] else ""))
    return o


class Ctx:
    """場面の足が値段から決まらない行だけ、step_bi_table.setup の足の決め方(入る時刻)で出す。step_ck_build の線の引き方(入る時刻の鍵に元の場面の線の一覧)と同じ。"""
    def __init__(self):
        self.B = _load("fa2_bi", "step_bi_table.py"); F = self.B.F
        F.load(self.B.CACHE); F.targets_all()
        self.src = dict(zip(F.both().id, F.both().src))
        self.it = pd.concat([A.rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
        print("ctx 読み込み済み", flush=True)

    def tf(self, d, r):
        B = self.B; M = B.M; it = self.it.loc[r["id"]]; tg = B.F.context.targets[self.src[r["id"]]]
        T_s = r["T"][:16]; T = np.datetime64(T_s, "ns"); sg = 1 if it.side == "買い" else -1
        g = tg[(it.time_utc, it.side)]
        R = read.read_data(d, T); order = M.ranked(d, T, g, sg, M.RANK)
        now_row, now_e = M.slant_entry(R, order, sg)
        base_row = now_row if now_e is not None else M.ranked(d, T, g, sg, {"2": 0, "3": 0, "4": 1, "1": 2})[0]
        return base_row.tf if base_row.tf in ("M15", "M5") else "M15"


def k14_loop(d, T, tf, sg):
    """別の書き方: 2つの山の間の1分足を順に見て一番安い所(山の足の中は、1分足で山の後・前だけ)。"""
    q = level(d, T, tf, sg, False)
    n = d.n_at(tf, T); _, h, l, c = d.arr[tf]; hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(x for x in read.pivots(d, tf)[0 if sg > 0 else 1] if x + read.WING[tf] <= n - 1 and x >= n - 500)
    pair = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + 1e-9: pair = (P[-1], n - 1)
    else:
        for t, p in zip(P[::-1], P[::-1][1:]):
            if hi[t] - hi[p] > 1e-9 and t - p >= 2: pair = (p, t); break
    if q is None: return "分からない", ""
    p, t = pair; best = min(float(lo[k]) for k in range(p + 1, t)); bj = next(k for k in range(p + 1, t) if float(lo[k]) == best)
    _, h1, l1, _c = d.arr["M1"]; top, bot = (h1, l1) if sg > 0 else (-l1, -h1)
    for j, after in ((p, True), (t, False)):
        a = d.n_at("M1", d.end[tf][j] - np.timedelta64(MIN[tf], "m")); z = d.n_at("M1", d.end[tf][j])
        if z - a < 2: continue
        peak = a
        for k in range(a, z):
            if top[k] > top[peak]: peak = k
        seg = range(peak + 1, z) if after else range(a, peak)
        if len(seg) and min(bot[k] for k in seg) <= min(bot[k] for k in range(a, z)) and float(min(bot[k] for k in seg)) < best: best, bj = float(min(bot[k] for k in seg)), j
    broke = any(float(cl[k]) < best - 1e-9 for k in range(bj + 1, n))
    return (NG if broke else OK), round(sg * best, 3)


if __name__ == "__main__":
    mode, folder = sys.argv[1], Path(sys.argv[2]); folder.mkdir(parents=True, exist_ok=True); start = time.time()
    if mode == "merge":
        rows = base(); got = {}
        for p in sorted(folder.glob("part*.pkl")): got.update(pickle.loads(p.read_bytes()))      # part9 が最後
        T = pd.DataFrame([got[r["id"]] for r in rows]); assert len(T) == len(rows) and T.id.is_unique
        (folder / "all.pkl").write_bytes(pickle.dumps(got))
        (TAB / "step_fa2_cols.csv.gz").write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode(), mtime=0)); print(len(T))
    elif mode == "fix":
        rows = {r["id"]: r for r in base()}; got = {}
        for p in folder.glob("part*.pkl"): got.update(pickle.loads(p.read_bytes()))
        p = folder / "part9.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
        m1, c = S.load(A.CACHE); d = read.prep(c); ctx = Ctx(); budget = float(sys.argv[3])
        todo = [i for i, v in got.items() if v["K14_足の決め方"] == "要作り直し" and i not in done]
        print("残り", len(todo), flush=True)
        for i in todo:
            if time.time() - start > budget: break
            done[i] = one(d, rows[i], ctx); p.write_bytes(pickle.dumps(done))
            if len(done) % 10 == 0: print(len(done), f"{time.time()-start:.0f}s", flush=True)
        print("fix 済み", len(done), f"{time.time()-start:.0f}s", flush=True)
    else:
        if mode == "check": i, n, budget = 0, 1, float(sys.argv[3])
        else: i, n, budget = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
        p = folder / f"{mode}{i}.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
        rows = base(); m1, c = S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c); ctx = Ctx()
        if mode != "part":
            seed, k = (300, 30) if mode == "cut" else (301, 200)
            rows = [rows[j] for j in np.sort(np.random.RandomState(seed).choice(len(rows), k, replace=False))]
        if mode != "part": done = pickle.loads((folder / "all.pkl").read_bytes())
        for r in rows[i::n]:
            if r["id"] in got: continue
            if time.time() - start > budget: break
            T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1
            if mode == "part": got[r["id"]] = one(d, r, None)
            else:
                a = done[r["id"]]; tf = a["K14_足"]
                if mode == "cut":
                    Tp = pd.Timestamp(r["T"]); dc = read.prep(read.v5.C(m1[m1.t < Tp].reset_index(drop=True), Tp))
                    got[r["id"]] = (wave_part(d, T, sg), both(d, T, sg, tf)) != (wave_part(dc, T, sg), both(dc, T, sg, tf))
                else:
                    S4, G4 = read.flow_series(d, "H4"); n4 = d.n_at("H4", T); st = int(S4[n4 - 1])
                    w = read.wave_big(d, "H4", T); same = st == sg and int(G4[n4 - 1]) >= 0 and bool(w.get("ok"))
                    bad = []
                    if same != (a["K31_main"] != NA): bad.append("K31対象外")
                    if same:
                        e4 = d.end["H4"][:n4]; s0 = int(np.searchsorted(e4, np.datetime64(w["start_t"], "ns"), "left")); e0 = min(int(np.searchsorted(e4, np.datetime64(w["end_t"], "ns"), "left")), n4)
                        edge = e0 - s0 >= read.BIG_LOOK - 1
                        if edge != (a["K31_端"] == "○"): bad.append("端")
                    if k14_loop(d, T, tf, sg) != (a["K14_main"], a["K14_main_値段"]): bad.append("K14")
                    got[r["id"]] = bad
            if mode != "part" or len(got) % 10 == 0: p.write_bytes(pickle.dumps(got))
        p.write_bytes(pickle.dumps(got))
        print(mode, i, sum(r["id"] in got for r in rows[i::n]), "/", len(rows[i::n]), f"{time.time()-start:.0f}s", flush=True)
        if mode != "part": print("違う行", {k: v for k, v in got.items() if v})
