"""実験。観測専用 / READY通知不可 / 売買未使用。手順EB: 主の線の場面ごとの、似ている場面の一覧(追記8・11)。勝ち負けは作らない・読まない。
似せ方・重み・度合いは step_de_after と同じ道具(step_cs_near.Near)をそのまま呼ぶ。相手は線の主だけ。
終わった時刻 = xA(利確か損切りまで持つ)の出た 1 分足が閉じた時刻。royal_engine の sim の「出た 1 分足」の番号だけ使い、理由と値段は捨てる。
python3 -B code/step_eb.py ends | build | check 開始 数 | pics(repo の根で走らせる)"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as gate  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
ENDS, OUT = TAB / "step_eb_ends.csv.gz", TAB / "step_eb_similar.csv.gz"
PICS = ROOT / "docs/research/v7_scenes/step_eb"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/eb")
WAYS = (("骨組み", "骨組み"), ("勢い", "勢い"), ("向き", "足ごとの向き"), ("言葉", "言葉"), ("新しい", "ただ新しい"))
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def put(X, p, head):
    p.write_bytes(gzip.compress(("# 実験。観測専用。" + head + " 作り方 code/step_eb.py。勝ち負けは読んでいない。\n" + X.to_csv(index=False)).encode(), mtime=0))


def main_rows():
    M = rd("step_dw5_main.csv.gz"); M = M[M["組_合わせ"] == "主"]
    line = M[M["形"] == "e2"].set_index("id", drop=False); assert len(line) == 1661
    return line, int((M["形"] != "e2").sum())


def end_time(G, side, t, sl, tp):
    s = 1 if side == "買い" else -1; k0 = int(np.searchsorted(G.t, np.datetime64(t[:16], "ns"), "left"))
    x = G.sim(s, k0, float(sl), float(tp))
    return "" if x[0] == "まだ" else str(G.t[x[1]] + np.timedelta64(1, "m"))[:16]


def ends():
    L, _n = main_rows(); RE = _load("ebre", "royal_engine_by_designer.py"); G = RE.Engine(); assert G.t.max() < np.datetime64("2024-02-01")
    X = pd.DataFrame([dict(id=r.id, 終わった時刻=end_time(G, r.向き, r.入る時刻_utc, r.損切り, r.利確)) for r in L.itertuples()])
    put(X, ENDS, "手順EB: 主の線の xA の終わった時刻だけ(royal_engine_by_designer.Engine.sim の出た分。今の利確=step_dw5_main)。空=データの終わりまで終わらない。")
    print("行", len(X), "終わっていない", int((X.終わった時刻 == "").sum()))


def finder(ids=None):
    """-> Near(相手 = 主の線だけ)。勢いの 0% の基準は step_de_after.finders と同じ(前の表のまま)。"""
    DE = _load("ebde", "step_de_build.py"); CS = _load("ebcs", "step_cs_near.py")
    W = DE.read_table().reset_index(drop=True); W = W[W.入り方 == "線"]
    L, _n = main_rows(); assert set(L.id) <= set(W.id)
    W = W[W.id.isin(L.id if ids is None else ids)].reset_index(drop=True)
    assert (W.set_index("id").入る時刻_utc.str[:16] == L.loc[W.id, "入る時刻_utc"].str[:16]).all()
    bp = WORK / "base.pkl"                       # 基準は前の表から一度だけ計算して控える
    if not bp.exists(): WORK.mkdir(parents=True, exist_ok=True); bp.write_bytes(pickle.dumps(CS.Near().base))
    return CS, CS.Near(ways=W, pre=W, base=pickle.loads(bp.read_bytes())), L


def lists(CS, S, L, i, e):
    rows = []; t = L.at[i, "入る時刻_utc"]
    for m, name in WAYS:
        g = S.near(i, m, e)
        head = dict(今のid=i, 今の入る時刻_utc=t, 表し方=name)
        n = 0 if g is None else len(g)
        tail = dict(相手の数=n, 足りない="比べられない" if g is None else "足りない" if n < CS.N else "")
        if not n: rows.append(dict(head, 順番=0, 相手のid="", 相手の入る時刻_utc="", 相手の向き="", 似ている度合い="", **tail)); continue
        for k, (p, v) in enumerate(g, 1):
            rows.append(dict(head, 順番=k, 相手のid=p, 相手の入る時刻_utc=L.at[p, "入る時刻_utc"], 相手の向き=L.at[p, "向き"], 似ている度合い="" if m == "新しい" else f"{v:.2f}", **tail))
    return rows


def ends_series():
    E = rd(ENDS.name); return pd.to_datetime(E.set_index("id").終わった時刻.replace("", np.nan))


def build(sec=22):
    """時間で区切って、途中を控えに置く(同じ命令を終わるまで繰り返す)。"""
    CS, S, L = finder(); e = ends_series(); _l, tri = main_rows(); t0 = time.time()
    WORK.mkdir(parents=True, exist_ok=True); p = WORK / "build.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in L.id:
        if i in done: continue
        if time.time() - t0 > sec: break
        done[i] = lists(CS, S, L, i, e)
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(L))
    if len(done) < len(L): return
    X = pd.DataFrame([r for i in L.id for r in done[i]])
    put(X, OUT, f"手順EB: 主の線 1,661 の似ている相手。相手は線の主で、今の 24 時間以上前に入り今の入る時刻までに終わった物、同じ日は 1 つ。度合い: 骨組み・勢い=%、向き=12 個中、言葉=5 個中の同じ数。三角の主 {tri} は一覧に入れていない。")
    print("行", len(X), "三角の主(入れていない)", tri)
    one = X.drop_duplicates(["今のid", "表し方"]); print(one.groupby(["表し方", "足りない"]).size().to_string())
    # 試験2: 全部の相手が決まりを守っているか
    P = X[X.相手のid != ""]; t = pd.to_datetime(P.今の入る時刻_utc); tp = pd.to_datetime(P.相手の入る時刻_utc); te = pd.to_datetime(e.reindex(P.相手のid).values)
    print("試験2 相手の行", len(P), "24時間より近い", int((tp > t - pd.Timedelta("24h")).sum()), "今までに終わっていない", int((~(te <= t.values)).sum()),
          "終わりが入りより前", int((te <= tp.values).sum()), "同じ日が2つ", int(P.assign(d=tp.dt.date).duplicated(["今のid", "表し方", "d"]).sum()),
          "自分", int((P.今のid == P.相手のid).sum()), "主でない", int((~P.相手のid.isin(L.id)).sum()))


def check(start, n):
    """試験1: 20 行。後の足と後の場面(入る時刻より後)を消して、今の場面の材料・骨組み・終わった時刻・一覧を作り直して違いを数える。
    相手の場面の材料は表のまま(表し方の道具の後の足を消す試験は手順 DE・CO)。後の場面は終わりの時刻を渡さない事で消える。"""
    DE = _load("ebde", "step_de_build.py"); m1, _c, _d = DE.A.load(); Mn, C = DE.targets(); R = DE.read_table()
    RE = _load("ebre", "royal_engine_by_designer.py"); G = RE.Engine()
    L, _t = main_rows(); lp = WORK / "lines.pkl"       # step_cj_build.lines_of は 1 分以上かかるので、選ぶ 20 行の分だけ控える
    if not lp.exists():
        from types import SimpleNamespace
        a_ = DE.CJ.lines_of(); pk = np.random.RandomState(20270136).choice(main_rows()[0].id.values, 20, replace=False)
        lp.write_bytes(pickle.dumps({i: SimpleNamespace(**a_[i][1]._asdict()) for i in pk}))
    rows = pickle.loads(lp.read_bytes()); cj = DE.Q.read("step_cj_points.csv.gz").set_index("id", drop=False); P = DE.Q.read("step_co_points.csv.gz").set_index("id", drop=False)
    full = rd(OUT.name); e = rd(ENDS.name).set_index("id").終わった時刻
    pick = np.random.RandomState(20270136).choice(L.id.values, 20, replace=False)
    WORK.mkdir(parents=True, exist_ok=True); fm = dict(t=G.t, p=G.p)
    CS, S, _L = finder(); t0 = time.time()
    for i in pick[start:start + n]:
        if (WORK / f"check_{i}.pkl").exists(): continue
        if time.time() - t0 > 500: break
        T = pd.Timestamp(L.at[i, "入る時刻_utc"]); mc = m1[m1.t < T].reset_index(drop=True); d2 = DE.A.read.prep(DE.A.read.v5.C(mc, T))
        a = DE.one(d2, DE.Q.prep_m1(mc), DE.inputs(d2, Mn.loc[[i]], C), i)
        diff = [k for k in a if str(a[k]) != R.at[i, k]]
        Ts = pd.Timestamp(cj.at[i, "T"]); assert Ts <= T; ms = m1[m1.t < Ts].reset_index(drop=True); d3 = DE.A.read.prep(DE.A.read.v5.C(ms, Ts))
        new = DE.CB.co_row(d3, rows[i], cj.loc[i].to_dict()); diff += ["骨組み:" + k for k in DE.CB.moved(P.loc[i].to_dict(), {k: new[k] for k in P.columns})]
        # 1 分足を入る時刻で切って終わった時刻を出し直す(その時刻までに終わらない物は空)
        cut = int(np.searchsorted(fm["t"], np.datetime64(T), "left")); g = RE.Engine.__new__(RE.Engine); g.t = fm["t"][:cut]; g.p = {k: v[:cut] for k, v in fm["p"].items()}
        keep = L[pd.to_datetime(L.入る時刻_utc) <= T - pd.Timedelta("24h")]
        e2 = {r.id: end_time(g, r.向き, r.入る時刻_utc, r.損切り, r.利確) for r in keep.itertuples()}
        bad_end = sum(v != (e[k] if e[k] and pd.Timestamp(e[k]) <= T else "") for k, v in e2.items())
        new_list = pd.DataFrame(lists(CS, S, L, i, pd.to_datetime(pd.Series(e2).replace("", np.nan))))
        a_ = pd.read_csv(__import__("io").StringIO(new_list.to_csv(index=False)), dtype=str, keep_default_na=False); b_ = full[full.今のid == i].reset_index(drop=True)
        same = a_.shape == b_.shape and (a_.values == b_[a_.columns].values).all()
        print("行の秒", round(time.time() - t0), file=sys.stderr, flush=True)
        res = dict(id=i, 材料の違い=len(diff), 終わった時刻の違い=int(bad_end), 一覧の違い=0 if same else 1, 相手の元=len(keep))
        (WORK / f"check_{i}.pkl").write_bytes(pickle.dumps(res)); print(res, diff[:4], flush=True)
    got = [pickle.loads(p.read_bytes()) for p in WORK.glob("check_*.pkl")]
    print("試験1 済んだ行", len(got), "違いのある行", sum(bool(r["材料の違い"] or r["終わった時刻の違い"] or r["一覧の違い"]) for r in got))


def pics():
    from PIL import Image, ImageDraw
    DP = _load("ebdp", "step_de_pics.py"); X = rd(OUT.name); L, _t = main_rows(); final = set(_load("ebco", "step_co_find.py").FINAL)
    B = DP.Book.__new__(DP.Book); B.W = DP.A.B.read_table(); B.K = DP.CH.bars(); m = DP.A.M.load_m1(); assert m.t.max() < pd.Timestamp("2024-02-01")
    B.mt = m.t.values; B.m1 = m[["BidOpen", "BidHigh", "BidLow", "BidClose"]].values
    B.L = {r.id: (r.入る値段, r.損切り, r.利確) for r in L.itertuples()}
    G = X[(X.表し方 == "骨組み") & X.順番.isin(["1", "2", "3"])]; g = {i: z for i, z in G.groupby("今のid")}
    ok = sorted(i for i, z in g.items() if len(z) == 3 and not ({i, *z.相手のid} & final))
    rng = np.random.default_rng(20270135); PICS.mkdir(parents=True, exist_ok=True)
    for n, late in enumerate((False, True), 1):
        pool = [i for i in ok if (L.at[i, "入る時刻_utc"] >= "2023-02-01") == late]; i = pool[int(rng.integers(len(pool)))]
        ids = [i] + list(g[i].相手のid); need = [B.need(j) for j in ids]; H = int(np.ceil(max(need) * 1.05))
        W_, HH = 2 * DP.BW_ + 30, 2 * (DP.BH + 60) + 110
        im = Image.new("RGB", (W_, HH), (255, 255, 255)); dr = ImageDraw.Draw(im); side = L.at[i, "向き"]; sg = 1 if side == "買い" else -1
        px, sl, tp = (float(v) for v in B.L[i]); head = gate.headline(sg, px, sl, tp)
        dr.text((8, 8), f"EB_{n}  実験・観測専用・入ってよいではない   {head}", font=DP.F[20], fill=DP.SLC if head.startswith("見送り") else DP.BLACK)
        dr.text((8, 40), f"今は{side}。左上=今の場面、ほか=骨組みで似ている 1〜3 位(相手はどれも今より前に終わった場面。結果は描かない・見ていない)。", font=DP.F[15], fill=DP.BLACK)
        dr.text((8, 64), f"5分足、それぞれの入る時刻まで。縦はどの絵も損切り幅の {H} 倍。足は Bid。赤=上げ、青=下げ。", font=DP.F[15], fill=DP.BLACK)
        for k, j in enumerate(ids):
            flip = B.W.向き[j] != side; r = g[i].iloc[k - 1] if k else None
            title = (f"今 {j} {L.at[j, '入る時刻_utc'][:16]}" if not k else f"{k}位 {float(r.似ている度合い):.0f}% {j} {L.at[j, '入る時刻_utc'][:16]}") + ("  上下を返した" if flip else "")
            DP.panel(im, B, j, (10 + (k % 2) * (DP.BW_ + 10), 100 + (k // 2) * (DP.BH + 60)), (DP.BW_, DP.BH), 2, H, flip, title)
        p = PICS / f"EB_{n}.png"; v = 2
        while p.exists(): p = PICS / f"EB_{n}_v{v}.png"; v += 1
        im.save(p, "PNG", optimize=True); print(p, ids, H)


if __name__ == "__main__":
    a = sys.argv[1:]
    check(int(a[1]), int(a[2])) if a[0] == "check" else dict(ends=ends, build=build, pics=pics)[a[0]]()
