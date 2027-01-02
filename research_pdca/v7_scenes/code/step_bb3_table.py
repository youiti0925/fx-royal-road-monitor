"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 3回目(D59): 押し返しを「触れた足〜返した足」で見る列、深さの直し、線から離れた度合い。
元の K24・K43 と2回目の列は変えない(2回目の表はそのまま)。行は消さない。止める条件は足さない。勝ち負けは計算していない。数字と決め方で資料に無い物は AI の仮。
python -B step_bb3_table.py DIR run k n [秒] / report n / cut k n [秒]"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("v7bb3two", HERE / "code/step_bb2_table.py")
T_, S, read, I, np, pd, TAB = N.T_, N.S, N.read, N.I, N.np, N.pd, N.TAB
MULT = (("00", 0.0), ("05", 0.5), ("10", 1.0))   # ひげ ÷ 実体の最低(00 はひげが少しでもあればよい)。AI の仮。選ばない
DOJI, BIG = 0.1, 0.5                              # 同時線=実体が5分足ATRの0.1倍未満 / 大きい実体=0.5倍以上。AI の仮
SEED_CUT = 20270103


def columns(d, r, t, scene_tf):
    """1行の3回目の列。t(返した足)までの足だけで決まる。-> (列, 絵に使う位置)"""
    two, more = N.columns(d, r, t, scene_tf)
    x, e, g = more["x"], more["e"], more["geo"]; sg = x["sg"]
    i, n5, line = I._after_break(x, e); w = I.line_band(x); o, h, l, c = d.arr["M5"]
    touch, back = g["touch"], g["back"]; end = d.end["M5"]
    stamp = lambda j: str(end[j])[:16]
    span = [] if touch is None else list(range(touch, back + 1))
    info = {}
    for j in span:
        near = l[j] if sg > 0 else h[j]
        wick = float(sg * ((min(o[j], c[j]) if sg > 0 else max(o[j], c[j])) - near)); body = float(sg * (c[j] - o[j]))
        atr = N.atr_tf(d, "M5", end[j])
        out_ = sg * (c[j] - line(j)) > w + I.EPS and body > I.EPS           # 終値が帯の外(入る側)で入る色
        reach = sg * (near - line(j)) <= w + I.EPS
        info[j] = dict(wick=wick, body=body, atr=atr, out=out_, reach=reach)
    hits = {}
    for key, m in MULT:
        hits[key] = [j for j, v in info.items() if v["out"] and v["reach"] and v["wick"] > I.EPS and v["wick"] >= m * v["body"] - I.EPS]
    hits["body"] = [j for j, v in info.items() if v["out"] and v["body"] >= BIG * v["atr"] - I.EPS]
    out = {}
    for key, js in hits.items():
        name = "k24_reject2_" + ("body" if key == "body" else "wick" + key)
        out[name] = I.WAIT if touch is None else I.yn(bool(js))
        out[name + "_first_t"] = stamp(js[0]) if js else ""
        out[name + "_last_t"] = stamp(js[-1]) if js else ""
        # 最初の押し返しの足より後(返した足まで)に、終値が線の元の側へ戻ったか
        out[name + "_after_lost"] = I.yn(any(sg * (c[j] - line(j)) < -I.EPS for j in range(js[0] + 1, back + 1))) if js else ""
        out[name + "_doji"] = I.yn(info[js[-1]]["body"] < DOJI * info[js[-1]]["atr"]) if js else ""
    for kind in ("movepre", "pierce"):                                       # 深さ: movepre が主な案、pierce を並べる。move は使わない
        out[f"k43_{kind}_pips"] = two[f"k43_{kind}_pips"]
        for den in ("scene", "m5"):
            for c_ in (f"k43_depth_atr_{kind}_{den}", f"k43_depth_ok_{kind}_{den}"): out[c_] = two[c_]
    m5 = N.atr_tf(d, "M5", end[back])
    t0 = int(np.searchsorted(end, np.datetime64(e["touch_t"], "ns"), "left"))   # K43 の戻り(線の読みの触れた足。全行にある。movepre と同じ)
    before = list(range(i, t0))                                              # 抜けた足から、線に触れた足の前まで
    dist = [float(sg * (c[j] - line(j))) for j in before]
    out.update(k43_left_bars=sum(v > w + I.EPS for v in dist), k43_left_atr=round(max(dist + [0.0]) / m5, 2))
    return out, dict(two=two, more=more, hits=hits, touch=touch, back=back, before=before, t0=t0)


def run(folder, k, n, budget):
    p = Path(folder) / f"bb3_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, ev = N.load(); _, c = S.load(folder); d = read.prep(c); start = time.time(); todo = R.iloc[k::n]
    for r in todo.itertuples():
        if r.id in K: continue
        if time.time() - start > budget: break
        K[r.id] = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)[0]
    p.write_bytes(pickle.dumps(K)); print(f"part{k} {len(K)}/{len(todo)} {time.time() - start:.0f}秒", flush=True)


def report(folder, n):
    K = {}
    for k in range(n): K.update(pickle.loads((Path(folder) / f"bb3_{k}of{n}.pkl").read_bytes()))
    R, _ = N.load(); assert len(K) == len(R), (len(K), len(R))
    two = pd.read_csv(TAB / "step_bb2_rows.csv.gz", dtype=str, keep_default_na=False)
    base = two[["id", "src", "time_utc", "side", "line_key", "scene_tf", "K24", "K43", "k24_reject", "k24_sign", "k24_touch_t", "k43_returns", "k43_returns_ok"]]
    O = base.merge(pd.DataFrame([dict(id=i, **K[i]) for i in R.id]), on="id", validate="one_to_one"); assert len(O) == len(R)
    O.to_csv(TAB / "step_bb3_rows.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    C = []
    flags = [c for c in O.columns if c.startswith("k24_reject2") and not c.endswith("_t")] + [c for c in O.columns if c.startswith("k43_depth_ok")]
    for col in flags:
        for a, v in O[col].value_counts().items(): C.append(dict(column=col, answer=a or "(押し返し無し)", rows=int(v)))
    C = pd.DataFrame(C); C.to_csv(TAB / "step_bb3_counts.csv", index=False); print(C.to_string(index=False))
    back = O.time_utc.str.replace(" ", "T").str[:16]
    for key in ("wick00", "wick05", "wick10", "body"):
        col = "k24_reject2_" + key
        only = (O[col] == "○") & (O[col + "_first_t"].str.replace(" ", "T") == back)
        print(col, "返した足だけで○", int(only.sum())); print(pd.crosstab(O.k24_reject, O[col]).to_string())
    for col in ("k43_left_bars", "k43_left_atr"):
        v = pd.to_numeric(O[col], errors="coerce").dropna(); print(col, len(v), "四分", v.quantile(.25), "真ん中", v.median(), v.quantile(.75), "最小", v.min(), "最大", v.max(), "0の行", int((v == 0).sum()))
    ids = "X0109 R0118 X1150 R1618 R0742 R2404 X1618 R0032 R1235 X1065 R2595 R2520".split()
    print(O[O.id.isin(ids)].set_index("id").loc[ids, ["k24_reject", "k24_reject2_wick00", "k24_reject2_wick05", "k24_reject2_wick10", "k24_reject2_body", "k24_reject2_wick00_after_lost", "k43_left_bars", "k43_left_atr"]].to_string())


def cut(folder, k, n, budget):
    full = pd.read_csv(TAB / "step_bb3_rows.csv.gz", dtype=str, keep_default_na=False)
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
