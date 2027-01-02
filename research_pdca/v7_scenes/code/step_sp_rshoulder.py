"""実験。観測専用 / READY通知不可 / 売買未使用。手順SP: 右の肩(右の山・右の底)を、入る時より前に終値で越えたか。比べるだけの列(K38 の答えは替えない)。
対象 = 主・重ね で、入る向きの三尊・逆三尊・二つの山・二つの底の K38 が ○ の行。ほかは 対象外。
右の点 = step_fs13_cols の K38_理由 の最後の点(時刻は UTC の足の終わり)。確定 = その後に型の足が WING 本閉じた時。
○ = 確定の後、入る時刻までに閉じた 5 分足の終値が、右の点を型と逆の側へ 1pip より大きく越えていない。× = 越えた。
足は 2022-02-11〜2024-01-31、入る時刻より後は読まない。勝ち負けは読まない。  python3 -B code/step_sp_rshoulder.py"""
import re, sys, gzip
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code"))
import numpy as np, pandas as pd
import step_sp_shapes as S

OK, NG, NA = "○", "×", "対象外"
SIDE = {"三尊": "売り", "二つの山": "売り", "逆三尊": "買い", "二つの底": "買い"}
# 手の答え(5 分足の終値の並びを読んだ。買い2・売り2)。最後の 20 場面は使わない
# X6516: 11:40 の終値 144.169 が右の山 144.052 の上 → ×。X6607: 確定の後の終値は 145.942 に届かない → ○。
# X0775: 確定の後の終値は 128.277 を下に割らない → ○。R1945: 07:10 の終値 131.630 が右の底 131.711 の下 → ×(時刻は UTC)
HAND = {"X6516": NG, "X6607": OK, "X0775": OK, "R1945": NG}


def main():
    rd = lambda n: pd.read_csv(H / f"tables/{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    Z, F = rd("step_ck_items3"), rd("step_fs13_cols"); d = S.data()
    Z = Z[Z.数える組.isin(["主", "重ね"])]
    # 別の書き方: 1 分足の時刻を切り捨てて 5 分・型の足の終値を作り直す
    parts = []
    for y in (2022, 2023, 2024):
        with gzip.open(S.ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt") as f:
            x = pd.read_csv(f, usecols=["DateTime", "BidClose"])
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(x[(x.t >= S.FROM) & (x.t < S.TO)])
    m1 = pd.concat(parts).sort_values("t")
    raw = {}
    for n in (5, 15):
        c = m1.groupby(m1.t.dt.floor(f"{n}min")).BidClose.last()
        raw[n] = (c.index.values + np.timedelta64(n, "m"), c.values)
    out, info, diff = [], {}, []
    for i, r in Z.iterrows():
        name = F.at[i, "K38_name"].split("(")[0]
        if r.K38 != OK or SIDE.get(name) != r.向き:
            out.append((i, NA)); continue
        why = F.at[i, "K38_理由"]
        tf = re.search(r"\((M5|M15)足\)", why)[1]
        mmdd, hm, p = re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d+)", why.split("。")[0])[-1]
        T = np.datetime64(r.入る時刻_utc[:16], "ns")
        year = int(r.入る時刻_utc[:4]) - (int(mmdd[:2]) > int(r.入る時刻_utc[5:7]))
        pt = np.datetime64(f"{year}-{mmdd}T{hm}", "ns"); p = float(p)
        e = d.end[tf]; k = int(np.searchsorted(e, pt)); assert e[k] == pt, (i, pt)
        sell = r.向き == "売り"
        assert abs(d.arr[tf][1 if sell else 2][k] - p) <= .0006, (i, p)
        conf = e[k + S.read.WING[tf]]; assert conf <= T, (i, "右の点が入る時に未確定")
        e5, c5 = d.end["M5"], d.arr["M5"][3]
        a, b = int(np.searchsorted(e5, conf, "right")), int(np.searchsorted(e5, T, "right"))
        seg = c5[a:b]; s = 1 if sell else -1
        over = float((s * (seg - p)).max()) if len(seg) else float("-inf")
        ans = NG if over > .01 + 1e-7 else OK
        out.append((i, ans))
        info[i] = (name, r.向き, p, str(conf)[:16], str(T)[:16], round(over * 100, 1) if len(seg) else None, len(seg))
        # 別の書き方(整数の 0.1pip、足は 1 分足から)
        ends, _ = raw[int(tf[1:])]; j = int(np.flatnonzero(ends == pt)[0]); conf2 = ends[j + S.read.WING[tf]]
        t5, v5 = raw[5]; sel = v5[(t5 > conf2) & (t5 <= T)]
        lim = int(round(p * 1000)) + s * 10
        ans2 = NG if any(s * (int(round(float(v) * 1000)) - lim) > 0 for v in sel) else OK
        if ans2 != ans: diff.append(i)
    t = pd.DataFrame(out, columns=["id", "右の肩"])
    for i, v in HAND.items():
        got = dict(out)[i]
        print("手の答え", i, v, "表", got, "読み(型・向き・右の点・確定・入る・一番越えた pips・5分足の本数)", info.get(i))
        assert got == v, (i, v, got)
    t.to_csv(H / "tables/step_sp_rshoulder.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    g = t.assign(組=t.id.map(Z.数える組), 型=[info[i][0] if i in info else "-" for i in t.id])
    print("行", len(t), "別の書き方との違い", len(diff), diff[:5])
    print(g.groupby(["組", "右の肩"]).size().to_dict())
    print(g[g.右の肩 != NA].groupby(["型", "右の肩"]).size().to_dict())


if __name__ == "__main__":
    main()
