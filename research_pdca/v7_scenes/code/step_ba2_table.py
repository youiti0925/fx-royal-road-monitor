"""実験。観測専用 / READY通知不可 / 売買未使用。手順BAの2回目(D23・D27): 1回目の列は変えず、新しい列を別の表 step_ba2_*.csv.gz に出す(id で結ぶ)。
勝ち負け・合計・勝率は計算しない。使うのは T までに閉じた足だけ。決め方は ../notes/step_ba.md の「2回目」。
python -B step_ba2_table.py part 名前 i n / merge / cut i n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("v7stepba2a", HERE / "code/step_ba_table.py")
V, M, read, np, pd, TAB, END, gate = A.V, A.M, A.read, A.np, A.pd, A.TAB, A.END, A.gate
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ba2")
PIP, EPS, NOPUT, UNK = .01, 1e-9, A.NOPUT, "分からない"
PAIRS = [(s, t) for s in ("s2", "s4", "s5") for t in ("t5", "t6")]


def unbroken(d, T, sg, tf, look):
    """左右2本の山谷(確定した物)で、終値で1pipより先へ出られていない物の値段。"""
    n = d.n_at(tf, T); P = V.V6H.local(d, tf, sg > 0); P = P[(P >= max(n - look, V.start_of(d, "H1", n) if tf == "H1" else 0)) & (P <= n - 3)]
    if not len(P): return []
    px = d.arr[tf][1 if sg > 0 else 2][P]
    return [float(p) for p in px[~V.broken_mask(d, tf, T, P, px, sg)]]


def daily_atr(d, T):
    n = d.n_at("D", T); o, h, l, c = (v[max(0, n - 300):n] for v in d.arr["D"])
    return float(np.asarray(read.upper.gen.atr(pd.DataFrame(dict(o=o, h=h, l=l, c=c))))[-1])


def more(m1, c, d, x, G, b=None, detail=False):
    """b = 1回目の行(無ければ作る)。-> 新しい列"""
    if b is None: b = A.one(m1, c, d, x, G)
    T = np.datetime64(x.time_utc, "ns"); sg = 1 if x.side == "買い" else -1; E = float(b["entry"])
    r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
    kind = {"1": "斜め・型の線", "2": "首", "3": "首", "4": "水平"}[r.type]
    num = lambda v: None if v is None or (isinstance(v, str) and v == "") or pd.isna(v) else float(v)
    o = dict(id=x.id, line_class=kind)
    line = float(b["line_now"]); s2 = num(b["s2_px"]); right = num(b["k53_right_px"])
    # ---- s5 ----
    if r.type == "1": s5, src = num(b["s3_px"]), "線の外へ5分足ATRの0.5倍(s3)"
    elif r.type in "23": s5, src = round(right - sg * PIP, 3), "右の肩(底)の1pip外"
    else:
        out = round(line - sg * PIP, 3); raw = round(float(b["s2_px"]) if s2 is not None else out, 3)
        s5 = raw if sg * (out - raw) >= 0 else out; src = "戻りの端の外" if s5 == raw else "線の1pip外"
    ok5 = s5 is not None and sg * (E - s5) > EPS
    o.update(s5_px="" if s5 is None else s5, s5_pips="" if s5 is None else round(100 * sg * (E - s5), 1), s5_ok="置ける" if ok5 else NOPUT, s5_src=src)
    if not ok5: o["K53_s5"] = NOPUT
    else:
        out_line = sg * (line - s5); a5 = float(b["atr_m5_pips"]) / 100
        k = out_line >= .5 * a5 - 6e-4 if r.type == "1" else (sg * (right - s5) > EPS if r.type in "23" else out_line > EPS)
        o["K53_s5"] = "○" if k else "×"
    # ---- deep ----
    st = dict(s2=s2 if b["s2_ok"] == "置ける" else None, s5=s5 if ok5 else None)
    n5 = d.n_at("M5", T); _, h, l, _c = d.arr["M5"]; ext = l if sg > 0 else h
    brk = np.datetime64(r.time_utc, "ns"); touch = np.datetime64(r.after_touch_t, "ns")
    i = int(np.searchsorted(d.end["M5"], brk, "left"))
    known = r.time_utc != "" and brk <= touch and i < n5 and d.end["M5"][i] == brk
    if known:
        pick = lambda a: float(ext[a:n5].min() if sg > 0 else ext[a:n5].max())
        deep, deep_next = pick(i), pick(min(i + 1, n5 - 1))
    else: deep = deep_next = None
    o.update(break_t=r.time_utc, deep_px="" if deep is None else round(deep, 3), deep_next_px="" if deep is None else round(deep_next, 3))
    for k_, v in st.items():
        for tag, dp in (("deep", deep), ("deepnext", deep_next)):
            if dp is None or v is None: o[f"{k_}_inside_{tag}"] = UNK if dp is None else NOPUT; o[f"{k_}_{tag}_diff_pips"] = ""
            else:
                diff = round(100 * sg * (v - dp), 1)             # 正 = 損切りが一番深い端より内側
                o[f"{k_}_inside_{tag}"] = "○" if diff > 0 else "×"; o[f"{k_}_{tag}_diff_pips"] = diff
    # ---- t5・t6・near15 ----
    ahead = lambda L: [(p, s) for p, s in L if sg * (p - E) > 5e-4]
    near = lambda L: min(L, key=lambda q: (sg * q[0], q[1])) if L else None
    alive = A.levels(d, T, sg); small = [(p, "1時間足の小さい山谷") for p in unbroken(d, T, sg, "H1", 500)]
    yen = float(b["yen_px"])
    P5 = ahead(alive + small + [(yen, "1円のキリ番")])
    crossed = {v: A.crossings(d, T, v) for v in (yen + sg * k for k in range(4))}
    P6 = ahead(alive + small + [(v, "1円のキリ番") for v, n_ in crossed.items() if n_ == 0])
    q15 = near(ahead([(p, "15分足の小さい山谷") for p in unbroken(d, T, sg, "M15", 960)]))
    tp = {}
    for k_, q in (("t5", near(P5)), ("t6", near(P6))):
        tp[k_] = None if q is None else round(q[0], 3)
        o.update({f"{k_}_px": "" if q is None else tp[k_], f"{k_}_src": "先に線が無い" if q is None else q[1], f"{k_}_pips": "" if q is None else round(100 * sg * (tp[k_] - E), 1)})
    o.update(near15_px="" if q15 is None else round(q15[0], 3), near15_pips="" if q15 is None else round(100 * sg * (q15[0] - E), 1))
    # ---- K10 ----
    walls = ahead([(m["px"], m["name"]) for m in M.ST.dw_swings(d, T)] + [(yen, "1円のキリ番")]); w = near(walls)
    atr = lambda tf: float(d.X["atr"][tf][d.n_at(tf, T) - 1 - d.off.get(tf, 0)])
    A_ = dict(tf=atr(x.tf), h1=atr("H1"), h4=atr("H4"), d=daily_atr(d, T))
    dist = sg * (w[0] - E)
    o.update(K10s_wall_px=round(w[0], 3), K10s_wall_src=w[1], K10s_wall_pips=round(100 * dist, 1))
    for k_, a in A_.items():
        o[f"K10s_atr_{k_}_pips"] = round(100 * a, 2); o[f"K10s_{k_}"] = "×" if dist <= 3 * a + EPS else "○"
    # ---- K56 ----
    stops = dict(s2=st["s2"], s4=num(b["s4_px"]) if b["s4_ok"] == "置ける" else None, s5=st["s5"])
    for s_, t_ in PAIRS:
        if stops[s_] is None: v, rr = NOPUT, ""
        elif tp[t_] is None: v, rr = "利確なし", ""
        else:
            okk, _r, _g, q = gate.check(sg, E, stops[s_], tp[t_]); v, rr = "○" if okk else "×", round(q, 2)
        o[f"K56_{s_}_{t_}"] = v; o[f"rr_{s_}_{t_}"] = rr
    # ---- K54(値段の元) ----
    o.update(K54src_s1="5分足の山谷", K54src_s2="戻りの足の端", K54src_s3="線+5分足ATRの0.5倍" + ("(水平の線に当てると ATR だけの損切りに近い)" if r.type == "4" else ""),
             K54src_s4="s2かs3の遠い方", K54src_s5={"1": "線+5分足ATRの0.5倍", "2": "右の肩の山谷", "3": "右の肩の山谷", "4": "戻りの足の端か線"}[r.type])
    if detail: o["_"] = dict(r=r, sg=sg, T=T, walls=walls, deep=deep, brk=brk)
    return o


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    first = lambda name: pd.read_csv(TAB / f"step_ba_{name}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m1, c, d = A.load(); X, G = A.source(name); B1 = first(name).to_dict("index")
        rows = [more(m1, c, d, x, G, B1[x.id]) for x in list(X.itertuples(index=False))[i::n]]
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    elif sys.argv[1] == "cut":
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = A.load(); bad = []; done = 0; pick = []
        full = {name: pd.read_csv(TAB / f"step_ba2_{name}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id").to_dict("index") for name in A.NAMES}
        for name in A.NAMES:
            X, G = A.source(name); q = X.iloc[np.sort(np.random.RandomState(2404).choice(len(X), 16, replace=False))]
            pick += [(x, G, name) for x in q.itertuples(index=False)]
        for x, G, name in pick[i::n]:
            T = pd.Timestamp(x.time_utc); m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T)
            got = more(m2, c2, read.prep(c2), x, G); done += 1
            buf = pd.DataFrame([got]).to_csv(index=False)
            import io
            got = pd.read_csv(io.StringIO(buf), dtype=str, keep_default_na=False).iloc[0].to_dict()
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
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BAの2回目(記録だけ。勝ち負けは計算していない)。step_ba_*.csv.gz と id で結ぶ。決め方は ../notes/step_ba.md\n"
            (TAB / f"step_ba2_{name}.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
            add = lambda col, v, n_: counts.append(dict(source=name, column=col, value=v, rows=n_))
            add("rows", "全部", len(R))
            cols = ["line_class", "s5_ok", "s5_src", "K53_s5", "t5_src", "t6_src", "K10s_tf", "K10s_h1", "K10s_h4", "K10s_d"] + [f"{s}_inside_{t}" for s in ("s2", "s5") for t in ("deep", "deepnext")] + [f"K56_{s}_{t}" for s, t in PAIRS]
            for col in cols:
                for a, b_ in R[col].astype(str).value_counts().items(): add(col, a, int(b_))
            for col in ["s5_pips", "t5_pips", "t6_pips", "near15_pips", "K10s_wall_pips", "s2_deep_diff_pips", "s5_deep_diff_pips"]:
                v = pd.to_numeric(R[col], errors="coerce").dropna()
                if col.endswith("diff_pips"): v = v[v > 0]; add(col, "内側の行の中央値", round(float(v.median()), 2)); continue
                add(col, "中央値", round(float(v.median()), 2))
            for s in ("s2", "s5"):
                for t in ("deep", "deepnext"):
                    for k_, g_ in R.groupby("line_class"): add(f"{s}_inside_{t}|{k_}", "○", int((g_[f"{s}_inside_{t}"] == "○").sum()))
        pd.DataFrame(counts).to_csv(TAB / "step_ba2_counts.csv", index=False)
