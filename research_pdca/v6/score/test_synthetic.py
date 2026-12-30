"""score_c.py の点検。合成の入りと合成の分足だけ(本物の値段は読まない)。
python -B test_synthetic.py [作業フォルダ(リポジトリの外)]"""
import subprocess
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd                                          # noqa: E402

HERE = Path(__file__).resolve().parent
SCORE = HERE / "score_c.py"
TMP = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()).resolve()
K = [f"K{i:02d}" for i in (1, 2, 3, 5, 6, 7, 8, 9, 10, 13, 14, 15, 17, 18, 20, 22, 23, 24, 25, 27, 28, 29, 30, 31, 33, 34, 36, 38, 39, 40,
                            41, 42, 43, 44, 45, 47, 48, 49, 50, 52, 53, 54, 56, 57, 59)]
bars, entries = {}, []


def block(start, minutes, bid=150.0, spread=.010):
    for t in pd.date_range(start, periods=minutes, freq="1min"):
        bars[t] = {f"{s}{k}": bid + (spread if s == "Ask" else 0) for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}


def poke(start, minute, **kw):
    bars[pd.Timestamp(start) + pd.Timedelta(minutes=minute)].update(kw)


def entry(name, start, size="SMALL", side="買い", stop=149.910, target=150.210, k01="○"):
    entries.append(dict(name=name, size=size, time_utc=start, side=side, entry=0, stop=stop, target=target, stop_pips=10, t_pips=20,
                        entry_strategy="turn", at="flip", **{k: (k01 if k == "K01" else "-") for k in K}))


# 買いの入り = ask 150.010 / 損切り 149.910(10pips) / 利確 150.210(20pips)
d = "2022-03-01 10:00:00"; block(d, 120); poke(d, 10, BidHigh=150.220); entry("target", d)          # +20-.5 = 19.5
d = "2022-03-02 10:00:00"; block(d, 120); poke(d, 5, BidLow=149.900); poke(d, 9, BidHigh=150.220); entry("stop", d, k01="×")   # -10-.5
d = "2022-03-03 10:00:00"; block(d, 120); poke(d, 7, BidLow=149.900, BidHigh=150.220); entry("same", d, k01="×")               # -10.5
# 売り = bid 150.000 / 損切り 150.100 / 利確 149.800。10分は ask の安値が届かない、20分で届く
d = "2022-03-04 10:00:00"; block(d, 120); poke(d, 10, BidLow=149.795, AskLow=149.805); poke(d, 20, BidLow=149.780, AskLow=149.790)
entry("sell", d, side="売り", stop=150.100, target=149.800)                                          # +19.5、20分
# 足の形が無い回: B と C は出ないので、3つとも 90分で利確
d = "2022-03-07 10:00:00"; block(d, 120); poke(d, 60, BidOpen=150.030); poke(d, 90, BidHigh=150.220); entry("slow", d)
# 高値のひげだけの回: B と C は出ない
d = "2022-03-08 10:00:00"; block(d, 120); poke(d, 20, BidHigh=150.115); poke(d, 90, BidHigh=150.220); entry("moved", d)
# 重なり: SMALL の 2 つ目は見送り、同じ時刻の BIG は数える
d = "2022-03-09 10:00:00"; block(d, 120); poke(d, 30, BidHigh=150.220); entry("first", d)
entry("overlap", "2022-03-09 10:10:00"); entry("big", "2022-03-09 10:10:00", size="BIG")            # big: 20分で利確
# 穴(平日 9時間以上): 穴の前の終値 bid 150.050 = +4-.5 = 3.5
d = "2022-03-10 10:00:00"; block(d, 30); poke(d, 29, BidClose=150.050); block("2022-03-10 20:00:00", 30, bid=151.0); entry("hole", d)
# 週末は穴にしない(金 21:00 UTC まで、日 22:00 UTC から)
d = "2022-03-11 20:30:00"; block(d, 30); block("2022-03-13 22:00:00", 30); poke("2022-03-13 22:00:00", 3, BidHigh=150.220); entry("weekend", d)
# 2年目: 差 0.001 は 0.004 にする(入り 150.004)+ 始値が損切りより下なら始値 149.850 = -15.4-.5 = -15.9
d = "2023-03-01 10:00:00"; block(d, 120, spread=.001)
poke(d, 5, BidOpen=149.850, BidLow=149.840, BidHigh=149.850, BidClose=149.845); entry("gap", d)
d = "2023-03-02 10:00:00"; block(d, 120, spread=.001); poke(d, 5, BidHigh=150.220); entry("floor", d)   # 20.6-.5 = 20.1
d = "2023-03-03 10:00:00"; block(d, 30); poke(d, 29, BidClose=149.990); entry("end", d)              # データの終わり -2-.5 = -2.5

# ---- B / C: 5分足の形を作る。(始値, 高値, 安値, 終値) は 150.000 からの pips。売りは上下を返す ----
def candle(d, n, ohlc, sign=1, spread=.010):
    o, h, l, c = (round(150 + sign * x / 100, 3) for x in ohlc)
    if sign < 0: h, l = l, h
    start = pd.Timestamp(d) + pd.Timedelta(minutes=5 * n)
    for i, v in enumerate(((o, o, o, o), (o, h, o, o), (o, o, l, o), (c, c, c, c), (c, c, c, c))):
        bars[start + pd.Timedelta(minutes=i)] = {f"{s}{k}": x + (spread if s == "Ask" else 0)
                                                 for s in ("Bid", "Ask") for k, x in zip(("Open", "High", "Low", "Close"), v)}


def shape(name, d, candles, target_at, sign=1, **kw):
    block(pd.Timestamp(d) - pd.Timedelta("3h"), 360)
    for n, x in enumerate(candles):
        candle(d, n, x, sign)
    candle(d, target_at, (0, 22, 0, 0), sign)
    entry(name, d, **kw)


# 山10 -> 谷1 -> 低い山8(足8で確定) -> 足9の終値0が谷1を割る -> 足10の始値 -1 で出る
STRUCT = [(0, 2, -1, 1), (1, 4, 0, 3), (3, 10, 2, 8), (8, 8, 4, 5), (5, 6, 1, 3), (3, 5, 2, 4), (4, 8, 3, 7), (7, 7, 4, 5),
          (5, 6, 3, 4), (4, 4, -2, 0), (-1, 0, -2, -1)]
shape("struct_buy", "2022-04-05 10:00:00", STRUCT, 20)                       # B,C = -2-.5 = -2.5
shape("struct_sell", "2022-04-06 10:00:00", STRUCT, 20, sign=-1, side="売り", stop=150.100, target=149.800)     # 同じく -2.5
shape("higher", "2022-04-07 10:00:00", STRUCT[:6] + [(4, 12, 3, 7)] + STRUCT[7:], 20)     # 2つ目の山が高い -> B は出ない
# 平均: 足0で上、足1の終値-2で下 -> 足2の始値-3 = -4.5。山が2つ無いので B は利確
shape("cross", "2022-04-08 10:00:00", [(0, 6, -1, 5), (5, 5, -3, -2), (-3, 0, -3, 0)], 12)
# 一度も上で閉じない間は出ない。足2で上、足3の終値-1で下 -> 足4の始値-2 = -3.5
shape("cross_wait", "2022-04-11 10:00:00", [(0, 1, -3, -2), (-2, -1, -4, -3), (-3, 6, -3, 5), (5, 5, -2, -1), (-2, 0, -2, 0)], 12)
# 合図の足の中で先に損切り(-9pips の線を割る)-> 3 つとも -10.5
shape("struct_stop", "2022-04-12 10:00:00", STRUCT[:9] + [(4, 4, -10, 0)] + STRUCT[10:], 20)

NEW = {  # name: (A, A理由, B, B理由, C, C理由)
    "struct_buy": (19.5, "利確", -2.5, "山谷の形", -2.5, "移動平均"),
    "struct_sell": (19.5, "利確", -2.5, "山谷の形", -2.5, "移動平均"),
    "higher": (19.5, "利確", 19.5, "利確", -2.5, "移動平均"),
    "cross": (19.5, "利確", 19.5, "利確", -4.5, "移動平均"),
    "cross_wait": (19.5, "利確", 19.5, "利確", -3.5, "移動平均"),
    "struct_stop": (-10.5, "損切り", -10.5, "損切り", -10.5, "損切り")}

WANT = {  # name: (A pips, A reason, holding A)。B と C は A と同じになる形
    "target": (19.5, "利確", 10), "stop": (-10.5, "損切り", 5), "same": (-10.5, "損切り", 7), "sell": (19.5, "利確", 20),
    "slow": (19.5, "利確", 90), "moved": (19.5, "利確", 90), "first": (19.5, "利確", 30), "big": (19.5, "利確", 20),
    "hole": (3.5, "穴", 29), "weekend": (19.5, "利確", 2973), "gap": (-15.9, "損切り", 5), "floor": (20.1, "利確", 5),
    "end": (-2.5, "データの終わり", 29)}


def run(*args):
    return subprocess.run([sys.executable, "-B", str(SCORE), "--synthetic", *map(str, args)], capture_output=True, text=True, timeout=60)


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(entries).to_csv(TMP / "entries.csv", index=False)
    pd.DataFrame([dict(t=t, **v) for t, v in sorted(bars.items())]).to_csv(TMP / "prices.csv", index=False)
    p = run(TMP / "entries.csv", TMP / "prices.csv", TMP / "out")
    if p.returncode:
        sys.exit("FAIL: " + p.stdout + p.stderr)
    bad, checks = [], 0

    def eq(what, got, want):
        nonlocal checks
        checks += 1
        if got != want: bad.append(f"{what}: {got!r} != {want!r}")
    R = pd.read_csv(TMP / "out/trades_c.csv", comment="#", keep_default_na=False).set_index("name")

    def check(name, v, pips, why):
        r = R.loc[name]
        eq(f"{v} {name}", (r[f"{v}_status"], float(r[f"{v}_pips"]) if r[f"{v}_pips"] != "" else None, r[f"{v}_reason"]), ("数えた", pips, why))
    for name, (pa, ra, hold) in WANT.items():
        for v in "ABC": check(name, v, pa, ra)
        eq(f"hold {name}", int(float(R.loc[name].A_holding_minutes)), hold)
    for name, x in NEW.items():
        for n, v in enumerate("ABC"): check(name, v, x[2 * n], x[2 * n + 1])
    for v in "ABC":
        eq(f"{v} overlap", R.loc["overlap"][f"{v}_status"], "見送り(保有中)")
    eq("B struct holding", int(float(R.loc["struct_buy"].B_holding_minutes)), 50)

    T = pd.read_csv(TMP / "out/totals_c.csv", comment="#").set_index(["group", "year"])
    y1 = T.loc[("全部", "1年目")]
    # 1年目 16回: もとの10回 119.0(8勝) + 新しい6回 A 87.0(5勝) / B 43.0(3勝) / C -26.0(0勝)
    for v, pips, wins in (("A", 206.0, 13), ("B", 162.0, 11), ("C", 93.0, 8)):
        eq(f"{v} y1", (int(y1[f"{v}_trades"]), int(y1[f"{v}_wins"]), float(y1[f"{v}_pips"]), int(y1[f"{v}_yen"]), int(y1[f"{v}_skipped_open"])),
           (16, wins, pips, int(round(pips * 100)), 1))
    y2 = T.loc[("全部", "2年目")]           # -15.9 +20.1 -2.5 = 1.7
    eq("A y2", (int(y2.A_trades), int(y2.A_wins), float(y2.A_pips), float(y2.C_pips)), (3, 1, 1.7, 1.7))
    eq("A y1 BIG", (int(T.loc[("BIG", "1年目")].A_trades), float(T.loc[("BIG", "1年目")].A_pips)), (1, 19.5))
    C = pd.read_csv(TMP / "out/conditions_c.csv", comment="#")
    c = C[(C.id == "K01") & (C.year == "1年目")].iloc[0]     # ○ 14回 A 227.0、× 2回 -21
    eq("K01", (int(c.A_maru_trades), int(c.A_maru_wins), float(c.A_maru_pips), int(c.A_batsu_trades), float(c.A_batsu_pips),
               int(c.A_maru_beats_batsu_winrate_both_years)), (14, 13, 227.0, 2, -21.0, 0))             # 2年目に × が無いので旗なし
    B = pd.read_csv(TMP / "out/buckets_c.csv", comment="#")
    eq("buckets", int(B[(B.year == "1年目") & (B.n_maru == 1)].A_trades.iloc[0]), 14)
    q = run(TMP / "entries.csv", TMP / "prices.csv", TMP / "two", "--names", "target,stop")
    two = pd.read_csv(TMP / "two/trades_c.csv", comment="#")
    eq("--names", (q.returncode, sorted(two["name"])), (0, ["stop", "target"]))
    q = run(TMP / "entries.csv", TMP / "prices.csv", TMP / "pics", "--draw", "--names", "struct_buy,struct_sell,cross_wait")
    eq("draw", (q.returncode, sorted(p.name for p in (TMP / "pics/exit_pics").glob("*.png")), (TMP / "pics/REPORT.txt").exists()),
       (0, ["cross_wait.png", "struct_buy.png", "struct_sell.png"], False))
    text = (TMP / "out/REPORT.txt").read_text(encoding="utf-8").splitlines()
    eq("first line", "45 項目のうち" in text[0], True)
    eq("header", text[1], "実験。観測専用 / READY通知不可 / 売買未使用")
    # 門を飛ばせない: リポジトリの中の道は断る
    for args in ((HERE.parent / "tables/entries_c.csv", TMP / "prices.csv", TMP / "no"),
                 (TMP / "entries.csv", HERE / "x.csv", TMP / "no"), (TMP / "entries.csv", TMP / "prices.csv", HERE / "no")):
        q = run(*args)
        eq("refuse inside repo", (q.returncode != 0, "リポジトリの外" in q.stderr), (True, True))
    print(f"{'FAIL' if bad else 'PASS'}: {checks - len(bad)}/{checks} 合格(入り {len(entries)} 個、A・B・C)")
    for b in bad: print(" ", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
