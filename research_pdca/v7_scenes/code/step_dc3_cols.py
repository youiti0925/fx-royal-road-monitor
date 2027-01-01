"""実験。観測専用 / READY通知不可 / 売買未使用。手順DC3: K47〜K50 と内訳を、全部の行で入る時刻の版にする。勝ち負けは計算しない。
式は step_ck_build.price_row(線)・step_ck_tri.run(三角)をそのまま呼び、中の M3.recompute の結果を控えるだけ。
時刻だけの項目の答えは step_ck_build all の控え(CKDIR)を読むだけ(書かない)。
python -B step_dc3_cols.py line NPROC / tri / merge"""
import contextlib
import importlib.util
import multiprocessing as mp
import os
import pickle
import shutil
import sys
import time
import traceback
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad"); CKDIR = SCR / "ckcv"; WORK = SCR / "dc3"
OK, NG, UNK = "○", "×", "分からない"
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")


def keep(R):
    return {k: str(v) for k, v in R.items() if k.split("_")[0] in ("K47", "K48", "K49", "K50") and not k.endswith(("_why", "_reason", "_lo", "_hi")) and k != "K48_against" and "リスク" not in k}


def build():
    sp = importlib.util.spec_from_file_location("dc3ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
    return B


def line(nproc):
    B = build(); B.OVERRIDE = {"K36": ("step_cx2_k36.csv.gz", "K36_kept")}      # step_ck_ov と同じ
    full = B.load_done(CKDIR, "all")
    C = B.context(); B.prepare(C)
    ids = [i for i, f, g in zip(C["rows"].index, C["rows"]["形"], C["rows"]["数える組"]) if f != "c" and g != "落ちた(数えない)"]
    real = B.M3.recompute; cap = {}

    def spy(t, fx):
        R = real(t, fx); cap["R"] = R.iloc[0].to_dict(); return R
    B.M3.recompute = spy
    done = {}
    for p in WORK.glob("line_*.pkl"): done.update(pickle.loads(p.read_bytes()))
    ids = [i for i in ids if i not in done]; run = int(time.time()); print("走らせる行", len(ids), flush=True)

    def work(k):
        got, t0 = {}, time.time()
        save = lambda: (WORK / f"line_{run}_{k}.pkl").write_bytes(pickle.dumps(got))
        for i in ids[k::nproc]:
            try:
                cap.clear(); B.price_row(C, i, full); got[i] = (keep(cap["R"]), "")
            except Exception: got[i] = ({}, traceback.format_exc()[-700:])
            if len(got) % 50 == 0: save(); print(k, len(got), f"{time.time() - t0:.0f}秒", flush=True)
        save(); print("終わり", k, len(got), flush=True)
    P = [mp.get_context("fork").Process(target=work, args=(k,)) for k in range(nproc)]
    for p in P: p.start()
    for p in P: p.join()


def tri():
    """step_ck_tri をそのまま走らせ、recompute の結果を控える(最後の呼び出し = 新しい K33・K36 の答え)。書き出し先は自分の置き場。"""
    mine = WORK / "tri_dir"; mine.mkdir(parents=True, exist_ok=True)
    for p in CKDIR.glob("*.pkl"):
        if p.name != "tri.pkl" and not (mine / p.name).exists(): os.symlink(p, mine / p.name)
    src = (HERE / "code/step_ck_tri.py").read_text(encoding="utf-8")
    old = "R = M3.recompute(pd.DataFrame([t]), fx).iloc[0]"; assert src.count(old) == 1
    src = src.replace(old, old + "; CAP[i] = KEEP(R.to_dict())")
    cap = {}; sys.argv = ["step_ck_tri.py", str(mine)]
    g = dict(__name__="__main__", __file__=str(HERE / "code/step_ck_tri.py"), CAP=cap, KEEP=keep)
    exec(compile(src, g["__file__"], "exec"), g)
    (WORK / "tri_cap.pkl").write_bytes(pickle.dumps(cap)); print("三角の控え", len(cap))


def merge():
    import pandas as pd
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    got = {}
    for p in WORK.glob("line_*.pkl"): got.update(pickle.loads(p.read_bytes()))
    bad = [i for i, v in got.items() if v[1]]; got = {i: v[0] for i, v in got.items() if not v[1]}
    got.update(pickle.loads((WORK / "tri_cap.pkl").read_bytes()))
    Y = rd("step_cy_trades.csv.gz"); Y = Y[Y["数える組"] != "落ちた(数えない)"]
    d2 = rd("step_dc2_cols.csv.gz").set_index("id")
    full_ = {k: v for p in sorted(CKDIR.glob("all_*.pkl"), key=lambda p: p.stat().st_mtime) for k, v in pickle.loads(p.read_bytes()).items()}
    M3_neck = lambda w: "首を終値で抜けた" in w.split(" / 型の抜け")[0]      # step_bm3_build.py:46-49
    M3_pb = lambda w: "型の抜け(M162)=○" in w

    def k30(i):
        """step_bm3_build.k30_new の式を、step_ck_build all の材料(入る時刻)で。"""
        m = full_[i][2]; why = m["m_k33_why_old"]
        old_b = M3_neck(why) or M3_pb(why); new_b = (M3_neck(why) and m["m_neck_clear"] == OK) or m["m_pb"] == OK
        role = int(m["m_k30B_n"]) - (m["m_reach50_B"] == OK) - old_b; n = int(role + new_b + (m["m_reach50_C"] == OK))
        return dict(K30_型=OK if new_b else NG, K30_役割=OK if role else NG, K30_戻り50=m["m_reach50_C"], K30_n=str(n), K30_fix=OK if n >= 2 else NG)
    rows = []
    for r in Y.to_dict("records"):
        i = r["id"]; a = got.get(i, {}); v = [a.get(f"K47_{k}") for k in EIGHT]
        fix = "" if not a else NG if NG in v else UNK if UNK in v else OK
        assert not a or all(x in (OK, NG, UNK) for x in v), (i, v)
        o = dict(id=i, 形=r["形"], K47=a.get("K47", ""), K48=a.get("K48", ""), K48_fix=fix, K49=a.get("K49", ""), K50=a.get("K50", ""))
        o.update({k: x for k, x in a.items() if "_" in k})
        o["違う項目"] = "|".join(k for k in EIGHT if a.get(f"K47_{k}") == NG); o["分からない項目"] = "|".join(k for k in EIGHT if a.get(f"K47_{k}") == UNK)
        if r["形"] != "c": o.update(k30(i))
        rows.append(o)
    X = pd.DataFrame(rows).fillna("")
    X.to_csv(TAB / "step_dc3_cols.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    Y = Y.set_index("id"); Z = X.set_index("id")
    print("行", len(X), "答えが無い", int((Z.K47 == "").sum()), "失敗", len(bad))
    for f in ("e2", "c"):
        z = Z[Z.形 == f]; y = Y.loc[z.index]
        for k in ("K47", "K48", "K49", "K50"):
            ch = y[k] != z[k]; print(f, k, "前→後で変わる", int(ch.sum()), (y[k][ch] + "→" + z[k][ch]).value_counts().to_dict())
        a = d2.K48_fix.reindex(z.index); ch = a != z.K48_fix
        print(f, "K48_fix(後)", z.K48_fix.value_counts().to_dict(), "手順DC2の版と違う", int(ch.sum()), (a[ch] + "→" + z.K48_fix[ch]).value_counts().to_dict())
    z = Z[Z.形 == "e2"]; a = d2.K30_fix.reindex(z.index).fillna(""); has = a != ""
    print("K30_fix(線)", z.K30_fix.value_counts().to_dict(), "手順DC2と違う", int((a[has] != z.K30_fix[has]).sum()), "DC2に無かった行の内訳", z.K30_fix[~has].value_counts().to_dict())
    Q = rd("step_cm_trades.csv.gz").set_index("id"); old = Q[(Q.形 == "e2") & Q.index.isin(Z.index)] if "形" in Q else Q[Q.index.isin(Z[Z.形 == "e2"].index)]
    col = [c for c in Q.columns if c.startswith("K47_50")][0]
    old = old[old[col].str[:16] != old["入る時刻_utc"].str[:16]]
    print("cm で K47〜K50 が場面の時刻のままの線の行", len(old))
    z = Z.loc[old.index]; anych = np_any = None
    for k in ("K47", "K48", "K49", "K50"):
        ch = old[k] != z[k]; np_any = ch if np_any is None else (np_any | ch)
        print("  場面の時刻の行", k, "前(cm)→後", int(ch.sum()), (old[k][ch] + "→" + z[k][ch]).value_counts().to_dict())
    print("  4つのどれかが変わる行", int(np_any.sum()))
    # 確かめ: CK の控え(all・price・ov)の K47〜K50 と比べる(step_ck_merge と同じ重ね方)
    B = build(); full, price, ov = (B.load_done(CKDIR, m) for m in ("all", "price", "ov"))
    diff = []
    for i, r in Y[Y["形"] == "e2"].iterrows():
        r = dict(r.to_dict(), id=i); A = dict(full[i][0])
        if A.get("_sig") != B.sig(r): A.update(price[i][0])
        if i in ov: A.update(ov[i][0][0])
        diff += [(i, k) for k in ("K47", "K48", "K49", "K50") if str(A[k]) != Z.at[i, k]]
    print("CK の控えと違う(線)", len(diff), diff[:6])
    T = pickle.loads((CKDIR / "tri.pkl").read_bytes())
    print("CK の控えと違う(三角)", sum(T[i]["new"][k] != Z.at[i, k] for i in Z.index[Z.形 == "c"] for k in ("K47", "K48", "K49", "K50")))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "line": line(int(sys.argv[2]))
    else: dict(tri=tri, merge=merge)[sys.argv[1]]()
