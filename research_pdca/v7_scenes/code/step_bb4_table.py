"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 4回目(D59): 足の色を問わないひげの列、ひげ÷ATR、返した足より前の大きい実体。
前の列は変えない。行は消さない。止める条件は足さない。勝ち負けは計算していない。数字と決め方で資料に無い物は AI の仮。
python -B step_bb4_table.py DIR run k n [秒] / report n / cut k n [秒]"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bb4three", HERE / "code/step_bb3_table.py")
B3 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B3)
N, T_, S, read, I, np, pd, TAB = B3.N, B3.T_, B3.S, B3.read, B3.I, B3.np, B3.pd, B3.TAB
MULT = (("05", 0.5), ("10", 1.0))
SEED_CUT = 20270104


def columns(d, r, t, scene_tf):
    """1行の4回目の列。t(返した足)までの足だけで決まる。-> (列, 絵に使う位置)。3回目の列は絵のために g["three"] に入れる。"""
    three, g = B3.columns(d, r, t, scene_tf)
    x, e = g["more"]["x"], g["more"]["e"]; sg = x["sg"]
    i, n5, line = I._after_break(x, e); w = I.line_band(x); o, h, l, c = d.arr["M5"]
    touch, back = g["touch"], g["back"]; end = d.end["M5"]
    stamp = lambda j: str(end[j])[:16]
    info = {}
    for j in ([] if touch is None else range(touch, back + 1)):
        near = l[j] if sg > 0 else h[j]
        wick = float(sg * ((min(o[j], c[j]) if sg > 0 else max(o[j], c[j])) - near)); body = float(abs(c[j] - o[j]))
        if sg * (near - line(j)) <= w + I.EPS and sg * (c[j] - line(j)) > w + I.EPS and wick > I.EPS:   # 帯に届き・終値が帯の外(入る側)・線の側にひげ。色は問わない
            info[j] = dict(wick=wick, body=body, atr=N.atr_tf(d, "M5", end[j]))
    out = {}; hits = {"body": g["hits"]["body"], "col": g["hits"]["05"]}
    for key, m in MULT:
        js = hits[key] = [j for j, v in info.items() if v["wick"] >= m * v["body"] - I.EPS]
        name = "k24_reject3_wick" + key
        out[name] = I.WAIT if touch is None else I.yn(bool(js))
        out[name + "_first_t"] = stamp(js[0]) if js else ""
        out[name + "_last_t"] = stamp(js[-1]) if js else ""
        out[name + "_after_lost"] = I.yn(any(sg * (c[j] - line(j)) < -I.EPS for j in range(js[0] + 1, back + 1))) if js else ""
        out[name + "_doji"] = I.yn(all(info[j]["body"] < B3.DOJI * info[j]["atr"] for j in js)) if js else ""     # ○ の足が全部 同時線
    ratio = lambda js: round(max(info[j]["wick"] / info[j]["atr"] for j in js), 2) if js else ""
    out["k24_reject3_wickatr"] = ratio(hits["05"])          # 0.5倍の ○ の足のうち一番長いひげ
    out["k24_reject3_wickatr_all"] = ratio(list(info))      # 実体との比を問わない(× の行にも数字が出る)
    body = g["hits"]["body"]
    out["k24_body_before"] = I.WAIT if touch is None else I.yn(any(j < back for j in body)) if body else ""
    return out, dict(g, three=three, hits=hits)


def run(folder, k, n, budget):
    p = Path(folder) / f"bb4_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, ev = N.load(); _, c = S.load(folder); d = read.prep(c); start = time.time(); todo = R.iloc[k::n]
    for r in todo.itertuples():
        if r.id in K: continue
        if time.time() - start > budget: break
        K[r.id] = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)[0]
    p.write_bytes(pickle.dumps(K)); print(f"part{k} {len(K)}/{len(todo)} {time.time() - start:.0f}秒", flush=True)


def report(folder, n):
    K = {}
    for k in range(n): K.update(pickle.loads((Path(folder) / f"bb4_{k}of{n}.pkl").read_bytes()))
    R, _ = N.load(); assert len(K) == len(R), (len(K), len(R))
    three = pd.read_csv(TAB / "step_bb3_rows.csv.gz", dtype=str, keep_default_na=False)
    O = three.merge(pd.DataFrame([dict(id=i, **K[i]) for i in R.id]), on="id", validate="one_to_one"); assert len(O) == len(R)   # 3回目の列は全部残す
    O.to_csv(TAB / "step_bb4_rows.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    C = []
    for col in [c for c in O.columns if (c.startswith("k24_reject3") and not c.endswith("_t") and "wickatr" not in c) or c == "k24_body_before"]:
        for a, v in O[col].value_counts().items(): C.append(dict(column=col, answer=a or "(該当なし)", rows=int(v)))
    C = pd.DataFrame(C); C.to_csv(TAB / "step_bb4_counts.csv", index=False); print(C.to_string(index=False))
    for m in ("05", "10"):
        print(f"色あり wick{m}(行) × 色を問わない(列)"); print(pd.crosstab(O[f"k24_reject2_wick{m}"], O[f"k24_reject3_wick{m}"]).to_string())
    for col in ("k24_reject3_wickatr", "k24_reject3_wickatr_all"):
        v = pd.to_numeric(O[col], errors="coerce").dropna(); print(col, len(v), "四分", round(v.quantile(.25), 2), "真ん中", v.median(), "四分", round(v.quantile(.75), 2), "最大", v.max())
    ids = "X0109 R1235 R2520 R2223 X0941 R1132 X0849 X6636".split()
    print(O[O.id.isin(ids)].set_index("id").loc[ids, ["k24_reject2_wick05", "k24_reject2_body", "k24_reject3_wick05", "k24_reject3_wick10", "k24_reject3_wick05_doji", "k24_reject3_wick05_after_lost", "k24_reject3_wickatr", "k24_reject3_wickatr_all", "k24_body_before"]].T.to_string())


def cut(folder, k, n, budget):
    full = pd.read_csv(TAB / "step_bb4_rows.csv.gz", dtype=str, keep_default_na=False)
    R, ev = N.load(); m1, _ = S.load(folder); start = time.time(); bad = 0; done = 0
    for rid in full.sample(30, random_state=SEED_CUT).id.tolist()[k::n]:
        if time.time() - start > budget: break
        r = next(R[R.id == rid].itertuples()); f = full[full.id == rid].iloc[0]; T = pd.Timestamp(r.time_utc)
        d = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        got, _ = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)
        diff = [c for c, v in got.items() if str(v) != f[c]]; bad += bool(diff); done += 1
        print("cut", rid, diff or "同じ", flush=True)
    print(f"part{k} {done}行 違う行 {bad}")


if __name__ == "__main__":
    folder, mode = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
    elif mode == "report": report(folder, int(sys.argv[3]))
    else: cut(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
