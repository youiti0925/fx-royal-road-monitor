"""実験。観測専用 / READY通知不可 / 売買未使用。手順BAの4回目: 1〜3回目の列は変えず、損切り s7・利確 t9 と倍率を別の表 step_ba4_*.csv.gz に出す(id で結ぶ)。
勝ち負け・合計・勝率は計算しない。使うのは T までに閉じた足だけ。決め方は ../notes/step_ba.md の「4回目」。
python -B step_ba4_table.py part 名前 i n / merge / cut i n"""
import gzip
import importlib.util
import io
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("v7stepba4c", HERE / "code/step_ba3_table.py")
A, read, np, pd, TAB = C.A, C.read, C.np, C.pd, C.TAB
picture_gate = A.gate                                   # scripts/picture_gate.py(倍率 2 以上の判定)
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ba4")
PIP, EPS, GAP = .01, 1e-9, 2                            # GAP: 一続きの中で入る側へ出てよい本数(AI の仮)
STOPS, TPS = ("s5", "s6", "s6b", "s7"), ("t7", "t9")


def stretch(d, T, sg, fn, ib):
    """抜けた足(ib)より前で、5分足の終値が線の入る側と反対に続けて居た一番新しい一続き。-> (始め, 終わり, 一番深い端) か None。"""
    cl = d.arr["M5"][3]
    below = lambda j: sg * (float(cl[j]) - fn(j)) < -EPS
    j = min(ib, d.n_at("M5", T)) - 1
    while j >= 0 and not below(j): j -= 1
    if j < 0: return None
    end = start = j; out = 0; j -= 1
    while j >= 0:
        if below(j): start, out = j, 0
        else:
            out += 1
            if out > GAP: break
        j -= 1
    x = d.arr["M5"][2 if sg > 0 else 1][start:end + 1]
    return start, end, float(x.min() if sg > 0 else x.max())


def more(m1, c, d, x, G, b=None, b2=None, b3=None, detail=False):
    if b is None: b = A.one(m1, c, d, x, G)
    if b2 is None: b2 = C.B.more(m1, c, d, x, G, b)
    if b3 is None: b3 = C.more(m1, c, d, x, G, b, b2)
    T = np.datetime64(x.time_utc, "ns"); sg = 1 if x.side == "買い" else -1; E = float(b["entry"]); a5 = float(b["atr_m5_pips"])
    r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
    num = lambda v: None if v is None or (isinstance(v, str) and v == "") or pd.isna(v) else float(v)
    o = dict(id=x.id)
    # ---- s7 ----
    fn = C.line_fn(d, T, r, sg); ib = int(np.searchsorted(d.end["M5"], np.datetime64(r.time_utc, "ns"), "left"))
    q = stretch(d, T, sg, fn, ib); px = None if q is None else round(q[2] - sg * PIP, 3)
    ok = px is not None and sg * (E - px) > EPS
    pips = None if px is None else round(100 * sg * (E - px), 1)
    o.update(s7_px="" if px is None else px, s7_pips="" if px is None else pips, s7_atr="" if px is None else round(pips / a5, 2), s7_ok="置ける" if ok else A.NOPUT,
             s7_bars="" if q is None else q[1] - q[0] + 1, s7_start_t="" if q is None else str(d.end["M5"][q[0]])[:16], s7_end_t="" if q is None else str(d.end["M5"][q[1]])[:16],
             s7_gap_to_break="" if q is None else ib - 1 - q[1], s7_extreme="" if q is None else round(q[2], 3))
    # ---- t9 ----
    alive = C.pivots_alive(d, T, sg); yen = float(b["yen_px"]); yens = [yen + sg * k for k in range(4)]
    crossed = {v: A.crossings(d, T, v) for v in yens}
    L = [(p, s) for p, s, gone in alive if not gone] + [(v, "1円のキリ番") for v in yens if crossed[v] < 2]
    L = sorted([(p, s) for p, s in L if sg * (p - E) > 5e-4], key=lambda q_: (sg * q_[0], q_[1]))
    t9 = None if not L else round(L[0][0], 3)
    skip = [v for v in yens if crossed[v] >= 2 and sg * (v - E) > 5e-4 and (t9 is None or sg * (v - t9) < 0)]
    o.update(t9_px="" if t9 is None else t9, t9_src="先に線が無い" if t9 is None else L[0][1], t9_pips="" if t9 is None else round(100 * sg * (t9 - E), 1),
             t9_skip=";".join(f"{v:.3f}({crossed[v]}回)" for v in skip))
    # ---- K56 ----
    stops = dict(s5=num(b2["s5_px"]) if b2["s5_ok"] == "置ける" else None, s6=num(b3["s6_px"]) if b3["s6_ok"] == "置ける" else None,
                 s6b=num(b3["s6b_px"]) if b3["s6b_ok"] == "置ける" else None, s7=px if ok else None)
    tp = dict(t7=num(b3["t7_px"]), t9=t9)
    for s_ in STOPS:
        for t_ in TPS:
            if stops[s_] is None: v, rr = A.NOPUT, ""
            elif tp[t_] is None: v, rr = "利確なし", ""
            else:
                okk, _r, _g, q_ = picture_gate.check(sg, E, stops[s_], tp[t_]); v, rr = "○" if okk else "×", round(q_, 2)
            o[f"K56_{s_}_{t_}"] = v; o[f"rr_{s_}_{t_}"] = rr
    if detail: o["_"] = dict(q=q, stops=stops, tp=tp, b=b, b2=b2, b3=b3, skip=skip)
    return o


_tables = C._tables

if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m1, c, d = A.load(); X, G = A.source(name)
        B1, B2, B3 = (_tables(p, name) for p in ("step_ba", "step_ba2", "step_ba3"))
        rows = [more(m1, c, d, x, G, B1[x.id], B2[x.id], B3[x.id]) for x in list(X.itertuples(index=False))[i::n]]
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    elif sys.argv[1] == "cut":
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = A.load(); bad = []; done = 0; pick = []
        full = {name: _tables("step_ba4", name) for name in A.NAMES}
        for name in A.NAMES:
            X, G = A.source(name); q = X.iloc[np.sort(np.random.RandomState(2408).choice(len(X), 15, replace=False))]
            pick += [(x, G, name) for x in q.itertuples(index=False)]
        for x, G, name in pick[i::n]:
            T = pd.Timestamp(x.time_utc); m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T)
            got = more(m2, c2, read.prep(c2), x, G); done += 1
            got = pd.read_csv(io.StringIO(pd.DataFrame([got]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0].to_dict()
            ref = full[name][x.id]

            def same(a, b_):
                if a == b_: return True
                try: return abs(float(a) - float(b_)) < 1e-9
                except ValueError: return False
            diff = [k for k in ref if not same(ref[k], got[k])]
            if diff: bad.append((x.id, [(k, ref[k], got[k]) for k in diff[:4]]))
        print("後の足を消して作り直し", done, "違う行", len(bad), bad[:4])
    else:
        counts = []
        for name in A.NAMES:
            X, _G = A.source(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            R = pd.DataFrame(rows).set_index("id").loc[list(X.id)].reset_index(); assert len(R) == len(X) and R.id.is_unique
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BAの4回目(記録だけ。勝ち負けは計算していない)。step_ba_*〜step_ba3_*.csv.gz と id で結ぶ。決め方は ../notes/step_ba.md\n"
            (TAB / f"step_ba4_{name}.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
            add = lambda col, v, n_: counts.append(dict(source=name, column=col, value=v, rows=n_))
            add("rows", "全部", len(R))
            for col in ["s7_ok", "t9_src"] + [f"K56_{s}_{t}" for s in STOPS for t in TPS]:
                for a, b_ in R[col].astype(str).value_counts().items(): add(col, a, int(b_))
            B2 = pd.read_csv(TAB / f"step_ba2_{name}.csv.gz", comment="#").set_index("id").loc[list(R.id)]
            B3 = pd.read_csv(TAB / f"step_ba3_{name}.csv.gz", comment="#").set_index("id").loc[list(R.id)]
            t7 = pd.to_numeric(B3.t7_px, errors="coerce").values; t9 = pd.to_numeric(R.t9_px, errors="coerce").values
            add("t9がt7と違う", "○", int((np.abs(t9 - t7) > 6e-4).sum())); add("t9_skipあり", "○", int((R.t9_skip != "").sum()))
            for col, v in [("s5_pips", B2.s5_pips), ("s6_pips", B3.s6_pips), ("s6b_pips", B3.s6b_pips), ("s7_pips", R.s7_pips), ("s7_atr", R.s7_atr), ("s7_bars", R.s7_bars), ("s7_gap_to_break", R.s7_gap_to_break), ("t7_pips", B3.t7_pips), ("t9_pips", R.t9_pips)]:
                v = pd.to_numeric(v, errors="coerce")
                if col in ("s5_pips", "s6_pips", "s6b_pips", "s7_pips", "s7_atr"): v = v[v > 0]
                v = v.dropna(); add(col, "中央値", round(float(v.median()), 2)); add(col, "9割の所", round(float(v.quantile(.9)), 2))
        pd.DataFrame(counts).to_csv(TAB / "step_ba4_counts.csv", index=False)
