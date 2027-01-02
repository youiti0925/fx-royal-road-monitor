"""実験。観測専用 / READY通知不可 / 売買未使用。手順ED(2): 数える側(PREREG_ROYAL1.md の「出す数字」と追記15)。
ここには本物の値動きを読む所も、本物の表を読む入口も無い。入口(3つの門を通す所)は設計者が書く。
渡す物:
  results … 1回1行。列 id・向き・入る時刻・出た時刻・理由・入る値段・出た値段・損切り・利確(時刻は世界時。理由「まだ」は出た時刻・値段が空)
  items   … id + 項目の列(名前が K数字 で始まる列)。値は ○・×・まだ・分からない・対象外
  marks   … id・形(e2=線/c_cf=三角)・根拠の数 + 印の列 MARKS(○=付いた/空=付いていない)。あれば 始値との差_pips
  bars    … step_ed_engine.Bars(でたらめとの比べに使う)
report(..., judge=False) -> {"混ぜた": {...}, "線": {...}, "三角": {...}}(この順。各組の 呼び名 = 合わせた主・線だけ・主の中の三角。三角の行だけを渡した時は 三角だけで並べた主)
読み(文に1つに決まらない所):
 - 勝率の分母は終わった回(勝ち+負け+0ちょうど)。
 - 元手の「その時までに終わった回」は、出た時刻が入る時刻より前の回(同じ分は含めない)。
 - 1日・1週の回数の分母は、その行の期間の月〜金の日数と、その5分の1(全期間514日・2022年253日・2023年261日)。目標の数は呼ぶ側の文のまま出す。
 - お金(追記25):1回に賭ける割合 = min(f, 25 × 損切り幅(円) ÷ 入る値段)。持つ量は1回ごとに元手の25倍まで(同時に持つ分は合わせて見ない)。「上限なし」の数を横に並べる。抑えた回は終わった回で数える。
 - 同じ分に終わった回は、まとめて足してから山と落ち込みを見る。
 - 年ごとの元手は、その年に入った回だけで 1 から始め、「2倍までの差」は 2 - 元手の倍。全期間の行は「1年あたりの倍」= 元手の倍 ** (365 / 期間の日数) と「1年で2倍までの差」= 2 - それ。
 - でたらめの一組は、主の終わった回の1回ごとに1つ。でたらめで期間の終わりまで終わらない分は、その組の平均から抜く。
 - 選び直しの両側の確率は、差が0以下の割合と0以上の割合の小さい方の2倍(どちらも1を足して数える)。
 - 項目の確率(追記25):日を選び直した p_日(10,000回・種20270102)と、4週のまとまり(2022-02-11 の週の月曜から28日ずつ)を選び直した p_4週(10,000回・種20270104 = 日の種+2)の大きい方が p。Holm はこの p で。
 - 項目の90%の幅は、2つの選び直しの下から5%の小さい方と、95%の大きい方。
 - 「効いた・まだ分からない」の言葉は、judge=True を渡した時の「混ぜた」だけ。ほかは「並べるだけ」(追記25)。
 - 「○の数ごと」の項目(追記20・25):K03 K05 K06 K08 K59 と、○か×が1つも無い項目を除く。その有る無しは、その report() に渡した回全部(混ぜた)の終わった回で決め、線・三角の組も同じ項目を使う。
   主の report() では step_ft_judge.judge の count と同じになる。三角だけの主・×を除いた形・絵の入る/入らないは、その形の回で決める。
 - 分けて見る列は marks(step_ee_marks)と extra(step_ck_items3)から。extra にあればそちらが先。本物で列か値が足りなければ止まる。判定には使わない。
 - extra と looked(id->yes/no)は呼ぶ側が渡す。本物で渡っていなければ止まる(作り物の門の時だけ、無い分は出さない)。"""
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_ROOT / "scripts"))
import study_gate  # noqa: E402
study_gate.require(Path(__file__).resolve().parents[2] / "oudo1")        # 一番最初に門。通らなければここで止まる

import importlib.util  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

_sp_bn = importlib.util.spec_from_file_location("edr_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = importlib.util.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
breakeven = BN.breakeven          # K65: 式は step_bn_common の 1 か所だけ
_sp = importlib.util.spec_from_file_location("edr_engine", Path(__file__).resolve().parent / "step_ed_engine.py"); E = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(E)

RES = ["id", "向き", "入る時刻", "出た時刻", "理由", "入る値段", "出た値段", "損切り", "利確"]
MARKS = ["利確が窓で飛んだ", "入った瞬間に損切りの外", "確かめに使った12行", "先に結果の時期が写った", "差が3pips以上", "足の穴"]
VALUES = ("○", "×", "まだ", "分からない", "対象外")
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
YEARS = (("2022年", START, MID), ("2023年", MID, END))
GROUPS = (("混ぜた", None), ("線", "e2"), ("三角", "c_cf"))      # 出す順:合わせた主 → 線だけ → 三角(追記 12)
CALLED = {"混ぜた": "合わせた主", "線": "線だけ", "三角": "主の中の三角"}   # 鍵は前のまま。読む名前は 呼び名
DRAWS, BOOT, SEED_RAND, SEED_BOOT = 200, 10000, 20270101, 20270102
MIN_N = 30      # 30回以上
LEVERAGE = 25   # 持つ量は元手の25倍まで(追記25)
K23_TABLE = "step_sl_k23b.csv.gz"      # 水平の線の条件数を読む表(tables/ の下)。差し替える時はこの 1 行だけ
K23_COL = "場面の線_条件数"            # 役割の帯の条件数は混ぜない。斜めの線の場面は空(決め 91)
NOT_COUNTED = ("K03", "K05", "K06", "K08", "K59")      # 「○の数」に入れない(追記20)。step_ft_judge の STOP4・EXEMPT と同じ
TRADING_DAYS = int(np.busday_count("2022-02-11", "2024-02-01"))
SPLIT = ["線からの離れ区分", "損切りが手数料の3倍に足りない", "損切りが直前の底の内側", "越えた足から5分より長い", "キリ番なら2倍に足りない",
         "利確100pips超", "スプレッドで2倍を割る", "K38_dir", "K48_all8", "押しの大きさ"]                      # step_ee_marks にある列
SPLIT_CK = ["K36_前", "K25_内訳", "K38_side", "K38_main", "K38_kind", "K38_name", "K03_発表とFOMC会見", "K03_発表だけ", "K03_前", "K33_main_前", "K34_main_前",
            "K33_main_状態", "K49_line2", "K38_型の向き", "K38_入る向きと型の向きが同じ", "問4", "K20_k28", "SMA20に触れて離れた_5分", "SMA20に触れて離れた_場面足",
            "ダイバ_RSI", "ダイバ_MACD", "ダイバ_警戒", "K31_前", "K06_前", "K17_前", "K18_前", "K39_左右2本", "K39_左右3本", "K25_前", "K27_前", "K29_fb2", "K30_fb2"]  # step_ck_items3 の比べる列
SPLIT_NOTE = "判定には使わない(並べて見るだけ)。列・値・回数・勝ち・負け・平均R。"
THIN_PIPS, WIDE_SPREAD = 3, .3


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


def basic(q):  # K65
    """回数・勝ち負け・勝率・pips・平均R(終わった回で)。"""
    z = q[q.done]; n = len(z); w = int((z.pips > 0).sum()); l = int((z.pips < 0).sum())
    return dict(回数=len(q), 終わった=n, まだ=int((~q.done).sum()), 勝ち=w, 負け=l, ゼロ=n - w - l,
                勝率=w / n if n else None, **breakeven(z), pips=round(float(z.pips.sum()), 1), 平均R=float(z.R.mean()) if n else None)


def cap_ratio(z):
    """持つ量が元手の25倍になる時の、1回に賭ける割合(1回ごと)。"""
    return (LEVERAGE * (z["入る値段"] - z["損切り"]).abs() / z["入る値段"]).values


def money(q, f, cap=True):  # K58
    """元手1から。1回の損 = 入る時の元手の f(cap の時は25倍までに抑える)。-> (元手の倍, 一番大きい落ち込み(割合))"""
    z = q[q.done]; events = []; share = np.minimum(f, cap_ratio(z)) if cap else np.full(len(z), f)
    for k, r in enumerate(z.itertuples()):
        events.append((r.t_out, k, r.R)); events.append((r.t_in, k, None))
    # 同じ時刻では「入る」を先に(その分に終わる回はまだ元手に入れない)。入った分に終わる回も、入ってから終わる。
    events.sort(key=lambda e: (e[0], 0 if e[2] is None else 1, e[1]))
    eq = peak = 1.0; worst = 0.0; bet = {}; i = 0
    while i < len(events):
        t = events[i][0]
        while i < len(events) and events[i][0] == t and events[i][2] is None: bet[events[i][1]] = share[events[i][1]] * eq; i += 1
        moved = False
        while i < len(events) and events[i][0] == t and events[i][2] is not None: eq += bet[events[i][1]] * events[i][2]; i += 1; moved = True
        if moved: peak = max(peak, eq); worst = max(worst, 1 - eq / peak)
    return eq, worst


def main_numbers(q, days=(END - START).days, weekdays=TRADING_DAYS, year_row=False):  # K66
    """days = 期間の暦の日数、weekdays = その月〜金の日数。year_row でなければ全期間の行(1年あたりで出す)。"""
    o = basic(q); z = q[q.done]
    for f, name in ((.01, "1%"), (.02, "2%")):
        m, dd = money(q, f); o[f"元手の倍({name})"] = m; o[f"一番大きい落ち込み({name})"] = dd
        o[f"元手の倍({name})_上限なし"], o[f"一番大きい落ち込み({name})_上限なし"] = money(q, f, cap=False)
        o[f"25倍で抑えた回数({name})"] = int((cap_ratio(z) < f - 1e-12).sum())
        if year_row: o[f"2倍までの差({name})"] = 2 - m
        else:
            per = max(m, 0.0) ** (365 / days); o[f"1年あたりの倍({name})"] = per; o[f"1年で2倍までの差({name})"] = 2 - per
    o["円(1万通貨)"] = round(o["pips"] * 100)
    o["70%までの差"] = None if o["勝率"] is None else .70 - o["勝率"]
    o["平均の得pips"] = float(z.pips[z.pips > 0].mean()) if (z.pips > 0).any() else None
    o["平均の損pips"] = float(z.pips[z.pips < 0].mean()) if (z.pips < 0).any() else None
    o["上位5回を抜いたpips"] = round(float(z.pips.sort_values(ascending=False).iloc[5:].sum()), 1)
    o["1日の回数"] = len(q) / weekdays; o["1週の回数"] = len(q) / (weekdays / 5)
    return o


def years(q):
    return {name: main_numbers(q[(q.t_in >= a) & (q.t_in < b)], (b - a).days, int(np.busday_count(a.date(), b.date())), True) for name, a, b in YEARS}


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


def item_compare(q, cols, boot=BOOT, seed=SEED_BOOT, judge=True):
    """項目ごとの ○・×・まだ・分からない・対象外と、○と×の平均Rの差(日と4週のまとまりを選び直して大きい方の確率、Holm)。
    step_ft_power がこの関数だけを取り出して動かすので、外の名前は basic・holm と上の定数だけ。judge でなければ言葉は「並べるだけ」。"""
    z = q[q.done].reset_index(drop=True); days, code = np.unique(z.t_in.dt.strftime("%Y-%m-%d").values, return_inverse=True); D = len(days)
    W = np.random.RandomState(seed).multinomial(D, np.full(D, 1 / D), size=boot).astype(float) if D else None
    monday = z.t_in.dt.normalize() - pd.to_timedelta(z.t_in.dt.weekday, unit="D")
    blocks4, code4 = np.unique(((monday - (START - pd.Timedelta(days=START.weekday()))).dt.days // 28).values, return_inverse=True); D4 = len(blocks4)
    W4 = np.random.RandomState(seed + 2).multinomial(D4, np.full(D4, 1 / D4), size=boot).astype(float) if D4 else None     # 既定の種は 20270104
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
            lows, highs = [], []
            for unit, codes, weights, size in (("p_日", code, W, D), ("p_4週", code4, W4, D4)):
                so, sx = (np.bincount(codes, weights=np.where(m, z.R.values, 0), minlength=size) for m in (o_, x_)); co, cx = (np.bincount(codes, weights=m.astype(float), minlength=size) for m in (o_, x_))
                NO, NX = weights @ co, weights @ cx; ok = (NO > 0) & (NX > 0); d = (weights[ok] @ so) / NO[ok] - (weights[ok] @ sx) / NX[ok]
                B = len(d); row[unit] = min(1.0, 2 * min((int((d <= 1e-12).sum()) + 1) / (B + 1), (int((d >= -1e-12).sum()) + 1) / (B + 1)))
                if B: lows.append(float(np.quantile(d, .05))); highs.append(float(np.quantile(d, .95)))
            row["p"] = max(row["p_日"], row["p_4週"])
            row["幅下"], row["幅上"] = (min(lows), max(highs)) if lows else (None, None)
        row["2年で同じ向き"] = bool(all(x[2] is not None for x in diffs) and (diffs[0][2] > 0) == (diffs[1][2] > 0) and diffs[0][2] != 0 and diffs[1][2] != 0)
        row["30回以上"] = bool(all(x[0] >= MIN_N and x[1] >= MIN_N for x in diffs))
        out[c] = row
    compared = [c for c in cols if out[c]["p"] is not None]
    for c, adj in zip(compared, holm([out[c]["p"] for c in compared])):
        out[c]["Holm"] = adj
    for c in cols:
        r = out[c]; r.setdefault("Holm", None)
        won = r["Holm"] is not None and r["Holm"] < .05 and r["2年で同じ向き"] and r["30回以上"]
        r["判断"] = "並べるだけ" if not judge else ("効いた(○の方が良い)" if r["差(○-×)R"] > 0 else "効いた(×の方が良い)") if won else "まだ分からない"
    return dict(比べた項目の数=len(compared), 項目=out)


def split_table(X, ids, marks, extra):
    """分けて見る列を id で並べる。-> (X の順の表, 列の名前)。本物で列・行・差_pips が足りなければ止まる。"""
    fake = getattr(study_gate, "SYNTHETIC_ONLY", False); out = pd.DataFrame(index=X.id.values); names = []
    src = [s.set_index("id") for s in (extra, marks) if s is not None]
    for c in SPLIT + (SPLIT_CK if extra is not None else []) + ["差_pips", "差が損切り幅の3割超_印"]:
        got = next((s for s in src if c in s.columns), None)
        if got is None:
            stop_if(not fake and c != "差が損切り幅の3割超_印", f"分けて見る列が無い {c}"); continue
        stop_if(not set(X.id) <= set(got.index), f"分けて見る列 {c} の行が足りない {len(set(X.id) - set(got.index))}")
        out[c] = got.loc[X.id.values, c].astype(str).values
        if c in SPLIT + SPLIT_CK: names.append(c)
    stop_if(not fake and extra is None, "分けて比べる列の表(step_ck_items3)が渡っていない")
    return out, names


def split_rows(q, W, names):
    w = W.loc[q.id.values]; rows = []
    for c in names:
        v = w[c].replace("", "(空)").values
        for val in sorted(set(v)):
            b = basic(q[v == val]); rows.append({"列": c, "値": val, "回数": b["回数"], "勝ち": b["勝ち"], "負け": b["負け"], "平均R": b["平均R"]})
    return rows


def side_numbers(q, W):
    """差が損切り幅の3割を超える回(追記21)と、損切り幅 3pips 未満の回(追記17)。数と、除いた時。主からは抜かない。"""
    o = {}; risk = (100 * q.sg * (q["入る値段"] - q["損切り"])).values
    thin = risk < THIN_PIPS - 1e-9
    o["損切り3pips未満"] = dict(回数=int(thin.sum()), 除いた時=basic(q[~thin]))
    w = W.loc[q.id.values]; wide = None
    if "差が損切り幅の3割超_印" in w.columns: wide = (w["差が損切り幅の3割超_印"] == "○").values
    elif "差_pips" in w.columns:
        sp = pd.to_numeric(w["差_pips"].replace("", None), errors="raise").values.astype(float)
        stop_if(np.isnan(sp).any(), "差_pips に空がある"); wide = sp > WIDE_SPREAD * risk + 1e-9
    if wide is not None: o["差が損切り幅の3割超"] = dict(回数=int(wide.sum()), 除いた時=basic(q[~wide]))
    return o


def seen_cross(q, looked):
    """先に結果の時期が写った・写っていない × 入る・入らない の 4 つ。"""
    stop_if(not set(q.id) <= set(looked), "絵を見た記録が無い回がある")
    yes = q.id.map(looked) == "yes"; leak = q["先に結果の時期が写った"] == "○"
    return {f"{a}・{b}": basic(q[m & n]) for a, m in (("写っていない", ~leak), ("先に写った", leak)) for b, n in (("入る", yes), ("入らない", ~yes))}


def one_line(results):
    """項目も印も使わない 1 行(抜けた足で入る三角 c を別に出す)。results は RES の列だけ。"""
    X = results[RES].copy(); open_ = X["理由"] == "まだ"
    for c in ("入る値段", "損切り", "利確"): X[c] = pd.to_numeric(X[c], errors="raise")
    X["t_in"] = pd.to_datetime(X["入る時刻"]); X["t_out"] = pd.to_datetime(X["出た時刻"].where(~open_, None)); X["sg"] = np.where(X["向き"] == "買い", 1, -1)
    stop_if(X.id.duplicated().any(), "同じ id が2回ある"); stop_if(((X.t_in < START) | (X.t_in >= END)).any(), "入る時刻が期間の外")
    risk = X.sg * (X["入る値段"] - X["損切り"]); stop_if((risk <= 0).any(), "損切りが反対側に無い")
    X["done"] = ~open_; out = pd.to_numeric(X["出た値段"].where(~open_, None), errors="raise").astype(float)
    X["pips"] = (100 * X.sg * (out - X["入る値段"])).round(4); X["R"] = X["pips"] / (100 * risk)
    return main_numbers(X)


def counted_items(q, cols):
    """「○の数」に入れる項目(step_ft_judge.judge の count と同じ決め方)。q = その report() の回全部。"""
    z = q[q.done]
    return [c for c in sorted(cols) if c not in NOT_COUNTED and (z[c] == "○").any() and (z[c] == "×").any()]


def one_group(q, cols, bars, boot, draws, W=None, names=(), looked=None, count=(), judge=False):
    o = dict(全体=main_numbers(q), 年ごと=years(q), でたらめ=random_compare(q, bars, draws), 項目ごと=item_compare(q, cols, boot, judge=judge))
    o["○の数ごと"] = {int(k): basic(g) for k, g in q.groupby((q[list(count)] == "○").sum(axis=1))}
    o["○の数ごと_数えた項目"] = list(count)
    o["根拠の数ごと"] = {str(k): basic(g) for k, g in q.groupby(q["根拠の数"].astype(str))}  # K30
    o["印の付いた回"] = {m: basic(q[q[m] == "○"]) for m in MARKS}
    if "始値との差_pips" in q.columns:
        d = pd.to_numeric(q["始値との差_pips"].replace("", "0"), errors="raise"); o["印の付いた回"]["利確が窓で飛んだ"]["始値で数えた時との差pips"] = round(float(d[q["利確が窓で飛んだ"] == "○"].sum()), 1)
    if "上の足" in q.columns:       # K12: 日足と 4 時間足の流れが逆の回は別の組(並べるだけ。主も判定も変えない)
        cl = q["上の足"] == "食い違う"
        o["上の足の食い違い"] = {"食い違わない回": basic(q[~cl]), "食い違う回": basic(q[cl]), "様子見がある回の数(食い違いに数えない)": int(q["様子見あり"].sum())}
    o.update(side_numbers(q, W)); o["分けて見る列"] = dict(注=SPLIT_NOTE, 行=split_rows(q, W, names))
    if looked is not None: o["先に写った×入る"] = seen_cross(q, looked)
    return o


def add_tf(X, extra):  # K12
    """K12: extra(step_ck_items3)の K08_理由 から 上の足・様子見あり を X に足す。本物で列か文が読めなければ止まる。"""
    fake = getattr(study_gate, "SYNTHETIC_ONLY", False)
    if extra is None or "K08_理由" not in extra.columns:
        stop_if(not fake, "上の足の向きを読む列 K08_理由 が無い"); return X
    got = [BN.tf_flows(s) for s in extra.set_index("id").loc[X.id.values, "K08_理由"]]
    bad = [i for i, g in zip(X.id, got) if g is None]
    stop_if(bad, f"K08_理由 から上の足の向きが読めない {len(bad)} {bad[:5]}")
    return X.assign(上の足=[BN.tf_split(g) for g in got], 様子見あり=["様子見" in g for g in got])


def k23_slope(X, k23=None, extra=None):
    """PREREG_clean 5 節: 水平の線の 4 条件は満たした数(0〜4)を段にして、傾きで 1 つだけ見る。比べるだけ(判定に入れない)。
    傾きは step_ft_judge の slope(週でまとめる)。数が空の場面と、まだ終わらない回は入れない。"""
    if k23 is None:
        if getattr(study_gate, "SYNTHETIC_ONLY", False): return None        # 試験では本物の表を開かない。作り物は引数で渡す
        path = Path(__file__).resolve().parents[1] / "tables" / K23_TABLE
        stop_if(not path.exists(), f"水平の線の条件数の表が無い {K23_TABLE}")
        k23 = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)
    stop_if(not {"id", K23_COL} <= set(k23.columns), f"{K23_TABLE} に列 id・{K23_COL} が無い")
    stop_if(k23.id.duplicated().any(), f"{K23_TABLE} に同じ id が2回ある")
    got = k23.set_index("id")[K23_COL]
    if extra is not None and "K23" in extra.columns and "K23" in k23.columns:       # 数えた表と違う答えの入った表は古い
        stop_if(not set(X.id) <= set(k23.id), f"{K23_TABLE} に行が無い {len(set(X.id) - set(k23.id))}")
        diff = k23.set_index("id").loc[X.id.values, "K23"].values != extra.set_index("id").loc[X.id.values, "K23"].values
        stop_if(diff.any(), f"{K23_TABLE} の K23 が数えた表と違う(古い表) {int(diff.sum())} {list(X.id.values[diff])[:5]}")
    miss = set(X.id) - set(got.index); stop_if(miss, f"{K23_TABLE} に行が無い {len(miss)} {sorted(miss)[:5]}")
    v = got.loc[X.id.values].astype(str).values; stop_if(not set(v) <= {"", "0", "1", "2", "3", "4"}, f"{K23_COL} が 0〜4 でも空でもない")
    sp = importlib.util.spec_from_file_location("edr_ft", Path(__file__).resolve().parent / "step_ft_judge.py"); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
    use = X.done.values.astype(bool) & (v != ""); z = X[use]; n = v[use].astype(float); R = z.R.values.astype(float)
    ys = [((z.t_in >= a) & (z.t_in < b)).values for _y, a, b in YEARS]
    row = dict(読んだ表=K23_TABLE, 回数=len(z), 回数2022=int(ys[0].sum()), 回数2023=int(ys[1].sum()), 数が空で入れない回=int((v == "").sum()),
               数ごとの回数={int(k): int((n == k).sum()) for k in sorted(set(n))}, 注="並べるだけ。判定には使わない。")
    one = J.slope(R, n, J.weeks(z), J.blocks(z)) if len(z) else None; yy = [J.beta(R[m], n[m]) for m in ys]
    if one is None or None in yy or min(int(m.sum()) for m in ys) < J.MIN_YEAR: return row | dict(傾き=None, 出せない理由=J.SHORT)
    return row | {"傾き": one["b"], "幅下": one["lo"], "幅上": one["hi"], "傾き2022": yy[0], "傾き2023": yy[1], "2年とも同じ向き": (yy[0] > 0) == (yy[1] > 0), "p": one["p"],
                  "向き": "多いほど良い" if one["b"] > 0 else "多いほど悪い"}


def report(results, items, marks, bars, 目標="大きい波は週1回以上/小さい波は1日数回", boot=BOOT, draws=DRAWS, extra=None, looked=None, judge=False, k23=None):
    X, cols = prepare(results, items, marks)
    stop_if(looked is None and not getattr(study_gate, "SYNTHETIC_ONLY", False), "絵を見た記録(looked)が渡っていない")
    W, names = split_table(X, cols, marks, extra)
    X = add_tf(X, extra)
    out = {}; count = counted_items(X, cols)
    for name, form in GROUPS:
        q = X if form is None else X[X["形"] == form]
        if len(q): out[name] = dict(呼び名="三角だけで並べた主" if set(X["形"]) == {"c_cf"} else CALLED[name], 入る形="、".join(BN.ENTRY_NAME[k] for k in BN.ENTRY_NAME if k in set(q["形"])), **one_group(q.reset_index(drop=True), cols, bars, boot, draws, W, names, looked, count, judge and name == "混ぜた"))  # K43
    out["目標(回数)"] = 目標; out["営業日の数"] = TRADING_DAYS
    out["70%の注"] = BN.K66_NOTE          # K66
    got = k23_slope(X, k23, extra) if judge else None         # judge=True は主の 1 回だけ
    if got is not None: out["水平の線の条件数の傾き(並べるだけ)"] = got
    return out
