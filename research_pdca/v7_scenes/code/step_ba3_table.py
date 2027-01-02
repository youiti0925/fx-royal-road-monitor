"""実験。観測専用 / READY通知不可 / 売買未使用。手順BAの3回目(D23・D60): 1・2回目の列は変えず、新しい列を別の表 step_ba3_*.csv.gz に出す(id で結ぶ)。
勝ち負け・合計・勝率は計算しない。使うのは T までに閉じた足だけ。決め方は ../notes/step_ba.md の「3回目」。
python -B step_ba3_table.py part 名前 i n / merge / cut i n"""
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


B = _load("v7stepba3b", HERE / "code/step_ba2_table.py")
A, V, M, read, np, pd, TAB, I = B.A, B.V, B.M, B.read, B.np, B.pd, B.TAB, B.A.I
picture_gate = A.gate                                   # scripts/picture_gate.py(倍率 2 以上の判定)
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ba3")
PIP, EPS = .01, 1e-9
STOPS, TPS = ("s2", "s5", "s6", "s6b"), ("t5", "t7", "t8")


def line_fn(d, T, r, sg):
    """場面の線の値段(5分足の番号 j の所)。斜めは線を延ばす。"""
    if r.type == "1":
        e, _w, ltf = M.row_line(d, T, r, sg); _i, _n, fn = I._after_break(dict(R=dict(T=str(T)[:19]), d=d, tf=ltf, sg=sg), e)
        return lambda j: float(fn(j))
    return lambda j: float(r.line_px)


def swing_stop(d, T, sg, fn, wing, before=None):  # K54
    """返した足(5分足の n5-1)より前の、確定した5分足の押し安値(買い)/戻り高値(売り)で、線の損切り側にある一番新しい物。-> (番号, 値段) か None。"""
    n5 = d.n_at("M5", T); x = (d.arr["M5"][2] if sg > 0 else d.arr["M5"][1])[:n5] * sg
    last = n5 - 1 - wing
    if before is not None: last = min(last, before - 1)          # s6b: 抜けた足より前
    if wing == 2:
        P = np.asarray(V.V6H.local(d, "M5", sg < 0), int)
    else:
        P = 1 + np.flatnonzero((x[1:-1] < x[:-2]) & (x[1:-1] <= x[2:]))
    P = np.sort(P[(P >= wing) & (P <= last)])
    for p in P[::-1]:
        px = sg * float(x[p])
        if sg * (fn(int(p)) - px) > EPS: return int(p), px
    return None


def beyond_after(d, T, sg, tf, P, px, m5_start):
    """山谷の足が閉じた後、T までに終値が 1pip 以上先へ出たか(5分足。5分足が無い昔は1時間足)。"""
    n5 = d.n_at("M5", T); c5 = sg * d.arr["M5"][3][:n5]; suf5 = np.r_[np.maximum.accumulate(c5[::-1])[::-1], -np.inf]
    te = d.end[tf][np.asarray(P)]
    got = suf5[np.searchsorted(d.end["M5"][:n5], te, "right")]
    k = int(np.searchsorted(d.end["H1"], m5_start, "right")); c1 = sg * d.arr["H1"][3][:k]; suf1 = np.r_[np.maximum.accumulate(c1[::-1])[::-1], -np.inf]
    old = suf1[np.searchsorted(d.end["H1"][:k], te, "right")]
    return np.maximum(got, old) - sg * np.asarray(px) >= PIP - EPS


def pivots_alive(d, T, sg):
    """t5 の一覧の山谷(越えられていない1・4時間足と日足の左右5本+1時間足の左右2本)に、5分足の終値で越えたかの印を付ける。-> [(値段, 元, 越えた)]"""
    m5_start = d.end["M5"][0]; out = []
    for tf, src in (("H1", "1時間足の山谷"), ("H4", "4時間足の山谷"), ("D", "日足の山谷"), ("H1s", "1時間足の小さい山谷")):
        small = tf == "H1s"; tf = "H1" if small else tf; n = d.n_at(tf, T)
        if small:
            P = V.V6H.local(d, tf, sg > 0); P = P[(P >= max(n - 500, V.start_of(d, "H1", n))) & (P <= n - 3)]
        else:
            P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int); P = P[(P >= V.start_of(d, tf, n)) & (P <= n - 1 - read.WING[tf])]
        if not len(P): continue
        px = d.arr[tf][1 if sg > 0 else 2][P]; keep = ~V.broken_mask(d, tf, T, P, px, sg); P, px = P[keep], px[keep]
        if not len(P): continue
        out += [(float(p), src, bool(b)) for p, b in zip(px, beyond_after(d, T, sg, tf, P, px, m5_start))]
    return out


def more(m1, c, d, x, G, b=None, b2=None, detail=False):
    if b is None: b = A.one(m1, c, d, x, G)
    if b2 is None: b2 = B.more(m1, c, d, x, G, b)
    T = np.datetime64(x.time_utc, "ns"); sg = 1 if x.side == "買い" else -1; E = float(b["entry"]); a5 = float(b["atr_m5_pips"]) / 100
    r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
    num = lambda v: None if v is None or (isinstance(v, str) and v == "") or pd.isna(v) else float(v)
    o = dict(id=x.id)
    # ---- t7・t8 ----
    alive = pivots_alive(d, T, sg); yen = float(b["yen_px"])
    ahead = lambda L: sorted([(p, s) for p, s in L if sg * (p - E) > 5e-4], key=lambda q: (sg * q[0], q[1]))
    base = [(p, s) for p, s, gone in alive if not gone]
    L7 = ahead(base + [(yen, "1円のキリ番")]); L8a = ahead(base + [(yen, "1円のキリ番"), (yen + sg, "1円のキリ番")])
    L8 = [q for q in L8a if sg * (q[0] - E) >= .5 * a5 - 5e-4]
    skip = []
    for p, s in L8a:
        if sg * (p - E) < .5 * a5 - 5e-4 and round(p, 3) not in [k[0] for k in skip]: skip.append((round(p, 3), round(100 * sg * (p - E), 1)))
    tp = dict(t5=num(b2["t5_px"]))
    for k, L in (("t7", L7), ("t8", L8)):
        q = L[0] if L else None; tp[k] = None if q is None else round(q[0], 3)
        o.update({f"{k}_px": "" if q is None else tp[k], f"{k}_src": "先に線が無い" if q is None else q[1], f"{k}_pips": "" if q is None else round(100 * sg * (tp[k] - E), 1)})
    o["t8_skip"] = ";".join(f"{p:.3f}({q:+.1f}pips)" for p, q in skip)
    o["t5_passed_m5"] = "" if tp["t5"] is None else ("○" if any(abs(p - tp["t5"]) < 6e-4 and gone for p, _s, gone in alive) and not any(abs(p - tp["t5"]) < 6e-4 and not gone for p, _s, gone in alive) and abs(tp["t5"] - yen) > 6e-4 else "×")
    # ---- s6・s6a ----
    fn = line_fn(d, T, r, sg); stops = dict(s2=num(b["s2_px"]) if b["s2_ok"] == "置ける" else None, s5=num(b2["s5_px"]) if b2["s5_ok"] == "置ける" else None)
    piv = {}
    brk = np.datetime64(r.time_utc, "ns"); ib = int(np.searchsorted(d.end["M5"], brk, "left"))
    for k, wing, before in (("s6", 2, None), ("s6a", 1, None), ("s6b", 2, ib)):
        q = swing_stop(d, T, sg, fn, wing, before); px = None if q is None else round(q[1] - sg * PIP, 3)
        ok = px is not None and sg * (E - px) > EPS
        stops[k] = px if ok else None; piv[k] = q
        o.update({f"{k}_px": "" if px is None else px, f"{k}_pips": "" if px is None else round(100 * sg * (E - px), 1), f"{k}_ok": "置ける" if ok else A.NOPUT,
                  f"{k}_swing_t": "" if q is None else str(d.end["M5"][q[0]])[:16], f"{k}_swing_px": "" if q is None else round(q[1], 3)})
        if ok and stops["s5"] is not None:
            diff = round(100 * sg * (stops["s5"] - px), 1); o[f"{k}_vs_s5"] = "遠い" if diff > 0 else ("近い" if diff < 0 else "同じ"); o[f"{k}_minus_s5_pips"] = diff
        else: o[f"{k}_vs_s5"] = A.NOPUT; o[f"{k}_minus_s5_pips"] = ""
    # ---- K56 ----
    for s_ in STOPS:
        for t_ in TPS:
            if stops[s_] is None: v, rr = A.NOPUT, ""
            elif tp[t_] is None: v, rr = "利確なし", ""
            else:
                okk, _r, _g, q = picture_gate.check(sg, E, stops[s_], tp[t_]); v, rr = "○" if okk else "×", round(q, 2)
            o[f"K56_{s_}_{t_}"] = v; o[f"rr_{s_}_{t_}"] = rr
    line = float(b["line_now"])
    o.update(entry_from_line_pips=round(100 * sg * (E - line), 1), entry_from_line_atr=round(sg * (E - line) / a5, 2))
    if detail: o["_"] = dict(piv=piv, skip=skip, b=b, b2=b2)
    return o


def _tables(prefix, name):
    return pd.read_csv(TAB / f"{prefix}_{name}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id").to_dict("index")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m1, c, d = A.load(); X, G = A.source(name); B1, B2 = _tables("step_ba", name), _tables("step_ba2", name)
        rows = [more(m1, c, d, x, G, B1[x.id], B2[x.id]) for x in list(X.itertuples(index=False))[i::n]]
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    elif sys.argv[1] == "cut":
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = A.load(); bad = []; done = 0; pick = []
        full = {name: _tables("step_ba3", name) for name in A.NAMES}
        for name in A.NAMES:
            X, G = A.source(name); q = X.iloc[np.sort(np.random.RandomState(2406).choice(len(X), 16, replace=False))]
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
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BAの3回目(記録だけ。勝ち負けは計算していない)。step_ba_*・step_ba2_*.csv.gz と id で結ぶ。決め方は ../notes/step_ba.md\n"
            (TAB / f"step_ba3_{name}.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
            add = lambda col, v, n_: counts.append(dict(source=name, column=col, value=v, rows=n_))
            add("rows", "全部", len(R))
            for col in ["s6_ok", "s6a_ok", "s6b_ok", "s6_vs_s5", "s6a_vs_s5", "s6b_vs_s5", "t5_passed_m5", "t7_src", "t8_src"] + [f"K56_{s}_{t}" for s in STOPS for t in TPS]:
                for a, b_ in R[col].astype(str).value_counts().items(): add(col, a, int(b_))
            B2 = pd.read_csv(TAB / f"step_ba2_{name}.csv.gz", comment="#").set_index("id").loc[list(R.id)]
            t5 = pd.to_numeric(B2.t5_px, errors="coerce").values; t7 = pd.to_numeric(R.t7_px, errors="coerce").values
            add("t7がt5と違う", "○", int((np.abs(t5 - t7) > 6e-4).sum())); add("t8がt7と違う", "○", int((R.t8_px.astype(str) != R.t7_px.astype(str)).sum()))
            add("t8_skipあり", "○", int((R.t8_skip != "").sum()))
            for col, v in [("s5_pips", B2.s5_pips), ("s6_pips", R.s6_pips), ("s6a_pips", R.s6a_pips), ("s6b_pips", R.s6b_pips), ("t5_pips", B2.t5_pips), ("t7_pips", R.t7_pips), ("t8_pips", R.t8_pips), ("entry_from_line_pips", R.entry_from_line_pips), ("entry_from_line_atr", R.entry_from_line_atr)]:
                v = pd.to_numeric(v, errors="coerce")
                if col.startswith("s"): v = v[v > 0]
                v = v.dropna(); add(col, "中央値", round(float(v.median()), 2)); add(col, "9割の所", round(float(v.quantile(.9)), 2))
        pd.DataFrame(counts).to_csv(TAB / "step_ba3_counts.csv", index=False)
