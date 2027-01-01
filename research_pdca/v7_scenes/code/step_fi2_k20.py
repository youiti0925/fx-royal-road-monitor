"""実験。観測専用 / READY通知不可 / 売買未使用。手順FI2(K20): 数える 2,575 行の全部で、所有者の決まりだけで引ける線の本数・追加の決まりで消えた本数・最後の本数。
線と深さは step_dq2_k20.C.cands(入る時刻より後の足は使わない)。勝ち負けは読まない。
数える線 = そば(入る値段から 5分足ATR×2 以内)で、まだ抜けていない(線の足の ATR の 0.3 本分の割れが無い)線。
消えた = ア 両端の間を終値で割った / イ 触れの間 4 本 / 両方 / 端の後(2つ目の端の後だけ浅く割れた)。最後 = どれでもない線。
python -B step_fi2_k20.py run k n [秒] (終わるまで繰り返す) / table"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fi2")
WHY = dict(ア="ア", イ="イ", 両方="両方", 端の後だけ浅い="端の後")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


def main_rows(rd):
    M = rd("step_dw7_main.csv.gz"); M = M[M.組_合わせ.isin(["主", "重ね"])].set_index("id", drop=False); assert len(M) == 2575 and M.index.is_unique
    return M


def one(X, i):
    q, _m = X.cands(i)
    # まだ抜けていない: 理由が付いた線(cands が丸める前の深さで 0.3 本分未満を確かめて付ける)か、触れ2回以上で割った終値が1本も無い線。
    # depth_tf は丸めた値なので 0.3 との大小には使わない。
    near = [z for z in q if z["near"] and (z["why_tf"] or (z["touches"] >= 2 and z["depth_tf"] < .05 and z["after_tf"] < .05))]
    r = dict(id=i, 形=X.main.at[i, "形"], そばでない線も含む全部=len(q), 所有者の決まりだけの本数=len(near))
    for why, col in WHY.items(): r[f"消えた_{col}"] = sum(z["why_tf"] == why for z in near)
    r["消えた本数"] = sum(r[f"消えた_{c}"] for c in WHY.values()); r["最後の本数"] = sum(z["why_tf"] == "" for z in near)
    assert r["所有者の決まりだけの本数"] == r["消えた本数"] + r["最後の本数"], i
    r["本数から作り直したK20_need"] = "対象外" if not q else "×" if r["消えた本数"] else "○"
    return r


def run(k, n, sec):
    F = _load("fi2fc", "step_fc_cols.py")
    X = F.Lines(); X.main = main_rows(F.rd)
    p = WORK / f"k20_{k}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [i for i in list(X.main.id)[k::n] if i not in done]; t0 = time.time()          # 読み込みの後から数える
    for c, i in enumerate(todo):
        if time.time() - t0 > sec: break
        done[i] = one(X, i)
        if c % 20 == 19: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("組", k, "済み", len(done), "残り", len([i for i in list(X.main.id)[k::n] if i not in done]), flush=True)


def table():
    import pandas as pd
    rd = lambda f: pd.read_csv(TAB / f, comment="#", keep_default_na=False)
    M = main_rows(rd); done = {}
    for p in sorted(WORK.glob("k20_*.pkl")): done.update(pickle.loads(p.read_bytes()))
    assert set(M.id) <= set(done), len(done)
    R = pd.DataFrame([done[i] for i in M.id])
    now = {}; src = {}
    for f in ("step_dq2_k20.csv.gz", "step_ck_k20_dropped.csv", "step_dq2_k20_tri.csv.gz"):
        for r in rd(f).to_dict("records"):
            if f.endswith("dropped.csv") or r["id"] not in now: now[r["id"]] = r["K20_need"]; src[r["id"]] = f
    old = rd("step_dq2_k20.csv.gz").set_index("id")
    R["今の表のK20_need"] = [now.get(i, "") for i in R.id]
    R["今の表と同じ"] = ["表に無い" if not a else "○" if a == b else "×" for a, b in zip(R.今の表のK20_need, R.本数から作り直したK20_need)]
    R["前の数え(dq2)の消えた本数"] = [int(old.at[i, "本数"]) if i in old.index else "" for i in R.id]
    head = "# 実験。観測専用 / 売買未使用。手順FI2(K20): 場面ごとの線の本数(そばで、まだ抜けていない線)。所有者の決まりだけの本数 = 消えた本数 + 最後の本数。勝ち負けは無い。作り方 code/step_fi2_k20.py。\n"
    (TAB / "step_fi2_k20.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    cols = ["そばでない線も含む全部", "所有者の決まりだけの本数", "消えた_ア", "消えた_イ", "消えた_両方", "消えた_端の後", "消えた本数", "最後の本数"]
    print("行", len(R)); print("本数の合計", {c: int(R[c].sum()) for c in cols}); print("1本以上の行", {c: int((R[c] > 0).sum()) for c in cols})
    print("作り直したK20_need", R.本数から作り直したK20_need.value_counts().to_dict(), "今の表と同じ", R.今の表と同じ.value_counts().to_dict())
    print("表に無い行の答え", R[R.今の表と同じ == "表に無い"].本数から作り直したK20_need.value_counts().to_dict())
    b = R[R["前の数え(dq2)の消えた本数"] != ""]
    print("dq2 の表にある行", len(b), "消えた本数が違う", int((b["前の数え(dq2)の消えた本数"].astype(int) != b.消えた本数).sum()))
    print("違う行", R[R.今の表と同じ == "×"][["id", "今の表のK20_need", "本数から作り直したK20_need"]].head(20).values.tolist())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run": run(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 40)
    else: table()
