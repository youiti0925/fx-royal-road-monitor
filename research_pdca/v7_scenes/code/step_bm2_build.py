"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM2: 直した列で 45 項目の表を作り直す。前の表は残す。勝ち負け・合計は計算しない。行は減らさない。
python -B step_bm2_build.py DIR   (DIR に tri_*of2.pkl と k41_*of2.pkl)"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("step_bm_build_2", HERE / "code/step_bm_build.py"); B1 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B1)
TB, pd, np, C, TAB, read, convert = B1.TB, B1.pd, B1.np, B1.C, B1.TAB, B1.read, B1.convert
OK, NG, UNK, PER = B1.OK, B1.NG, B1.UNK, B1.PER
NECK = ("二つの山", "二つの底", "三尊", "逆三尊")
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BM2。勝ち負けは計算していない。決め方 ../notes/step_bm2.md\n"


def save(name, d):
    (TAB / name).write_bytes(gzip.compress((HEAD + d.to_csv(index=False)).encode(), mtime=0)); B1._c.pop(name, None)


def pickles(folder, pat):
    out = {}
    for f in sorted(Path(folder).glob(pat)): out.update(pickle.loads(f.read_bytes()))
    return out


def yn(b):
    return OK if b else NG


def indicator(st_ans, r, sg):
    """K47 の指標 = 直した K45(k45_state_verdict)。"""
    v = r["fix"]
    if v in (OK, NG): return C.A(v, "直した K45 の読み")
    if v == "待ち": return C.A(UNK, "スクイーズは待つ", C.PENDING)
    return C.A(UNK, "直した K45: 決まらない", C.NEITHER)


def patched(f, funda, verdict):
    total, parts, _old = f["k01"]
    a45, r45 = f["k45"]
    why = C.A(funda, "step_bh の K01_agree") if funda in (OK, NG) else C.A(UNK, "K01_agree が分からない", C.NOMAT)
    return dict(f, k01=(total, parts, why), k45=(a45, dict(r45, fix=verdict)))


CUR = [None]


def risk_item(v, why, name):
    """K47 のリスク位置(FIX_HISTORY 185): 損切りが置けて(今の決まり=K53 ○)、かつ利確が2倍以上の時だけ○。"""
    ans, text = CUR[0]
    if ans == UNK: return C.A(UNK, text, C.NOMAT)
    return C.A(ans, text)


def recompute(T, facts):
    old = C.line_axis, C.indicator_item, C.item_from_table, C.assemble
    old09 = C.k09
    NEW = [None]

    def k09(sg, extreme, close, atr, h4, dl, zone, zone_name, zone_why="", daily=None, broken=False):
        a, reached = old09(sg, extreme, close, atr, h4, dl, zone, zone_name, zone_why, daily, broken)
        if not zone_name.startswith("戻りの帯B"): return a, reached           # 比べる列の K09_A は今のまま
        w = NEW[0]
        got = ([zone_name] if zone == OK else []) + (["日足の戻りの帯"] if daily is not None and daily["ans"] == OK else []) + [f"{n} {px:.3f}" for n, px in w["lines"]]
        why = f"K09_fix_wide(戻りの先から場面の時刻まで) / 届いた物: {'、'.join(got) or '無し'}"
        if not w["lines"] and "届いたが終値で抜けた" in a["why"]: why += " / 上の足の線は届いたが終値で抜けた(戻りの先の端の値段で見る決まりのまま)"
        if extreme is None: why += " / 戻りの先=無し"
        return C.A(w["K09"], why), got

    def assemble(f, other):
        CUR[0] = f["risk"]; NEW[0] = f["k09w"]
        return old[3](f, other)
    C.k09 = k09
    C.line_axis = lambda sr, k17, k17_why: C.A(OK, "場面の線を線の軸に数える(m3)"); C.indicator_item = indicator
    C.item_from_table, C.assemble = risk_item, assemble
    try: return TB.recompute(T, facts)
    finally: C.line_axis, C.indicator_item, C.item_from_table, C.assemble = old; C.k09 = old09


def bp_main():
    m = pd.read_csv(TAB / "step_bp_main.csv", comment="#", dtype=str, keep_default_na=False)
    assert m.id.is_unique
    return {r["id"]: r for r in m.to_dict("records")}


def risk(i, k53, k56, bp):
    """-> (答え, 文, どちらの値段で測ったか)。k56 = 行の値段の s6×t10 の2倍(○/×/置けない)。"""
    r = bp.get(i)
    if r is not None and r["倍率"]:
        two, basis, rr = float(r["倍率"]) >= 2 - 1e-9, f"step_bp_main の {r['形']}", f"入る {r['入る値段']} 損切り {r['損切り']} 利確 {r['利確']} = {r['倍率']}倍"
    elif k56 in (OK, NG): two, basis, rr = k56 == OK, "行の値段", "行の値段(s6・t10)"
    else: return UNK, "損切りか利確の値段が無い", "値段が無い"
    if k53 not in (OK, NG): return UNK, "損切りが置けない: " + rr, basis
    return yn(k53 == OK and two), f"損切りの置き方={k53}、2倍以上={yn(two)}({rr})", basis


def same_break():
    """9,585 行のうち、三角の抜けと同じ組(step_bn_events の event_id: 同じ向き・30分以内・値段が5分足ATR×0.25以内)で、三角の抜けが行の時刻以前の行。"""
    e = pd.read_csv(TAB / "step_bn_events.csv.gz", comment="#", dtype=str, keep_default_na=False)
    tri = e[e.src == "三角"]; got = {}; later = set()
    by = {k: g for k, g in tri.groupby(["event_id", "side"])}
    for r in e[e.src == "行"].itertuples(index=False):
        g = by.get((r.event_id, r.side))
        if g is None: continue
        use = g[g.brk_t <= r.t]
        if len(use): got[r.id] = list(use.id)
        else: later.add(r.id)
    return got, later


# K41 の主の列
def derived(folder, match, own):
    k41 = pickles(folder, "k41_*of2.pkl"); assert len(k41) == 9585
    out = []
    for p in PER:
        base = read("items45_{p}.csv.gz", p); ids = base.index
        bi = read("step_bi_table.csv.gz", p).reindex(ids); b2 = read("step_bi2_table.csv.gz", p).reindex(ids); b3 = read("step_bi3_table.csv.gz", p).reindex(ids)
        bd3 = read("step_bd3_table.csv.gz", p).reindex(ids); bu = read("step_bu_neck.csv.gz", p).reindex(ids); k4 = read("step_bs_k40.csv.gz", p).reindex(ids)
        old = read("step_bm_derived.csv.gz", p).reindex(ids)
        for i in ids:
            r, n2, n3 = bi.loc[i], b2.loc[i], b3.loc[i]; o = dict(id=i, period=p)
            a1 = r.k31B_reach50 == OK; bc = int(r.k30B_n) - a1
            assert bc == int(r.k30A_n) - (r.k31A_reach50 == OK) and 0 <= bc <= 2, i
            o.update(k30_BC=bc, k30C_n=bc + (n3.k31C_reach50_fix == OK), k30C_inzone_n=bc + (n3.k31C_in_zone_fix == OK))
            o["K22_all3"] = yn(all(n2[f"k22_{k}_near_2"] == OK for k in ("slant", "horizontal", "neck")))
            hit = match.get(i)
            o.update(tri_ids=" ".join(hit or []), K25_main=own[hit[0]]["K25"] if hit else r.k25a_dir, K33_main=own[hit[0]]["K33"] if hit else bd3.at[i, "k33_now"])
            o.update(K25_src="三角の線(step_bn3_own)" if hit else "k25a_dir", K33_src="三角の線(step_bn3_own)" if hit else "k33_now")
            name = old.at[i, "K38_name_main"]; neck = name.split("(")[0] in NECK
            clear = neck and bu.at[i, "neck_is_extreme"] == OK and bu.at[i, "neck_head_out"] != NG
            o.update(K38_name=name, K38_name_only=NG if name == "なし" else OK, K38_kind="首の型" if neck else "型なし" if name == "なし" else "線の型",
                     K38_main=yn(clear) if neck else yn(name != "なし"))
            o["K38_with_line"] = OK if neck and n2.k38_name_slope else o["K38_main"]
            q = k4.loc[i]; got = q.K40_harami == OK
            o.update({f"K40_candle_{c}": q[f"K40_harami_candle_{c}"] for c in ("name", "tf", "t")}, K40_zone_kind=q.K40_harami_zone_kind, K40_zone_lo=q.K40_harami_zone_lo, K40_zone_hi=q.K40_harami_zone_hi)
            o.update(K41_main=(OK if q.K40_harami_candle_name else NG) if got else k41[i]["K41_now5"], K41_source="K40の足" if got else "今の5分足(K40が×)",
                     K41_name=q.K40_harami_candle_name if got else k41[i]["name"])
            out.append(o)
    d = pd.DataFrame(out); save("step_bm2_derived.csv.gz", d)
    return d


def triangles(folder, MAP, own):
    W = pickles(folder, "k09.pkl")
    X = pickles(folder, "tri_*of2.pkl"); tri = pd.read_csv(TAB / "step_bn_items2.csv.gz", comment="#", dtype=str, keep_default_na=False)
    old = read("step_bm_items_tri.csv.gz", "halfyear"); assert len(X) == len(tri) == 397
    rows, tab, facts, extra = [], [], {}, {}; bp = bp_main()
    for b in tri.to_dict("records"):
        i = b["id"]; x = X[i]; q = x["run1"]
        o = old.loc[i].to_dict(); o = dict(id=i, **o)
        bc = int(q["k30B_n"]) - (q["k31B_reach50"] == OK); assert bc == int(q["k30A_n"]) - (q["k31A_reach50"] == OK), i
        got = x["K40_harami"] == OK
        o.update(K06=x["K06_fix_after_rise_only"], K14=x["k14_scene_held_fix"], K20=x["k20_no_loss_true"], K22=x["k22_slant_near_2"], K25=own[i]["K25"], K33=own[i]["K33"],
                 K31=x["k31C_in_zone_fix"], K30=OK if bc + (x["k31C_reach50_fix"] == OK) >= 2 else NG, K40=x["K40_harami"],
                 K41=(OK if x["K40_harami_candle_name"] else NG) if got else x["K41_now5"])
        e = dict(k30C_n=bc + (x["k31C_reach50_fix"] == OK), K22_all3=yn(all(x[f"k22_{k}_near_2"] == OK for k in ("slant", "horizontal", "neck"))), K40_candle_name=x["K40_harami_candle_name"],
                 K40_candle_t=x["K40_harami_candle_t"], K40_candle_tf=x["K40_harami_candle_tf"], K40_zone_kind=x["K40_harami_zone_kind"], K40_zone_lo=x["K40_harami_zone_lo"],
                 K40_zone_hi=x["K40_harami_zone_hi"], K41_source="K40の足" if got else "今の5分足(K40が×)", K41_name=x["K40_harami_candle_name"] if got else x["k41_name"])
        rows.append(o); extra[i] = e
        t = {k: b.get(k, "") for k in TB.OTHER}; t.update(id=i, K31=NG if o["K31"] == "対象外" else o["K31"], K33=o["K33"], K40=o["K40"], K31_why="(別の表の答え)", K53_why="損切り s6")
        tab.append(t); f = x["facts"]; rk = risk(i, t["K53"], o["K56"], bp)
        facts[i] = dict(f, facts=dict(patched(f["facts"], q["K01_agree"], q["k45_state_verdict"]), risk=rk[:2], k09w=W[i]))
        o.update({c: W[i][c] for c in ("K09", "K09_name", "K09_px", "K09_bars_ago", "K09_now", "K09_fix", "K09_fix24")})
        e.update({"K47_損切りの位置": rk[0], "K47_リスク位置_old": t["K53"], "K47_リスク位置_basis": rk[2]})
    R = recompute(pd.DataFrame(tab), facts).set_index("id")
    for o in rows:
        for m in MAP[MAP.file == "recompute"].itertuples(): o[m.item] = R.at[o["id"], m.column]
    t = pd.DataFrame(rows); t = pd.concat([t, pd.DataFrame([extra[i] for i in t.id])], axis=1); save("step_bm2_items_tri.csv.gz", t)
    return t


def main(folder):
    MAP = pd.read_csv(TAB / "step_bm2_map.csv", dtype=str, keep_default_na=False)
    own3 = pd.read_csv(TAB / "step_bn3_own.csv.gz", comment="#", dtype=str, keep_default_na=False)
    own = {r.id: dict(K25=r.K25_own, K33=r.K33_own) for r in own3.itertuples(index=False)}
    match, later = same_break(); bp = bp_main(); W = pickles(folder, "k09.pkl")
    derived(folder, match, own)
    frames = []
    for p in PER:
        base = read("items45_{p}.csv.gz", p); ids = base.index
        prev = read("step_bm_items.csv.gz", p).reindex(ids)
        o = pd.DataFrame(dict(id=ids, period=p, time_utc=base.time_utc.values, side=base.side.values, tf=base.tf.values))
        for m in MAP.itertuples():
            if m.file == "recompute": continue
            parts = [B1.col(m.file, c, p, ids) for c in m.column.split("|")]
            raw = parts[0] if len(parts) == 1 else parts[0].str.cat(parts[1:], sep="|")
            o[m.item] = [convert(m.convert, x) for x in raw]; o[f"{m.item}_raw"] = raw.values
        o = pd.concat([o, prev[[c for c in prev.columns if c.startswith(("bi_", "bi2_"))]].reset_index(drop=True)], axis=1)
        T = TB.base_table(p); assert list(T.id) == list(ids)
        for k in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53"):
            new = o[k].values
            if k in ("K31", "K36"): new = np.where(new == "対象外", NG, new)
            if k == "K31": T["K31_why"] = np.where(new != T[k].values, "(別の表の答え)", T["K31_why"].values)
            T[k] = np.where(new != "", new, T[k].values)
        T["K53_why"] = "損切り s6"
        facts = TB.load_facts(p); bh = read("step_bh_table.csv.gz", p); bi = read("step_bi_table.csv.gz", p)
        bx = read("step_bx_fix.csv.gz", p)
        k53 = dict(zip(T.id, T.K53)); risks = {i: risk(i, k53[i], o.K56.iat[n], bp) for n, i in enumerate(ids)}
        facts = {i: dict(facts[i], facts=dict(patched(facts[i]["facts"], bh.at[i, "K01_agree"], bi.at[i, "k45_state_verdict"]), risk=risks[i][:2], k09w=W[i])) for i in ids}
        R = recompute(T, facts); assert list(R.id) == list(ids)
        for c in ("name", "px", "bars_ago"): o[f"K09_{c}"] = read("step_by_k09.csv.gz", p)[f"K09_fix_wide_{c}"].reindex(ids).values
        for c in ("K09_now", "K09_fix", "K09_fix24"): o[c] = read("step_by_k09.csv.gz", p)[c].reindex(ids).values
        assert (R.K09.values == o.K09.values).all()
        o["K13"] = bx.K13_fix.reindex(ids).values; o["K13_raw"] = o["K13"]
        o["K49_line2"] = bx.K49_line2.reindex(ids).values
        o["K47_リスク位置_old"] = prev["K47_損切りの位置"].values; o["K47_リスク位置_basis"] = [risks[i][2] for i in ids]
        for m in MAP[MAP.file == "recompute"].itertuples():
            o[m.item] = R[m.column].values; o[f"{m.item}_raw"] = R[m.column].values
        for c in R.columns:
            if c.startswith(("K47_", "K49_", "K50_")) and not c.endswith("_why"): o[c] = R[c].values
        frames.append(o)
    out = pd.concat(frames, ignore_index=True); assert len(out) == 9585 and out.id.nunique() == 9585
    save("step_bm2_items.csv.gz", out)
    print("K47 損切りの位置 前", out["K47_リスク位置_old"].value_counts().to_dict(), "後", out["K47_損切りの位置"].value_counts().to_dict(), out["K47_リスク位置_basis"].value_counts().to_dict())
    tri = triangles(folder, MAP, own)
    rows, ch = [], []
    old_tri = read("step_bm_items_tri.csv.gz", "halfyear")
    for p, g, prev in [(p, out[out.period == p], read("step_bm_items.csv.gz", p)) for p in PER] + [("sankaku", tri, old_tri)]:
        for m in MAP.itertuples():
            v = g[m.item].values; was = prev[m.item].reindex(g.id).values
            n = dict(maru=int((v == OK).sum()), batsu=int((v == NG).sum()), wakaranai=int((v == UNK).sum()), taishougai=int((v == "対象外").sum()),
                     mada=int((v == "まだ").sum()), okenai=int((v == "置けない").sum()), tsukerarenai=int((v == "付けられない").sum()))
            n["other"] = len(g) - sum(n.values())
            rows.append(dict(period=p, item=m.item, rows=len(g), **n, one_side=int(n["maru"] == 0 or n["batsu"] == 0)))
            ch.append(dict(period=p, item=m.item, changed=int((v != was).sum()), ox_changed=int(((v != was) & np.isin(v, [OK, NG]) & np.isin(was, [OK, NG])).sum()),
                           maru_before=int((was == OK).sum()), maru_after=n["maru"], batsu_before=int((was == NG).sum()), batsu_after=n["batsu"]))
    pd.DataFrame(rows).to_csv(TAB / "step_bm2_counts.csv", index=False); c = pd.DataFrame(ch); c.to_csv(TAB / "step_bm2_changes.csv", index=False)
    s = c.assign(sec=np.where(c.period == "sankaku", "tri", "line")).groupby(["sec", "item"], sort=False)[["changed", "maru_before", "maru_after"]].sum()
    print(s[s.changed > 0].to_string())
    print("同じ抜けの行", len(match), "三角の抜けが行より後なので当てない", len(later))


if __name__ == "__main__":
    main(sys.argv[1])
