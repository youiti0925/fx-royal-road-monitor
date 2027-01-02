"""実験。観測専用 / READY通知不可 / 売買未使用。手順CC(2): neck_is_extreme・neck_head_out・k38_name_flat_height を notes/step_bu.md と FIX_HISTORY 183・187 の文から作り直して照らす。
step_bu_neck.py は呼ばない・写さない。型の点と線は共有の読み(read.necks / read.pattern / read.slants)を使う。勝ち負けは計算しない。
python -B step_cc_neck.py part DIR i n / merge DIR n / cut i n"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7ccf", HERE / "code/step_bf_check.py")
F = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(F)
S, read, np, pd = F.S, F.read, F.np, F.pd
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"
EPS, NA, OK, NG = 1e-9, "対象外", "○", "×"
NECK = ("二つの山", "二つの底", "三尊", "逆三尊")
mk = lambda v: OK if v else NG


def rd(name, cols):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False, usecols=cols)


def base():
    A = rd("step_bm_items.csv.gz", ["id", "time_utc", "tf"])
    A = A.merge(rd("step_bi_table.csv.gz", ["id", "k38_name"]), on="id", validate="1:1")
    return A.merge(rd("step_bi2_table.csv.gz", ["id", "k38_name_slope", "k38_lines"]), on="id", validate="1:1")


def neck_cols(d, T, tf, name):  # K35
    o = dict(neck_is_extreme=NA, neck_head_out=NA, head_out_atr="", mark_a_t="", mark_b_t="", head_t="", top_px="", neck_px="", over_t="", name_found="")
    kind = name.split("(")[0]
    if kind not in NECK: return o
    top = kind in ("二つの山", "三尊"); N = read.necks(d, T, tf)["tops" if top else "bottoms"]; o["name_found"] = N["name"]
    if N["name"] != name: o.update(neck_is_extreme="作れない", neck_head_out="作れない"); return o
    n = d.n_at(tf, T); _, h, l, _ = d.arr[tf]; x = h if top else -l; sg = 1 if top else -1; end = d.end[tf]
    a, b = (int(np.searchsorted(end, np.datetime64(N[k], "ns"), "left")) for k in ("a_t", "b_t"))
    j = a + int(np.argmax(x[a:b + 1])) if kind in ("三尊", "逆三尊") else (a if x[a] >= x[b] else b)
    mx = float(x[j]); win = x[max(0, a - 20):b + 1]; over = np.flatnonzero(win > mx + EPS)
    o.update(neck_is_extreme=mk(not len(over)), mark_a_t=str(end[a])[:16], mark_b_t=str(end[b])[:16], top_px=round(sg * mx, 3), neck_px=round(float(N["neck_px"]), 3),
             over_t="" if not len(over) else str(end[max(0, a - 20) + int(over[np.argmax(win[over])])])[:16])
    if kind in ("三尊", "逆三尊"):
        A = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)]); v = min(mx - x[a], mx - x[b]) / A
        o.update(neck_head_out=mk(v >= 0.5 - EPS), head_out_atr=round(float(v), 2), head_t=str(end[j])[:16])
    return o


def flat_cols(d, T, tf, cur, lines):
    o = dict(k38_name_flat_height="", height_pips="", upper_move_pips="", lower_move_pips="")
    if cur == "": return o
    if "フラッグ" in cur: o["k38_name_flat_height"] = cur; return o
    if lines == "型の2本":
        q = read.pattern(d, T, tf); U, Dn = q["U"], q["Dn"]
    else:
        L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, read.pattern(d, T, tf)); U, Dn = L["upper"][0]["ln"], L["lower"][0]["ln"]
    at = read.v6h.at; left = max(U[0], Dn[0]); H = float(at(U, left) - at(Dn, left))
    mu, ml = (float(ln[3] * (ln[2] - ln[0])) for ln in (U, Dn))
    u, l = (0 if abs(v) <= 0.1 * H + EPS else 1 if v > 0 else -1 for v in (mu, ml))
    name = {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ", (0, 0): "両方平ら(三角でない)"}.get((u, l), "広がる(型でない)")
    o.update(k38_name_flat_height=name, height_pips=round(100 * H, 1), upper_move_pips=round(100 * mu, 1), lower_move_pips=round(100 * ml, 1))
    return o


def row(d, r):
    T = np.datetime64(r["time_utc"], "ns")
    return dict(id=r["id"], tf=r["tf"], **neck_cols(d, T, r["tf"], r["k38_name"]), **flat_cols(d, T, r["tf"], r["k38_name_slope"], r["k38_lines"]))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "part":
        folder, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); d = F.load(CACHE)
        (Path(folder) / f"n{i}.pkl").write_bytes(pickle.dumps([row(d, r) for r in base().to_dict("records")[i::n]]))
    elif mode == "merge":
        folder, n = sys.argv[2], int(sys.argv[3]); A = base()
        rows = [x for i in range(n) for x in pickle.loads((Path(folder) / f"n{i}.pkl").read_bytes())]
        order = {v: k for k, v in enumerate(A.id)}; rows.sort(key=lambda x: order[x["id"]]); X = pd.DataFrame(rows); assert len(X) == 9585 and X.id.is_unique
        (TAB / "step_cc_neck.csv.gz").write_bytes(__import__("gzip").compress(("# 実験。観測専用。手順CC(2): 別に作り直した首の型の列。勝ち負けは計算していない\n" + X.to_csv(index=False)).encode(), mtime=0))
        C = rd("step_bu_neck.csv.gz", ["id", "neck_is_extreme", "neck_head_out", "neck_head_out_atr", "k38_name_flat_height"])
        m = X.merge(C, on="id", suffixes=("", "_cur"), validate="1:1")
        for c in ("neck_is_extreme", "neck_head_out", "k38_name_flat_height"):
            a, b = m[c], m[c + "_cur"]; print(c, "違う行", int((a != b).sum())); print(pd.crosstab(b, a).to_string())
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c = S.load(CACHE); d = read.prep(c); A = base()
        todo = A.iloc[np.sort(np.random.RandomState(20270119).choice(len(A), 200, replace=False))].to_dict("records")[i::n]; bad = []
        for r in todo:
            T = pd.Timestamp(r["time_utc"]); m2 = m1[m1.t < T].reset_index(drop=True)
            if row(d, r) != row(read.prep(read.v5.C(m2, T)), r): bad.append(r["id"])
        print("分け", i, "確かめた", len(todo), "違う行", len(bad), bad[:5])
