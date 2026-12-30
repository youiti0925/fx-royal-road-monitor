"""実験。観測専用 / READY通知不可 / 売買未使用。D42: 抜けた足の後の時刻で、同じプログラム(read→items)を走らせる試験用の表。
入る場面の一覧ではない。勝ち負けは見ない。その時刻より後の足は使わない。
python -B after_break.py run DIR 0|1 [秒]   (2つに分けて走らせる。途中で止まっても続きから)
python -B after_break.py report DIR        表と回数
python -B after_break.py cut DIR [秒]      表の12行を、後の足を消したデータで作り直して同じか"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7items", HERE / "code/items.py")
I = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(I)
read, np, pd, v6h = I.read, I.np, I.pd, I.v6h
AFTER = (0, 1, 3, 6, 12, 24)                    # 0 は比べる元(抜けた足の時刻)
KEYS = ("K14", "K24", "K28", "K29", "K40", "K43")
OUT = HERE / "tables/after_break.csv"


def later(d, T, n):
    """T に閉じた5分足から n 本後の5分足が閉じる時刻。"""
    i = d.n_at("M5", np.datetime64(T.replace(" ", "T"), "ns")) - 1
    return str(d.end["M5"][i + n])[:19]


def one(c, s, n, T):
    d = read.prep(c); R = read.read(c, np.datetime64(T, "ns")); x = dict(R=R, d=d, tf=s["tf"], sg=s["sg"])
    A = {k: {**I.FUNCS, **I.FUNCS2}[k](x) for k in KEYS}
    e, kind = I.scene_line(x)
    o = dict(id=s["id"], after=n, time_utc=T, tf=s["tf"], side="買い" if s["sg"] > 0 else "売り", close=round(R["close_px"], 3))
    o.update(line_kind=kind, line_brk_t="" if e is None else e["brk_t"], line_state="" if e is None else e["state"],
             line_pts="" if e is None else f"{int(e['ln'][0])}-{int(e['ln'][2])}",
             gap_pips="" if e is None else round(100 * s["sg"] * (R["close_px"] - float(v6h.at(e["ln"], d.n_at(s["tf"], np.datetime64(T, "ns"))))), 1))
    for k in KEYS: o[k], o[f"{k}_why"] = A[k]
    return o


def keep(folder, part):
    p = Path(folder) / f"after_{part}.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S.get("_stamp") != stamp(): S = {"_stamp": stamp()}
    return p, S


def stamp():
    return I.stamp() + str(Path(__file__).stat().st_size)


def run(folder, part, budget):
    p, S = keep(folder, part); start = time.time(); m1, c = I.test_read.load(folder); d = read.prep(c)
    todo = I.scenes()[part::2]
    for s in todo:
        for n in AFTER:
            if (s["id"], n) in S or time.time() - start > budget: continue
            S[(s["id"], n)] = one(c, s, n, later(d, s["T"], n))
    p.write_bytes(pickle.dumps(S)); print("part", part, len(S) - 1, "/", len(todo) * len(AFTER), flush=True)


def table(folder):
    S = {**keep(folder, 0)[1], **keep(folder, 1)[1]}
    rows = [S[(s["id"], n)] for s in I.scenes() for n in AFTER]
    T = pd.DataFrame(rows)
    base = {r["id"]: (r["line_pts"], r["line_brk_t"]) for r in rows if r["after"] == 0}
    T.insert(T.columns.get_loc("line_pts") + 1, "same_line_as_break", [int((r["line_pts"], r["line_brk_t"]) == base[r["id"]]) for r in rows])
    return T


def report(folder):
    T = table(folder)
    OUT.write_text("# 実験。観測専用 / READY通知不可 / 売買未使用。試験用の表(入る場面の一覧ではない)。131の時刻(直す前のプログラムの場面)の抜けた足の after 本後(5分足)。勝ち負けは計算していない。\n")
    T.to_csv(OUT, mode="a", index=False)
    for k in KEYS:
        print(k); print(pd.crosstab(T.after, T[k]).to_string())
    print("同じ線のまま", T.groupby("after").same_line_as_break.sum().to_dict())


def cut(folder, budget):
    p = Path(folder) / "after_cut.pkl"; S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S.get("_stamp") != stamp(): S = {"_stamp": stamp()}
    T = table(folder); rows = T[T.after > 0].iloc[::(len(T[T.after > 0]) // 12)].head(12)
    start = time.time(); m1, c = I.test_read.load(folder); scenes = {s["id"]: s for s in I.scenes()}
    for r in rows.to_dict("records"):
        key = (r["id"], r["after"])
        if key in S or time.time() - start > budget: continue
        t = pd.Timestamp(r["time_utc"]); c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t)
        got = one(c2, scenes[r["id"]], r["after"], r["time_utc"])
        S[key] = [k for k in got if str(got[k]) != str(r[k])]
    p.write_bytes(pickle.dumps(S)); bad = {k: v for k, v in S.items() if k != "_stamp" and v}
    print("後の足の試験(表の行)", len(S) - 1, "/", len(rows), "違う行", len(bad), list(bad.items())[:4])


if __name__ == "__main__":
    mode, folder = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 80.0)
    elif mode == "cut": cut(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
    else: report(folder)
