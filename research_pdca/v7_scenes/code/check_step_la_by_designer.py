"""実験。観測専用 / 売買未使用。A の戻りの帯(step_la_k31a。M167・M168)を、設計した AI が別の書き方で照らす。勝ち負けは読まない。
見る物: 帯の計算・答え(入る値段が帯の中。終値で 78.6% より深く戻したら ×)・始まりと先が本当に 4 時間足の安値/高値か(1 分足で)・時刻が入る前か。"""
import numpy as np, pandas as pd
import check_step_sl_by_designer as C
A, M = C.rd("step_la_k31a.csv.gz"), C.rd("step_dw7_main.csv.gz")


def m1():
    out = []
    for y in (2021, 2022, 2023, 2024):
        x = pd.read_csv(C.ROOT / f"data/ohlc/fxcm_m1{'_old' if y < 2022 else ''}/USDJPY_m1_{y}.csv.gz"); x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(x[x.t < "2024-02-01"][["t", "BidHigh", "BidLow", "BidClose"]])
    return pd.concat(out).sort_values("t").drop_duplicates("t").set_index("t")


def main():
    B = C.bars4(); end, c4 = B.end.values, B.c.values; X = m1(); bad = dict(帯=[], 答え=[], 端=[], 時刻=[]); n = 0
    for i in A.index[A["始まりの時刻"] != ""]:
        a = A.loc[i]; n += 1; sg = 1 if M.at[i, "向き"] == "買い" else -1; s, e, px = float(a["一区切りの始まり"]), float(a["先"]), float(M.at[i, "入る値段"])
        T = pd.Timestamp(M.at[i, "入る時刻_utc"][:16]); t0, t1 = pd.Timestamp(a["始まりの時刻"]), pd.Timestamp(a["先の時刻"]); w = e - s
        lo, hi = sorted((e - .618 * w, e - .5 * w)); lo3, hi3 = sorted((e - .618 * w, e - .382 * w))
        if max(abs(lo - float(a["帯50_下"])), abs(hi - float(a["帯50_上"])), abs(lo3 - float(a["帯38_下"])), abs(hi3 - float(a["帯38_上"]))) > .0011: bad["帯"].append(i)
        if not (t0 < t1 <= T and sg * w > 0): bad["時刻"].append((i, str(t0), str(t1), str(T)))
        m = int(np.searchsorted(end, np.datetime64(T), side="right")); k = (end[:m] > np.datetime64(t1)); deep = (sg * (e - c4[:m][k]) / abs(w)).max() if k.any() else 0
        for z, (x, y, l, h) in dict(答え50=(lo, hi, "帯50_下", "帯50_上"), 答え38=(lo3, hi3, "帯38_下", "帯38_上")).items():
            edge = min(abs(px - x), abs(px - y)) < .0011 or abs(deep - .786) < .002
            want = "○" if x <= px <= y and deep <= .786 else "×"
            if want != a[z] and not edge: bad["答え"].append((i, z, want, a[z], round(px, 3), round(x, 3), round(y, 3), round(float(deep), 3)))
        q = X[t0 - pd.Timedelta("4h"):t0 + pd.Timedelta("1h")]; r = X[t1 - pd.Timedelta("4h"):T - pd.Timedelta("1min")]      # 先は、入る時までで一番先のはず
        lo4, hi4 = (q.BidLow.min(), r.BidHigh.max()) if sg > 0 else (q.BidHigh.max(), r.BidLow.min())
        if abs(lo4 - s) > .0011 or abs(hi4 - e) > .0011: bad["端"].append((i, round(lo4, 3), s, round(hi4, 3), e))
    print("見た行", n, "全部", len(A)); [print(k, len(v), v[:6]) for k, v in bad.items()]


if __name__ == "__main__": main()
