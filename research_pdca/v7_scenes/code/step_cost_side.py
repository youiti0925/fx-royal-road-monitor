"""実験。観測専用 / READY通知不可 / 売買未使用。手順 COST(追記 30):王道を 1 回数えた後に、費用を足した成績を主の次の行に並べる。主と判定は変えない。
  python3 -B step_cost_side.py --試し                       作り物だけ。手で出した答え
  python3 -B step_cost_side.py --試し --壊す                手の答えを 1 つわざと変えて、落ちる事を見る
  python3 -B step_cost_side.py --許し 王道を1回数えた後      本物(ROYAL1_RESULT.json の指紋と study_gate が通らなければ止まる)
読む物:1 回ずつの結果の表(ROYAL1_TRADES.csv.gz と、指紋があれば _xB・_xC・_xD)、1 分足(2024-02-01 より前だけ)、tables/step_cost_rates.csv。
数える回:組が主で、終わった回(理由が まだ でない)。年は入る時刻で 2022年 = 2023-01-31 まで、2023年 = 2023-02-01 から。

決め(0.5・1.0・2.0・0.3 pip と買いの受け取り 0 は追記 30 の AI の仮。下の 1〜8 の読みも AI の仮):
 1 ずれ = 1 回(往復)の pips から 0.5・1.0・2.0 を引く。窓で飛んだ損切りも、出た値段から同じだけ引く。
 2 ニューヨーク 17 時は America/New_York の時計(夏は 21 時、冬は 22 時 世界時)。月〜金の 17 時だけを数える。
 3 またいだ = 入る時刻 < 17 時 <= 出た時刻(時刻は 1 分足の始まり。17:00 の分に出た回は持っていた、17:00 の分に入った回は持っていない)。
 4 水曜の 17 時は 3 回分。土曜・日曜の 17 時は数えない(週末の分は水曜の 3 回に入っている)。金曜の 17 時は 1 回分。
 5 データの無い平日(年末年始など)の 17 時も 1 回分(少なく見積もらない方)。終値はその前で一番新しい足。
 6 終値 = その 17 時より前に始まった最後の 1 分足の Bid の終値。
 7 政策金利 = 17 時のニューヨークの日付より前の日に決まった一番新しい値(決まった日の 17 時は古い値)。
 8 金利 = 回分 ×(終値 ×(米 − 日)÷ 100 ÷ 365 を pips にした物 + 0.3 pip)。売りだけ払う。買いは 0(受け取りも払いも無い)。
元手の倍と減り:step_go_money.run(1%、持つ量は元手の 25 倍まで、同じ分の出はまとめて足す)。R = 費用を引いた pips ÷ 損切り幅。"""
import argparse
import importlib.util
import sys
import tempfile
import types
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
sys.path.insert(0, str(FOLDER / "code")); sys.path.insert(0, str(ROOT / "scripts"))


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, FOLDER / "code" / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BN = _load("cost_bn", "step_bn_common.py")
FT = _load("cost_ft", "step_ft_judge.py")         # 指紋の読み方と許しの言葉(判定の道具と同じ物)
GO = _load("cost_go", "step_go_money.py")         # 元手の倍(1%・25 倍の上限)
NY = ZoneInfo("America/New_York")
START, MID, END = FT.START, FT.MID, FT.END
SLIPS = (0.5, 1.0, 2.0)
SHORT_PIPS = 0.3
BET = 0.01
ROWS = (("費用なし", 0.0, False), ("ずれ0.5", 0.5, False), ("ずれ1.0", 1.0, False), ("ずれ2.0", 2.0, False), ("金利だけ", 0.0, True), ("ずれ1.0+金利", 1.0, True))
BOTH = "ずれ1.0+金利"
NEED = ("id", "向き", "入る時刻", "出た時刻", "理由", "入る値段", "出た値段", "損切り", "組")
MODES = ("xA", "xB", "xC", "xD")


def stop(msg):
    sys.exit("止まる: " + msg)


def rate_table(path=None):
    R = pd.read_csv(path or TAB / "step_cost_rates.csv", comment="#", dtype=str)
    return {k: (pd.to_datetime(g["決めた日"]).values.astype("datetime64[D]"), g["政策金利"].astype(float).values) for k, g in R.sort_values("決めた日").groupby("国")}


def rate_on(rates, country, day):
    d, v = rates[country]; i = int(np.searchsorted(d, np.datetime64(day, "D"), "left")) - 1      # 決まった日の次の日から
    if i < 0: stop(f"{country} の金利が {day} に無い")
    return float(v[i])


def boundaries(first=START, last=END):
    """月〜金のニューヨーク 17 時。-> (世界時の時刻, ニューヨークの日付, 回分)"""
    utc, days, units = [], [], []
    for day in pd.date_range(first, last, freq="D"):
        if day.weekday() >= 5: continue
        t = datetime(day.year, day.month, day.day, 17, tzinfo=NY).astimezone(timezone.utc).replace(tzinfo=None)
        utc.append(np.datetime64(t, "ns")); days.append(str(day.date())); units.append(3 if day.weekday() == 2 else 1)
    return np.array(utc), days, np.array(units)


def interest(q, bar_t, bar_close, rates):
    """q の 1 回ごとの金利(pips、払う分が正)と回分。bar_t = 1 分足の始まり(世界時、順)。"""
    B, days, units = boundaries()
    a, b = np.searchsorted(B, q["in"].values.astype("datetime64[ns]"), "right"), np.searchsorted(B, q["out"].values.astype("datetime64[ns]"), "right")
    cost = np.zeros(len(B)); last = np.searchsorted(bar_t, B, "left") - 1
    used = np.zeros(len(B), bool)
    for x, y in zip(a, b): used[x:y] = True
    for k in np.flatnonzero(used):
        if last[k] < 0: stop(f"{days[k]} の 17 時より前の足が無い")
        diff = rate_on(rates, "米", days[k]) - rate_on(rates, "日", days[k])
        cost[k] = units[k] * (float(bar_close[last[k]]) * diff / 100 / 365 * 100 + SHORT_PIPS)
    n = np.array([int(units[x:y].sum()) for x, y in zip(a, b)])
    pay = np.array([cost[x:y].sum() for x, y in zip(a, b)])
    sell = (q["向き"] == "売り").values
    return np.where(sell, pay, 0.0), np.where(sell, n, 0)      # 回分も払う回(売り)だけ


def trades(T):
    """結果の表 -> (数える回, まだ の数)"""
    miss = [c for c in NEED if c not in T.columns]
    if miss: stop(f"列が無い {miss}")
    if T.id.duplicated().any(): stop("id が重なる")
    T = T[T["組"] == "主"]; done = T[T["理由"] != "まだ"].reset_index(drop=True)
    if not set(done["向き"]) <= {"買い", "売り"}: stop("向きが 買い・売り でない")
    t_in, t_out = pd.to_datetime(done["入る時刻"]), pd.to_datetime(done["出た時刻"])
    E, X, S = (pd.to_numeric(done[c]).astype(float) for c in ("入る値段", "出た値段", "損切り"))
    if t_in.isna().any() or t_out.isna().any() or X.isna().any(): stop("終わった回の時刻か値段が空")
    if ((t_in < START) | (t_in >= END) | (t_out >= END) | (t_out < t_in)).any(): stop("時刻が期間の外か、順が逆")
    sg = np.where(done["向き"] == "買い", 1, -1)
    if (sg * (E - S) <= 0).any(): stop("損切りが反対側に無い")
    q = pd.DataFrame({"id": done.id, "向き": done["向き"], "in": t_in, "out": t_out, "pips": (100 * sg * (X - E)).round(4), "入る値段": E, "損切り": S})
    if "利確" in done.columns: q["利確"] = pd.to_numeric(done["利確"]).astype(float)       # 先に決めた幅の損益分岐(K65)に使う
    return q, len(T) - len(done)


def table(q, bar_t, bar_close, rates):
    """-> 6 通り × (全期間・2022年・2023年) の表"""
    pay, n = interest(q, bar_t, bar_close, rates); width = 100 * (q["入る値段"] - q["損切り"]).abs()
    out = []
    for name, slip, fee in ROWS:
        pips = q.pips - slip - (pay if fee else 0.0)
        z = q.assign(pips=pips, R=pips / width)
        for period, m in (("全期間", np.ones(len(z), bool)), ("2022年", (z["in"] < MID).values), ("2023年", (z["in"] >= MID).values)):
            p = z[m].reset_index(drop=True); k = len(p)
            win, lose = int((p.pips > 1e-9).sum()), int((p.pips < -1e-9).sum())
            eq, dd = GO.run(p, BET)[:2] if k else (1.0, 0.0)
            out.append({"出し方": name, "期間": period, "回数": k, "勝ち": win, "負け": lose, "勝率": win / k if k else None, **BN.breakeven(p), "pips": round(float(p.pips.sum()), 2),  # K65
                        "1回の平均R": float(p.R.mean()) if k else None, "元手の倍(1%)": float(eq), "一番大きい減り": float(dd),
                        "金利の回分": int(n[m].sum()) if fee else 0, "金利pips": round(float(pay[m].sum()), 2) if fee else 0.0})
    return pd.DataFrame(out)


def text(res, open_n, mode):
    def line(name, period):
        r = res[(res["出し方"] == name) & (res["期間"] == period)].iloc[0]
        if not r["回数"]: return f"{name} {period}: 回が無い"
        pct = lambda v: "出せない" if v is None or pd.isna(v) else f"{100 * v:.1f}%"
        return (f"{name} {period}: {r['回数']} 回 {r['勝ち']} 勝 {r['負け']} 敗 勝率 {100 * r['勝率']:.1f}%(損益分岐 {pct(r['損益分岐の勝率'])}・先に決めた幅では {pct(r['先に決めた幅の損益分岐'])}) {r['pips']:+.1f} pips 1 回の平均 {r['1回の平均R']:+.3f}R "
                f"元手 {r['元手の倍(1%)']:.3f} 倍 一番大きい減り {100 * r['一番大きい減り']:.1f}%")
    L = [f"降り方 {mode}。まだ終わらない回 {open_n}(入れていない)。", "主:" + line("費用なし", "全期間"), "費用を足した成績:" + line(BOTH, "全期間")]
    for period in ("全期間", "2022年", "2023年"):
        L += [""] + [line(name, period) for name, _s, _f in ROWS]
    return "\n".join(L) + "\n"


def bars():
    import os
    os.chdir(ROOT)
    m = _load("cost_eng", "royal_engine_by_designer.py").load()[0]; m = m[m.t < END]
    return m.t.values.astype("datetime64[ns]"), m.BidClose.values.astype(float)


def main(password, tab=None, get_bars=bars):  # K70
    tab = tab or TAB
    if password != FT.PASSWORD: stop("本物は、王道を 1 回数えた後だけ。--許し の言葉が要る")
    result = tab / "ROYAL1_RESULT.json"
    if not result.exists(): stop("王道をまだ 1 回数えていない")
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    out, txt = tab / "ROYAL1_COST_SIDE.csv", tab / "ROYAL1_COST_SIDE.txt"
    if out.exists() or txt.exists(): stop(f"もうある {out.name}")
    want = FT.fingerprints(result)
    inputs = []
    for mode in MODES:
        p = tab / ("ROYAL1_TRADES.csv.gz" if mode == "xA" else f"ROYAL1_TRADES_{mode}.csv.gz")
        if not p.exists():
            if mode == "xA" or p.name in want: stop(f"無い {p.name}")
            continue
        if p.name not in want: stop(f"指紋の無い表(数えた時に書いた物でない) {p.name}")
        T = FT.read_table(p, want[p.name])
        if getattr(study_gate, "SYNTHETIC_ONLY", False) and not T.id.str.startswith("SYN").all(): stop("試験用の門では、作り物の場面しか通せない")
        inputs.append((mode, trades(T)))
    bar_t, close = get_bars(); rates = rate_table()
    tables, texts = [], []
    for mode, (q, open_n) in inputs:
        res = table(q, bar_t, close, rates); tables.append(res.assign(降り方=mode)); texts.append(text(res, open_n, mode))
    pd.concat(tables, ignore_index=True).to_csv(out, index=False, encoding="utf-8")
    txt.write_text("\n".join(texts), encoding="utf-8"); print("\n".join(texts))


# ---------- 試し(作り物だけ) ----------
def fake_bars():
    """平日の足。終値は日ごとに決めた値:150 + 月の番号/100(手で追える)。2022-12-26 は足が無い。"""
    t = pd.date_range("2022-02-11", "2024-01-31 23:59", freq="min")
    t = t[(t.dayofweek < 5) & (t.strftime("%Y-%m-%d") != "2022-12-26")]
    return t.values.astype("datetime64[ns]"), np.round(150 + t.month.values / 100, 3)


def one(i, way, t_in, t_out, move, stop_w=0.10, entry=150.0, reason=None, group="主"):
    """move = 取れた値幅(円、+ が勝ち)。"""
    s = 1 if way == "買い" else -1
    return dict(id=f"SYN{i}", 向き=way, 入る時刻=t_in, 出た時刻=t_out, 理由=reason or ("利確" if move > 0 else "損切り"), 入る値段=f"{entry:.3f}",
                出た値段="" if reason == "まだ" else f"{entry + s * move:.3f}", 損切り=f"{entry - s * stop_w:.3f}", 組=group)


def pay(close, us, units):
    """手の式:回分 ×(終値 ×(米 + 0.1)÷ 36500 円 を pips に + 0.3)"""
    return units * (close * (us + 0.1) / 36500 * 100 + 0.3)


# (名前, 入る, 出た, 回分の手の答え, 売りが払う pips の手の答え)
HAND = (
    ("またがない", "2022-03-15T10:00", "2022-03-15T15:00", 0, 0.0),
    ("冬時間の金曜 22:00 世界時 を 1 回。月曜の夏時間 21:00 の前に出る", "2022-03-11T21:30", "2022-03-14T20:59", 1, pay(150.03, .25, 1)),
    ("夏時間になった月曜は 21:00 世界時で数える", "2022-03-11T21:30", "2022-03-14T21:00", 2, pay(150.03, .25, 1) + pay(150.03, .25, 1)),
    ("17:00 の分に入った回は持っていない", "2022-06-07T21:00", "2022-06-07T22:00", 0, 0.0),
    ("水曜は 3 回分。決まった日の 17 時は古い金利 1.00", "2022-06-15T20:00", "2022-06-15T22:00", 3, pay(150.06, 1.00, 3)),
    ("次の日の 17 時は新しい金利 1.75", "2022-06-16T20:00", "2022-06-16T22:00", 1, pay(150.06, 1.75, 1)),
    ("金曜から月曜。土日は数えない", "2022-07-01T15:00", "2022-07-04T10:00", 1, pay(150.07, 1.75, 1)),
    ("足の無い月曜 12/26 も 1 回分(終値は金曜の物)", "2022-12-23T10:00", "2022-12-27T10:00", 2, pay(150.12, 4.50, 1) + pay(150.12, 4.50, 1)),
    ("冬時間は 22:00 世界時。その分に出た回も数える", "2023-01-10T21:30", "2023-01-10T22:00", 1, pay(150.01, 4.50, 1)),
    ("冬時間の 21:59 に出た回は数えない", "2023-01-10T21:30", "2023-01-10T21:59", 0, 0.0),
    ("秋に冬時間へ戻る週:金曜 21:00・月曜 22:00", "2022-11-04T20:00", "2022-11-07T21:59", 1, pay(150.11, 4.00, 1)),
    ("月曜から次の月曜まで = 7 回分", "2023-08-07T00:00", "2023-08-14T00:00", 7, pay(150.08, 5.50, 7)),
)


def test(broken=False):
    checks = []
    bar_t, close = fake_bars(); rates = rate_table()
    rows = [one(i, "売り", a, b, 0.20) for i, (_n, a, b, _u, _p) in enumerate(HAND)]
    q, _ = trades(pd.DataFrame(rows)); got_pay, got_n = interest(q, bar_t, close, rates)
    for i, (name, _a, _b, units, want) in enumerate(HAND):
        if broken and i == 4: want += 0.01                       # わざと 1 つ変える
        checks.append((name, int(got_n[i]) == units and abs(got_pay[i] - want) < 1e-9))
    # 6 通りの手の答え:①買い +20 pips(水曜をまたぐが金利 0)②売り −窓の損切り −20 pips(同じ分に出る)③売り +20(水曜 3 回分)④まだ ⑤重ね(数えない)
    w = ("2022-06-15T20:00", "2022-06-15T22:00")
    T = pd.DataFrame([one(1, "買い", *w, 0.20), one(2, "売り", "2023-08-01T01:00", "2023-08-01T02:00", -0.20), one(3, "売り", *w, 0.20),
                      one(4, "買い", "2022-06-15T20:00", "", 0.1, reason="まだ"), one(5, "買い", *w, 0.20, group="重ね")])
    q, open_n = trades(T); res = table(q, bar_t, close, rates).set_index(["出し方", "期間"]); c = pay(150.06, 1.00, 3)
    checks.append(("まだ 1・重ねは数えない・3 回", open_n == 1 and res.at[("費用なし", "全期間"), "回数"] == 3))
    want = {"費用なし": 20.0, "ずれ0.5": 18.5, "ずれ1.0": 17.0, "ずれ2.0": 14.0, "金利だけ": 20.0 - c, "ずれ1.0+金利": 17.0 - c}
    checks.append(("6 通りの pips(窓の損切り −20 も同じだけ引く)", all(abs(res.at[(k, "全期間"), "pips"] - round(v, 2)) < 1e-9 for k, v in want.items())))
    r = res.loc[("ずれ1.0+金利", "全期間")]
    checks.append(("勝ち 2・負け 1・平均R", (r["勝ち"], r["負け"]) == (2, 1) and abs(r["1回の平均R"] - (1.9 - 2.1 + (19 - c) / 10) / 3) < 1e-9 and r["金利の回分"] == 3))
    # 元手:①③は同じ分に出て +1.9% と +(19−c)/10 % をまとめて足す。②は後の年で −2.1%
    a = 1 + .01 * 1.9 + .01 * (19 - c) / 10
    checks.append(("元手の倍と減り(同じ分はまとめる)", abs(r["元手の倍(1%)"] - a * (1 - .021)) < 1e-9 and abs(r["一番大きい減り"] - .021) < 1e-9))
    y1, y2 = res.loc[("費用なし", "2022年")], res.loc[("費用なし", "2023年")]
    checks.append(("年ごと:2022年 2 回 +40、2023年 1 回 −20", (y1["回数"], y1["pips"], y2["回数"], y2["pips"]) == (2, 40.0, 1, -20.0)))
    same = table(trades(pd.DataFrame([one(1, "買い", *w, 0.20), one(2, "買い", *w, -0.10)]))[0], bar_t, close, rates).set_index(["出し方", "期間"]).loc[("費用なし", "全期間")]
    checks.append(("同じ分の +2R と −1R は 1.01 倍・減り 0", abs(same["元手の倍(1%)"] - 1.01) < 1e-12 and same["一番大きい減り"] == 0))
    # 鏡:値段を 300 から引き、買いと売りを入れ替える
    rows = [one(i, "売り" if i % 2 else "買い", a_, b_, .20 if i % 3 else -.10) for i, (_n, a_, b_, _u, _p) in enumerate(HAND)]
    M = pd.DataFrame(rows); flip = M.assign(向き=M["向き"].map({"買い": "売り", "売り": "買い"}), **{k: M[k].map(lambda v: f"{300 - float(v):.3f}") for k in ("入る値段", "出た値段", "損切り")})
    x, y = (table(trades(t)[0], bar_t, 300 - close if i else close, rates) for i, t in enumerate((M, flip)))
    plain = ~x["出し方"].isin(["金利だけ", BOTH]); cols = ["回数", "勝ち", "負け", "pips", "1回の平均R", "元手の倍(1%)", "一番大きい減り"]
    checks.append(("鏡:費用なしとずれは対になる", np.allclose(x[plain][cols].astype(float), y[plain][cols].astype(float))))
    px, py = (interest(trades(t)[0], bar_t, c_, rates)[0] for t, c_ in ((M, close), (flip, 300 - close)))
    checks.append(("鏡:金利は売りだけ。払った回が鏡で 0 になり、対にならない", bool((px * py == 0).all() and px.sum() > 0 and py.sum() > 0 and not np.allclose(px, py)
                   and not np.allclose(x[~plain]["pips"], y[~plain]["pips"]))))
    if not broken: checks += test_gate(bar_t, close)
    for name, ok in checks: print("合" if ok else "違", name)
    bad = sum(not ok for _n, ok in checks); print("違い", bad); return bad


def test_gate(bar_t, close):
    """入口:許し・指紋・門。作り物の置き場と偽の門だけ。"""
    import contextlib
    import io
    import json
    keep = sys.modules.get("study_gate"); g = types.ModuleType("study_gate"); g.require = lambda *_: None; g.SYNTHETIC_ONLY = True
    checks = []
    def stops(word, job):
        try: job()
        except SystemExit as e: return str(e).startswith("止まる") and word in str(e)
        return False
    try:
        sys.modules["study_gate"] = g
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); p = d / "ROYAL1_TRADES.csv.gz"; r = d / "ROYAL1_RESULT.json"
            def never(): raise AssertionError("足を読んだ")
            run = lambda pw=FT.PASSWORD, b=never: main(pw, d, b)
            pd.DataFrame([one(1, "買い", "2022-06-15T20:00", "2022-06-15T22:00", 0.20)]).to_csv(p, index=False, compression="gzip")
            checks.append(("許しの言葉が違うと止まる", stops("許し", lambda: run("x"))))
            checks.append(("結果が無いと止まる", stops("数えていない", run)))
            r.write_text("{}", encoding="utf-8"); checks.append(("指紋の欄が無いと止まる", stops("指紋", run)))
            mark = lambda: r.write_text(json.dumps({"指紋": {"step_ck_items3.csv.gz": "0", p.name: FT.sha_bytes(p.read_bytes())}}), encoding="utf-8")
            mark(); old = p.read_bytes()
            pd.DataFrame([one(1, "買い", "2022-06-15T20:00", "2022-06-15T22:00", 0.30)]).to_csv(p, index=False, compression="gzip")
            checks.append(("表が書き換わると止まる", stops("指紋が違う", run)))
            p.write_bytes(old); (d / "ROYAL1_TRADES_xB.csv.gz").write_bytes(old)
            checks.append(("指紋の無い形の表があると止まる", stops("指紋の無い表", run))); (d / "ROYAL1_TRADES_xB.csv.gz").unlink()
            pd.DataFrame([one(1, "買い", "2022-06-15T20:00", "2022-06-15T22:00", 0.20) | {"id": "R0001"}]).to_csv(p, index=False, compression="gzip"); mark()
            checks.append(("試験用の門に本物の id は止まる", stops("作り物の場面しか", run)))
            p.write_bytes(old); mark()
            with contextlib.redirect_stdout(io.StringIO()): run(b=lambda: (bar_t, close))
            lines = (d / "ROYAL1_COST_SIDE.txt").read_text(encoding="utf-8").splitlines()
            checks.append(("端から端まで:主の次の行が費用を足した成績・18 行の表", lines[1].startswith("主:") and lines[2].startswith("費用を足した成績:") and len(pd.read_csv(d / "ROYAL1_COST_SIDE.csv")) == 18))
            checks.append(("もう 1 回は止まる", stops("もうある", run)))
            g.require = lambda *_: sys.exit("止まる: 門"); (d / "ROYAL1_COST_SIDE.csv").unlink(); (d / "ROYAL1_COST_SIDE.txt").unlink()
            checks.append(("study_gate が通らないと止まる", stops("門", run)))
    finally:
        if keep is None: sys.modules.pop("study_gate", None)
        else: sys.modules["study_gate"] = keep
    return checks


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--許し", dest="p"); ap.add_argument("--試し", dest="t", action="store_true"); ap.add_argument("--壊す", dest="b", action="store_true")
    a = ap.parse_args()
    if a.t:
        bad = test(a.b); sys.exit(0 if (bad == 1 if a.b else bad == 0) else 1)
    elif a.p: main(a.p)
    else: stop("--試し か --許し")
