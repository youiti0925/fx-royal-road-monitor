"""実験。観測専用 / READY通知不可 / 売買未使用。手順Q の列の絵(手順P の絵と同じ作り・同じ印。題に q_a/q_b/q_c の答え)。場面の記録で、入る所ではない。
python -B step_q_pics.py DIR key / draw Q01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


PP = _load("v7steppp", HERE / "code/step_p_pics.py")
L, B, S, read, np, pd = PP.L, PP.B, PP.S, PP.read, PP.np, PP.pd
PP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_q"
KEY = HERE / "tables/step_q_key.csv"
QC = ["q_age_scene", "k36_q_a", "k36_q_b", "k36_q_c", "k29_q_a", "k29_q_b", "k29_q_c", "k29_n_q_a", "k29_n_q_b", "k29_n_q_c"]


def table():
    A = PP.table("halfyear"); Q = B.read_csv(HERE / "tables/step_q_halfyear.csv.gz")
    return A.merge(Q[["id"] + QC], on="id")


def make_key():
    A = table().sort_values(["time_utc", "side"]).reset_index(drop=True); picked = []

    def free(i):
        r = A.iloc[i]
        return all(not ((r.id == p.id) or ((r.p_tf, r.p_px) == (p.p_tf, p.p_px) and abs(pd.Timestamp(r.time_utc) - pd.Timestamp(p.time_utc)) < pd.Timedelta("24h"))) for p in picked)

    def take(mask, n, word):
        pool = list(A.index[mask]); got = []
        print(word, "の行数", len(pool))
        for k in range(n):
            mid = int((k + .5) * len(pool) / n)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j])), None)
            if hit is None: break
            picked.append(A.iloc[hit]); got.append((word, A.iloc[hit]))
        return got
    a = A.k36_q_a == "○"
    rows = take(a, 6, "q_a○")
    rows += take(~a & ((A.k36_q_b == "○") | (A.k36_q_c == "○")), 3, "q_a○でなくq_bかq_cが○")
    rows += take((A.k36_q_a == "×") & (A.k36_q_b == "×") & (A.k36_q_c == "×"), 3, "全部×")
    out = [dict(name=f"Q{n:02d}", group=w, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, p_side_stops=r.p_side_stops, p_retest_held=r.p_retest_held, p_retest_fail=r.p_retest_fail,
                p_chop24_ex=r.p_chop24_ex, **{c: r[c] for c in QC}) for n, (w, r) in enumerate(rows, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "id", "p_side_stops", "p_retest_held", "p_retest_fail", "p_chop24_ex", "q_age_scene", "k36_q_a", "k36_q_b", "k36_q_c"]].to_string(index=False))


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(folder); assert str(m1.t.max()) < PP.END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work_q"; work.mkdir(exist_ok=True); PP.OUT.mkdir(parents=True, exist_ok=True); T = table(); banner = L.banner
        for name, i in zip(K["name"], K.id):
            if name not in sys.argv[3:]: continue
            r = next(T[T.id == i].itertuples())

            def with_q(lines, w, r=r, name=name):
                head = (f"{name}  手順Q   {r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {float(r.now_px):.3f}", lines[0][1], lines[0][2])
                q = (f"手順Q の K36:  q_a={r.k36_q_a}   q_b={r.k36_q_b}   q_c={r.k36_q_c}    場面の足で抜けてから {r.q_age_scene or '—'}本    k29_q_a/b/c={r.k29_q_a}/{r.k29_q_b}/{r.k29_q_c}(近くでそろうのは {r.k29_n_q_a}/{r.k29_n_q_b}/{r.k29_n_q_c}個)    k31_now={r.k31_now}", "#1b7f3b", 16)
                return banner([head, q] + lines[1:], w)
            L.banner = with_q
            try: PP.draw(d, r, "halfyear", work, name)
            finally: L.banner = banner
