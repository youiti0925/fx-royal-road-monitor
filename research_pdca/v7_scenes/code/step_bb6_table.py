"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 6回目: 「帯に触れた」は場面の足の帯(ATR×0.25)、「終値が帯の外」は前の帯(線の足の ATR×0.25)。
ほかの決め方は4回目と同じ。前の列は残す。行は消さない。勝ち負けは計算していない。2つの帯の使い分けは AI の仮。
python -B step_bb6_table.py DIR run k n [秒] / report n / cut k n [秒]"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bb6five", HERE / "code/step_bb5_table.py")
B5 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B5)
N, T_, S, read, I, np, pd, TAB, MULT, DOJI = B5.N, B5.T_, B5.S, B5.read, B5.I, B5.np, B5.pd, B5.TAB, B5.MULT, B5.DOJI
SEED_CUT = 20270106


def pushes(d, x, e, back, w_touch, w_close):
    """w_touch: ひげが帯に届いたか、w_close: 終値が帯の外か。I.k24_return と同じ順で帯に触れた足を探す。-> (帯に触れた足, {倍: 足の番号}, 足の数字)"""
    sg = x["sg"]; i, n5, line = I._after_break(x, e); o, h, l, c = d.arr["M5"]; near = l if sg > 0 else h
    touch = None
    if e["brk_t"] and e["state"] not in ("抜けていない", "抜け失敗"):
        kc = I.confirm_bar(x); left = None
        for j in range(i, n5):
            if left is None:
                if sg * (c[j] - line(j)) > w_close + I.EPS: left = j
            elif kc is not None and j > kc and sg * (near[j] - line(j)) <= w_touch + I.EPS: touch = j; break
    info = {}
    for j in ([] if touch is None else range(touch, back + 1)):
        wick = float(sg * ((min(o[j], c[j]) if sg > 0 else max(o[j], c[j])) - near[j])); body = float(abs(c[j] - o[j]))
        if sg * (near[j] - line(j)) <= w_touch + I.EPS and sg * (c[j] - line(j)) > w_close + I.EPS and wick > I.EPS:
            info[j] = (wick, body, N.atr_tf(d, "M5", d.end["M5"][j]))
    return touch, {k: [j for j, (wk, bd, _a) in info.items() if wk >= m * bd - I.EPS] for k, m in MULT}, info


def columns(d, r, t, scene_tf):
    """-> (新しい列, {前の列の名前: 同じ関数で数え直した値}, 絵に使う物)。t までの足だけで決まる。"""
    x, e = N.moment(d, r, t)
    back = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns"), "left"))
    narrow = I.line_band(x); wide = .25 * N.atr_tf(d, scene_tf, d.end["M5"][back])
    again = {}
    for name, ww in (("k24_reject3", narrow), ("k24_reject3b", wide)):
        again.update(B5.cols(d, x, e, back, name, *pushes(d, x, e, back, ww, ww)))
    touch, hits, info = pushes(d, x, e, back, wide, narrow)
    new = B5.cols(d, x, e, back, "k24_reject3c", touch, hits, info)
    new["k24_reject3c_touch_t"] = "" if touch is None else str(d.end["M5"][touch])[:16]
    return new, again, dict(x=x, e=e, back=back, touch=touch, hits=hits, wide=wide, narrow=narrow)


def run(folder, k, n, budget):
    p = Path(folder) / f"bb6_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, ev = N.load(); _, c = S.load(folder); d = read.prep(c); start = time.time(); todo = R.iloc[k::n]
    for r in todo.itertuples():
        if r.id in K: continue
        if time.time() - start > budget: break
        K[r.id] = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)[:2]
    p.write_bytes(pickle.dumps(K)); print(f"part{k} {len(K)}/{len(todo)} {time.time() - start:.0f}秒", flush=True)


def report(folder, n):
    K = {}
    for k in range(n): K.update(pickle.loads((Path(folder) / f"bb6_{k}of{n}.pkl").read_bytes()))
    R, _ = N.load(); assert len(K) == len(R), (len(K), len(R))
    five = pd.read_csv(TAB / "step_bb5_rows.csv.gz", dtype=str, keep_default_na=False)
    print("同じ帯2本で数え直して前の表と違う値", sum(str(K[i][1][c]) != v for c in K[next(iter(K))][1] for i, v in zip(five.id, five[c])))
    O = five.merge(pd.DataFrame([dict(id=i, **K[i][0]) for i in R.id]), on="id", validate="one_to_one"); assert len(O) == len(R)
    O.to_csv(TAB / "step_bb6_rows.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    C = []
    for m in ("05", "10"):
        t = pd.crosstab(O[f"k24_reject3_wick{m}"], O[f"k24_reject3c_wick{m}"])
        print(f"wick{m} 行=前の帯(4回目) 列=3c"); print(t.to_string()); print("3c の数", O[f"k24_reject3c_wick{m}"].value_counts().to_dict())
        for a in t.index:
            for b in t.columns: C.append(dict(column="wick" + m, before=a, after=b, rows=int(t.loc[a, b])))
    pd.DataFrame(C).to_csv(TAB / "step_bb6_counts.csv", index=False)
    names = json_ids(O)
    for nm, rid in names:
        v = O[O.id == rid].iloc[0]
        print(nm, rid, f"0.5倍 {v.k24_reject3_wick05}/{v.k24_reject3b_wick05}/{v.k24_reject3c_wick05}  1倍 {v.k24_reject3_wick10}/{v.k24_reject3b_wick10}/{v.k24_reject3c_wick10}")


def json_ids(O):
    """BB5_01〜06 と BB4_01〜20 の行の番号(それぞれの絵のスクリプトの選び方をそのまま呼ぶ)。"""
    def load(name, f):
        sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
    rd = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    P5, P4 = load("v7bb6p5", "step_bb5_pics.py"), load("v7bb6p4", "step_bb4_pics.py")
    E, R = rd("step_bb_royal_moments.csv.gz"), rd("step_bb_royal_rows.csv.gz")
    a = [(nm, rid) for nm, _, rid in P5.picks(rd("step_bb5_rows.csv.gz"))]
    b = [(nm, rid) for nm, _, rid in P4.picks(E, R, rd("step_bb3_rows.csv.gz"), rd("step_bb2_rows.csv.gz"), rd("step_bb4_rows.csv.gz"))]
    return a + b


def cut(folder, k, n, budget):
    full = pd.read_csv(TAB / "step_bb6_rows.csv.gz", dtype=str, keep_default_na=False)
    R, ev = N.load(); m1, _ = S.load(folder); start = time.time(); bad = 0; done = 0
    for rid in full.sample(30, random_state=SEED_CUT).id.tolist()[k::n]:
        if time.time() - start > budget: break
        r = next(R[R.id == rid].itertuples()); f = full[full.id == rid].iloc[0]; T = pd.Timestamp(r.time_utc)
        d = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        new = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)[0]
        diff = [c for c, v in new.items() if str(v) != f[c]]; bad += bool(diff); done += 1
        print("cut", rid, diff or "同じ", flush=True)
    print(f"part{k} {done}行 違う行 {bad}")


if __name__ == "__main__":
    folder, mode = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
    elif mode == "report": report(folder, int(sys.argv[3]))
    else: cut(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
