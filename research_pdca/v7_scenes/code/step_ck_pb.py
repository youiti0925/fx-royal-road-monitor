"""実験。観測専用 / 売買未使用。手順CK: 線の行の「型の抜け(M162)」を入る時刻で測る(step_ck_build.run_line の pb と同じ呼び方)。勝ち負けは読まない。
python -B step_ck_pb.py   1回 約50秒。終わるまで繰り返す(途中は scratchpad)。"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
t0 = time.time()
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ck_pb.pkl")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


IN3 = _load("ckp_in3", "step_bm3_inputs.py"); BU = _load("ckp_bu", "step_bu_neck.py"); BI2 = _load("ckp_bi2", "step_bi2_table.py"); BI = _load("ckp_bi", "step_bi_table.py")
read, np, pd = IN3.read, BI.np, BI.pd
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def main():
    done = pickle.loads(WORK.read_bytes()) if WORK.exists() else {}
    R = rd("step_dw5_main.csv.gz"); R = R[R["形"] == "e2"]
    src = pd.concat([rd(f"items45_{p}.csv.gz").assign(src=p) for p in ("halfyear", "2y_extra")]).set_index("id")
    d = BI.F.load(BI.CACHE)
    for r in R.to_dict("records"):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > 50: break
        T_s = r["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); side = r["向き"]; sg = 1 if side == "買い" else -1
        try:
            tf = src.at[i, "tf"] if src.at[i, "tf"] in ("M15", "M5") else "M15"; x = dict(R=read.read_data(d, T), d=d, tf=tf, sg=sg)
            q = read.pattern(d, T, tf); L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
            k38 = BI2.k38(d, T, tf, q, L, BI.k25_all(x)["k25a_pattern"])
            ur = dict(id=i, time_utc=T_s, side=side, tf=tf, k38_name_slope=k38["k38_name_slope"], k38_lines=k38["k38_lines"])
            try: name = BU.flat_name(d, ur) if k38["k38_name_slope"] else ""
            except Exception: name = ""
            ur["k38_name_flat_height"] = name
            try: pb = (IN3.line_pattern(d, ur, k38["k38_lines"], name) if name else IN3.breaks("", sg, None, None))[1]
            except Exception: pb = "×"                       # run_line と同じ(型の線を作り直せない=×)
            done[i] = dict(pb=pb, name=name)
        except Exception as ex: done[i] = dict(error=f"{type(ex).__name__}:{ex}"[:200])
    WORK.write_bytes(pickle.dumps(done))
    n = sum(i in done for i in R.id)
    print("pb", n, "/", len(R), f"{time.time() - t0:.0f}秒", "error", sum("error" in v for v in done.values()))
    if n == len(R): print("pb全部")


if __name__ == "__main__":
    main()
