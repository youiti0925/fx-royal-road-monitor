"""実験。観測専用 / READY通知不可 / 売買未使用。手順BE の後の足の試験: 30行で、時刻 T より後の1分足を消して作り直し、同じ答えか。
python -B step_be_cut.py DIR 何本目 本数"""
import importlib.util
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("step_be_rows_c", HERE / "code/step_be_rows.py")
TB = _load("step_be_table_c", HERE / "code/step_be_table.py")
K = _load("step_be_k44_c", HERE / "code/step_be_k44.py")
S, read, np, pd, M = B.S, B.read, B.np, B.pd, B.M


def picks():
    """半年分15行・追加15行。行の並びで等間隔。"""
    out = []
    for p in TB.PERIODS:
        T, g = B.table(p)
        out += [(p, T, g, int((j + .5) * len(T) / 15)) for j in range(15)]
    return out


def norm(o):
    return json.dumps(o, default=TB._plain, ensure_ascii=False, sort_keys=True)


def main(folder, k, n):
    B.fast_dtw(folder); m1, c = S.load(folder); daily = M.data()["daily"]; bad = 0
    P = picks()[k::n]; full = read.prep(c)
    Ls = {p: K.table(p) for p in TB.PERIODS}
    got_full = []
    for p, T, g, i in P:
        r = next(T.iloc[[i]].itertuples(index=False)); rep = B.rep_line(g, r); L = Ls[p]
        lines = L[(L.after_back_t == r.time_utc) & (L.side == r.side)]
        got_full.append((p, r, rep, lines))
    for p, r, rep, lines in got_full:
        t = pd.Timestamp(r.time_utc)
        c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t); d2 = read.prep(c2)
        res = []
        for d in (full, d2):
            B._OLD.clear(); B._RC.clear()
            o = B.one(d, daily, r, rep)
            if o["facts"].get("dwave"): o["facts"]["dwave"].pop("wave", None)
            fake = K.OnlyPrices(K.stripped(d))
            k44 = {}
            for tt, gg in lines.groupby("time_utc"):
                k44.update(K.one_time(fake.d2, fake, tt, list(gg.itertuples(index=False))))
            res.append((o, k44))
        diff = [x for x in res[0][0] if norm(res[0][0][x]) != norm(res[1][0][x])] + (["K44"] if norm(res[0][1]) != norm(res[1][1]) else [])
        bad += bool(diff)
        print("cut", p, r.id, r.time_utc, "違い" if diff else "同じ", diff, flush=True)
    print(f"part{k} 違う行 {bad} / {len(got_full)}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
