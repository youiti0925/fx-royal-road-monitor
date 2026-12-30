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
# B: 60分で 1R(150.110)に届かない -> 60分目の始値 bid 150.030 = +2-.5 = 1.5。A は 90分で利確
d = "2022-03-07 10:00:00"; block(d, 120); poke(d, 60, BidOpen=150.030); poke(d, 90, BidHigh=150.220); entry("slow", d)
# B: 20分で 1R に届くので出ない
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

WANT = {  # name: (A pips, A reason, B pips, B reason, holding A)
    "target": (19.5, "利確", 19.5, "利確", 10), "stop": (-10.5, "損切り", -10.5, "損切り", 5), "same": (-10.5, "損切り", -10.5, "損切り", 7),
    "sell": (19.5, "利確", 19.5, "利確", 20), "slow": (19.5, "利確", 1.5, "時間切れ", 90), "moved": (19.5, "利確", 19.5, "利確", 90),
    "first": (19.5, "利確", 19.5, "利確", 30), "big": (19.5, "利確", 19.5, "利確", 20), "hole": (3.5, "穴", 3.5, "穴", 29),
    "weekend": (19.5, "利確", 19.5, "利確", 2973), "gap": (-15.9, "損切り", -15.9, "損切り", 5), "floor": (20.1, "利確", 20.1, "利確", 5),
    "end": (-2.5, "データの終わり", -2.5, "データの終わり", 29)}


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
    R = pd.read_csv(TMP / "out/trades_c.csv", comment="#", keep_default_na=False)
    for name, (pa, ra, pb, rb, hold) in WANT.items():
        for v, pips, why in (("A", pa, ra), ("B", pb, rb)):
            r = R[(R["name"] == name) & (R.variant == v)].iloc[0]
            eq(f"{v} {name}", (r.status, float(r.pips) if r.pips != "" else None, r.reason), ("数えた", pips, why))
        eq(f"hold {name}", int(float(R[(R["name"] == name) & (R.variant == "A")].iloc[0].holding_minutes)), hold)
    for v in "AB":
        eq(f"{v} overlap", R[(R["name"] == "overlap") & (R.variant == v)].iloc[0].status, "見送り(保有中)")
    eq("B slow holding", int(float(R[(R["name"] == "slow") & (R.variant == "B")].iloc[0].holding_minutes)), 60)

    T = pd.read_csv(TMP / "out/totals_c.csv", comment="#")
    get = lambda v, g, y: T[(T.variant == v) & (T.group == g) & (T.year == y)].iloc[0]
    y1 = get("A", "全部", "1年目")           # 19.5*7 -10.5*2 +3.5 (big, target, sell, slow, moved, first, weekend) = 119.0
    eq("A y1", (int(y1.trades), int(y1.wins), int(y1.losses), float(y1.pips), int(y1.yen), int(y1.skipped_open)), (10, 8, 2, 119.0, 11900, 1))
    y2 = get("A", "全部", "2年目")           # -15.9 +20.1 -2.5 = 1.7
    eq("A y2", (int(y2.trades), int(y2.wins), float(y2.pips)), (3, 1, 1.7))
    eq("B y1 pips", float(get("B", "全部", "1年目").pips), 101.0)      # slow 19.5 -> 1.5
    eq("A y1 BIG", (int(get("A", "BIG", "1年目").trades), float(get("A", "BIG", "1年目").pips)), (1, 19.5))
    C = pd.read_csv(TMP / "out/conditions_c.csv", comment="#")
    c = C[(C.variant == "A") & (C.id == "K01") & (C.year == "1年目")].iloc[0]   # ○ 8回全部勝ち 119+21=140、× 2回 -21
    eq("K01", (int(c.maru_trades), int(c.maru_wins), float(c.maru_pips), int(c.batsu_trades), float(c.batsu_pips),
               int(c.maru_beats_batsu_winrate_both_years)), (8, 8, 140.0, 2, -21.0, 0))                 # 2年目に × が無いので旗なし
    B = pd.read_csv(TMP / "out/buckets_c.csv", comment="#")
    eq("buckets", int(B[(B.variant == "A") & (B.year == "1年目") & (B.n_maru == 1)].trades.iloc[0]), 8)
    text = (TMP / "out/REPORT.txt").read_text(encoding="utf-8").splitlines()
    eq("first line", "45 項目のうち" in text[0], True)
    eq("header", text[1], "実験。観測専用 / READY通知不可 / 売買未使用")
    # 門を飛ばせない: リポジトリの中の道は断る
    for args in ((HERE.parent / "tables/entries_c.csv", TMP / "prices.csv", TMP / "no"),
                 (TMP / "entries.csv", HERE / "x.csv", TMP / "no"), (TMP / "entries.csv", TMP / "prices.csv", HERE / "no")):
        q = run(*args)
        eq("refuse inside repo", (q.returncode != 0, "リポジトリの外" in q.stderr), (True, True))
    print(f"{'FAIL' if bad else 'PASS'}: {checks - len(bad)}/{checks} 合格(入り {len(entries)} 個、A と B)")
    for b in bad: print(" ", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
