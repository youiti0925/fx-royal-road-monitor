"""手順FA の別の書き方での確かめ。K31 は条件を1本ずつの繰り返しで書き直す(波の決め方は read.wave_big と失効の式のまま)。K06 の印は S.crisis(1分足の別の作り)。
python -B step_fa_check.py DIR i n 秒"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("fa_main", HERE / "code/step_fa_cols.py"); A = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(A)
S, read, np, pd, BD = A.S, A.read, A.np, A.pd, A.BD


def k31(d, T, sg, px):
    w = read.wave_big(d, "H4", T)
    if not w.get("ok") or w["dir"] != sg or BD.I.void_at(dict(d=d, R=dict(T=str(T)[:19])), w, "H4") is not None or w["depth"] < .5 - 1e-9: return "×"
    p0, p1 = round(w["start_px"], 3), round(w["end_px"], 3); lo, hi = round(w["band_lo_px"], 3), round(w["band_hi_px"], 3)
    t0, t1 = np.datetime64(w["start_t"], "ns"), np.datetime64(w["end_t"], "ns")
    first5 = d.end["M5"][0]
    bars = [(d.end["H4"][k], d.arr["H4"][1][k], d.arr["H4"][2][k], d.arr["H4"][3][k], 1.0) for k in range(d.n_at("H4", T)) if d.end["H4"][k] <= first5 and d.end["H4"][k] >= t0 - np.timedelta64(10, "D")]
    a = int(np.searchsorted(d.end["M5"], t0 - np.timedelta64(10, "D")))
    bars += [(d.end["M5"][k], d.arr["M5"][1][k], d.arr["M5"][2][k], d.arr["M5"][3][k], 1 / 48) for k in range(a, d.n_at("M5", T))]
    top, bot = max(p0, p1), min(p0, p1); count = -1; endclose = None; far = []
    for e, h, l, c, weight in bars:
        if e < t0: continue
        if e <= t1:
            if h > top + 1e-9 or l < bot - 1e-9: return "×"
            count = 0 if count < 0 else count + weight
            endclose = c
        else: far.append(l if p1 > p0 else h)
    if count < 1 - 1e-9: return "×"
    back = min([endclose] + far) if p1 > p0 else max([endclose] + far)
    if abs(p1 - back) / abs(p1 - p0) >= .786 - 1e-9: return "×"
    gap = max(lo - px, px - hi, 0.0) * 100
    atr = round(100 * float(read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))), 1)
    if float(f"{round(gap, 1) / atr:.2f}") > .5: return "×"
    n = d.n_at("M15", T); seq = [(d.end["M15"][k], d.arr["M15"][1][k], d.arr["M15"][2][k]) for k in range(max(0, n - 60), n)]
    n5 = d.n_at("M5", T); j = d.n_at("M5", d.end["M15"][n - 1])
    if n5 > j: seq.append((d.end["M5"][n5 - 1], d.arr["M5"][1][j:n5].max(), d.arr["M5"][2][j:n5].min()))
    ago = next((k for k, (e, h, l) in enumerate(reversed(seq)) if e > t1 and l <= hi + 1e-9 and h >= lo - 1e-9), None)
    if ago is None or ago > 24: return "×"
    inside = lo - 1e-9 <= px <= hi + 1e-9; turned = px > hi if p1 > p0 else px < lo
    return "○" if inside or turned else "×"


def mark(d, c, T, sg):
    """印: read の sharp_move(S.crisis)。同じ1本のときは、その足の陰陽(bf2 と同じ)。"""
    return S.crisis(c, T, sg)["K06_state"]


if __name__ == "__main__":
    folder = Path(sys.argv[1]); i, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
    p = folder / f"check{i}.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    rows = A.base(); rows = [rows[k] for k in np.sort(np.random.RandomState(301).choice(len(rows), 200, replace=False))][i::n]
    m1, c = S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c)
    for r in rows:
        if r["id"] in got: continue
        if time.time() - start > budget: break
        T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1
        got[r["id"]] = dict(K31=k31(d, T, sg, r["px"]), st=mark(d, c, T, sg), old06=r["K06"], name=r["name_b"], side=r["side"], old17=r["K17"])
        if len(got) % 20 == 0: p.write_bytes(pickle.dumps(got))
    p.write_bytes(pickle.dumps(got)); print("check", i, len(got), "/", len(rows), flush=True)
