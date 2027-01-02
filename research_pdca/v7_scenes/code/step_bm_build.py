"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM(D61): 1場面1行の45項目の表。答えは tables/step_bm_map.csv の指す列だけから作る。
python -B step_bm_build.py DIR   (DIR に k40_*.pkl)。勝ち負けは数えない。行は減らさない。"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("step_be_table_bm", HERE / "code/step_be_table.py"); TB = importlib.util.module_from_spec(sp); sp.loader.exec_module(TB)
pd, np, C = TB.pd, TB.np, TB.C
TAB = HERE / "tables"
PER = ("halfyear", "2y_extra")
OK, NG, UNK = "○", "×", "分からない"
_c = {}


def read(name, p):
    """ファイル名の {p} は期間。id で引ける形にする。"""
    f = name.replace("{p}", p)
    if f not in _c: _c[f] = pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
    return _c[f]


def col(spec_file, column, p, ids, missing=""):
    t = read(spec_file, p)
    return t[column].reindex(ids).fillna(missing)


def convert(kind, v):
    if kind == "count2": return NG if v in ("0", "1") else OK if v != "" else ""
    if kind == "k36": return OK if v == "○" else "まだ" if v == "まだ" else NG if v else ""
    if kind == "k13": return OK if all(x in ("上げ", "下げ", "レンジ") for x in v.split("|")) else UNK
    if kind == "k22": return OK if v == "5" else NG
    if kind == "k38": return NG if v == "なし" else OK
    if kind == "k45": return "まだ" if v == "待ち" else UNK if v == "決まらない" else v
    if kind == "all": return OK if all(x == OK for x in v.split("|")) else NG
    assert kind == "", kind
    return v


# K52 K54 K57 の主の列
def derived(folder):
    K40 = {}
    for f in Path(folder).glob("k40_*.pkl"): K40.update(pickle.loads(f.read_bytes()))
    out = []
    for p in PER:
        base = read("items45_{p}.csv.gz", p); ids = base.index
        ba = read("step_ba_{p}.csv.gz", p).reindex(ids); b3 = read("step_ba3_{p}.csv.gz", p).reindex(ids)
        t10 = read("step_ba5_t10.csv.gz", p).reindex(ids); be = read("step_be_{p}.csv.gz", p).reindex(ids)
        for i in ids:
            a, b, t = ba.loc[i], b3.loc[i], t10.loc[i]; sg = 1 if base.at[i, "side"] == "買い" else -1
            o = dict(id=i, period=p, rep_type=a.rep_type, line_now=a.line_now, k53_right_px=a.k53_right_px, atr_m5_pips=a.atr_m5_pips, s6_ok=b.s6_ok, s6_px=b.s6_px, t10_px=t.t10_px, t10_src=t.t10_src)
            if b.s6_ok != "置ける": o.update(K53_s6="置けない", K54_s6="置けない")
            else:
                v = float(b.s6_px); line = float(a.line_now); a5 = float(a.atr_m5_pips) / 100; out_line = sg * (line - v)
                if a.rep_type == "1": k = out_line >= .5 * a5 - 6e-4
                elif a.rep_type == "4": k = out_line > 1e-6
                else: k = sg * (float(a.k53_right_px) - v) > 1e-6
                o.update(K53_s6=OK if k else NG, K54_s6=OK)
            have = b.s6_ok == "置ける" and t.t10_px != ""
            o["K52_s6t10"] = OK if have else "置けない"
            o["K57_t10"] = OK if t.t10_px != "" else "置けない"
            o["K57_t10_major"] = "置けない" if t.t10_px == "" else NG if t.t10_src == "1時間足の小さい山谷" else OK
            k = K40[i]
            assert k["K40_h3"] == base.at[i, "K40"], (i, k["K40_h3"], base.at[i, "K40"])
            o.update({n: k[n] for n in ("line_tf", "scene_tf", "atr_line_pips", "atr_scene_pips", "k31_void", "K40_h5", "K40_h6", "K40_h56", "K40_h5_why", "K40_h6_why")})
            nm = read("step_bi_table.csv.gz", p).at[i, "k38_name"]; sl = read("step_bi2_table.csv.gz", p).at[i, "k38_name_slope"]
            o["K38_name_main"] = sl if sl and (nm == "なし" or "三角" in nm or "ウェッジ" in nm) else nm
            out.append(o)
    d = pd.DataFrame(out)
    (TAB / "step_bm_derived.csv.gz").unlink(missing_ok=True); d.to_csv(TAB / "step_bm_derived.csv.gz", index=False, compression="gzip")
    return d


def main(folder):
    derived(folder)
    MAP = pd.read_csv(TAB / "step_bm_map.csv", dtype=str, keep_default_na=False)
    old_axis = C.line_axis
    frames = []
    for p in PER:
        base = read("items45_{p}.csv.gz", p); ids = base.index
        o = pd.DataFrame(dict(id=ids, period=p, time_utc=base.time_utc.values, side=base.side.values, tf=base.tf.values))
        for m in MAP.itertuples():
            if m.file == "recompute": continue
            parts = [col(m.file, c, p, ids) for c in m.column.split("|")]
            raw = parts[0] if len(parts) == 1 else parts[0].str.cat(parts[1:], sep="|")
            o[m.item] = [convert(m.convert, x) for x in raw]; o[f"{m.item}_raw"] = raw.values
        bi = read("step_bi_table.csv.gz", p).reindex(ids)                 # BI の列は全部そのまま並べる
        o = pd.concat([o, bi[[c for c in bi.columns if c not in ("time_utc", "side", "tf") and not c.endswith(("_why", "_swings"))]].add_prefix("bi_").reset_index(drop=True)], axis=1)
        b2 = read("step_bi2_table.csv.gz", p).reindex(ids)
        o = pd.concat([o, b2[[c for c in b2.columns if c not in ("time_utc", "side", "tf") and not c.endswith(("_why", "_swings"))]].add_prefix("bi2_").reset_index(drop=True)], axis=1)
        # K47〜K50・K09: 対応表の K の答えを recompute に入れる
        T = TB.base_table(p)
        assert list(T.id) == list(ids)
        for k in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53"):
            new = o[k].values
            if k in ("K31", "K36"): new = np.where(new == "対象外", NG, new)
            if k == "K31": T["K31_why"] = np.where(new != T[k].values, "(別の表の答え)", T["K31_why"].values)
            T[k] = np.where(new != "", new, T[k].values)
        T["K53_why"] = "損切り s6"
        facts = TB.load_facts(p)
        C.line_axis = lambda sr, k17, k17_why: C.A(OK, "場面の線(抜けて戻って返した線)を線の軸に数える(m3)")
        R = TB.recompute(T, facts)
        C.line_axis = old_axis
        R1 = TB.recompute(T, facts)                       # 線の軸が前の形(比べる列)
        assert list(R.id) == list(ids)
        for m in MAP[MAP.file == "recompute"].itertuples():
            o[m.item] = R[m.column].values; o[f"{m.item}_raw"] = R[m.column].values
        o["K49_line_old"] = R1.K49.values
        for c in R.columns:
            if c.startswith(("K47_", "K49_", "K50_")) and not c.endswith("_why"): o[c] = R[c].values
        # 比べる列: K40 を場面の線の帯の版(h56)にした時の K48〜K50
        T2 = T.copy(); T2["K40"] = read("step_bm_derived.csv.gz", p)["K40_h56"].reindex(ids).values
        C.line_axis = lambda sr, k17, k17_why: C.A(OK, "m3")
        R2 = TB.recompute(T2, facts); C.line_axis = old_axis
        for k in ("K48", "K49", "K50"): o[f"{k}_if_K40_h56"] = R2[k].values
        frames.append(o)
    out = pd.concat(frames, ignore_index=True)
    assert len(out) == 9585 and out.id.nunique() == 9585
    (TAB / "step_bm_items.csv.gz").unlink(missing_ok=True); out.to_csv(TAB / "step_bm_items.csv.gz", index=False, compression="gzip")
    # 三角の抜け(step_bn_items2)は別の表。行の場面の 9,585 行には混ぜない
    tri = pd.read_csv(TAB / "step_bn_items2.csv.gz", comment="#", dtype=str, keep_default_na=False)
    tri = tri[["id", "time_utc", "side", "tf", "name", "name_b"] + list(MAP["item"])]
    (TAB / "step_bm_items_tri.csv.gz").unlink(missing_ok=True); tri.to_csv(TAB / "step_bm_items_tri.csv.gz", index=False, compression="gzip")
    rows = []
    for p, g in [(p, out[out.period == p]) for p in PER] + [("sankaku", tri)]:
        for m in MAP.itertuples():
            v = g[m.item]; n = dict(maru=int((v == OK).sum()), batsu=int((v == NG).sum()), wakaranai=int((v == UNK).sum()), taishougai=int((v == "対象外").sum()),
                                    mada=int((v == "まだ").sum()), okenai=int((v == "置けない").sum()), tsukerarenai=int((v == "付けられない").sum()))
            n["other"] = len(g) - sum(n.values())
            rows.append(dict(period=p, item=m.item, rows=len(g), **n, one_side=int(n["maru"] == 0 or n["batsu"] == 0)))
    cnt = pd.DataFrame(rows); cnt.to_csv(TAB / "step_bm_counts.csv", index=False)
    print(cnt.to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
