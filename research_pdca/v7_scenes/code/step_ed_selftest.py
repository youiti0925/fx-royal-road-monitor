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
    real.require(HERE.parent / "oudo1"); STOPPED = False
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


def break_even(R):
    """K65 の手の答え 5 回。R = +2, +3, -1, -1, -0.4。利確の幅 ÷ 損切りの幅 = 2, 3, 2, 4, 2.5(損切り 10pips、買い 150.000)。
    勝ちの平均 2.5R、負けの平均の損 0.8R → 損益分岐の勝率 = 0.8 / 3.3。先に決めた幅 = (1/3 + 1/4 + 1/3 + 1/5 + 2/7) / 5。"""
    q = pd.DataFrame(dict(done=True, R=[2.0, 3.0, -1.0, -1.0, -.4], 入る値段=150.0, 損切り=149.9, 利確=[150.2, 150.3, 150.2, 150.4, 150.25])); q["pips"] = q.R * 10
    a = R.basic(q)
    eq(a["勝率"], .4, "手5回 勝率"); eq(a["損益分岐の勝率"], 8 / 33, "手5回 損益分岐"); eq(a["先に決めた幅の損益分岐"], (1/3 + 1/4 + 1/3 + 1/5 + 2/7) / 5, "手5回 幅の損益分岐")
    eq(R.basic(q[q.R > 0])["損益分岐の勝率"], None, "負けが無い時は出さない"); eq(R.basic(q.drop(columns=["利確"]))["先に決めた幅の損益分岐"], None, "幅の列が無い時")
    names = list(a); eq(names.index("損益分岐の勝率"), names.index("勝率") + 1, "勝率のすぐ横")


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


def tool(name, file):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def beside_every_rate():
    """K65 の手の答え(ほかの道具)。買い 3 回、損切り 10pips・利確 30pips、+20・−10・−10 pips(R = 2・−1・−1)→ 損益分岐 1/3、幅では 1/4。
    ずれ 1.0pips を引くと R = 1.9・−1.1・−1.1 → 1.1/3.0。"""
    sys.path.insert(0, str(HERE / "code"))
    rows = [dict(id=f"SYN{i}", 向き="買い", 入る時刻=f"2022-03-0{i}T10:00", 出た時刻=f"2022-03-0{i}T11:00", 理由="利確" if w > 0 else "損切り", 入る値段="150.000", 出た値段=f"{150 + w / 100:.3f}",
                 損切り="149.900", 利確="150.300", 組="主") for i, w in enumerate((20, -10, -10), 1)]
    T = pd.DataFrame(rows)
    C = tool("st_cost", "step_cost_side.py"); bar_t, close = C.fake_bars(); q, open_n = C.trades(T); res = C.table(q, bar_t, close, C.rate_table())
    for name, real in (("費用なし", 1 / 3), ("ずれ1.0", 1.1 / 3)):
        r = res[(res["出し方"] == name) & (res["期間"] == "全期間")].iloc[0]
        eq(float(r["損益分岐の勝率"]), real, "費用 " + name + " 損益分岐"); eq(float(r["先に決めた幅の損益分岐"]), .25, "費用 幅の損益分岐")
    eq("勝率 33.3%(損益分岐 36.7%・先に決めた幅では 25.0%)" in C.text(res, open_n, "xA"), True, "費用の文")
    G = tool("st_go", "step_go_money.py"); o, _mo, sm = G.report(G.from_trades(T.assign(出た値段=T["出た値段"]))[0])
    r = o[(o["期間"] == "全期間(約2年)") & (o["1回に賭ける割合"] == .01)].iloc[0]
    eq(float(r["損益分岐の勝率"]), .3333, "お金の表 損益分岐"); eq(float(r["先に決めた幅の損益分岐"]), .25, "お金の表 幅"); eq(sm["損益分岐の勝率"], .3333, "お金のまとめ 損益分岐")
    eq(list(o.columns).index("損益分岐の勝率"), list(o.columns).index("勝率") + 1, "お金の表 勝率のすぐ横"); eq("損益分岐70%になるまでやり続けろ" in sm["70%の注"], True, "お金のまとめ K66")
    z = pd.DataFrame(dict(pips=[20.0, -10, -10], R=[2.0, -1, -1]))
    eq(float(tool("st_ej", "step_ej_before.py")._stats(z)["損益分岐の勝率"]), 1 / 3, "EJ の表 損益分岐")
    a = pd.DataFrame(dict(id=["SYN1", "SYN2", "SYN3"], R=z.R, pips=z.pips, 理由=["利確", "損切り", "損切り"], 入った時刻=["2022-03-01T10:00", "2022-03-02T10:00", "2022-03-03T10:00"]))
    for file, key in (("step_pm_prob.py", "主"), ("step_pm2_check.py", "主")):
        eq(float(tool("st_" + file[:-3], file).compare(a, a)[key]["損益分岐の勝率"]), 1 / 3, file + " 損益分岐")


def why(d, h, mid="、4時間足は"):
    return f"上の足に逆らわない決まり。買い。日足は流れ{d}・並び上{mid}流れ{h}・並び上→×"


def higher_frames(R):
    """K12・K43・K66 の手の答え。食い違う = SYN01(上/下。+30pips)・SYN02(下/上。−10)・三角 SYNT2(下/上。+30)。様子見 = SYN03・SYN04(食い違いに数えない)。"""
    res, items, marks = tables(R); flows = {i: why("上", "上") for i in res.id}
    flows.update(SYN01=why("上", "下"), SYN02=why("下", "上", "でそろわないので4時間足だけで決める。"), SYN03=why("上", "様子見"), SYN04=why("様子見", "様子見"), SYNT2=why("下", "上", "__抜けでそろわないので4時間足だけで決める。"))
    extra = pd.DataFrame(dict(id=list(flows), K08_理由=list(flows.values())))
    out = R.report(res, items, marks, world(R, True), boot=10, draws=2, extra=extra)
    for g, n_yes, pips_yes, n_no, pips_no, yoko in (("混ぜた", 3, 50.0, 9, 50.0, 2), ("線", 2, 20.0, 6, 40.0, 2), ("三角", 1, 30.0, 3, 10.0, 0)):
        t = out[g]["上の足の食い違い"]
        eq(t["食い違う回"]["回数"], n_yes, g + " 食い違う"); eq(t["食い違う回"]["pips"], pips_yes, g + " 食い違う pips"); eq(t["食い違わない回"]["回数"], n_no, g + " 食い違わない")
        eq(t["食い違わない回"]["pips"], pips_no, g + " 食い違わない pips"); eq(t["様子見がある回の数(食い違いに数えない)"], yoko, g + " 様子見")
    eq(out["混ぜた"]["全体"]["回数"], 12, "主は分けても 12 のまま")
    stops(lambda: R.report(res, items, marks, world(R, True), boot=10, draws=2, extra=extra.assign(K08_理由="読めない文")), "K08_理由 が読めない")
    eq(out["線"]["入る形"], "戻りを待つ(retest)", "線の入る形"); eq(out["三角"]["入る形"], "抜けを確かめて入る(breakout)", "三角の入る形"); eq(out["混ぜた"]["入る形"], "戻りを待つ(retest)、抜けを確かめて入る(breakout)", "混ぜた入る形")
    eq(any(r["列"] == "入る形" for r in out["混ぜた"]["分けて見る列"]["行"]), False, "線・三角の分けと重ねて出さない")
    note = out["70%の注"]; quote = "損益分岐70%になるまでやり続けろ"
    eq(quote in note and "M133" in note and "70% の意味は所有者に確かめていない。勝率の目安として横に書くだけ。" in note, True, "K66 の文")
    said = (ROOT / "research_pdca/materials/owner_messages.txt").read_text(encoding="utf-8"); eq(quote in said.split("===== M133 ")[1].split("=====", 2)[1], True, "M133 の原文にある")
    S = tool("st_tfs", "step_bn_tfsplit.py")
    M = pd.DataFrame(dict(id=["SYNa", "SYNb_cf", "SYNc", "SYNd"], 形=["e2", "c_cf", "e2", "c"], 組_合わせ=["主", "重ね", "外", "主"]))
    C = pd.DataFrame(dict(id=M.id, K08_理由=[why("上", "下"), why("下", "様子見"), why("上", "上"), why("上", "上")]))
    B = pd.DataFrame(dict(id=["SYNa"], k08_d_flow=["上"], k08_h4_flow=["下"]))
    t, n_bh = S.build(M, C, B)
    eq("|".join(",".join(x) for x in t[["id", "入る形", "上の足", "様子見あり"]].values), "SYNa,戻りを待つ(retest),食い違う,|SYNb_cf,抜けを確かめて入る(breakout),食い違わない,○", "小さい表の行"); eq(n_bh, 1, "BH と照らした数")
    stops(lambda: S.build(M, C, B.assign(k08_h4_flow="上")), "BH と違う流れ")


def line_slope(R):
    """条件数の傾きの手の答え。1 週に 1 回、前の年 40・後の年 40。数 n = 0〜4 を順に、R = −1 + 0.5 n ちょうど → 傾き 0.5(2 年とも)、ずれが無いので p=0。
    数が空の回(R=99)と、まだの回は入れない。役割の帯の数の列は混ぜない。"""
    t = list(pd.date_range("2022-02-14 10:00", periods=40, freq="7D")) + list(pd.date_range("2023-02-06 10:00", periods=40, freq="7D"))
    n = [k % 5 for k in range(80)]
    X = pd.DataFrame(dict(id=[f"SYN{k}" for k in range(80)] + ["SYNx", "SYNy"], done=[True] * 81 + [False], R=[-1 + .5 * v for v in n] + [99.0, None], t_in=t + [t[0], t[1]]))
    K = pd.DataFrame({"id": X.id, R.K23_COL: [str(v) for v in n] + ["", "4"], "役割の帯_条件数": "4"})
    o = R.k23_slope(X, K)
    for k, v in (("回数", 80), ("回数2022", 40), ("回数2023", 40), ("数が空で入れない回", 1), ("傾き", .5), ("傾き2022", .5), ("傾き2023", .5), ("幅下", .5), ("幅上", .5), ("p", 0.0), ("2年とも同じ向き", True), ("向き", "多いほど良い")):
        eq(o[k], v, "条件数の傾き " + k)
    eq("判定" in o, False, "判定は出さない")
    few = R.k23_slope(X.iloc[:50], K); eq(few["傾き"], None, "後の年が 30 回に足りない"); eq(few["出せない理由"], "回数が足りず決められない", "理由")
    stops(lambda: R.k23_slope(X, K.iloc[1:]), "行が足りない"); stops(lambda: R.k23_slope(X, K.assign(**{R.K23_COL: "5"})), "5 は無い")
    now = pd.DataFrame(dict(id=X.id, K23="×"))       # 数えた表の K23 の答えと、条件数の表の K23 が違う = 古い表
    stops(lambda: R.k23_slope(X, K.assign(K23="○"), now), "条件数の表が古い"); eq(R.k23_slope(X, K.assign(K23="×"), now)["回数"], 80, "同じ答えなら通る")
    for f in ("step_tr5_k23.csv.gz", R.K23_TABLE):          # 列の名前だけ見る(中は読まない)
        eq({"id", R.K23_COL} <= set(pd.read_csv(HERE / "tables" / f, comment="#", nrows=0).columns), True, f + " の列")
    res, items, marks = tables(R); k = pd.DataFrame({"id": res.id, R.K23_COL: "2"}); bars = world(R, True)
    key = "水平の線の条件数の傾き(並べるだけ)"
    eq(R.report(res, items, marks, bars, boot=10, draws=2, judge=True, k23=k)[key]["回数"], 11, "主の report に 1 行")
    eq(key in R.report(res, items, marks, bars, boot=10, draws=2, k23=k), False, "主でない report には出さない")


def main():
    print("本物の門で止まった:", STOPPED)
    if STOPPED: stops(lambda: load("edreport_real"), "本物の門のまま読み込む")
    stub = types.ModuleType("study_gate"); stub.SYNTHETIC_ONLY = True; stub.require = lambda _d: None; sys.modules["study_gate"] = stub
    R = load()
    numbers(R); break_even(R); beside_every_rate(); higher_frames(R); line_slope(R); broken(R); statistics(R)
    print("合った確かめ", OK_COUNT)


if __name__ == "__main__":
    main()
