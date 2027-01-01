"""実験。観測専用 / 売買未使用。手順CK: 線の行の「型の抜け(M162)」を入る時刻で測る(step_ck_build.run_line の pb と同じ呼び方)。勝ち負けは読まない。
python -B step_ck_pb.py K N   id を N 個に分けた K 番目(0始まり)。主 → 重ね → ほかの順。結果は scratchpad/ck_pb_K.pkl(別のファイル)。
型の線を作り直せない行は × にせず「分からない」にして理由を残す。読む足は 2024-01-31 まで。"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
t0 = time.time()
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
WORKDIR = Path("/tmp/claude-0/s/297670254253/scratchpad")
UNK = "分からない"
# 土台の表の名前は設定の表の「土台」の行(1か所)
BASE = next(x for x in (TAB / "step_ck_plan3.csv").read_text().splitlines() if x.startswith("土台,")).split(",")[3] + ".csv.gz"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


def main(k, n):
    IN3 = _load("ckp_in3", "step_bm3_inputs.py"); BU = _load("ckp_bu", "step_bu_neck.py"); BI2 = _load("ckp_bi2", "step_bi2_table.py"); BI = _load("ckp_bi", "step_bi_table.py")
    read, np, pd = IN3.read, BI.np, BI.pd
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    work = WORKDIR / f"ck_pb_{k}.pkl"
    done = pickle.loads(work.read_bytes()) if work.exists() else {}
    R = rd(BASE); R = R[R["形"] == "e2"]
    R = R.assign(o=R["組_合わせ"].map({"主": 0, "重ね": 1}).fillna(2)).sort_values(["o", "id"]).iloc[k::n]
    src = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    d = BI.F.load(BI.CACHE)
    for c, r in enumerate(R.to_dict("records")):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > 28 * 60: break
        T_s = r["入る時刻_utc"][:16]; assert T_s < "2024-02-01"
        T = np.datetime64(T_s, "ns"); side = r["向き"]; sg = 1 if side == "買い" else -1
        try:
            tf = src.at[i, "tf"] if src.at[i, "tf"] in ("M15", "M5") else "M15"; x = dict(R=read.read_data(d, T), d=d, tf=tf, sg=sg)
            q = read.pattern(d, T, tf); L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
            k38 = BI2.k38(d, T, tf, q, L, BI.k25_all(x)["k25a_pattern"])
            ur = dict(id=i, time_utc=T_s, side=side, tf=tf, k38_name_slope=k38["k38_name_slope"], k38_lines=k38["k38_lines"])
            name = BU.flat_name(d, ur) if k38["k38_name_slope"] else ""
            ur["k38_name_flat_height"] = name
            _k25, pb, text = IN3.line_pattern(d, ur, k38["k38_lines"], name) if name else IN3.breaks("", sg, None, None)
            done[i] = dict(pb=pb, name=name, text=f"型の抜け(M162)={pb}: {text}", error="")
        except Exception as ex:
            why = f"型の線を作り直せない({type(ex).__name__}: {ex})"[:200]
            done[i] = dict(pb=UNK, name="", text=f"型の抜け(M162)={UNK}: {why}", error=why)
        if c % 25 == 0: work.write_bytes(pickle.dumps(done))
    work.write_bytes(pickle.dumps(done))
    print("pb", k, len(done), "/", len(R), f"{time.time() - t0:.0f}秒", "error", sum(bool(v["error"]) for v in done.values()), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
