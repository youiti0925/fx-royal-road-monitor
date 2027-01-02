"""実験。観測専用 / READY通知不可 / 売買未使用。手順BI3(D64 の最後): K31 の深さの直し、K14 の古さと取り直し、K20 の本当に消えた線。
元の列・表・共有コードは変えない。止める条件ではない。勝ち負けは計算しない。行の時刻までに閉じた足だけ。
python -B step_bi3_table.py part DIR i n / merge DIR n / cut DIR i n"""
import glob
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7bi3Q", HERE / "code/step_bi2_table.py")
B = Q.B
F, S, read, np, pd, I, M = B.F, B.S, B.read, B.np, B.pd, B.I, B.M
OK, NG, NA, UNK, CACHE, EPS = B.OK, B.NG, B.NA, B.UNK, B.CACHE, 1e-9
yn = B.yn
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BI3。比べる列で、止める条件ではない。勝ち負けは計算していない。決め方 ../notes/step_bi3.md\n"
K14TF = ("m5", "scene", "h4", "d")


def base():
    rd = lambda f, cols: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False, usecols=cols)
    A = rd("step_bi_table.csv.gz", ["id", "time_utc", "side", "tf", "rep_type", "k31B_depth", "k31B_state"] + [f"k14_{k}_{c}" for k in K14TF for c in ("px", "held")])
    A = A.merge(rd("step_bi2_table.csv.gz", ["id", "k31C_start_px", "k31C_depth", "k31C_state"]), on="id", validate="one_to_one")
    src = F.both()[["id", "src"]]
    return A.merge(src, on="id", how="left", validate="one_to_one")


# ---------------- (1) K31: 5分足が始まる前に端がある行 ----------------
def raw5():
    if not hasattr(raw5, "v"):
        root = HERE.parents[1]
        m = pd.concat(pd.read_csv(x) for x in sorted(glob.glob(str(root / "data/ohlc/fxcm_m1/USDJPY_m1_202[12]*.csv.gz"))))
        m["t"] = pd.to_datetime(m.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        m = m[m.t < "2022-07-01"].sort_values("t").drop_duplicates("t").set_index("t")
        raw5.v = m
    return raw5.v


def pull_back_raw(d, T, w):
    """端の後の一番深い値段を、1分足の控えから作った5分足で。d に5分足が無い時期の端だけに使う。"""
    st, Fp = w["dir"], w["end_px"]; e4 = d.end["H4"]; k = int(np.searchsorted(e4, np.datetime64(w["end_t"], "ns")))
    m = raw5(); m = m[(m.index >= pd.Timestamp(e4[k - 1])) & (m.index < pd.Timestamp(T))]
    g = m.resample("5min", label="right", closed="left").agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    far, near = (g.BidHigh.values, g.BidLow.values) if st > 0 else (g.BidLow.values, g.BidHigh.values)
    hit = np.flatnonzero((st * (far - Fp) >= -6e-4) & (g.index.values <= e4[k]))
    if not len(hit): return None
    s = int(hit[0]); pb = float(g.BidClose.values[s]); after = near[s + 1:]
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    return pb


# K31 の主の列
def k31(d, T, sg, r):
    o = dict(k31_fix=NA, k31B_depth_fix=r["k31B_depth"], k31C_depth_fix=r["k31C_depth"])
    w = read.wave_big(d, "H4", T); x = dict(d=d, sg=sg, R=dict(T=str(T)[:19]))
    if w["dir"] == 0 or not w["ok"]:
        for h in ("B", "C"): o.update({f"k31{h}_{k}_fix": NA for k in ("reach50", "in_zone", "past618", "past786")})
        return o
    o["k31_fix"] = NG
    startC = float(r["k31C_start_px"]) if r["k31C_start_px"] else None
    pb = None
    if np.datetime64(w["end_t"], "ns") <= d.end["M5"][0]: pb = pull_back_raw(d, T, w)
    for h, start in (("B", w["start_px"]), ("C", startC)):
        dep = r[f"k31{h}_depth"]
        if pb is not None and start is not None:
            v = round(float(w["dir"] * (w["end_px"] - pb) / (w["dir"] * (w["end_px"] - start))), 3)
            if f"{v:.3f}" != dep: o[f"k31{h}_depth_fix"] = f"{v:.3f}"; o["k31_fix"] = OK
        wv = dict(w, depth=float(o[f"k31{h}_depth_fix"] or 0), start_px=start if start is not None else w["start_px"])
        got = B.k31_split(x, wv, "t") if start is not None else {}
        o.update({f"k31{h}_{k}_fix": got.get(f"t_{k}", NA) for k in ("reach50", "in_zone", "past618", "past786")})
    return o


# ---------------- (2) K14 ----------------
def level(d, T, tf, sg):
    """step_bi の pull_tf と同じ作り。値段の足の番号も返す。-> (値段, 足 j, 崩れた最初の足 or None) か None"""
    n = d.n_at(tf, T); o, h, l, c = d.arr[tf]
    hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(q for q in read.pivots(d, tf)[0 if sg > 0 else 1] if q + read.WING[tf] <= n - 1 and q >= n - 500)
    got = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + EPS: got = (P[-1], n - 1)
    else:
        for i in range(len(P) - 1, 0, -1):
            p, t = P[i - 1], P[i]
            if hi[t] > hi[p] + EPS and t - p >= 2: got = (p, t); break
    if got is None or got[1] - got[0] < 2: return None
    p, t = got; j = p + 1 + int(np.argmin(lo[p + 1:t])); v = float(lo[j])
    br = np.flatnonzero(cl[t + 1:n] < v - EPS)
    return sg * v, j, (t + 1 + int(br[0])) if len(br) else None


def k14(d, T, tf_scene, sg, r):
    o = {}; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    for k, tf in (("m5", "M5"), ("scene", tf_scene), ("h4", "H4"), ("d", "D")):
        got = level(d, T, tf, sg); n = d.n_at(tf, T)
        A = B.BH.daily_atr(d, T) if tf == "D" else float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
        assert r[f"k14_{k}_px"] == ("" if got is None else str(round(got[0], 3))), (r["id"], k, got, r[f"k14_{k}_px"])

        def put(head, px, j):
            if px is None: o.update({f"{head}_age": "", f"{head}_dist_pips": "", f"{head}_dist_atr": ""}); return
            o.update({f"{head}_age": int(n - 1 - j), f"{head}_dist_pips": round(100 * sg * (now - px), 1), f"{head}_dist_atr": round(sg * (now - px) / A, 2)})
        put(f"k14_{k}", *((None, None) if got is None else got[:2]))
        if got is None: new = None; how = "元が無い"
        elif got[2] is None: new = (got[0], got[1]); how = "崩れていない(元と同じ)"
        else:                                                    # 崩れた足より後に出来て確定した一番新しい山(谷)。AIの仮
            P = [q for q in read.pivots(d, tf)[1 if sg > 0 else 0] if q > got[2] and q + read.WING[tf] <= n - 1]
            if P: j = max(P); new = (float(d.arr[tf][2 if sg > 0 else 1][j]), j); how = "取り直した"
            else: new = None; how = "崩れた後の山谷がまだ無い"
        c = d.arr[tf][3]
        o[f"k14b_{k}_how"] = how
        o[f"k14b_{k}_px"] = "" if new is None else round(new[0], 3)
        o[f"k14b_{k}_held"] = UNK if new is None else yn(not (sg * (c[new[1] + 1:n] - new[0]) < -EPS).any()) if how == "取り直した" else r[f"k14_{k}_held"]
        put(f"k14b_{k}", *((None, None) if new is None else new))
    return o


# ---------------- (3) K20 ----------------
def owner(d, tf, up, born, N):
    return {(q["a"], q["b"]): q for q in I.owner_lines(d, tf, up, born, N, pairs=True)[1]}


def why_lost(q):
    if q is None: return ""
    if q["touches"] < 2: return "触れの間4本" if q["within"] >= 2 else ""
    return "端の間を終値で割った" if q["cross"] else "後で割れた" if q["dead"] else ""


# K20 の主の列
def k20(d, T, tf, sg, rep_type, g):
    rep = M.ranked(d, T, g, sg, M.RANK)[0]; assert rep.type == rep_type
    e, _word, ltf = M.row_line(d, T, rep, sg); up = sg > 0; brk = np.datetime64(rep.time_utc, "ns")
    ref = d.n_at(tf, brk - np.timedelta64(5, "m"))
    got = {}
    for N in I.v6h.WINDOWS:
        for k, q in owner(d, tf, up, ref, N).items(): got.setdefault(k, q)
    P = list(got.values()); spacing = [q for q in P if q["touches"] < 2 and q["within"] >= 2]
    cross = [q for q in P if q["touches"] >= 2 and q["cross"]]; dead = [q for q in P if q["touches"] >= 2 and q["dead"]]
    total = len([q for q in P if q["touches"] >= 2]) + len(spacing)
    o = dict(k20_lost_true=len(spacing) + len(cross), k20_broken_not_lost=len(dead), k20_no_loss_true=NA if not total else yn(not (spacing or cross)))
    # 場面の線が所有者の引き方の一覧に有るか(線を見つけた時の窓)
    o.update(k20_scene_line_in_owner=NA, k20_scene_line_lost=NA, k20_scene_line_lost_why="")
    if rep.type == "1":
        key = (int(e["ln"][0]), int(e["ln"][2]))
        q = owner(d, ltf, up, e["born"], e["N"]).get(key)
        o["k20_scene_line_in_owner"] = yn(q is not None and q["touches"] >= 2)
        if ltf == tf:
            w = why_lost(got.get(key)); o.update(k20_scene_line_lost=yn(bool(w)), k20_scene_line_lost_why=w)
    # K25 の型の線(入る向きで抜ける側)
    o.update(k20_pattern_line_in_owner=NA, k20_pattern_line_lost=NA, k20_pattern_line_lost_why="")
    p = read.pattern(d, T, tf)
    if p["name"] != "なし":
        ln = p["U" if up else "Dn"]; key = (int(ln[0]), int(ln[2])); born = d.n_at(tf, T) - p["ago"]
        hit = [q for q in (owner(d, tf, up, born, N).get(key) for N in I.v6h.WINDOWS if born >= N) if q is not None]
        w = why_lost(got.get(key))
        o.update(k20_pattern_line_in_owner=yn(any(q["touches"] >= 2 for q in hit)), k20_pattern_line_lost=yn(bool(w)), k20_pattern_line_lost_why=w)
    return o


def row(d, r):
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
    o = dict(id=r["id"])
    o.update(k31(d, T, sg, r)); o.update(k14(d, T, r["tf"], sg, r))
    o.update(k20(d, T, r["tf"], sg, r["rep_type"], F.context.targets[r["src"]][(r["time_utc"], r["side"])]))
    return o


def part(folder, i, n):
    d = F.load(CACHE); A = base(); F.targets_all(); rows = [row(d, r) for r in A.to_dict("records")[i::n]]
    (Path(folder) / f"p{i}.pkl").write_bytes(pickle.dumps(rows)); print("part", i, len(rows))


def merge(folder, n):
    rows = [x for i in range(n) for x in pickle.loads((Path(folder) / f"p{i}.pkl").read_bytes())]
    order = {v: k for k, v in enumerate(base().id)}; rows.sort(key=lambda x: order[x["id"]])
    T = pd.DataFrame(rows); assert len(T) == 9585 and T.id.is_unique
    (TAB / "step_bi3_table.csv.gz").write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode(), mtime=0))
    cols = [c for c in T.columns[1:] if not c.endswith(("_px", "_pips", "_age", "_atr", "_true_n", "depth_fix", "k20_lost_true", "not_lost"))]
    out = [dict(column=c, value=v if v != "" else "(空)", rows=int(k)) for c in cols for v, k in T[c].astype(str).value_counts().sort_index().items()]
    pd.DataFrame(out).to_csv(TAB / "step_bi3_counts.csv", index=False)
    for c in cols: print(c, T[c].astype(str).value_counts().to_dict())


def cut(folder, i, n):
    m1, c = S.load(CACHE); d = read.prep(c); A = base(); F.targets_all()
    pick = A.iloc[np.sort(np.random.RandomState(20270111).choice(len(A), 30, replace=False))]
    todo = pick.to_dict("records")[i::n] + (A[A.id.isin(["X0001", "X0007", "X3961", "X4676"])].to_dict("records") if i == 0 else [])
    bad = []
    for r in todo:
        T = pd.Timestamp(r["time_utc"]); full = row(d, r)
        m2 = m1[m1.t < T].reset_index(drop=True); got = row(read.prep(read.v5.C(m2, T)), r)
        diff = {k: (full[k], got[k]) for k in full if str(full[k]) != str(got[k])}
        if diff: bad.append((r["id"], diff))
    print("分け", i, "確かめた", len(todo), "行。違う行", len(bad), bad[:3])


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(a[2], int(a[3]), int(a[4]))
    elif a[1] == "merge": merge(a[2], int(a[3]))
    else: cut(a[2], int(a[3]), int(a[4]))
