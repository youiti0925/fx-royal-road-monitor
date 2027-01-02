"""実験。観測専用 / READY通知不可 / 売買未使用。手順CO: 似た波形の骨組みの抜けの足を、線の行の全部で表の抜け(brk_fix = 線の行の time_utc)にする。
A = 抜けの足から後ろへ(今の wave_start)。B = 抜けの足から C の足の前までで線から一番遠いひげ。C・D は今の決まり。C が抜けの足なら c_close。
三角は変えない。式は step_cj_build が読み込んでいる step_bk4 の部品。step_cj_*・step_bk5_* は上書きしない。勝ち負けは読まない。
python3 -B step_co_build.py points / cut i n / uses"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7cocj", HERE / "code/step_cj_build.py"); CJ = importlib.util.module_from_spec(sp); sp.loader.exec_module(CJ)
K, np, pd, TAB, NS, A = CJ.K, CJ.np, CJ.pd, CJ.TAB, CJ.NS, CJ.A
TABLE = TAB / "step_co_points.csv.gz"
EXTRA = ["old_break_t", "old_break_ago_bars", "out_bars", "out_deep_pips"]
EARLY = "表の抜けの時刻より前にまたいでいた"


def co_row(d, r, q):
    """q = CJ の行(線の行・ok ○)。-> CO の行"""
    T = NS(q["T"]); sg = 1 if q["side"] == "買い" else -1; e5 = d.end["M5"]
    e = int(np.searchsorted(e5, T, "right")) - 1
    _k, line, _s = K.row_line(d, T, r, sg)
    h, l, c = d.arr["M5"][1], d.arr["M5"][2], d.arr["M5"][3]
    far, near = (h, l) if sg > 0 else (-l, -h)
    u = K.unit(d, e)
    old = e - int(q["break_ago_bars"]); ic = min(max(int(np.searchsorted(e5, NS(r.time_utc), "right")) - 1, 0), e)
    notes = []
    ia, edge = K.wave_start(far, near, ic, u)
    if edge: notes.append("Aは後ろの端(288本か足の始まり)")
    if e - ic >= K.BACK: notes.append("抜けが288本より前(Aは抜ける前ではない)")
    if r.after_touch_t:
        it = int(np.searchsorted(e5, NS(r.after_touch_t), "right")) - 1
        if it < ic: it = e; notes.append("戻りの時刻が抜けの足より前なので今までで見た")
    else: it = e; notes.append("戻りの時刻が無いので今までで見た")
    it = min(it, e)
    i_c = it + int(np.argmin(near[it:e + 1]))
    c_close = i_c == ic
    ib = ic if c_close else ic + int(np.argmax(far[ic:i_c] - sg * np.array([line(j) for j in range(ic, i_c)])))
    new = {}; K.measure(d, sg, line, ia, ib, i_c, e, u, new, c_close)
    o = dict(q); o.update({k: str(v) for k, v in new.items()})
    o["unit_pips"] = str(round(100 * u, 2)); o["break_ago_bars"] = str(e - ic)
    n = K.count_bottoms(far, near, ib, e, u); o["bottoms"] = "一つ" if n == 1 else "二つ" if n == 2 else "三つ以上"
    if new["A_pos"] > 0: notes.append("Aが線の先側にある(抜ける前の形が無い)")
    if new["A_pos"] > -1: notes.append("Aが線の手前1本分に足りない")
    if new["B_pos"] < 1: notes.append("抜けの大きさが1本分に足りない")
    if i_c == e: notes.append("C=今の足")
    if c_close: notes.append("BとCが同じ足(Cはその足の終値)")
    o["note"] = " / ".join(notes)
    out = [j for j in range(old, ic) if sg * (c[j] - line(j)) <= 0]
    deep = max([sg * line(j) - near[j] for j in range(old, ic)], default=0.0)
    o.update(old_break_t=str(e5[old])[:16], old_break_ago_bars=str(e - old), out_bars=str(len(out)), out_deep_pips=str(round(100 * max(float(deep), 0.0), 1)))
    return o


def moved(a, b):
    """点の表の2行で違う列。注は順と「前にまたいでいた」を見ない。"""
    notes = lambda s: {v for v in s.split(" / ") if v and v != EARLY}
    return [k for k in a if (notes(a[k]) != notes(b[k]) if k == "note" else not CJ.same(str(a[k]), str(b[k])))]


def points():
    old = K.read("step_cj_points.csv.gz"); rows = CJ.lines_of(); _m1, _c, d = A.load(); e5 = d.end["M5"]
    main = set(K.read("step_bp_main.csv").query("形 == 'e2'").id); ca = K.read("step_ca_entry.csv.gz").set_index("id")
    assert all(ca.brk_fix[i] == rows[i][1].time_utc for i in main)                 # brk_fix = 線の行の抜けの時刻
    out, same_moved, ch, cols, early_old, early_new, order, ab = [], [], [], {}, [], [], [], 0
    for q in old.to_dict("records"):
        if q["src"] != "行" or q["ok"] != "○": out.append({**q, **{k: "" for k in EXTRA}}); continue
        _x, r = rows[q["id"]]; o = co_row(d, r, q); i = q["id"]
        shift = o["break_ago_bars"] != q["break_ago_bars"]; diff = moved(q, {k: o[k] for k in q})
        if not shift:
            if diff: same_moved.append((i, diff))
            o = {**q, **{k: o[k] for k in EXTRA}}                                   # 抜けが同じ行は CJ のまま
        elif any(k[:2] in ("A_", "B_", "C_", "D_") for k in diff):
            ch.append(i)
            for p in "ABCD": cols[p] = cols.get(p, 0) + (f"{p}_t" in diff or f"{p}_px" in diff)
        brk = rows[i][1].time_utc
        if q["B_t"] < brk: early_old.append(i)
        if o["B_t"] < brk: early_new.append(i)
        if not o["A_t"] <= o["B_t"] <= o["C_t"] <= o["D_t"]: order.append(i)
        ab += o["A_t"] == o["B_t"]
        out.append(o)
    R = pd.DataFrame(out, columns=list(old.columns) + EXTRA)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CO の4点。CJ の抜けの足を全部の線の行で表の抜け(brk_fix)にした。old_break_t=CJ の抜けの足、out_bars=そこから表の抜けまでで終値が線の反対側の本数、out_deep_pips=反対側へ一番深いひげ。勝ち負けは読んでいない。code/step_co_build.py\n"
    TABLE.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    kind = R.set_index("id").kind
    per = lambda ids: {k: sum(kind[i] == k for i in ids) for k in ("水平", "首", "斜め")}
    shifted = R[(R.old_break_ago_bars != "") & (R.old_break_ago_bars != R.break_ago_bars)]
    print("行", len(R), "線の行で ok", int((R.old_break_t != "").sum()))
    print("抜けの足が違う行", len(shifted), per(shifted.id), "主", int(shifted.id.isin(main).sum()), per([i for i in shifted.id if i in main]))
    print("点が変わった行", len(ch), per(ch), "主", sum(i in main for i in ch), per([i for i in ch if i in main]), "点ごと", cols)
    print("(a) B が抜けより前: CJ", len(early_old), "主", sum(i in main for i in early_old), per([i for i in early_old if i in main]), " CO", len(early_new))
    print("(b) 抜けが同じなのに作り直すと違う行", len(same_moved), same_moved[:4])
    print("(d) A<=B<=C<=D でない行", len(order), order[:5], " A と B が同じ足", ab)
    z = shifted[shifted.id.isin(main)]; print("主のずれ: 反対側の本数 まん中", z.out_bars.astype(int).median(), "0本", int((z.out_bars == "0").sum()), "深さpips まん中", z.out_deep_pips.astype(float).median(), "最大", z.out_deep_pips.astype(float).max())


def cut(i, n):
    """100 行(ずれた行 60・ずれていない行 40)。場面の時刻より後の 1 分足を消して作り直し、表と同じか。"""
    m1, _c, _d = A.load(); rows = CJ.lines_of(); Q = K.read("step_cj_points.csv.gz").set_index("id", drop=False)
    N = K.read("step_co_points.csv.gz").set_index("id", drop=False); L = N[N.old_break_t != ""]
    rs = np.random.RandomState(20270108); sh = L.old_break_ago_bars != L.break_ago_bars
    pick = list(L[sh].id.values[rs.choice(int(sh.sum()), 60, replace=False)]) + list(L[~sh].id.values[rs.choice(int((~sh).sum()), 40, replace=False)])
    bad, done = [], 0
    for ident in pick[i::n]:
        q = Q.loc[ident].to_dict(); T = pd.Timestamp(q["T"]); d2 = CJ.BP.E2.A.read.prep(CJ.BP.E2.A.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        a = co_row(d2, rows[ident][1], q); b = N.loc[ident].to_dict(); done += 1
        diff = moved(b, a) if a["break_ago_bars"] != q["break_ago_bars"] else [k for k in EXTRA if not CJ.same(str(a[k]), b[k])]
        if diff: bad.append((ident, diff[:5]))
    print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])


def uses():
    """4点を読んでいる列(step_ca_entry の C の後の伸び・BK4 の列)が、抜けのずれで何行変わるか。"""
    ca = K.read("step_ca_entry.csv.gz").set_index("id"); P = K.read("step_co_points.csv.gz").set_index("id"); k5 = K.read("step_bk5_points.csv.gz").set_index("id")
    _m1, _c, d = A.load(); e5 = d.end["M5"]; n = dict(ext_mark=0, ext_after_c_unit=0, ext_incl_c_unit=0, C_t=0, D_t=0); ids = []
    for i, q in ca[ca["形"] == "e2"].iterrows():
        p = P.loc[i]
        if p.old_break_t == "": continue
        sg = 1 if p.side == "買い" else -1; far = d.arr["M5"][1] if sg > 0 else -d.arr["M5"][2]; u = float(p.unit_pips) / 100
        ib, ic_, eD = (int(np.searchsorted(e5, NS(p[f"{k}_t"]), "left")) for k in "BCD")
        B = sg * float(p.B_px)
        after = float(far[ic_ + 1:eD + 1].max() - B) if eD > ic_ else -1.0; incl = float(far[ic_:eD + 1].max() - B)
        new = dict(ext_mark="○" if after > 1e-9 else "×", ext_after_c_unit=round(max(after, 0) / u, 2), ext_incl_c_unit=round(max(incl, 0) / u, 2))
        for k, v in new.items():
            if (q[k] != v) if k == "ext_mark" else abs(float(q[k]) - v) > .0051: n[k] += 1
        n["C_t"] += p.C_t != k5.C_t[i]; n["D_t"] += p.D_t != k5.D_t[i]
        if p.old_break_ago_bars != p.break_ago_bars: ids.append(i)
    print("step_ca_entry の e2 の行で、CO の点で計り直すと変わる行", n, " 抜けのずれた行", len(ids))
    z = ca.loc[ids]; print("ずれた行のうち bk4_late_cause あり", int((z.bk4_late_cause != "").sum()), "bk4_start_ng ○", int((z.bk4_start_ng == "○").sum()))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "points": points()
    elif mode == "uses": uses()
    else: cut(int(sys.argv[2]), int(sys.argv[3]))
