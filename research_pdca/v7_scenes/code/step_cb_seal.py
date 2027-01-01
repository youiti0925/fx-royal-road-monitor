"""実験。観測専用 / READY通知不可 / 売買未使用。手順CB 1: step_bp_main.csv の行を v7_guard/code/freeze.py の形に直して、試しの封で確かめる。勝ち負けは計算しない。
本番の封はここでは作らない(表が決まってから 1 回だけ)。試しの封は scratchpad の新しい git の中だけ。python -B step_cb_seal.py"""
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad")
_sp = importlib.util.spec_from_file_location("v7freeze", HERE.parent / "v7_guard/code/freeze.py")
F = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(F)
read = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
fmt = lambda t: pd.Timestamp(t).strftime(F.TFMT)
MIN = pd.Timedelta(minutes=1)


def rows():
    """-> (freeze の形の dict の列, 元の表)。decided_utc = 合図が分かった時刻。
    e2: 山を越えた1分足が閉じた時刻と、場面の時刻(戻りの足が閉じた時刻。損切り・利確はこの時の足で作る)の遅い方。三角: 抜けた型の足が閉じた時刻。"""
    P = read("step_bp_main.csv")
    e = read("step_bj_e2.csv.gz")[["id", "e2_break_t"]].set_index("id").e2_break_t
    T = read("step_bm_items.csv.gz")[["id", "time_utc"]].set_index("id").time_utc
    c = read("step_bl_tri.csv.gz")[["id", "c_break_t"]].set_index("id").c_break_t
    out = []
    for r in P.to_dict("records"):
        i = r["id"]
        decided = max(pd.Timestamp(e[i]) + MIN, pd.Timestamp(T[i])) if r["形"] == "e2" else pd.Timestamp(c[i])
        out.append(dict(id=i, side=r["side"], entry=r["入る値段"], stop=r["損切り"], target=r["利確"], decided_utc=fmt(decided), entry_bar_utc=fmt(r["入る時刻_utc"])))
    return out, P


def git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=trial", "-c", "user.email=trial@example.invalid", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)


def stops(fn):
    try: fn()
    except F.Stop as ex: return str(ex)
    return None


def trial():
    got, P = rows()
    d = Path(tempfile.mkdtemp(prefix="cb_seal_", dir=SCRATCH)); git(d, "init", "-q"); t = d / "TRIAL.csv"
    F.freeze(got, t)
    assert stops(lambda: F.load_frozen(t)) is not None                      # git に入れる前は止まる
    git(d, "add", "-A"); git(d, "commit", "-qm", "trial seal")
    L = F.load_frozen(t)
    res = dict(行=len(P), 封に入った行=len(L))
    bad = [r["id"] for r in P.to_dict("records") if not (L[r["id"]]["side"] == r["side"] and all(abs(L[r["id"]][k] - float(r[j])) < 5e-6 for k, j in (("entry", "入る値段"), ("stop", "損切り"), ("target", "利確")))
           and L[r["id"]]["entry_bar_utc"] == fmt(r["入る時刻_utc"]))]
    res["読み戻しが元の表と違う行"] = len(bad)
    res["値段の字が5桁で丸められた値"] = sum(abs(float(r[k]) - round(float(r[k]), 5)) > 1e-12 for r in got for k in F.PRICES)
    keep = t.read_bytes()
    first = got[0]; old = f"{float(first['stop']):.5f}"; new = f"{float(first['stop']) + .001:.5f}"
    line = next(x for x in keep.decode().splitlines() if x.startswith(first["id"] + ","))
    t.write_bytes(keep.decode().replace(line, line.replace(old, new), 1).encode())
    res["値段を1つ変える"] = stops(lambda: F.load_frozen(t))
    seal = F.seal_path(t); keep_seal = seal.read_bytes()
    import hashlib
    seal.write_text(json.dumps(dict(sha256=hashlib.sha256(t.read_bytes()).hexdigest(), rows=len(got)), sort_keys=True) + "\n")
    res["値段と封を両方作り直す"] = stops(lambda: F.load_frozen(t))
    t.write_bytes(keep); seal.write_bytes(keep_seal)
    late = [dict(r) for r in got]; late[0]["decided_utc"] = fmt(pd.Timestamp(late[0]["entry_bar_utc"]) + pd.Timedelta(seconds=1))
    res["決めた時刻が入る足より後"] = stops(lambda: F.freeze(late, d / "TRIAL_late.csv"))
    assert res["値段を1つ変える"] and res["値段と封を両方作り直す"] and res["決めた時刻が入る足より後"] and not bad
    gap = [(pd.Timestamp(r["entry_bar_utc"]) - pd.Timestamp(r["decided_utc"])) / MIN for r in got]
    res["入る足-決めた時刻_分"] = dict(最小=min(gap), 同じ=sum(g == 0 for g in gap), 最大=max(gap))
    e = read("step_bj_e2.csv.gz")[["id", "e2_status"]]; q = P.merge(e, on="id", how="left")
    res["e2_入る前にそろっていた行"] = int(((q["形"] == "e2") & (q.e2_status != "入る")).sum())
    res["試しの場所"] = str(d)
    for k, v in res.items(): print(k, ":", v)


if __name__ == "__main__":
    trial()
