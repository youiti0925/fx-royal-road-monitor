"""実験・観測専用。手順FO: 三角の K27_main を線の場面と同じ 4 つの材料(同じ関数)で付ける / 記録の列 K01_三つ分け・K42_確認の足・K09_届いた所までの距離。元の表は変えない。勝ち負けは読まない。
python3 -B code/step_fo_cols.py back | part i n 秒 | table | check i n 秒 | cut i n 秒 | hand | pic"""
import sys, pickle, time, re, types, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]; S = Path("/tmp/claude-0/s/297670254253/scratchpad"); W = S / "fo"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
D5 = L("fo_d5", "step_dn5_k40.py"); KB = L("fo_kb", "step_dn5_k27b.py")          # 読むだけ(K09 の部品・step10)
np, pd, rd, put, read, I, BI, F = D5.np, D5.pd, D5.rd, D5.put, D5.read, D5.I, D5.BI, D5.F
OK, NG, NA = "○", "×", "対象外"; ns = lambda s: np.datetime64(s, "ns")


def load_rows():
    C = {}
    C["M"] = rd("step_dw7_main.csv.gz"); C["dn4"] = rd("step_dn4_k27.csv.gz").set_index("id"); C["k27b"] = rd("step_dn5_k27b.csv.gz").set_index("id")
    C["fa"] = rd("step_fa_cols.csv.gz").set_index("id"); C["dl"] = rd("step_dl_detail.csv.gz").set_index("id"); C["fa2"] = rd("step_fa2_cols.csv.gz").set_index("id")
    C["ck"] = rd("step_ck_items.csv.gz").set_index("id"); C["tri"] = rd("step_cx2_trirows5.csv.gz").set_index("id"); C["bl"] = rd("step_bl_tri.csv.gz").set_index("id")
    return C


def setup():
    D5.more(); src, it = D5.setup_targets(); d = F.load(BI.CACHE); C = load_rows(); C["src"], C["it"] = src, it
    # K09 の部品に要る形(step_dn5_k40x.k09 と同じ。202+4 行で ck と違い 0 を確かめた作り)
    B = {tf: dict(zip(("o", "h", "l", "c"), d.arr[tf]), end=d.end[tf], atr=np.zeros(len(d.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}
    C["BP"] = (B, {tf: D5.BY.C.pivots(B[tf], D5.BY.C.WING[tf]) for tf in ("H4", "D")})
    return d, C


def back():
    W.mkdir(parents=True, exist_ok=True); got = {}
    for p in (S / "fh").glob("scene_*.pkl"): got.update({i: v["back"] for i, v in pickle.loads(p.read_bytes()).items() if v["back"] is not None})
    M = rd("step_dw7_main.csv.gz"); need = [i for i in M.id[M.形 == "e2"] if i not in got]
    V = L("fo_d65", "step_d65_cols.py"); c = V.Ctx(); _ = c.S
    for i in need:
        x, G, B3 = c.S[i]; got[i] = np.datetime64(V.J.scene(c.d, x, G, B3[i])["r"].after_touch_t, "ns")
    (W / "back.pkl").write_bytes(pickle.dumps(got)); print("戻った足", len(got), "新しく引いた", len(need))


def k27_tri(d, C, r):  # K27
    """線の場面と同じ関数(step_bi_table.k27_cols と step_dn5_k27b.step10)を三角の抜けた辺で呼ぶ。"""
    i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; q = C["bl"].loc[i.replace("_cf", "")]; tf = q.tf; brk = C["dn4"].at[i, "抜けた足"]
    assert brk and brk <= r["入る時刻_utc"][:16] and C["dn4"].at[i, "足"] == tf, (i, brk, tf)
    k = "upper" if sg > 0 else "lower"; end = d.end[tf]; ia, ib = (int(np.searchsorted(end, ns(q[f"{k}_{x}_t"]), "left")) for x in "ab")
    va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"]); ln = (ia, va, ib, (vb - va) / (ib - ia), [])
    s = dict(xl=dict(d=d, tf=tf, sg=sg), e=dict(ln=ln), tf=tf, line_tf=tf, sg=sg, rep=types.SimpleNamespace(type="1"))
    o = BI.k27_cols(d, s, brk); st = KB.step10(d, tf, brk, sg)
    lv = float(va + ln[3] * (d.n_at(tf, ns(brk) - np.timedelta64(5, "m")) - ia))
    m = dict(K27_足=tf, K27_抜けた足=brk, K27_step10=st[3], K27_step10_差pips=st[4], K27_値幅の比=o["k27_squeeze_ratio_10"], K27_値幅が縮んだ=o["k27_squeeze_10"],
             K27_線の向こうに注文=o["k27_stops_other"], K27_注文の山谷の数=o["k27_stops_other_n"], K27_上の足と同じ向き=o["k27_dir_brk"], K27_抜けた辺の値段=round(lv, 3))
    m["K27_main"] = OK if (m["K27_step10"], m["K27_値幅が縮んだ"], m["K27_線の向こうに注文"], m["K27_上の足と同じ向き"]) == (OK,) * 4 else NG
    return m


def k01(C, i):
    why = C["fa"].at[i, "K01_why"] if i in C["fa"].index else ""; a, b = why.count("→ 入る向きに味方"), why.count("→ 入る向きに逆"); src = "理由の文"
    if a + b == 0 and i in C["dl"].index:
        v = [C["dl"].at[i, f"K01_{k}"] for k in ("金利", "中銀", "通貨の強さ", "リスク")]; a, b = v.count("合う"), v.count("逆"); src = "内訳の表"
    return dict(K01_三つ分け="" if a + b == 0 else "味方" if a > b else "同数" if a == b else "逆", K01_味方の数=a if a + b else "", K01_逆の数=b if a + b else "", K01_数の元=src if a + b else "")


def k42(d, C, r, backs):
    i = r["id"]; T_s = r["入る時刻_utc"][:16]; T = ns(T_s); side = r["向き"]; sg = 1 if side == "買い" else -1
    if r["形"] == "c_cf": brk = C["dn4"].at[i, "抜けた足"]; now = C["tri"].at[i, "K42"]   # FO2: 三角も今の抜けの始まり(K27_抜けた足)から
    elif r["形"] == "c": brk = C["dn4"].at[i, "抜けた足"]; now = C["ck"].at[i, "K42"]
    else:
        tg = F.context.targets[C["src"][i]]; key = (T_s, side); prev = tg.get(key); t0 = C["it"].at[i, "time_utc"]
        if T_s != t0: tg[key] = tg[(t0, side)]
        try: brk = str(D5.K40.M.ranked(d, T, tg[key], sg, D5.K40.M.RANK)[0].time_utc)[:16]
        finally:
            if T_s != t0:
                if prev is None: del tg[key]
                else: tg[key] = prev
        now = C["ck"].at[i, "K42"] if i in C["ck"].index else ""
    n5 = d.n_at("M5", T); i0 = d.n_at("M5", ns(brk)) - 1; assert 0 <= i0 < n5, (i, brk)
    bars = I._m5(dict(d=d), i0, n5); got = [d.end["M5"][i0 + k] for k, b in enumerate(bars) if BI.MI.confirm(b, sg)]
    o = dict(K42_数え始めの足=brk, K42_今の答え=now, K42_作り直し=OK if got else NG, K42_確認の足の時刻="", K42_確認から入るまで_時間="", K42_最初の確認の足の時刻="", K42_最初の確認から入るまで_時間="", K42_戻った足=str(backs[i])[:16] if i in backs else "", K42_確認の足は線へ戻った後か="")
    for head, t in (("K42_確認", got[-1] if got else None), ("K42_最初の確認", got[0] if got else None)):
        if t is None: continue
        o[f"{head}の足の時刻"] = str(t)[:16]; o[f"{head}から入るまで_時間"] = round(float((T - t) / np.timedelta64(1, "h")), 2)
    if got: o["K42_確認の足は線へ戻った後か"] = (OK if got[-1] > backs[i] else NG) if i in backs else NA
    return o


def k09(d, C, r):
    i = r["id"]; T_s = r["入る時刻_utc"][:16]; Te = ns(T_s); side = r["向き"]; sg = 1 if side == "買い" else -1; E = float(r["入る値段"])
    k31, b31 = D5.k31_of(d, Te, sg); f = D5.facts(d, Te, sg, k31, b31)
    q = read.pull(d, Te, sg); px, pt, _b, _o = D5.CK.base_point(d, Te, sg, q)
    FT = {i: dict(sg=sg, extreme=None if px is None else float(px), extreme_t=None if pt is None else str(pt), close=f["close"], atr4=f["atr4"], h4_lines=f["h4_lines"], d_lines=f["d_lines"], dwave=f["dwave"])}
    cx = D5.BY.context(*C["BP"], FT, dict(id=i, time_utc=T_s, side=side, K31=k31)); v, got = D5.BY.answer(cx, set("acdef") | {"b"})
    main = C["fa2"].at[i, "K09_main"] if i in C["fa2"].index else ""
    o = dict(K09_今の主=main, K09_作り直し=v, K09_届いた所="", K09_届いた所の値段="", K09_届いた所までの今の距離pips="", **{"K09_距離÷4時間足ATR": ""})
    if main != OK: return o
    wv = read.wave_big(d, "H4", Te); h4band = (float(min(wv["band_lo_px"], wv["band_hi_px"])), float(max(wv["band_lo_px"], wv["band_hi_px"]))) if wv["ok"] else None
    cand = []
    for nm, lv, _ago in got:
        if lv is not None: cand.append((abs(E - lv), nm, f"{lv:.3f}"))
        else:
            band = b31 if "K31" in nm else next(((a, b) for a, b, n_ in f["bands"] if n_ == "日足の戻りの帯"), None)
            if band: cand.append((max(band[0] - E, E - band[1], 0.0), nm, f"{band[0]:.3f}〜{band[1]:.3f}"))
    if not cand and h4band: cand = [(max(h4band[0] - E, E - h4band[1], 0.0), "4時間足の戻りの帯(K31_main で足した○)", f"{h4band[0]:.3f}〜{h4band[1]:.3f}")]
    if cand:
        g, nm, p = min(cand); o.update(K09_届いた所=nm, K09_届いた所の値段=p, K09_届いた所までの今の距離pips=round(100 * g, 1), **{"K09_距離÷4時間足ATR": round(g / f["atr4"], 2)})
    return o


def one(d, C, r, backs):
    o = dict(id=r["id"], 形=r["形"], 組=r["組_合わせ"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"])
    if r["形"] == "e2": o.update(K27_main=C["k27b"].at[r["id"], "K27_line3"], K27_足=C["k27b"].at[r["id"], "足"], K27_抜けた足=C["k27b"].at[r["id"], "抜けた足"],
                                 K27_step10=C["k27b"].at[r["id"], "k27_step10"], K27_step10_差pips=C["k27b"].at[r["id"], "差_pips"], K27_値幅の比=C["k27b"].at[r["id"], "値幅の比"],
                                 K27_値幅が縮んだ=C["k27b"].at[r["id"], "値幅が縮んだ"], K27_線の向こうに注文=C["k27b"].at[r["id"], "線の向こうに注文"], K27_上の足と同じ向き=C["k27b"].at[r["id"], "上の足と同じ向き"])
    else: o.update(k27_tri(d, C, r), K27_三角の前の答え=C["dn4"].at[r["id"], "ためる_a_今の内訳"])
    o.update(k01(C, r["id"])); o.update(k42(d, C, r, backs)); o["K42_main"] = o["K42_作り直し"]; o.update(k09(d, C, r))
    return o


def part(i, n, sec):
    d, C = setup(); backs = pickle.loads((W / "back.pkl").read_bytes()); p = W / f"part_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    R = C["M"].to_dict("records")[i::n]
    for k, r in enumerate(R):
        if r["id"] in done: continue
        if time.time() - T0 > sec: break
        done[r["id"]] = one(d, C, r, backs)
        if k % 40 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(R))


def table():
    got = {}
    for p in W.glob("part_*.pkl"): got.update(pickle.loads(p.read_bytes()))
    M = rd("step_dw7_main.csv.gz"); X = pd.DataFrame([got[i] for i in M.id]).fillna(""); assert len(X) == 2892
    put(X, "step_fo_cols.csv.gz", "手順FO。K27_main(三角も線と同じ4つの材料)と、記録の列 K01・K42・K09。")
    b = rd("step_dn5_k27b.csv.gz").set_index("id"); e = X[X.形 == "e2"]
    print("行", len(X), "| 線の K27_main と k27b の違い", int((e.K27_main.values != b.loc[e.id, "K27_line3"].values).sum()))
    t = X[X.形 != "e2"]
    for (f, g), Y in t.groupby(["形", "組"]):
        a = Y.K27_三角の前の答え == OK
        print(f"三角 {f} {g} {len(Y)}行: 前○{int(a.sum())} → main○{int((Y.K27_main == OK).sum())} | 前○のうち○のまま{int((a & (Y.K27_main == OK)).sum())} ×へ{int((a & (Y.K27_main == NG)).sum())} | 前×→○{int((~a & (Y.K27_main == OK)).sum())}",
              "| 材料×の数", {k[4:]: int((Y[k] == NG).sum()) for k in ("K27_step10", "K27_値幅が縮んだ", "K27_線の向こうに注文", "K27_上の足と同じ向き")})
    print("主の三角で前○の行:")
    for r in t[(t.組 == "主") & (t.K27_三角の前の答え == OK)].to_dict("records"):
        print("  ", r["id"], "→", r["K27_main"], "step10", r["K27_step10"], "比", r["K27_値幅が縮んだ"], "注文", r["K27_線の向こうに注文"], "上", r["K27_上の足と同じ向き"])
    for g in ("主", "重ね"):
        Y = X[X.組 == g]
        print(g, len(Y), "K01", Y.K01_三つ分け.value_counts().to_dict(), "| K42 今の答えと作り直しの違い", int(((Y.K42_今の答え != "") & (Y.K42_今の答え != Y.K42_作り直し)).sum()),
              "戻った後", Y.K42_確認の足は線へ戻った後か.value_counts().to_dict(), "| 時間まん中", round(float(pd.to_numeric(Y.K42_確認から入るまで_時間, errors="coerce").median()), 2), "24h超", int((pd.to_numeric(Y.K42_確認から入るまで_時間, errors="coerce") > 24).sum()))
        d_ = pd.to_numeric(Y.K09_届いた所までの今の距離pips, errors="coerce"); a_ = pd.to_numeric(Y["K09_距離÷4時間足ATR"], errors="coerce")
        print("   K09 主○", int((Y.K09_今の主 == OK).sum()), "距離あり", int(d_.notna().sum()), "まん中", round(float(d_.median()), 1), "pips", round(float(a_.median()), 2), "ATR | 1ATRより遠い", int((a_ > 1).sum()),
              "| K31_mainで足した○", int(Y.K09_届いた所.str.contains("K31_main").sum()), "| K09 作り直し×で主○", int(((Y.K09_今の主 == OK) & (Y.K09_作り直し != OK)).sum()))


def check(i_, n_, sec):
    """三角 c_cf の主・重ね 88 行を別の書き方で(上の足と同じ向きだけは同じ関数を呼び直す)。"""
    d, C = setup(); X = rd("step_fo_cols.csv.gz"); Y = X[(X.形 == "c_cf") & X.組.isin(["主", "重ね"])]
    p = W / f"check_{i_}.pkl"; D = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in Y.iloc[i_::n_].to_dict("records"):
        if r["id"] in D: continue
        if time.time() - T0 > sec: break
        sg = 1 if r["向き"] == "買い" else -1; q = C["bl"].loc[r["id"][:-3]]; tf = q.tf; _, h, l, _ = d.arr[tf]; end = d.end[tf]
        cut = ns(r["K27_抜けた足"]) - np.timedelta64(5, "m"); ref = int((end <= cut).sum())
        old = [(float(h[j]), float(l[j])) for j in range(ref - 20, ref - 10)]; new = [(float(h[j]), float(l[j])) for j in range(ref - 10, ref)]
        st = (min(x[1] for x in new) > min(x[1] for x in old)) if sg > 0 else (max(x[0] for x in new) < max(x[0] for x in old))
        sq = (max(x[0] for x in new) - min(x[1] for x in new)) < (max(x[0] for x in old) - min(x[1] for x in old))
        k = "upper" if sg > 0 else "lower"; ta, tb = ns(q[f"{k}_a_t"]), ns(q[f"{k}_b_t"]); ia, ib = int((end < ta).sum()), int((end < tb).sum())
        va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"]); line = va + (vb - va) * (ref - ia) / (ib - ia); A = read.atr_i(d, tf, ref - 1 - d.off.get(tf, 0))
        px = h if sg > 0 else l; w = read.WING[tf]; others = []
        for j in range(ref - 100, ref - w):
            side = px[j - w:j].tolist(); right = px[j + 1:j + w + 1].tolist()
            eq = tf in ("M5", "M15")                                   # read.pivots: 5分・15分は両隣2本、同じ値は両方
            peak = (px[j] > max(side) or (eq and px[j] >= max(side))) and px[j] >= max(right) if sg > 0 else (px[j] < min(side) or (eq and px[j] <= min(side))) and px[j] <= min(right)
            if peak and abs(float(px[j]) - line) <= .5 * A + 1e-6 and j not in (ia, ib): others.append(j)
        up = D5.BI.BH.bar_cols(d, ns(r["K27_抜けた足"]), sg)["K08_strict_fs"]
        mine = (OK if st else NG, OK if sq else NG, OK if others else NG, up); table_ = (r["K27_step10"], r["K27_値幅が縮んだ"], r["K27_線の向こうに注文"], r["K27_上の足と同じ向き"])
        D[r["id"]] = mine == table_ and r["K27_main"] == (OK if mine == (OK,) * 4 else NG); p.write_bytes(pickle.dumps(D))
        if not D[r["id"]]: print("違う", r["id"], mine, table_, len(others), r["K27_注文の山谷の数"])
    print("別の書き方 分け", i_, len(D), "/", len(Y.iloc[i_::n_]), "違い", sum(not v for v in D.values()))


def cut_sample():
    X = rd("step_fo_cols.csv.gz"); R = np.random.RandomState(20270130)
    tri = X[(X.形 != "e2")]; line = X[(X.形 == "e2") & X.組.isin(["主", "重ね"])]
    return pd.concat([tri.iloc[np.sort(R.choice(len(tri), 10, replace=False))], line.iloc[np.sort(R.choice(len(line), 20, replace=False))]])


def cut(i_, n_, sec):
    """入る時刻より後の1分足を消して作り直し、全部の列が同じかを見る。"""
    d, C = setup(); backs = pickle.loads((W / "back.pkl").read_bytes()); B2 = L("fo_b2", "step_bi2_table.py"); m1, _c = B2.S.load(B2.CACHE)
    p = W / f"cut_{i_}.pkl"; D = pickle.loads(p.read_bytes()) if p.exists() else {}; M = C["M"].set_index("id"); Y = cut_sample().iloc[i_::n_]
    for i in Y.id:
        if i in D: continue
        if time.time() - T0 > sec: break
        r = dict(M.loc[i], id=i); T = pd.Timestamp(r["入る時刻_utc"]); d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        B = {tf: dict(zip(("o", "h", "l", "c"), d2.arr[tf]), end=d2.end[tf], atr=np.zeros(len(d2.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}
        C2 = dict(C, BP=(B, {tf: D5.BY.C.pivots(B[tf], D5.BY.C.WING[tf]) for tf in ("H4", "D")}))
        a, b = one(d, C, r, backs), one(d2, C2, r, backs)
        diff = {k: (a[k], b.get(k)) for k in a if str(a[k]) != str(b.get(k))}; D[i] = not diff; p.write_bytes(pickle.dumps(D))
        if diff: print("違う", i, diff)
    print("後を消す試し 分け", i_, len(D), "/", len(Y), "違い", sum(not v for v in D.values()))


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "back": back()
    elif a in ("part", "check", "cut"): dict(part=part, check=check, cut=cut)[a](int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    elif a == "table": table()
    else: L("fo_x", "step_fo_pic.py").__dict__[a](sys.modules[__name__])
