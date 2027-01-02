"""実験。観測専用 / READY通知不可 / 売買未使用。手順DO の続き: 指標を止めて (1) 三角446行の「確かめ」の列、(2) 三角を見つける所を2か月、(3) 線の行を残り2,393行全部。
止め方は step_do_k44 と同じ。勝ち負けは計算しない。1回の実行は仕事40秒まで(途中から続く)。
python -B step_do_k44b.py tri / scan / lines / merge"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


K = _load("do2_k", "step_do_k44.py"); SC = _load("do2_sc", "step_bl_scan.py")
np, pd, rd, NS, E2, V, CY, CX, BE = K.np, K.pd, K.rd, K.NS, K.E2, K.V, K.CY, K.CX, K.BE
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/do2")
BUDGET, MONTHS, SEED, N_MORE = 40, ("2022-09", "2023-05"), 45, 2393
T0 = time.time()


def setup():
    m1, c, d = V.A.load(); assert str(m1.t.max()) < "2024-02-01"
    d = BE.stripped(d); del c
    V.A.load = CY.A.load = K.BN.A.load = SC.A.load = lambda *a, **kw: (m1, None, d)
    got = K.block(); assert got
    return m1, d


def keep(name):
    p = WORK / f"{name}.pkl"
    return p, pickle.loads(p.read_bytes()) if p.exists() else {}


def save(p, S, todo_left, name):
    p.write_bytes(pickle.dumps(S)); (WORK / f"{name}.done").unlink(missing_ok=True)
    if not todo_left: (WORK / f"{name}.done").write_text("")
    print(name, "済", len(S), "残り", todo_left, "止まった", len(K.HITS), f"{time.time() - T0:.0f}秒", flush=True)


def tri():
    m1, d = setup(); cm = CX.L.arrays(m1); start = time.time()
    Y = rd("step_bl_tri.csv.gz"); C2 = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); p, S = keep("tri")
    todo = [i for i in Y.id if i not in S]; Y = Y.set_index("id", drop=False)
    for n, i in enumerate(todo):
        if time.time() - start > BUDGET: break
        o, _h = CX.confirmed(d, cm, Y.loc[i]); r = C2.loc[i]
        cols = [c_ for c_ in o if c_.startswith("確かめ")]
        S[i] = dict(違う列="・".join(c_ for c_ in cols if not K.same(r[c_], o[c_])), 二倍=r["確かめ_2倍以上"], 前の106=r["数える表の106"],
                    向き=o["確かめ_向き"], 入る時刻_utc=o["確かめ_入る時刻"], 入る値段=o["確かめ_入る値段"], 損切り=o["確かめ_損切り"], 利確=o["確かめ_利確"])
    save(p, S, sum(i not in S for i in Y.id), "tri")


def scan():
    """月の足の終わりごとに read.pattern を当てる(M15・M5)。"""
    m1, d = setup(); start = time.time(); p, S = keep("scan")
    todo = []
    for mon in MONTHS:
        a_, z = np.datetime64(mon, "M").astype("datetime64[ns]"), (np.datetime64(mon, "M") + 1).astype("datetime64[ns]")
        for tf in ("M15", "M5"):
            e = d.end[tf]; a, b = int(np.searchsorted(e, a_, "right")), int(np.searchsorted(e, z, "right"))
            todo += [(mon, tf, i, min(i + 200, b)) for i in range(a, b, 200)]
    for key in todo:
        if key in S: continue
        if time.time() - start > BUDGET: break
        S[key] = SC.scan(d, key[1], key[2], key[3])
    save(p, S, sum(k not in S for k in todo), "scan")


def lines():
    m1, d = setup(); start = time.time(); p, S = keep("lines"); m = E2.B.arrays(m1)
    t, first = K.line_rows(); rest = t[(t["形"] == "e2") & ~t.id.isin(set(first.id))]
    pick = rest.iloc[np.sort(np.random.RandomState(SEED).choice(len(rest), N_MORE, replace=False))].to_dict("records")
    todo = [r for r in pick if r["id"] not in S]
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id")
    tabs = {name: E2.B.rows_of(name) for name in V.A.NAMES}
    idx = {name: {x.id: x for x in v[0].itertuples(index=False)} for name, v in tabs.items()}
    for r in todo:
        if time.time() - start > BUDGET: break
        i = r["id"]; name = next(nm for nm in V.A.NAMES if i in idx[nm]); X, G, _b, B2, B3 = tabs[name]; x = idx[name][i]
        o = E2.one(d, m, x, G, B2[i], B3[i]); sg = 1 if x.side == "買い" else -1
        Te = NS(o.get("e2_t") or r["入る時刻_utc"]); E = float(o.get("e2_px") or r["入る値段"])
        _s, px, _sw, _p = V.stop_at(d, x, G, B3, Te); tp, _k = CY.nearest(CY.walls(d, Te, sg, E), sg)
        risk, gain = round(100 * sg * (E - (px if px is not None else E)), 1), round(100 * sg * (tp - E), 1)
        new = {"向き": x.side, "入る時刻_utc": str(Te)[:16], "入る値段": E, "損切り": "" if px is None else px, "利確": tp}
        bad = [c_ for c_, v in new.items() if not K.same(r[c_], v)]
        if o["e2_status"] != r["e2_status"] or o["e2_status"] != e2.e2_status[i]: bad.append("e2_status")
        if pre.side[i] != r["向き"]: bad.append("向き(pre)")
        if (risk > 0 and gain / risk >= 2 - 1e-9) != (r["CY"] != "落ちた"): bad.append("表に入る/落ちる")
        S[i] = dict(違う列="・".join(bad), **new)
    save(p, S, sum(r["id"] not in S for r in pick), "lines")


def merge():
    T = keep("tri")[1]; L = keep("lines")[1]; Sc = keep("scan")[1]
    R = pd.DataFrame([dict(kind="三角446確かめ", id=i, **v) for i, v in T.items()] + [dict(kind="線の残り", id=i, **v) for i, v in L.items()])
    old = rd("step_do_k44.csv.gz")
    q = R[R.kind == "三角446確かめ"]; two = q[q.二倍 == "○"]
    had = set(old.id[old.kind == "三角確かめ後"])
    print("三角", len(q), "違う行", int((q.違う列 != "").sum()), "確かめ2倍以上○", len(two), "うち違う行", int((two.違う列 != "").sum()), "前の93に入っていた", int(two.id.isin(had).sum()), "初めて", int((~two.id.isin(had)).sum()))
    z = R[R.kind == "線の残り"]; print("線の残り", len(z), "違う行", int((z.違う列 != "").sum()), "前の300と重なり", len(set(z.id) & set(old.id[old.kind == "線"])))
    Y = rd("step_bl_tri.csv.gz"); names = []
    for mon in MONTHS:
        got = {}
        for key in sorted((k for k in Sc if k[0] == mon), key=lambda k: (k[1], k[2])):
            for kk, g in Sc[key].items():
                if kk not in got: got[kk] = g
        d_end = None
        names.append((mon, got))
    m1, d = setup()
    lookup = {}
    for y in Y.to_dict("records"):
        lookup[(y["tf"], y["upper_a_t"], y["upper_b_t"], y["lower_a_t"], y["lower_b_t"])] = y
    ts = K.CX.L.ts
    for mon, got in names:
        a_, z_ = mon, str(np.datetime64(mon, "M") + 1)
        found = {}
        for (tf, ua, ub, la, lb), g in got.items():
            e = d.end[tf]; found[(tf, ts(e[ua]), ts(e[ub]), ts(e[la]), ts(e[lb]))] = g
        inmon = {k for k, y in lookup.items() if a_ < y["found_t"][:7] + "~" and y["found_t"][:7] == a_}
        extra = [k for k in found if k not in lookup]
        miss = [k for k in inmon if k not in found]
        diff, earlier = [], 0
        for k, g in found.items():
            y = lookup.get(k)
            if y is None: continue
            F = ts(d.end[g["tf"]][g["n_found"] - 1])
            if y["found_t"] < F: earlier += 1; continue
            bad = [n for n, v in (("found_t", F), ("found_ago_bars", g["ago"]), ("name", g["name"]), ("upper_a_px", round(g["U"][1], 3)), ("lower_a_px", round(g["Dn"][1], 3))) if not K.same(y[n], v)]
            if bad: diff.append((y["id"], bad))
        print(mon, "見つかった三角", len(found), "表のこの月に最初に見つけた行", len(inmon), "表に無い", len(extra), "見つからない", len(miss), "月の前から表にある", earlier, "中身が違う", len(diff), diff[:5])
    print("止まった回数(この実行)", len(K.HITS))
    keepold = R
    (HERE / "tables/step_do_k44b.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順DO の続き: 三角446の確かめの列と線の残り2,393行を、指標を止めて作り直した物と違う列。勝ち負けは計算していない。作り方 code/step_do_k44b.py。\n" + keepold.to_csv(index=False)).encode(), mtime=0))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    dict(tri=tri, scan=scan, lines=lines, merge=merge)[sys.argv[1]]()
