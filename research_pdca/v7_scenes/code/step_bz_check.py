"""実験。観測専用 / READY通知不可 / 売買未使用。手順BZ: K10・K29・K33・K36・K56 を別に作り直して照らす(決まりは notes/step_bz.md)。
止める条件にしない。行は減らさない。勝ち負けは計算しない。python -B step_bz_check.py"""
import gzip
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step_br_check as br
TAB = br.TAB
OK, NG, MADA = "○", "×", "まだ"
PS = ("halfyear", "2y_extra")


def weekly(m):
    ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    mon = ny.dt.floor("D") - pd.to_timedelta(ny.dt.dayofweek, unit="D")
    g = m.groupby(mon.values, sort=True); B = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last()))
    end = (B.index + pd.Timedelta("5D") - pd.Timedelta(hours=7)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None).values
    return dict(end=end.astype("datetime64[ns]"), **{k: B[k].values for k in "ohlc"})


def piv(x, k, tie=False):
    s = pd.Series(x); L = s.rolling(k).max().shift(1).values; R = s[::-1].rolling(k).max().shift(1).values[::-1]
    return np.flatnonzero(((x >= L) if tie else (x > L)) & (x >= R))


# ---------------- K10 ----------------
def k10(ctx, T, sg, px, look_d, look_w):
    got = [np.floor(px) + 1 if sg > 0 else np.ceil(px) - 1]
    for tf, k, last in (("D", 5, look_d), ("W", 2, look_w)):
        b = ctx["B"][tf]; n = br.n_at(b, T); a = max(0, n - last)
        for key, idx in zip("hl", ctx["P"][tf]):
            i = idx[(idx >= a + k) & (idx <= n - 1 - k)]; got += list(b[key][i])
    d = sg * (np.array(got, float) - px); d = d[d > 5e-4]
    return float(d.min())


# ---------------- K33 ----------------
def k33_one(ctx, tf, T, sg, gap3=4, fail=False, inside=False, tie=False):
    b = ctx["B"][tf]; n = br.n_at(b, T); m = -sg                        # 買い=底を裏返して山として読む
    hi, lo, cl = ctx["M"][(tf, m)]
    idx = ctx["PV"][(tf, m, tie)]; P = idx[(idx >= n - 210) & (idx <= n - 3)]; A = b["atr"][n - 1]; got = None
    if len(P) >= 3:
        a, q, e = P[-3:]
        if e - q >= gap3 and q - a >= gap3 and hi[q] > hi[a] and hi[q] > hi[e] and abs(hi[a] - hi[e]) <= .5 * A + 1e-9:
            got = (a, e, hi[q], min(lo[a + 1:q].min(), lo[q + 1:e].min()), "三尊/逆三尊")
    if got is None and len(P) >= 2:
        a, e = P[-2:]
        if e - a >= 4 and abs(hi[a] - hi[e]) <= .5 * A + 1e-9:
            got = (a, e, max(hi[a], hi[e]), lo[a + 1:e].min(), "二つの山/底")
    if got is None: return NG, None, None
    a, e, ext, neck, name = got; after = cl[e + 1:n]
    over = np.flatnonzero(after > ext + .01 + 1e-9); thru = np.flatnonzero(after < neck - 1e-9)
    info = (tf, int(a), int(e), float(m * neck), name)
    if len(over) and (not len(thru) or over[0] < thru[0]): return NG, None, None
    if not len(thru): return MADA, info, None
    if fail and len(over): return NG, info, "抜けた後に型の端を越えた"
    if inside and not cl[n - 1] <= neck + 1e-9: return NG, info, "今の足が首の内側"
    return OK, info, None


def k33(ctx, T, sg, tfs, **kw):
    got = [k33_one(ctx, tf, T, sg, **kw) for tf in tfs]
    for v in (OK, MADA, NG):
        for g in got:
            if g[0] == v: return g


# ---------------- K36 ----------------
def k36(ctx, T, sg, tf, L, brk, nobrk=False, nostop=False):
    """線 L(値段)・抜けの時刻 brk。-> (答え, 段, 抜けた足, 戻った足)"""
    b = ctx["B"][tf]; n = br.n_at(b, T); ib = br.n_at(b, brk - np.timedelta64(1, "ns")) if brk is not None else None
    if ib is None: return NG, "抜けの時刻が無い", None, None
    o, h, l, c, atr = (b[k] for k in ("o", "h", "l", "c", "atr")); bb = None
    if nobrk: bb = max(1, min(ib, n - 1))
    for i in () if nobrk else range(max(1, ib - 1), min(n, ib + 3)):
        if abs(c[i] - o[i]) >= atr[i - 1] - 1e-9 and sg * (c[i] - L) > 0 and sg * (c[i - 1] - L) <= 1e-9: bb = i; break
    if bb is None: return NG, "②強い抜けの足が無い", None, None
    A = atr[bb - 1]; key = 0 if sg > 0 else 1; idx = ctx["P2"][tf][key]; x = h if sg > 0 else l
    idx = idx[(idx >= bb - 200) & (idx <= bb - 1) & (idx <= n - 3)]
    if not nostop and int((np.abs(x[idx] - L) <= .25 * A + 1e-9).sum()) < 2: return NG, "①抜ける前の止めが2回未満", bb, None
    if (sg * (c[bb + 1:n] - L) <= -.25 * A).any(): return NG, "抜けた後に反対側へ戻った", bb, None
    near = l if sg > 0 else h
    r = np.flatnonzero((sg * (near[bb + 1:n] - L) <= .25 * A) & (sg * (c[bb + 1:n] - L) > 0))
    if not len(r): return MADA, "③戻って止まった足がまだ", bb, None
    return OK, "3つそろい", bb, bb + 1 + int(r[-1])


def dt(s):
    return np.datetime64(s, "ns") if s else None


def context():
    m = br.minutes(); B = {tf: br.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}; B["W"] = weekly(m)
    ctx = dict(B=B)
    ctx["P"] = {tf: (piv(B[tf]["h"], k), piv(-B[tf]["l"], k)) for tf, k in (("D", 5), ("W", 2))}
    ctx["P2"] = {tf: (piv(B[tf]["h"], 2), piv(-B[tf]["l"], 2)) for tf in ("M5", "M15", "H1", "H4", "D")}
    ctx["PV"] = {(tf, s, tie): piv(B[tf]["h"] if s > 0 else -B[tf]["l"], 2, tie) for tf in ("M5", "M15") for s in (1, -1) for tie in (False, True)}
    ctx["M"] = {(tf, s): (B[tf]["h"], B[tf]["l"], B[tf]["c"]) if s > 0 else (-B[tf]["l"], -B[tf]["h"], -B[tf]["c"]) for tf in ("M5", "M15") for s in (1, -1)}
    return ctx


def lines():
    out = {}
    ids = br.read_csv(TAB / "step_bm_items.csv.gz")[["id", "period"]]
    for p in PS:
        a = br.read_csv(TAB / f"items45_{p}.csv.gz")[["id", "rep_line_id", "scene_ids"]]
        L = {(r.id, r.line_id): r for r in br.read_csv(TAB / f"scene_lines_{p}.csv").itertuples(index=False)}
        for r in ids[ids.period == p].merge(a, on="id", how="left").itertuples(index=False):
            got = [L[(s, r.rep_line_id)] for s in r.scene_ids.split() if (s, r.rep_line_id) in L]
            out[r.id] = got
    return out


def main():
    t0 = time.time(); ctx = context(); X = br.read_csv(TAB / "step_bm_items.csv.gz"); LN = lines()
    ba = pd.concat([br.read_csv(TAB / f"step_ba2_{p}.csv.gz") for p in PS]).set_index("id")
    au = pd.concat([br.read_csv(TAB / f"step_au_{p}.csv.gz") for p in PS]).set_index("id")
    bd = br.read_csv(TAB / "step_bd_table.csv.gz").set_index("id")
    bd3 = br.read_csv(TAB / "step_bd3_table.csv.gz").set_index("id")
    out = []
    for r in X.itertuples(index=False):
        T = dt(r.time_utc); sg = 1 if r.side == "買い" else -1; o = dict(id=r.id, period=r.period, time_utc=r.time_utc, side=r.side, tf=r.tf)
        B = ctx["B"]; px = B["M5"]["c"][br.n_at(B["M5"], T) - 1]
        atr = {k: B[tf]["atr"][br.n_at(B[tf], T) - 1] for k, tf in (("m15", "M15"), ("h1", "H1"), ("h4", "H4"), ("d", "D"), ("tf", r.tf))}
        # K10
        dist = k10(ctx, T, sg, px, 250, 150)
        o["K10_bz_wall_pips"] = round(100 * dist, 1)
        for k, a in atr.items(): o[f"K10_bz_{k}"] = NG if dist <= 3 * a + 1e-9 else OK
        s1 = k10(ctx, T, sg, px, 800, 200); o["K10_s1"] = NG if s1 <= 3 * atr["tf"] + 1e-9 else OK
        q = ba.loc[r.id]; E = float(q.K10s_wall_px) - sg * float(q.K10s_wall_pips) / 100
        s2 = k10(ctx, T, sg, E, 800, 200); o["K10_s2"] = NG if s2 <= 3 * atr["tf"] + 1e-9 else OK
        o["K10_s3"] = NG if float(q.K10s_wall_pips) <= 3 * float(q.K10s_atr_tf_pips) + 1e-9 else OK
        o["K10_s2_wall_diff_pips"] = round(100 * s2 - float(q.K10s_wall_pips), 1)
        cur = r.K10
        o["K10_s4"] = NG if s2 <= 3 * float(q.K10s_atr_tf_pips) / 100 + 1e-9 else OK
        o["K10_cause"] = "" if o["K10_bz_tf"] == cur else ("山谷を見る本数(800・200本)" if o["K10_s1"] == cur else "測る値段(今の表は入る値段)" if o["K10_s2"] == cur else "ATRの出し方(今の表のATRを使うと合う)" if o["K10_s4"] == cur else "壁の一覧の違い(今の表の壁とATRを使うと合う)" if o["K10_s3"] == cur else "未確認")
        for k in ("h1", "h4", "d"): o[f"K10_{k}_same"] = int(o[f"K10_bz_{k}"] == q[f"K10s_{k}"])
        # K33
        v, info, _ = k33(ctx, T, sg, ("M5", "M15")); o["K33_bz"] = v
        o.update(K33_bz_tf="" if info is None else info[0], K33_bz_neck="" if info is None else round(info[3], 3), K33_bz_name="" if info is None else info[4])
        cur = r.K33; cause = ""
        if v != cur:
            kw = {}; tfs = ("M5", "M15")
            steps = [("行の足の型だけを見る", dict(tfs=(r.tf,))), ("三尊の山の間は2本でよい", dict(gap3=2)), ("抜けた後に型の端を越えたら×", dict(fail=True)),
                     ("今の足が首の内側なら×(D52)", dict(inside=True)), ("同じ高さの山谷も拾う", dict(tie=True))]
            seen = []
            for name, upd in steps:
                upd = dict(upd); tfs = upd.pop("tfs", tfs); kw.update(upd); seen.append(name)
                if k33(ctx, T, sg, tfs, **kw)[0] == cur: break
            else: seen = None
            if seen is None: cause = "未確認"
            else:                                                   # 最後の段に、要らない前の段が混じらないよう 1 つだけでも試す
                single = [name for name, upd in steps if k33(ctx, T, sg, upd.get("tfs", ("M5", "M15")), **{a: b for a, b in upd.items() if a != "tfs"})[0] == cur]
                cause = single[0] if single else "+".join(seen)
        o["K33_cause"] = cause
        # K36
        got = LN[r.id]; ln = next((g for g in got if g.after_back_t == r.time_utc), got[0] if got else None)
        o.update(K36_bz_line="", K36_bz_flat="", K36_bz_stage="場面の線が無い", K36_bz=NG, K36_bz_brk="", K36_bz_back="")
        if ln is not None:
            flat = abs(float(ln.a_px) - float(ln.b_px)) < 1e-9; L = float(ln.line_px); o.update(K36_bz_line=round(L, 3), K36_bz_flat=int(flat))
            if not flat: o["K36_bz_stage"] = "斜めの線"
            else:
                v, stage, bb, back = k36(ctx, T, sg, ln.tf, L, dt(ln.time_utc)); b = ctx["B"][ln.tf]
                o.update(K36_bz=v, K36_bz_stage=stage, K36_bz_brk="" if bb is None else str(b["end"][bb])[:16], K36_bz_back="" if back is None else str(b["end"][back])[:16])
        v = o["K36_bz"]; cur = r.K36; raw = r.K36_raw; a = au.loc[r.id]; cause = ""; on = {}
        if a.k36v7_tf:
            L = float(a.k36v7_hi if sg > 0 else a.k36v7_lo)
            for key, kw in (("", {}), ("b", dict(nobrk=True)), ("s", dict(nostop=True)), ("bs", dict(nobrk=True, nostop=True))):
                on[key] = k36(ctx, T, sg, a.k36v7_tf, L, dt(a.k36v7_brk_t), **kw)[0]
        o["K36_on_band"] = on.get("", "")
        if v != cur:
            if on.get("") == cur: cause = "線の選び方(今の表は近い帯、こちらは場面の線)"
            elif raw in ("もみ合い", "広い"): cause = f"今の表だけの決まり({raw}は×)"
            elif raw == "○(離れた)": cause = "今の表だけの決まり(今の値段が離れていれば○にしない)"
            elif raw == "×(候補なし)": cause = "今の表は帯の候補なし"
            elif raw == "割れた": cause = "割れたの決め方(今の表は×)"
            elif on.get("b") == cur: cause = "強い抜けの決め方(帯で②を今の表の抜けにすると合う)"
            elif on.get("s") == cur: cause = "止め2回の数え方(帯で①を今の表にすると合う)"
            elif on.get("bs") == cur: cause = "①②の両方の決め方"
            else: cause = "未確認"
        o["K36_cause"] = cause
        o["K36_flip_only"] = OK if raw in (OK, "○(離れた)") else cur          # 別の読み(離れたも○)。主の列にはしない
        # K29
        A = r.K31 == OK; o.update(K29_A=r.K31, K29_B=o["K33_bz"], K29_C=o["K36_bz"])
        o["K29_bz"] = OK if A and o["K33_bz"] == OK and o["K36_bz"] == OK else NG
        d = bd.loc[r.id]; zone = ""; anear = ""
        lo = hi = None
        if r.bi2_k31C_start_px and r.bi2_k31C_end_px:
            s_, e_ = float(r.bi2_k31C_start_px), float(r.bi2_k31C_end_px); lo, hi = sorted((e_ + .5 * (s_ - e_), e_ + .618 * (s_ - e_)))
        o["K29_A_lo"], o["K29_A_hi"] = ("" if lo is None else round(lo, 3)), ("" if hi is None else round(hi, 3))
        if A and lo is not None:
            anear = OK if max(lo - px, px - hi, 0) <= atr["h1"] + 1e-9 else NG
            if o["K36_bz_line"] != "": zone = OK if lo - .25 * atr["h1"] <= o["K36_bz_line"] <= hi + .25 * atr["h1"] else NG
        o["K29_A_near"] = anear
        o["K29_C_in_A"] = zone
        who = set(d.who_h4_h1) - {"B"}; c3 = bd3.loc[r.id]
        o.update(K29_now_Aok=int(d.K31 == OK), K29_now_Anear=int("A" in who), K29_now_Bok=int(c3.b_now == OK), K29_now_Cok=int(d.K36 == OK), K29_now_Cnear=int("C" in who), K29_now_n=int(c3.k30_now_h4), K29_now=c3.k29_now_h4)
        o["K29_cause"] = "" if o["K29_bz"] == r.K29 else ("今の表は近さ(1時間足ATR1つ以内)とBの型の線も使う" if r.K29 == OK else "今の表は近さ・現在の位置も見る" if r.K29 == NG else "未確認")
        cn = int("C" in who); bn = int(c3.k30_now_h4) - int("A" in who) - cn
        o["K29_fix"] = OK if anear == OK and bn == 1 and cn == 1 else NG
        o["K29_fix_nonear"] = OK if r.K31 == OK and c3.b_now == OK and d.K36 == OK else NG
        o["K29_old_A"] = d.K31
        out.append(o)
    R = pd.DataFrame(out); assert len(R) == 9585
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BZ の作り直し(決まりは notes/step_bz.md)。止める条件ではない。勝ち負けは計算していない。\n"
    (TAB / "step_bz_check.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    # K56
    p = br.read_csv(TAB / "step_bp_main.csv"); sg = np.where(p.side == "買い", 1, -1)
    e, s, t, sp = (p[c].astype(float) for c in ("入る値段", "損切り", "利確", "スプレッド"))
    risk = (100 * sg * (e - s)).round(1); gain = (100 * sg * (t - e)).round(1); ok = (risk > 0) & (gain > 0)
    p["bz_損切りpips"], p["bz_利確pips"] = risk, gain
    p["bz_倍率"] = np.where(ok, gain / risk, np.nan).round(3); p["bz_K56"] = np.where(ok & (gain >= 2 * risk - 1e-9), OK, NG)
    p["bz_倍率_スプレッド込み"] = np.where(ok, (gain - sp) / (risk + sp), np.nan).round(3)
    p["bz_K56_スプレッド込み"] = np.where(ok & (gain - sp >= 2 * (risk + sp) - 1e-9), OK, NG)
    p["bz_倍率の差"] = (p["bz_倍率"] - pd.to_numeric(p["倍率"], errors="coerce")).round(3)
    (TAB / "step_bz_k56.csv").write_text(head + p.to_csv(index=False))
    # 数(行の数だけ)
    rows = []
    def add(col, val, n): rows.append(dict(column=col, value=val, rows=int(n)))
    for c in ["K10_bz_m15", "K10_bz_h1", "K10_bz_h4", "K10_bz_d", "K10_bz_tf", "K10_cause", "K33_bz", "K33_cause", "K36_bz", "K36_bz_stage", "K36_on_band", "K36_cause", "K36_flip_only", "K29_bz", "K29_C_in_A", "K29_cause"]:
        for v, n in R[c].value_counts().items(): add(c, v, n)
    for c, cur in (("K10_bz_tf", "K10"), ("K33_bz", "K33"), ("K36_bz", "K36"), ("K29_bz", "K29")):
        for (a, b), n in pd.crosstab(R[c], X[cur]).stack().items(): add(f"{c}×今の{cur}", f"{a}/{b}", n)
    for k in ("h1", "h4", "d"): add(f"K10_{k}_same", "違う", (R[f"K10_{k}_same"] == 0).sum())
    for (a, b), n in pd.crosstab(R.K36_bz_stage, X.K36_raw).stack().items():
        if n: add("K36_段×今のraw", f"{a}/{b}", n)
    A, Bq, C = R.K29_A == OK, R.K29_B == OK, R.K29_C == OK
    for name, q in (("全部", A | True), ("A", A), ("B", Bq), ("C", C), ("A&B", A & Bq), ("A&C", A & C), ("B&C", Bq & C), ("A&B&C", A & Bq & C), ("A&B&C&同じ帯", A & Bq & C & (R.K29_C_in_A == OK)), ("A&今の値段が帯から1ATR以内", R.K29_A_near == OK), ("A近&B&C", (R.K29_A_near == OK) & Bq & C)):
        add("K29_作り直しの段", name, q.sum())
    A, An, Bq, C, Cn = (R[f"K29_now_{k}"] == 1 for k in ("Aok", "Anear", "Bok", "Cok", "Cnear"))
    for name, q in (("A(K31○)", A), ("A&近い", An), ("B(b_now○)", Bq), ("C(K36○)", C), ("C&近い", Cn), ("A&B&C(近さなし)", A & Bq & C), ("近い3つ=K29○", R.K29_now == OK), ("近い数2", R.K29_now_n == 2), ("近い数1", R.K29_now_n == 1), ("近い数0", R.K29_now_n == 0)):
        add("K29_今の表の段", name, q.sum())
    for c in ("K29_fix", "K29_fix_nonear", "K29_old_A"):
        for v, n in R[c].value_counts().items(): add(c, v, n)
    for (a, b), n in pd.crosstab(R.K29_old_A, X.K31).stack().items(): add("K29が使うA×今の主のK31", f"{a}/{b}", n)
    for (a, b), n in pd.crosstab(X.K33, X.tf).stack().items(): add("今のK33×行の足", f"{a}/{b}", n)
    for c in ("bz_K56", "bz_K56_スプレッド込み"):
        for (f, v), n in p.groupby(["形", c]).size().items(): add(f"K56 {f} {c}", v, n)
    add("K56 2倍以上だがスプレッド込みで割れる", "行", ((p.bz_K56 == OK) & (p["bz_K56_スプレッド込み"] == NG)).sum())
    add("K56 倍率の差>0.01", "行", (p["bz_倍率の差"].abs() > .01).sum())
    ba5 = br.read_csv(TAB / "step_ba5_t10.csv.gz").set_index("id").loc[list(X.id)]
    add("K56 今の表×元の列", "違う", (ba5.K56_s6_t10.values != X.K56_raw.values).sum())
    rr = pd.to_numeric(ba5.rr_s6_t10, errors="coerce")
    add("K56 元の列の○×と倍率2.0", "違う", (rr.notna() & ((rr >= 2) != (ba5.K56_s6_t10 == OK))).sum())
    for i in np.flatnonzero((rr.notna() & ((rr >= 2) != (ba5.K56_s6_t10 == OK))).values): add("K56 違いの行", f"{ba5.index[i]} 倍率{rr.iloc[i]} {ba5.K56_s6_t10.iloc[i]}", 1)
    pd.DataFrame(rows).to_csv(TAB / "step_bz_answers.csv", index=False)
    A = pd.DataFrame(rows); q = A[A.column.str.contains("cause|K29_fix|K29が|K29_old|今のK33×|K56 違|K36_bz×|K29_bz$")]
    rows_ = q.to_dict("records")
    print(pd.DataFrame(rows_).to_string(index=False), round(time.time() - t0), "秒")


if __name__ == "__main__":
    main()
