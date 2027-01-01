"""実験。観測専用 / READY通知不可 / 売買未使用。手順DI: 45項目の ○× と入った後の動きを、1行1場面でつなぐ。勝ち負けの合計・割合・平均は出さない。
入力: tables/step_ck_items.csv.gz(○×)、step_dd_all_after_{0..3,cf}.csv.gz(1分ごとの記録)、あれば step_cx2_trirows.csv.gz(三角の確かめ後の ○×)
出力: tables/step_di_join_after.csv.gz(キー = id・形・入る時刻。入った後の結果が入っている)
後_ の列: 記録の分数 / 最後の分 / 打ち切り(1440) / 最後のもうけ / 一番の得 / 一番の損(損切り幅=1) / 印が最初に出た分とその時のもうけ。
利確と損切りのどちらに着いたかの列は無い(記録は着く足の手前で終わる)。画面には行数・重なり・つながらない行だけ出す。
python -B step_di_join.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("ddc", HERE / "code/step_dd_c.py"); A, M, np, pd = C.A, C.M, C.np, C.pd
TAB = M.TAB
KEY = ["id", "形", "入る時刻_utc"]


def read(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def moves(g):
    """1場面の記録(時刻順)-> 1行。"""
    on = dict(s1=g.miss_since_new_high >= 2, s2=g.push_pips < g.prev_push_pips, s3=g.wall_reject == 1,
              s4=(g.last_body_pips < 0) & (-g.last_body_pips > g.in_body_pips), dip=g.dip_broken_now == 1, r1=g.best_R >= 1)
    o = {"後_記録の分数": len(g), "後_最後の分": int(g["min"].iat[-1]), "後_打ち切り1440": int(len(g) == M.MAX_ROWS),
         "後_最後のもうけR": g.pl_R.iat[-1], "後_一番の得R": g.best_R.iat[-1], "後_一番の損R": min(0.0, g.pl_R.min())}
    for k, v in on.items():
        i = np.flatnonzero(v.values)
        o[f"後_{k}_分"] = int(g["min"].iat[i[0]]) if len(i) else ""
        o[f"後_{k}_もうけR"] = g.pl_R.iat[i[0]] if len(i) else ""
    return o


def main():
    I = read("step_ck_items.csv.gz")
    assert I.id.is_unique, "ck の id が重なっている"
    I["三角の行"] = np.where(I["形"] == "c", "比べる(前の形)", "")
    cf = C.cf_trades().assign(形="c_cf")
    if (TAB / "step_cx2_trirows.csv.gz").exists():
        R = read("step_cx2_trirows.csv.gz"); R = R[R.id.str.endswith("_cf")]
        assert R.id.is_unique
        cf = cf.merge(R.drop(columns=[c for c in R.columns if c in cf.columns and c != "id"]), on="id", how="left")
        has_cf = set(R.id)
    else:
        has_cf = set()
    cf["三角の行"] = "主(確かめてから)"
    X = pd.concat([I, cf], ignore_index=True).fillna("")
    X["役"] = np.where(X["形"] == "c", "比べる", "主")
    # 記録は step_cy_trades(と確かめ後の表)の入り方で作った。○× の表の入り方と違えばつながない
    old = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, dtype=str, keep_default_na=False)
    old = pd.concat([old[["id", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"]], C.cf_trades()]).set_index("id")
    rec = pd.concat([pd.read_csv(TAB / f"step_dd_all_after_{k}.csv.gz") for k in (0, 1, 2, 3, "cf")])
    G = {i: moves(g) for i, g in rec.groupby("id", sort=False)}
    # r1(1個分に届いた)は、記録の 2 桁丸めで 0.995〜0.999 が届いた事になるので、丸める前の印の表があればそちらを使う(三角の確かめ後は丸めた値のまま)
    S = read("step_dd_signs_after.csv.gz").set_index("id")
    at = {i: dict(zip(g["min"], g.pl_R)) for i, g in rec[rec.id.isin(S.index)].groupby("id", sort=False)}
    t_in = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, usecols=["id", "入る時刻_utc"]).set_index("id")["入る時刻_utc"]
    for i in at:
        t = S.at[i, "r1_time"]
        m_ = "" if t == "" else int((pd.Timestamp(t) - pd.Timestamp(t_in[i])).total_seconds() // 60)
        G[i]["後_r1_分"], G[i]["後_r1_もうけR"] = m_, ("" if t == "" else at[i][m_])

    def state(r):
        o = old.loc[r.id] if r.id in old.index else None
        if o is None: return "入り方の表に無い(記録が要る)"
        if o["入る時刻_utc"][:16] != r["入る時刻_utc"][:16] or any(abs(float(o[c]) - float(r[c])) > 5e-4 for c in ("入る値段", "損切り", "利確")):
            return "○× の表と入り方が違う(記録の取り直しが要る)"
        if r.id in G: return ""
        if r.get("数える組", "").startswith("落ちた"): return "落ちた行(数えない)は記録していない"
        return "最初の1分足で損切りか利確に届く(記録0分)"

    X["つながらない理由"] = [state(r) for _, r in X.iterrows()]
    X["○×の有無"] = ["有" if (r.形 != "c_cf" or r.id in has_cf) else "無(三角の確かめ後の45項目の表がまだ無い)" for r in X.itertuples()]
    keys = lambda f: set(pd.read_csv(TAB / f).id)
    base = lambda i: i.replace("_cf", "")
    for col, ids in (("印_FINAL32の最後20", set(A.FINAL20)), ("印_隠した48", keys("step_dd_blind_key_after.csv")), ("印_確かめ96", keys("step_dd_c_key_after.csv"))):
        b = {base(i) for i in ids}
        X[col] = [int(base(i) in b) for i in X.id]
    M2 = pd.DataFrame([G[i] if i in G and not why else {} for i, why in zip(X.id, X["つながらない理由"])])
    X = pd.concat([X.reset_index(drop=True), M2], axis=1)
    for c in M2.columns:
        if c.endswith("分") or c.endswith("分数") or c.endswith("1440"): X[c] = X[c].map(lambda v: "" if v == "" or pd.isna(v) else int(v)).astype(object)
    first = KEY + ["役", "三角の行", "数える組", "つながらない理由", "○×の有無", "印_FINAL32の最後20", "印_隠した48", "印_確かめ96"]
    X = X[first + [c for c in X.columns if c not in first]]
    assert not X.duplicated(KEY).any() and len(X) == len(I) + len(cf)
    path = TAB / "step_di_join_after.csv.gz"
    X.to_csv(path, index=False, compression=A.GZ)
    print(f"○× の表 {len(I)} 行 + 確かめ後の三角 {len(cf)} 行 = 出力 {len(X)} 行、列 {X.shape[1]}、{path.stat().st_size // 1000} KB")
    print("キー(id・形・入る時刻)の重なり 0、記録の側だけにある id", len(set(rec.id) - set(X.id)))
    print("つながった行", int((X["つながらない理由"] == "").sum()), " つながらない理由:", X["つながらない理由"][X["つながらない理由"] != ""].value_counts().to_dict())
    m = X[(X["役"] == "主") & ~X["数える組"].str.startswith("落ちた")]
    o = old.loc[m.id]
    print("主の行で、向きと入る時刻が同じ行が他にもある行数", int(o.duplicated(["向き", "入る時刻_utc"], keep=False).sum()))
    print("○× の有無:", X["○×の有無"].value_counts().to_dict(), " 印の行:", {c: int(X[c].sum()) for c in first[-3:]})
    # 手順DD の印の表と同じ時刻になっているか(cf 以外)
    bad = 0
    t = X[(X["つながらない理由"] == "") & X.id.isin(S.index)]
    for r in t[["id", "入る時刻_utc"] + [f"後_{k}_分" for k in ("s1", "s2", "s3", "s4", "dip", "r1")]].itertuples(index=False):
        for k, v in zip(("s1", "s2", "s3", "s4", "dip", "r1"), r[2:]):
            w = S.at[r[0], k + "_time"]
            bad += ("" if v == "" else str(pd.Timestamp(r[1]) + pd.Timedelta(minutes=int(v)))[:16]) != w
    print("印の表と違う時刻の数", bad)


if __name__ == "__main__":
    main()
