"""実験。観測専用。手順CG の点検: 表を読み直し、別の式で 三つの山・底 / 重なり / 旗の柱 / K38 / K23 を作り直して比べる。python -B step_cg_check.py CG_DIR"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7cgck", HERE / "code/step_cg_facts.py"); FA = importlib.util.module_from_spec(sp); sp.loader.exec_module(FA)
read, np, pd, R = FA.read, FA.np, FA.pd, FA.R

m1, c = FA.S.load(FA.BI.CACHE); d = read.prep(c)
F = {}
for f in Path(sys.argv[1]).glob("cg_*of4.pkl"): F.update(pickle.loads(f.read_bytes()))
X = R("step_cg_items.csv.gz"); T = R("step_cg_items_tri.csv.gz"); bi = R("step_bi_table.csv.gz").set_index("id"); bl = R("step_bl_tri.csv.gz").set_index("id")
idx = lambda tf, t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
cache = {}


def triple2(when, tf, top):
    """別の書き方: 値段の表を並べ直して同じ決まりを当てる。-> (真偽, 首)"""
    n = d.n_at(tf, when); _o, h, l, cl = (pd.Series(x[:n]) for x in d.arr[tf]); A = float(d.X["atr"][tf][n - 1])
    if not top: h, l, cl = -l, -h, -cl
    piv = [p for p in sorted(read.pivots(d, tf)[0 if top else 1]) if n - 210 <= p < n - read.WING[tf]][-3:]
    if len(piv) < 3 or np.diff(piv).min() < 2: return False, None
    v = h.iloc[piv].values
    if np.ptp(v) > .5 * A + 1e-9 or v[1] - max(v[0], v[2]) >= .5 * A - 1e-9: return False, None
    neck = l.iloc[piv[0] + 1:piv[2]].drop(piv[1]).min(); after = cl.iloc[piv[2] + 1:]
    up = after[after > v.max() + read.TOUCH + 1e-9].index; down = after[after < neck - 1e-9].index
    if len(up) and (not len(down) or up[0] < down[0]): return False, None
    return True, round(float(neck if top else -neck), 3)


def overlap2(tf, s):
    u = [idx(tf, t) for t in s["up_t"]]; w = [idx(tf, t) for t in s["dn_t"]]
    a, b = set(range(min(u), max(u))), set(range(min(w), max(w)))
    return len(a & b) / (max(u + w) - min(u + w))


def pole2(tf, s, name):
    up = name.startswith("上昇"); _o, h, l, _c = d.arr[tf]; top = idx(tf, (s["up_t"] if up else s["dn_t"])[0])
    x = h if up else -l; y = l if up else -h; i = top; low = y[top]
    while i > max(0, top - 210) and x[i - 1] <= x[top] + 1e-9: i -= 1; low = min(low, y[i])
    return (x[top] - low) / s["width"]


bad = dict(triple=0, neck=0, overlap=0, pole=0, k38=0, k23=0)
bc5 = pd.concat([R(f"step_bc5_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
for src, Y in (("線", X), ("三角", T)):
    for r in Y.to_dict("records"):
        i = r["id"]; s = F[i]["shape"]
        tf = bi.at[i, "tf"] if src == "線" else bl.at[i, "tf"]
        if src == "線":
            when = np.datetime64(bi.at[i, "time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
            for key, top in (("tri_e", sg < 0), ("tri_o", sg > 0)):
                got, neck = triple2(when, tf, top); mine = F[i][key]
                bad["triple"] += got != bool(mine)
                if mine and got: bad["neck"] += abs(neck - round(mine["neck_px"], 3)) > 1e-6
            lines = set(bc5.at[i, "bc5_K23_any4_lines_1_k05"].split("+")); none = bc5.at[i, "bc5_a_n_1_k05"] == "" and bc5.at[i, "bc5_d_n_1_k05"] == ""
            want = "対象外" if none else "○" if lines & {"a", "d"} else "×"
            bad["k23"] += want != r["K23"]
        name = r["line_name"]; isl = name.endswith(("ウェッジ", "三角", "フラッグ")) and name != "両方平ら(三角でない)"
        if s:
            ov = overlap2(tf, s); bad["overlap"] += abs(ov - float(r["line_overlap"])) > 1e-3
            if "フラッグ" in name: bad["pole"] += abs(pole2(tf, s, name) - float(r["flag_pole_ratio"])) > 1e-2
        want = None
        if src == "三角" or (isl and r["K38_name"] == name) or (r["K38_name"] == "なし"):
            ok = bool(s) and isl and float(r["line_overlap"]) >= .5 and (r["flag_pole_ratio"] == "" or float(r["flag_pole_ratio"]) >= 1)
            want = "○" if ok else "×"
        if want: bad["k38"] += want != r["K38"]
print("違う数", bad)
