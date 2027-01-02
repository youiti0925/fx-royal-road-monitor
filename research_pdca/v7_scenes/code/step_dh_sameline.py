"""実験。観測専用 / READY通知不可 / 売買未使用。手順DH: 数える表(step_cy_trades、2,799 行)の各行に「同じ線で前 24 時間にどう入ったか」の列を作る。勝ち負け・入った後の値動きは読まない。行は減らさない。
同じ線(列名そのまま): 線の種類の字が同じで、水平・首は値段が同じ(小数3桁)、斜め・型の線・三角は今の入る時刻での値段の差が 5分足ATR の半分以内(AI の仮)。
_near の列(AI が足した): 線の種類を見ず、今の入る時刻での値段の差が 5分足ATR の半分以内。
前の行 = 落ちた行を除き、入る時刻が今より前で 24 時間以内。主 = 数える組が「主」、all = 主+重ね。
flip_n24 = 前の行(時刻順)に今の行を足した向きの並びで、向きが入れ替わった回数。line_cross_n24 = 前 24 時間に閉じた 5 分足の終値が今の行の線をまたいだ回数(数え方は step_ba_table.crossings と同じ)。
python3 -B step_dh_sameline.py build / cut FROM TO"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


CB = _load("v7dhcb", HERE / "code/step_co_build.py"); CY = _load("v7dhcy", HERE / "code/step_cy_build.py")
CJ, A, V = CB.CJ, CY.A, CY.V
np, pd, TAB, NS = CY.np, CY.pd, HERE / "tables", CY.NS
BP = CJ.K.BP
TABLE = TAB / "step_dh_sameline.csv.gz"
H24 = np.timedelta64(24, "h")
MIN_ = np.timedelta64(1, "m")


def read(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def load():
    y = read("step_cy_trades.csv.gz"); assert len(y) == 2799 and y.id.is_unique
    y["t"] = pd.to_datetime(y.入る時刻_utc).values.astype("datetime64[ns]")
    return y.set_index("id", drop=False).rename_axis("key"), CJ.lines_of(), {r["id"]: r for r in read("step_bl_tri.csv.gz").to_dict("records")}


def line_fn(d, q, rows, tri):
    """-> (斜めか, 5分足の番号 j -> 線の値段)。線はその行の入る時刻までの物。"""
    sg = 1 if q.向き == "買い" else -1; e5 = d.end["M5"]
    if q.形 == "c":
        r = tri[q.id]; tf = r["tf"]; end = d.end[tf]; k = "upper" if r["c_side"] == "上" else "lower"
        ia, ib = (int(np.searchsorted(end, NS(r[f"{k}_{n}_t"]), "left")) for n in "ab")
        assert max(ia, ib) < len(end)
        pa = float(r[f"{k}_a_px"]); ln = (ia, pa, ib, (float(r[f"{k}_b_px"]) - pa) / (ib - ia))
        return True, lambda j: BP.straight(ln, end, tf, e5[j])
    x, r = rows[q.id]
    kind, f, _s = CJ.K.row_line(d, np.datetime64(q.t, "ns"), r, sg)
    return r.type == "1", f


def crossings(d, T, f, slant):
    e = d.end["M5"]; a = int(np.searchsorted(e, T - H24, "right")); b = d.n_at("M5", T)
    v = np.array([f(j) for j in range(a, b)]) if slant else f(0)
    s = np.sign(np.round(d.arr["M5"][3][a:b] - v, 6)); s = s[s != 0]
    return int((np.diff(s) != 0).sum())


def one(d, i, y, pool, rows, tri, cache):
    """pool = 前の行の候補(落ちた行を除く、時刻順)。"""
    def fn(k):
        if k not in cache: cache[k] = line_fn(d, y.loc[k], rows, tri)
        return cache[k]
    q = y.loc[i]; T = np.datetime64(q.t, "ns"); n5 = d.n_at("M5", T); j = n5 - 1; half = .5 * float(d.X["atr"]["M5"][j])
    slant, f = fn(i); px = f(j)
    prior = pool[(pool.t < T) & (pool.t >= T - H24)]
    strict, near = [], []
    for p in prior.itertuples():
        s2, f2 = fn(p.id); gap = abs(f2(j) - px)
        if gap <= half + 1e-9: near.append(p)
        if p.線の種類 == q.線の種類 and (gap <= half + 1e-9 if slant else gap < 5e-4): strict.append(p)
    o = dict(id=i, 線の値段_入る時=f"{px:.3f}", 斜め="○" if slant else "×", line_cross_n24=crossings(d, T, f, slant))
    for suf, got in (("", strict), ("_near", near)):
        sides = [p.向き for p in got] + [q.向き]
        last = got[-1] if got else None
        o.update({f"same_line_prev_n_main{suf}": sum(p.数える組 == "主" for p in got), f"same_line_prev_n_all{suf}": len(got),
                  f"same_line_prev_side{suf}": "" if last is None else "同じ" if last.向き == q.向き else "逆",
                  f"same_line_prev_min{suf}": "" if last is None else int((T - np.datetime64(last.t, "ns")) / MIN_),
                  f"same_line_prev_id{suf}": "" if last is None else last.id,
                  f"flip_n24{suf}": sum(a != b for a, b in zip(sides, sides[1:]))})
    return o


def the_pool(y):
    return y[y.CY != "落ちた"].sort_values(["t", "id"], kind="stable")


def build():
    y, rows, tri = load(); m1, _c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    pool = the_pool(y); cache = {}
    R = pd.DataFrame([one(d, i, y, pool, rows, tri, cache) for i in y.index])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DH: 同じ線の前 24 時間。勝ち負けは読んでいない。code/step_dh_sameline.py\n"
    TABLE.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    # 元の数え方・元の線の値段と合うか
    bn = read("step_bn_events.csv.gz").set_index("id"); flat = R[R.斜め == "×"]
    d1 = sum(crossings(d, y.t[i].to_datetime64(), cache[i][1], False) != A.crossings(d, y.t[i].to_datetime64(), float(bn.line_px[i])) for i in flat.id)
    gap = []
    for i in R.id[R.斜め == "○"]:
        t = NS(bn.brk_t[i]); gap.append((100 * abs(cache[i][1](d.n_at("M5", t) - 1) - float(bn.line_px[i])), i))
    print("行", len(R), "斜め", int((R.斜め == "○").sum()), "| 水平・首: step_ba_table.crossings と違う", d1, "/", len(flat),
          "| 斜め: 抜けた時刻の線の値段が bn の表と 0.1pips より違う", sum(g > .1 for g, _ in gap), "/", len(gap), "最大pips", round(max(gap)[0], 2))
    for c in ("same_line_prev_n_all", "same_line_prev_n_all_near"): print(c, "1以上の行", int((R[c] > 0).sum()))


def cut(a, b):
    y, rows, tri = load(); _m1, _c, d = A.load()
    R = read(TABLE.name).set_index("id", drop=False); pick = np.random.RandomState(20270135).choice(y.index.values, 200, replace=False)[a:b]
    bad = []
    for i in pick:
        T = y.t[i].to_datetime64(); dc = V.cut_d(d, T); assert all(dc.end[tf][-1] <= T for tf in ("M5", "M15", "H1", "H4"))
        yc = y[y.t <= T]
        o = one(dc, i, yc, the_pool(yc), rows, tri, {})
        diff = [k for k, v in o.items() if str(v) != R.at[i, k]]
        if diff: bad.append((i, diff[:3]))
    print("後の足と後の行を消して作り直し", a, b, len(pick), "違う行", len(bad), bad[:5])


if __name__ == "__main__":
    if sys.argv[1] == "build": build()
    else: cut(int(sys.argv[2]), int(sys.argv[3]))
