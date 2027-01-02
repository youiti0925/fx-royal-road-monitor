"""実験。観測専用 / READY通知不可 / 売買未使用。手順CG の足から作る部品: 三つの山・三つの底と、線の型の重なり・旗の柱。場面の時刻までに閉じた足だけ。勝ち負けは計算しない。
python -B step_cg_facts.py part DIR i n / cut i n DIR
三つの山(底): 二つの山・三尊と同じ確定した山(谷)の一番新しい3つ。間は2本以上。3つの高さの差が0.5ATR以内(二つの山と同じ幅。AI の仮)で、
真ん中が両肩より0.5ATR以上出ていない(三尊でない)。首は間の谷2つのうち抜けるのが遅い方。超えたら取り消し(D30)は今の首の型と同じ。
重なり: 上の線に使った点の時期と下の線の時期が重なる長さ÷型全体の長さ。半分以上で○(AI の仮)。
旗の柱: 旗の向きの側の最初の点(上昇旗は上の線)より前の、そこへ向かった動き÷旗の幅。1以上で○(AI の仮)。"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7cgbu", HERE / "code/step_bu_neck.py"); BU = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BU)
BI, F, read, np, pd, S, TAB, EPS = BU.BI, BU.F, BU.read, BU.np, BU.pd, BU.S, BU.TAB, BU.EPS
R = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OVERLAP, POLE = 0.5, 1.0


def triple(d, T, tf, sg):
    """sg=1 三つの山、-1 三つの底。-> dict か None"""
    n = d.n_at(tf, T); _o, h, l, c = d.arr[tf]; A = float(d.X["atr"][tf][n - 1]); hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(q for q in read.pivots(d, tf)[0 if sg > 0 else 1] if q + read.WING[tf] <= n - 1 and q >= n - 210)
    if len(P) < 3: return None
    a, b, e = (int(p) for p in P[-3:])
    if b - a < 2 or e - b < 2: return None
    v = [float(hi[p]) for p in (a, b, e)]
    if max(v) - min(v) > read.DOUBLE_ATR * A + EPS: return None
    if v[1] - max(v[0], v[2]) >= BU.HEAD_ATR * A - EPS: return None
    ext = max(v); neck = float(min(lo[a + 1:b].min(), lo[b + 1:e].min())); name = "三つの山" if sg > 0 else "三つの底"
    after = cl[e + 1:n]; over = np.flatnonzero(after > ext + read.TOUCH + EPS); thru = np.flatnonzero(after < neck - EPS)
    if len(over):
        if not len(thru) or over[0] < thru[0]: return None
        name += "(山を超えた)" if sg > 0 else "(底を割った)"
    excess = float(hi[max(0, a - BU.SIDE_BARS):e + 1].max()) - ext
    t = lambda i: str(d.end[tf][i])[:16]
    return dict(name=name, pts=(a, b, e), pts_t=(t(a), t(b), t(e)), neck_px=sg * neck, broke=bool((after < neck - EPS).any()), extreme="○" if excess <= EPS else "×",
                spread_atr=round((max(v) - min(v)) / A, 3), head_atr=round((v[1] - max(v[0], v[2])) / A, 3))


def shape_of(d, tf, U, Dn, name):
    """2本の線の重なりと旗の柱。"""
    _o, h, l, _c = d.arr[tf]; t = lambda i: str(d.end[tf][int(i)])[:16]
    u, w = (sorted({int(x[0]), int(x[2]), *map(int, x[4])}) for x in (U, Dn))
    whole = max(u[-1], w[-1]) - min(u[0], w[0]); both = max(0, min(u[-1], w[-1]) - max(u[0], w[0]))
    o = dict(up_t=[t(i) for i in u], dn_t=[t(i) for i in w], overlap_bars=int(both), whole_bars=int(whole), overlap=round(both / whole, 4), pole="", pole_move="", width="", pole_from_t="")
    if "フラッグ" in name:
        up = name.startswith("上昇"); top = (u if up else w)[0]; x = h if up else -l; y = l if up else -h
        back = np.flatnonzero(x[max(0, top - BU.BACK):top] > x[top] + EPS); start = max(0, top - BU.BACK) + (int(back[-1]) + 1 if len(back) else 0)
        move = float(x[top] - y[start:top + 1].min()); left = max(U[0], Dn[0]); H = read.v6h.at(U, left) - read.v6h.at(Dn, left)
        o.update(pole=round(move / H, 4) if H > 0 else 0.0, pole_move=round(move, 4), width=round(float(H), 4), pole_from_t=t(start))
    return o


def clear(s):
    return s["overlap"] >= OVERLAP - 1e-9 and (s["pole"] == "" or s["pole"] >= POLE - 1e-9)


def row_lines(d, r, kind):
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; q = read.pattern(d, T, tf)
    L = dict(upper=[], lower=[]) if kind.startswith("型の2本") else read.slants(d, T, tf)
    read.add_pattern_lines(d, T, tf, L, q); return L["upper"][0]["ln"], L["lower"][0]["ln"]


def line_row(d, r):
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; sg = 1 if r["side"] == "買い" else -1; N = read.necks(d, T, tf)
    o = dict(neck_e=N["bottoms" if sg > 0 else "tops"]["name"], neck_o=N["tops" if sg > 0 else "bottoms"]["name"], tri_e=triple(d, T, tf, -sg), tri_o=triple(d, T, tf, sg), shape=None)
    if r["flat"]:
        U, Dn = row_lines(d, r, r["k38_lines"]); o["shape"] = shape_of(d, tf, U, Dn, r["flat"])
    return o


def tri_row(d, y):
    tf = y["tf"]; q = read.pattern(d, np.datetime64(y["found_t"], "ns"), tf); U, Dn = q["U"], q["Dn"]
    assert str(d.end[tf][U[0]])[:16] == y["upper_a_t"] and str(d.end[tf][Dn[2]])[:16] == y["lower_b_t"], y["id"]
    return dict(shape=shape_of(d, tf, U, Dn, y["flat"]))


def inputs():
    X = R("step_bi_table.csv.gz")[["id", "time_utc", "side", "tf", "k38_name"]].merge(R("step_bi2_table.csv.gz")[["id", "k38_lines"]], on="id")
    X = X.merge(R("step_bm3_derived.csv.gz")[["id", "pattern_name"]].rename(columns=dict(pattern_name="flat")), on="id", validate="one_to_one")
    Y = R("step_bl_tri.csv.gz").merge(R("step_bm3_items_tri.csv.gz")[["id", "pattern_name"]].rename(columns=dict(pattern_name="flat")), on="id", validate="one_to_one")
    assert len(X) == 9585 and len(Y) == 397 and X.time_utc.max() < "2024-02-01" and Y.c_break_t.max() < "2024-02-01"
    return X.to_dict("records"), Y.to_dict("records")


if __name__ == "__main__":
    mode = sys.argv[1]; X, Y = inputs(); m1, c = S.load(BI.CACHE)
    if mode == "part":
        folder, i, n = Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); d = read.prep(c)
        out = {r["id"]: line_row(d, r) for r in X[i::n]}; out.update({y["id"]: tri_row(d, y) for y in Y[i::n]})
        (folder / f"cg_{i}of{n}.pkl").write_bytes(pickle.dumps(out)); print("part", i, len(out), flush=True)
    else:
        i, n, folder = int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]); d = read.prep(c); F_ = {}
        for f in folder.glob("cg_*of4.pkl"): F_.update(pickle.loads(f.read_bytes()))
        rng = np.random.RandomState(20270122)
        pick = lambda pool: [pool[j] for j in np.sort(rng.choice(len(pool), 30, replace=False))]
        A = pick([r for r in X if F_[r["id"]]["tri_e"] or F_[r["id"]]["tri_o"]]); B = pick([r for r in X if r["flat"]]); C = pick(Y)
        bad = []
        for r, key in [(r, "triple") for r in A[i::n]] + [(r, "overlap") for r in B[i::n]] + [(y, "tri") for y in C[i::n]]:
            T = pd.Timestamp(r["c_break_t"] if key == "tri" else r["time_utc"])
            d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
            f = tri_row if key == "tri" else line_row
            full, got = f(d, r), f(d2, r)
            for k in ("tri_e", "tri_o"):                                  # 番号でなく時刻で比べる
                for o in (full, got):
                    if o.get(k): o[k] = {a: b for a, b in o[k].items() if a != "pts"}
            if full != got: bad.append((r["id"], key, full, got))
        print("分け", i, "確かめた 三つ", len(A[i::n]), "重なり", len(B[i::n]), "三角", len(C[i::n]), "違う", len(bad), bad[:2], flush=True)
