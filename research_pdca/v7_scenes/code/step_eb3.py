"""実験。観測専用 / READY通知不可 / 売買未使用。手順EB3: step_eb2 の似ている場面の一覧を、今の主の表 step_dw7_main で作り直す(dw7 で主の 1 行 X0565 の利確が替わった)。
似せ方・表し方・20個・24時間・同じ日は step_eb2 / step_eb のまま(呼ぶだけ)。変えるのは土台の表だけ。前の表(step_eb2_*)は消さない。勝ち負けは作らない・読まない。
終わった時刻は「相手に使えるか」を決めるためだけに使う。表示も集計もしない。
python3 -B code/step_eb3.py ends | build 秒 | diff        (build は「全部済み」まで繰り返す)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("eb3_eb2", HERE / "code/step_eb2.py"); E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)
B, np, pd, rd, TAB = E.B, E.np, E.pd, E.rd, E.TAB
ENDS3, SIM3 = TAB / "step_eb3_ends.csv.gz", TAB / "step_eb3_similar.csv.gz"
E.WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/side6/FIXE/eb3")
_main = E.main_rows
E.main_rows = lambda name="step_dw7_main.csv.gz", n=1658: _main(name, n)          # finder も dw7 の行を使う


def put(X, p, head):
    import gzip
    p.write_bytes(gzip.compress(("# 実験。観測専用。" + head + " 作り方 code/step_eb3.py。勝ち負けは読んでいない。\n" + X.to_csv(index=False)).encode(), mtime=0))


def ends():
    L, _t = E.main_rows(); RE = E._load("eb3re", "royal_engine_by_designer.py"); G = RE.Engine(); assert G.t.max() < np.datetime64("2024-02-01")
    X = pd.DataFrame([dict(id=r.id, 終わった時刻=B.end_time(G, r.向き, r.入る時刻_utc, r.損切り, r.利確)) for r in L.itertuples()])
    put(X, ENDS3, "手順EB3: 主の線 1,658 の終わった時刻(損切り・利確は step_dw7_main)。相手に使えるかを決めるためだけ。空=データの終わりまで終わらない。")
    print("行", len(X), "->", ENDS3.name)


def build(sec):
    E.WORK.mkdir(parents=True, exist_ok=True); L, tri = E.main_rows(); CS, S = E.finder(); e = E.series(ENDS3); t0 = time.time()
    p = E.WORK / "build.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in L.id:
        if i in done: continue
        if time.time() - t0 > sec: break
        done[i] = B.lists(CS, S, L, i, e)
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(L))
    if len(done) < len(L): return
    put(pd.DataFrame([r for i in L.id for r in done[i]]), SIM3, f"手順EB3: 主の線 1,658(step_dw7_main)の似ている相手。決まりは step_eb と同じ。三角の主 {tri} は一覧に入れていない。"); print("全部済み", SIM3.name)


def diff():
    """前の一覧(eb2)と違う場面と、その原因が終わった時刻の替わった場面だけかを見る。時刻そのものは出さない。"""
    L, _t = E.main_rows(); old, _n = _main("step_dw6_main.csv.gz", 1658)
    ch = [i for i in L.id if any(L.at[i, c] != old.at[i, c] for c in ("向き", "入る時刻_utc", "入る値段", "損切り", "利確"))]
    a, b = (rd(n).set_index("id").終わった時刻 for n in ("step_eb2_ends.csv.gz", ENDS3.name)); endch = [i for i in L.id if a[i] != b[i]]
    A, Bt = rd("step_eb2_similar.csv.gz"), rd(SIM3.name)
    key = lambda F: {k: [tuple(r) for r in g.values.tolist()] for k, g in F.groupby(["今のid", "表し方"], sort=False)}
    x, y = key(A), key(Bt); assert set(x) == set(y)
    dif = [k for k in x if x[k] != y[k]]
    # 終わった時刻が替わった相手を抜くと、違いは残らない事(残れば、ほかの原因)
    cols = list(A.columns); pid = cols.index("相手のid")
    entered = lambda rows: {r[pid] for r in rows if r[pid]}
    other = [k for k in dif if not (entered(x[k]) ^ entered(y[k])) & set(endch)]
    print("土台で値が替わった主の場面", ch, "/ 終わった時刻が替わった場面", endch)
    print("相手の並びが替わった(今の場面×表し方)", len(dif), "今の場面", len({k[0] for k in dif}), "/ 全部", len(x))
    print("うち、替わった場面が相手に出入りしていないもの", len(other), "/ 行数", len(A), len(Bt))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["ends"]: ends()
    elif a == ["diff"]: diff()
    elif a[:1] == ["build"] and len(a) == 2: build(float(a[1]))
    else: raise SystemExit(__doc__)
