"""実験。観測専用。手順ED(3): step_ed_report の試験。手で作った小さい表だけ。本物の値動きも本物の結果の表も読まない。
最初に本物の門 study_gate.require を呼び、この調査では止まる事(=門を通らないと数えられない事)を確かめる。
その後の数の確かめは、門を置き換えた物で行う(置き換えた門では、数える側は SYN で始まる作り物の id しか受け付けない)。
python -B step_ed_selftest.py"""
import importlib.util
import sys
import types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import study_gate as real  # noqa: E402
try:
    real.require(HERE); STOPPED = False
except SystemExit:
    STOPPED = True

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


def load(name="edreport"):
    sp = importlib.util.spec_from_file_location(name, HERE / "code/step_ed_report.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


OK_COUNT = 0


def eq(got, want, what):
    global OK_COUNT
    good = got == want if isinstance(want, (str, bool, type(None), dict)) else abs(got - want) < 1e-9
    assert good, f"{what}: 出た {got} / 手の計算 {want}"
    OK_COUNT += 1


def stops(fn, what):
    global OK_COUNT
    try:
        fn()
    except (ValueError, SystemExit) as e:
        OK_COUNT += 1; return str(e)[:60]
    raise AssertionError("止まらなかった: " + what)


def tables(R):
    """12回(線8・三角4)。損切りは 10pips、利確は 30pips。"""
    rows = []
    def add(i, side, tin, tout, why, out):
        sg = 1 if side == "買い" else -1; e = 150.0
        rows.append([i, side, tin, tout, why, f"{e:.3f}", out, f"{e - sg * .1:.3f}", f"{e + sg * .3:.3f}"])
    add("SYN01", "買い", "2022-03-01T10:00", "2022-03-01T11:00", "利確", "150.300")
    add("SYN02", "買い", "2022-03-01T12:00", "2022-03-01T13:00", "損切り", "149.900")
    add("SYN03", "売り", "2022-03-02T10:00", "2022-03-02T11:00", "利確", "149.700")
    add("SYN04", "売り", "2022-03-02T12:00", "2022-03-02T13:00", "損切り", "150.100")
    add("SYN05", "買い", "2022-03-03T10:00", "2022-03-03T11:00", "xB", "150.000")
    add("SYN06", "買い", "2023-03-01T10:00", "2023-03-01T11:00", "利確", "150.300")
    add("SYN07", "買い", "2023-03-02T10:00", "2023-03-02T11:00", "損切り", "149.900")
    add("SYN08", "買い", "2023-03-03T10:00", "", "まだ", "")
    add("SYNT1", "買い", "2022-04-01T10:00", "2022-04-01T15:00", "利確", "150.300")       # T2 が重なる
    add("SYNT2", "買い", "2022-04-01T11:00", "2022-04-01T12:00", "利確", "150.300")
    add("SYNT3", "買い", "2023-04-03T10:00", "2023-04-03T11:00", "損切り", "149.900")
    add("SYNT4", "売り", "2023-04-04T10:00", "2023-04-04T11:00", "損切り", "150.100")
    res = pd.DataFrame(rows, columns=R.RES); ids = list(res.id)
    k1 = dict(SYN01="○", SYN02="×", SYN03="○", SYN04="×", SYN05="まだ", SYN06="○", SYN07="×", SYN08="分からない", SYNT1="○", SYNT2="○", SYNT3="×", SYNT4="×")
    items = pd.DataFrame(dict(id=ids, K01=[k1[i] for i in ids], K02=["○" if i == "SYN01" else "対象外" for i in ids]))
    marks = pd.DataFrame(dict(id=ids, 形=["c_cf" if i.startswith("SYNT") else "e2" for i in ids], 根拠の数=["2" if i in ("SYN01", "SYN06") else "0" for i in ids]))
    for m in R.MARKS: marks[m] = ""
    marks.loc[marks.id == "SYN01", "利確が窓で飛んだ"] = "○"; marks.loc[marks.id == "SYN02", "入った瞬間に損切りの外"] = "○"
    marks["始値との差_pips"] = ["2.5" if i == "SYN01" else "" for i in ids]
    return res, items, marks


def world(R, up):
    """1日 00:00〜23:00 が 150.000 で動かず、23:00 の足だけ上(下)へ 50pips。買値と売値の差 0。"""
    parts = []
    for day in ("2022-03-01", "2022-03-02", "2022-03-03", "2022-04-01", "2023-03-01", "2023-03-02", "2023-04-03", "2023-04-04"):
        t = pd.date_range(day, day + " 23:00", freq="1min"); n = len(t); o = np.full(n, 150.0); h = o.copy(); l = o.copy()
        if up: h[-1] = 150.5
        else: l[-1] = 149.5
        parts.append(pd.DataFrame(dict(t=t, BidOpen=o, BidHigh=h, BidLow=l, BidClose=o, AskOpen=o, AskHigh=h, AskLow=l, AskClose=o)))
    return R.E.Bars(pd.concat(parts, ignore_index=True))


def numbers(R):
    res, items, marks = tables(R)
    out = R.report(res, items, marks, world(R, True), boot=300, judge=True)
    eq(R.TRADING_DAYS, 514, "期間の月〜金の日数"); eq(out["線"]["年ごと"]["2022年"]["1日の回数"], 5 / 253, "2022の日数"); eq(out["線"]["年ごと"]["2023年"]["1週の回数"], 3 / 261 * 5, "2023の日数"); eq(" ".join(out["混ぜた"]["○の数ごと_数えた項目"]), "K01", "数えた項目"); eq(out["線"]["項目ごと"]["項目"]["K01"]["判断"], "並べるだけ", "線は並べるだけ"); eq(" ".join(k for k in out if k in ("線", "三角", "混ぜた")), "混ぜた 線 三角", "順(合わせた主 → 線だけ → 三角)")
    eq(" ".join(out[k]["呼び名"] for k in ("混ぜた", "線", "三角")), "合わせた主 線だけ 主の中の三角", "呼び名")
    a = out["線"]["全体"]
    for k, v in (("回数", 8), ("終わった", 7), ("まだ", 1), ("勝ち", 3), ("負け", 3), ("ゼロ", 1), ("勝率", 3 / 7), ("pips", 60.0), ("円(1万通貨)", 6000), ("平均R", 6 / 7),
                 ("70%までの差", .7 - 3 / 7), ("平均の得pips", 30.0), ("平均の損pips", -10.0), ("上位5回を抜いたpips", -20.0), ("1日の回数", 8 / 514), ("1週の回数", 8 / 514 * 5),
                 ("元手の倍(1%)", (1.03 * .99) ** 3), ("元手の倍(2%)", ((1 + 3 * (1/60)) * (1 - (1/60))) ** 3), ("元手の倍(2%)_上限なし", (1.06 * .98) ** 3), ("25倍で抑えた回数(2%)", 7), ("25倍で抑えた回数(1%)", 0), ("一番大きい落ち込み(1%)", .01), ("一番大きい落ち込み(2%)", (1/60)), ("一番大きい落ち込み(2%)_上限なし", .02), ("1年で2倍までの差(1%)", 2 - ((1.03 * .99) ** 3) ** (365 / 720))):
        eq(a[k], v, "線 " + k)
    y = out["線"]["年ごと"]
    for k, v in (("回数", 5), ("勝ち", 2), ("負け", 2), ("pips", 40.0), ("元手の倍(1%)", (1.03 * .99) ** 2)): eq(y["2022年"][k], v, "線2022 " + k)
    for k, v in (("回数", 3), ("まだ", 1), ("pips", 20.0), ("元手の倍(1%)", 1.03 * .99), ("2倍までの差(1%)", 2 - 1.03 * .99)): eq(y["2023年"][k], v, "線2023 " + k)
    t = out["三角"]["全体"]            # 重なった2回は、どちらも元手1の1%を賭ける: 1 + .03 + .03 = 1.06 → .99 → .99
    for k, v in (("回数", 4), ("勝ち", 2), ("負け", 2), ("勝率", .5), ("pips", 40.0), ("元手の倍(1%)", 1.06 * .99 * .99), ("元手の倍(2%)", (1 + 6 * (1/60)) * (1 - (1/60)) ** 2), ("一番大きい落ち込み(1%)", 1 - .99 ** 2)):
        eq(t[k], v, "三角 " + k)
    m = out["混ぜた"]["全体"]
    for k, v in (("回数", 12), ("勝ち", 5), ("負け", 5), ("ゼロ", 1), ("まだ", 1), ("pips", 100.0), ("勝率", 5 / 11)): eq(m[k], v, "混ぜた " + k)
    it = out["線"]["項目ごと"]; k1 = it["項目"]["K01"]
    for v, n, pips in (("○", 3, 90.0), ("×", 3, -30.0), ("まだ", 1, 0.0), ("分からない", 1, 0.0), ("対象外", 0, 0.0)): eq(k1[v]["回数"], n, "K01 " + v); eq(k1[v]["pips"], pips, "K01 pips " + v)
    eq(k1["○"]["勝率"], 1.0, "K01 ○勝率"); eq(k1["×"]["勝率"], 0.0, "K01 ×勝率"); eq(k1["差(○-×)R"], 4.0, "K01 差"); eq(k1["30回以上"], False, "30回"); eq(out["混ぜた"]["項目ごと"]["項目"]["K01"]["判断"], "まだ分からない", "判断")
    eq(k1["2年で同じ向き"], True, "2年"); eq(it["比べた項目の数"], 1, "比べた数(K02 は × が無い)"); eq(it["項目"]["K02"]["p"], None, "K02 p")
    n = out["線"]["○の数ごと"]
    eq(2 in n, False, "K02は数えない"); eq(n[1]["回数"], 3, "○1個"); eq(n[0]["回数"], 5, "○0個"); eq(n[1]["pips"], 90.0, "○1個 pips")
    eq(out["線"]["根拠の数ごと"]["2"]["回数"], 2, "根拠2"); eq(out["線"]["根拠の数ごと"]["0"]["pips"], 0.0, "根拠0")
    p = out["線"]["印の付いた回"]
    eq(p["利確が窓で飛んだ"]["回数"], 1, "印 窓"); eq(p["利確が窓で飛んだ"]["始値で数えた時との差pips"], 2.5, "印 差"); eq(p["入った瞬間に損切りの外"]["pips"], -10.0, "印 外"); eq(p["足の穴"]["回数"], 0, "印 穴")
    # でたらめ: 上への世界では 買い=+3R・売り=-1R と決まる。下への世界では逆。
    d = out["線"]["でたらめ"]
    eq(d["主の平均R"], 6 / 7, "でたらめ 主"); eq(d["でたらめの平均R"], (5 * 3 - 2) / 7, "でたらめ 上"); eq(d["上から何パーセント"], 100.0, "上から 上の世界"); eq(d["組の数"], 200, "組")
    d = R.report(res, items, marks, world(R, False), boot=300)["線"]["でたらめ"]
    eq(d["でたらめの平均R"], (-5 + 2 * 3) / 7, "でたらめ 下"); eq(d["上から何パーセント"], 0.0, "上から 下の世界")


def broken(R):
    res, items, marks = tables(R); bars = world(R, True)
    run = lambda a=res, b=items, c=marks: R.report(a, b, c, bars, boot=10, draws=2)
    def edit(table, i, col, v):
        x = table.copy(); x.loc[x.id == i, col] = v; return x
    stops(lambda: run(a=res.drop(columns="理由")), "列が無い")
    stops(lambda: run(a=edit(res, "SYN02", "損切り", "")), "欠け(空)")
    stops(lambda: run(a=edit(res, "SYN02", "出た時刻", "")), "終わった回の出た時刻が空")
    stops(lambda: run(a=pd.concat([res, res.iloc[[0]]])), "重なり")
    stops(lambda: run(b=items.iloc[1:]), "項目の表に行が足りない")
    stops(lambda: run(c=marks.drop(columns="足の穴")), "印の列が無い")
    stops(lambda: run(a=edit(res, "SYN02", "出た時刻", "2022-03-01T11:59")), "出た時刻が入る時刻より前")
    stops(lambda: run(a=edit(res, "SYN02", "損切り", "150.100")), "損切りが反対側に無い")
    stops(lambda: run(b=edit(items, "SYN02", "K01", "半分")), "決まりに無い値")
    stops(lambda: run(a=edit(res, "SYN02", "id", "R0007"), b=edit(items, "SYN02", "id", "R0007"), c=edit(marks, "SYN02", "id", "R0007")), "試験用の門で本物の形の id")


def statistics(R):
    eq(max(abs(a - b) for a, b in zip(R.holm([.01, .04, .03, .005]), [.03, .06, .06, .02])), 0.0, "Holm の手の計算")
    rng = np.random.RandomState(5); n = 1200
    days = [d for d in pd.date_range("2022-03-01", "2022-12-30", freq="B")] + [d for d in pd.date_range("2023-03-01", "2023-12-29", freq="B")]
    t_in = pd.to_datetime([days[k] for k in rng.randint(0, len(days), n)]) + pd.Timedelta("10h")
    cols = [f"K{k:02d}" for k in range(1, 21)]; wrong = 0; strong = 0; trials = 10
    for trial in range(trials):
        q = pd.DataFrame(dict(t_in=t_in, done=True, R=np.where(rng.rand(n) < .3, 3.0, -1.0))); q["pips"] = q.R * 10
        for c in cols: q[c] = np.where(rng.rand(n) < .5, "○", "×")
        wrong += any(v["判断"] != "まだ分からない" for v in R.item_compare(q, cols, boot=2000, seed=trial)["項目"].values())
        q["R"] = np.where(rng.rand(n) < np.where(q.K01 == "○", .5, .2), 3.0, -1.0); q["pips"] = q.R * 10
        got = R.item_compare(q, cols, boot=2000, seed=trial)["項目"]
        strong += got["K01"]["判断"] == "効いた(○の方が良い)"; wrong_other = sum(got[c]["判断"] != "まだ分からない" for c in cols[1:])
        assert wrong_other <= 2, ("差の無い項目が多く通った", wrong_other)
    print(f"差の無い項目20個×{trials}回で、1つでも「効いた」が出た回 {wrong}/{trials}。はっきり差のある項目が「効いた」になった回 {strong}/{trials}")
    assert wrong <= 2 and strong == trials


def main():
    print("本物の門で止まった:", STOPPED)
    if STOPPED: stops(lambda: load("edreport_real"), "本物の門のまま読み込む")
    stub = types.ModuleType("study_gate"); stub.SYNTHETIC_ONLY = True; stub.require = lambda _d: None; sys.modules["study_gate"] = stub
    R = load()
    numbers(R); broken(R); statistics(R)
    print("合った確かめ", OK_COUNT)


if __name__ == "__main__":
    main()
