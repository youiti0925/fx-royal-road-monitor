"""実験。観測専用 / READY通知不可 / 売買未使用。手順FM2: 似ている度合い 60% 以上の相手を 20 個で切らずに全部。勝ち負けは読まない・値動きも読まない。
式は step_eb2 と同じ物(step_cs_near.Near の scores を呼ぶだけ)。土台は step_dw7_main の線の場面の 主 と 重ね(三角は比べられないので入れない)。
残すのは 24 時間以上前の相手で、% が 60 以上(向きは 12 個中、言葉は 5 個中を % に直す)。「結果が出ていたか」は数える時に結果の表の出た時刻で切る。
作り直し: python -B code/step_fm_pairs.py build 40  (「全部済み」が出るまで繰り返す) / python -B code/step_fm_pairs.py check
出す物: tables/step_fm_pairs.npz(ids・組・時刻・今・相手・表し方・度合い。並びは 今 → 表し方 → 度合いの高い順 → 新しい順 → id)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fm/pairs")
OUT = TAB / "step_fm_pairs.npz"
METHODS = (("骨組み", "骨組み", 100), ("勢い", "勢い", 100), ("向き", "足ごとの向き", 12), ("言葉", "言葉", 5))


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


import numpy as np
import pandas as pd
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def lines():
    M = rd("step_dw7_main.csv.gz"); M = M[(M["形"] == "e2") & M["組_合わせ"].isin(["主", "重ね"])].set_index("id", drop=False)
    assert len(M) == 2487 and (M["組_合わせ"] == "主").sum() == 1658
    return M


def near():
    CS = _load("fmp_cs", "step_cs_near.py"); DE = _load("fmp_de", "step_de_build.py"); M = lines()
    W = DE.read_table().reset_index(drop=True); N = rd("step_eb2_new_mats.csv.gz"); W = pd.concat([W, N[W.columns]], ignore_index=True)
    W = W[(W.入り方 == "線") & W.id.isin(M.id)].drop_duplicates("id").reset_index(drop=True)
    miss = [i for i in M.id if i not in set(W.id)]
    if miss:                                                   # 材料の表に無い行は、step_eb2.mats と同じ道具で作る
        WORK.mkdir(parents=True, exist_ok=True); p = WORK / "mats.pkl"
        if not p.exists():
            m1, _c, d = DE.A.load(); assert str(m1.t.max()) < "2024-02-01"
            Mn, C = DE.targets()
            add = pd.DataFrame([{"id": i, "元id": i, "形": "e2", "side": M.at[i, "向き"], "入る時刻_utc": M.at[i, "入る時刻_utc"], "入り方": "線"} for i in miss if i not in Mn.index])
            if len(add): Mn = pd.concat([Mn, add.set_index("id", drop=False)])
            I = DE.inputs(d, Mn.loc[miss], C); m = DE.Q.prep_m1(m1)
            p.write_bytes(pickle.dumps(pd.DataFrame([DE.one(d, m, I, i) for i in miss]).astype(str)))
        W = pd.concat([W, pickle.loads(p.read_bytes())[W.columns]], ignore_index=True)
    assert len(W) == len(M) and (W.set_index("id").入る時刻_utc.str[:16] == M.loc[W.id, "入る時刻_utc"].str[:16]).all()
    bp = WORK / "base.pkl"                                     # 0% の基準は step_eb2 と同じ(前の表から)
    if not bp.exists(): WORK.mkdir(parents=True, exist_ok=True); bp.write_bytes(pickle.dumps(CS.Near().base))
    return CS, CS.Near(ways=W, pre=W, base=pickle.loads(bp.read_bytes())), M


def build(sec):
    CS, S, M = near(); WORK.mkdir(parents=True, exist_ok=True); p = WORK / "build.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    t0 = time.time(); H24 = np.timedelta64(24, "h"); order_id = np.argsort(np.argsort(S.ids))
    for j, i in enumerate(S.ids):
        if j in done: continue
        if time.time() - t0 > sec: break
        parts = []
        early = S.t <= S.t[j] - H24
        for mi, (m, _name, scale) in enumerate(METHODS):
            use = S.usable(m)
            if not use[j]: continue
            k = np.flatnonzero(use & early); v = np.round(S.scores(i, m)[k], 6); pct = 100 * v / scale
            k, pct, v = k[pct >= 60 - 1e-9], pct[pct >= 60 - 1e-9], v[pct >= 60 - 1e-9]
            o = np.lexsort((order_id[k], -S.t[k].astype(np.int64), -v))
            parts.append((k[o].astype(np.int16), np.full(len(k), mi, np.int8), pct[o].astype(np.float32)))
        done[j] = parts
    p.write_bytes(pickle.dumps(done)); print("済み", len(done), "/", len(S.ids), flush=True)
    if len(done) < len(S.ids): return
    now, other, way, val = [], [], [], []
    for j in range(len(S.ids)):
        for k, m, v in done[j]:
            now.append(np.full(len(k), j, np.int16)); other.append(k); way.append(m); val.append(v)
    np.savez_compressed(OUT, ids=np.array(list(S.ids), dtype="U"), 組=np.array(list(M.loc[S.ids, "組_合わせ"]), dtype="U"), 時刻=S.t, 今=np.concatenate(now), 相手=np.concatenate(other),
                        表し方=np.concatenate(way), 度合い=np.concatenate(val), 表し方の名前=np.array([n for _m, n, _s in METHODS], dtype="U"))
    print("全部済み。行", sum(len(x) for x in other), "大きさ", OUT.stat().st_size, OUT)


def check():
    """主どうし・xA の結果が出ていた相手(step_eb2_ends)・同じ日 1 つ・上から 20 個 が step_eb2_similar(60% 以上の部分)と同じか。"""
    P = np.load(OUT); ids = P["ids"]; main = P["組"] == "主"; t = P["時刻"]
    E = rd("step_eb2_ends.csv.gz"); end = pd.to_datetime(E.set_index("id").終わった時刻.replace("", np.nan)).reindex(ids).values.astype("datetime64[m]")
    n, k, m = P["今"].astype(int), P["相手"].astype(int), P["表し方"].astype(int)
    ok = main[n] & main[k] & ~np.isnat(end[k]) & (end[k] <= t[n])
    X = pd.DataFrame(dict(n=n[ok], k=k[ok], m=m[ok], v=P["度合い"][ok], d=t[k[ok]].astype("datetime64[D]"))).drop_duplicates(["n", "m", "d"])
    X = X.groupby(["n", "m"], sort=False).head(20)
    mine = {(ids[a], METHODS[b][1], ids[c]): float(v) for a, b, c, v in zip(X.n, X.m, X.k, X.v)}
    S = rd("step_eb2_similar.csv.gz"); S = S[S.表し方.isin([x[1] for x in METHODS]) & (S.相手のid != "")]
    scale = S.表し方.map({x[1]: x[2] for x in METHODS}); pct = 100 * S.似ている度合い.astype(float) / scale
    theirs = {(a, b, c): float(v) for a, b, c, v in zip(S.今のid[pct >= 60], S.表し方[pct >= 60], S.相手のid[pct >= 60], pct[pct >= 60])}
    only_a = set(mine) - set(theirs); only_b = set(theirs) - set(mine); diff = [x for x in set(mine) & set(theirs) if abs(mine[x] - theirs[x]) > .011 * 100 / 12 + .02]
    # step_eb2 の表は度合いを小数 2 桁で書いてある(60.00 の境の行は丸めの差で片方にだけ出る事がある)
    edge = [x for x in only_a | only_b if abs((mine.get(x) or theirs.get(x)) - 60) < .006]
    print("step_eb2 の 60% 以上の行", len(theirs), "こちら", len(mine), "こちらだけ", len(only_a), "あちらだけ", len(only_b), "うち 60.00 の境", len(edge), "度合いが違う", len(diff))
    print("例", list(only_a)[:3], list(only_b)[:3])
    names = [x[1] for x in METHODS]
    print("全部の行", len(n), {names[a]: int((m == a).sum()) for a in range(4)})


if __name__ == "__main__":
    if sys.argv[1] == "build": build(float(sys.argv[2]))
    else: check()
