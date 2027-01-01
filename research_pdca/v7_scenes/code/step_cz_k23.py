"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の K23_entry。勝ち負けは計算しない。行は減らさない。前の答え(K23)は残す。
「役割が変わった線に近いか」も「止まった回数・抜けた回数」も、入る時刻・入る値段でそろえる。式は step_cl_build の K23 と同じ:
場面の水平の線(a)が4条件中4、または入る値段から1時間足 ATR 1本より近い役割が変わった線(d)が4条件中4。a が無く d も近くない → 対象外。
a の線の見分け(値段・見つけた時刻)は場面の物のまま。d の線は入る時刻で選び直す(step_ck_build と同じ AU の読み)。三角の行は下の注を見る。
python -B step_cz_k23.py part I N    (行を N 分け。途中で止まっても続きから。控えは scratchpad/cz/)
python -B step_cz_k23.py merge       -> tables/step_cz_k23.csv.gz"""
import importlib.util
import io
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/cz")
OK, NG, NA = "○", "×", "対象外"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def mods():
    B5 = _load("czk_bc5", HERE / "code/step_bc5_table.py"); AU = _load("czk_au", HERE / "code/step_au_table.py")
    return B5, AU


def scene_rows(B5):
    r = {}
    for name in B5.B.NAMES:
        A_, _V = B5.B.rows_of(name)
        for x in A_.to_dict("records"): r[x["id"]] = x
    return r


def one(B5, AU, d, rec, T_s, px, sg):
    """-> dict。rec = step_af の行(場面の水平の線)。T_s = 入る時刻、px = 入る値段。"""
    pd, np, N = B5.pd, B5.np, B5.N
    T = np.datetime64(T_s, "ns")
    new7 = AU.A.read_all(d, T, sg)[0]; k8 = AU.read_all(d, T, sg)[0]["k36_v8"]
    got = {c: new7[c] for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t")}; got["k36_v8"] = k8
    t = pd.read_csv(io.StringIO(pd.DataFrame([got]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
    mv = SimpleNamespace(**t.to_dict())
    rr = next(pd.DataFrame([dict(rec, time_utc=T_s)]).itertuples(index=False))
    L = N.lines2(d, T, sg, rr, mv); stf = L["a"][0] if "a" in L else None
    o = dict(a_px="", a_n="", d_px="", d_n="", dist_atr="", near=False)
    for k in ("a", "d"):
        if k not in L: continue
        tf, lv, lt = L[k][:3]
        c = B5.count5(d, T, tf, lv, lt, sg, stf or tf)[0]
        o[f"{k}_px"], o[f"{k}_n"] = round(float(lv), 4), str(c["n_1_k05"])
    if o["d_n"]:
        A1 = float(N.read.atr_i(d, "H1", d.n_at("H1", T) - 1 - d.off.get("H1", 0))); gap = abs(px - float(L["d"][1]))
        o["dist_atr"], o["near"] = round(gap / A1, 3), gap < A1 - 1e-9
    o["K23_entry"] = NA if not o["a_n"] and not o["near"] else OK if o["a_n"] == "4" or (o["near"] and o["d_n"] == "4") else NG
    return o


def table(B5):
    return B5.pd.read_csv(HERE / "tables/step_cm_trades.csv.gz", comment="#", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    B5, AU = mods(); pd = B5.pd; WORK.mkdir(parents=True, exist_ok=True); R = table(B5)
    lines = R[R["形"] != "c"]
    if sys.argv[1] == "part":
        i, n = int(sys.argv[2]), int(sys.argv[3]); p = WORK / f"k23_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
        recs = scene_rows(B5); d = B5.B.load(); t0 = time.time()
        for r in lines.iloc[i::n].itertuples():
            if r.id in done: continue
            done[r.id] = one(B5, AU, d, recs[r.id], r.入る時刻_utc[:16], float(r.入る値段), 1 if r.向き == "買い" else -1)
            if len(done) % 100 == 0: p.write_bytes(pickle.dumps(done)); print(len(done), f"{time.time() - t0:.0f}秒", flush=True)
        p.write_bytes(pickle.dumps(done)); print("終わり", len(done), f"{time.time() - t0:.0f}秒")
    else:
        done = {}
        for p in sorted(WORK.glob("k23_*of*.pkl")): done.update(pickle.loads(p.read_bytes()))
        lack = [i for i in lines.id if i not in done]; assert not lack, ("無い行", len(lack))
        tri = R[R["形"] == "c"]
        # 三角の行は、場面の時刻=入る時刻(抜けた足)で、抜けた側の平らな線の値段を数えた物。違う行があれば止まる
        bm = pd.read_csv(HERE / "tables/step_bm3_items_tri.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
        diff = [i for i, t in zip(tri.id, tri.入る時刻_utc) if bm.time_utc[i][:16] != t[:16]]
        print("三角", len(tri), "場面の時刻と入る時刻が違う", len(diff), diff[:4])
        assert all(R.set_index("id").K23[i] == NA for i in diff), "時刻が違う三角で K23 を数えた行がある"
        out = [dict(id=r.id, 数える組=r.数える組, 形=r.形, K23=r.K23, **(done[r.id] if r.形 != "c" else dict(K23_entry=r.K23))) for r in R.itertuples()]
        X = pd.DataFrame(out).fillna("")
        X.to_csv(HERE / "tables/step_cz_k23.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
        for name, z in (("全部", X), ("主", X[X.数える組 == "主"])):
            c = z[z.K23 != z.K23_entry]
            print(name, len(z), "前", z.K23.value_counts().to_dict(), "後", z.K23_entry.value_counts().to_dict(), "変わる", len(c), (c.K23 + "→" + c.K23_entry).value_counts().to_dict())
