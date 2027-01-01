"""実験・観測専用。手順FP2: D39(K31 の波の始点を本数の上限なしで)・D45(三角の離れた幅)・D48(K24 と K40 で足が違う理由)・D03(戻りの足と端の足が同じか)。
勝ち負けは読まない。python3 -B step_fp2_cols.py d39|d45|d48|d03 | table | cut d39|d45|d48"""
import sys, time, gzip, pickle, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fp2")
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
import numpy as np, pandas as pd
OK, NG, NA, BIG = "○", "×", "対象外", 10 ** 9
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
main = lambda: rd("step_dw7_main.csv.gz").set_index("id", drop=False)
stamp = lambda t: str(t)[:16]
def save(name, v): W.mkdir(parents=True, exist_ok=True); (W / f"{name}.pkl").write_bytes(pickle.dumps(v))

# ---------------- D39 ----------------
def longer(d, B):
    """H4 の前に fxcm_m1_old の 2015〜2020 の 4 時間足を足した d(波の始点を探す暖機だけ)。流れと端は元のまま(番号をずらすだけ)。"""
    read = B.read; v6c = read.v6c; warm = v6c.warm
    m = pd.concat([warm.read_old(y) for y in range(2015, 2022)], ignore_index=True).drop_duplicates()
    b = warm.own.bars(m, "H4"); start, end = pd.DatetimeIndex(b["start"]), pd.DatetimeIndex(b["end"])
    ny = start.tz_localize("UTC").tz_convert("America/New_York"); keep = ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
    e = np.asarray(end, "datetime64[ns]"); keep &= e < d.end["H4"][0]; k = int(keep.sum())
    arr = dict(d.arr); ends = dict(d.end)
    arr["H4"] = tuple(np.concatenate([np.asarray(b[c], float)[keep], d.arr["H4"][j]]) for j, c in enumerate("ohlc")); ends["H4"] = np.concatenate([e[keep], d.end["H4"]])
    d2 = read.D(arr, ends, d.X["atr"]); d2.off = dict(d.off, H4=d.off["H4"] + k)
    S, G = read.flow_series(d, "H4"); d2._memo = (np.concatenate([np.zeros(k, int), S]), np.concatenate([np.full(k, -1), np.where(G >= 0, G + k, -1)]))
    return d2, k

def d39_one(B, d, d2, r):
    read = B.read; t = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"])
    orig_now, orig_wave, orig_flow = B.now_px, B.wave_of, read.flow_series
    out = {}
    try:
        B.now_px = lambda d_, T_: px
        for nm, dd, look in (("今", d, 250), ("広", d2, BIG)):
            read.flow_series = (lambda d_, tf: d_._memo if d_ is d2 and tf == "H4" else orig_flow(d_, tf))
            w = read.wave_big(dd, "H4", t, look=look)
            B.wave_of = lambda d_, T_, tf, look=look: read.wave_big(d_, tf, T_, look=look)
            x = B.a_axis(dd, t, sg, "H4")
            main_ = NA if not (w.get("ok") and w.get("dir") == sg) else x["h"]
            out[nm] = dict(ans=main_, edge="" if main_ == NA else ("端" if w["edge"] else "端でない"), start_t=x["f_t"], start=x["f_px"], lo=x["lo"], hi=x["hi"], why=x["why"] if main_ == NG else "")
    finally:
        B.now_px, B.wave_of, read.flow_series = orig_now, orig_wave, orig_flow
    a, b = out["今"], out["広"]; s = lambda v: "" if v is None or v == "" else f"{float(v):.3f}"
    return dict(id=r["id"], D39_K31_今=a["ans"], D39_端_今=a["edge"], D39_始点_t_今=a["start_t"], D39_始点_今=s(a["start"]), D39_帯_下_今=s(a["lo"]), D39_帯_上_今=s(a["hi"]),
                D39_K31_広げた=b["ans"], D39_端_広げた=b["edge"], D39_始点_t_広げた=b["start_t"], D39_始点_広げた=s(b["start"]), D39_帯_下_広げた=s(b["lo"]), D39_帯_上_広げた=s(b["hi"]),
                D39_広げた理由=b["why"], D39_答えが変わる="○" if a["ans"] != b["ans"] else "", D39_始点が変わる="○" if (a["start_t"], s(a["start"])) != (b["start_t"], s(b["start"])) else "")

def d39(ids=None, d=None):
    B = L("p2bd", "step_bd_table.py"); A = L("p2a", "step_cx2_trirows3.py").D.A
    if d is None: _m, _c, d = A.load()
    return B, A, d

# ---------------- D45 ----------------
def d45_env():
    R5 = L("p2r5", "step_cx2_trirows5.py"); FD = L("p2fd", "step_fd_cols.py")
    return dict(R5=R5, FD=FD, C=R5.R3.Ctx(), dec=R5.decisions(), X=rd("step_cx2_trirows5.csv.gz").set_index("id", drop=False).to_dict("index"))

def d45_one(env, C, i):
    FD = env["FD"]; x = env["X"][i]; r = C.k24(x); J = C.J; b = J.b5; c, h, l, end = b["c"], b["h"], b["l"], b["end"]
    sg, brk, n, w, line = r["sg"], r["brk"], r["n"], r["w"], r["line"]; eps = 1e-9
    dec = int(np.searchsorted(end, np.datetime64(env["dec"][i], "ns"), "left"))
    left = next((j for j in range(brk, n) if sg * (c[j] - line(j)) > w + eps), None)
    def away(start):
        if start is None: return "", "", ""
        q = [float(sg * (c[j] - line(j))) for j in range(brk, start)]
        far = max(q) if q else 0.0; atr = float(J.B["M5"]["w"][start - 1])
        return f"{100 * far:.1f}", f"{far / atr:.2f}", "○" if far > w + eps else "×"
    st = r["_start"]; a = away(st)
    touch = [j for j in range(brk + 1, n) if l[j] <= line(j) + w + eps and h[j] >= line(j) - w - eps]
    q = [] if left is None else [j for j in touch if j > dec and j > left]
    st2 = FD.last_run(q); signs = [] if st2 is None else FD.signs_from(J, sg, line, w, st2, n, set(q)); a2 = away(st2)
    return dict(id=i, D45_K24_今=x["K24"], D45_外へ出た足=stamp(end[brk]), D45_確かめの足=stamp(end[dec]), D45_帯の外で最初に終値=("" if left is None else stamp(end[left])),
                D45_戻りの始まり="" if st is None else stamp(end[st]), D45_返した足=r["sign2_t"], D45_帯の幅pips=f"{100 * w:.1f}", D45_離れた幅pips=a[0], D45_離れた幅ATR=a[1], D45_戻る前に帯の外で終値=a[2],
                D45_線の行の決め_K24="まだ" if st2 is None else OK if signs else NG, D45_線の行の決め_戻りの始まり="" if st2 is None else stamp(end[st2]),
                D45_線の行の決め_返した足=stamp(end[signs[0][0]]) if signs else "", D45_線の行の決め_離れた幅pips=a2[0])

# ---------------- D48 ----------------
def d48_ids():
    a = rd("step_fd_cols.csv.gz").set_index("id"); b = rd("step_fg_k40.csv.gz").set_index("id"); M = main()
    return [i for i in M.index[M.形 == "e2"] if a.at[i, "K24_main"] == OK and b.at[i, "K40_side"] == OK and a.at[i, "K24_bar_t"] != b.at[i, "足の時刻"]]

def d48_one(J, i, T_s, fd, fg):
    o = J.one(i, T_s); b = J.b5; line, w = o["_line"], o["_w"]
    j = int(np.searchsorted(b["end"], np.datetime64(fd["K24_bar_t"], "ns"), "left")); assert stamp(b["end"][j]) == fd["K24_bar_t"]
    lv = float(line(j)); lo, hi = float(fg["帯_下"]), float(fg["帯_上"]); mid, hw = (lo + hi) / 2, (hi - lo) / 2
    same = abs(lv - mid) <= .0005 and abs(w - hw) <= .0005
    over = lv - w <= hi + 1e-9 and lv + w >= lo - 1e-9
    kind = "同じ帯" if same else "帯が重なるが上下の端が違う" if over else "帯が重ならない"
    t40 = fg["足の時刻"]; order = "K40 の足が後" if t40 > fd["K24_bar_t"] else "K40 の足が前"
    why = "" if not over else "。選び方も違う(K24=最後の戻りで最初の印の足、K40=一番新しい反転の足で 15 分足も見る)"
    text = (f"K24 は場面の線 {lv:.3f}±{100 * w:.1f}pips の帯で {fd['K24_bar_t'][5:].replace('T', ' ')}、K40 は{fg['帯の名前']} {lo:.3f}〜{hi:.3f} で "
            f"{t40[5:].replace('T', ' ')}({fg['足の分足']})。{kind}{why}")
    return dict(id=i, D48_K24の帯_下=f"{lv - w:.3f}", D48_K24の帯_上=f"{lv + w:.3f}", D48_K40の帯_下=f"{lo:.3f}", D48_K40の帯_上=f"{hi:.3f}", D48_帯=kind, D48_足の順=order, D48_理由=text)

# ---------------- D03 ----------------
def d03_one(FA2, d, i, t, sg, tf):
    read = FA2.read; q = FA2.level(d, t, tf, sg, True)
    n = d.n_at(tf, t); _, h, l, c = d.arr[tf]; hi, cl = (h, c) if sg > 0 else (-l, -c)
    P = sorted(k for k in read.pivots(d, tf)[0 if sg > 0 else 1] if k + read.WING[tf] <= n - 1 and k >= n - 500); got = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + 1e-9: got = (P[-1], n - 1)
    else:
        for x in range(len(P) - 1, 0, -1):
            if hi[P[x]] > hi[P[x - 1]] + 1e-9 and P[x] - P[x - 1] >= 2: got = (P[x - 1], P[x]); break
    if q is None: return dict(id=i, D03_戻りの足="", D03_端の足="", D03_前の端の足="", D03_端と同じ足="", D03_前の端と同じ足="", D03_値段="")
    p, e = got; j = q[1]
    return dict(id=i, D03_戻りの足=stamp(d.end[tf][j]), D03_端の足=stamp(d.end[tf][e]), D03_前の端の足=stamp(d.end[tf][p]), D03_端と同じ足="○" if j == e else "×", D03_前の端と同じ足="○" if j == p else "×", D03_値段=f"{q[0]:.3f}")

def run(which, ids=None, d=None):
    M = main()
    if which == "d39":
        B, A, d = d39(d=d); d2, k = longer(d, B)
        if ids is None: print("足した 4 時間足", k, str(d2.end["H4"][0])[:10], "〜")
        return [d39_one(B, d, d2, M.loc[i]) for i in (ids or M.index)]
    if which == "d48":
        FD = L("p2fd", "step_fd_cols.py"); J = FD.judge_new(); a = rd("step_fd_cols.csv.gz").set_index("id"); b = rd("step_fg_k40.csv.gz").set_index("id")
        return [d48_one(J, i, M.at[i, "入る時刻_utc"][:16], a.loc[i], b.loc[i]) for i in (ids or d48_ids())]
    if which == "d45":
        env = d45_env(); return [d45_one(env, env["C"], i) for i in (ids or list(env["X"]))]
    if which == "d03":
        FA2 = L("p2fa2", "step_fa2_cols.py"); A = L("p2a", "step_cx2_trirows3.py").D.A; _m, _c, d = A.load(); a = rd("step_fa2_cols.csv.gz").set_index("id")
        return [d03_one(FA2, d, i, np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"), 1 if M.at[i, "向き"] == "買い" else -1, a.at[i, "K14_足"]) for i in (ids or M.index)]

def cut(which):
    """30 行を、入る時刻より後の分足を消して作り直して照らす。途中を保存。"""
    old = {r["id"]: r for r in pickle.loads((W / f"{which}.pkl").read_bytes())}; M = main()
    pool = sorted(i for i in old if which != "d39" or i in set(rd("step_fa2_cols.csv.gz").query("K31_端 == '○'").id))
    ids = [pool[k] for k in sorted(np.random.RandomState(20270301).choice(len(pool), 30, replace=False))]
    p = W / f"cut_{which}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    if which == "d39":
        B, A, d = d39(); m1, _c = L("p2b2", "step_bi2_table.py").S.load(L("p2b2c", "step_bi2_table.py").CACHE)
    elif which == "d45": env = d45_env()
    else:
        FD = L("p2fd", "step_fd_cols.py"); J = FD.judge_new(); a = rd("step_fd_cols.csv.gz").set_index("id"); b = rd("step_fg_k40.csv.gz").set_index("id")
        K = L("p2r3", "step_cx2_trirows3.py"); Cx = K.Ctx()
    for i in ids:
        if i in done: continue
        if time.time() - T0 > 55: break
        T_s = (M.loc[i] if i in M.index else None)
        T_s = (T_s["入る時刻_utc"] if T_s is not None else env["X"][i]["入る時刻_utc"])[:16]; Ts = pd.Timestamp(T_s)
        if which == "d39":
            d_ = B.read.prep(B.read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts)); y = d39_one(B, d_, longer(d_, B)[0], M.loc[i])
        elif which == "d45":
            y = d45_one(env, env["C"].cut(T_s), i)
        else:
            C2 = Cx.cut(T_s); J2 = C2.J; J2.fix = J.fix; J2.R = J.R
            for k in set(vars(J)) - set(vars(J2)): setattr(J2, k, getattr(J, k))
            y = d48_one(J2, i, T_s, a.loc[i], b.loc[i])
        diff = {k: (old[i][k], y[k]) for k in y if old[i][k] != y[k]}; done[i] = diff; p.write_bytes(pickle.dumps(done))
        if diff: print("違う", i, diff)
    print(which, "後を消す試し", len(done), "/ 30 違い", sum(bool(v) for v in done.values()))

def table():
    M = main(); X = pd.DataFrame(dict(id=M.index))
    for w in ("d39", "d45", "d48", "d03"): X = X.merge(pd.DataFrame(pickle.loads((W / f"{w}.pkl").read_bytes())), on="id", how="left")
    a = rd("step_fa2_cols.csv.gz").set_index("id"); X["K14_5分足"] = [NG if a.at[i, "K14_割った足_5分"] else OK for i in X.id]
    X = X.fillna("")
    (T / "step_fp2_cols.csv.gz").write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。作り方 code/step_fp2_cols.py。D39_*=K31 の波の始点(今の250本と上限なし。上限なしは暖機の4時間足2015〜を足す)、D45_*=三角の確かめ後、D48_*=K24○とK40○で足が違う線の行、D03_*=K14の戻りの足。K14_5分足=同じ値段を5分足の終値で見た答え。\n" + X.to_csv(index=False)).encode(), mtime=0))
    e = X[X.D39_端_今 == "端"]; ch = X[X.D39_答えが変わる == "○"]
    print("D39 端", len(e), "始点が変わる", int((e.D39_始点が変わる == "○").sum()), "広げても端", int((e.D39_端_広げた == "端").sum()), "答えが変わる(端の行)", int((e.D39_答えが変わる == "○").sum()),
          "全行で答えが変わる", len(ch), ch.id.tolist()[:40]); f = rd("step_fa2_cols.csv.gz").set_index("id")
    print(" 今の作り直しと K31_main の違い", int(sum(a_ != f.at[i, "K31_main"] for i, a_ in zip(X.id, X.D39_K31_今))), "端でない行で始点が変わる", int(((X.D39_端_今 == "端でない") & (X.D39_始点が変わる == "○")).sum()),
          "答えの変わり方", ch.groupby(["D39_K31_今", "D39_K31_広げた"]).size().to_dict())
    t = X[X.D45_K24_今 != ""]; o = t[t.D45_K24_今 == OK]
    print("D45 三角", len(t), "K24○", len(o), "離れた幅<=0", o[pd.to_numeric(o.D45_離れた幅pips) <= 0].id.tolist(), "戻る前に帯の外の終値が無い○", o[o.D45_戻る前に帯の外で終値 == NG].id.tolist())
    print(" 線の行の決めなら", t.groupby(["D45_K24_今", "D45_線の行の決め_K24"]).size().to_dict())
    u = X[X.D48_帯 != ""]; print("D48", len(u), u.D48_帯.value_counts().to_dict(), "同じ帯", u[u.D48_帯 == "同じ帯"].id.tolist()); print(" 例", u.D48_理由.iloc[0])
    s = X[X.D03_端と同じ足 == "○"]; g = s.id.isin(M.index[M.組_合わせ == "主"])
    print("D03 端と同じ足", len(s), "主", int(g.sum()), s.id.tolist()[:8], "前の端と同じ足", int((X.D03_前の端と同じ足 == "○").sum()), "値段の違い(表と)", int(sum(v != "" and abs(float(v) - float(f.at[i, "K14_main_値段"])) > .0011 for i, v in zip(X.id, X.D03_値段))), "K14_5分足×", int((X["K14_5分足"] == NG).sum()))

if __name__ == "__main__":
    a = sys.argv
    if a[1] == "table": table()
    elif a[1] == "cut": cut(a[2])
    else: save(a[1], run(a[1])); print(a[1], "済", round(time.time() - T0), "秒")
