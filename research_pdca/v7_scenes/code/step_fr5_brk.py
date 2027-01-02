"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR5: 線の場面の「抜けた足」を、抜けの始まり(線の外で閉じ続けた一番前の足)にした時の K42・K27。
抜けの始まり(主): K27_抜けた足 から後ろへたどり、終値が線の反対側へ帯の幅(max(0.25×入る時の5分足ATR, 1pip)。K24 と同じ)より深く入った最後の足を見つけ、その後で終値が線の外(0 より外)になった最初の足。
首・斜めは 2 つ目の山谷(端)の足、水平は元の山谷の足、三角は線が引けた時(found_t)より前へ行かない。幅なし(外で続く限り)の始まりは比べる列。線の場面も三角も同じ。
元の表は変えない。勝ち負けは読まない。入る時刻より後の足は使わない。
python3 -B step_fr5_brk.py part I N 秒 / table / k24tri / k24line / extra"""
import hashlib, importlib.util, pickle, sys, time, gzip
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fr5"); W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


FO = L("fr5_fo", "step_fo_cols.py")
np, pd, rd, read, I, BI, F, D5, KB = FO.np, FO.pd, FO.rd, FO.read, FO.I, FO.BI, FO.F, FO.D5, FO.KB
OK, NG = "○", "×"; ns = lambda s: np.datetime64(s, "ns")
SC = sys.modules.get("v7scenes") or L("v7scenes", "scenes.py")
EPS = 1e-9


def setup():
    D5.more(); src, it = D5.setup_targets(); d = F.load(BI.CACHE)
    M = rd("step_dw7_main.csv.gz"); TR = FO.load_rows(); CK = L("fr5_ck", "step_cc_k24.py"); mm = CK.V.minutes(); assert str(mm.t.max()) < "2024-02-01"; BARS = CK.bars(mm)
    sl = pd.concat([rd(f"scene_lines_{p}.csv") for p in ("halfyear", "2y_extra")]).drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
    k27 = rd("step_dn5_k27b.csv.gz").set_index("id"); fo = rd("step_fo_cols.csv.gz").set_index("id")
    return dict(d=d, src=src, it=it, M=M, sl=sl, k27=k27, fo=fo, ck=rd("step_ck_items.csv.gz").set_index("id"), TR=TR, BARS=BARS, D=L("fr5_db", "step_db_tri.py"), tri5=rd("step_cx2_trirows5.csv.gz").set_index("id"))


def line_of(C, i):
    """-> (種類, 線の足, f(5分足の番号)->線の値, b_t の足の番号, 表の line_px, 行)"""
    d = C["d"]; x = C["it"].loc[i]; q = C["sl"].loc[(x.time_utc, x.side, x.rep_line_id)]; tf = q.tf; typ = str(q["type"]); ib = SC.pivot_i(d, tf, q.b_t[:16]); px = float(q.line_px)
    if typ != "1": return typ, tf, (lambda k: px), ib, px, q
    ia = SC.pivot_i(d, tf, q.a_t[:16]); av = float(q.a_px); slope = (float(q.b_px) - av) / (ib - ia)
    return typ, tf, (lambda k: av + slope * (SC.line_m(d, tf, k + 1) - ia)), ib, px, q


def band(C, atf, T):
    """K24 と同じ帯の幅(step_cz_k24s / step_fp3 の式): その線の足の ATR×0.25(水平は 5 分足、三角は三角の足)か 1 pip の大きい方。"""
    z = C["BARS"][atf]; return max(0.25 * float(z["w"][int((z["end"] <= T).sum()) - 1]), 0.01)


def walk(d, f, brk, sg, lo, w, T):
    """brk = K27_抜けた足。lo = これより前の足は見ない。f = 5分足の番号 -> 線の値。"""
    e = d.end["M5"]; c = d.arr["M5"][3]; j = int(np.searchsorted(e, ns(brk))); assert str(e[j])[:16] == brk[:16] and e[j] <= T, brk
    over = lambda k: sg * (float(c[k]) - f(k)); out = over(j) > EPS
    # 幅なし(比べる列)
    s0 = j
    while out and s0 - 1 >= lo and over(s0 - 1) > EPS: s0 -= 1
    # 主: 帯より深く戻った最後の足の後で、最初に外で閉じた足
    k = j
    while k - 1 >= lo and not over(k - 1) < -w - EPS: k -= 1
    deep = k - 1 >= lo
    s = next((q for q in range(k, j + 1) if over(q) > EPS), j)
    return dict(j=j, s=s, s0=s0, out=bool(out), deep=bool(deep), w=w, line=float(f(s)))


def tri_line(C, i, sg):
    d = C["d"]; D = C["D"]; base = C["tri5"].at[i, "元のid"] if i.endswith("_cf") else i; y = C["TR"]["bl"].loc[base]; ln = D.line(d, y, "upper" if sg > 0 else "lower")
    return y, (lambda k: float(D.at(ln, d.n_at(y.tf, D.CY.read.prev5(d, k)))))


def tri_lo(C, i, sg, brk):
    """三角の下限(決め 38 と同じ。step_fs11.z0): 線の後ろの点の足から。前の抜けた足がそれより前ならそちら。線が引けた時(found_t)は見ない。"""
    d = C["d"]; y, _f = tri_line(C, i, sg); ib = C["D"].line(d, y, "upper" if sg > 0 else "lower")[2]
    return min(int(np.searchsorted(d.end["M5"], ns(brk))), int(np.searchsorted(d.end["M5"], d.end[y.tf][ib - 1], "right")))


def start_of(C, r, brk, sg, T):
    d = C["d"]; e = d.end["M5"]; i = r["id"]
    if r["形"] == "e2":
        typ, tf, f, ib, px, _q = line_of(C, i); lo = int(np.searchsorted(e, d.end[tf][ib - 1], "right")); diff = abs(f(int(np.searchsorted(e, ns(brk)))) - px)
        kind = {"1": "斜め", "2": "首", "3": "首", "4": "水平"}[typ]; atf = "M5" if typ == "4" else tf
    else:
        y, f = tri_line(C, i, sg); tf = y.tf; lo = tri_lo(C, i, sg, brk); diff = 0.0; kind = "三角"; atf = tf
    w = band(C, atf, T); p = walk(d, f, brk, sg, lo, w, T); p.update(kind=kind, tf=tf, diff_px=diff, lo=lo, f=f,
                                           add_03=bool(any(sg * (float(d.arr["M5"][3][k]) - f(k)) >= .3 * d.X["atr"]["M5"][k] - EPS for k in range(p["s"], p["j"]))))
    return p


def k42(C, s, T, sg):  # K42
    d = C["d"]; n5 = d.n_at("M5", T); bars = I._m5(dict(d=d), s, n5); got = [d.end["M5"][s + k] for k, b in enumerate(bars) if BI.MI.confirm(b, sg)]
    return OK if got else NG, str(got[-1])[:16] if got else ""


def k27(C, i, r, start, old):  # K27
    """値幅の比・step10・上の足は毎回この場で数える。注文は線の足の本数(ref)が前と同じなら同じ物。違う行と、見本(id の sha256 が 00〜0c で始まる)は step_bi_table.k27_cols で引き直す。"""
    d = C["d"]; x = C["it"].loc[i]; sg = 1 if r["向き"] == "買い" else -1; tf = C["k27"].at[i, "足"]; st = KB.step10(d, tf, start, sg)
    ref, ref0 = (d.n_at(tf, ns(t) - np.timedelta64(5, "m")) for t in (start, old)); h, l = d.arr[tf][1], d.arr[tf][2]
    wid = lambda a, b: float(h[a:b].max() - l[a:b].min()); ratio = round(wid(ref - 10, ref) / wid(ref - 20, ref - 10), 3)
    up = BI.BH.bar_cols(d, ns(start), sg)["K08_strict_fs"]; full = ref != ref0 or hashlib.sha256(i.encode()).hexdigest()[:2] < "0d"
    if full:
        s = BI.setup(d, dict(src=C["src"][i], time_utc=x.time_utc, side=x.side)); o = BI.k27_cols(d, s, start)
        assert s["line_tf"] == tf and o["k27_squeeze_ratio_10"] == ratio and o["k27_dir_brk"] == up, (i, s["line_tf"], tf, o["k27_squeeze_ratio_10"], ratio)
        order = o["k27_stops_other"]
    else: order = C["k27"].at[i, "線の向こうに注文"]
    return dict(比=str(ratio), 縮=OK if ratio < 1 else NG, step10=st[3], 注文=order, 上=up, 引き直し=OK if full else NG)


def one(C, r):
    d = C["d"]; i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); e2 = r["形"] == "e2"
    old = (C["k27"].at[i, "抜けた足"] if e2 else C["TR"]["dn4"].at[i, "抜けた足"])[:16]
    p = start_of(C, r, old, sg, T); at = lambda k: str(d.end["M5"][k])[:16]; start = at(p["s"])
    a, cat = k42(C, p["s"], T, sg)
    if e2:
        b = k27(C, i, r, start, old); ord_old, up_old = C["k27"].at[i, "線の向こうに注文"], C["k27"].at[i, "上の足と同じ向き"]
        box = OK if (b["step10"], b["縮"], ord_old, up_old) == (OK,) * 4 else NG; k27tf = C["k27"].at[i, "足"]
    else:
        dn = C["TR"]["dn4"]; now = dn.at[i, "抜けた足"]; dn.at[i, "抜けた足"] = start
        try: m = FO.k27_tri(d, C["TR"], r)
        finally: dn.at[i, "抜けた足"] = now
        b = dict(比=str(m["K27_値幅の比"]), 縮=m["K27_値幅が縮んだ"], step10=m["K27_step10"], 注文=m["K27_線の向こうに注文"], 上=m["K27_上の足と同じ向き"], 引き直し=OK); box = ""; k27tf = m["K27_足"]
    o_, h_, l_, c_ = (float(d.arr["M5"][k][p["s"]]) for k in range(4))
    new27 = OK if (b["step10"], b["縮"], b["注文"], b["上"]) == (OK,) * 4 else NG  # K27
    return {"id": i, "形": r["形"], "組": r["組_合わせ"], "向き": r["向き"], "線の種類": p["kind"], "線の足": p["tf"], "K27の足": k27tf, "帯の幅_pips": round(100 * p["w"], 1),
            "前の抜けた足": old, "前の決まり(幅なし)の始まり": at(p["s0"]), "抜けの始まり": start, "前に外で閉じた本数": p["j"] - p["s"], "前の抜けた足が線の外": OK if p["out"] else NG,
            "帯より深く戻った足がある": OK if p["deep"] else NG, "始まりの足の線の値": round(p["line"], 3), "始まりの足の実体÷普段の幅": round(abs(c_ - o_) / float(d.X["atr"]["M5"][p["s"]]), 2),
            "K42_main": a, "K42_確認の足の時刻": cat, "K27_値幅の比": b["比"], "K27_値幅が縮んだ": b["縮"], "K27_step10": b["step10"], "K27_線の向こうに注文": b["注文"], "K27_上の足と同じ向き": b["上"],
            "K27_main": new27, "K27_main_箱だけ動かす": box, "前の_K42_main": C["fo"].at[i, "K42_main"], "前の_K27_main": C["ck"].at[i, "K27"] if r["形"] == "c" else C["fo"].at[i, "K27_main"], "K27_注文を引き直した": b["引き直し"],
            "_diff": p["diff_px"], "_add03": p["add_03"]}


def part(i, n, sec=50.):
    C = setup(); p = W / f"part_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    R = C["M"].to_dict("records")[i::n]
    for k, r in enumerate(R):
        if r["id"] in done: continue
        if time.time() - T0 > sec: break
        done[r["id"]] = one(C, r)
        if len(done) % 25 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(R), flush=True)


def reband():
    """帯の幅を直した後: 始まりが変わる行だけ引き直し、幅の列は全行入れ直す。"""
    C = setup(); p = W / "part_0.pkl"; done = pickle.loads(p.read_bytes()); M = C["M"].set_index("id", drop=False); n = []; st = []
    for i, x in done.items():
        r = M.loc[i].to_dict(); sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); q = start_of(C, r, x["前の抜けた足"], sg, T)
        new = str(C["d"].end["M5"][q["s"]])[:16]; x["帯の幅_pips"] = round(100 * q["w"], 1); x["帯より深く戻った足がある"] = OK if q["deep"] else NG
        if new != x["抜けの始まり"]: st.append(i)
    p.write_bytes(pickle.dumps(done)); print("始まりが変わる", len(st), st)
    old = {i: done[i]["K42_main"] for i in st}; old27 = {i: done[i]["K27_main"] for i in st}
    for i in st: done[i] = one(C, M.loc[i].to_dict()); p.write_bytes(pickle.dumps(done))
    print("K42 が変わる", [(i, old[i], done[i]["K42_main"]) for i in st if old[i] != done[i]["K42_main"]]); print("K27 が変わる", [(i, old27[i], done[i]["K27_main"]) for i in st if old27[i] != done[i]["K27_main"]])


def table():
    got = {}
    for p in W.glob("part_*.pkl"): got.update(pickle.loads(p.read_bytes()))
    X = pd.DataFrame(got.values()).sort_values("id"); assert len(X) == 2892, len(X)
    start, prev, w0 = X["抜けの始まり"], X["前の抜けた足"], X["前の決まり(幅なし)の始まり"]
    print("線の値のずれ>0.3pips", int((X._diff > .003).sum()), "| 前の抜けた足が線の外でない", int((X["前の抜けた足が線の外"] == NG).sum()), "| 帯より深い戻りが無く下限まで見た", int((X["帯より深く戻った足がある"] == NG).sum()))
    same = X[start == prev]
    print("始まり=前の抜けた足", len(same), "行 K42 違い", int((same.K42_main != same["前の_K42_main"]).sum()), "K27 違い", int((same.K27_main != same["前の_K27_main"]).sum()),
          "| 幅なしと違う行", int((start != w0).sum()))
    X["g"] = X["形"].map(lambda v: "線" if v == "e2" else "三角" + v)
    for (f, g), a in X.groupby(["g", "組"]):
        for t, q in a.groupby("線の種類"):
            m = q[q["抜けの始まり"] != q["前の抜けた足"]]
            ch = lambda c, old, x, y: int(((m[old] == x) & (m[c] == y)).sum())
            print(f, g, t, f"全{len(q)} 始まりが前 {len(m)} (幅なしと違う {int((q['抜けの始まり'] != q['前の決まり(幅なし)の始まり']).sum())}) | K42 ×→○ {ch('K42_main', '前の_K42_main', NG, OK)} ○→× {ch('K42_main', '前の_K42_main', OK, NG)}"
                  f" | K27 ×→○ {ch('K27_main', '前の_K27_main', NG, OK)} ○→× {ch('K27_main', '前の_K27_main', OK, NG)}")
    m = X[(X["組"] == "主") & (X["形"] == "e2") & (start != prev)]
    print("線の主で始まりが前", len(m), "うち足した足が 0.3ATR 以上(K28 の決めた足が前へ動く上限)", int(m._add03.sum()), "本数", m["前に外で閉じた本数"].describe()[["50%", "max"]].to_dict())
    head = "# 実験・観測専用。勝ち負けは読んでいない。手順FR5。抜けの始まり=帯の幅より深く戻った最後の足の後で最初に外で閉じた足。前の決まり(幅なし)は比べる列。元の表は変えていない。\n"
    (H / "tables/step_fr5_brk.csv.gz").write_bytes(gzip.compress((head + X.drop(columns=["_diff", "_add03", "g"]).to_csv(index=False)).encode(), mtime=0))


def check():
    """始まりを別の書き方(配列)で出し直して表と比べる。"""
    C = setup(); d = C["d"]; T_ = rd("step_fr5_brk.csv.gz").set_index("id"); e = d.end["M5"]; c = d.arr["M5"][3]; bad = []; far = {}
    for r in C["M"].to_dict("records"):
        i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); j = int(np.searchsorted(e, ns(T_.at[i, "前の抜けた足"])))
        if r["形"] == "e2":
            _t, tf, f, ib, _px, _q = line_of(C, i); lo = int(np.searchsorted(e, d.end[tf][ib - 1], "right")); w = band(C, "M5" if _t == "4" else tf, T)
        else:
            y, f = tri_line(C, i, sg); lo = tri_lo(C, i, sg, T_.at[i, "前の抜けた足"]); w = band(C, y.tf, T)
        over = sg * (c[lo:j + 1] - np.array([f(k) for k in range(lo, j + 1)])); deep = np.flatnonzero(over < -w - EPS); k = int(deep[-1]) + 1 if len(deep) else 0
        s = lo + k + int(np.argmax(over[k:] > EPS))
        if str(e[s])[:16] != T_.at[i, "抜けの始まり"]: bad.append((i, str(e[s])[:16], T_.at[i, "抜けの始まり"]))
        if j - s > 48: far[i] = dict(前=j - s, 内で閉じた本数=int((over[s - lo:] <= EPS).sum()), 一番深い戻り_pips=round(float(-100 * over[s - lo:].min()), 1), 帯_pips=round(100 * w, 1))
    print("始まりの別の書き方", len(C["M"]), "行 違い", len(bad), bad[:5]); print("48 本より前へ行く行", far)


def k24line():
    """線の K24: 決めた足(0.3ATR。step_cc_k24 の式)を新しい始まりから出し直し、step_fd_cols の K24_dec_t と比べる。違う行だけ後で引き直す。"""
    C = setup(); d = C["d"]; T_ = rd("step_fr5_brk.csv.gz").set_index("id"); fd = rd("step_fd_cols.csv.gz").set_index("id"); B = C["B5"]; e = B["end"]; c = B["c"]; w = B["w"]
    diff = []; n_ = 0
    for r in C["M"][C["M"].形 == "e2"].to_dict("records"):
        i = r["id"]
        if i not in fd.index or not fd.at[i, "K24_dec_t"] or T_.at[i, "抜けの始まり"] == T_.at[i, "前の抜けた足"]: continue
        n_ += 1; sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); n = int((e <= T).sum()); _y, _tf, f, _ib, _px, _q = line_of(C, i)
        dist = lambda j: sg * (float(c[j]) - f(int(np.searchsorted(d.end["M5"], e[j])))); k = int(np.searchsorted(e, ns(T_.at[i, "抜けの始まり"]))); reach = None; dec = None
        while k < n and dist(k) > 0:
            if dist(k) >= .3 * float(w[k]) - EPS:
                reach = k
                if k + 1 < n and sg * (c[k + 1] - c[k]) > EPS: dec = k; break
            k += 1
        dec = dec if dec is not None else reach if reach is not None else k - 1
        old = int(np.searchsorted(e, ns(fd.at[i, "K24_dec_t"])))
        if dec != old and str(e[dec])[:16] < fd.at[i, "K24_dec_t"]: diff.append((i, T_.at[i, "組"], str(e[dec])[:16], fd.at[i, "K24_dec_t"], fd.at[i, "K24_main"]))
    print("線の K24: 始まりが前で決めた足がある行", n_, "決めた足が前へ動く行", len(diff), "主", sum(x[1] == "主" for x in diff), diff[:6])
    (W / "k24line.pkl").write_bytes(pickle.dumps(diff))


def k24line2(sec=50.):
    """線の K24・K41: 決めた足だけ新しい始まりの物にして step_fd_cols の k24・k41 を引き直す(after = 新しい決めた足 − 今の決めた足)。表 step_fd_cols と比べる。"""
    FD = L("fr5_fd", "step_fd_cols.py"); diff = pickle.loads((W / "k24line.pkl").read_bytes()); fd = rd("step_fd_cols.csv.gz").set_index("id"); g = rd("step_fg_k40.csv.gz").set_index("id")
    prev = rd("step_cz_k24t.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz").set_index("id"); p = W / "k24line2.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    J = FD.judge_new(); D = L("fr5_db2", "step_db_tri.py"); _m1, _c, d = D.A.load(); bars = FD.Bars(d); end = J.b5["end"]
    for i, grp, new_t, old_t, ans_old in diff:
        if i in done: continue
        if time.time() - T0 > sec: break
        try:
            r = M.loc[i]; T_s = r["入る時刻_utc"][:16]; sg = 1 if r["向き"] == "買い" else -1
            f = FD.T.one(J, i, T_s)["_o"]["_o"]; new = int(np.searchsorted(end, ns(new_t))); assert str(end[new])[:16] == new_t
            y = FD.k24(J, i, T_s, prev.loc[i], after=new - f["_dec"]); assert y["K24_dec_t"] == new_t
            k = bars.k41(sg, T_s, g.at[i, "K40_side"], g.at[i, "足の時刻"], g.at[i, "足の分足"], y["K24_main"], y["K24_start_t"])
            done[i] = (grp, str(end[f["_dec"]])[:16] == old_t, fd.at[i, "K24_main"], y["K24_main"], fd.at[i, "K41_main"], k["K41_main"])
        except Exception as ex: done[i] = (grp, None, "失敗", f"{type(ex).__name__}: {str(ex)[:100]}", "", "")
        if len(done) % 20 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); v = {i: x for i, x in done.items() if x[2] != "失敗"}
    print("引いた", len(done), "/", len(diff), "失敗", len(done) - len(v), "今の決めた足が表と違う", sum(not x[1] for x in v.values()))
    for name, a, b in (("K24", 2, 3), ("K41", 4, 5)):
        q = [(i, x[a], x[b]) for i, x in v.items() if x[a] != x[b]]; cnt = {}
        for i, x, y in q: cnt[(done[i][0], x, y)] = cnt.get((done[i][0], x, y), 0) + 1
        print("線", name, "答えが変わる", len(q), cnt, q[:5])
    for i, x in done.items():
        if x[2] == "失敗": print("失敗例", i, x[3]); break


def k24tri(sec=50.):
    """三角: step_fp3.Tri の作りで、抜けの始まりだけ差し替えて K24・K41。表 step_fp3_tri と比べる。"""
    import inspect
    P = L("fr5_p3", "step_fp3.py"); E = P.Tri(); T_ = rd("step_fr5_brk.csv.gz").set_index("id"); old = rd("step_fp3_tri.csv.gz").set_index("id")
    src = inspect.getsource(type(E.C).k24); a = [x for x in src.splitlines() if x.strip().startswith("assert sg * (b[\"c\"][brk]")]; assert len(a) == 1
    import textwrap
    ns_ = dict(type(E.C).k24.__globals__); exec(textwrap.dedent(src.replace(a[0], "")), ns_); type(E.C).k24 = ns_["k24"]          # 「前の足は線の内」は幅なしの決まりの確かめなので外す
    p = W / "k24tri.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    ids = [i for i in E.M.index if T_.at[i, "抜けの始まり"] != T_.at[i, "前の抜けた足"]]
    for i in ids:
        if i in done: continue
        if time.time() - T0 > sec: break
        s = T_.at[i, "抜けの始まり"]; E.fo.at[i, "K27_抜けた足"] = s
        if E.M.at[i, "形"] == "c_cf": E.tri5.at[i, "今の抜けの始まり"] = s
        try: y = E.one(i); done[i] = (y["K24_main"], y["K41_main"], y["K24_bar_t"])
        except Exception as ex: done[i] = ("失敗", f"{type(ex).__name__}: {str(ex)[:100]}", "")
        p.write_bytes(pickle.dumps(done))
    v = {i: x for i, x in done.items() if x[0] != "失敗"}
    for k, col in ((0, "K24_main"), (1, "K41_main")):
        q = [(i, old.at[i, col], x[k]) for i, x in v.items() if old.at[i, col] != x[k]]
        print("三角", col, "始まりが変わる", len(ids), "引いた", len(done), "失敗", len(done) - len(v), "答えが変わる", len(q), "主", sum(T_.at[i, "組"] == "主" for i, *_ in q), q[:6])
    for i, x in done.items():
        if x[0] == "失敗": print("失敗", i, x[1]); break


def extra(sec=50):
    """K20: 抜けた足を始まりにした時の答え(step_dq2_k20 の線の作りを、抜けた足だけ差し替えて)。"""
    A = L("fr5_k20", "step_dq2_k20.py"); X = A.C(); T = rd("step_fr5_brk.csv.gz").set_index("id"); p = W / "k20.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; base = X.scene
    ids = [i for i in T.index[(T.抜けの始まり != T.前の抜けた足) & T.組.isin(["主", "重ね"]) & (T.形 == "e2")] if i in X.main.index]; same_ref = 0; todo = []
    for i in ids:
        tf, up, brk = base(i); a, b = (X.d.n_at(tf, t - np.timedelta64(5, "m")) for t in (brk, ns(T.at[i, "抜けの始まり"])))
        if a == b: same_ref += 1
        else: todo.append(i)
    for i in todo:
        if i in done: continue
        if time.time() - T0 > sec: break
        r = []
        for brk in (None, ns(T.at[i, "抜けの始まり"])):
            X.scene = base if brk is None else (lambda j, brk=brk: (*base(j)[:2], brk))
            z, _m = X.cands(i); r.append(NG if any(q["why_tf"] and q["near"] for q in z) else OK)
        done[i] = r; p.write_bytes(pickle.dumps(done))
    X.scene = base; v = list(done.values())
    print("K20: 始まりが前の主・重ね", len(ids), "線の足で本数が同じ(答え同じ)", same_ref, "引き直し", len(done), "/", len(todo), "答えが変わる", sum(a != b for a, b in v),
          "うち主", sum(a != b and T.at[i, "組"] == "主" for i, (a, b) in done.items()))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "part": part(int(a[1]), int(a[2]), float(a[3]) if len(a) > 3 else 50)
    elif a[0] == "table": table()
    elif a[0] == "reband": reband()
    elif a[0] == "k24line": k24line()
    elif a[0] == "check": check()
    elif a[0] == "k24line2": k24line2(float(a[1]))
    elif a[0] == "k24tri": k24tri(float(a[1]) if len(a) > 1 else 50)
    else: extra()
