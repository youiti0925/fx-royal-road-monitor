"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM2: K09 = step_by の K09_fix_wide の決まり。届いた線の一覧を作り直して K47〜K50 の部品に渡す。三角397にも同じ決まりを当てる。勝ち負けは計算しない。
python -B step_bm2_k09.py DIR  -> DIR/k09.pkl (id -> 答え・届いた線・名前・値段・何本前・比べる列)"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7by_bm2", HERE / "code/step_by_k09.py"); Y = importlib.util.module_from_spec(sp); sp.loader.exec_module(Y)
pd, np, read_csv, TAB, OK = Y.pd, Y.np, Y.read_csv, Y.TAB, Y.OK
WIDE = set("acdef") | {"b"}


def one(B, P, F, r):
    c = Y.context(B, P, F, r); o = {}
    v, got = Y.answer(c, WIDE); name, px, ago = Y.best(got, c["f"]["extreme"])
    o.update(K09=v, K09_name=name, K09_px=px, K09_bars_ago=ago, lines=[(g[0], g[1]) for g in got if g[1] is not None])
    o["K09_now"] = Y.answer(c, set("abcdefg"))[0]; o["K09_fix"] = Y.answer(c, set("acdef1"))[0]; o["K09_fix24"] = Y.answer(c, set("acdef"))[0]
    return o


def main(folder):
    B, P, F = Y.load()
    W = read_csv(TAB / "step_by_k09.csv.gz").set_index("id")
    X = read_csv(TAB / "step_bm_items.csv.gz")[["id", "time_utc", "side", "K31"]]
    assert len(X) == len(W) == 9585 and X.time_utc.max() < "2024-02-01"
    out, diff = {}, 0
    for r in X.to_dict("records"):
        o = one(B, P, F, r); w = W.loc[r["id"]]
        diff += (o["K09"], o["K09_name"], str(o["K09_px"]), str(o["K09_bars_ago"])) != (w.K09_fix_wide, w.K09_fix_wide_name, w.K09_fix_wide_px and str(float(w.K09_fix_wide_px)), w.K09_fix_wide_bars_ago)
        out[r["id"]] = o
    print("9585 の作り直しと step_by の表の違い", diff)
    tri = {}
    for f in sorted(Path(folder).glob("tri_*of2.pkl")): tri.update(pickle.loads(f.read_bytes()))
    old = read_csv(TAB / "step_bm2_items_tri.csv.gz").set_index("id"); bl = read_csv(TAB / "step_bl_tri.csv.gz").set_index("id"); assert len(tri) == 397
    FT = {i: x["facts"]["facts"] for i, x in tri.items()}
    for i, x in tri.items():
        t = bl.at[i, "c_break_t"]; assert t < "2024-02-01" and "extreme_t" in FT[i]
        k31 = old.at[i, "K31"]
        out[i] = one(B, P, FT, dict(id=i, time_utc=t, side="買い" if bl.at[i, "c_side"] == "上" else "売り", K31="×" if k31 == "対象外" else k31))
    (Path(folder) / "k09.pkl").write_bytes(pickle.dumps(out))
    print("三角", len(tri), "K09 ○", sum(out[i]["K09"] == OK for i in tri), "今の決まり ○", sum(out[i]["K09_now"] == OK for i in tri))


if __name__ == "__main__":
    main(sys.argv[1])
