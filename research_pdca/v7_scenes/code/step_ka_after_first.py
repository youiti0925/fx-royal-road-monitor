"""実験。観測専用 / READY通知不可 / 売買未使用。手順 KA1(PREREG_ROYAL1.md 追記41 の 41A と直し、HINT_PLAN.md 直し3 の物差し)。
時点(P1・P2。step_ha_after と step_hb_after3 の同じ時刻)の後、損切り幅の半分だけ先に進むか(○)、先に戻るか(×)。合計・割合は出さない。
決まり(数え方の所は step_fq_first と同じ):
  始まり = 時点の次の 1 分足(始まりの時刻 >= 時点)の始値。買いは Ask の始値を元にして Bid の高値・安値で見る。売りは Bid の始値を元にして Ask で見る
  (元の値段を入る側の値段にするのは AI の仮。こうすると五分の見込み =(幅 − 買値と売値の差)÷(2 × 幅)。幅 = 損切り幅の半分、差 = その始まりの Ask − Bid)。
  始まりの 1 分も含む。同じ 1 分で両方なら ×。60 分を超える足の無い所(金曜→日曜・月曜は除く。時点の直前の足から数える)をまたぐ・期間の終わりまで = 分からない。
  1 分足は 2024-02-01 より前だけ(後の足は読んですぐ捨てる)。時点なし の行は 時点なし。
  python3 -B step_ka_after_first.py --試し     手で答えを出した作り物
  python3 -B step_ka_after_first.py --壊す     本物の一部で、先の足・前の足を壊しても変わらない事(結果は出さず違いの数だけ)
  python3 -B step_ka_after_first.py            本物 -> tables/step_ka_first.csv.gz(もうあれば止まる)"""
import gzip
import hashlib
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
OUT = TAB / "step_ka_first.csv.gz"
PINS = {"step_ha_after.csv.gz": "aedcbab45e17552daa78dd27675f48fed0f4cfd1b14e1d70d3ba83a8a390f104",
        "step_hb_after3.csv.gz": "aeb3cc092d62f23bcdeba9456ca211fa738305622d934c50d90ae1300ef3987d"}
END, EPS = pd.Timestamp("2024-02-01"), 1e-6
PX = ["BidOpen", "BidHigh", "BidLow", "AskOpen", "AskHigh", "AskLow"]


def pinned(name):
    if hashlib.sha256((TAB / name).read_bytes()).hexdigest() != PINS[name]: sys.exit(f"止まる: 表が固定した時と違う {name}")
    return pd.read_csv(TAB / name, dtype=str, keep_default_na=False, comment="#")


def load():
    L = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime"] + PX, chunksize=50000):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < END).to_numpy()
            x = ch.loc[keep, PX].copy(); x["t"] = t[keep].to_numpy(); L.append(x)
            if not keep.all(): break
    m = pd.concat(L).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    assert m.t.max() < END
    return arrays(m)


def arrays(m):
    a = {k: m[k].to_numpy(float) for k in PX}; a["t"] = m["t"].to_numpy("datetime64[ns]"); return a


def first(a, tau, side, width):
    """a = 1 分足の配列。tau = 時点。width = 半分の幅(値段)。-> dict(先に得, 差_pips, 始まり_utc, 着いた時刻, 理由)"""
    if not width > 0: raise SystemExit(f"止まる: 幅が 0 以下 {tau}")
    t = a["t"]; k0 = int(np.searchsorted(t, np.datetime64(tau, "ns")))
    if k0 >= len(t): return dict(先に得="分からない", 差_pips="", 始まり_utc="", 着いた時刻="", 理由="次の足が無い")
    s = {"買い": 1, "売り": -1}[side]; into, out = ("Ask", "Bid") if s > 0 else ("Bid", "Ask")
    base = a[into + "Open"][k0]; o = dict(差_pips=round(100 * float(a["AskOpen"][k0] - a["BidOpen"][k0]), 3), 始まり_utc=str(t[k0])[:16])
    good, bad = a[out + ("High" if s > 0 else "Low")], a[out + ("Low" if s > 0 else "High")]
    n, size, hit = len(t), 2000, None
    while hit is None:
        z = min(n, k0 + size); up = s * (good[k0:z] - base) >= width - EPS; down = s * (bad[k0:z] - base) <= -width + EPS
        h = np.flatnonzero(up | down)
        if len(h): hit = int(h[0]); win = not down[hit]
        elif z == n: break
        size *= 4
    last = k0 + hit if hit is not None else n - 1
    lo = max(k0 - 1, 0); d = t[lo:last + 1]; gap = np.diff(d)
    for j in np.flatnonzero(gap > np.timedelta64(60, "m")):
        p, q = pd.Timestamp(d[j]), pd.Timestamp(d[j + 1])
        if not (p.weekday() == 4 and q.weekday() in (6, 0) and q - p <= pd.Timedelta(days=3)):
            return dict(o, 先に得="分からない", 着いた時刻="", 理由=f"データの穴 {str(d[j])[:16]} の後")
    if hit is None: return dict(o, 先に得="分からない", 着いた時刻="", 理由="期間の終わりまで着かない")
    return dict(o, 先に得="○" if win else "×", 着いた時刻=str(t[last])[:16], 理由="")


def points_table():
    """時点の表(2 つの固定の表で時刻が同じか照らす)+ 損切り幅。"""
    A = pinned("step_ha_after.csv.gz"); B = pinned("step_hb_after3.csv.gz")
    cols = ["id", "時点の種類", "向き", "入る時刻_utc", "時点_utc", "時点なし"]
    if len(A) != len(B) or A.duplicated(["id", "時点の種類"]).any() or not A[cols].equals(B[cols]): sys.exit("止まる: 2 つの時点の表が合わない")
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    M = M[M["組_合わせ"] == "主"].set_index("id")
    if set(A.id) != set(M.index): sys.exit("止まる: 主の場面と合わない")
    x = A[cols].copy(); q = M.loc[x.id]
    if (q["向き"].to_numpy() != x["向き"].to_numpy()).any() or (q["入る時刻_utc"].str[:16].to_numpy() != x["入る時刻_utc"].str[:16].to_numpy()).any():
        sys.exit("止まる: 時点の表の場面が主の表と違う")
    x["損切り幅_pips"] = (100 * (q["入る値段"].astype(float) - q["損切り"].astype(float)).abs()).round(3).to_numpy()
    return x


def rows_of(x, a):
    out = []
    for r in x.to_dict("records"):
        o = dict(id=r["id"], 時点の種類=r["時点の種類"], 向き=r["向き"], 時点_utc=r["時点_utc"], 幅_pips="", 見込み="")
        if r["時点なし"]:
            o.update(先に得="時点なし", 差_pips="", 始まり_utc="", 着いた時刻="", 理由="")
        else:
            d = r["損切り幅_pips"] / 2; o.update(first(a, r["時点_utc"], r["向き"], d / 100)); o["幅_pips"] = round(d, 4)
            if o["差_pips"] != "": o["見込み"] = round(float(np.clip((d - o["差_pips"]) / (2 * d), 0, .5)), 6)
        out.append(o)
    return pd.DataFrame(out, columns=["id", "時点の種類", "向き", "時点_utc", "先に得", "幅_pips", "差_pips", "見込み", "始まり_utc", "着いた時刻", "理由"])


def test():
    """差は 2 pips(Ask = Bid + 0.02)、幅は 10 pips(0.10)。時点は 10:00(直前の足は 09:59)。"""
    def bars(rows):
        return arrays(pd.DataFrame([{"t": pd.Timestamp(a), "BidOpen": o, "BidHigh": h, "BidLow": l, "AskOpen": o + .02, "AskHigh": h + .02, "AskLow": l + .02} for a, o, h, l in rows]))
    P, A, B = "2023-03-01 09:59", "2023-03-01 10:00", "2023-03-01 10:01"; z = (100, 100.01, 99.99)
    cases = [  # 名, 足, 時点, 向き, 答え, 着いた時刻
        ("1 買い 得(Bid が Ask の始値 100.02 + 10pips)", [(P, *z), (A, *z), (B, 100, 100.12, 99.99)], A, "買い", "○", "2023-03-01T10:01"),
        ("2 買い 元は Ask の始値:Bid が 100.11 では足りず、戻りが先", [(P, *z), (A, 100, 100.11, 99.99), (B, 100, 100, 99.92)], A, "買い", "×", "2023-03-01T10:01"),
        ("3 売り 得(Ask が 100 − 10pips)", [(P, *z), (A, *z), (B, 100, 100, 99.88)], A, "売り", "○", "2023-03-01T10:01"),
        ("4 売り 戻り(Ask が 100.10)", [(P, *z), (A, 100, 100.08, 99.99)], A, "売り", "×", "2023-03-01T10:00"),
        ("5 同じ 1 分で両方 = 戻った側", [(P, *z), (A, 100, 100.2, 99.8)], A, "買い", "×", "2023-03-01T10:00"),
        ("6 時点より前の足は数えない", [(P, 100, 100.5, 99.99), (A, *z), (B, 100, 100.12, 99.99)], A, "買い", "○", "2023-03-01T10:01"),
        ("7 週末はまたぐ", [("2023-03-03 20:59", *z), ("2023-03-03 21:00", *z), ("2023-03-05 22:00", 100, 100.12, 99.99)], "2023-03-03 21:00", "買い", "○", "2023-03-05T22:00"),
        ("8 平日の 2 時間の穴の後", [(P, *z), (A, *z), ("2023-03-01 12:00", 100, 100.2, 99.99)], A, "買い", "分からない", ""),
        ("9 時点と次の足の間が穴", [(P, *z), ("2023-03-01 12:00", 100, 100.2, 99.99)], A, "買い", "分からない", ""),
        ("10 期間の終わりまで着かない", [(P, *z), (A, *z), (B, *z)], A, "売り", "分からない", ""),
        ("11 次の足が無い", [(P, *z)], A, "買い", "分からない", ""),
        ("12 足が 2000 本より先で着く", [(str(pd.Timestamp(A) + pd.Timedelta(minutes=i)), *z) for i in range(2500)] + [(str(pd.Timestamp(A) + pd.Timedelta(minutes=2500)), 100, 100.12, 99.99)], A, "買い", "○", str(np.datetime64("2023-03-01T10:00") + np.timedelta64(2500, "m")))]
    ng = 0
    for name, rows, tau, side, want, at in cases:
        g = first(bars(rows), tau, side, 0.10); ok = g["先に得"] == want and g["着いた時刻"] == at; ng += not ok
        print("合" if ok else "違", name, g["先に得"], g["着いた時刻"], g["理由"])
    x = pd.DataFrame([dict(id="a", 時点の種類="P1", 向き="買い", 時点_utc=A, 時点なし="", 損切り幅_pips=20.0), dict(id="a", 時点の種類="P2", 向き="買い", 時点_utc="", 時点なし="時点なし", 損切り幅_pips=20.0)])
    o = rows_of(x, bars([(P, *z), (A, *z), (B, 100, 100.12, 99.99)]))
    ok = o["見込み"].iat[0] == 0.4 and o["幅_pips"].iat[0] == 10 and o["先に得"].tolist() == ["○", "時点なし"]; ng += not ok
    print("合" if ok else "違", "13 幅 = 損切り幅の半分、見込み (10 − 2)÷20 = 0.4、時点なし")
    sys.exit(f"違い {ng}" if ng else 0)


def breaks(n=300):
    """本物の n 行で:着いた分より後を壊しても行は同じ。時点の直前の足より前を壊しても同じ。時点から後を壊しても id・時点・幅は同じ。"""
    x = points_table(); x = x[x["時点なし"] == ""]; x = x.iloc[np.linspace(0, len(x) - 1, n).astype(int)]
    a = load(); rng = np.random.default_rng(1); bad = [0, 0, 0]
    base = rows_of(x, a)
    for i, r in enumerate(x.to_dict("records")):
        want = base.iloc[[i]].reset_index(drop=True); t = a["t"]
        k0 = int(np.searchsorted(t, np.datetime64(r["時点_utc"], "ns")))
        got = want["着いた時刻"].iat[0]; cut = int(np.searchsorted(t, np.datetime64(got, "ns"), "right")) if got else None
        lo = max(k0 - 1, 0); hi = cut if cut is not None else len(t)
        part = {k: v[lo:hi] for k, v in a.items()}                      # 前と後を落とす = 一番強い壊し方
        if got: bad[0] += not rows_of(x.iloc[[i]], part).reset_index(drop=True).equals(want)
        m = {k: v[lo:lo + 5000].copy() for k, v in a.items()}; j = k0 - lo
        for k in PX: m[k][j:] += rng.normal(0, 1, len(m[k]) - j)
        o = rows_of(x.iloc[[i]], m).reset_index(drop=True)
        bad[1] += not o[["id", "時点の種類", "向き", "時点_utc", "幅_pips"]].equals(want[["id", "時点の種類", "向き", "時点_utc", "幅_pips"]])
        m = {k: v[max(k0 - 100, 0):hi].copy() for k, v in a.items()}; j = k0 - max(k0 - 100, 0)
        for k in PX: m[k][:j] += rng.normal(0, 1, j)
        if got: bad[2] += not rows_of(x.iloc[[i]], m).reset_index(drop=True).equals(want)
    print("試した行", len(x), "違い: 先を切る", bad[0], "/ 時点から後を壊した時の入る前の欄", bad[1], "/ 時点より前を壊す", bad[2])
    sys.exit(1 if any(bad) else 0)


def main():
    if sys.argv[1:] == ["--試し"]: return test()
    if sys.argv[1:] == ["--壊す"]: return breaks()
    if sys.argv[1:]: sys.exit("止まる: 知らない指定")
    if OUT.exists(): sys.exit(f"止まる: もうある {OUT}")
    o = rows_of(points_table(), load())
    head = "# 実験。観測専用。code/step_ka_after_first.py。時点の後、損切り幅の半分だけ先に進むか(○)戻るか(×)。合計は出していない。\n"
    with gzip.GzipFile(OUT, "wb", mtime=0) as f: f.write((head + o.to_csv(index=False)).encode("utf-8"))
    print("行", len(o), OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
