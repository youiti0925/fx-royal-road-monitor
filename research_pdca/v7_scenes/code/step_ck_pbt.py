"""実験。観測専用 / 売買未使用。手順CK: 型の抜けの「抜けた足の時刻」を足す(step_ck_pb.py と同じ呼び方。入る時刻まで)。勝ち負けは読まない。
python -B step_ck_pbt.py   1回 約50秒。「残り 0」まで繰り返す。結果は scratchpad/ck_pbt.pkl。"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
t0 = time.time()
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
S = Path("/tmp/claude-0/s/297670254253/scratchpad")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


def main():
    pb = {}
    for k in (0, 1): pb.update(pickle.loads((S / f"ck_pb_{k}.pkl").read_bytes()))
    work = S / "ck_pbt.pkl"; done = pickle.loads(work.read_bytes()) if work.exists() else {}
    want = [i for i, v in pb.items() if v["name"] and not v["text"].endswith("(抜けていない)") and "型は無い" not in v["text"]]
    todo = [i for i in want if i not in done]
    if todo:
        IN3 = _load("ckt_in3", "step_bm3_inputs.py"); BI2 = _load("ckt_bi2", "step_bi2_table.py"); BI = _load("ckt_bi", "step_bi_table.py")
        read, np, pd = IN3.read, BI.np, BI.pd
        rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
        base = next(x for x in (TAB / "step_ck_plan3.csv").read_text().splitlines() if x.startswith("土台,")).split(",")[3] + ".csv.gz"
        R = rd(base).set_index("id"); src = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
        d = BI.F.load(BI.CACHE)
        for c, i in enumerate(todo):
            if time.time() - t0 > 45: break
            T_s = R.at[i, "入る時刻_utc"][:16]; assert T_s < "2024-02-01"; T = np.datetime64(T_s, "ns"); sg = 1 if R.at[i, "向き"] == "買い" else -1
            tf = src.at[i, "tf"] if src.at[i, "tf"] in ("M15", "M5") else "M15"; x = dict(R=read.read_data(d, T), d=d, tf=tf, sg=sg)
            q = read.pattern(d, T, tf); L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
            kind = BI2.k38(d, T, tf, q, L, BI.k25_all(x)["k25a_pattern"])["k38_lines"]
            if kind.startswith("型の2本"): L = dict(upper=[], lower=[]); read.add_pattern_lines(d, T, tf, L, q)
            u, l = L["upper"][0], L["lower"][0]; mine, other = (u, l) if sg > 0 else (l, u)
            e = other if "逆の側" in pb[i]["text"] else mine
            assert e["brk_t"] and e["brk_t"] <= T_s and e["state"] in pb[i]["text"] or "逆の側" in pb[i]["text"] and e["brk_t"] <= T_s, (i, e["state"], e["brk_t"], pb[i]["text"])
            done[i] = dict(brk_t=e["brk_t"], state=e["state"])
            if c % 5 == 0: work.write_bytes(pickle.dumps(done))
        work.write_bytes(pickle.dumps(done))
    print("残り", len(want) - len(done), "/", len(want), flush=True)


if __name__ == "__main__":
    main()
