"""実験。観測専用 / READY通知不可 / 売買未使用。手順EB2: step_eb の似ている場面の一覧を、主の線 step_dw6_main で作り直す。勝ち負けは作らない・読まない。
似せ方・0% の基準・表し方・20個・24時間・同じ日は step_eb / step_cs_near のまま(呼ぶだけ)。変えるのは土台の行と、損切りが変わった行の終わった時刻だけ。
python -B step_eb2.py mats | ends | build 秒 | compare | lines | check 秒"""
import gzip
import importlib.util
import io
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/eb2")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("eb2b", "step_eb.py")
np, pd, rd = B.np, B.pd, B.rd
NEWENDS, OUT, MATS = TAB / "step_eb2_ends.csv.gz", TAB / "step_eb2_similar.csv.gz", TAB / "step_eb2_new_mats.csv.gz"


def put(X, p, head):
    p.write_bytes(gzip.compress(("# 実験。観測専用。" + head + " 作り方 code/step_eb2.py。勝ち負けは読んでいない。\n" + X.to_csv(index=False)).encode(), mtime=0))


def main_rows(name="step_dw6_main.csv.gz", n=1658):
    M = rd(name); M = M[M["組_合わせ"] == "主"]; line = M[M["形"] == "e2"].set_index("id", drop=False)
    assert len(line) == n, len(line)
    return line, int((M["形"] != "e2").sum())


def targets_with(DE, ids):
    """step_de_build.targets() に無い線の行を足す(形・向き・入る時刻は dw6 から)。"""
    Mn, C = DE.targets(); L, _t = main_rows(); miss = [i for i in ids if i not in Mn.index]
    add = pd.DataFrame([{"id": i, "元id": i, "形": "e2", "side": L.at[i, "向き"], "入る時刻_utc": L.at[i, "入る時刻_utc"], "入り方": "線"} for i in miss])
    return (pd.concat([Mn, add.set_index("id", drop=False)]) if miss else Mn), C


def mats():
    """一覧の土台の材料に無い行だけ、step_de_build の同じ道具(one)で作る。元からある 12 行を作り直して同じかも見る。"""
    DE = _load("eb2de", "step_de_build.py"); m1, _c, d = DE.A.load(); assert str(m1.t.max()) < "2024-02-01"
    L, _t = main_rows(); R = DE.read_table(); miss = [i for i in L.id if i not in R.index]
    Mn, C = targets_with(DE, miss); m = DE.Q.prep_m1(m1)
    same = list(np.random.RandomState(20270137).choice([i for i in L.id if i in R.index], 11, replace=False)) + ["X4756"]
    I = DE.inputs(d, Mn.loc[miss + same], C)
    new = pd.DataFrame([DE.one(d, m, I, i) for i in miss]).astype(str)
    again = pd.DataFrame([DE.one(d, m, I, i) for i in same]).astype(str).set_index("id", drop=False)
    again = pd.read_csv(io.StringIO(again.to_csv(index=False)), dtype=str, keep_default_na=False).set_index("id", drop=False)
    bad = [(i, k) for i in same for k in R.columns if again.at[i, k] != R.at[i, k]]
    print("材料が無かった行", miss, "元からある行を作り直して違う", len(bad), bad[:5])
    put(new, MATS, "手順EB2: 一覧の材料(step_de の表)に無かった主の線の行を、同じ道具で作った物。")


def table_w(ids):
    DE = _load("eb2de2", "step_de_build.py"); W = DE.read_table().reset_index(drop=True)
    N = rd(MATS.name); assert not set(N.id) & set(W.id)
    W = pd.concat([W, N[W.columns]], ignore_index=True); W = W[(W.入り方 == "線") & W.id.isin(ids)].reset_index(drop=True)
    assert len(W) == len(ids), (len(W), len(ids))
    return W


def finder(ids=None, times=None):
    """-> (CS, Near)。ids = 土台の id(省けば dw6 の主の線)。"""
    CS = _load("eb2cs", "step_cs_near.py"); L, _t = main_rows(); ids = list(L.id) if ids is None else list(ids)
    W = table_w(ids); T = L.入る時刻_utc if times is None else times
    assert (W.set_index("id").入る時刻_utc.str[:16] == T.loc[W.id].str[:16]).all()
    bp = WORK / "base.pkl"
    if not bp.exists(): bp.write_bytes(pickle.dumps(CS.Near().base))
    return CS, CS.Near(ways=W, pre=W, base=pickle.loads(bp.read_bytes()))


def ends():
    L, _n = main_rows(); RE = _load("eb2re", "royal_engine_by_designer.py"); G = RE.Engine(); assert G.t.max() < np.datetime64("2024-02-01")
    X = pd.DataFrame([dict(id=r.id, 終わった時刻=B.end_time(G, r.向き, r.入る時刻_utc, r.損切り, r.利確)) for r in L.itertuples()])
    put(X, NEWENDS, "手順EB2: 主の線 1,658 の xA の終わった時刻だけ(損切りは step_dw6_main)。空=データの終わりまで終わらない。")
    old = rd("step_eb_ends.csv.gz").set_index("id").終わった時刻; new = X.set_index("id").終わった時刻; both = new.index.intersection(old.index)
    D = rd("step_dw6_main.csv.gz").set_index("id"); ch = [i for i in both if old[i] != new[i]]
    print("行", len(X), "終わっていない", int((X.終わった時刻 == "").sum()), "前にもある行", len(both), "時刻が変わった", len(ch), "うち損切りが変わっていない行", [i for i in ch if D.at[i, "直した理由"] == ""])


def series(p):
    E = rd(p.name); return pd.to_datetime(E.set_index("id").終わった時刻.replace("", np.nan))


def build(sec):
    WORK.mkdir(parents=True, exist_ok=True); L, tri = main_rows(); CS, S = finder(); e = series(NEWENDS); t0 = time.time()
    p = WORK / "build.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in L.id:
        if i in done: continue
        if time.time() - t0 > sec: break
        done[i] = B.lists(CS, S, L, i, e)
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(L))
    if len(done) < len(L): return
    X = pd.DataFrame([r for i in L.id for r in done[i]])
    put(X, OUT, f"手順EB2: 主の線 1,658(step_dw6_main)の似ている相手。決まりは step_eb と同じ。三角の主 {tri} は一覧に入れていない。")
    print("行", len(X), "三角の主(入れていない)", tri)
    one = X.drop_duplicates(["今のid", "表し方"]); print(one.groupby(["表し方", "足りない"]).size().to_string())
    P = X[X.相手のid != ""]; t = pd.to_datetime(P.今の入る時刻_utc); tp = pd.to_datetime(P.相手の入る時刻_utc); te = pd.to_datetime(e.reindex(P.相手のid).values)
    print("相手の行", len(P), "24時間より近い", int((tp > t - pd.Timedelta("24h")).sum()), "今までに終わっていない", int((~(te <= t.values)).sum()), "終わりが入りより前", int((te <= tp.values).sum()),
          "同じ日が2つ", int(P.assign(d=tp.dt.date).duplicated(["今のid", "表し方", "d"]).sum()), "自分", int((P.今のid == P.相手のid).sum()), "主でない", int((~P.相手のid.isin(L.id)).sum()))


def compare(sec):
    """前の一覧との違いを、土台を1つずつ替えて分ける: L0=前の土台と前の時刻 → L1=消えた相手を抜く → L2=増えた相手を足す → L3=終わった時刻を新しくする。
    L0 が前の一覧と、L3 が新しい一覧と違う行は「説明できない」。"""
    L1_, _ = main_rows(); L0_, _ = main_rows("step_dw5_main.csv.gz", 1661); gone = [i for i in L0_.id if i not in L1_.index]; added = [i for i in L1_.id if i not in L0_.index]
    allL = pd.concat([L1_, L0_.loc[gone, L1_.columns.intersection(L0_.columns)]]); CS, S = finder(list(allL.id), allL.入る時刻_utc)
    old, new = series(TAB / "step_eb_ends.csv.gz"), series(NEWENDS); nat = pd.NaT
    e0 = pd.concat([old, pd.Series(nat, index=added)]); e1 = e0.copy(); e1[gone] = nat
    e2 = e1.copy(); e2[added] = new[added]; e3 = pd.concat([new, pd.Series(nat, index=gone)])
    F0 = rd("step_eb_similar.csv.gz"); F1 = rd(OUT.name)
    key = lambda F: {k: list(zip(g.相手のid, g.似ている度合い)) for k, g in F.groupby(["今のid", "表し方"], sort=False)}
    k0, k1 = key(F0), key(F1)

    def got(i, m, name, e):
        g = S.near(i, m, e)
        return [("", "")] if not g else [(p, "" if m == "新しい" else f"{v:.2f}") for p, v in g]
    p = WORK / "cmp.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time(); todo = [i for i in L1_.id]
    for i in todo:
        if i in done: continue
        if time.time() - t0 > sec: break
        out = []
        for m, name in B.WAYS:
            a = [got(i, m, name, e) for e in (e0, e1, e2, e3)]
            was = k0.get((i, name)); now = k1[(i, name)]
            ok0 = was is None or a[0] == was; ok3 = a[3] == now
            ids = [[x for x, _ in z] for z in a]
            out.append(dict(id=i, 表し方=name, 前にもある=was is not None, 変わった=was is not None and was != now, 消えた相手=ids[0] != ids[1], 増えた相手=ids[1] != ids[2], 時刻=ids[2] != ids[3], 説明できない=not (ok0 and ok3)))
        done[i] = out
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(todo))
    if len(done) < len(todo): return
    X = pd.DataFrame([r for i in todo for r in done[i]]); put(X[X.変わった | X.説明できない], TAB / "step_eb2_diff.csv.gz", "手順EB2: 前の一覧と相手が変わった(今の場面×表し方)と理由。")
    old_rows = X[X.前にもある]; ch = old_rows[old_rows.変わった]; ids = ch.groupby("id")[["消えた相手", "増えた相手", "時刻"]].any()
    print("前にもある今の場面", old_rows.id.nunique(), "相手が変わった場面", ch.id.nunique(), "(場面×表し方", len(ch), ")")
    print("理由(重なりあり・場面の数)", {c: int(ids[c].sum()) for c in ids.columns}, "理由の組", ids.value_counts().to_dict())
    print("3つで説明できない", sorted(set(X[X.説明できない].id)), "変わったのに理由が無い", sorted(set(ch[~(ch.消えた相手 | ch.増えた相手 | ch.時刻)].id)), "新しい今の場面", added, "消えた今の場面", gone)


def lines():
    """点検に使う 20 行(新しい 4 行 + くじ 16)の線だけ控える。step_cj_build.lines_of は 1 分以上かかる。"""
    from types import SimpleNamespace
    WORK.mkdir(parents=True, exist_ok=True); DE = _load("eb2de3", "step_de_build.py"); a = DE.CJ.lines_of()
    L, _t = main_rows(); old, _ = main_rows("step_dw5_main.csv.gz", 1661); new4 = [i for i in L.id if i not in old.index]
    pick = new4 + list(np.random.RandomState(20270136).choice([i for i in L.id if i not in new4], 20 - len(new4), replace=False))
    (WORK / "lines.pkl").write_bytes(pickle.dumps(dict(pick=pick, rows={i: SimpleNamespace(**a[i][1]._asdict()) for i in pick})))
    print("点検の行", pick)


def check(sec):
    """後の足と後の場面を消して 20 行(中身は step_eb.check と同じ。土台だけ dw6)。"""
    DE = _load("eb2de4", "step_de_build.py"); m1, _c, _d = DE.A.load(); R = DE.read_table()
    R = pd.concat([R, rd(MATS.name).set_index("id", drop=False)[R.columns]])
    RE = _load("eb2re2", "royal_engine_by_designer.py"); G = RE.Engine(); L, _t = main_rows(); Mn, C = targets_with(DE, [i for i in L.id if i not in R.index or i in set(rd(MATS.name).id)])
    z = pickle.loads((WORK / "lines.pkl").read_bytes()); cj = DE.Q.read("step_cj_points.csv.gz").set_index("id", drop=False); P = DE.Q.read("step_co_points.csv.gz").set_index("id", drop=False)
    full = rd(OUT.name); e = rd(NEWENDS.name).set_index("id").終わった時刻; CS, S = finder()
    t0 = time.time()                                  # 読み込みの後から数える
    for i in z["pick"]:
        if (WORK / f"check_{i}.pkl").exists(): continue
        if time.time() - t0 > sec: break
        T = pd.Timestamp(L.at[i, "入る時刻_utc"]); mc = m1[m1.t < T].reset_index(drop=True); d2 = DE.A.read.prep(DE.A.read.v5.C(mc, T))
        a = DE.one(d2, DE.Q.prep_m1(mc), DE.inputs(d2, Mn.loc[[i]], C), i); diff = [k for k in a if str(a[k]) != R.at[i, k]]
        Ts = pd.Timestamp(cj.at[i, "T"]); assert Ts <= T; ms = m1[m1.t < Ts].reset_index(drop=True); d3 = DE.A.read.prep(DE.A.read.v5.C(ms, Ts))
        new = DE.CB.co_row(d3, z["rows"][i], cj.loc[i].to_dict()); diff += ["骨組み:" + k for k in DE.CB.moved(P.loc[i].to_dict(), {k: new[k] for k in P.columns})]
        cut = int(np.searchsorted(G.t, np.datetime64(T), "left")); g = RE.Engine.__new__(RE.Engine); g.t = G.t[:cut]; g.p = {k: v[:cut] for k, v in G.p.items()}
        keep = L[pd.to_datetime(L.入る時刻_utc) <= T - pd.Timedelta("24h")]
        ec = {r.id: B.end_time(g, r.向き, r.入る時刻_utc, r.損切り, r.利確) for r in keep.itertuples()}
        bad_end = sum(v != (e[k] if e[k] and pd.Timestamp(e[k]) <= T else "") for k, v in ec.items())
        new_list = pd.DataFrame(B.lists(CS, S, L, i, pd.to_datetime(pd.Series(ec, dtype=str).replace("", np.nan))))
        a_ = pd.read_csv(io.StringIO(new_list.to_csv(index=False)), dtype=str, keep_default_na=False); b_ = full[full.今のid == i].reset_index(drop=True)
        same = a_.shape == b_.shape and (a_.values == b_[a_.columns].values).all()
        res = dict(id=i, 材料の違い=len(diff), 終わった時刻の違い=int(bad_end), 一覧の違い=0 if same else 1)
        (WORK / f"check_{i}.pkl").write_bytes(pickle.dumps(res)); print(res, diff[:4], flush=True)
    got = [pickle.loads(p.read_bytes()) for p in WORK.glob("check_*.pkl")]
    print("点検 済んだ行", len(got), "違いのある行", sum(bool(r["材料の違い"] or r["終わった時刻の違い"] or r["一覧の違い"]) for r in got))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); a = sys.argv[1:]
    dict(mats=mats, ends=ends, lines=lines)[a[0]]() if len(a) == 1 else dict(build=build, compare=compare, check=check)[a[0]](float(a[1]))
