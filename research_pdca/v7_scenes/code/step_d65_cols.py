"""実験。観測専用 / READY通知不可 / 売買未使用。D65 の「数える前に要る列」。どれも入る時刻までに分かる物。勝ち負け・入った後の動きは読まない・書かない。
1 lines: 線の値段(xD「線の元の側へ戻ったら降りる」を斜めの線・三角でも出せるように)。数える時は line_of(行の id) を royal_engine の line に渡す。
2 e0e1: 比べる入り方 e0・e1 の損切り(s6)と利確(手前の壁)を、今の決まりで作り直した列。同じ作り方で e2 も出し、step_cy_trades と合うかを見る。
3 k: 三角の「線に触れた形」= 両側に注文を置く形。今の損切り・利確の決まりで作り直し、置いた両側(上=買い、下=売り)の値段・損切り・利確も出す。
python -B step_d65_cols.py test | part 種類 i n | merge 種類   (種類 = lines / e0e1 / k)"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("d65cy", HERE / "code/step_cy_build.py")
Y = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(Y)
V, J, A, A3, rd, np, pd, TAB, NS = Y.V, Y.V.J, Y.A, Y.A3, Y.rd, Y.np, Y.pd, Y.V.TAB, Y.NS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d65")
PIP, EPS, OK, NG = .01, 1e-9, "○", "×"
HEAD = {"lines": "線の値段(入る時と、そこから延ばした 1 時間後)。", "e0e1": "比べる入り方 e0・e1 の損切り・利確(今の決まり)。", "k": "三角の線に触れた形と、両側に置く注文(今の決まり)。"}


class Ctx:
    def __init__(self):
        self.d = A.load()[2]
        self.T = rd("step_cy_trades.csv.gz"); self.bl = rd("step_bl_tri.csv.gz").set_index("id")
        self.pre = rd("step_bj_pre.csv.gz").set_index("id"); self._S = None
        m1 = A.load()[0]; self.mt = m1.t.values.astype("datetime64[ns]"); self.sp = (m1.AskOpen - m1.BidOpen).values.astype(float)

    @property
    def S(self):
        if self._S is None: self._S = V.scenes()[1]
        return self._S

    def tri_fn(self, i, upper):
        """三角の線(上か下)の値段。5分足の番号 j の所。step_cv_build.tri_check と同じ式。"""
        q = self.bl.loc[i]; k = "upper" if upper else "lower"; end = self.d.end[q.tf]; e5 = self.d.end["M5"]
        ia, ib = (int(np.searchsorted(end, NS(q[f"{k}_{x}_t"]), "left")) for x in "ab")
        va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
        return lambda j: va + (vb - va) / (ib - ia) * (int(np.searchsorted(end, e5[j], "left")) - ia)

    def fn(self, i, side):
        """数える行の線(抜けた線)。-> (5分足の番号の関数, 斜めの作り方の行か)"""
        if i.startswith("BL"): return self.tri_fn(i, side == "買い"), True
        x, G, B3 = self.S[i]; s = J.scene(self.d, x, G, B3[i])
        return s["fn"], s["r"].type == "1"


def line_of(c, i):
    """royal_engine_by_designer の line(j, t) に渡す関数。j(engine の番号)は使わず、足の終わりの時刻 t で引く。"""
    side = c.T.loc[c.T.id == i, "向き"].iat[0]; fn = c.fn(i, side)[0]; e5 = c.d.end["M5"]
    return lambda j, t: np.array([fn(int(k)) for k in np.searchsorted(e5, np.atleast_1d(t), "left")])


def one_lines(c, r):
    fn, slant = c.fn(r["id"], r["向き"]); n = c.d.n_at("M5", NS(r["入る時刻_utc"])); e5 = c.d.end["M5"]
    later = min(n - 1 + 12, len(e5) - 1)
    return dict(id=r["id"], 線の種類=r["線の種類"], 延ばす線=OK if slant else NG, 線の値段_入る時=round(float(fn(n - 1)), 3), 線の値段_12本後=round(float(fn(later)), 3))


def levels(c, T, sg, E, px):
    """損切り px(山谷の1pip外、置けなければ None)と、値段 E より先の一番近い壁。-> 列"""
    ok = px is not None and sg * (E - px) > EPS
    tp, kind = Y.nearest(Y.walls(c.d, T, sg, E), sg)
    o = dict(px=round(E, 3), stop=px if ok else "", target=tp, target_kind=kind, risk_pips="", rr="", 二倍以上="")
    if ok:
        risk, _gain, rr = V.ratio(sg, E, px, tp); o.update(risk_pips=risk, rr=round(rr, 2), 二倍以上=OK if rr >= 2 - 1e-9 else NG)
    return o


def one_e0e1(c, r):
    i = r["id"]; o = dict(id=i, 向き=r["向き"])
    if i.startswith("BL"): return dict(o, e0_status="対象外(三角)", e1_status="対象外(三角)")
    x, G, B3 = c.S[i]; p = c.pre.loc[i]; sg = 1 if r["向き"] == "買い" else -1
    for e, t, E, st in (("e0", p.e0_t, p.e0_px, p.e0_status), ("e1", p.e1_t, p.e1_px, p.e1_status), ("e2", r["入る時刻_utc"], r["入る値段"], "入る")):
        o[f"{e}_status"] = st
        if st != "入る": continue
        T = NS(t); _s, px, _sw, _p = V.stop_at(c.d, x, G, B3, T)
        o.update({f"{e}_t": str(T)[:16], **{f"{e}_{k}": v for k, v in levels(c, T, sg, float(E), px).items()}})
    return o


def tri_levels(c, i, T, sg, E):
    s = A3.swing_stop(c.d, T, sg, c.tri_fn(i, sg > 0), 2)
    return levels(c, T, sg, E, None if s is None else round(s[1] - sg * PIP, 3))


def one_k(c, i):
    q = c.bl.loc[i]; o = dict(id=i, k_status=q.k_status, pre_broken=q.pre_broken, k_side=q.k_side, k_t=q.k_t, k_after_apex=q.k_after_apex)
    if q.k_status != "触れた" or not q.k_entry_px: return o
    T = NS(q.k_t); sg = 1 if q.k_side == "上" else -1
    o.update({f"k_{k}": v for k, v in tri_levels(c, i, T, sg, float(q.k_entry_px)).items()})
    o.update(k_stop_old=q.k_stop_px, k_t10_old=q.k_t10_px)
    # 両側に置いてあった注文: 触れた時点の上の線(買い)・下の線(売り)。買いは差(Ask-Bid)を足す
    e5 = c.d.end["M5"]; j = int(np.searchsorted(e5, T, "right")); j = min(j, len(e5) - 1)
    up, lo = c.tri_fn(i, True)(j), c.tri_fn(i, False)(j); k = int(np.searchsorted(c.mt, T, "left")); assert c.mt[k] == T; spread = float(c.sp[k])
    for name, s2, E in (("buy", 1, up + spread), ("sell", -1, lo)):
        o.update({f"w2_{name}_{key}": v for key, v in tri_levels(c, i, T, s2, round(E, 3)).items()})
    return o


def items(c, kind):
    return list(c.bl.index) if kind == "k" else c.T.to_dict("records")


ONE = dict(lines=one_lines, e0e1=one_e0e1, k=one_k)


def save(kind, rows):
    R = pd.DataFrame(rows)
    if kind == "k":
        g = R.merge(c_keys(), on="id", how="left"); first = {}
        R["k_key_first"] = [first.setdefault(key, i) if st == "触れた" else "" for i, st, key in zip(g.id, g.k_status, g.key)]
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。D65: {HEAD[kind]}入る前の列だけ。勝ち負けは計算していない。作り方 code/step_d65_cols.py。\n"
    (TAB / f"step_d65_{kind}.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    return R


def c_keys():
    b = rd("step_bl_tri.csv.gz")
    return pd.DataFrame(dict(id=b.id, key=b.tf + "|" + b.upper_a_t + b.upper_b_t + b.lower_a_t + b.lower_b_t + b.k_t + b.k_side))


if __name__ == "__main__":
    import time
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "test":
        t0 = time.time(); c = Ctx(); ids = c.T.to_dict("records")
        pick = [ids[int((j + .5) * len(ids) / 20)] for j in range(20)]; pick[-1] = ids[[r["id"][:2] for r in ids].index("BL")]
        _ = c.S; print("読み込み", round(time.time() - t0, 1), "秒")
        t0 = time.time(); L = [one_lines(c, r) for r in pick]; print("lines", round(time.time() - t0, 1), "秒")
        t0 = time.time(); E = [one_e0e1(c, r) for r in pick]; print("e0e1", round(time.time() - t0, 1), "秒")
        t0 = time.time(); K = [one_k(c, i) for i in list(c.bl.index)[::22][:20]]; print("k", round(time.time() - t0, 1), "秒")
        bad = []; n = 0
        for r, l, e in zip(pick, L, E):
            if r["形"] != "e2": continue
            n += 1; p = c.pre.loc[r["id"]]
            if abs(float(e["e2_stop"] or 0) - float(r["損切り"])) > 1e-6 or abs(float(e["e2_target"]) - float(r["利確"])) > 1e-6: bad.append(("e2", r["id"], e["e2_stop"], r["損切り"], e["e2_target"], r["利確"]))
            lp = c.fn(r["id"], r["向き"])[0](c.d.n_at("M5", NS(p.e0_t)) - 1)
            if abs(round(float(lp), 3) - float(p.e0_line_px)) > 1e-6: bad.append(("線", r["id"], lp, p.e0_line_px))
            got = line_of(c, r["id"])(None, np.array([c.d.end["M5"][c.d.n_at("M5", NS(r["入る時刻_utc"])) - 1]]))[0]
            if abs(got - l["線の値段_入る時"]) > 6e-4: bad.append(("line_of", r["id"], got, l["線の値段_入る時"]))
        print("e2 の行", n, "で、損切り・利確・線の値段の違い", len(bad), bad[:8])
        k = pd.DataFrame(K); print(k.k_status.value_counts().to_dict()); t = k[k.k_status == "触れた"]
        if len(t): print("k 触れた", len(t), "損切りが前の表と違う", int((pd.to_numeric(t.k_stop, errors="coerce").round(3).fillna(-1) != pd.to_numeric(t.k_stop_old, errors="coerce").round(3).fillna(-1)).sum()),
                         "利確が前の表と違う", int((pd.to_numeric(t.k_target).round(3) != pd.to_numeric(t.k_t10_old, errors="coerce").round(3)).sum()))
        print(pd.DataFrame(E)[["id", "e0_status", "e1_status"]].head(20).to_string(index=False))
    elif mode == "part":
        kind, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); c = Ctx(); got = items(c, kind)[i::n]
        (WORK / f"{kind}_{i}_{n}.pkl").write_bytes(pickle.dumps([ONE[kind](c, r) for r in got])); print(kind, i, len(got))
    elif mode == "merge":
        kind = sys.argv[2]; c = Ctx(); rows = [r for f in sorted(WORK.glob(f"{kind}_*.pkl")) for r in pickle.loads(f.read_bytes())]
        order = [x if kind == "k" else x["id"] for x in items(c, kind)]
        R = pd.DataFrame(rows).set_index("id"); assert R.index.is_unique and len(R) == len(order), (len(R), len(order))
        R = save(kind, R.loc[order].reset_index().to_dict("records")); print(kind, R.shape)
