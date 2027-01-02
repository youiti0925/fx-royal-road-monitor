"""実験。観測専用 / READY通知不可 / 売買未使用。checks.py の試験(作り物)。python -B -m pytest test_checks.py -q -p no:cacheprovider"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks as C                                           # noqa: E402
from checks import NG, OK, UNK, NOMAT, PENDING, NEITHER, A, np, pd

SIDES = (1, -1)
T = pd.Timestamp("2022-09-15 12:00")


# ---------------- K01 ----------------
def daily(up=1, jp_rows=500, spx=True):
    """up=+1: 金利差が広がり、FRB利上げ、USDが強く、株高(円安向き)。-1 はその逆。"""
    days = pd.bdate_range("2022-07-01", "2022-09-14")
    ramp = up * np.arange(len(days)) * .01
    jdays = pd.bdate_range("2021-10-01", periods=jp_rows)
    jdays = jdays[jdays < "2022-09-15"]
    fed = pd.DataFrame(dict(datetime_utc=[pd.Timestamp("2022-07-27 18:00")], change_bp=[75 * up], label=["hike" if up > 0 else "cut"]))
    boj = pd.DataFrame(dict(datetime_utc=[pd.Timestamp("2022-07-21 03:00")], label=["no_change"]))
    cur = pd.DataFrame(dict(date=days, usable_from=days + pd.Timedelta("1D"), strength_USD=.1 * up, strength_JPY=-.1 * up, rank_USD=1, rank_JPY=7))
    return dict(us10=pd.Series(3 + ramp, index=days), jp10=pd.Series(.2, index=jdays),
                spx=pd.Series(4000 + 1000 * ramp, index=days) if spx else pd.Series([], dtype=float, index=pd.DatetimeIndex([])),
                fed=fed, boj=boj, cur=cur)


def test_k01_records_all_four_both_sides():
    for up in SIDES:
        for sg in SIDES:
            total, parts, funda = C.k01(T, sg, daily(up))
            assert total["a"] == OK and all(v == up for v, _ in parts.values()), parts
            assert funda["a"] == (OK if up == sg else NG)
            assert "集めていない: VIX" in total["why"]


def test_k01_missing_is_named_and_nothing_is_x():
    total, parts, _ = C.k01(T, 1, daily(spx=False))
    assert total["a"] == UNK and total["reason"] == NOMAT and "リスクの向き: 集めていない" in total["why"]
    E = daily()
    E = dict(E, us10=E["us10"].iloc[:0], spx=E["spx"].iloc[:0], fed=E["fed"].iloc[:0], cur=E["cur"].iloc[:0])
    total, _, funda = C.k01(T, 1, E)
    assert total["a"] == NG and funda["a"] == UNK and funda["reason"] == NOMAT


def test_k01_ignores_later_values_and_releases():
    D = daily(); before = C.k01(T, 1, D)
    later = pd.bdate_range("2022-09-15", "2022-10-30")          # 当日の日ごとの値も、まだ出ていない物として使わない
    add = lambda s, v: pd.concat([s, pd.Series(v, index=later)])
    D2 = dict(D, us10=add(D["us10"], 0.1), spx=add(D["spx"], 1.0),
              jp10=add(D["jp10"], 9.0),
              fed=pd.concat([D["fed"], pd.DataFrame(dict(datetime_utc=[T + pd.Timedelta("1min")], change_bp=[-100], label=["cut"]))]),
              boj=pd.concat([D["boj"], pd.DataFrame(dict(datetime_utc=[T], label=["tightening_step"]))]),
              cur=pd.concat([D["cur"], pd.DataFrame(dict(date=later, usable_from=later + pd.Timedelta("1D"), strength_USD=-9.0, strength_JPY=9.0, rank_USD=7, rank_JPY=1))]))
    assert C.k01(T, 1, D2) == before


def test_japan_value_is_the_day_before():
    jp = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2022-09-13", "2022-09-14", "2022-09-15"]))
    assert C.jp_known(jp, pd.Timestamp("2022-09-15")) == (2.0, pd.Timestamp("2022-09-14"))
    assert C.jp_known(jp, pd.Timestamp("2022-09-13")) == (None, None)


def test_k01_japan_yield_moves_the_direction_both_sides():
    for up in SIDES:                                               # 日本の金利が米より大きく動くと、金利の向きが反対になる
        D = daily(up)
        D["jp10"] = pd.Series(.2 + up * .03 * np.arange(len(D["jp10"])), index=D["jp10"].index)
        for sg in SIDES:
            total, parts, funda = C.k01(T, sg, D)
            assert parts["金利"][0] == -up and funda["a"] == (OK if -up == sg else NG)


def test_japan_file_is_the_daily_one_in_the_period():
    jp = C.load_daily()["jp10"]
    assert jp.index.min() >= pd.Timestamp("2022-02-01") and jp.index.max() <= pd.Timestamp("2024-01-31")
    assert jp.index.to_series().diff().median() == pd.Timedelta("1D")


def test_currency_rank_uses_the_same_20_days():
    """20日の USD−JPY が + なら、ドルの順位は円より上(逆も)。131回の表で確かめる。"""
    t = pd.read_csv(C.HERE / "tables/checks_131.csv", comment="#")
    got = t["K01_why"].str.extract(r"USD−JPY の強さ([+-][\d.]+)\([^)]*20日の合計の順位 USD(\d)位 JPY(\d)位").astype(float)
    assert len(got.dropna()) == 131
    d, u, j = got[0], got[1], got[2]
    assert (u[d > 0] < j[d > 0]).all() and (u[d < 0] > j[d < 0]).all()
    for sg in SIDES:
        assert "USD1位 JPY2位" in C.k01(T, sg, daily(1))[0]["why"] and "USD2位 JPY1位" in C.k01(T, sg, daily(-1))[0]["why"]


def test_q3_names_the_opposite_foot():
    for sg in SIDES:
        view = dict(D=-sg, H4=sg, M5=0); shape = dict(D=0, H4=-sg, M5=0)
        t = C.against_feet(sg, view, shape, "M5", NG, NG)           # 日足がレンジでも、流れが逆なら名前を出す
        assert "日足が逆(流れが" in t and "4時間足が逆(形が" in t and "K08は4時間足で決めている" in t and "入る足の5分足が様子見" in t
        t = C.against_feet(sg, dict(view, M5=-sg), dict(D=-sg, H4=sg, M5=0), "M5", NG, NG)
        assert "日足が逆(流れが" in t and "4時間足が逆" not in t and "5分足が逆" in t
        assert C.against_feet(sg, dict(D=sg, H4=sg, M5=sg), dict(D=sg, H4=sg, M5=sg), "M5", OK, OK) == ""


# ---------------- K09 ----------------
def test_k09_line_reached_or_not_both_sides():
    for sg in SIDES:
        ext, close = 140.0, 140.0 + sg * .3
        a, got = C.k09(sg, ext, close, .5, [140.0 - sg * .05], [], NG, "帯B")
        assert a["a"] == OK and got and "4時間足の線" in got[0]
        a, got = C.k09(sg, ext, close, .5, [140.0 - sg * 1.0], [140.0 + sg * 2.0], NG, "帯B")
        assert a["a"] == NG and not got
        a, got = C.k09(sg, ext, close, .5, [], [140.0], NG, "帯B")
        assert a["a"] == OK and "日足の線" in got[0]
        a, _ = C.k09(sg, ext, 140.0 - sg * .5, .5, [140.0], [], NG, "帯B")            # 届いたが終値で抜けた
        assert a["a"] == NG and "届いたが終値で抜けた" in a["why"]


def test_k09_says_which_of_not_reached_or_wrong_way():
    for sg in SIDES:
        wrong = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "逆: 4時間足の波(入る向きと逆) 帯1〜2 / 参考: 1時間足の波 → 帯に届いていない")[0]["why"]
        short = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "4時間足の波 帯1〜2 → 帯に届いていない / 参考: 1時間足の波(入る向きと逆)")[0]["why"]
        assert "帯B: 向きが逆" in wrong and "帯に届いていない" not in wrong
        assert "帯B: 帯に届いていない" in short and "向きが逆" not in short
        assert all("日足の戻りの帯: まだ見ていない" in w for w in (wrong, short))
        dead = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "4時間足の波 帯1〜2 → 失効(終値で92%まで戻した) / 参考: 1時間足の波 → 帯に届いていない")[0]["why"]
        assert "帯B: 失効(終値で92%" in dead and "帯に届いていない" not in dead
        ref = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "4時間足の波 帯1〜2 → 帯に届いていない / 参考: 1時間足の波 → 失効(終値で92%まで戻した)")[0]["why"]
        assert "帯B: 帯に届いていない" in ref and "失効" not in ref                 # 参考の失効は答えの理由にしない
        both = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "逆: 4時間足の波 → 失効(終値で92%まで戻した) / 参考: x")[0]["why"]
        assert "向きが逆" in both and "失効(終値で92%" in both


def test_line_axis_flat_or_slant():
    flat_o, flat_x, flat_n = A(OK, "w"), A(NG, "w"), A(UNK, "w", NEITHER)
    assert C.line_axis(flat_n, OK, "型の線")["a"] == OK and "斜めの線で○" in C.line_axis(flat_n, OK, "")["why"]
    assert C.line_axis(flat_x, OK, "")["a"] == OK and "水平の線で○" in C.line_axis(flat_o, NG, "")["why"]
    assert C.line_axis(flat_x, NG, "")["a"] == NG and C.line_axis(flat_n, NG, "")["reason"] == NEITHER
    assert C.line_axis(flat_x, None, "")["reason"] == NOMAT and C.line_axis(flat_o, None, "")["a"] == OK


def test_k09_zone_and_missing_table():
    assert C.k09(1, 140.0, 140.2, .5, [], [], OK, "帯B")[0]["a"] == OK
    a, _ = C.k09(1, 140.0, 140.2, .5, [], [], None, "帯A")
    assert a["a"] == UNK and a["reason"] == NOMAT and "まだ来ていない" in a["why"]
    a, _ = C.k09(1, None, 140.2, .5, [140.0], [], NG, "帯B")
    assert a["a"] == UNK and a["reason"] == NOMAT


def test_k09_daily_zone_both_sides():
    for sg in SIDES:
        wave = lambda why, ans, void=None: dict(ans=ans, why=why, void=void, wave={})
        a, got = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "", wave("日足の波 1→2 → 帯に届いた", OK))
        assert a["a"] == OK and got == ["日足の戻りの帯"]
        assert C.item_sr(got, a["why"], NG)["a"] != OK                        # 帯は「線」に数えない
        a, got = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "", wave("日足の波 1→2 → 失効(終値で90%まで戻した)", NG, .9))
        assert a["a"] == NG and not got and "日足の戻りの帯: 失効(終値で90%" in a["why"]
        a, _ = C.k09(sg, 140.0, 140.0, .5, [], [], NG, "帯B", "", wave("日足の波は読めない", UNK))
        assert a["a"] == UNK and a["reason"] == C.PENDING
        assert C.k09(sg, 140.0, 140.0, .5, [140.0], [], NG, "帯B", "", wave("x", UNK))[0]["a"] == OK


def test_daily_zone_uses_the_same_rule_as_k31():
    n = 60; end = np.datetime64("2022-06-01", "ns") + np.arange(n) * np.timedelta64(1, "D")
    for sg in SIDES:
        c = 140.0 + sg * np.r_[np.linspace(0, 10, 30), np.linspace(10, 1, 30)]        # 端の後、終値で90%戻す
        d = C.read.D({"D": (c, c + .1, c - .1, c)}, {"D": end}, {})
        w = dict(dir=sg, ok=1, start_px=140.0, start_t=str(end[0])[:16], end_px=140.0 + sg * 10, end_t=str(end[29])[:16], depth=.9, band_lo_px=1, band_hi_px=2)
        R = dict(T=str(end[-1])[:19], wave=dict(D=w))
        z = C.daily_zone(d, R, "M5", sg)
        assert z["ans"] == NG and abs(z["void"] - .9) < .01 and "失効" in C.daily_say(z)
        R2 = dict(T=str(end[40])[:19], wave=dict(D=dict(w, depth=.55)))             # 失効する前は届いた(後の足は見ない)
        assert C.daily_zone(d, R2, "M5", sg)["ans"] == OK


def test_zone_text_matches_the_void_columns_in_all_scenes():
    t = pd.read_csv(C.HERE / "tables/checks_131.csv", comment="#", keep_default_na=False).set_index("id")
    o = pd.read_csv(C.P / "v7_items/tables/items2_131.csv", comment="#", keep_default_na=False).set_index("id")
    assert len(t) == 131
    for why, void in (("K09_why", "wave_void_B"), ("K09_A_why", "wave_void_A")):
        said = t[why].str.split("日足の戻りの帯").str[0].str.contains("失効")
        assert list(t.index[said]) == list(t.index[o.loc[t.index, void].astype(str) != ""]), why
    assert list(t.day_void.astype(str)) == list(o.loc[t.index, "wave_void_D"].astype(str))


def test_d04_every_unknown_is_traced():
    t = pd.read_csv(C.HERE / "tables/checks_131.csv", comment="#", keep_default_na=False)
    u = pd.read_csv(C.HERE / "tables/d04.csv", comment="#", keep_default_na=False)
    assert len(u) == sum(int((t[c] == UNK).sum()) for c in C.D04_COLS)
    assert (u["無い物"] != "").all() and (u["無い理由"] != "").all()
    assert not ((u["理由の種類"] == NOMAT) & (u["無い物"] == C.NODATA)).any()


def test_broken_pull_point_moves_to_the_deepest_bar_since_then():
    n = 8; end = np.datetime64("2022-06-01T00:05", "ns") + np.arange(n) * np.timedelta64(5, "m")
    for sg in SIDES:
        base = 140.0; low = base + sg * np.array([.3, 0, .2, -.1, -.4, -.2, .1, -.9])     # 7本目は T より後
        d = C.read.D({"M5": (low, low + .05, low - .05, low)}, {"M5": end}, {})
        px = lambda j: low[j] - sg * .05
        q = dict(found=1, px=float(px(1)), t=str(end[1])[:16], broken=1)
        v, t, broke, orig = C.base_point(d, end[6], sg, q)
        assert broke == "yes" and abs(v - px(4)) < 1e-9 and t == str(end[4])[:16] and orig == q["px"]
        assert C.base_point(d, end[6], sg, dict(q, broken=0)) == (q["px"], q["t"], "no", q["px"])
        assert C.base_point(d, end[6], sg, dict(found=0)) == (None, None, "no", None)
        assert "割れた後の一番深い所" in C.k09(sg, v, v, .5, [], [], NG, "帯B", broken=True)[0]["why"]
        assert "割れた後" not in C.k09(sg, v, v, .5, [], [], NG, "帯B")[0]["why"]


def test_a_reason_is_shown_only_when_a_and_b_differ():
    why = "戻りの先=140.000 幅±12pips。戻りの帯A(K31_A): 届いた。日足の戻りの帯: x / 届いた物: 戻りの帯A(K31_A) / y"
    for b, a in ((NG, OK), (OK, NG)):
        t = C.a_note(dict(K09=b, K09_A=a, K09_A_why=why), dict(lo=136.757, hi=137.497))
        assert f"A={a}" in t and "136.757〜137.497" in t and "A の届いた物: 戻りの帯A(K31_A)" in t
    assert C.a_note(dict(K09=OK, K09_A=OK, K09_A_why=why), None) is None


def test_k08_no_says_which_flow_or_shape_is_against():
    t = pd.read_csv(C.HERE / "tables/checks_131.csv", comment="#", keep_default_na=False)
    bad = t[t["K47_上の足の向き"] == NG]
    assert len(bad) and all(("流れが" in w.split("。K08=×")[0]) or ("形が" in w.split("。K08=×")[0]) or "上の足(4時間足・日足)が逆" in w for w in bad["K47_上の足の向き_why"])
    for sg in SIDES:                                      # 流れは同じ向きで、形だけ逆の時は「形」と出る
        txt = C.against_feet(sg, dict(D=sg, H4=sg, M5=sg), dict(D=-sg, H4=sg, M5=sg), "M5", NG, None)
        assert "日足が逆(形が" in txt and "流れが" not in txt


# ---------------- K45 ----------------
def frame(close):
    c = np.asarray(close, float); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(o=o, h=np.maximum(o, c) + .01, l=np.minimum(o, c) - .01, c=c))


def trending(sg, n=300):
    t = np.arange(n)
    return frame(140 + sg * .02 * t + .1 * np.sin(t / 3) * (t / n))


def test_k45_judge_o_and_x():
    assert C.judge45("レンジ", "RSI 70/30 の逆張り", True) == OK
    assert C.judge45("トレンド", "RSI 70/30 の逆張り", True) == NG           # トレンドでRSI逆張り=一律に読んだ
    assert C.judge45("スクイーズ", "向きを読んだ", True) == NG
    assert C.judge45("スクイーズ", "スクイーズは待つ", None) == OK
    assert C.judge45("不明", "", None) == UNK


def test_k45_reads_by_state_and_says_what_is_missing():
    for sg in SIDES:
        x = trending(sg)
        a, r = C.k45(x, sg)
        assert r["n"]["状態"] == "トレンド" and a["a"] == OK and "読み方=" in a["why"]
        assert C.indicator_item(a, r, sg)["a"] == OK
        a2, r2 = C.k45(x, -sg)
        assert C.indicator_item(a2, r2, -sg)["a"] == NG
    a, _ = C.k45(trending(1, 50), 1)
    assert a["a"] == UNK and a["reason"] == NOMAT and "140" in a["why"]


def test_k45_uses_closed_bars_only():
    n = 400; end = np.datetime64("2022-09-01", "ns") + np.arange(n) * np.timedelta64(5, "m")
    x = trending(1, n)
    d = C.read.D({"M5": tuple(x[k].values for k in "ohlc")}, {"M5": end}, {})
    T0 = end[299]
    before = C.k45(C.bars(d, "M5", T0), 1)
    y = x.copy(); y.loc[300:, ["o", "h", "l", "c"]] = 100.0
    d2 = C.read.D({"M5": tuple(y[k].values for k in "ohlc")}, {"M5": end}, {})
    assert repr(C.k45(C.bars(d2, "M5", T0), 1)) == repr(before)


# ---------------- K47 の8項目 ----------------
def test_each_of_eight_items_o_and_x():
    for sg in SIDES:
        assert C.item_upper(sg, OK, (sg, sg))["a"] == OK and C.item_upper(sg, NG, (-sg, -sg))["a"] == NG
        assert C.item_upper(sg, OK, (0, 0))["reason"] == NEITHER and C.item_upper(sg, None, (0, 0))["reason"] == NOMAT
        assert C.item_dow(sg, sg, "M5")["a"] == OK and C.item_dow(sg, -sg, "M5")["a"] == NG and C.item_dow(sg, 0, "M5")["reason"] == NEITHER
    assert C.item_sr(["日足の線 140.000"], "", NG)["a"] == OK and C.item_sr([], "", OK)["a"] == OK
    assert C.item_sr([], "", None)["reason"] == NOMAT
    assert C.item_sr([], "日足の線 140.000は届いたが終値で抜けた", NG)["a"] == NG
    assert C.item_sr(["戻りの帯B(K31)"], "届いた物: 戻りの帯B", NG)["reason"] == NEITHER   # 帯は線ではない
    assert C.item_pattern(OK, "", NG)["a"] == OK and C.item_pattern(NG, "逆の型 三尊", NG)["a"] == NG
    assert C.item_pattern(NG, "無い", "まだ")["reason"] == PENDING and C.item_pattern(NG, "無い", NG)["reason"] == NEITHER
    assert C.item_pattern(OK, "逆の型", NG)["reason"] == NEITHER and C.item_pattern(None, "", None)["reason"] == NOMAT
    up = "5分足: 実体1.20ATR(陰線、入る向きでない) 逆向きのひげ0.10ATR"
    wick = "5分足: 実体0.20ATR(陽線、入る向きと同じ) 逆向きのひげ0.90ATR(実体より長い)"
    none = "5分足: 実体0.20ATR(陰線、入る向きでない) 逆向きのひげ0.10ATR"
    assert C.item_candle(OK, NG, "")["a"] == OK and C.item_candle(NG, NG, up)["a"] == NG and C.item_candle(NG, NG, wick)["a"] == NG
    assert C.item_candle(NG, NG, none)["reason"] == NEITHER and C.item_candle(OK, NG, wick)["reason"] == NEITHER
    assert C.item_from_table(OK, "w", "K53")["a"] == OK and C.item_from_table(NG, "w", "K53")["a"] == NG
    assert C.item_from_table(None, "", "K53")["reason"] == NOMAT


def items(o=8, x=0, neither=0, pending=0):
    L = [A(OK, "")] * o + [A(NG, "")] * x + [A(UNK, "n", NEITHER)] * neither + [A(UNK, "p", PENDING)] * pending
    return dict(zip(C.EIGHT, L + [A(OK, "")] * (8 - len(L))))


def test_k47_o_and_x():
    assert C.k47(items(4, 2, 2))["a"] == OK
    bad = items(); bad["型"] = dict(a=UNK, why="", reason="")
    assert C.k47(bad)["a"] == NG
    del bad["型"]
    assert C.k47(bad)["a"] == NG


def test_unknown_needs_a_reason():
    try:
        A(UNK, "x")
    except AssertionError:
        pass
    else:
        raise AssertionError("理由なしの分からないが作れた")
    T_ = pd.DataFrame(dict(q=[UNK, UNK], q_reason=["", NEITHER]))
    assert C.no_reason(T_) == 1


def test_k48():
    assert C.k48(items(8))["a"] == OK and C.k48(items(6, 0, 2))["a"] == OK
    a = C.k48(items(6, 2)); assert a["a"] == NG and "2個" in a["why"]
    assert C.k48(items(7, 0, 0, 1))["a"] == UNK


def axes(marks):
    m = dict(o=A(OK, ""), x=A(NG, ""), n=A(UNK, "", NEITHER), p=A(UNK, "", PENDING))
    return dict(zip(C.AXES, (m[c] for c in marks)))


def test_k49_o_x_and_both_cases():
    assert C.k49(axes("oooxx"))[0]["a"] == OK and C.k49(axes("ooxxx"))[0]["a"] == NG
    a, lo, hi = C.k49(axes("ooppx"))
    assert (lo, hi) == (2, 4) and a["a"] == UNK and "見送り(0〜2)〜候補(3〜4)" in a["why"]
    assert C.k49(axes("oonnx"))[0]["a"] == NG          # どちらでもない は多い場合に足さない


def test_k44_change():
    assert C.k44_change(axes("ooooo")) == "変わる"                      # 本命→候補
    assert C.k44_change(axes("oxxxo")) == "変わらない"
    assert C.k44_change(axes("oooox")) == "変わる"
    assert C.k44_change(axes("ooxxp")) == "決まらない"


def q_of(sg, *, shape, up, k15, ma, bb, k36, k53, candle, k43=NG):
    it = items(8); it["上の足の向き"] = up; it["ローソク足"] = candle; it["支え・抵抗"] = A(OK if shape == sg else NG, "")
    return C.questions(sg, it, C.q_line(it["支え・抵抗"], k43, ""), shape, k15, ma, bb, k36, k53, "w")


def test_k50_o_and_x_each_question():
    for sg in SIDES:
        good = q_of(sg, shape=sg, up=A(OK, ""), k15=OK, ma=True, bb="収縮中", k36=NG, k53=OK, candle=A(OK, ""))
        assert [v["a"] for v in good.values()] == [OK] * 6 and C.k50(good)["a"] == OK
        walk = "下へバンドウォーク" if sg > 0 else "上へバンドウォーク"
        bad = q_of(sg, shape=0, up=A(NG, ""), k15=NG, ma=True, bb=walk, k36=NG, k53=NG, candle=A(NG, ""))
        assert [v["a"] for v in bad.values()] == [NG] * 6 and C.k50(bad)["a"] == NG
        only4 = dict(good); only4[C.QS[3]] = A(NG, "")
        assert C.k50(only4)["a"] == OK                                # 4番は記録だけ
        miss = q_of(sg, shape=sg, up=A(OK, ""), k15=OK, ma=True, bb="", k36=NG, k53=None, candle=A(OK, ""))
        assert C.k50(miss)["a"] == UNK and C.k50(miss)["reason"] == NOMAT
        for k43, want, total in ((OK, OK, OK), (C.WAIT, C.WAIT, C.WAIT), (NG, NG, NG)):    # 水平の線が無い時(shape!=sg)
            q = q_of(sg, shape=-sg, up=A(OK, ""), k15=OK, ma=True, bb="", k36=NG, k53=OK, candle=A(OK, ""), k43=k43)
            assert q[C.QS[1]]["a"] == want and C.k50(q)["a"] == total, (k43, q[C.QS[1]], C.k50(q))
        both = q_of(sg, shape=-sg, up=A(OK, ""), k15=OK, ma=True, bb="", k36=NG, k53=NG, candle=A(OK, ""), k43=C.WAIT)
        assert C.k50(both)["a"] == NG and "まだの問も2" in C.k50(both)["why"]
        flat = q_of(sg, shape=sg, up=A(OK, ""), k15=OK, ma=True, bb="", k36=NG, k53=OK, candle=A(OK, ""), k43=C.WAIT)
        assert flat[C.QS[1]]["a"] == OK and C.k50(flat)["a"] == OK


# ---------------- 絵と表の緑の線 ----------------
def test_scene_line_matches_stop_table_in_all_scenes():
    """checks_131.csv の line_now(scene_line の線の今の値)と v7_stops の line_px が 0.1pip 以内。表を作った後に回す。"""
    a = pd.read_csv(C.HERE / "tables/checks_131.csv", comment="#").set_index("id")
    b = pd.read_csv(C.P / "v7_stops/tables/stops_131.csv", comment="#").set_index("id")
    j = a[["line_now"]].join(b["line_px"]).dropna()
    bad = j[(j.line_now - j.line_px).abs() > .001 + 1e-9]
    assert len(a) == 131 and len(j) > 0 and bad.empty, bad


# ---------------- K44 の作り方の決まり ----------------
def _clean(x):
    return x.rolling(5).max()


def _dirty(x):
    return x.rolling(20).mean()


def _calls_dirty(x):
    return _dirty(x) if x is not None else _clean(x)


def test_k44_rule_o_and_x():
    here = Path(__file__).resolve().parent
    assert C.indicator_hits(C.reach([_clean], here)) == []
    hits = C.indicator_hits(C.reach([_calls_dirty], here))
    assert [h[2] for h in hits] == ["_dirty"]


def test_k44_rule_on_the_real_path():
    a, rows = C.k44_rule()
    assert a["a"] == OK, a
    assert all(r["line"] for r in rows)


# ---------------- 1行にまとめる ----------------
def fact(sg):
    x = trending(sg)
    return dict(sg=sg, tf="M5", close=140.0 + sg, extreme=140.0, atr4=.5, h4_lines=[140.0], d_lines=[], view=dict(D=sg, H4=sg), shape=dict(M5=sg),
                k01=C.k01(T, sg, daily(sg)), k45=C.k45(x, sg), ma=C.M.ma_side(x, sg))


def test_assemble_both_sides_and_no_missing_reason():
    other = dict(K08=OK, K15=OK, K31=NG, K33=OK, K33_why="", pattern_break=NG, K36=OK, K40=OK, K42=OK, K42_why="", K53=OK, K53_why="", K17=OK, K17_why="", K31_why="", K43=OK, K43_why="")
    for sg in SIDES:
        full, empty = C.assemble(fact(sg), other), C.assemble(fact(sg), {})
        assert full["K47"] == full["K48"] == full["K49"] == full["K50"] == OK, full
        assert empty["K47"] == OK and empty["K50"] == UNK and empty["K47_損切りの位置_reason"] == NOMAT
        assert C.no_reason(pd.DataFrame([full, empty])) == 0
        stop = C.assemble(fact(sg), dict(other, K53=NG, K54=OK))          # 問6 は K53。K54 は読まない
        assert stop[f"K50_{C.QS[5]}"] == NG and full[f"K50_{C.QS[5]}"] == OK
def test_broken_shape_wording():
    w = "崩れた(谷 140.000 を終値で割った。2022-01-01T00:00)"
    for sg in (1, -1):
        a = C.item_dow(sg, 0, "M5", w); assert a["a"] == UNK and "崩れた" in a["why"] and "レンジ" not in a["why"]
        assert "レンジ" in C.item_dow(sg, 0, "M5", "レンジ")["why"]
        txt = C.against_feet(sg, dict(D=sg, H4=-sg, M5=sg), dict(D=0, H4=-sg, M5=0), "M5", NG, None, dict(D=w))
        assert "日足の形は崩れた" in txt and "レンジ" not in txt, txt
        it = {"上の足の向き": A(UNK, "", NEITHER), "支え・抵抗": A(OK, ""), "ローソク足": A(OK, "")}
        q = C.questions(sg, it, A(OK, ""), 0, OK, True, "", NG, OK, "w", "M5", dict(D=w, M5=w))
        assert "崩れた" in q[C.QS[0]]["why"] and "レンジ" not in q[C.QS[0]]["why"] and "レンジか崩れた" in q[C.QS[2]]["why"]
        other = {"K08": OK}
        row = C.assemble(dict(fact(sg), shape=dict(M5=0), shape_word=dict(M5=w)), other)
        for c in ("K47_ダウの形_why", "K49_ダウ_why", "K50_1 ダウの流れは明確_why"):
            assert "崩れた" in row[c] and "レンジ" not in row[c], (c, row[c])


