"""実験。観測専用 / READY通知不可 / 売買未使用。手順EJ(../MOMENTUM_EXIT_PLAN.md の「入る前の 1 分足の反応と勢いを、勝ちと負けで比べる」、所有者 M559)。

部品:
  table(trades_with_R, e2j) -> 列・組・年ごとの 回数・勝ち・負け・勝率・平均R・pips
  judge(table)              -> 列ごとの 差・日をまとまりにした p・ホルム・「差があるように見える / まだ決められない」
  run_real()                -> 本物の表の入口。数えるプログラム(royal_count.py)が ROYAL1_TRADES を出した後にだけ呼ぶ。

6 つの列が何を表すか(code/step_bj_table.py の signs()。code/step_bj_e2.py の one() が e2_ を付けて表に出す)。
共通: 入る足 = 入る値段を取る 1 分足(始値で入る)。見るのはその 1 本前までの閉じた足だけ。「順の向き」= 買いなら上、売りなら下。
値は Bid の足。6 つとも ○× の印で、値(数)の列ではない(j5 だけ「分からない」があり得る)。
  e2_j1 抜けた側に居る  : 足 = 1 分足。直前の 5 本のうち、終値が線の順の向き側にある本数が 4 本以上なら ○。
                          線の値は、その分を含む 5 分足の所の値。本数は e2_j1_bars(単位: 本)。
  e2_j2 切り替わり      : 足 = 1 分足。直前の 10 分に、直近の確定した山(左右 2 本。売りは谷)を終値で初めて越えた足があれば ○。
                          何分前かは e2_j2_min_ago(単位: 分)。
  e2_j3 足の強さ        : 足 = 1 分足。直前の 15 本で、順の向きの実体の合計が、逆向きの実体の合計より大きければ ○。
                          合計は e2_j3_with_pips・e2_j3_against_pips(単位: pips)。
  e2_j4 速さ            : 足 = 1 分足。直前の 5 本で順の向きに進んだ幅(5 本目の終値-1 本目の始値)が、
                          その前の 30 本を 5 本ずつ 6 つに分けた |終値-始値| の平均より大きければ ○(e2_j4_run_pips・e2_j4_base_pips、pips)。
                          (高値-安値の平均と比べる e2_j4r は別の列。ここでは使わない)
  e2_j5 戻りが浅い      : 足 = 5 分足。抜ける前の最後の押し安値(売りは戻り高値)から、戻って触れた足か抜けた足の遅い方までの
                          一番先の値段までを「抜ける前の上げ」とし、そこから今までの戻しが半分より浅ければ ○。
                          戻しの割合は e2_j5_ratio(単位: 倍。0.5 = 半分)。抜けた時刻が無ければ「分からない」。
                          (抜けた足までで区切る e2_j5b は別の列。ここでは使わない)
  e2_j6 押し返されていない: 足 = 入る前に閉じた最後の 5 分足 1 本。順の向き側のひげが実体より短ければ ○
                          (e2_j6_wick_pips・e2_j6_body_pips、pips)。

決まりの文に無い所(仮の読み。全部 AI の仮。コードでは「仮n」の印):
  仮1 文は「値の列は 3 等分」だが、e2_j1〜e2_j6 は全部 ○× の列。判定は 6 列の ○× だけで行う。
      部品は値の列も受け取れる(前の 1 年の 3 等分、下/中/上。差は 上-下)。本物の入口は値の列を渡さない。
  仮2 「差」が何の差か: 1 回の平均 R の差(○-×)。
  仮3 p の線が文に無い: ホルムの後の p が 0.05 より小さいことも条件にする(PREREG_ROYAL1 の項目の比べと同じ)。
      p の線を使わない字面どおりの読みは judge の「字面の読み」の列に並べて出す(判定には使わない)。
  仮4 p の出し方: PREREG_ROYAL1 の「項目ごとの比べ」と、それを実装した step_ed_report.item_compare に合わせる。
      追記 27:終わった回の入った日(UTC)と 4 週のまとまりを単位に 10,000 回ずつ選び直し(種 20270102)、確率は大きい方・90% 幅は広い方(step_boot2)。
      各組が各年 30 回・週が 20 に足りなければ出さない。
      p = 2×min((差≤0 の回+1)/(B+1), (差≥0 の回+1)/(B+1))。前後 2 年を合わせて 1 つ。
  仮5 判定は e2_j3〜e2_j6 の 4 列(e2_j1・e2_j2 は表にだけ出す)。ホルムの数は、p が出ない列があっても 4 のまま。
      e2_j5 は step_ej_j5c の新しい答え(決め 46: 高値は今の抜けの始まりの足まで・戻しは高値の後だけ・戻し÷上げ < 0.5 を 0.001 円の整数で比べる。ちょうど半分は ×)。
  仮6 「各組 30 以上」: 比べる全部の組が、前の年・後の年のそれぞれで 30 回以上。
  仮7 回数・勝率の分母は終わった回(勝ち+負け+0ちょうど)。「まだ」の回は入れず、数を別に出す。
  仮8 「主の線の場面」: 数えた結果の組が「主」で、場面の表の 形 が e2 の行(三角は入れない)。
  仮9 前の 1 年 = 入る時刻(UTC)2022-02-11〜2023-01-31、後の 1 年 = 2023-02-01〜2024-01-31(PREREG_ROYAL1 の年の分け方)。
      期間の外・空の入る時刻があれば、黙って除かずに止まる(step_ed_report と同じ)。
  仮10 勝ち = pips が 0 より大きい、負け = 小さい。0 ちょうどは回数(勝率の分母)に入る(PREREG_ROYAL1)。
  仮11 pips は組の合計(1 回の平均ではない)。
  仮12 ○× の列に空の印があれば、入力の表が壊れているとして止まる。
  仮13 「同じ向き」: 差が 0(ずれ 1e-12 以内)の年があれば、同じ向きにしない。
python -B step_ej_before.py test            作り物の試験(1 分以内)
python -B step_ej_before.py fp 開始 終了    仕込まない時に「差があるように見える」と出る回数(試行の番号の範囲。合わせて 0〜300)
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
COLS = tuple(f"e2_j{i}" for i in range(1, 7))
NOT_TESTED = ("e2_j1", "e2_j2")          # 表にだけ出す(EJ の決まりの足し)。判定は j3〜j6 の 4 列・ホルム 4
J5 = "step_ej_j5c.csv.gz"          # 決め 46(高値は抜けた足まで・戻しは高値の後だけ・0.001 円の整数)の j5(id・前の答え・新しい答え・戻し・上げ)
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
YEARS = ("前の1年", "後の1年")
MARKS, UNK = ("○", "×"), "分からない"
TERCILES = ("下", "中", "上")
BOOT, SEED, ALPHA, MIN_N = 10000, 20270102, .05, 30        # 仮3・仮4(30 は決まりの文)
_sp2 = importlib.util.spec_from_file_location("ej_boot2", Path(__file__).resolve().parent / "step_boot2.py")
B2 = importlib.util.module_from_spec(_sp2); _sp2.loader.exec_module(B2)
_sp_bn = importlib.util.spec_from_file_location("ej_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = importlib.util.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
SEEN, UNDECIDED = "差があるように見える", "まだ決められない"
ENTER = ("入る", "e0 の前にそろっていた")


def stop_if(bad, message):
    if bad:
        raise SystemExit("数えない: " + message)


_GATED = False          # 本物の入口(run_real())が門を通した後だけ True


def _guard(ids):
    """門を通した入口から呼ばれた時か、作り物(id が SYN で始まる)の時だけ集計できる。"""
    if _GATED: return
    bad = [str(i) for i in ids if not str(i).startswith("SYN")]
    if bad: raise SystemExit(f"数えない: 門を通っていないのに本物の id {bad[:3]}")


class _Rows:
    """1 回ごとの行を table の attrs に持たせる箱(pandas が中身を比べないように包む)。"""

    def __init__(self, rows, kinds, cuts, pending):
        self.rows, self.kinds, self.cuts, self.pending = rows, kinds, cuts, pending


def _stats(z):
    n = len(z); w = int((z.pips > 0).sum()); l = int((z.pips < 0).sum())
    return dict(回数=n, 勝ち=w, 負け=l, 勝率=w / n if n else np.nan, 損益分岐の勝率=BN.breakeven(z)["損益分岐の勝率"], 平均R=float(z.R.mean()) if n else np.nan, pips=round(float(z.pips.sum()), 1))


def table(trades_with_R, e2j, cols=COLS):
    """trades_with_R: id・入る時刻(UTC)・pips・R(終わっていない回は pips と R を空)。e2j: id と cols。
    -> 列・組・年ごとの数。値の列は前の 1 年の 3 等分(仮1)。"""
    _guard(trades_with_R["id"])
    for name, t, need in (("取引", trades_with_R, ("id", "入る時刻", "pips", "R")), ("印", e2j, ("id",) + tuple(cols))):
        miss = [c for c in need if c not in t.columns]
        stop_if(miss, f"{name}の表に列が無い {miss}")
        stop_if(t["id"].duplicated().any(), f"{name}の表に同じ id が2回ある")
    T = trades_with_R[["id", "入る時刻", "pips", "R"]].reset_index(drop=True)
    lack = set(T.id) - set(e2j["id"])
    stop_if(lack, f"印の無い取引が {len(lack)} 回 {sorted(lack)[:5]}")
    t_in = pd.to_datetime(T["入る時刻"])
    stop_if(t_in.isna().any() or ((t_in < START) | (t_in >= END)).any(), "入る時刻が空か、2 年の期間の外")
    pips, R = (pd.to_numeric(T[c].replace("", np.nan), errors="raise").astype(float) for c in ("pips", "R"))
    stop_if((pips.isna() != R.isna()).any(), "pips と R の片方だけが空")
    X = pd.DataFrame(dict(id=T.id, day=t_in.dt.strftime("%Y-%m-%d"), 年=np.where(t_in < MID, YEARS[0], YEARS[1]), pips=pips, R=R))
    E = e2j.set_index("id").loc[X.id.values, list(cols)]
    done = X.R.notna().values
    kinds, cuts, out = {}, {}, []
    for c in cols:
        v = E[c].fillna("").astype(str).values
        if set(v) <= set(MARKS) | {UNK, ""}:
            stop_if((v == "").any(), f"{c} の印が空の場面がある")          # 仮12
            kinds[c] = "印"; g = v; groups = [*MARKS, *sorted(set(g) - set(MARKS))]
        else:
            kinds[c] = "値"
            x = pd.to_numeric(pd.Series(v).replace({"": np.nan, UNK: np.nan}), errors="raise").values.astype(float)
            base = x[(X["年"].values == YEARS[0]) & ~np.isnan(x)]          # 境目は前の 1 年の値だけ(後で終わったかは見ない)
            g = np.full(len(X), UNK, dtype=object)
            if len(base):
                q1, q2 = (float(q) for q in np.quantile(base, [1 / 3, 2 / 3])); cuts[c] = (q1, q2)
                g[~np.isnan(x)] = np.where(x <= q1, "下", np.where(x <= q2, "中", "上"))[~np.isnan(x)]
            groups = [*TERCILES, *([UNK] if (g == UNK).any() else [])]
        X[c] = g
        for grp in groups:
            for year in YEARS:
                out.append(dict(列=c, 組=grp, 年=year, **_stats(X[done & (X["年"] == year).values & (X[c] == grp).values])))
    S = pd.DataFrame(out)
    S.attrs["ej"] = _Rows(X[done].reset_index(drop=True), kinds, cuts, int((~done).sum()))
    return S


def _holm(p):
    m = len(p); run, out = 0.0, [0.0] * m
    for k, i in enumerate(sorted(range(m), key=lambda i: p[i])):
        run = max(run, (m - k) * p[i]); out[i] = min(1.0, run)
    return out


def judge(tab, boot=BOOT, seed=SEED):
    """table() の結果 -> 列ごとに 差(○-× / 上-下)・p・ホルム・判断。日(UTC)と 4 週のまとまりを選び直して大きい方(追記 27)。"""
    kept = tab.attrs.get("ej")
    stop_if(kept is None, "table() が返した表ではない")
    z, cols = kept.rows, [c for c in kept.kinds if c not in NOT_TESTED]
    times = pd.to_datetime(z.day.values); n_weeks = B2.weeks(times)
    R, year = z.R.values.astype(float), z["年"].values
    rows = []
    for c in cols:
        hi, lo = MARKS if kept.kinds[c] == "印" else ("上", "下")
        groups = MARKS if kept.kinds[c] == "印" else TERCILES
        a, b = (z[c] == hi).values, (z[c] == lo).values
        r = dict(列=c, 比べる=f"{hi}-{lo}", 差R=np.nan, p=np.nan, p_日=np.nan, p_4週=np.nan, 幅下=np.nan, 幅上=np.nan)
        diffs = []
        for y in YEARS:
            ya, yb = a & (year == y), b & (year == y)
            diffs.append(float(R[ya].mean() - R[yb].mean()) if ya.any() and yb.any() else np.nan)
        r["前の1年の差R"], r["後の1年の差R"] = diffs
        r["一番少ない組の回数"] = min(int(((z[c] == g).values & (year == y)).sum()) for g in groups for y in YEARS)
        if a.any() and b.any():
            r["差R"] = float(R[a].mean() - R[b].mean())
            # 追記 27:日と 4 週のまとまりの大きい方。各組が各年 30 回・週が 20 に足りなければ出さない
            if r["一番少ない組の回数"] >= MIN_N and n_weeks >= B2.MIN_WEEKS:
                r.update(B2.two(R, a, b, times, reps=boot, seed=seed))
        r["同じ向き"] = bool(min(diffs) > 1e-12 or max(diffs) < -1e-12) and not np.isnan(diffs).any()   # 仮13
        r["30以上"] = bool(r["一番少ない組の回数"] >= MIN_N)
        rows.append(r)
    adj = _holm([1.0 if np.isnan(r["p"]) else r["p"] for r in rows])   # 仮5
    for r, q in zip(rows, adj):
        r["ホルム"] = np.nan if np.isnan(r["p"]) else q
        literal = r["同じ向き"] and r["30以上"]
        r["判断"] = SEEN if literal and not np.isnan(r["p"]) and q < ALPHA else UNDECIDED
        r["字面の読み"] = SEEN if literal else UNDECIDED               # 仮3: p の線を使わない読み(並べるだけ)
    return pd.DataFrame(rows)


def main_lines(results, scenes, e2, j5):
    """結果の表・場面の表・入る前の列・j5 の直した表 -> (table に渡す取引の表, 印の表)。本物の入口と作り物の試験が同じ所を通る。"""
    _guard(results["id"])
    for name, t in (("結果", results), ("場面", scenes), ("入る前の列", e2), ("j5", j5)):
        stop_if(t["id"].duplicated().any(), f"{name}の表に同じ id が2回ある")
    want = set(scenes.id[(scenes["形"] == "e2") & (scenes["組_合わせ"] == "主")])
    q = results[(results["組"] == "主") & results.id.isin(scenes.id[scenes["形"] == "e2"])].reset_index(drop=True)      # 仮8
    stop_if(set(q.id) != want, f"結果の表の主の線と、場面の表の主の線が違う {len(set(q.id) ^ want)}")
    stop_if(not set(q.id) <= set(e2.id), f"入る前の列に無い場面が {len(set(q.id) - set(e2.id))}")
    e = e2.set_index("id").loc[q.id.values]
    stop_if(not set(e.e2_status) <= set(ENTER), "入る前の列で、入らない事になっている場面がある")
    # 印は入る時刻の値。入る時刻・値段が違えば、別の入り方の印なので止める。
    bad = (e.e2_t.str[:16].values != q["入る時刻"].str[:16].values) | (np.abs(e.e2_px.astype(float).values - q["入る値段"].astype(float).values) > 5e-4)
    stop_if(bad.any(), f"入る前の列の入る時刻・値段が、数えた回と違う {int(bad.sum())} 回 {list(q.id[bad])[:5]}")
    stop_if(not set(q["向き"]) <= {"買い", "売り"}, "向きが 買い・売り でない")
    done = (q["理由"] != "まだ").values
    sg = np.where(q["向き"] == "買い", 1, -1)
    px, stop = q["入る値段"].astype(float).values, q["損切り"].astype(float).values
    out = pd.to_numeric(q["出た値段"].where(done, None), errors="raise").astype(float).values
    stop_if(np.isnan(out[done]).any(), "終わった回の出た値段が空")
    risk = sg * (px - stop)
    stop_if((risk <= 0).any(), "損切りが反対側に無い")
    pips = np.round(100 * sg * (out - px), 4)
    trades = pd.DataFrame(dict(id=q.id, 入る時刻=q["入る時刻"], pips=pips, R=pips / (100 * risk)))
    stop_if(not set(q.id) <= set(j5.id), f"j5 の直した表に無い場面が {len(set(q.id) - set(j5.id))}")
    new = j5.set_index("id").loc[q.id.values]
    stop_if((new["前の答え"].values != e.e2_j5.values).any(), "j5 の直した表の前の答えが、入る前の列と違う(古い表)")
    e = e.assign(e2_j5=new["新しい答え"].values)
    return trades, e.reset_index()[["id", *COLS]]


def _read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def run_real():
    """本物の表で数える入口。門 2 つを通し、数えた結果の表が無ければ止まる。-> (table, judge)"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate
    conditions_gate.require(FOLDER)
    res = TAB / "ROYAL1_TRADES.csv.gz"
    stop_if(not res.exists(), f"結果の表が無い(先に royal_count.py で数える): {res}")
    BN.check_counted(TAB)
    R = _read(res)
    stop_if(getattr(study_gate, "SYNTHETIC_ONLY", False) and not R.id.str.startswith("SYN").all(), "試験用の門では、作り物の場面しか通せない")
    global _GATED
    _GATED = True
    try:
        trades, marks = main_lines(R, _read(TAB / "step_dw7_main.csv.gz"), _read(TAB / "step_bj_e2.csv.gz"), _read(TAB / J5))
        tab = table(trades, marks)
    finally:
        _GATED = False
    J = judge(tab)
    print("実験。観測専用。手順EJ(入る前の印と勝ち負け。主の線の場面だけ)。止める条件ではない。")
    print(f"主の線 {len(trades)} 回(うち終わっていない {tab.attrs['ej'].pending} 回は数に入れない)")
    print(tab.to_string(index=False)); print(J.to_string(index=False))
    return tab, J


# ---------------------------------------------------------------- 作り物の試験(本物の値動きは使わない)

def _fake_m1(seed, start="2022-03-04T12:00", n=6000):
    """作り物の 1 分足(0.001 円刻み)。週末の穴・欠けた分・Bid と Ask の差あり。"""
    rng = np.random.default_rng(seed)
    t = np.datetime64(start, "m") + np.arange(n * 3) * np.timedelta64(1, "m")
    day = (t.astype("datetime64[D]").astype(int) + 3) % 7; hour = t.astype("datetime64[h]").astype(int) % 24
    shut = ((day == 4) & (hour >= 21)) | (day == 5) | ((day == 6) & (hour < 21))
    t = t[~shut & (rng.random(len(t)) > .02)][:n]
    step = rng.integers(-15, 16, n) * .001
    bc = np.round(130 + np.cumsum(step), 3); bo = np.round(np.r_[130, bc[:-1]] + rng.integers(-2, 3, n) * .001, 3)
    bh = np.round(np.maximum(bo, bc) + rng.integers(0, 12, n) * .001, 3); bl = np.round(np.minimum(bo, bc) - rng.integers(0, 12, n) * .001, 3)
    sp = np.round(rng.integers(2, 15, n) * .001, 3)
    m = dict(t=t.astype("datetime64[ns]"), bo=bo, bh=bh, bl=bl, bc=bc)
    for k in "ohlc":
        m["a" + k] = np.round(m["b" + k] + sp, 3)
    return m


def _fake_m5(m):
    """ある分だけで作る 5 分足 -> signs() が読む形。"""
    from types import SimpleNamespace
    slot = m["t"].astype("datetime64[m]").astype(np.int64) // 5
    u, first = np.unique(slot, return_index=True); last = np.r_[first[1:], len(slot)] - 1
    O, C = m["bo"][first], m["bc"][last]
    H, L = np.maximum.reduceat(m["bh"], first), np.minimum.reduceat(m["bl"], first)
    end = ((u + 1) * 5).astype("datetime64[m]").astype("datetime64[ns]")
    return SimpleNamespace(end={"M5": end}, arr={"M5": (O, H, L, C)})


def _bj():
    import importlib.util
    sp = importlib.util.spec_from_file_location("ej_bj", Path(__file__).resolve().parent / "step_bj_table.py")
    B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
    return B


def _fake_signs(B, m, ke, sg):
    """本物と同じ signs() を作り物の足に当てる。線は水平(入る 40 分前の終値)、抜けは 30 分前の 5 分足の終わり。"""
    d = _fake_m5(m); end5 = d.end["M5"]
    ib = int(np.searchsorted(end5, m["t"][ke - 30], "left")); line = float(m["bc"][ke - 40])
    s = dict(sg=sg, fn=lambda j: line, jt=ib + 2)
    return {f"e2_{k}": v for k, v in B.signs(d, m, s, ke, str(end5[ib])).items()}


def _sim(m, k, sg, stop, tp):
    """損切りか利確まで。買いは Ask で入り Bid で出る。同じ分に両方なら損切り。-> (出た値段 or None, 入る値段)"""
    px = float(m["ao" if sg > 0 else "bo"][k]); o, h, l = (m[("b" if sg > 0 else "a") + x] for x in "ohl")
    for i in range(k, len(o)):
        if (l[i] <= stop + 1e-9) if sg > 0 else (h[i] >= stop - 1e-9):
            return (min(stop, o[i]) if sg > 0 else max(stop, o[i])) if i > k else stop, px
        if (h[i] >= tp - 1e-9) if sg > 0 else (l[i] <= tp + 1e-9):
            return tp, px
    return None, px


def _fake_tables(rng, n=1658, share=.5, effect=None, win=.30):
    """足を使わない作り物の表(R は乱数)。日ごとの共通のずれ付き。effect = (列, ○ に足す R)。"""
    days = pd.bdate_range("2022-02-11", "2024-01-31"); di = rng.integers(0, len(days), n)
    when = days[di] + pd.to_timedelta(rng.integers(0, 1440, n), unit="m")
    share = [share] * 6 if np.isscalar(share) else share
    marks = {c: np.where(rng.random(n) < s, "○", "×") for c, s in zip(COLS, share)}
    R = np.where(rng.random(n) < win, rng.uniform(2, 4, n), -1.0) + rng.normal(0, .3, len(days))[di]
    if effect:
        R = R + effect[1] * (marks[effect[0]] == "○")
    ids = [f"SYN{i:05d}" for i in range(n)]
    return (pd.DataFrame(dict(id=ids, 入る時刻=when.strftime("%Y-%m-%dT%H:%M"), pips=np.round(R * 15, 1), R=R)),
            pd.DataFrame(dict(id=ids, **marks)))


def fp(a, b, boot=BOOT):
    """仕込まない時の 300 回の試行のうち a 以上 b 未満。2 通りの○の割合(半々 / 入る前の表の主の線に近い偏り)。"""
    out = {}
    for name, share in (("半々", .5), ("偏り", (.97, .98, .87, .63, .17, .80))):
        any_main = any_lit = col_main = col_lit = 0
        for i in range(a, b):
            J = judge(table(*_fake_tables(np.random.default_rng([20270101, i]), share=share)), boot=boot)
            hit, lit = int((J["判断"] == SEEN).sum()), int((J["字面の読み"] == SEEN).sum())
            col_main += hit; col_lit += lit; any_main += hit > 0; any_lit += lit > 0
        out[name] = dict(試行=b - a, どれかの列で出た回=any_main, 出た列の延べ=col_main, 字面の読みでどれかの列=any_lit, 字面の読みの延べ=col_lit)
    return out


def test():
    # 本物の足・入った後の記録・結果の表を開いたら落とす
    def guard(event, args):
        if event == "open" and any(k in str(args[0]) for k in ("data/ohlc", "step_dd_", "ROYAL1_TRADES.csv", "step_bj_e2.csv", "step_dw7_main")):
            if not str(args[0]).startswith("/tmp/"):
                raise RuntimeError(f"試験で本物を開いた {args[0]}")
    sys.addaudithook(guard)
    B = _bj()

    # 1. 作り物の 1 分足 -> 本物と同じ signs()。入る足より後(と入る足の終値・高値・安値)を変えても印が変わらない
    m = _fake_m1(1)
    gaps = np.diff(m["t"]) / np.timedelta64(1, "m")
    assert (gaps > 2000).any() and ((gaps > 1) & (gaps < 10)).any(), "週末の穴と欠けた分が要る"
    assert (m["ao"] > m["bo"]).all()
    rng = np.random.default_rng(5); seen = {c: set() for c in COLS}; cases = [(int(k), s) for k, s in zip(rng.integers(300, 5500, 60), [1, -1] * 30)]
    for ke, sg in cases:
        got = _fake_signs(B, m, ke, sg)
        m2 = {k: v.copy() for k, v in m.items()}
        for k in m2:
            if k != "t":
                shift = np.round(rng.normal(0, .5, len(m2[k]) - ke), 3)
                if k in ("bo", "ao"):
                    shift[0] = 0                       # 入る足の始値は入る時に見えている
                m2[k][ke:] += shift
        assert _fake_signs(B, m2, ke, sg) == got, ("未来の足で印が変わった", ke, sg)
        assert _fake_signs(B, {k: v[:ke + 1] for k, v in m.items()}, ke, sg) == got, ("後を消して印が変わった", ke, sg)
        for c in COLS:
            seen[c].add(got[c])
    assert all({"○", "×"} <= v for v in seen.values()), seen

    # 2. 1 pip ちょうど: j6 ひげ = 実体 は ×(短い時だけ ○)。同じ分に損切りと利確は負け
    flat = {k: v.copy() for k, v in m.items()}; ke = 1000
    d = _fake_m5(flat); last = int(np.searchsorted(d.end["M5"], flat["t"][ke], "right")) - 1
    inb = np.flatnonzero((flat["t"] < d.end["M5"][last]) & (flat["t"] >= d.end["M5"][last] - np.timedelta64(5, "m")))
    for wick, want in ((.009, "○"), (.010, "×"), (.011, "×")):
        flat["bo"][inb], flat["bc"][inb], flat["bl"][inb], flat["bh"][inb] = 130.0, 130.0, 130.0, 130.0
        flat["bc"][inb[-1]] = 130.01; flat["bh"][inb[-1]] = round(130.01 + wick, 3)
        assert _fake_signs(B, flat, ke, 1)["e2_j6"] == want, (wick, want)
    one = {k: v.copy() for k, v in m.items()}
    px = float(one["ao"][ke]); one["bh"][ke], one["bl"][ke] = px + .05, px - .05
    assert _sim(one, ke, 1, px - .01, px + .01)[0] == px - .01

    # 3. 作り物の足で取引を作り、本物の入口と同じ main_lines -> table -> judge を通す。R = pips ÷ 損切り幅
    res, scenes, e2 = [], [], []
    for i, (ke, sg) in enumerate(cases):
        px = float(m["ao" if sg > 0 else "bo"][ke]); stop, tp = round(px - sg * .01 * (1 + i % 5 * 3), 3), round(px + sg * .03 * (1 + i % 5 * 3), 3)
        out, _ = _sim(m, ke, sg, stop, tp); when = str(m["t"][ke])[:16]
        res.append({"id": f"SYN{i}", "向き": "買い" if sg > 0 else "売り", "入る時刻": when, "理由": "まだ" if out is None else "出た", "入る値段": f"{px:.3f}",
                    "出た値段": "" if out is None else f"{out:.3f}", "損切り": f"{stop:.3f}", "組": "重ね" if i == 7 else "主"})
        scenes.append({"id": f"SYN{i}", "形": "c_cf" if i == 8 else "e2", "組_合わせ": "重ね" if i == 7 else "主"})
        e2.append(dict(_fake_signs(B, m, ke, sg), id=f"SYN{i}", e2_status="入る", e2_t=when, e2_px=f"{px:.3f}"))
    res, scenes, e2 = (pd.DataFrame(x) for x in (res, scenes, e2))
    j5 = pd.DataFrame(dict(id=e2.id, 前の答え=e2.e2_j5, 新しい答え=e2.e2_j5))
    trades, marks = main_lines(res, scenes, e2, j5)
    swapped = j5.assign(新しい答え="×"); assert (main_lines(res, scenes, e2, swapped)[1].e2_j5 == "×").all()          # 直した答えを使う
    _must_stop(lambda: main_lines(res, scenes, e2, j5.assign(前の答え="古い")))
    real = pd.DataFrame({"id": ["R0001"]})                                # 門なしで本物の id は止まる
    for f_ in (lambda: table(real, real), lambda: main_lines(real, scenes, e2, j5)):
        _must_stop(f_)
    assert len(trades) == 58 and not {"SYN7", "SYN8"} & set(trades.id)
    r0 = res.set_index("id").loc[trades.id.iat[0]]; sg0 = 1 if r0["向き"] == "買い" else -1
    assert abs(trades.R.iat[0] - sg0 * (float(r0["出た値段"]) - float(r0["入る値段"])) / (sg0 * (float(r0["入る値段"]) - float(r0["損切り"])))) < 1e-9
    assert (judge(table(trades, marks), boot=500)["判断"] == UNDECIDED).all()          # 30 に足りない
    for col, val in (("e2_t", "2022-03-07T00:00"), ("e2_px", "1.000")):
        wrong = e2.copy(); wrong.loc[0, col] = val
        _must_stop(lambda: main_lines(res, scenes, wrong, j5))

    # 4. 手で出せる小さい表
    hand = pd.DataFrame(dict(id=["SYNa", "SYNb", "SYNc", "SYNd", "SYNe"], 入る時刻=["2022-03-01T01:00", "2022-03-01T02:00", "2023-01-31T23:59", "2023-02-01T00:00", "2023-03-01T00:00"],
                             pips=[20, -10, 0, 30, np.nan], R=[2, -1, 0, 3, np.nan]))
    hm = pd.DataFrame(dict(id=hand.id, **{c: ["○", "○", "×", "○", "○"] for c in COLS}))
    S = table(hand, hm).set_index(["列", "組", "年"])
    a = S.loc[("e2_j1", "○", "前の1年")]
    assert (a["回数"], a["勝ち"], a["負け"], a["勝率"], a["平均R"], a["pips"]) == (2, 1, 1, .5, .5, 10.0)
    assert S.loc[("e2_j1", "×", "前の1年"), "回数"] == 1 and S.loc[("e2_j1", "○", "後の1年"), "回数"] == 1          # 境目と「まだ」
    assert np.allclose(_holm([.01, .04, .03, 1, 1, 1]), [.06, .16, .15, 1, 1, 1])

    # 5. 値の列: 3 等分の境目は前の 1 年だけで決まる
    n = 900; tr, mk = _fake_tables(np.random.default_rng(3), n=n)
    mk["v"] = np.arange(n).astype(str)
    before = table(tr, mk, cols=("v",)).attrs["ej"].cuts["v"]
    late = (pd.to_datetime(tr["入る時刻"]) >= MID).values
    mk2 = mk.copy(); mk2.loc[late, "v"] = "99999"
    assert table(tr, mk2, cols=("v",)).attrs["ej"].cuts["v"] == before
    assert set(table(tr, mk, cols=("v",))["組"]) == set(TERCILES)

    # 6. 後の取引を変えても、前の 1 年の数は変わらない
    tr, mk = _fake_tables(np.random.default_rng(4))
    late = (pd.to_datetime(tr["入る時刻"]) >= MID).values
    tr2 = tr.copy(); tr2.loc[late, ["pips", "R"]] *= -7
    pick = lambda t: t[t["年"] == YEARS[0]].reset_index(drop=True)
    assert pick(table(tr, mk)).equals(pick(table(tr2, mk)))

    # 7. 差を仕込むと出る
    J = judge(table(*_fake_tables(np.random.default_rng(11), effect=("e2_j3", .6)))).set_index("列")
    assert J.loc["e2_j3", "判断"] == SEEN and J.loc["e2_j3", "差R"] > .3, J
    print("差を仕込んだ時(e2_j3 の ○ に +0.6R、作り物)"); print(J[["差R", "p", "ホルム", "判断"]].to_string())
    hits = sum(judge(table(*_fake_tables(np.random.default_rng([7, i]), effect=("e2_j3", .4))), boot=2000).set_index("列").loc["e2_j3", "判断"] == SEEN for i in range(20))
    print(f"+0.4R を仕込んだ 20 回のうち出た回: {hits}")

    # 8. 入口: 門を通らない・結果の表が無い時は止まる(門は偽物に差し替え、本物の表は見ない)
    _test_entry(res, scenes, e2)
    print("試験: 全部通った")


def _must_stop(f):
    try:
        f()
    except SystemExit:
        return
    raise AssertionError("止まらなかった")


def _test_entry(res, scenes, e2):
    global FOLDER, TAB
    import tempfile
    import types
    keep = (FOLDER, TAB, sys.modules.get("study_gate"), sys.modules.get("conditions_gate"), list(sys.path))
    calls = []

    def closed(folder):
        raise SystemExit("門")
    sg, cg = types.ModuleType("study_gate"), types.ModuleType("conditions_gate")
    sg.SYNTHETIC_ONLY = True
    try:
        with tempfile.TemporaryDirectory() as tmp:
            FOLDER = TAB = Path(tmp)
            sys.modules.update(study_gate=sg, conditions_gate=cg)
            ok = lambda folder: calls.append(1)
            for a, b in ((closed, ok), (ok, closed)):
                sg.require, cg.require = a, b
                _must_stop(run_real)
            sg.require = cg.require = ok
            _must_stop(run_real)                                          # 結果の表が無い
            res.to_csv(TAB / "ROYAL1_TRADES.csv.gz", index=False, compression="gzip")
            scenes.to_csv(TAB / "step_dw7_main.csv.gz", index=False, compression="gzip")
            e2.to_csv(TAB / "step_bj_e2.csv.gz", index=False, compression="gzip")
            pd.DataFrame(dict(id=e2.id, 前の答え=e2.e2_j5, 新しい答え=e2.e2_j5)).to_csv(TAB / J5, index=False, compression="gzip")
            BN.mark_counted(TAB)
            tab, J = run_real()
            assert list(J["列"]) == ["e2_j3", "e2_j4", "e2_j5", "e2_j6"] and set(tab["列"]) == set(COLS) and not _GATED
            res.assign(id="X" + res.id).to_csv(TAB / "ROYAL1_TRADES.csv.gz", index=False, compression="gzip")
            BN.mark_counted(TAB)
            _must_stop(run_real)                                          # 偽の門では作り物の id しか通さない
    finally:
        FOLDER, TAB = keep[0], keep[1]
        for name, mod in (("study_gate", keep[2]), ("conditions_gate", keep[3])):
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod
        sys.path[:] = keep[4]


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        test()
    elif len(sys.argv) == 4 and sys.argv[1] == "fp":
        print(fp(int(sys.argv[2]), int(sys.argv[3])))
    else:
        raise SystemExit("使い方: test / fp 開始 終了(本物の表は run_real() を数えるプログラムの後に呼ぶ)")
