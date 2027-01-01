"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。
損切り s6(直近の 5 分足の山谷の 1 pip 外)の、目印にした谷・山を、入る前にもう越えていないかを数える。入る時刻より後の足は読まない。
python -B code/check_s6_broken_by_designer.py"""
import glob, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]; TAB = ROOT / "research_pdca/v7_scenes/tables"
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/s6chk/m1.pkl")


def m1():
    if CACHE.exists(): return pd.read_pickle(CACHE)
    P = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
        a = pd.read_csv(f); a["t"] = pd.to_datetime(a.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); a = a[a.t < "2024-02-01"]
        if len(a): P.append(a[["t", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"]])
    a = pd.concat(P).drop_duplicates("t").sort_values("t").reset_index(drop=True); a.to_pickle(CACHE); return a


def broken(rows, a):
    """rows(id・向き・入る時刻_utc・入る値段・損切り)・a=1 分足(t・BidLow・BidHigh・AskHigh)。入る足とその後は読まない。-> 1 行 1 場面の答え"""
    t = a.t.values; lo, hi, ah = a.BidLow.values, a.BidHigh.values, a.AskHigh.values
    b5 = a.groupby(a.t.dt.floor("5min")).agg(l=("BidLow", "min"), h=("BidHigh", "max")); t5, L5, H5 = b5.index.values, b5.l.values, b5.h.values; out = []
    for d in rows.to_dict("records"):
        sg = 1 if d["向き"] == "買い" else -1; T = np.datetime64(d["入る時刻_utc"]); E, S = float(d["入る値段"]), float(d["損切り"]); px = S + sg * .01
        n5, i1 = np.searchsorted(t5, T, "left"), np.searchsorted(t, T, "left"); z = max(0, n5 - 600); arr = (L5 if sg > 0 else H5)[z:n5].copy()
        if n5 and t5[n5 - 1] + np.timedelta64(5, "m") > T:                                  # 入る時刻を含む 5 分足は、入る時刻より前の 1 分足だけで作る
            j = np.searchsorted(t, t5[n5 - 1], "left"); arr[-1] = np.nan if j >= i1 else lo[j:i1].min() if sg > 0 else hi[j:i1].max()
        q = np.flatnonzero(np.abs(arr - px) < .00051)
        if not len(q): out.append((d["id"], "目印が見つからない", "", "", "", "")); continue
        i = z + q[-1]; i0 = np.searchsorted(t, t5[i], "left"); ext = lo[i0:i1].min() if sg > 0 else hi[i0:i1].max(); over = round(100 * sg * (px - ext), 1)
        hit = (lo[i0:i1] <= S + 1e-9).any() if sg > 0 else (ah[i0:i1] >= S - 1e-9).any()
        out.append((d["id"], "越えている" if over > 0.05 else "越えていない", over, round((T - t5[i]) / np.timedelta64(1, "m")), "損切りの値段に触れた" if hit else "", round(100 * sg * (E - (ext - sg * .01)), 1)))
    return pd.DataFrame(out, columns=["id", "目印", "越えた幅pips", "目印から入るまで分", "入る前に", "本当の直近の端の外までpips"])


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "step_dw5_main.csv.gz"
    m = pd.read_csv(TAB / name, dtype=str, keep_default_na=False, comment="#"); m = m[m["形"].isin(["e2", "c_cf"])]
    X = broken(m, m1()).merge(m[["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "組_合わせ"]], on="id")
    X["幅pips"] = (100 * (X["入る値段"].astype(float) - X["損切り"].astype(float)).abs()).round(1); X["利確幅"] = (100 * (X["入る値段"].astype(float) - X["利確"].astype(float)).abs()).round(1)
    X.to_csv(TAB / f"check_s6_broken_{name.split('.')[0].removeprefix('step_')}_by_designer.csv", index=False)
    print(pd.crosstab([X["形"], X["目印"]], X["組_合わせ"])); o = X[(X["組_合わせ"] == "主") & (X["目印"] == "越えている")].copy()
    if len(o):
        o["後の倍率"] = (o["利確幅"] / o["本当の直近の端の外までpips"].astype(float)).round(2)
        print("主で越えている", len(o), "うち損切りの値段にもう触れた", (o["入る前に"] != "").sum(), "直すと2倍に届かない", (o["後の倍率"] < 2).sum()); print(o.sort_values("幅pips").head(12).to_string())
