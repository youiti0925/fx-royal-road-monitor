"""実験。観測専用 / READY通知不可 / 売買未使用。手順DQ2の(3): 斜めの線の抜けの場面を、今の形と「0.3 本分で割れを見る線」で探し直して数える。場面の表には足さない。勝ち負けは読まない。
今の形 = scenes.slant_neck の斜めの線の部分そのまま。0.3 の形 = v6h.line_of_side の割れの見方だけ(+.001 → その足の ATR の 0.3 本分以上)を、この実行の中だけで差し替える(ファイルは直さない)。
python -B step_dq2_scan.py run 控えの場所 now|th [秒] / count 控えの場所 / depth 控えの場所"""
import importlib.util
import os
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7scenes", HERE / "code/scenes.py"); S = importlib.util.module_from_spec(sp); sys.modules["v7scenes"] = S; sp.loader.exec_module(S)
read, np, pd, v6h = S.read, S.np, S.pd, S.v6h
A, Z, TH = "2022-09-01", "2023-02-28", .3   # count/depth の期間。run は環境変数 DQ2_A, DQ2_Z で広げられる


def line_of_side_th(c, tf, up, n, N, alive):
    """v6h.line_of_side と同じ。違いは割れの行だけ。"""
    def f():
        o, h, l, cl = c.arr[tf]; sign = 1 if up else -1
        px = h if up else l; y = sign * px; yc = sign * cl
        L = v6h.local(c, tf, up)
        L = L[(L >= n - N) & (L <= n - 3)]
        if len(L) < 4: return None
        atr = c.X["atr"][tf]; off = c.off.get(tf, 0)
        tol = .25 * float(atr[n - 1])
        s = int(L[np.argmax(y[L])]); best = None
        for e in L:
            e = int(e)
            if abs(e - s) < 20: continue
            a, b = min(s, e), max(s, e)
            sl = (y[b] - y[a]) / (b - a)
            touches = []
            for i in L[(L >= a + 4) & (L <= b - 4)]:
                if abs(y[i] - (y[a] + sl * (i - a))) <= tol and (not touches or i - touches[-1] >= 4): touches.append(int(i))
            if len(touches) < 2: continue
            z = n if alive else b + 1
            assert a >= off
            if (yc[a:z] - (y[a] + sl * (np.arange(a, z) - a)) >= TH * atr[a - off:z - off]).any(): continue
            key = (abs(sl), len(touches), b)
            if best is None or key > best[0]: best = (key, (a, float(px[a]), b, float(sign * sl), touches))
        return None if best is None else best[1]
    return c.m(("sl03", tf, up, n, N, alive), f)


def bar(d, i):
    T = d.end["M5"][i]; Ts = S.key_t(T); out = []
    for tf in ("M15", "M5"):
        L = read.slants(d, T, tf); q = read.pattern(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
        for side, sg in (("upper", 1), ("lower", -1)):
            for e in L[side]:
                if e["brk_t"] == Ts and e["state"] != "抜けていない":
                    out.append((str(T)[:16], tf, S.SIDE[sg], e["a_t"], e["b_t"], int(e["brk_no"])))
    return out


def days(a=None, z=None):
    return [str(x)[:10] for x in pd.date_range(a or A, z or Z)]


def run(folder, mode, budget):
    p = Path(folder); start = time.time()
    todo = [x for x in days(os.environ.get("DQ2_A"), os.environ.get("DQ2_Z")) if not (p / f"{mode}_{x}.pkl").exists()]
    if not todo: print("残り 0 日"); return
    if mode == "th": v6h.line_of_side = line_of_side_th
    _, c = S.load(folder); d = read.prep(c); done = 0
    for day in todo:
        if time.time() - start > budget: break
        t = time.time(); got = [r for i in S.day_bars(d, day) for r in bar(d, i)]
        (p / f"{mode}_{day}.tmp").write_bytes(pickle.dumps(got)); (p / f"{mode}_{day}.tmp").replace(p / f"{mode}_{day}.pkl"); done += 1
        d.memo = {k: v for k, v in d.memo.items() if k[0] not in ("sl", "sl03", "pat6h")} if len(d.memo) > 400000 else d.memo
        if done % 10 == 1: print(day, len(got), f"{time.time() - t:.1f}秒", flush=True)
    print(mode, "した", done, "残り", len(todo) - done, flush=True)


def count(folder):
    p = Path(folder); got = {}
    for m in ("now", "th"):
        miss = [x for x in days() if not (p / f"{m}_{x}.pkl").exists()]; assert not miss, (m, len(miss))
        got[m] = [r for x in days() for r in pickle.loads((p / f"{m}_{x}.pkl").read_bytes())]
    L = pd.read_csv(HERE / "tables/scene_lines_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
    L = L[L.type == "1"]
    tab = {(r.time_utc.replace(" ", "T")[:16], r.tf, r.side, r.a_t, r.b_t) for r in L.itertuples()}
    now = {r[:5] for r in got["now"]}; th = {r[:5] for r in got["th"]}
    print("表の斜めの行", len(L), "別々", len(tab), "/ 今の形で走り直し", len(got["now"]), "別々", len(now), "/ 表にだけ", len(tab - now), "走り直しにだけ", len(now - tab))
    key = lambda s: {(r[0], r[2]) for r in s}
    for nm, s in (("表(今の場面)", tab), ("0.3の形", th)): print(nm, "行", len(s), "時刻×向き", len(key(s)))
    same, new, gone = key(th) & key(tab), key(th) - key(tab), key(tab) - key(th)
    print("時刻×向き: 同じ", len(same), "新しい(今の場面の斜めに無い)", len(new), "今の場面にあって0.3に無い", len(gone))
    nr = [r for r in {r[:5]: r for r in got["th"]}.values() if (r[0], r[2]) in new]
    print("新しい行", len(nr), "足", pd.Series([r[1] for r in nr]).value_counts().to_dict(), "何回目の抜け", pd.Series([min(r[5], 3) for r in nr]).value_counts().sort_index().to_dict(), "(3は3回目以上)")
    print("新しい時刻×向きのうち1回目の抜けがある", len({(r[0], r[2]) for r in nr if r[5] == 1}))
    allt = pd.read_csv(HERE / "tables/scene_lines_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
    ot = {(r.time_utc.replace(" ", "T")[:16], r.side) for r in allt.itertuples()}
    print("新しい時刻×向きのうち、首・水平の場面も無い", len(new - ot))


def depth(folder):
    """0.3の形の場面のうち、抜けた5分足の終値が、線の足の ATR の 0.3 本分以上外の物(新しい時刻×向き)。"""
    p = Path(folder); got = [r for x in days() for r in pickle.loads((p / f"th_{x}.pkl").read_bytes())]
    L = pd.read_csv(HERE / "tables/scene_lines_halfyear.csv", comment="#", dtype=str, keep_default_na=False); L = L[L.type == "1"]
    old = {(r.time_utc.replace(" ", "T")[:16], r.side) for r in L.itertuples()}
    _, c = S.load(folder); d = read.prep(c); all_, deep, deep1 = set(), set(), set()
    for T, tf, side, a_t, b_t, no in got:
        if (T, side) in old: continue
        up = side == "買い"; px = d.arr[tf][1 if up else 2]; a, b = (S.pivot_i(d, tf, t) for t in (a_t, b_t))
        n5 = d.n_at("M5", np.datetime64(T, "ns")); m = S.line_m(d, tf, n5)
        v = px[a] + (px[b] - px[a]) / (b - a) * (m - a)
        over = (1 if up else -1) * (d.arr["M5"][3][n5 - 1] - v); assert over > 0, (T, tf)
        all_.add((T, side))
        if over >= TH * d.X["atr"][tf][d.n_at(tf, np.datetime64(T, "ns")) - 1 - d.off.get(tf, 0)]:
            deep.add((T, side))
            if no == 1: deep1.add((T, side))
    print("新しい時刻×向き", len(all_), "抜けた終値が 0.3 本分以上外", len(deep), "うち1回目の抜け", len(deep1))


if __name__ == "__main__":
    if sys.argv[1] == "run": run(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 500.0)
    elif sys.argv[1] == "count": count(sys.argv[2])
    else: depth(sys.argv[2])
