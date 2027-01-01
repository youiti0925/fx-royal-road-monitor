"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM3 の足から作る部品: 型の名前(高さの10%以内だけ平ら)と、その2本の抜け(K25・型の抜け)/入る向きの首の型がはっきりした形か(K33)/
損切りが直近の高値(安値)の内側か/三角の24時間の上げ下げ(K06の説明)/三角の使った山谷の値段(K54)。勝ち負けは計算しない。場面の時刻(入る時刻)までに閉じた足だけ。
python -B step_bm3_inputs.py part DIR i n / cut DIR i n"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BU = _load("bm3bu", HERE / "code/step_bu_neck.py")
N1 = _load("bm3n1", HERE / "code/step_bn_items.py")
K9 = _load("bm3k9", HERE / "code/step_bm2_k09.py")
BR = K9.Y.R
read, np, pd, F, BI = BU.read, BU.np, BU.pd, BU.F, BU.BI
OK, NG = "○", "×"
CONVERGE = ("上昇ウェッジ", "下降ウェッジ", "対称三角", "上昇三角", "下降三角")
isline = lambda nm: nm in CONVERGE or "フラッグ" in nm


def rd(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def flat_of(d, tf, U, Dn):
    left = max(U[0], Dn[0]); H = read.v6h.at(U, left) - read.v6h.at(Dn, left)
    if not H > 0: return "高さが出ない"
    u, v = (0 if abs(ln[3] * (ln[2] - ln[0])) <= BU.FLAT_PART * H + BU.EPS else 1 if ln[3] > 0 else -1 for ln in (U, Dn))
    return {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
            (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(u, v)]


def breaks(name, sg, mine, other):
    """-> (K25, 型の抜け M162 の答え, 文)。mine/other = 入る向き/逆の向きの線の状態の項目。"""
    if not isline(name): return "対象外", NG, f"三角・くさび・旗の型は無い(型の名前={name or 'なし'})"
    out = lambda e: e["state"] not in ("抜けていない", "抜け失敗")
    k25 = OK if out(mine) else NG
    if out(mine): return k25, OK, f"{name}: 入る向きの線を終値で抜けた({mine['state']})"
    if out(other): return k25, NG, f"{name}: 逆の側の線を抜けた(逆の型)"
    return k25, "まだ", f"{name}: 入る向きの線はまだ抜けていない({mine['state']})"


def line_pattern(d, r, lines_kind, name):
    """step_bu_neck.flat_name と同じ2本の、場面の時刻の状態。"""
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; q = read.pattern(d, T, tf)
    if lines_kind.startswith("型の2本"): L = dict(upper=[], lower=[])
    else: L = read.slants(d, T, tf)
    read.add_pattern_lines(d, T, tf, L, q); u, l = L["upper"][0], L["lower"][0]
    if "フラッグ" not in name: assert flat_of(d, tf, u["ln"], l["ln"]) == name, (r["id"], name)
    sg = 1 if r["side"] == "買い" else -1
    return breaks(name, sg, u if sg > 0 else l, l if sg > 0 else u)


def neck_clear(d, r):
    """入る向きの首の型(K33 が見る型)に、K38 の首の型と同じ決まりを当てる。"""
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
    nm = read.necks(d, T, r["tf"])["bottoms" if sg > 0 else "tops"]["name"]
    assert nm.split("(")[0] in BU.NECK, (r["id"], nm)
    o = BU.neck_cols(d, dict(r, k38_name=nm))
    return dict(neck_name=nm, extreme=o["neck_is_extreme"], head=o["neck_head_out"], clear=OK if o["neck_is_extreme"] == OK and o["neck_head_out"] != NG else NG)


def inside(d, sg, brk, entry, stop):
    """抜ける前の直近12本(5分足。12はAIの仮)と抜けた後、入る時刻までの一番高い値(買いは安い値)より損切りが内側か。"""
    if stop == "": return dict(flag="分からない", ext="")
    end = d.end["M5"]; i = d.n_at("M5", np.datetime64(brk, "ns")) - 1; n = d.n_at("M5", np.datetime64(entry, "ns"))
    _o, h, l, _c = d.arr["M5"]; a = max(i - 12, 0)
    ext = float(h[a:n].max()) if sg < 0 else float(l[a:n].min())
    return dict(flag=OK if sg * (float(stop) - ext) > 1e-9 else NG, ext=round(ext, 3))


def crisis(H1, H4, T):
    nh = BR.n_at(H1, T); last = H1["end"][nh - 1]; a = int(np.searchsorted(H1["end"], last - np.timedelta64(24, "h"), "right"))
    A = H4["w"][BR.n_at(H4, last - np.timedelta64(24, "h")) - 1]; hh, ll = H1["h"][a:nh], H1["l"][a:nh]
    return round(float((np.maximum.accumulate(hh) - ll).max() / A), 2), round(float((hh - np.minimum.accumulate(ll)).max() / A), 2)


def inputs():
    X = rd("step_bi_table.csv.gz")[["id", "time_utc", "side", "tf"]]
    X = X.merge(rd("step_bu_neck.csv.gz")[["id", "k38_name_slope", "k38_name_flat_height"]], on="id", validate="one_to_one")
    X = X.merge(rd("step_bi2_table.csv.gz")[["id", "k38_lines"]], on="id", validate="one_to_one")
    assert len(X) == 9585 and X.time_utc.max() < "2024-02-01"
    K33 = {}
    for p in ("halfyear", "2y_extra"):
        t = rd(f"items45_{p}.csv.gz"); K33.update(zip(t.id, t.K33))
    ev = rd("step_bn_events.csv.gz"); ev = ev[ev.src == "行"]; brk = dict(zip(ev.id, ev.brk_t))
    bp = rd("step_bp_main.csv").set_index("id")
    s6 = {}
    for p in ("halfyear", "2y_extra"):
        t = rd(f"step_ba3_{p}.csv.gz"); s6.update({i: v if ok == "置ける" else "" for i, v, ok in zip(t.id, t.s6_px, t.s6_ok)})
    return X.to_dict("records"), K33, brk, bp, s6


def line_row(d, r, K33, brk, bp, s6):
    i = r["id"]; sg = 1 if r["side"] == "買い" else -1; o = dict(name=r["k38_name_flat_height"])
    if o["name"]: o["k25"], o["pb"], o["pb_text"] = line_pattern(d, r, r["k38_lines"], o["name"])
    else: o["k25"], o["pb"], o["pb_text"] = breaks("", sg, None, None)
    if K33[i] == OK: o["neck"] = neck_clear(d, r)
    use = i in bp.index
    o["stop"] = inside(d, sg, brk[i], bp.at[i, "入る時刻_utc"] if use else r["time_utc"], bp.at[i, "損切り"] if use else s6[i])
    return o


def tri_row(d, order, H1, H4, y, bp):
    i = y["id"]; T = np.datetime64(y["c_break_t"], "ns"); sg = 1 if y["c_side"] == "上" else -1; g = order[int(i[2:]) - 1][1]; tf = g["tf"]
    name = flat_of(d, tf, g["U"], g["Dn"]); k25 = OK if isline(name) else NG                  # この三角の線は抜けている(step_bn3_own の K25_own が全部○)
    o = dict(name=name, prev_name=y["name"], k25=k25, pb=OK if isline(name) else NG, pb_text=f"{name}: 入る向きの線を終値で抜けた" if isline(name) else f"型の名前が付かない({name})")
    o["stop"] = inside(d, sg, y["c_break_t"], y["c_entry_t"], y["c_stop_px"] if y["c_stop_ok"] == "置ける" else "")
    o["fall"], o["rise"] = crisis(H1, H4, T)
    st = y["c_stop_swing_t"]; px = ""
    if st:
        j = d.n_at("M5", np.datetime64(st, "ns")) - 1; px = round(float(d.arr["M5"][2 if sg > 0 else 1][j]), 3)
    o["swing_px"] = px
    return o


def load(m1_cut=None):
    m = BR.minutes()
    if m1_cut is not None: m = m[m.t < m1_cut]
    H1, H4 = BR.bars(m, "H1"), BR.bars(m, "H4"); H4["w"] = BR.wilder(H4)
    return H1, H4, m


if __name__ == "__main__":
    mode, folder, i, n = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    X, K33, brk, bp, s6 = inputs(); R = N1.tri_rows()
    m1, c = BU.S.load(BI.CACHE); d = read.prep(c); order = N1.tris(d); H1, H4, _m = load()
    if mode == "part":
        out = {r["id"]: line_row(d, r, K33, brk, bp, s6) for r in X[i::n]}
        out.update({y["id"]: tri_row(d, order, H1, H4, y, bp) for y in R.iloc[i::n].to_dict("records")})
        (folder / f"in_{i}of{n}.pkl").write_bytes(pickle.dumps(out)); print("part", i, len(out), flush=True)
    else:                                                          # 足を時刻で切って作り直す: 型の名前(三角30行)・K09(三角30行)・線の型の名前(30行)
        B, P, F9 = K9.Y.load(); W = pickle.loads((folder.parent / "bm2" / "k09.pkl").read_bytes()) if (folder.parent / "bm2" / "k09.pkl").exists() else None
        FT = {}
        for f in (folder.parent / "bm2").glob("tri_*of2.pkl"): FT.update({k: x["facts"]["facts"] for k, x in pickle.loads(f.read_bytes()).items()})
        old = rd("step_bm2_items_tri.csv.gz").set_index("id")
        tris = [int((j + .5) * len(R) / 30) for j in range(30)][i::n]
        pool = [r for r in X if r["k38_name_flat_height"]]
        lines = [pool[int((j + .5) * len(pool) / 30)] for j in range(30)][i::n]
        bad = []; done = 0
        minutes = BR.minutes()
        for k in tris:
            y = R.iloc[k].to_dict(); tid = y["id"]; T = pd.Timestamp(y["c_break_t"])
            g = order[int(tid[2:]) - 1][1]; tf = g["tf"]
            d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
            a = flat_of(d, tf, g["U"], g["Dn"]); b = flat_of(d2, tf, g["U"], g["Dn"])
            lim = d2.n_at(tf, np.datetime64(T, "ns"))
            if a != b or max(g["U"][2], g["Dn"][2]) >= lim: bad.append((tid, "name", a, b))
            m = minutes[minutes.t < T]; B2 = {t: BR.bars(m, t) for t in B}; P2 = {t: K9.Y.C.pivots(B2[t], K9.Y.C.WING[t]) for t in P}
            k31 = old.at[tid, "K31"]; r = dict(id=tid, time_utc=y["c_break_t"], side="買い" if y["c_side"] == "上" else "売り", K31=NG if k31 == "対象外" else k31)
            x, z = K9.one(B, P, FT, r), K9.one(B2, P2, FT, r)
            if x != z: bad.append((tid, "K09", x, z))
            done += 1
        for r in lines:
            T = pd.Timestamp(r["time_utc"])
            d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
            x, z = (line_pattern(q, r, r["k38_lines"], r["k38_name_flat_height"]) for q in (d, d2))
            if x != z: bad.append((r["id"], "line", x, z))
        print("分け", i, "三角(名前・K09)", done, "線の型の行", len(lines), "違う", len(bad), bad[:3], flush=True)
