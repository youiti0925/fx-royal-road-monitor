"""実験。観測専用 / READY通知不可 / 売買未使用。手順CA: 入る形1回=1行の表 step_ca_entry.csv.gz と対応表 step_ca_map.csv。
主の e2 2,377 + 三角 397。行は減らさない。止める条件は足さない。勝ち負け・損益は読まない。降りる合図の時刻は入れない。
足から計算する列は入る時刻より前の足だけ。
python3 -B step_ca_build.py part i n / merge / cut i n / check"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp0 = importlib.util.spec_from_file_location("v7cabl", HERE / "code/step_bl_table.py"); BL = importlib.util.module_from_spec(sp0); sp0.loader.exec_module(BL)
sp = importlib.util.spec_from_file_location("v7cak", HERE / "code/step_bk4_keypoints.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
np, pd, TAB, NS, MIN, A, read = K.np, K.pd, K.TAB, K.NS, K.MIN, K.A, K.A.read
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ca")
TABLE, MAP = TAB / "step_ca_entry.csv.gz", TAB / "step_ca_map.csv"
yn = lambda v: "○" if v else "×"
rd = K.read


def inputs():
    t = lambda f: rd(f).set_index("id", drop=False)
    return dict(main=t("step_bp_main.csv"), e2=t("step_bj_e2.csv.gz"), bt=t("step_bt_tri.csv.gz"), bl=t("step_bl_tri.csv.gz"),
                rb=t("step_bw_rebuild.csv.gz"), fx=t("step_bw_fix.csv.gz"), k5=t("step_bk5_points.csv.gz"), k4=t("step_bk4_points.csv.gz"))


def targets(I):
    return [("e2", i) for i in I["main"][I["main"]["形"] == "e2"].index] + [("三角", i) for i in I["bt"].index]


def m1_arrays(m1):
    return dict(t=m1.t.values.astype("datetime64[ns]"), o=m1.BidOpen.values.astype(float), h=m1.BidHigh.values.astype(float), l=m1.BidLow.values.astype(float), c=m1.BidClose.values.astype(float))


def j5_col(d, m, sg, Te, brk, jt, which):
    """step_bj_table.signs の j5・j5b と同じ式。-> (今の式の ○×, 比, 直した ○×, 直した比)。直し = 高値の足の中で高値より前の値段を戻しに数えない。"""
    end5 = d.end["M5"]; n = int(np.searchsorted(end5, Te, "right")); _o, H, L, _c = d.arr["M5"]
    ib = int(np.searchsorted(end5, brk, "left")); bad = ("分からない", "", "分からない", "")
    if not (ib < n and end5[ib] == brk): return bad
    x = (L if sg > 0 else H) * sg; hi = (H if sg > 0 else L) * sg
    p = next((p for p in range(min(ib - 1, n - 3), max(ib - 2000, 2), -1) if x[p] < x[p - 1] and x[p] < x[p - 2] and x[p] <= x[p + 1] and x[p] <= x[p + 2]), None)
    if p is None: return bad
    last = max(min(jt, n - 1), ib) if which == "j5" else ib
    a = p + int(np.argmax(hi[p:last + 1])); rise = float(hi[a] - x[p])
    if rise <= 1e-9: return bad
    now = float(hi[a] - x[a:n].min()) / rise
    i0, i1 = np.searchsorted(m["t"], [end5[a] - 5 * MIN, end5[a]])
    mh, ml, mc = (m["h"][i0:i1], m["l"][i0:i1], m["c"][i0:i1]) if sg > 0 else (-m["l"][i0:i1], -m["h"][i0:i1], -m["c"][i0:i1])
    k = int(np.argmax(mh)); after = [mc[k]] + list(ml[k + 1:]) + list(x[a + 1:n])
    fix = float(max(hi[a] - min(after), 0.0)) / rise
    return yn(now < .5), round(now, 2), yn(fix < .5), round(fix, 2)


def row(d, m, I, rows, kind, i):
    e5 = d.end["M5"]; c5 = d.arr["M5"][3]; tri = kind == "三角"
    main = I["main"]
    if not tri:
        x, r = rows[i]; e = I["e2"].loc[i]; q = main.loc[i]; sg = 1 if q.side == "買い" else -1
        Te = NS(e.e2_t); brk = NS(r.time_utc); TS = NS(x.time_utc)
        _k, line, _s = K.row_line(d, TS, r, sg)
        tf = r.tf; W = read.WING[tf]; piv = int(np.searchsorted(d.end[tf], NS(r.a_t if r.type == "4" else r.b_t), "left"))
        known = d.end[tf][piv + W]; kn = int(np.searchsorted(e5, known, "right")) - 1
        ib = int(np.searchsorted(e5, brk, "left")); lkind = K.kind_of(r); jt = int(np.searchsorted(e5, NS(r.after_touch_t), "left"))
    else:
        t = I["bt"].loc[i]; y = I["bl"].loc[i]; sg = 1 if t.side == "買い" else -1
        Te = NS(t.entry_t); brk = NS(t.brk_t); known = NS(y.found_t); tf = y.tf; end = d.end[tf]; tag = "upper" if sg > 0 else "lower"
        ia, ib_ = (int(np.searchsorted(end, NS(y[f"{tag}_{k}_t"]), "left")) for k in "ab"); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib_, (pb - pa) / (ib_ - ia))
        line = lambda j: float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, j))))
        kn = int(np.searchsorted(e5, known, "right")) - 1; ib = int(np.searchsorted(e5, brk, "left")); lkind = "三角"; jt = ib
    beyond = lambda j: sg * (c5[j] - line(j))
    v = ib
    while v > ib - 288 and beyond(v - 1) > 0: v -= 1                      # 抜けの足まで続けて線の先に居た最初の足
    brk_line = e5[min(max(v, kn + 1), ib)]                                # 帯を見ない場合の抜け(線が分かった次の足から)
    if v >= ib: cause = "遅れなし"
    elif all(j <= kn for j in range(v, ib)): cause = "A 線がまだ引けていない(遅いのが正しい)"
    elif lkind == "水平" and all(beyond(j) <= read.Z + 1e-9 for j in range(max(v, kn + 1), ib)): cause = "B 水平の帯±3pipsの内(元の決まり)"
    elif lkind == "斜め": cause = "C 斜めの線の足の途中の読み方"
    elif lkind == "三角":
        # 元の決まり(step_bl_table): その時間足の終値が線±OVER の外。数え始めは形が出来た足(found の found_ago_bars 本前)
        born = int(np.searchsorted(end, known, "right")) - int(y.found_ago_bars); why = set()
        for j in range(v, ib):
            z = int(np.searchsorted(end, e5[j], "left"))
            if z >= len(end) or end[z] != e5[j]: why.add("足の途中(15分足の終値で数える)")
            elif z < born: why.add("形がまだ出来ていない")
            elif beyond(j) <= BL.OVER + 1e-9: why.add("帯の内")
            else: why.add("未確認")
        cause = "未確認" if "未確認" in why else "D 三角の元の決まり: " + "・".join(sorted(why))
    else: cause = "未確認"
    brk_fix = brk                                                          # 不具合で遅れた行が無いので表の時刻のまま
    o = dict(id=i, 形="三角" if tri else "e2", 線の種類=lkind, 主=yn(i in main.index), 向き="買い" if sg > 0 else "売り")
    if i in main.index:
        q = main.loc[i]; o.update(入る時刻_utc=q["入る時刻_utc"], 入る値段=q["入る値段"], 損切り=q["損切り"], 利確=q["利確"], 倍率=q["倍率"])
    else:
        t = I["bt"].loc[i]; o.update(入る時刻_utc=t.entry_t, 入る値段=t.entry_px, 損切り=t.stop_px, 利確=t.t10_px, 倍率=I["bl"].loc[i].c_rr_t10)
    o.update(brk=str(brk)[:16], brk_fix=str(brk_fix)[:16], line_known_t=str(known)[:16], cross_t=str(e5[v])[:16], late_bars=max(ib - v, 0), late_cause=cause, brk_line=str(brk_line)[:16])
    src = I["bt"].loc[i] if tri else I["e2"].loc[i]; p = "" if tri else "e2_"
    for k in ("j1", "j2", "j3", "j4", "j4r", "j6"): o[k] = src[p + k]
    n5a = j5_col(d, m, sg, Te, brk, jt, "j5"); n5b = j5_col(d, m, sg, Te, brk, jt, "j5b")
    o["j5_now_repro"] = yn(n5a[0] == src[p + "j5"] and str(n5a[1]) == str(src[p + "j5_ratio"]).strip() or (n5a[0] == src[p + "j5"] and n5a[1] != "" and abs(float(src[p + "j5_ratio"] or "nan") - n5a[1]) < .0051))
    o["j5b_now_repro"] = yn(n5b[0] == src[p + "j5b"] and (n5b[1] == "" and src[p + "j5b_ratio"] == "" or n5b[1] != "" and src[p + "j5b_ratio"] != "" and abs(float(src[p + "j5b_ratio"]) - n5b[1]) < .0051))
    o["j5b_ca"] = j5_col(d, m, sg, Te, brk_fix, jt, "j5b")[2]
    o["j5b_line"] = j5_col(d, m, sg, Te, brk_line, jt, "j5b")[2]
    o["j5b_fix"] = I["fx"].loc[i].j5b_fix_mark
    o["j5_fix"] = n5a[2]
    o["j2_strict"] = yn(I["rb"].loc[i].j2_alt_cross != "")
    o["ok_count"] = sum(o[k] == "○" for k in ("j1", "j2", "j3", "j4", "j5b_ca", "j6"))
    n5 = int(np.searchsorted(e5, Te, "right")); atr = float(d.X["atr"]["M5"][n5 - 1])
    pips = src["entry_from_line_pips" if tri else "e2_line_pips"]
    o["line_dist_pips"] = pips
    o["line_dist_atr"] = round(float(pips) / 100 / atr, 2) if tri else src["e2_line_atr"]
    o["min_from_brk"] = int((Te - brk) / MIN)
    # C の後に B より先へ(場面の時刻まで)。B は cross の足から C の足より前まで
    k5 = I["k5"].loc[i]
    o.update(bk4_start_ng="", ext_after_c_unit="", ext_after_c_pips="", ext_incl_c_unit="", ext_mark="")
    if k5.ok == "○":
        _o, h, l, _c = d.arr["M5"]; far = h if sg > 0 else -l; u = float(k5.unit_pips) / 100
        ic_, eD = (int(np.searchsorted(e5, NS(k5[f"{k}_t"]), "left")) for k in "CD")
        B = sg * float(k5.B_px)
        if not tri:
            i0 = eD - int(k5.break_ago_bars); o["bk4_start_ng"] = yn(i0 != v)
            B = float(far[ic_] if ic_ <= v else far[v:ic_].max())
        after = float(far[ic_ + 1:eD + 1].max() - B) if eD > ic_ else -1.0
        incl = float(far[ic_:eD + 1].max() - B)
        o.update(ext_after_c_unit=round(max(after, 0) / u, 2), ext_after_c_pips=round(100 * max(after, 0), 1), ext_incl_c_unit=round(max(incl, 0) / u, 2), ext_mark=yn(after > 1e-9))
    k4 = I["k4"].loc[i]; o["bk4_late_cause"] = ""
    if not tri and k4.break_ago_bars != "" and k4.table_break_ago_bars != "" and int(k4.table_break_ago_bars) < int(k4.break_ago_bars):
        i4 = int(np.searchsorted(e5, TS, "right")) - 1 - int(k4.break_ago_bars)
        b = [(j, beyond(j)) for j in range(i4, ib)]; thr = read.Z if r.type == "4" else 0.0
        if all(w > 0 for _j, w in b): o["bk4_late_cause"] = cause
        elif any(j > kn and w > thr + 1e-9 for j, w in b): o["bk4_late_cause"] = "一度出て戻った(前の出は線が引けた後で帯の外。表の抜けは出し直し)"
        else: o["bk4_late_cause"] = "一度出て戻った(前の出は線が引ける前か帯の内だけ)"
    o["xBCD_cond"] = "同じ式(Ctx.cond)"
    o["xD_line"] = "固定の値段" if lkind in ("水平", "首") else "足ごとの線(作りかけの足の番号)"
    o["exit_window"] = "合図の表なし(最初に成り立った時。損切り・利確は見ない)" if tri else "持っている間だけ(損切り・利確まで。計算は確かめの12行)"
    o["reentry"] = "三角の表では計算していない" if tri else "1回だけ(Ctx.reenter。計算は確かめの12行)"
    return o


def pairs(I, R):
    """同じ時間足で、片方の線(2点)が同じで、抜けた側が反対の三角を1組にする。"""
    bl = I["bl"].loc[I["bt"].index]; parent = {i: i for i in bl.index}
    def root(i):
        while parent[i] != i: i = parent[i]
        return i
    links = []
    for tag in ("upper", "lower"):
        for _k, g in bl.groupby(["tf", f"{tag}_a_t", f"{tag}_b_t"]):
            up, dn = g[g.c_side == "上"].index, g[g.c_side == "下"].index
            for a in up:
                for b in dn:
                    parent[root(a)] = root(b); links.append((a, b))
    members = {i for ab in links for i in ab}; names = {}
    for i in sorted(members):
        names.setdefault(root(i), f"TP{len(names) + 1:02d}")
    R["tri_pair"] = R.id.map(lambda i: names[root(i)] if i in members else "")
    return links, names


def merge():
    I = inputs(); got = {r["id"]: r for f in sorted(WORK.glob("part_*.pkl")) for r in pickle.loads(f.read_bytes())}
    ids = [i for _k, i in targets(I)]; assert len(got) == len(ids) == 2774
    R = pd.DataFrame([got[i] for i in ids]); links, names = pairs(I, R)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CA: 入る形1回=1行。止める条件ではない。勝ち負け・降りる合図の時刻は入れていない。時刻は UTC。列の出どころは step_ca_map.csv。\n"
    TABLE.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), R["形"].value_counts().to_dict(), "主", int((R["主"] == "○").sum()))
    for f in ("e2", "三角"):
        g = R[R["形"] == f]; print(f, "late_cause", g.late_cause.value_counts().to_dict())
        print("  元の式の再現 j5", int((g.j5_now_repro == "○").sum()), "j5b", int((g.j5b_now_repro == "○").sum()), "/", len(g))
        print("  j5b_ca", g.j5b_ca.value_counts().to_dict(), "j5b_fixと違う", list(g[g.j5b_ca != g.j5b_fix].id), "j5b_lineがj5b_caと違う", int((g.j5b_line != g.j5b_ca).sum()))
        fx = I["fx"].loc[g.id]; print("  j5_fix が BW の j5_fix と違う", int((g.j5_fix.values != fx.j5_fix_mark.values).sum()))
        print("  ○の数", g.ok_count.value_counts().sort_index().to_dict())
        print("  C の後に B より先", int((g.ext_mark == "○").sum()), "1本分超", int((pd.to_numeric(g.ext_after_c_unit, errors="coerce") > 1).sum()), "BK4の始まりの足が違う", int((g.bk4_start_ng == "○").sum()))
    print("bk4 の遅い行(主)", R[(R["主"] == "○") & (R.bk4_late_cause != "")].bk4_late_cause.value_counts().to_dict(), "全体", int((R.bk4_late_cause != "").sum()))
    print("tri_pair 組", len(names), "つながり", len(links), "行", int((R.tri_pair != "").sum()), "同じ三角(2本とも同じ)で両側の行", int(I["bl"].loc[I["bt"].index].duplicated(["tf", "upper_a_t", "upper_b_t", "lower_a_t", "lower_b_t"]).sum()))


COPY = {  # 列: (主の出どころ, 列), (三角の出どころ, 列)
    **{k: (("step_bj_e2.csv.gz", "e2_" + k), ("step_bt_tri.csv.gz", k)) for k in ("j1", "j2", "j3", "j4", "j4r", "j6")},
    "j5b_fix": (("step_bw_fix.csv.gz", "j5b_fix_mark"), ("step_bw_fix.csv.gz", "j5b_fix_mark")),
    "line_dist_pips": (("step_bj_e2.csv.gz", "e2_line_pips"), ("step_bt_tri.csv.gz", "entry_from_line_pips")),
    **{k: (("step_bp_main.csv", k), ("step_bp_main.csv", k)) for k in ("入る時刻_utc", "入る値段", "損切り", "利確", "倍率")},
}
OTHER = {"入る時刻_utc": ("step_bt_tri.csv.gz", "entry_t"), "入る値段": ("step_bt_tri.csv.gz", "entry_px"), "損切り": ("step_bt_tri.csv.gz", "stop_px"),
         "利確": ("step_bt_tri.csv.gz", "t10_px"), "倍率": ("step_bl_tri.csv.gz", "c_rr_t10")}


def check():
    R = pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False)
    calc = {"id": "元の表の id", "形": "step_bp_main の e2 / step_bt_tri の全行", "線の種類": "行の線(type)", "主": "step_bp_main に id がある", "向き": "step_bp_main side / step_bt_tri side",
            "brk": "主: 線の行 time_utc(= step_ba2 break_t) / 三角: step_bt_tri brk_t", "brk_fix": "brk と同じ(不具合の遅れが無い)", "line_known_t": "主: 山谷の確定の足の終わり / 三角: step_bl_tri found_t",
            "cross_t": "足から: 抜けの足まで続けて線の先の最初の足", "late_bars": "足から", "late_cause": "足から", "brk_line": "足から: 線が分かった次の足以後で続けて線の先の最初", "j5_now_repro": "足から", "j5b_now_repro": "足から",
            "j5b_ca": "足から: brk_fix、高値より前を戻しに数えない", "j5b_line": "足から: 同じ式で brk_line", "j5_fix": "足から: j5 の式、高値より前を戻しに数えない", "j2_strict": "step_bw_rebuild j2_alt_cross が空でない",
            "ok_count": "j1 j2 j3 j4 j5b_ca j6 の○の数", "line_dist_atr": "主: step_bj_e2 e2_line_atr / 三角: pips÷5分ATR", "min_from_brk": "入る時刻−brk(分)",
            "bk4_start_ng": "BK4 の数え始めの足が cross_t と違う", "bk4_late_cause": "step_bk4 の break_ago_bars が table より大きい行だけ。BK4 の足から brk までを足で見る", "ext_after_c_unit": "足から+step_bk5(C,D,物差し)。C の足の次から", "ext_after_c_pips": "同じ", "ext_incl_c_unit": "C の足を含む", "ext_mark": "ext_after_c>0",
            "xBCD_cond": "step_bj_out.Ctx.cond を step_bt_tri も使う(コードを読んだ)", "xD_line": "コードを読んだ", "exit_window": "コードを読んだ", "reentry": "コードを読んだ", "tri_pair": "step_bl_tri: 片方の線が同じで抜けた側が反対"}
    rows = []
    for c in R.columns:
        if c in COPY:
            (f1, c1), (f2, c2) = COPY[c]
            rows.append(dict(column=c, e2_table=f1, e2_column=c1, tri_table=f2, tri_column=c2, tri_not_main="/".join(OTHER[c]) if c in OTHER else "", how="写し"))
        else: rows.append(dict(column=c, e2_table="", e2_column="", tri_table="", tri_column="", tri_not_main="", how=calc[c]))
    pd.DataFrame(rows).to_csv(MAP, index=False)
    # 対応表を読み直して、写しの列を全行で照らす
    M = pd.read_csv(MAP, dtype=str, keep_default_na=False); cache = {}
    def tab(f):
        if f not in cache: cache[f] = rd(f).set_index("id")
        return cache[f]
    main = set(tab("step_bp_main.csv").index); bad = n = 0
    for q in M[M.how == "写し"].itertuples():
        for x in R.itertuples():
            i = x.id
            if x.形 == "三角" and q.tri_not_main and i not in main: f, c = q.tri_not_main.split("/")
            else: f, c = (q.tri_table, q.tri_column) if x.形 == "三角" else (q.e2_table, q.e2_column)
            n += 1; bad += tab(f).at[i, c] != getattr(x, q.column)
    print("対応表の列", len(M), "写しの列", int((M.how == "写し").sum()), "照らしたます", n, "違い", bad)
    print("ok_count の違い", int((R.ok_count.astype(int) != sum((R[k] == "○").astype(int) for k in ("j1", "j2", "j3", "j4", "j5b_ca", "j6"))).sum()))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "merge": merge()
    elif mode == "check": check()
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, _c, d = A.load(); I = inputs(); rows = {x.id: (x, r) for x, r in K.all_rows()}; T = targets(I)
        if mode == "part":
            m = m1_arrays(m1); got = [row(d, m, I, rows, k, j) for k, j in T[i::n]]
            (WORK / f"part_{i}_{n}.pkl").write_bytes(pickle.dumps(got)); print("part", i, len(got))
        else:
            pick = np.random.RandomState(11).choice(len(T), 200, replace=False); m = m1_arrays(m1); bad = []; done = 0
            for z in pick[i::n]:
                k, j = T[z]; full = row(d, m, I, rows, k, j); Te = pd.Timestamp(full["入る時刻_utc"])
                mc = m1[m1.t < Te].reset_index(drop=True); d2 = A.read.prep(A.read.v5.C(mc, Te))
                cut = row(d2, m1_arrays(mc), I, rows, k, j); done += 1
                if str(cut) != str(full): bad.append((j, [c for c in full if str(full[c]) != str(cut[c])]))
            print("後の足を切って", done, "違う行", len(bad), bad[:3])
