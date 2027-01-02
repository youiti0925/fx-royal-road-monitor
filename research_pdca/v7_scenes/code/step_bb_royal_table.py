"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB(王道): 同じ線の抜けた後の時刻(抜けた・確かめた・戻った・返した・失敗・時間切れ)と、何回目の抜けか、同じ出来事の組。
項目の決まり(K24・K28・K43)は v7_items のまま。線は抜けた時の形で固定(items45.row_line と同じ作り)。行は消さない・止めない。勝ち負けは計算していない。
python -B step_bb_royal_table.py DIR run k n [秒]  (出来事を追う。n に分けて並べて走らせる。途中で止まっても続きから)
python -B step_bb_royal_table.py DIR report n       (表を書く)
python -B step_bb_royal_table.py DIR cut k n [秒]   (30行を、その行の時刻より後の足を消して作り直し、同じ答えか)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


M = _load("v7bbi45", HERE / "code/items45.py")
S, read, I, np, pd = M.S, M.read, M.I, M.np, M.pd
v6h = S.v6h
TAB = HERE / "tables"
MAX_BARS = 48                       # after_break.py と同じ(AI の仮)
GROUP_MIN = 60                      # 案B の分(指示の例。AI の仮)
MOMENTS = ("抜けた足", "確かめた足", "戻った足", "返した足", "抜け失敗", "時間切れ")
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BB(王道)。組の分け方・時間切れ48本は AI の仮。勝ち負けは計算していない。行は消していない。\n"
SRC = (("halfyear", "半年分"), ("2y_extra", "追加2年分"))


def line_key(r):
    """同じ線の印。値段ではなく線の両端(水平は山か谷の足)。向き(side)は別に持つ。"""
    if r.type == "4": return f"水平|{r.tf}|{'山' if 'の山' in r['name'] else '谷'}|{r.a_t}"
    if r.type in "23": return f"首|{r.tf}|{'山の首' if r.side == '売り' else '底の首'}|{r.a_t}|{r.b_t}"
    return f"斜め|{r.tf}|{'上' if r.side == '買い' else '下'}|{r.a_t}|{r.b_t}"


def load_tables():
    """-> (rows: 45項目の表の9,585行+抜けの行, ev: 行の線の抜け全部(線・向き・抜けた時刻で1つ))"""
    rows, lines = [], []
    for suf, word in SRC:
        L = pd.read_csv(TAB / f"scene_lines_{suf}.csv", comment="#", dtype=str, keep_default_na=False)
        L = L[L.type.isin(list("1234"))].copy(); L["lk"] = L.apply(line_key, axis=1); L["src"] = word
        T = pd.read_csv(TAB / f"items45_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False,
                        usecols=["id", "time_utc", "side", "rep_line_id", "rep_type", "rep_line_px", "line_tf", "K24", "K28", "K43", "K24_why", "K43_why"])
        q = L[L.after_outcome == "戻って返した"]
        m = T.merge(q[["after_back_t", "side", "line_id", "time_utc", "lk", "tf", "type", "nth"]].rename(columns={"time_utc": "brk_t", "tf": "line_src_tf", "nth": "nth_scene"}),
                    left_on=["time_utc", "side", "rep_line_id"], right_on=["after_back_t", "side", "line_id"], how="left", validate="one_to_one")
        assert len(m) == len(T) and m.brk_t.notna().all()
        m["src"] = word; rows.append(m.drop(columns=["after_back_t", "line_id"])); lines.append(L)
    R = pd.concat(rows, ignore_index=True); L = pd.concat(lines, ignore_index=True)
    keys = set(zip(R.lk, R.side))
    L = L[[k in keys for k in zip(L.lk, L.side)]]
    ev = L.drop_duplicates(["lk", "side", "time_utc"]).sort_values(["time_utc", "side", "lk"]).reset_index(drop=True)
    return R, ev


def fixed_line(d, r, sg):
    """抜けた時の線(形を固定)。-> (線の元, 呼び名, 線の足, 読み始める足 born, 抜けた5分足の番号)"""
    T0 = np.datetime64(r.time_utc, "ns"); i0 = d.n_at("M5", T0) - 1
    e, word, line_tf = M.row_line(d, T0, r, sg)
    if r.type == "4": born = i0
    else: born = S.pivot_i(d, r.tf, r.b_t) + read.WING[r.tf] + 1
    base = dict(pat=e["pat"], born=e.get("born", born), N=e.get("N", 0), a_t=e["a_t"], b_t=e["b_t"], ln=e["ln"])
    return base, word, line_tf, born, i0


def answers(x):
    return {k: f(x) for k, f in (("K24", I.k24), ("K28", I.k28), ("K43", I.k43))}


def follow(d, r):
    """1つの抜けを決着まで追う。-> [dict(moment, n, time, state, K24.. )] と まとめ。時刻 t の答えは t までの足だけで決まる。"""
    sg = 1 if r.side == "買い" else -1
    base, word, line_tf, born, i0 = fixed_line(d, r, sg)
    got, seen = [], set()
    for n in range(0, MAX_BARS + 1):
        if i0 + n >= len(d.end["M5"]): break
        T = d.end["M5"][i0 + n]
        q = {**base, **read.state_of(d, T, line_tf, base["ln"], sg, born)}
        x = dict(R=dict(T=str(T)[:19]), d=d, tf=line_tf, sg=sg, given=(q, word), flat=None if r.type == "1" else M.CLS[r.type])
        if n == 0: assert q["brk_t"] == r.time_utc[:16], (r.lk, r.time_utc, q)
        cur = q["brk_t"] if q["state"] != "抜けていない" else ""
        failed = q["state"] == "抜け失敗" or (cur and cur != r.time_utc[:16])
        now = []
        if n == 0: now.append("抜けた足")
        if "確かめた足" not in seen and not failed and I.k28(x)[0] == I.OK: now.append("確かめた足")
        if "戻った足" not in seen and not failed and I.k24_return(x)[1] is not None: now.append("戻った足")
        k43 = I.k43(x)[0]
        if failed: now.append("抜け失敗")
        elif k43 == I.OK: now.append("返した足")
        end = failed or k43 == I.OK
        if not end and (n == MAX_BARS or i0 + n + 1 >= len(d.end["M5"])): now.append("時間切れ"); end = True
        if now:
            A = answers(x); st = I.scene_line(x)[0]["state"]
            for mo in now:
                seen.add(mo)
                got.append(dict(moment=mo, n=n, time_utc=str(T)[:16], state=st, **{k: A[k][0] for k in A}, **{f"{k}_why": A[k][1] for k in A}))
        if end: break
    return got


def run(folder, k, n, budget):
    p = Path(folder) / f"ev_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    _, ev = load_tables(); todo = [r for _, r in ev.iloc[k::n].iterrows()]
    _, c = S.load(folder); d = read.prep(c); start = time.time(); did = 0
    for r in todo:
        key = (r.lk, r.side, r.time_utc)
        if key in K: continue
        if time.time() - start > budget: break
        K[key] = follow(d, r); did += 1
    p.write_bytes(pickle.dumps(K)); print(f"part{k} {len(K)}/{len(todo)} 今回{did} {time.time() - start:.0f}秒", flush=True)


# ---------------- 何回目の抜けか ----------------
def line_history(d, r, last):
    """線が分かった足から5分足 last までの、線の外への出入り。-> (z, 外へ出た始まりの番号[], 確かめられた抜け[(始まり, 確かめた足, 失敗した足)])
    確かめ方は read.state_of と同じ(終値が線の外へ0.3ATR以上、次の足も同じ向き。失敗=終値が内側へ0.3ATR以上)。線の内側・外側は終値が線より少しでも先か。"""
    sg = 1 if r.side == "買い" else -1
    base, _w, line_tf, born, i0 = fixed_line(d, r, sg)
    o, h, l, c = d.arr["M5"]; a5 = d.X["atr"]["M5"]
    if r.type == "4":
        i = S.pivot_i(d, r.tf, r.a_t); z = d.n_at("M5", d.end[r.tf][i + read.WING[r.tf]]) - 1
        line = np.full(last + 1 - z, float(base["ln"][1]))
    else:
        z = d.n_at("M5", d.end[line_tf][born - 1])
        m = np.array([d.n_at(line_tf, read.prev5(d, j)) for j in range(z, last + 1)])
        line = np.asarray(v6h.at(base["ln"], m), float)
    dist = sg * (c[z:last + 1] - line); N = len(dist); out = dist > 0
    starts = np.flatnonzero(out & ~np.r_[False, out[:-1]]); ends = np.flatnonzero(out & ~np.r_[out[1:], False])
    A = a5[z:last + 1]; cc = c[z:last + 1]
    nxt = np.r_[sg * np.diff(cc) > I.EPS, False]
    ok = np.flatnonzero(out & (dist >= read.BREAK_ATR * A - I.EPS) & nxt)
    fail = np.flatnonzero(dist <= -read.BREAK_ATR * A + I.EPS)
    eps, free = [], 0
    for s, e in zip(starts, ends):
        if s < free: continue
        j = np.searchsorted(ok, s)
        if j >= len(ok) or ok[j] > e: continue
        conf = int(ok[j]) + 1
        f = np.searchsorted(fail, conf + 1)
        f = int(fail[f]) if f < len(fail) else N + 10 ** 9
        eps.append((int(s) + z, conf + z, f + z)); free = f
    return z, [int(s) + z for s in starts], eps


def nth_of(hist, i0, iT):
    """抜けた5分足 i0 が何回目か。iT=行の時刻の5分足。iT までの足だけで決まる(この抜けが確かめられるのは抜けた後なので iT まで見る)。"""
    _z, starts, eps = hist
    st = [s for s in starts if s <= i0]
    before = [e for e in eps if e[2] < i0]
    now = [e for e in eps if e[0] <= i0 <= e[2] and e[1] <= iT]
    first_k = before[0] if before else (now[0] if now else None)
    return dict(nth_close=len(st), nth_k28=len(before) + 1, first_close_i=st[0] if st else i0, first_k28_i=None if first_k is None else min(first_k[0], i0))


def nth_table(d, R, ev):
    first = ev.drop_duplicates(["lk", "side"]).set_index(["lk", "side"])
    out = {}
    for key, g in R.groupby(["lk", "side"], sort=False):
        r = first.loc[key].copy(); r["lk"], r["side"] = key
        ids = [d.n_at("M5", np.datetime64(t, "ns")) - 1 for t in g.brk_t]
        # 線の形は、行の抜けた時刻の線(同じ線は同じ両端)
        r2 = r.copy(); r2["time_utc"] = g.brk_t.iloc[0]
        at = [d.n_at("M5", np.datetime64(t, "ns")) - 1 for t in g.time_utc]
        hist = line_history(d, r2, max(at))
        for rid, i0, iT in zip(g.id, ids, at): out[rid] = nth_of(hist, i0, iT)
    return out


# ---------------- 組 ----------------
def grouping(R, atr):
    """時刻順に1行ずつ、それより前の行だけで組の番号を付ける。A=同じ線・向き・同じ抜け(失敗するまで)。
    B=同じ向き、組の最初の行から60分以内で、代表の線の値段が5分足ATR以内。C=Aでつながれば A の相手、なければ B の相手の組。"""
    a_seen, anchors_b, b_of, c_anchor = {}, {1: [], -1: []}, {}, {1: [], -1: []}
    A, B, C = [], [], []; nb = nc = na = 0
    for r, atr5 in zip(R.itertuples(), atr):
        t = np.datetime64(r.time_utc, "ns"); px = float(r.rep_line_px); sg = 1 if r.side == "買い" else -1
        key = (r.lk, r.side, r.nth_k28)
        if key not in a_seen: na += 1; a_seen[key] = [na, None]
        A.append(a_seen[key][0])

        def near(pool):
            pool[sg][:] = [q for q in pool[sg] if (t - q[0]) <= np.timedelta64(GROUP_MIN, "m")]
            hit = [q for q in pool[sg] if abs(px - q[1]) <= atr5 + I.EPS]
            return min(hit, key=lambda q: abs(px - q[1])) if hit else None

        q = near(anchors_b)
        if q is None: nb += 1; anchors_b[sg].append((t, px, nb)); B.append(nb)
        else: B.append(q[2])
        q = near(c_anchor)
        if a_seen[key][1] is not None: g = a_seen[key][1]
        elif q is not None: g = q[2]
        else: nc += 1; g = nc; c_anchor[sg].append((t, px, g))
        a_seen[key][1] = g; C.append(g)
    return A, B, C


def rows_table(d, R, ev):
    N = nth_table(d, R, ev)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable").reset_index(drop=True)
    for k in ("nth_close", "nth_k28"): R[k] = [N[i][k] for i in R.id]
    end = d.end["M5"]
    t = R.time_utc.values.astype("datetime64[ns]")
    for k, col in (("first_close_i", "first_close"), ("first_k28_i", "first_k28")):
        v = [N[i][k] for i in R.id]
        R[f"{col}_break_t"] = ["" if j is None else str(end[j])[:16] for j in v]
        R[f"min_from_{col}"] = ["" if j is None else int((a - end[j]) / np.timedelta64(1, "m")) for j, a in zip(v, t)]
    prev = R.groupby(["lk", "side"]).time_utc.shift(1)
    R["min_from_prev_row_same_line"] = ["" if pd.isna(p) else int((np.datetime64(a) - np.datetime64(p)) / np.timedelta64(1, "m")) for a, p in zip(R.time_utc, prev)]
    atr = [float(d.X["atr"]["M5"][d.n_at("M5", a) - 1]) for a in t]
    for name, g in zip("ABC", grouping(R, atr)):
        R[f"group_{name}"] = [f"{name}{v:05d}" for v in g]
        R[f"group_{name}_first"] = np.where(~R[f"group_{name}"].duplicated(), "○", "")
        R[f"group_{name}_rows_total"] = R.groupby(f"group_{name}")[f"group_{name}"].transform("size")   # 後の行も数えた数(記録だけ)
    return R, atr


def events(folder, n):
    K = {}
    for k in range(n): K.update(pickle.loads((Path(folder) / f"ev_{k}of{n}.pkl").read_bytes()))
    return K


def report(folder, n):
    R, ev = load_tables(); K = events(folder, n)
    miss = [1 for r in ev.itertuples() if (r.lk, r.side, r.time_utc) not in K]
    if miss: raise SystemExit(f"途中。残り {len(miss)}")
    _, c = S.load(folder); d = read.prep(c)
    R, _atr = rows_table(d, R, ev)
    # 行の時刻の表(確かめた足・戻った足・返した足)と、45項目の表の答えとの照らし合わせ
    diff = {k: 0 for k in ("K24", "K28", "K43")}; nob = 0
    cols = {m: [] for m in ("confirm_t", "touch_t")}
    for r in R.itertuples():
        g = {x["moment"]: x for x in K[(r.lk, r.side, r.brk_t)]}
        cols["confirm_t"].append(g.get("確かめた足", {}).get("time_utc", "")); cols["touch_t"].append(g.get("戻った足", {}).get("time_utc", ""))
        b = g.get("返した足")
        if b is None or b["time_utc"] != r.time_utc: nob += 1; continue
        for k in diff: diff[k] += b[k] != getattr(r, k)
    R["confirm_t"], R["touch_t"] = cols["confirm_t"], cols["touch_t"]; R["back_t"] = R.time_utc
    print("行", len(R), "返した足の時刻が合わない行", nob, "45項目の表と答えが違う行", diff)
    # 出来事ごとの時刻の表(試しの表)
    rowid = {(r.lk, r.side, r.brk_t): r for r in R.itertuples()}
    ev_rows = []
    for e in ev.itertuples():
        hit = rowid.get((e.lk, e.side, e.time_utc))
        for x in K[(e.lk, e.side, e.time_utc)]:
            ev_rows.append(dict(line_key=e.lk, side=e.side, brk_t=e.time_utc, src=e.src, row_id="" if hit is None else hit.id, **x))
    E = pd.DataFrame(ev_rows)
    keep = ["id", "src", "time_utc", "side", "lk", "line_src_tf", "rep_type", "rep_line_px", "brk_t", "confirm_t", "touch_t", "back_t", "K24", "K28", "K43",
            "nth_scene", "nth_close", "nth_k28", "first_close_break_t", "min_from_first_close", "first_k28_break_t", "min_from_first_k28", "min_from_prev_row_same_line"] + \
           [f"group_{g}{s}" for g in "ABC" for s in ("", "_first", "_rows_total")]
    save(R[keep].rename(columns={"lk": "line_key"}), TAB / "step_bb_royal_rows.csv.gz")
    save(E, TAB / "step_bb_royal_moments.csv.gz")
    counts(d, R, E)


def save(T, path):
    T.to_csv(path, index=False, compression=dict(method="gzip", mtime=0))
    print(path.name, len(T), "行", round(path.stat().st_size / 1e6, 2), "MB")


def counts(d, R, E):
    e = d.end["M5"]; day = pd.Series(e).dt.floor("D"); n = day.value_counts()
    days = n[n >= 100].index                                           # 5分足100本以上ある日(UTC)を1日と数える(AI の仮)
    weeks = pd.Series(days).dt.strftime("%G-%V").nunique(); nd = len(days)
    out = []
    parts = [("全部", R)] + [(f"向き={v}", R[R.side == v]) for v in ("買い", "売り")] + [(f"線の足={v}", R[R.line_src_tf == v]) for v in ("H4", "H1", "M15", "M5")]
    for name, g in parts:
        for gname, num in (("行", len(g)), ("組A", g.group_A.nunique()), ("組B", g.group_B.nunique()), ("組C", g.group_C.nunique())):
            out.append(dict(part=name, unit=gname, count=num, per_day=round(num / nd, 2), per_week=round(num / weeks, 1)))
    C = pd.DataFrame(out); C.to_csv(TAB / "step_bb_royal_counts.csv", index=False)
    print("日", nd, "週", weeks); print(C.to_string(index=False))
    for k in ("K24", "K28", "K43"):
        print(k); print(pd.crosstab(E.moment, E[k]).reindex(list(MOMENTS)).to_string())
    print("出来事", E.drop_duplicates(["line_key", "side", "brk_t"]).shape[0])
    for k in ("nth_scene", "nth_close", "nth_k28"):
        v = R[k].astype(int); print(k, {"1": int((v == 1).sum()), "2": int((v == 2).sum()), "3以上": int((v >= 3).sum())}, "真ん中", v.median(), "最大", v.max())
    for g in "ABC":
        s = R.groupby(f"group_{g}").size(); print("組", g, len(s), "1行だけ", int((s == 1).sum()), "最大", int(s.max()))
    for k in ("min_from_first_close", "min_from_first_k28", "min_from_prev_row_same_line"):
        v = pd.to_numeric(R[k], errors="coerce").dropna(); print(k, len(v), "真ん中", v.median(), "四分", v.quantile(.25), v.quantile(.75))


# ---------------- 後の足の試験 ----------------
def cut(folder, k, n, budget):
    full = pd.read_csv(TAB / "step_bb_royal_rows.csv.gz", dtype=str, keep_default_na=False)
    R, ev = load_tables(); m1, _ = S.load(folder)
    p = Path(folder) / f"cut_{k}.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    pick = full.sample(30, random_state=20270101).id.tolist(); start = time.time()
    for rid in pick[k::n]:
        if rid in got or time.time() - start > budget: continue
        f = full[full.id == rid].iloc[0]; T = pd.Timestamp(f.time_utc)
        c2 = read.v5.C(m1[m1.t < T].reset_index(drop=True), T); d = read.prep(c2)
        # 何回目・時間・前の行からの分: 同じ線・向きの、この時刻までの行だけで作り直す
        past = R[(R.time_utc <= f.time_utc) & (R.lk == f.line_key) & (R.side == f.side)]
        Q, _ = rows_table(d, past, ev[(ev.time_utc <= f.time_utc) & (ev.lk == f.line_key) & (ev.side == f.side)]); q = Q[Q.id == rid].iloc[0]
        # 組: この時刻までの全部の行を、同じ順で分け直す(過去の行の nth_k28 は表の値、ATR は打ち切ったデータ)
        P = full[full.time_utc <= f.time_utc].rename(columns={"line_key": "lk"})
        atr = [float(d.X["atr"]["M5"][d.n_at("M5", np.datetime64(a, "ns")) - 1]) for a in P.time_utc]
        j = list(P.id).index(rid)
        G = {f"group_{n}": f"{n}{g[j]:05d}" for n, g in zip("ABC", grouping(P, atr))}
        bad = [c for c in ("nth_close", "nth_k28", "first_close_break_t", "first_k28_break_t", "min_from_prev_row_same_line") if str(q[c]) != f[c]]
        # 組の番号は時刻順の通し番号なので、同じ番号か
        bad += [c for c in G if G[c] != f[c]]
        r = ev[(ev.lk == f.line_key) & (ev.side == f.side) & (ev.time_utc == f.brk_t)].iloc[0]
        x = {m["moment"]: m for m in follow(d, r)}
        for mo, col in (("確かめた足", "confirm_t"), ("戻った足", "touch_t"), ("返した足", "back_t")):
            if x.get(mo, {}).get("time_utc", "") != f[col]: bad.append(col)
        bad += [c for c in ("K24", "K28", "K43") if x.get("返した足", {}).get(c) != f[c]]
        got[rid] = bad; p.write_bytes(pickle.dumps(got)); print("cut", rid, bad or "同じ", flush=True)
    print(f"part{k} {len(got)}/{len(pick[k::n])} 違う行", sum(bool(v) for v in got.values()))


if __name__ == "__main__":
    folder, mode = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
    elif mode == "report": report(folder, int(sys.argv[3]))
    else: cut(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
