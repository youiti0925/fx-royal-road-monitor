"""実験。観測専用 / READY通知不可 / 売買未使用。手順BA: 「戻って返した」の行に入る値段・損切り4案・利確4案を列で付ける(記録だけ。行は減らさない・止めない)。
勝ち負けは計算しない。使うのはその時刻 T までに閉じた足だけ。決め方と数字の出どころは ../notes/step_ba.md。
python -B step_ba_table.py part 名前 i n / merge / cut i n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
ROOT = RP.parent


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


V = _load("v7stepbaav", HERE / "code/step_av_table.py")
M = _load("v7stepbai45", HERE / "code/items45.py")
gate = _load("picture_gate_ba", ROOT / "scripts/picture_gate.py")
read, np, pd, S, I, B = V.read, V.np, V.pd, V.S, M.I, M.B
TAB, END, CACHE = HERE / "tables", V.END, V.CACHE
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ba")
NAMES = ("halfyear", "2y_extra")
STOPS, TPS = ("s1", "s2", "s3", "s4"), ("t1", "t2", "t3", "t4")
PIP, EPS = .01, 1e-9
NOPUT = "置けない"


def source(name):
    X = pd.read_csv(TAB / f"items45_{name}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    L = B.read_csv(TAB / f"scene_lines_{name}.csv"); q = L[L.after_outcome == "戻って返した"]
    G = {k: g for k, g in q.groupby(["after_back_t", "side", "line_id"], sort=False)}
    return X[X.time_utc < END].reset_index(drop=True), G


def levels(d, T, sg):
    """まだ終値で越えられていない山谷(1時間足=2022-02-11から・4時間足600本・日足800本)と、1時間足の左右2本の山谷(今の決まり用)。"""
    out = []
    for tf, src in (("H1", "1時間足の山谷"), ("H4", "4時間足の山谷"), ("D", "日足の山谷")):
        n = d.n_at(tf, T)
        P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int)
        P = P[(P >= V.start_of(d, tf, n)) & (P <= n - 1 - read.WING[tf])]
        if not len(P): continue
        px = d.arr[tf][1 if sg > 0 else 2][P]
        keep = ~V.broken_mask(d, tf, T, P, px, sg)
        out += [(float(p), src) for p in px[keep]]
    return out


def small_h1(d, T, sg):
    n = d.n_at("H1", T); P = V.V6H.local(d, "H1", sg > 0); P = P[(P >= max(n - 500, V.start_of(d, "H1", n))) & (P <= n - 3)]
    px = d.arr["H1"][1 if sg > 0 else 2][P]
    b = V.broken_mask(d, "H1", T, P, px, sg) if len(P) else []
    return [(float(p), "1時間足の小さい山谷" + ("(越えられた)" if x else "")) for p, x in zip(px, b)]


def pattern_of(d, T0, tf):
    """抜けた時刻の型の2本の線 -> (端と触れた点の値段の一覧, 高さ) か None。"""
    q = read.pattern(d, T0, tf); Sl = read.slants(d, T0, tf); read.add_pattern_lines(d, T0, tf, Sl, q)
    U = [e for e in Sl["upper"] if e["pat"]]; Dn = [e for e in Sl["lower"] if e["pat"]]
    if not U or not Dn: return None
    pts = []
    for ln, col in ((U[0]["ln"], 1), (Dn[0]["ln"], 2)):
        pts += [float(d.arr[tf][col][int(i)]) for i in [ln[0], ln[2]] + list(ln[4])]
    x = max(int(U[0]["ln"][0]), int(Dn[0]["ln"][0]))
    return pts, float(read.v6h.at(U[0]["ln"], x) - read.v6h.at(Dn[0]["ln"], x))


def crossings(d, T, px):
    e = d.end["M5"]; a = int(np.searchsorted(e, T - np.timedelta64(24, "h"), "right")); b = d.n_at("M5", T)
    s = np.sign(np.round(d.arr["M5"][3][a:b] - px, 6)); s = s[s != 0]
    return int((np.diff(s) != 0).sum())


def one(m1, c, d, x, G, detail=False):
    T = np.datetime64(x.time_utc, "ns"); sg = 1 if x.side == "買い" else -1; o = dict(id=x.id, time_utc=x.time_utc, side=x.side, tf=x.tf)
    g = G[(x.time_utc, x.side, x.rep_line_id)]
    g = g.sort_values(["after_touch_t", "time_utc"], kind="stable"); r = next(g.itertuples(index=False))
    mt = m1.t.values; k = int(np.searchsorted(mt, T - np.timedelta64(1, "m"), "right")) - 1
    ask, bid = float(m1.AskClose.values[k]), float(m1.BidClose.values[k])
    E = round(ask if sg > 0 else bid, 3); o.update(entry=E, entry_bar_utc=str(mt[k])[:16], entry_bar_gap_min=int((T - mt[k]) / np.timedelta64(1, "m")) - 1, spread_pips=round(100 * (ask - bid), 1))
    n5 = d.n_at("M5", T); _, h, l, c5 = d.arr["M5"]; a5 = float(d.X["atr"]["M5"][n5 - 1]); ext = l if sg > 0 else h
    atf = float(d.X["atr"][x.tf][d.n_at(x.tf, T) - 1 - d.off.get(x.tf, 0)]); a4 = float(d.X["atr"]["H4"][d.n_at("H4", T) - 1 - d.off.get("H4", 0)])
    o.update(atr_m5_pips=round(100 * a5, 2), rep_type=r.type, rep_name=r.name)
    # ---- 線の今の値 ----
    if r.type == "1":
        e, _w, line_tf = M.row_line(d, T, r, sg); xl = dict(R=dict(T=str(T)[:19]), d=d, tf=line_tf, sg=sg); _i, _n, fn = I._after_break(xl, e); line = float(fn(n5 - 1))
    else: line = float(r.line_px)
    o["line_now"] = round(line, 3)
    # ---- 損切り ----
    P = read.pivots(d, "M5")[1 if sg > 0 else 0]; P = [q for q in P if q <= n5 - 1 - read.WING["M5"]]
    s1q = max(P) if P else None
    jt = int(np.searchsorted(d.end["M5"], np.datetime64(r.after_touch_t, "ns"), "left"))
    seg = ext[jt:n5]; pull = float(seg.min() if sg > 0 else seg.max())
    st = dict(s1=None if s1q is None else round(float(ext[s1q]) - sg * PIP, 3), s2=round(pull - sg * PIP, 3))
    raw3 = line - sg * .5 * a5
    st["s3"] = round(float(np.floor(raw3 * 1000 + 1e-6) if sg > 0 else np.ceil(raw3 * 1000 - 1e-6)) / 1000, 3)
    st["s4"] = st["s2"] if sg * (st["s3"] - st["s2"]) >= 0 else st["s3"]
    o.update(touch_t=r.after_touch_t, s1_pivot_t="" if s1q is None else str(d.end["M5"][s1q])[:16])
    # K53: 根拠が崩れる所の外か
    right = None
    if r.type in "23":
        right = float(r.b_px)
    o["k53_right_px"] = "" if right is None else round(right, 3)
    for k_, v in st.items():
        if v is None or sg * (E - v) <= EPS:
            o.update({f"{k_}_px": "" if v is None else v, f"{k_}_pips": "" if v is None else round(100 * sg * (E - v), 1), f"{k_}_ok": NOPUT, f"K53_{k_}": NOPUT, f"K53pull_{k_}": NOPUT, f"K54_{k_}": NOPUT})
            st[k_] = None; continue
        out_line = sg * (line - v)
        if r.type == "1": k53 = out_line >= .5 * a5 - 5e-4
        elif r.type == "4": k53 = out_line > EPS
        else: k53 = sg * (right - v) > EPS
        o.update({f"{k_}_px": v, f"{k_}_pips": round(100 * sg * (E - v), 1), f"{k_}_ok": "置ける", f"K53_{k_}": "○" if k53 else "×",
                  f"K53pull_{k_}": "○" if sg * (pull - v) > EPS else "×", f"K54_{k_}": "○"})
    # ---- 利確 ----
    alive = levels(d, T, sg)
    yen = float(np.floor(E + 1e-9) + 1 if sg > 0 else np.ceil(E - 1e-9) - 1)
    pat = None
    if r.type == "1" and r.name.startswith("型の線"): pat = pattern_of(d, np.datetime64(r.time_utc, "ns"), r.tf)
    ahead = lambda L: [(p, s) for p, s in L if sg * (p - E) > 5e-4]
    wall = [(float(p), nm) for p, nm in c.swinglevels(T)]
    L1 = ahead(small_h1(d, T, sg) + wall + [(yen, "1円のキリ番")] + ([] if pat is None else [((max if sg > 0 else min)(pat[0]), "型の端")]))
    L2 = ahead(alive + [(yen, "1円のキリ番")])
    L3 = [q for q in L2 if q[1] != "1時間足の山谷"]
    t4 = None
    if r.type in "23":
        a = d.n_at(r.tf, np.datetime64(r.a_t, "ns")) - 1; b = d.n_at(r.tf, np.datetime64(r.b_t, "ns")); _, hh, ll, _c = d.arr[r.tf]
        height = float(line - ll[a:b].min()) if sg > 0 else float(hh[a:b].max() - line)
        t4 = (line + sg * height, f"型の高さ{100 * height:.1f}pips(首から)", height)
    elif pat is not None:
        brk = float(r.line_px); height = pat[1]
        if height > 0: t4 = (brk + sg * height, f"型の高さ{100 * height:.1f}pips(抜けた所から)", height)
    o["t4_height_pips"] = "" if t4 is None else round(100 * t4[2], 1)
    near = lambda L: min(L, key=lambda q: (sg * q[0], q[1])) if L else None
    tp = dict(t1=near(L1), t2=near(L2), t3=near(L3), t4=None if t4 is None else t4[:2])
    pool = sorted({(round(p, 3), s) for p, s in alive} | {(float(v), "1円のキリ番") for v in (yen - 1, yen, yen + 1)})
    for k_, q in tp.items():
        if q is None:
            why = "型が無い" if k_ == "t4" else "先に線が無い"
            o.update({f"{k_}_px": "", f"{k_}_src": why, f"{k_}_pips": "", f"{k_}_cluster": "", f"{k_}_yen_cross24h": "", f"K57_{k_}": NOPUT}); tp[k_] = None; continue
        p = round(q[0], 3); gain = round(100 * sg * (p - E), 1)
        others = [1 for v, s in pool if abs(v - p) <= a5 + EPS and not (abs(v - p) <= 5e-4 and s == q[1])]
        isyen = q[1] == "1円のキリ番" or q[1] == "キリ番(1円)"
        bad = sg * (p - E) <= 5e-4
        o.update({f"{k_}_px": p, f"{k_}_src": q[1], f"{k_}_pips": gain, f"{k_}_cluster": len(others), f"{k_}_yen_cross24h": crossings(d, T, p) if isyen else "",
                  f"K57_{k_}": NOPUT if bad else ("×" if "越えられた" in q[1] else "○")})
        tp[k_] = None if bad else p
    o.update(yen_px=yen, yen_cross24h=crossings(d, T, yen))
    # ---- K10(t2 と同じ線の一覧) ----
    if tp["t2"] is None: o.update(K10_wall_pips="", K10_wall_src="", K10_tf="分からない", K10_h4="分からない")
    else:
        dist = sg * (tp["t2"] - E)
        o.update(K10_wall_pips=round(100 * dist, 1), K10_wall_src=o["t2_src"], K10_tf="×" if dist <= 3 * atf + EPS else "○", K10_h4="×" if dist <= 3 * a4 + EPS else "○")
    # ---- K56 と K52 ----
    for s_ in STOPS:
        for t_ in TPS:
            if st[s_] is None: v, rr = NOPUT, ""
            elif tp[t_] is None: v, rr = "利確なし", ""
            else:
                ok, _r, _g, q = gate.check(sg, E, st[s_], tp[t_]); v, rr = "○" if ok else "×", round(q, 2)
            o[f"K56_{s_}_{t_}"] = v; o[f"rr_{s_}_{t_}"] = rr
    if detail: o["_"] = dict(st=st, tp=tp, alive=alive, line_tf=r.tf, r=r, pat=pat)
    return o


def load():
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END
    return m1, c, read.prep(c)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m1, c, d = load(); X, G = source(name)
        rows = [one(m1, c, d, x, G) for x in list(X.itertuples(index=False))[i::n]]
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    elif sys.argv[1] == "cut":
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = load(); bad = []; done = 0
        pick = []
        for name in NAMES:
            X, G = source(name); rng = np.random.RandomState(2401)
            q = X.iloc[np.sort(rng.choice(len(X), 16, replace=False))]
            pick += [(x, G) for x in q.itertuples(index=False)]
        for x, G in pick[i::n]:
            full = one(m1, c, d, x, G); T = pd.Timestamp(x.time_utc)
            m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T); got = one(m2, c2, read.prep(c2), x, G); done += 1
            diff = [k for k in full if str(full[k]) != str(got[k])]
            if diff: bad.append((x.id, diff[:6], [(full[k], got[k]) for k in diff[:3]]))
        print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])
    else:
        counts = []; fz = []
        for name in NAMES:
            X, _G = source(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            R = pd.DataFrame(rows).set_index("id").loc[list(X.id)].reset_index()
            assert len(R) == len(X) and R.id.is_unique
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BA: 入る値段・損切り4案・利確4案(記録だけ。勝ち負けは計算していない)。決め方は ../notes/step_ba.md\n"
            (TAB / f"step_ba_{name}.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
            add = lambda col, v, n_: counts.append(dict(source=name, column=col, value=v, rows=n_))
            add("rows", "全部", len(R))
            for col in [f"{s}_ok" for s in STOPS] + [f"K53_{s}" for s in STOPS] + [f"K53pull_{s}" for s in STOPS] + [f"K57_{t}" for t in TPS] + ["K10_tf", "K10_h4"] + [f"K56_{s}_{t}" for s in STOPS for t in TPS] + [f"{t}_src" for t in TPS]:
                v = R[col].astype(str)
                if col.startswith("t4_src"): v = v.str.replace(r"[0-9.]+pips", "", regex=True)
                for a, b in v.value_counts().items(): add(col, a, int(b))
            for col in [f"{s}_pips" for s in STOPS] + [f"{t}_pips" for t in TPS] + [f"{t}_cluster" for t in TPS] + ["yen_cross24h", "entry_bar_gap_min", "spread_pips"]:
                v = pd.to_numeric(R[col], errors="coerce").dropna()
                for a, b in (("中央値", v.median()), ("下から1割", v.quantile(.1)), ("上から1割", v.quantile(.9))): add(col, a, round(float(b), 2))
            for s in STOPS:
                for t in TPS:
                    q = R[R[f"K56_{s}_{t}"].isin(["○", "×"])]
                    for r in q.itertuples():
                        a = getattr(r, f"{s}_px"); b = getattr(r, f"{t}_px"); when = str(r.time_utc).replace("T", " ") + ":00"
                        fz.append((f"{r.id}|{s}|{t}", r.side, f"{r.entry:.3f}", f"{a:.3f}", f"{b:.3f}", when, when))
        pd.DataFrame(counts).to_csv(TAB / "step_ba_counts.csv", index=False)
        F = pd.DataFrame(fz, columns=["id", "side", "entry", "stop", "target", "decided_utc", "entry_bar_utc"])
        (TAB / "step_ba_freeze_rows.csv.gz").write_bytes(gzip.compress(F.to_csv(index=False).encode(), mtime=0))
        print(len(F), F.id.is_unique)
