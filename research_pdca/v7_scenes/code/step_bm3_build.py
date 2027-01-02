"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM3: bm2 の表から K22・K25・K29・K30・K33・K38・型の抜け・三角の行をそろえ直し、K47〜K50 を作り直す。前の表は残す。行は減らさない。勝ち負け・合計は計算しない。
python -B step_bm3_build.py DIR2 DIR3  (DIR2 = tri_*of2.pkl と k09.pkl、DIR3 = in_*of4.pkl)。"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7bm2b", HERE / "code/step_bm2_build.py"); B2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B2)
TB, pd, np, C, TAB, read, convert = B2.TB, B2.pd, B2.np, B2.C, B2.TAB, B2.read, B2.convert
OK, NG, UNK, PER = B2.OK, B2.NG, B2.UNK, B2.PER
NECK = B2.NECK
CONVERGE = ("上昇ウェッジ", "下降ウェッジ", "対称三角", "上昇三角", "下降三角")
isline = lambda nm: nm in CONVERGE or "フラッグ" in nm
yn = lambda b: OK if b else NG
B2.HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BM3。勝ち負けは計算していない。決め方 ../notes/step_bm3.md\n"
BMAIN = ("K47", "K48", "K49", "K50")


def rd(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def pick(folder, pat):
    return B2.pickles(folder, pat)


# K47 K48 K49 を作り直す
# K50 を作り直す
def recompute(T, facts):
    """bm2 と同じ付け直し。facts に tri があれば、三角の線を支え・抵抗の線として数える。"""
    old_sr, old_as = C.item_sr, C.assemble
    tri = [False]

    def item_sr(reached, why, k36):
        return C.A(OK, "三角の線(K49の線の軸と同じ扱い)") if tri[0] else old_sr(reached, why, k36)

    def assemble(f, other):
        tri[0] = f.get("tri", False)
        return old_as(f, other)
    C.item_sr, C.assemble = item_sr, assemble
    try: return B2.recompute(T, facts)
    finally: C.item_sr, C.assemble = old_sr, old_as


def neck_ok(why): return "首を終値で抜けた" in why.split(" / 型の抜け")[0]


def pb_ok(why): return "型の抜け(M162)=○" in why


def with_pb(why, pb, text): return why.split(" / 型の抜け")[0] + f" / 型の抜け(M162)={pb}: {text}"


# K30 の答え
def k30_new(bk, reach_b, why, neck, pb, reach_c):
    """bk = k30B_n。-> (B と C の数, K30 の数)。前の B = 首の答え○か型の抜け○。C = 残り。"""
    old_b = neck_ok(why) or pb_ok(why); c = int(bk) - (reach_b == OK) - old_b
    assert c in (0, 1), (bk, reach_b, why)
    new_b = (neck_ok(why) and neck["clear"] == OK) if neck_ok(why) else False
    bc = c + (new_b or pb == OK)
    return bc, bc + (reach_c == OK)


def k17_text(ans, why):
    if ans == OK and "一番外=×" in why and "一番外は線の終わり側" in why:
        return why.replace("始まりが", "始まりか終わりが").replace("一番外=× 一番外は線の終わり側", "一番外=○(終わりの側)")
    return why


def k06_text(ans, side, fall, rise, state):
    f, r = float(fall), float(rise); head = f"24時間の下げ{f}ATR・上げ{r}ATR。"
    if ans == NG: return head + "買いで急落の最中か、急騰の後の急落なので×"
    if max(f, r) < 3: return head + "3倍に届かず急変なし。○"
    if side == "売り": return head + "急変はあるが、売りなので対象にならない(止めるのは急落中の買い)。○"
    return head + f"1時間足の急変の向き={state or '未記録'}で、急落中の買いに当たらない。○"


def lines(IN, DIR2):
    base = rd("step_bm2_items.csv.gz"); der = rd("step_bm2_derived.csv.gz").set_index("id"); W = pick(DIR2, "k09.pkl")
    own3 = rd("step_bn3_own.csv.gz").set_index("id"); bi = rd("step_bi_table.csv.gz").set_index("id"); b2t = rd("step_bi2_table.csv.gz").set_index("id")
    b3 = rd("step_bi3_table.csv.gz").set_index("id"); bd3 = rd("step_bd3_table.csv.gz").set_index("id"); bu = rd("step_bu_neck.csv.gz").set_index("id")
    k06 = rd("step_bs_k06.csv.gz").set_index("id"); bf2 = rd("step_bf2_table.csv.gz").set_index("id"); bp = B2.bp_main()
    k29t = rd("step_bm3_k29.csv.gz").set_index("id"); bz = rd("step_bz_check.csv.gz").set_index("id"); k56 = rd("step_bz_k56.csv").set_index("id")
    bv = rd("step_bv_rows.csv.gz").set_index("id"); bb6 = rd("step_bb6_rows.csv.gz").set_index("id")
    frames, drows = [], []
    for p in PER:
        o = base[base.period == p].reset_index(drop=True); ids = list(o.id); prev = o.copy()
        it = read("items45_{p}.csv.gz", p).reindex(ids); ba3 = read("step_ba3_{p}.csv.gz", p).reindex(ids)
        T = TB.base_table(p); assert list(T.id) == ids
        pbs = {}
        cols = {k: [] for k in ("K22", "K22_by", "K25", "K29", "K30", "K43", "K43_returned", "K43_bv", "entry_strategy_bv", "K53", "K53_second", "K28_bv", "K29_bm2", "K36_bz", "K36_flip_only", "K56_spread", "K33", "K33_name_only", "K38", "pattern_name", "K38_name_prev", "stop_inside_recent", "stop_recent_ext", "K54_swing_px", "K06_text", "K17_text")}
        why33 = []
        for n, i in enumerate(ids):
            x = IN[i]; hit = der.at[i, "tri_ids"].split(); rep = bi.at[i, "rep_type"]
            name = x["name"]; nk = x.get("neck"); oldwhy = it.at[i, "K33_why"]; why = with_pb(oldwhy, x["pb"], x["pb_text"])
            why33.append(why); pbs[i] = x["pb"]
            # K22 K25 の答え
            slant = rep == "1"; cols["K22"].append(OK if slant or hit else b2t.at[i, "k22_slant_near_2"])
            cols["K22_by"].append("三角の線" if hit else "場面の線が斜め" if slant else "斜めが2ATR以内" if b2t.at[i, "k22_slant_near_2"] == OK else "")
            cols["K25"].append(own3.at[hit[0], "K25_own"] if hit else x["k25"])
            prevk33 = prev.K33[n]; new33 = prevk33
            if not hit and prevk33 == OK and nk["clear"] != OK: new33 = NG
            cols["K33"].append(new33); cols["K33_name_only"].append(prevk33)
            bc, c30 = k30_new(bi.at[i, "k30B_n"], bi.at[i, "k31B_reach50"], oldwhy, nk, x["pb"], b3.at[i, "k31C_reach50_fix"])
            cols["K30"].append(yn(c30 >= 2))
            ro, dp = bb6.at[i, "k43_returns_ok"], bb6.at[i, "k43_depth_ok_movepre_scene"]
            # K43 K53 の答え
            cols["K43"].append(NG if NG in (ro, dp) else OK if ro == OK and dp == OK else UNK); cols["K43_returned"].append(prev.K43[n])
            cols["K43_bv"].append(bv.at[i, "K43_bv"]); cols["entry_strategy_bv"].append(bv.at[i, "entry_strategy_bv"]); cols["K28_bv"].append(bv.at[i, "K28_bv"])
            k53 = prev.K53[n]; cols["K53_second"].append(k53)
            if bi.at[i, "rep_type"] == "2" and ba3.at[i, "s6_ok"] == "置ける":        # 二つの山・底の首: 直近の5分足の山谷の外なら○
                k53 = yn((1 if prev.side[n] == "買い" else -1) * (float(ba3.at[i, "s6_swing_px"]) - float(ba3.at[i, "s6_px"])) > 1e-9)
            cols["K53"].append(k53)
            cols["K29"].append(k29t.at[i, "K29"]); cols["K29_bm2"].append(prev.K29[n]); cols["K36_bz"].append(bz.at[i, "K36_bz"]); cols["K36_flip_only"].append(bz.at[i, "K36_flip_only"])
            cols["K56_spread"].append(k56.at[i, "bz_K56_スプレッド込み"] if i in k56.index else "")
            nm = bi.at[i, "k38_name"]; neck = nm.split("(")[0] in NECK
            new_nm = nm if neck else name or "なし"
            if neck: k38 = yn(bu.at[i, "neck_is_extreme"] == OK and bu.at[i, "neck_head_out"] != NG)
            else: k38 = yn(isline(name))
            cols["K38"].append(k38); cols["pattern_name"].append(name); cols["K38_name_prev"].append(der.at[i, "K38_name"])
            drows.append(dict(id=i, period=p, pattern_name=name, K38_name=new_nm, K38_name_prev=der.at[i, "K38_name"], K38_name_only=yn(new_nm != "なし"),
                              K38_with_line=OK if neck and name else k38, K25_own_tri=" ".join(hit), k30_BC=bc, k30C_n=c30, k30C_inzone_n=bc + (b3.at[i, "k31C_in_zone_fix"] == OK),
                              pb=x["pb"], neck_name=nk["neck_name"] if nk else "", neck_extreme=nk["extreme"] if nk else "", neck_head=nk["head"] if nk else ""))
            cols["stop_inside_recent"].append(x["stop"]["flag"]); cols["stop_recent_ext"].append(x["stop"]["ext"])
            cols["K54_swing_px"].append(ba3.at[i, "s6_swing_px"] if ba3.at[i, "s6_ok"] == "置ける" else "")
            cols["K06_text"].append(k06_text(prev.K06[n], prev.side[n], k06.at[i, "br_fall_atr"], k06.at[i, "br_rise_atr"], bf2.at[i, "K06_now_state"]))
            cols["K17_text"].append(k17_text(prev.K17[n], it.at[i, "K17_why"]))
        for k, v in cols.items(): o[k] = v
        facts = TB.load_facts(p); bh = read("step_bh_table.csv.gz", p); bit = read("step_bi_table.csv.gz", p)
        k53 = dict(zip(ids, o.K53)); risks = {i: B2.risk(i, k53[i], o.K56.iat[n], bp) for n, i in enumerate(ids)}
        fx = {i: dict(facts[i], pattern_break=pbs[i], facts=dict(B2.patched(facts[i]["facts"], bh.at[i, "K01_agree"], bit.at[i, "k45_state_verdict"]), risk=risks[i][:2], k09w=W[i])) for i in ids}
        for k in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53"):
            new = o[k].values
            if k in ("K31", "K36"): new = np.where(new == "対象外", NG, new)
            if k == "K31": T["K31_why"] = np.where(new != T[k].values, "(別の表の答え)", T["K31_why"].values)
            T[k] = np.where(new != "", new, T[k].values)
        T["K33_why"] = why33; T["K53_why"] = "損切り s6"
        R = recompute(T, fx); assert list(R.id) == ids
        for c in R.columns:
            if c in BMAIN or c.startswith(("K47_", "K49_", "K50_")) and not c.endswith("_why"):
                if c in BMAIN: o[c] = R[c].values; o[f"{c}_raw"] = R[c].values
                else: o[c] = R[c].values
        assert (R.K09.values == o.K09.values).all()
        frames.append(o)
    out = pd.concat(frames, ignore_index=True); assert len(out) == 9585 and out.id.nunique() == 9585
    B2.save("step_bm3_items.csv.gz", out); B2.save("step_bm3_derived.csv.gz", pd.DataFrame(drows))
    return out


def triangles(IN, DIR2):
    X = pick(DIR2, "tri_*of2.pkl"); W = pick(DIR2, "k09.pkl"); tri = rd("step_bn_items2.csv.gz").set_index("id"); old = rd("step_bm2_items_tri.csv.gz")
    it = rd("step_bn_items.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id"); bp = B2.bp_main(); own3 = rd("step_bn3_own.csv.gz").set_index("id")
    assert len(old) == 397
    k29t = rd("step_bm3_k29.csv.gz").set_index("id"); k56 = rd("step_bz_k56.csv").set_index("id")
    rows, tab, facts = [], [], {}
    for o in old.to_dict("records"):
        i = o["id"]; x = X[i]; q = x["run1"]; y = IN[i]; b = tri.loc[i].to_dict(); sg = 1 if bl.at[i, "c_side"] == "上" else -1
        oldwhy = it.at[i, "K33_why"]
        nk = None
        if neck_ok(oldwhy): nk = y["neck"]
        bc, c30 = k30_new(q["k30B_n"], q["k31B_reach50"], oldwhy, nk, y["pb"], x["k31C_reach50_fix"])
        stop_ok = bl.at[i, "c_stop_ok"] == "置ける"; t10 = bl.at[i, "c_t10_px"]
        o["K43_returned"] = o["K43"]; o["K53_second"] = o["K53"]; o["K43_bv"] = o["entry_strategy_bv"] = o["K28_bv"] = ""; o["K29_bm2"] = o["K29"]; o["K29"] = k29t.at[i, "K29"]; o["K36_bz"] = ""; o["K36_flip_only"] = ""; o["K56_spread"] = k56.at[i, "bz_K56_スプレッド込み"] if i in k56.index else ""
        o["K33_name_only"] = o["K33"]; o["K25"] = y["k25"]; o["K38_name_prev"] = y["prev_name"]; o["pattern_name"] = y["name"]
        o["K38"] = yn(isline(y["name"])); o["K22"] = OK; o["K22_by"] = "三角の線"; o["K30"] = yn(c30 >= 2); o["k30C_n"] = c30
        o["K45"] = convert("k45", q["k45_state_verdict"]); o["K52"] = OK if stop_ok and t10 != "" else "置けない"
        o["stop_inside_recent"] = y["stop"]["flag"]; o["stop_recent_ext"] = y["stop"]["ext"]; o["K54_swing_px"] = y["swing_px"] if stop_ok else ""
        o["K06_text"] = k06_text(o["K06"], "買い" if sg > 0 else "売り", y["fall"], y["rise"], ""); o["K17_text"] = k17_text(o["K17"], b.get("K17_why", ""))
        rows.append(o)
        t = {k: b.get(k, "") for k in TB.OTHER}; t.update(id=i, K31=NG if o["K31"] == "対象外" else o["K31"], K33=o["K33"], K40=o["K40"], K31_why="(別の表の答え)", K53_why="損切り s6")
        t["K33_why"] = with_pb(b.get("K33_why", ""), y["pb"], y["pb_text"])
        tab.append(t); f = x["facts"]; rk = B2.risk(i, t["K53"], o["K56"], bp)
        facts[i] = dict(f, pattern_break=y["pb"], facts=dict(B2.patched(f["facts"], q["K01_agree"], q["k45_state_verdict"]), risk=rk[:2], k09w=W[i], tri=True))
    R = recompute(pd.DataFrame(tab), facts).set_index("id")
    t = pd.DataFrame(rows)
    for c in R.columns:
        if c in BMAIN or c.startswith(("K47_", "K49_", "K50_")) and not c.endswith("_why") and not c.startswith("K47_リスク"): t[c] = [R.at[i, c] for i in t.id]
    B2.save("step_bm3_items_tri.csv.gz", t.fillna(""))
    return t


def main(DIR2, DIR3):
    IN = pick(DIR3, "in_*of4.pkl"); assert len(IN) == 9585 + 397, len(IN)
    # 三角の首の型(K30 の B が首で○だった三角の行)
    it = rd("step_bn_items.csv.gz"); need = [r.id for r in it.itertuples() if neck_ok(r.K33_why)]
    if need:
        S = importlib.util.spec_from_file_location("v7bm3in", HERE / "code/step_bm3_inputs.py"); N = importlib.util.module_from_spec(S); S.loader.exec_module(N)
        m1, c = N.BU.S.load(N.BI.CACHE); d = N.read.prep(c); bl = rd("step_bl_tri.csv.gz").set_index("id")
        for i in need:
            y = bl.loc[i]; IN[i]["neck"] = N.neck_clear(d, dict(id=i, time_utc=y.c_break_t, side="買い" if y.c_side == "上" else "売り", tf=it.set_index("id").at[i, "tf"]))
    print("三角で首の答え○の行", len(need))
    out = lines(IN, DIR2); t = triangles(IN, DIR2)
    old = rd("step_bm2_items.csv.gz"); oldt = rd("step_bm2_items_tri.csv.gz"); ch = []
    for sec, a, b in (("line", old, out), ("sankaku", oldt, t.fillna(""))):
        assert list(a.id) == list(b.id)
        for k in [c for c in a.columns if c.startswith("K") and c[1:3].isdigit() and len(c) == 3] + ["K47_支え・抵抗", "K47_型"]:
            if k not in a or k not in b: continue
            u, v = a[k].values.astype(str), b[k].values.astype(str); m = u != v
            ch.append(dict(sec=sec, item=k, changed=int(m.sum()), maru_before=int((u == OK).sum()), maru_after=int((v == OK).sum()), batsu_before=int((u == NG).sum()), batsu_after=int((v == NG).sum())))
    c = pd.DataFrame(ch); c.to_csv(TAB / "step_bm3_changes.csv", index=False); print(c[c.changed > 0].to_string(index=False))
    d = rd("step_bm3_derived.csv.gz")
    m = rd("step_bm3_map.csv"); rows = []
    for p, g in [("halfyear", out[out.period == "halfyear"]), ("2y_extra", out[out.period == "2y_extra"]), ("sankaku", t.fillna(""))]:
        for k in m.item:
            v = g[k]; n = {a: int((v == b).sum()) for a, b in zip("maru batsu wakaranai taishougai mada okenai tsukerarenai".split(), [OK, NG, UNK, "対象外", "まだ", "置けない", "付けられない"])}
            n["other"] = len(g) - sum(n.values()); rows.append(dict(period=p, item=k, rows=len(g), **n, one_side=int(n["maru"] == 0 or n["batsu"] == 0)))
    pd.DataFrame(rows).to_csv(TAB / "step_bm3_counts.csv", index=False)
    print("K56_spread", out.K56_spread.value_counts().to_dict(), "三角", t.K56_spread.value_counts().to_dict())
    print("型の名前が変わった行(線9585)", int((d.K38_name != d.K38_name_prev).sum()), "三角397", int((t.pattern_name != t.K38_name_prev).sum()), t.pattern_name.value_counts().to_dict())
    print("stop_inside_recent", out.stop_inside_recent.value_counts().to_dict(), "三角", t.stop_inside_recent.value_counts().to_dict())
    print("K22_by", out.K22_by.value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
