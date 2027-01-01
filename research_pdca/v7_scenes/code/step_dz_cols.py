"""実験。観測専用 / READY通知不可 / 売買未使用。手順DZ(D65): 所有者の決まり 1・4・14・25・30・34 で列が無かった所を足す。2,888 行。勝ち負けは画面に出さず、列にもしない。
入る前の列は pre_、入った後の列は 後_。作り方は前からある部品をそのまま呼ぶ: 印は step_bj_table.signs、降りる合図と入り直しは royal_engine_by_designer、線の値段は step_d65_cols.Ctx.fn。
python -B step_dz_cols.py cache | chunk | table | test"""
import gzip
import importlib.util
import os
import pickle
import sys
import time
from types import SimpleNamespace
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dz")
os.chdir(HERE.parents[1])                                              # royal_engine は相対の道で足を読む


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


RE = _load("dzre", "royal_engine_by_designer.py"); D65 = _load("dzd65", "step_d65_cols.py"); B = _load("dzbj", "step_bj_table.py")
np, pd, EPS = D65.np, D65.pd, RE.EPS
OK, NG = "○", "×"
J = ("j1", "j1_bars", "j2", "j2_min_ago", "j3", "j3_with_pips", "j3_against_pips", "j4", "j4r", "j5", "j5b", "j6")


def rd(f, **k):
    return pd.read_csv(TAB / f, dtype=str, keep_default_na=False, **(k or dict(comment="#")))


def rows():
    cy = rd("step_cy_trades.csv.gz", skiprows=1); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
    R = cy[["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"]].to_dict("records")
    for i in rd("step_cx2_trirows.csv.gz").id:
        x = conf.loc[i.replace("_cf", "")]
        R.append(dict(id=i, 形="cf", 向き={"上": "買い", "下": "売り"}[x["確かめ_向き"]], 入る時刻_utc=x["確かめ_入る時刻"], 入る値段=x["確かめ_入る値段"], 損切り=x["確かめ_損切り"], 利確=x["確かめ_利確"], brk=x["届いた足_終わり"]))
    assert len(R) == 2888
    return R


def cache():
    """行の線(場面の線の表の1行)だけを控える。場面の読み込みに30秒以上かかるので1回だけ。"""
    c = D65.Ctx(); out = {}
    for i in rd("step_cy_trades.csv.gz", skiprows=1).query("形 == 'e2'").id:
        X, G, B3 = c.S[i]
        q = next(G[(X.time_utc, X.side, X.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
        out[i] = (X.time_utc, X.side, q._asdict())
    (WORK / "lines.pkl").write_bytes(pickle.dumps(out)); print(len(out))


class Lines:
    """D65.Ctx.fn と同じ線の値段(手順BJ の scene と同じ line_fn)。"""
    def __init__(self, c):
        self.c = c; self.L = pickle.loads((WORK / "lines.pkl").read_bytes())

    def __call__(self, i, side):
        T, sd, q = self.L[i]
        return D65.A3.line_fn(self.c.d, np.datetime64(T, "ns"), SimpleNamespace(**q), 1 if sd == "買い" else -1)


class Ctx:
    def __init__(self):
        self.G = RE.Engine(); self.c = D65.Ctx(); self.fn = Lines(self.c)
        m1 = D65.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
        self.m = B.arrays(m1); self.d = self.c.d
        self.e2 = rd("step_bj_e2.csv.gz").set_index("id")


def line_idx(c, fn):
    e5 = c.d.end["M5"]
    return lambda j, t: np.array([fn(int(k)) for k in np.searchsorted(e5, np.atleast_1d(t), "left")])


def hits(G, style, s, k0, line, upto):
    """royal_engine.exit_bar と同じ式で、持っている間の合図が出た 5分足を全部。最初の1本は exit_bar と一致を確かめる。"""
    a = int(np.searchsorted(G.e, G.t[k0], "right")); b = int(np.searchsorted(G.e, upto, "right")); j = np.arange(a, b); c = G.c[j]
    if style == "xB": h = s * (c - G.sw[s][j]) < -EPS
    elif style == "xC":
        d = s * (c - G.ma[j]); arm = s * (G.c[a - 1] - G.ma[a - 1]) >= 0; h = (d < -EPS) & (arm | (np.cumsum(d >= 0) > 0))
    else: h = s * (c - line(j, G.e[j])) < -.25 * G.atr[j] - EPS
    got = j[h]; first = G.exit_bar(style, s, k0, line, upto)
    assert (first is None and not len(got)) or int(got[0]) == first
    return got


def state(v):
    return "得" if v > 1e-6 else "損" if v < -1e-6 else "同じ"


def one(x, r, G=None, m=None, d=None):
    G = x.G if G is None else G; m = x.m if m is None else m; d = x.d if d is None else d
    i, f = r["id"], r["形"]; s = 1 if r["向き"] == "買い" else -1; E, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    o = dict(id=i, 形=f, pre_stop_pips=round(100 * s * (E - stop), 1), pre_tp_pips=round(100 * s * (tp - E), 1))
    a = int(np.searchsorted(G.e, T, "right"))                          # 入る時刻までに閉じた 5分足の次
    o["pre_平均線の側"] = "正しい側" if s * (G.c[a - 1] - G.ma[a - 1]) >= 0 else "逆の側"
    tri = f in ("c", "cf"); base = i.replace("_cf", "")
    fn = x.c.tri_fn(base, s > 0) if tri else x.fn(i, r["向き"])
    e5 = x.c.d.end["M5"]; n = int(np.searchsorted(e5, T, "right"))
    o["pre_抜けた線の値段"] = round(float(fn(n - 1)), 3)
    if tri:
        o["pre_上の線"], o["pre_下の線"] = (round(float(x.c.tri_fn(base, up)(n - 1)), 3) for up in (True, False))
    # 1分足の6つの印(決まり30・34)。e2 の行は今の表のまま、確かめ後の三角は同じ関数で作る
    if f == "e2":
        y = x.e2.loc[i]; assert y.e2_t[:16] == r["入る時刻_utc"][:16], i
        o.update({f"pre_{k}": y[f"e2_{k}"] for k in J})
    elif f == "cf":
        brk = r["brk"]; ib = int(np.searchsorted(d.end["M5"], np.datetime64(brk, "ns"), "left"))
        ke = int(np.searchsorted(m["t"], T, "left"))
        got = B.signs(d, m, dict(sg=s, fn=fn, jt=ib), ke, brk)
        o.update({f"pre_{k}": str(got[k]) for k in J})
    return o


def after(x, r):
    G = x.G; i, f = r["id"], r["形"]; s = 1 if r["向き"] == "買い" else -1; E, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    o = {}; k0 = int(np.searchsorted(G.t, T, "left")); tri = f in ("c", "cf"); base = i.replace("_cf", "")
    line = line_idx(x.c, x.c.tri_fn(base, s > 0) if tri else x.fn(i, r["向き"]))
    end = G.sim(s, k0, stop, tp)                                        # 終わる分の番号だけ使う(理由は捨てる)
    ke, done = end[1], end[2] is not None; upto = G.t[ke]; out_open = G.side(s)[0]
    for sty in ("xB", "xC", "xD"):
        got = hits(G, sty, s, k0, line, upto)
        q = np.searchsorted(G.t, G.e[got], "left"); keep = (q < len(G.t)) & (q <= ke); got, q = got[keep], q[keep]
        pl = [state(s * (float(out_open[k]) - E)) for k in q]
        o[f"後_{sty}_時刻"] = str(G.e[got[0]])[:16] if len(got) else ""
        o[f"後_{sty}_最初"] = pl[0] if pl else "出ない"
        o[f"後_{sty}_得の間"], o[f"後_{sty}_損の間"] = (OK if v in pl else NG for v in ("得", "損"))
        res = "対象外"
        if len(got):
            y = G.sim(s, k0, stop, tp, sty, line)
            if y[0] == "形": res = OK if G.reenter(s, k0, y, stop, tp) is not None else NG
        o[f"後_{sty}_入り直し"] = res
    if tri:
        other = line_idx(x.c, x.c.tri_fn(base, s < 0))
        a = int(np.searchsorted(G.e, G.t[k0], "right")); b = int(np.searchsorted(G.e, upto, "right")); j = np.arange(a, b)
        o["後_反対の線を終値で抜けた"] = OK if len(j) and bool((s * (G.c[j] - other(j, G.e[j])) < -EPS).any()) else NG
    good, bad = G.side(s)[2], G.side(s)[1]
    z = int(np.searchsorted(G.t, G.t[ke] + np.timedelta64(120, "m"), "right"))
    if done and z > ke + 1:
        o["後_終わった後120分_向きへpips"] = round(100 * float((s * (good[ke + 1:z] - E)).max()), 1)
        o["後_終わった後120分_逆へpips"] = round(100 * float((s * (E - bad[ke + 1:z])).max()), 1)
    return o


def moment_marks():
    """手順DD の分ごとの記録から、降りる合図が得の間・損の間のどちらで出たか(決まり4)。"""
    out = {}
    for k in (0, 1, 2, 3, "cf"):
        g = pd.read_csv(TAB / f"step_dd_all_after_{k}.csv.gz")
        on = dict(s1=g.miss_since_new_high >= 2, s2=g.push_pips < g.prev_push_pips, s3=g.wall_reject == 1,
                  s4=(g.last_body_pips < 0) & (-g.last_body_pips > g.in_body_pips), dip=g.dip_broken_now == 1)
        for name, mask in on.items():
            z = g.loc[mask, ["id", "pl_R"]]
            first = z.groupby("id").pl_R.first(); win = set(z.id[z.pl_R > 0]); lose = set(z.id[z.pl_R < 0])
            for i in g.id.unique():
                o = out.setdefault(i, {})
                o[f"後_{name}_最初"] = state(float(first[i])) if i in first.index else "出ない"
                o[f"後_{name}_得の間"] = OK if i in win else NG; o[f"後_{name}_損の間"] = OK if i in lose else NG
    return out


def chunk():
    t0 = time.time(); p = WORK / "done.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    x = Ctx(); R = rows(); t1 = time.time()
    for r in R:
        if r["id"] in done: continue
        done[r["id"]] = dict(one(x, r), **after(x, r))
        if time.time() - t1 > 38: break
    p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def table():
    done = pickle.loads((WORK / "done.pkl").read_bytes()); R = rows(); mk = moment_marks()
    X = pd.DataFrame([dict(done[r["id"]], **mk.get(r["id"], {})) for r in R]).fillna("")
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DZ(D65)の足りない列。pre_=入る前、後_=入った後。勝ち負けの列は無い。作り方 code/step_dz_cols.py。\n"
    (TAB / "step_dz_cols.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print(len(X), len(X.columns), "列。値のある行:", {c: int((X[c] != "").sum()) for c in ("pre_j1", "pre_上の線", "後_xB_最初", "後_s1_最初", "後_反対の線を終値で抜けた", "後_終わった後120分_向きへpips")})


def test():
    x = Ctx(); R = rows(); rng = np.random.RandomState(20270110); t0 = time.time()
    m1 = D65.A.load()[0]; done = pickle.loads((WORK / "done.pkl").read_bytes())
    cf = [r for r in R if r["形"] == "cf"]; n = bad = 0
    for r in [cf[i] for i in rng.permutation(len(cf))[:30]]:             # 入る足は始値だけ残して、後の足を全部消す(手順BJ と同じ切り方)
        last = pd.Timestamp(r["入る時刻_utc"]); m2 = m1[m1.t <= last].reset_index(drop=True).copy()
        for side in ("Bid", "Ask"):
            for k in ("High", "Low", "Close"): m2.loc[m2.index[-1], side + k] = m2[side + "Open"].iat[-1]
        d2 = B.read.prep(B.read.v5.C(m2, last))
        got = one(x, r, m=B.arrays(m2), d=d2)
        diff = [k for k, v in got.items() if k.startswith("pre_j") and str(v) != str(done[r["id"]][k])]
        n += 1; bad += bool(diff)
        if diff: print("違う", r["id"], diff)
        if time.time() - t0 > 40: break
    # e2 の行: 同じ関数で作り直して、今の表の印と合うか
    e2 = [r for r in R if r["形"] == "e2"]; k = off = 0
    for r in [e2[i] for i in rng.permutation(len(e2))[:10]]:
        y = done[r["id"]]; s = 1 if r["向き"] == "買い" else -1; bj = x.e2.loc[r["id"]]
        print_ = None; fn = x.fn(r["id"], r["向き"])
        got = B.signs(x.d, x.m, dict(sg=s, fn=fn, jt=0), int(np.searchsorted(x.m["t"], np.datetime64(r["入る時刻_utc"][:16], "ns"))), "")
        off += any(str(got[c]) != bj[f"e2_{c}"] for c in ("j1", "j2", "j3", "j4", "j6")); k += 1
    print("確かめ後の三角: 後の足を消して作り直し", n, "違う行", bad, "/ e2 の印を作り直し", k, "違う行", off)


if __name__ == "__main__":
    {"cache": cache, "chunk": chunk, "table": table, "test": test}[sys.argv[1]]()
