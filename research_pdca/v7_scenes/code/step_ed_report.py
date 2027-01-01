"""実験。観測専用 / READY通知不可 / 売買未使用。手順ED(2): 数える側(PREREG_ROYAL1.md の「出す数字」と追記15)。
ここには本物の値動きを読む所も、本物の表を読む入口も無い。入口(3つの門を通す所)は設計者が書く。
渡す物:
  results … 1回1行。列 id・向き・入る時刻・出た時刻・理由・入る値段・出た値段・損切り・利確(時刻は世界時。理由「まだ」は出た時刻・値段が空)
  items   … id + 項目の列(名前が K数字 で始まる列)。値は ○・×・まだ・分からない・対象外
  marks   … id・形(e2=線/c_cf=三角)・根拠の数 + 印の列 MARKS(○=付いた/空=付いていない)。あれば 始値との差_pips
  bars    … step_ed_engine.Bars(でたらめとの比べに使う)
report(...) -> {"線": {...}, "三角": {...}, "混ぜた": {...}}(この順。混ぜた数は3番目)
読み(文に1つに決まらない所):
 - 勝率の分母は終わった回(勝ち+負け+0ちょうど)。
 - 元手の「その時までに終わった回」は、出た時刻が入る時刻より前の回(同じ分は含めない)。
 - 1日・1週の回数の分母は期間の月〜金の日数(514日)と、その5分の1。目標の数は呼ぶ側の文のまま出す。
 - 「2倍までの差」は 2 - 元手の倍。年ごとの元手は、その年に入った回だけで 1 から始める。
 - でたらめの一組は、主の終わった回の1回ごとに1つ。でたらめで期間の終わりまで終わらない分は、その組の平均から抜く。
 - 日を単位の選び直しの両側の確率は、差が0以下の割合と0以上の割合の小さい方の2倍(どちらも1を足して数える)。"""
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_ROOT / "scripts"))
import study_gate  # noqa: E402
study_gate.require(Path(__file__).resolve().parents[1])        # 一番最初に門。通らなければここで止まる

import importlib.util  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

_sp = importlib.util.spec_from_file_location("edr_engine", Path(__file__).resolve().parent / "step_ed_engine.py"); E = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(E)

RES = ["id", "向き", "入る時刻", "出た時刻", "理由", "入る値段", "出た値段", "損切り", "利確"]
MARKS = ["利確が窓で飛んだ", "入った瞬間に損切りの外", "確かめに使った12行", "先に結果の時期が写った", "差が3pips以上", "足の穴"]
VALUES = ("○", "×", "まだ", "分からない", "対象外")
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
YEARS = (("2022年", START, MID), ("2023年", MID, END))
GROUPS = (("線", "e2"), ("三角", "c_cf"), ("混ぜた", None))
DRAWS, BOOT, SEED_RAND, SEED_BOOT = 200, 10000, 20270101, 20270102
MIN_N = 30      # 30回以上
TRADING_DAYS = int(np.busday_count("2022-02-11", "2024-02-01"))


def stop_if(bad, message):
    if bad: raise ValueError("数えない: " + message)


def prepare(results, items, marks):
    """欠け・重なり・順の間違いで止まる。-> (1回1行にまとめた表, 項目の列名)"""
    for name, table, cols in (("結果", results, RES), ("項目", items, ["id"]), ("印", marks, ["id", "形", "根拠の数"] + MARKS)):
        miss = [c for c in cols if c not in table.columns]; stop_if(miss, f"{name}の表に列が無い {miss}")
        stop_if(table["id"].duplicated().any(), f"{name}の表に同じ id が2回ある")
        stop_if(table.isna().any().any(), f"{name}の表に欠けがある")
    cols = [c for c in items.columns if re.match(r"K\d\d", c)]; stop_if(not cols, "項目の列が無い")
    ids = set(results.id); stop_if(ids != set(items.id) or ids != set(marks.id), "3つの表の id がそろっていない"); stop_if(not ids, "行が無い")
    if getattr(study_gate, "SYNTHETIC_ONLY", False):       # 門を置き換えた試験では、作り物の id しか受け付けない
        stop_if(not all(str(i).startswith("SYN") for i in ids), "試験用の門では作り物の表しか数えない")
    X = results[RES].merge(marks[["id", "形", "根拠の数"] + MARKS + [c for c in ("始値との差_pips",) if c in marks.columns]], on="id").merge(items[["id"] + cols], on="id")
    open_ = X["理由"] == "まだ"
    for c in ("id", "向き", "入る時刻", "理由", "入る値段", "損切り", "利確", "形", "根拠の数"):
        stop_if((X[c].astype(str).str.strip() == "").any(), f"{c} に空がある")
    for c in ("出た時刻", "出た値段"):
        empty = X[c].astype(str).str.strip() == ""
        stop_if((empty & ~open_).any(), f"終わった回の {c} が空"); stop_if((~empty & open_).any(), f"「まだ」の回に {c} がある")
    stop_if(not set(X["向き"]) <= {"買い", "売り"}, "向きが 買い・売り でない"); stop_if(not set(X["形"]) <= {"e2", "c_cf"}, "形が e2・c_cf でない")
    for c in cols: stop_if(not set(X[c]) <= set(VALUES), f"{c} の値が決まりに無い {set(X[c]) - set(VALUES)}")
    for c in ("入る値段", "損切り", "利確"): X[c] = pd.to_numeric(X[c], errors="raise")
    X["t_in"] = pd.to_datetime(X["入る時刻"]); X["t_out"] = pd.to_datetime(X["出た時刻"].where(~open_, None))
    stop_if(((X.t_in < START) | (X.t_in >= END)).any(), "入る時刻が期間の外")
    stop_if((X.t_out < X.t_in).any(), "出た時刻が入る時刻より前"); stop_if((X.t_out >= END).any(), "出た時刻が期間の終わりの後")
    X["sg"] = np.where(X["向き"] == "買い", 1, -1)
    risk = X.sg * (X["入る値段"] - X["損切り"]); stop_if((risk <= 0).any(), "損切りが反対側に無い"); stop_if((X.sg * (X["利確"] - X["入る値段"]) <= 0).any(), "利確が反対側に無い")
    X["done"] = ~open_
    out = pd.to_numeric(X["出た値段"].where(~open_, None), errors="raise").astype(float)
    X["pips"] = (100 * X.sg * (out - X["入る値段"])).round(4); X["R"] = X["pips"] / (100 * risk)
    return X, cols


def basic(q):
    """回数・勝ち負け・勝率・pips・平均R(終わった回で)。"""
    z = q[q.done]; n = len(z); w = int((z.pips > 0).sum()); l = int((z.pips < 0).sum())
    return dict(回数=len(q), 終わった=n, まだ=int((~q.done).sum()), 勝ち=w, 負け=l, ゼロ=n - w - l,
                勝率=w / n if n else None, pips=round(float(z.pips.sum()), 1), 平均R=float(z.R.mean()) if n else None)


def money(q, f):
    """元手1から。1回の損 = 入る時の元手の f。-> (元手の倍, 一番大きい落ち込み(割合))"""
    z = q[q.done]; events = []
    for k, r in enumerate(z.itertuples()):
        events.append((r.t_out, k, r.R)); events.append((r.t_in, k, None))
    # 同じ時刻では「入る」を先に(その分に終わる回はまだ元手に入れない)。入った分に終わる回も、入ってから終わる。
    events.sort(key=lambda e: (e[0], 0 if e[2] is None else 1, e[1]))
    eq = peak = 1.0; worst = 0.0; bet = {}; i = 0
    while i < len(events):
        t = events[i][0]
        while i < len(events) and events[i][0] == t and events[i][2] is None: bet[events[i][1]] = f * eq; i += 1
        moved = False
        while i < len(events) and events[i][0] == t and events[i][2] is not None: eq += bet[events[i][1]] * events[i][2]; i += 1; moved = True
        if moved: peak = max(peak, eq); worst = max(worst, 1 - eq / peak)
    return eq, worst


def main_numbers(q):
    o = basic(q); z = q[q.done]
    for f, name in ((.01, "1%"), (.02, "2%")):
        m, dd = money(q, f); o[f"元手の倍({name})"] = m; o[f"一番大きい落ち込み({name})"] = dd; o[f"2倍までの差({name})"] = 2 - m
    o["円(1万通貨)"] = round(o["pips"] * 100)
    o["70%までの差"] = None if o["勝率"] is None else .70 - o["勝率"]
    o["平均の得pips"] = float(z.pips[z.pips > 0].mean()) if (z.pips > 0).any() else None
    o["平均の損pips"] = float(z.pips[z.pips < 0].mean()) if (z.pips < 0).any() else None
    o["上位5回を抜いたpips"] = round(float(z.pips.sort_values(ascending=False).iloc[5:].sum()), 1)
    o["1日の回数"] = len(q) / TRADING_DAYS; o["1週の回数"] = len(q) / (TRADING_DAYS / 5)
    return o


def years(q):
    return {name: main_numbers(q[(q.t_in >= a) & (q.t_in < b)]) for name, a, b in YEARS}


def random_compare(q, bars, draws=DRAWS, seed=SEED_RAND):
    """同じ世界時の日・同じ向き・同じ損切り幅と利確幅で、その日の1分足から無作為に。-> 主の平均Rが上から何%か。"""
    z = q[q.done]
    if not len(z): return None
    rng = np.random.RandomState(seed); day = bars.t.astype("datetime64[D]"); got = np.full((draws, len(z)), np.nan)
    for j, r in enumerate(z.itertuples()):
        d = np.datetime64(r.t_in, "D"); a, b = int(np.searchsorted(day, d, "left")), int(np.searchsorted(day, d, "right"))
        stop_if(a == b, f"でたらめを取る日の足が無い {d}")
        picks = rng.randint(a, b, size=draws); side = int(r.sg)
        E0 = float(z["入る値段"].iat[j]); dr = side * (E0 - float(z["損切り"].iat[j])); dg = side * (float(z["利確"].iat[j]) - E0); memo = {}
        for k, i0 in enumerate(picks):
            if i0 not in memo:
                px = float(bars.entry_px(side, "o")[i0]); _i, out, why = E.exit_xA(bars, side, int(i0), px - side * dr, px + side * dg)
                memo[i0] = np.nan if why == E.OPEN else side * (out - px) / dr
            got[k, j] = memo[i0]
    means = np.nanmean(got, axis=1); means = means[~np.isnan(means)]; main = float(z.R.mean())
    return dict(主の平均R=main, でたらめの平均R=float(means.mean()), 組の数=len(means), 上から何パーセント=100 * float((means >= main - 1e-9).mean()))


def holm(p):
    """-> 割り増した確率(渡した順のまま)。"""
    m = len(p); order = np.argsort(p, kind="stable"); out = np.empty(m); run = 0.0
    for k, i in enumerate(order):
        run = max(run, (m - k) * p[i]); out[i] = min(1.0, run)
    return [float(v) for v in out]


def item_compare(q, cols, boot=BOOT, seed=SEED_BOOT):
    """項目ごとの ○・×・まだ・分からない・対象外と、○と×の平均Rの差(日を単位に選び直し、Holm)。"""
    z = q[q.done].reset_index(drop=True); days, code = np.unique(z.t_in.dt.strftime("%Y-%m-%d").values, return_inverse=True); D = len(days)
    W = np.random.RandomState(seed).multinomial(D, np.full(D, 1 / D), size=boot).astype(float) if D else None
    out = {}
    for c in cols:
        row = {v: basic(q[q[c] == v]) for v in VALUES}
        o_, x_ = (z[c] == "○").values, (z[c] == "×").values; row["差(○-×)R"] = None; row["p"] = None
        diffs = []
        for name, a, b in YEARS:
            y = ((z.t_in >= a) & (z.t_in < b)).values; no, nx = int((o_ & y).sum()), int((x_ & y).sum())
            d = float(z.R[o_ & y].mean() - z.R[x_ & y].mean()) if no and nx else None
            row[name] = dict(ok=no, ng=nx, diff=d); diffs.append((no, nx, d))
        if o_.any() and x_.any():
            row["差(○-×)R"] = float(z.R[o_].mean() - z.R[x_].mean())
            so, sx = (np.bincount(code, weights=np.where(m, z.R.values, 0), minlength=D) for m in (o_, x_)); co, cx = (np.bincount(code, weights=m.astype(float), minlength=D) for m in (o_, x_))
            NO, NX = W @ co, W @ cx; ok = (NO > 0) & (NX > 0); d = (W[ok] @ so) / NO[ok] - (W[ok] @ sx) / NX[ok]
            B = len(d); row["p"] = min(1.0, 2 * min((int((d <= 1e-12).sum()) + 1) / (B + 1), (int((d >= -1e-12).sum()) + 1) / (B + 1)))
        row["2年で同じ向き"] = bool(all(x[2] is not None for x in diffs) and (diffs[0][2] > 0) == (diffs[1][2] > 0) and diffs[0][2] != 0 and diffs[1][2] != 0)
        row["30回以上"] = bool(all(x[0] >= MIN_N and x[1] >= MIN_N for x in diffs))
        out[c] = row
    compared = [c for c in cols if out[c]["p"] is not None]
    for c, adj in zip(compared, holm([out[c]["p"] for c in compared])):
        out[c]["Holm"] = adj
    for c in cols:
        r = out[c]; r.setdefault("Holm", None)
        won = r["Holm"] is not None and r["Holm"] < .05 and r["2年で同じ向き"] and r["30回以上"]
        r["判断"] = ("効いた(○の方が良い)" if r["差(○-×)R"] > 0 else "効いた(×の方が良い)") if won else "まだ分からない"
    return dict(比べた項目の数=len(compared), 項目=out)


def one_group(q, cols, bars, boot, draws):
    o = dict(全体=main_numbers(q), 年ごと=years(q), でたらめ=random_compare(q, bars, draws), 項目ごと=item_compare(q, cols, boot))
    o["○の数ごと"] = {int(k): basic(g) for k, g in q.groupby((q[cols] == "○").sum(axis=1))}
    o["根拠の数ごと"] = {str(k): basic(g) for k, g in q.groupby(q["根拠の数"].astype(str))}
    o["印の付いた回"] = {m: basic(q[q[m] == "○"]) for m in MARKS}
    if "始値との差_pips" in q.columns:
        d = pd.to_numeric(q["始値との差_pips"].replace("", "0"), errors="raise"); o["印の付いた回"]["利確が窓で飛んだ"]["始値で数えた時との差pips"] = round(float(d[q["利確が窓で飛んだ"] == "○"].sum()), 1)
    return o


def report(results, items, marks, bars, 目標="大きい波は週1回以上/小さい波は1日数回", boot=BOOT, draws=DRAWS):
    X, cols = prepare(results, items, marks)
    out = {}
    for name, form in GROUPS:
        q = X if form is None else X[X["形"] == form]
        if len(q): out[name] = one_group(q.reset_index(drop=True), cols, bars, boot, draws)
    out["目標(回数)"] = 目標; out["営業日の数"] = TRADING_DAYS
    return out
