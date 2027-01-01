"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 5回目: 帯の半分の幅を「場面の足の ATR×0.25」にした押し返し(色を問わない)。
ほかの決め方は4回目と同じ。前の列は残す。行は消さない。勝ち負けは計算していない。帯の幅の決め方は AI の仮。
python -B step_bb5_table.py DIR run k n [秒] / report n / cut k n [秒]"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bb5two", HERE / "code/step_bb2_table.py")
N = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(N)
T_, S, read, I, np, pd, TAB = N.T_, N.S, N.read, N.I, N.np, N.pd, N.TAB
MULT = (("05", 0.5), ("10", 1.0))
DOJI, SEED_CUT = 0.1, 20270105


def pushes(d, x, e, back):
    """4回目と同じ決め方(色を問わない): 帯に触れた足〜返した足で、帯に届き・終値が帯の外・線の側のひげ。x の帯の幅を使う。-> (帯に触れた足, {倍: 足の番号})"""
    sg = x["sg"]; _i, _n5, line = I._after_break(x, e); w = I.line_band(x); o, h, l, c = d.arr["M5"]
    touch = I.k24_return(x)[1]; info = {}
    for j in ([] if touch is None else range(touch, back + 1)):
        near = l[j] if sg > 0 else h[j]
        wick = float(sg * ((min(o[j], c[j]) if sg > 0 else max(o[j], c[j])) - near)); body = float(abs(c[j] - o[j]))
        if sg * (near - line(j)) <= w + I.EPS and sg * (c[j] - line(j)) > w + I.EPS and wick > I.EPS:
            info[j] = (wick, body, N.atr_tf(d, "M5", d.end["M5"][j]))
    return touch, {k: [j for j, (wk, bd, _a) in info.items() if wk >= m * bd - I.EPS] for k, m in MULT}, info


def cols(d, x, e, back, name, touch, hits, info):
    sg = x["sg"]; _i, _n5, line = I._after_break(x, e); c = d.arr["M5"][3]; stamp = lambda j: str(d.end["M5"][j])[:16]
    out = {}
    for k, js in hits.items():
        p = f"{name}_wick{k}"
        out[p] = I.WAIT if touch is None else I.yn(bool(js))
        out[p + "_first_t"] = stamp(js[0]) if js else ""
        out[p + "_last_t"] = stamp(js[-1]) if js else ""
        out[p + "_after_lost"] = I.yn(any(sg * (c[j] - line(j)) < -I.EPS for j in range(js[0] + 1, back + 1))) if js else ""
        out[p + "_doji"] = I.yn(all(info[j][1] < DOJI * info[j][2] for j in js)) if js else ""
    return out


def columns(d, r, t, scene_tf):
    """-> (新しい列, 4回目の帯で数え直した列(同じかの確かめ用), 絵に使う物)。t までの足だけで決まる。"""
    x, e = N.moment(d, r, t)
    back = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns"), "left"))
    old = cols(d, x, e, back, "k24_reject3", *pushes(d, x, e, back))
    y = dict(x, band=.25 * N.atr_tf(d, scene_tf, d.end["M5"][back]))
    touch, hits, info = pushes(d, y, e, back)
    new = cols(d, y, e, back, "k24_reject3b", touch, hits, info)
    new.update(k24_reject3b_band_pips=round(100 * y["band"], 2), k24_reject3b_touch_t="" if touch is None else str(d.end["M5"][touch])[:16])
    old_band = round(100 * I.line_band(x), 2)
    return new, old, dict(x=x, e=e, back=back, touch=touch, hits=hits, w_new=y["band"], w_old=I.line_band(x), old_band=old_band)


def run(folder, k, n, budget):
    p = Path(folder) / f"bb5_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, ev = N.load(); _, c = S.load(folder); d = read.prep(c); start = time.time(); todo = R.iloc[k::n]
    for r in todo.itertuples():
        if r.id in K: continue
        if time.time() - start > budget: break
        new, old, g = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)
        K[r.id] = (new, old, g["old_band"])
    p.write_bytes(pickle.dumps(K)); print(f"part{k} {len(K)}/{len(todo)} {time.time() - start:.0f}秒", flush=True)


def report(folder, n):
    K = {}
    for k in range(n): K.update(pickle.loads((Path(folder) / f"bb5_{k}of{n}.pkl").read_bytes()))
    R, _ = N.load(); assert len(K) == len(R), (len(K), len(R))
    four = pd.read_csv(TAB / "step_bb4_rows.csv.gz", dtype=str, keep_default_na=False)
    bad = sum(str(K[i][1][c]) != v for c in K[next(iter(K))][1] for i, v in zip(four.id, four[c]))
    print("4回目の帯で数え直して4回目の表と違う値", bad)
    O = four.merge(pd.DataFrame([dict(id=i, k24_reject3_band_pips=K[i][2], **K[i][0]) for i in R.id]), on="id", validate="one_to_one"); assert len(O) == len(R)
    O.to_csv(TAB / "step_bb5_rows.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    C = []
    for m in ("05", "10"):
        t = pd.crosstab(O[f"k24_reject3_wick{m}"], O[f"k24_reject3b_wick{m}"])
        print(f"wick{m} 行=前の帯 列=場面の足の帯"); print(t.to_string())
        for a in t.index:
            for b in t.columns: C.append(dict(column="wick" + m, before=a, after=b, rows=int(t.loc[a, b])))
    pd.DataFrame(C).to_csv(TAB / "step_bb5_counts.csv", index=False)
    same = O.scene_tf == O.atr_text_tf if "atr_text_tf" in O else None
    two = pd.read_csv(TAB / "step_bb2_rows.csv.gz", dtype=str, keep_default_na=False, usecols=["id", "atr_text_tf"])
    Q = O.merge(two, on="id", suffixes=("", "_2")); tf = Q.scene_tf + "/" + Q[[c for c in Q.columns if c.startswith("atr_text_tf")][-1]]
    ch = (Q.k24_reject3_wick05 != Q.k24_reject3b_wick05) | (Q.k24_reject3_wick10 != Q.k24_reject3b_wick10)
    print("場面の足/線の足", tf.value_counts().to_dict()); print("○×が変わった行", int(ch.sum()), "足の組ごと", tf[ch].value_counts().to_dict())
    d_ = Q.k24_reject3b_band_pips.astype(float) - Q.k24_reject3_band_pips.astype(float)
    print("帯の幅 前の真ん中", Q.k24_reject3_band_pips.astype(float).median(), "後の真ん中", Q.k24_reject3b_band_pips.astype(float).median(), "広がった行", int((d_ > 0).sum()), "狭まった行", int((d_ < 0).sum()), "同じ", int((d_ == 0).sum()))
    v = Q[Q.id == "X5339"].iloc[0]
    print("X5339", v.scene_tf, v.k24_reject3_band_pips, "->", v.k24_reject3b_band_pips, v.k24_touch_t, "->", v.k24_reject3b_touch_t, v.k24_reject3_wick05, "->", v.k24_reject3b_wick05, v.k24_reject3b_wick05_first_t)


def cut(folder, k, n, budget):
    full = pd.read_csv(TAB / "step_bb5_rows.csv.gz", dtype=str, keep_default_na=False)
    R, ev = N.load(); m1, _ = S.load(folder); start = time.time(); bad = 0; done = 0
    for rid in full.sample(30, random_state=SEED_CUT).id.tolist()[k::n]:
        if time.time() - start > budget: break
        r = next(R[R.id == rid].itertuples()); f = full[full.id == rid].iloc[0]; T = pd.Timestamp(r.time_utc)
        d = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        new, _, _ = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)
        diff = [c for c, v in new.items() if str(v) != f[c]]; bad += bool(diff); done += 1
        print("cut", rid, diff or "同じ", flush=True)
    print(f"part{k} {done}行 違う行 {bad}")


if __name__ == "__main__":
    folder, mode = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
    elif mode == "report": report(folder, int(sys.argv[3]))
    else: cut(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
