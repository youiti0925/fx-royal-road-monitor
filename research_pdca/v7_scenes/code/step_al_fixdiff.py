"""実験。観測専用 / READY通知不可 / 売買未使用。手順AL の1: 負の添字を直す前と後で、答えの表の何行・どの列が変わるかを数える。勝ち負けは数えない。
python -B step_al_fixdiff.py cand DIR | calc DIR before|after 秒 | diff DIR
cand=直しが届き得る行(時刻が 2022-02-18 より前、または どれかの足の波の端が最初の5分足以前)。ほかの行は負の添字に当たらない。"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7alit", HERE / "code/items45.py")
S, read, np, pd, I = Q.S, Q.read, Q.np, Q.pd, Q.I
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"
SUF = (("halfyear", "R"), ("2y_extra", "X"))


if __name__ == "__main__":
    cmd, out = sys.argv[1], Path(sys.argv[2])
    if cmd == "diff":
        B, A = (pickle.loads((out / f"{k}.pkl").read_bytes()) for k in ("before", "after")); assert B.keys() == A.keys()
        for src in ("halfyear", "2y_extra", "131"):
            ks = [k for k in B if k[0] == src]; cols = {}; rows = []
            for k in ks:
                ch = [c for c in B[k] if str(B[k][c]) != str(A[k][c])]
                for c in ch: cols.setdefault(c, []).append(k[1])
                if ch: rows.append(k[1])
            print(src, "調べた行", len(ks), "変わった行", len(rows), rows[:3], rows[-3:])
            for c, v in cols.items():
                if not c.endswith("_why"):
                    t = pd.Series([f"{B[(src, i)][c]}→{A[(src, i)][c]}" for i in v]).value_counts()
                    print("  ", c, len(v), t.head(3).to_dict())
            print("   文(_why)だけの列", {c: len(v) for c, v in cols.items() if c.endswith("_why")})
        raise SystemExit
    m1, c = S.load(CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c)
    if cmd == "cand":
        out.mkdir(exist_ok=True); e0 = d.end["M5"][0]; got = []
        for src, head in SUF + (("131", None),):
            if head: todo = [(f"{head}{n:04d}", t, side) for n, (t, side, _g) in enumerate(Q.targets(src), 1)]
            else: todo = [(s["id"], s["T"], s["sg"]) for s in I.scenes()]
            hit = []; why = dict(時刻=0, 波の端=0)
            for i, t, side in todo:
                T = np.datetime64(str(t).replace(" ", "T"), "ns")
                early = T < np.datetime64("2022-02-18", "ns")
                ws = [read.wave_big(d, "H4", T)] + [read.wave(d, tf, T, read.flow_series(d, tf)) for tf in ("H1", "M15", "M5")]
                old = any(w.get("end_t") and np.datetime64(w["end_t"].replace(" ", "T"), "ns") <= e0 for w in ws)
                why["時刻"] += bool(early); why["波の端"] += bool(old)
                if early or old: hit.append(i)
            print(src, len(todo), "届き得る", len(hit), why, hit[:2], hit[-2:]); got += [(src, i) for i in hit]
        (out / "cand.pkl").write_bytes(pickle.dumps(got))
    else:
        name, budget = sys.argv[3], float(sys.argv[4]); p = out / f"{name}.pkl"
        K = pickle.loads(p.read_bytes()) if p.exists() else {}
        todo = pickle.loads((out / "cand.pkl").read_bytes()); start = time.time()
        T = {src: Q.targets(src) for src, _ in SUF}; sc = {s["id"]: s for s in I.scenes()}
        for src, i in todo:
            if (src, i) in K: continue
            if time.time() - start > budget: break
            if src == "131":
                x, A = I.answer(c, sc[i]); K[(src, i)] = I.row(sc[i], x, A)
            else:
                t, side, g = T[src][int(i[1:]) - 1]
                K[(src, i)] = Q.flat([Q.one(d, t, side, g)]).drop(columns="id").iloc[0].to_dict()
        p.write_bytes(pickle.dumps(K)); print(name, len(K), "/", len(todo), flush=True)
