"""実験。観測専用。手順CL の点検。python -B step_cl_check.py formula CG_DIR / cut i n CG_DIR
formula: 表を読み直し、別の書き方で both2・K38・K23・型の高さ・前の動きを作り直して比べる。cut: 後の足を消して作り直す(30行ずつ)。"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


FA = _load("v7clckfa", "step_cg_facts.py"); CL = _load("v7clckb", "step_cl_build.py")
read, np, pd, R = FA.read, FA.np, FA.pd, FA.R
m1, c = FA.S.load(FA.BI.CACHE)
X = R("step_cl_items.csv.gz"); T = R("step_cl_items_tri.csv.gz"); bi = R("step_bi_table.csv.gz").set_index("id"); bl = R("step_bl_tri.csv.gz").set_index("id")
bc = pd.concat([R(f"step_bc_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id"); bc5 = pd.concat([R(f"step_bc5_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
cd = R("step_cd_trades.csv.gz").set_index("id")
isline = lambda n: n.endswith(("ウェッジ", "三角", "フラッグ")) and n != "両方平ら(三角でない)"


def h1_atr(d, when):
    """1時間足の ATR(表の配列をそのまま読む。ずれは d.off)。"""
    i = d.n_at("H1", when) - 1 - d.off.get("H1", 0); return float(d.X["atr"]["H1"][i])


def both_by_index(d, tf, s):
    idx = lambda t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
    u = np.array([idx(t) for t in s["up_t"]]); w = np.array([idx(t) for t in s["dn_t"]]); start = np.maximum(u.min(), w.min())
    return int((u >= start).sum()), int((w >= start).sum())


def dist(d, i, px_role):
    when = np.datetime64(bi.at[i, "time_utc"], "ns")
    px = float(cd.at[i, "入る値段"]) if i in cd.index else float(d.arr["M5"][3][d.n_at("M5", when) - 1])
    return abs(px - px_role) / h1_atr(d, when)


def formula(folder):
    d = read.prep(c); F = {}
    for f in Path(folder).glob("cg_*of4.pkl"): F.update(pickle.loads(f.read_bytes()))
    bu = R("step_bu_neck.csv.gz").set_index("id")
    bad = dict(both=0, k38=0, k23=0, k23dist=0, height=0, prior=0); seen = dict(neck_bu=0)
    for src, Y in (("線", X), ("三角", T)):
        for r in Y.to_dict("records"):
            i = r["id"]; s = F[i]["shape"]; name = r["line_name"]
            if s:
                u, w = both_by_index(d, bi.at[i, "tf"] if src == "線" else bl.at[i, "tf"], s)
                bad["both"] += (str(u), str(w)) != (r["both_up_n"], r["both_dn_n"]) or r["K38_both2"] != ("○" if min(u, w) >= 2 else "×")
            if src == "三角" or (isline(name) and r["K38_name"] == name) or r["K38_name"] == "なし":
                bad["k38"] += r["K38"] != ("○" if s and isline(name) and r["K38_both2"] == "○" else "×")
            if src == "三角": continue
            a = bc5.at[i, "bc5_a_n_1_k05"]; role = bc5.at[i, "bc5_d_n_1_k05"]; lines = set(bc5.at[i, "bc5_K23_any4_lines_1_k05"].split("+")); near = False
            if role != "":
                q = dist(d, i, float(bc.at[i, "bc_d_px"])); near = q < 1 - 1e-9; bad["k23dist"] += abs(q - float(r["K23_role_dist_atr"])) > 6e-4
            want = "対象外" if a == "" and not near else "○" if ("a" in lines or (near and "d" in lines)) else "×"
            bad["k23"] += want != r["K23"]
            if r["pattern_height_atr"] != "" and r["K38_name"] == bu.at[i, "k38_name"] and bu.at[i, "neck_height_atr"] != "対象外":   # 二つ・三尊は BU の列と比べる
                seen["neck_bu"] += 1
                h, ratio = float(bu.at[i, "neck_height_atr"]), float(bu.at[i, "neck_trend_ratio"])
                bad["height"] += abs(h - float(r["pattern_height_atr"])) > 0.011
                bad["prior"] += abs(float(r["prior_move_atr"]) - ratio * h) > 0.006 * (h + ratio) + 0.011
    print("違う数", bad, "BU と比べた行", seen["neck_bu"])


def cut(i, n, folder):
    d = read.prep(c); F = {}
    for f in Path(folder).glob("cg_*of4.pkl"): F.update(pickle.loads(f.read_bytes()))
    rows, tris = FA.inputs(); by = {r["id"]: r for r in rows}; ty = {r["id"]: r for r in tris}
    rng = np.random.RandomState(20270124)
    pick = lambda ids: [ids[j] for j in np.sort(rng.choice(len(ids), 30, replace=False))]
    A = pick(list(X.id[X.K38_both2 != ""])); B = pick(list(T.id)); C = pick(list(X.id[X.pattern_height_atr != ""])); D = pick(list(X.id[X.K23_role_dist_atr != ""]))
    ix = X.set_index("id"); CL.BACK = FA.BU.BACK; bad = []
    for key, ids in (("both", A), ("tri", B), ("size", C), ("dist", D)):
        for k in ids[i::n]:
            when = pd.Timestamp(ty[k]["c_break_t"] if key == "tri" else by[k]["time_utc"]); d2 = read.prep(read.v5.C(m1[m1.t < when].reset_index(drop=True), when))
            if key in ("both", "tri"):
                f = FA.line_row if key == "both" else FA.tri_row
                got = [CL.both2(f(q, by[k] if key == "both" else ty[k])["shape"]) for q in (d, d2)]
            elif key == "size":
                name = ix.at[k, "K38_name"]; w = np.datetime64(when, "ns"); tf = by[k]["tf"]
                got = []
                for q in (d, d2):
                    if name.startswith("三つ"):
                        sg = 1 if name.startswith("三つの山") else -1; s = FA.triple(q, w, tf, sg); pts, neck = s["pts"], s["neck_px"]
                    else:
                        s = FA.BU.neck_shape(q, dict(id=k, time_utc=by[k]["time_utc"], tf=tf, k38_name=name)); pts, neck = s["pts"], s["neck_px"]
                    got.append(CL.neck_size(q, name, pts, neck, tf, w))
            else: got = [round(dist(q, k, float(bc.at[k, "bc_d_px"])), 6) for q in (d, d2)]
            if got[0] != got[1]: bad.append((k, key, got))
    print("分け", i, "確かめた", len(A[i::n]), len(B[i::n]), len(C[i::n]), len(D[i::n]), "違う", len(bad), bad[:3], flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "formula": formula(a[2])
    else: cut(int(a[2]), int(a[3]), a[4])
