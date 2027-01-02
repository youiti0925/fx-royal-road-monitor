"""実験。観測専用 / 売買未使用。K40 の足の先から帯までの距離と、K24 の帯からの離れた幅を 1 分足(Bid)から数える。勝ち負けは読まない。
fr6・gb2 のコードは呼ばない(別の計算)。表の時刻だけ使う。時刻は UTC で足の終わり。使う足は入る時刻より前だけ。
python3 -B code/step_ck_extra.py -> tables/step_ck_extra.csv.gz(読む表の名前は step_ck_swap.py。足の置き場は環境変数 OHLC_DIR で替えられる)"""
import gzip
import importlib.util
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd

H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; DATA = Path(os.environ.get("OHLC_DIR", H.parents[1] / "data/ohlc")); LIMIT = pd.Timestamp("2024-02-01")
_sw = importlib.util.spec_from_file_location("step_ck_swap", Path(__file__).resolve().parent / "step_ck_swap.py"); SW = importlib.util.module_from_spec(_sw); _sw.loader.exec_module(SW)
_mk = importlib.util.spec_from_file_location("step_marks", Path(__file__).resolve().parent / "step_marks.py"); MK = importlib.util.module_from_spec(_mk); _mk.loader.exec_module(MK)
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def minutes():
    files = [DATA / f"fxcm_m1_old/USDJPY_m1_{y}.csv.gz" for y in (2019, 2020, 2021)] + [DATA / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    X = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidHigh", "BidLow", "BidClose"]) for f in files if f.exists()])
    X["t"] = pd.to_datetime(X.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    return X[X.t < LIMIT].drop_duplicates("t").sort_values("t").rename(columns=dict(BidHigh="h", BidLow="l", BidClose="c"))[["t", "h", "l", "c"]]


def bars(m, tf):
    """-> DataFrame(h,l,c)。索引 = 足の終わり(UTC)。4 時間足は NY の 17 時区切り。"""
    if tf == "H4":
        ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7); key = ny.dt.floor("4h")
    else:
        w = pd.Timedelta(dict(M5="5min", M15="15min", H1="1h")[tf]); key = m.t.dt.floor(w)
    g = m.groupby(key.values, sort=True); B = pd.DataFrame(dict(h=g.h.max(), l=g.l.min(), c=g.c.last()))
    if tf == "H4":
        B.index = (B.index + pd.Timedelta("4h") - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    else:
        B.index = B.index + w
    return B


def main():
    m = minutes(); B = {tf: bars(m, tf) for tf in ("M5", "M15", "H1", "H4")}
    e5 = B["M5"].index.values.astype("datetime64[ns]"); c5 = B["M5"].c.values
    ends = {tf: b.index.values.astype("datetime64[ns]") for tf, b in B.items()}
    T = lambda s: np.datetime64(s, "ns")
    M = rd("step_dw7_main.csv.gz").set_index("id", drop=False); gb = SW.GB; print("K40 の足の表", gb, "戻りの表", SW.FR)   # 名前は step_ck_swap.py。表が替わったら作り直す
    G = rd(f"{gb}.csv.gz").set_index("id"); F = rd(f"{SW.FR}.csv.gz").set_index("id")
    br = rd("step_fr5_brk.csv.gz").set_index("id")
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    sl = pd.concat([rd(f"scene_lines_{p}.csv") for p in ("halfyear", "2y_extra")]).drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
    tri = rd("step_bl_tri.csv.gz").set_index("id"); cf = rd("step_cx2_trirows5.csv.gz").set_index("id")

    def line_of(i):
        """-> f(5分足の番号) = その足の時刻の線の値。x = その足の 1 本前の 5 分足が閉じた時までの線の足の本数。"""
        r = M.loc[i]
        if r["形"] == "e2":
            x = it.loc[i]; q = sl.loc[(x.time_utc, x.side, x.rep_line_id)]; tf = q.tf
            if str(q["type"]) != "1": return lambda k: float(q.line_px)
            a_t, a_px, b_t, b_px = q.a_t, q.a_px, q.b_t, q.b_px
        else:
            y = tri.loc[cf.at[i, "元のid"] if i.endswith("_cf") else i]; tf = y.tf; tag = "upper" if r["向き"] == "買い" else "lower"
            a_t, a_px, b_t, b_px = (y[f"{tag}_{n}"] for n in ("a_t", "a_px", "b_t", "b_px"))
        E = ends[tf]; ia, ib = (int(np.searchsorted(E, T(t[:16]), "left")) for t in (a_t, b_t)); pa, pb = float(a_px), float(b_px); s = (pb - pa) / (ib - ia)
        return lambda k: pa + s * (int(np.searchsorted(E, e5[k - 1], "right")) - ia)

    out, check, empty = [], [], []
    for i in M.index:
        r = M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; Te = T(r["入る時刻_utc"][:16]); o = dict(id=i, K40_先からの距離="", K24_離れた幅pips="", K24_離れた幅_確かめた足も含むpips="")
        g = G.loc[i]
        if g["K40_足の時刻"]:
            tf = {"5分足": "M5", "15分足": "M15"}[g["K40_足の分足"]]; t = T(g["K40_足の時刻"]); assert t <= Te, i
            b = B[tf].loc[pd.Timestamp(t)]; tip = b.l if sg > 0 else b.h
            o["K40_先からの距離"] = f"{100 * max(float(g['K40_帯_下']) - tip, tip - float(g['K40_帯_上']), 0.0):.1f}"
        f = F.loc[i]
        if f["戻りの始まり"]:
            line = line_of(i); w = float(f["帯の幅_pips"]) / 100; start = T(f["戻りの始まり"]); assert start <= Te, i
            stop = int(np.searchsorted(e5, start, "left"))
            for col, side in (("K24_離れた幅pips", "right"), ("K24_離れた幅_確かめた足も含むpips", "left")):
                ks = range(int(np.searchsorted(e5, T(f["確かめた足"]), side)), stop)
                if len(ks): o[col] = f"{100 * max(sg * (c5[k] - line(k)) - w for k in ks):.1f}"
            if not o["K24_離れた幅pips"]: empty.append(i)
            # 線の作り方の確かめ: 抜けの始まりの足の線の値が fr5 の表と同じか
            k = int(np.searchsorted(e5, T(br.at[i, "抜けの始まり"]), "left"))
            check.append(abs(line(k) - float(br.at[i, "始まりの足の線の値"])))
        out.append(o)
    X = pd.DataFrame(out); assert len(X) == 2892 and X.id.is_unique
    head = "# 実験。観測専用 / 売買未使用。手順 CK extra(code/step_ck_extra.py)。pips。K40=足の入る向きと逆の端から帯まで(帯の中は 0)。K24=確かめた足の後〜戻りの前の 5 分足の終値が帯の入る側の端から一番離れた幅(正=外)。「確かめた足も含む」の列は、確かめた足の終値も入れた同じ数。勝ち負けは無い。\n"
    head = MK.write_head(TAB, [(gb, ["K40_足の時刻", "K40_足の分足", "K40_帯_下", "K40_帯_上"]), (SW.FR, ["戻りの始まり", "確かめた足", "帯の幅_pips"])]) + "\n" + head
    (TAB / f"{SW.EXTRA}.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    ch = np.array(check)
    print("K40 の距離あり", (X.K40_先からの距離 != "").sum(), "帯の中(0)", (X.K40_先からの距離 == "0.0").sum(), "K24 あり", (X.K24_離れた幅pips != "").sum(), "間の足が無い", len(empty), empty[:5])
    print("線の値の照らし", len(ch), "0.1pips 超の違い", int((ch > 0.0011).sum()), "最大", round(float(ch.max()), 4))
    k24 = SW.WK if (TAB / f"{SW.WK}.csv.gz").exists() else SW.FR      # K24 の ○ は決め 69 の表から
    K = rd(f"{k24}.csv.gz"); ok = K[(K.K24 == "○")].id
    for col in ("K24_離れた幅pips", "K24_離れた幅_確かめた足も含むpips"):
        v = pd.to_numeric(X.set_index("id")[col], errors="coerce").reindex(ok)
        print("K24○の行", len(ok), col, "正でない/空", int((~(v > 0)).sum()), "うち空", int(v.isna().sum()), list(ok[~(v > 0).values])[:8])


if __name__ == "__main__":
    main()
