"""第 1 周の監査で見つかった問題の修正 (後から足した分析)。

事前登録した表 (summary.json) は書き換えない。直した値は audit.json に書き、報告に足す。
- H1: ランダム基準は「比べているトリガ自身の近く」だけを除く。候補の数が少ない区分は測定不能。
- 向きの因子: 片側 (売りか買い) でしか成立しない因子は測定不能。売り・買い別の差も出す。
- 期間の値動きと、この件数で見つけられる差の大きさ (MDE) を出す。
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
from pathlib import Path
from statistics import NormalDist
from typing import Callable, Mapping, Sequence

import numpy as np

from fx_monitor.research import params as P
from fx_monitor.research import report as R
from fx_monitor.research.analysis import (H5_COLUMNS, SHORT_N, UNMEASURABLE, _Split, _real,
                                          apply_bh, diff_test)
from fx_monitor.research.baseline import (BarOutcomeTable, _SIDES, bar_outcome_table,
                                          matched_candidates)
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.exits import PRIMARY_EXIT
from fx_monitor.research.params import TRIGGER_TFS
from fx_monitor.research.splits import WEEKS_IN_SPLIT
from fx_monitor.research.stats import FDR_Q, MIN_CELL
from fx_monitor.research.triggers import KINDS, Trigger, find_triggers

POOL_MIN_MEDIAN: int = 20
STOP_PIPS: float = 10.0  # 主軸の出口の 1R
POWER: float = 0.80
_SIDE_JA = {"LONG": "買い", "SHORT": "売り"}


# ---------------------------------------------------------------- H1

def own_candidates(ctx: ResearchContext, tf: str, real: Sequence[Trigger], tbl: BarOutcomeTable,
                   split_of: Callable[[int], str]) -> dict[str, np.ndarray]:
    """代表トリガの id -> 候補の足。除くのはそのトリガ自身の前後だけ。"""
    memo: dict[int, str] = {}

    def split_memo(t: int) -> str:
        v = memo.get(t)
        if v is None:
            v = memo[t] = split_of(t)
        return v

    out: dict[str, np.ndarray] = {}
    for t in real:
        if t.source == "REAL" and t.tf == tf and t.dup_of is None:
            out.update(matched_candidates(ctx, tf, [t], tbl, split_memo))
    return out


def measurable(median_pool: float, n_unmatched: int) -> bool:
    return median_pool >= POOL_MIN_MEDIAN and n_unmatched == 0


def pool_baseline(targets: Sequence[Trigger], cands: Mapping[str, np.ndarray],
                  real_r: Mapping[str, float], tbl: BarOutcomeTable, *,
                  n_seeds: int = P.BASELINE_SEEDS, seed0: int = P.BASELINE_SEED0) -> dict:
    """候補の足から seed ごとに 1 本ずつ引く (baseline_stats と同じ引き方)。"""
    targets = sorted(targets, key=lambda t: t.id)
    sizes = np.array([len(cands[t.id]) for t in targets], dtype=np.int64)
    matched = [t for t in targets if len(cands[t.id])]
    median = float(np.median(sizes)) if len(sizes) else 0.0
    out = {"n_real": len(targets), "n_matched": len(matched),
           "n_unmatched": len(targets) - len(matched), "pool_median": median,
           "pool_min": int(sizes.min()) if len(sizes) else 0,
           "measurable": bool(len(matched)) and measurable(median, len(targets) - len(matched))}
    for key in ("real_win_rate", "real_exp_r", "win_rate_mean", "exp_r_mean", "exp_r_lo",
                "exp_r_hi", "diff_exp_r", "diff_exp_r_lo", "diff_exp_r_hi", "p"):
        out[key] = None
    if not matched:
        return out
    pools = [cands[t.id] for t in matched]
    cols = np.array([_SIDES.index(t.side) for t in matched])
    mine = np.array([real_r[t.id] for t in matched], dtype=np.float64)
    win, exp_r = np.empty(n_seeds), np.empty(n_seeds)
    for s in range(n_seeds):
        rng = np.random.default_rng(seed0 + s)
        ks = np.array([pool[rng.integers(0, len(pool))] for pool in pools])
        r = tbl.r[ks, cols]
        win[s], exp_r[s] = np.mean(r > 0), np.mean(r)
    lo, hi = (float(x) for x in np.percentile(exp_r, [2.5, 97.5]))
    real_exp, mean = float(mine.mean()), float(exp_r.mean())
    out.update(real_win_rate=float(np.mean(mine > 0)), real_exp_r=real_exp,
               win_rate_mean=float(win.mean()), exp_r_mean=mean, exp_r_lo=lo, exp_r_hi=hi,
               diff_exp_r=real_exp - mean, diff_exp_r_lo=real_exp - hi, diff_exp_r_hi=real_exp - lo,
               p=(1 + int(np.sum(exp_r >= real_exp))) / (n_seeds + 1))
    return out


# ---------------------------------------------------------------- 向きの因子

def dir_columns() -> list[str]:
    return [c for c in H5_COLUMNS if c.startswith("f_")] + ["f_htf_ma_all"]


def true_sides(rows: Sequence[Mapping], col: str) -> set[str] | None:
    """向きの因子が成立した行の side の集合。向きの因子でなければ None。"""
    d_col = "d_" + col[2:]
    if not col.startswith("f_") or not any(d_col in r for r in rows):
        return None
    return {r["side"] for r in rows if r.get(col) == 1}


def side_confounded(rows: Sequence[Mapping], col: str) -> bool:
    """片側でしか成立しない (または d_ が一定) なら、因子の差は売り・買いの差と分けられない。"""
    sides = true_sides(rows, col)
    if sides is None:
        return False
    d_values = {r.get("d_" + col[2:]) for r in rows} - {None, ""}
    return len(sides) == 1 or len(d_values) == 1


def stratified_lift(rows: Sequence[Mapping], col: str, weeks: float) -> dict:
    """売り・買いの中だけで、成立 − 不成立。p 値は使わない。"""
    out = {}
    for side in ("LONG", "SHORT"):
        sub = [r for r in rows if r["side"] == side]
        res = diff_test([r for r in sub if r.get(col) == 1],
                        [r for r in sub if r.get(col) == 0], weeks)
        out[side] = {"n1": res["n1"], "n0": res["n0"], "diff": res["diff"], "lo": res["lo"],
                     "hi": res["hi"], "exp1": res["cell1"]["exp_r"], "exp0": res["cell0"]["exp_r"]}
    return out


# ---------------------------------------------------------------- MDE

def mde(se: float, alpha: float, power: float = POWER) -> float:
    """両側 alpha・検出力 power で見つけられる最小の差 (正規近似)。"""
    nd = NormalDist()
    return (nd.inv_cdf(1 - alpha / 2) + nd.inv_cdf(power)) * se


def family_mde(intervals: Sequence[tuple[float | None, float | None]]) -> dict | None:
    """95% 幅の一覧 (1 つの族の検定) -> MDE (中央値の SE)。"""
    ses = [(hi - lo) / (2 * 1.959964) for lo, hi in intervals if lo is not None and hi is not None]
    if not ses:
        return None
    se = float(np.median(ses))
    return {"m": len(ses), "single": mde(se, 0.05), "bh_first": mde(se, FDR_Q / len(ses))}


def mde_table(s: Mapping) -> dict:
    measured = {(r["tf"], r["kind"]) for r in s["H1"] if r["verdict"] not in (UNMEASURABLE, SHORT_N)}
    cells = [c["exits"][PRIMARY_EXIT]["x1"] for c in s["cells"] if (c["tf"], c["kind"]) in measured]
    families = {"H1": [(c["exp_r_lo_d"], c["exp_r_hi_d"]) for c in cells]}
    for name in ("H2", "H3", "H4", "H5", "H6", "H7"):
        rows = s[name]["rows"] if name == "H5" else s[name]
        families[name] = [(r["lo"], r["hi"]) for r in rows
                          if r["verdict"] not in (UNMEASURABLE, SHORT_N)]
    return {k: family_mde(v) for k, v in families.items()}


# ---------------------------------------------------------------- 計算

def compute_audit(ctx: ResearchContext, state_dir: Path,
                  split_of: Callable[[int], str]) -> dict:
    """state_dir/discovery の表と同じ足の ctx を渡す。audit.json を書いて返す。"""
    directory = Path(state_dir) / "discovery"
    split = _Split(directory)
    weeks = WEEKS_IN_SPLIT["DISCOVERY"]
    rows = _real(split.joined(PRIMARY_EXIT))
    real_r = {r["trigger_id"]: r["r"] for r in rows}

    h1 = []
    for tf in TRIGGER_TFS:
        real = [t for t in find_triggers(ctx, tf) if t.source == "REAL"]
        tbl = bar_outcome_table(ctx, tf, PRIMARY_EXIT)
        own = own_candidates(ctx, tf, real, tbl, split_of)
        for kind in KINDS:
            mine = [t for t in real if t.kind == kind]
            targets = [t for t in mine if t.dup_of is None and t.id in real_r]
            old = matched_candidates(ctx, tf, mine, tbl, split_of)
            h1.append({"tf": tf, "kind": kind,
                       "original": pool_baseline(targets, old, real_r, tbl),
                       "own": pool_baseline(targets, own, real_r, tbl)})

    factors = []
    for tf in TRIGGER_TFS:
        sub = [r for r in rows if r["tf"] == tf]
        for col in dir_columns():
            sides = true_sides(sub, col)
            if sides is None:
                continue
            factors.append({"tf": tf, "col": col, "confounded": side_confounded(sub, col),
                            "true_sides": sorted(sides), "by_side": stratified_lift(sub, col, weeks)})

    by_side = []
    for tf in TRIGGER_TFS:
        for side in ("LONG", "SHORT"):
            sub = [r["r"] for r in rows if r["tf"] == tf and r["side"] == side]
            by_side.append({"tf": tf, "side": side, "n": len(sub),
                            "win_rate": float(np.mean([x > 0 for x in sub])) if sub else None,
                            "exp_r": float(np.mean(sub)) if sub else None})

    m5 = ctx.store.tfs["M5"].bars
    use = np.flatnonzero([split_of(int(t)) == "DISCOVERY" for t in m5.t_close])
    first, last = float(m5.o[use[0]]), float(m5.c[use[-1]])
    market = {"first": first, "last": last, "pips": (last - first) / ctx.pip}

    audit = {"h1": h1, "factors": factors, "by_side": by_side, "market": market}
    (directory / "audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8")
    return audit


def adjust_summary(summary: Mapping, audit: Mapping) -> dict:
    """監査後の H1・H5・H6。元の summary は変えない。"""
    s = copy.deepcopy(dict(summary))
    own = {(b["tf"], b["kind"]): b["own"] for b in audit["h1"]}
    for row in s["H1"]:
        b = own[(row["tf"], row["kind"])]
        row.update(n=b["n_matched"], n_unmatched=b["n_unmatched"], bh=None, p=None)
        for key in ("real_win_rate", "real_exp_r", "win_rate_mean", "exp_r_mean", "exp_r_lo",
                    "exp_r_hi", "diff_exp_r", "diff_exp_r_lo", "diff_exp_r_hi"):
            row[key] = b[key]
        if row["n"] < MIN_CELL:
            row["verdict"] = SHORT_N
        elif not b["measurable"]:
            row["verdict"] = UNMEASURABLE
        else:
            row["p"], row["verdict"] = b["p"], "不支持"
    apply_bh(s["H1"], effect="diff_exp_r", n_keys=("n",))

    bad = {(f["tf"], f["col"]) for f in audit["factors"] if f["confounded"]}
    for family in (s["H5"]["rows"], s["H6"]):
        for row in family:
            if (row["tf"], row["col"]) in bad:
                row.update(diff=None, lo=None, hi=None, p=None, bh=None, verdict=UNMEASURABLE)
    s["H5"]["n_tests"] = apply_bh(s["H5"]["rows"])
    apply_bh(s["H6"])
    return s


# ---------------------------------------------------------------- 報告

def _trend_lines(audit: Mapping) -> list[str]:
    m = audit["market"]
    way = "下げ" if m["pips"] < 0 else "上げ"
    sides = "、".join(
        f"{b['tf']} {_SIDE_JA[b['side']]} {R._f(b['exp_r'], signed=True)}R"
        f"（{b['n']} 件、勝率 {R._pct(b['win_rate'])}）" for b in audit["by_side"])
    return [f"**注意: 発見期間は全体として 1 つの{way}相場です**（EUR/USD {m['first']:.4f} → "
            f"{m['last']:.4f}、{R._f(m['pips'], 0, True)} pips）。向きにそろえる因子は"
            f"「{way}相場で{'売る' if m['pips'] < 0 else '買う'}」ことと分けられません。"
            "上げと下げの両方を含むデータが無いと、上位足そろいの効き目は確かめられません。",
            f"売り・買い別の期待値（{PRIMARY_EXIT}）: {sides}。", ""]


def _mde_lines(table: Mapping) -> list[str]:
    singles = [v["single"] for k, v in table.items() if v is not None and k != "H4"]
    if not singles:
        return ["この件数では、見つけられる差の大きさを計算できません。", ""]
    x = min(singles)
    out = [f"**この件数では、1 回あたり約 {x:.2f}R（約 {x * STOP_PIPS:.1f} pips）より小さい差は、"
           "ほとんど見つけられません。「見つからなかった」は「無い」という意味ではありません。**", ""]
    h5 = table.get("H5")
    if h5 is not None:
        out += [f"因子（H5、{h5['m']} 個の検定）では、さらに大きく約 {h5['bh_first']:.2f}R 以上の差でないと、"
                "まず通りません。", ""]
    out += [
           f"見つけられる最小の差（検出力 {POWER:.0%}、族の中央値の幅から出した目安）:", ""]
    rows = []
    for name, v in table.items():
        if v is None:
            rows.append([name, "0", R._DASH, R._DASH])
            continue
        unit = "R/グループ" if name == "H4" else "R"
        rows.append([name, str(v["m"]), f"{v['single']:.2f} {unit}", f"{v['bh_first']:.2f} {unit}"])
    return out + R._table(("仮説の族", "検定の数", "1 つだけ調べる場合 (p<0.05)",
                           "族の BH の一番厳しい段"), rows)


def _stratified_section(audit: Mapping) -> list[str]:
    out = ["### 向きの因子を売り・買い別に見る（監査で追加。p 値なしの探索）", "",
           "同じ向きの中だけで「成立 − 不成立」の期待値(R)を出します。片側でしか成立しない因子は"
           "測定不能です。", ""]
    rows = []
    for f in audit["factors"]:
        row = [f["col"], f["tf"]]
        for side in ("LONG", "SHORT"):
            x = f["by_side"][side]
            short = x["diff"] is None
            row += [f"{x['n1']} / {x['n0']}",
                    SHORT_N if short else f"{R._f(x['exp1'], signed=True)} / "
                                          f"{R._f(x['exp0'], signed=True)}",
                    SHORT_N if short else
                    f"{R._f(x['diff'], signed=True)}（{R._range(x['lo'], x['hi'])}）"]
        row.append(UNMEASURABLE if f["confounded"] else "")
        rows.append(row)
    head = ("列", "時間足")
    for side in ("買い", "売り"):
        head += (f"{side}: 件数 成立/不成立", f"{side}: 期待値 成立/不成立", f"{side}: 差（日の幅）")
    return out + R._table(head + ("全体の差の扱い",), rows)


def _conclusions(s: Mapping) -> dict[str, str]:
    return {k: R._verdicts(s[k]["rows"] if k == "H5" else s[k])
            for k in ("H1", "H2", "H3", "H4", "H5", "H6", "H7")}


def _fix_section(before: Mapping, after: Mapping, audit: Mapping) -> list[str]:
    n_bad = sum(f["confounded"] for f in audit["factors"])
    out = [
        "これは結果を見た後の修正です。事前登録した元の値（summary.json・baseline.csv）は残しています。"
        "候補の規則は H1 と H7 を使いません。第 2 節の成績の数字は変わっていません。", "",
        "1. H1 のランダム基準が公平でなかった（同じ種類の全部のトリガの前後を除いたので、"
        "候補の足がほとんど残らない区分があった）。→ 比べるトリガ自身の前後 "
        f"{P.BASELINE_EXCLUDE_RADIUS} 本だけを除く。候補の数の中央値が {POOL_MIN_MEDIAN} 未満、"
        "または比べられない行がある区分は測定不能。元の M15 の B1_TOUCH と B2_BREAK の行は、"
        "どちらの証拠にもしない。",
        "2. 発見期間が 1 つの下げ相場だと書いていなかった。→ 第 0・6・7 節に明記。売り・買い別の表を追加。"
        f"片側でしか成立しない向きの因子（因子×時間足で {n_bad} 個）は測定不能。",
        "3. 「見つからなかった」がどの大きさの差までの話か書いていなかった。→ 第 0 節に MDE を追加。",
        "", "### H1 の変化（主軸の出口。差は本物 − 基準、単位 R）", ""]
    after_h1 = {(r["tf"], r["kind"]): r for r in after["H1"]}
    rows = []
    for b in audit["h1"]:
        row = [b["tf"], b["kind"]]
        for x in (b["original"], b["own"]):
            row += [f"{x['pool_median']:.0f}", str(x["n_unmatched"]), str(x["n_matched"]),
                    R._f(x["real_exp_r"], signed=True), R._f(x["exp_r_mean"], signed=True),
                    R._f(x["diff_exp_r"], signed=True), R._p(x["p"]),
                    "可" if x["measurable"] else UNMEASURABLE]
        rows.append(row + [after_h1[(b["tf"], b["kind"])]["verdict"]])
    head = ("時間足", "トリガ")
    for name in ("前", "後"):
        head += tuple(f"{name}: {h}" for h in ("候補の中央値", "比べられない", "件数", "本物", "基準",
                                               "差", "p", "扱い"))
    out += R._table(head + ("後の結論",), rows)
    out += ["### 結論の行の変化", ""]
    old, new = _conclusions(before), _conclusions(after)
    out += R._table(("仮説", "前", "後"), [[k, old[k], new[k]] for k in old])
    return out


def _insert_after(lines: list[str], head: str, body: Sequence[str], skip: int = 0) -> None:
    i = lines.index(head) + 1 + skip
    lines[i:i] = list(body)


def render_audited(state_dir: Path) -> str:
    """元の報告の作り方を使い、監査後の値と注意書きを足す。"""
    state_dir = Path(state_dir)
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    before = load(state_dir / "discovery" / "summary.json")
    audit = load(state_dir / "discovery" / "audit.json")
    after = adjust_summary(before, audit)
    with tempfile.TemporaryDirectory() as tmp:
        copy_dir = Path(tmp) / "state"
        shutil.copytree(state_dir, copy_dir, ignore=shutil.ignore_patterns("*.csv.gz"))
        (copy_dir / "discovery" / "summary.json").write_text(
            json.dumps(after, ensure_ascii=False), encoding="utf-8")
        lines = R.render_report(copy_dir).rstrip("\n").split("\n")

    trend = _trend_lines(audit)
    _insert_after(lines, "### 見つかったこと／見つからなかったこと",
                  _mde_lines(mde_table(after)) + trend)
    _insert_after(lines, "### H1: ランダム基準との差（同じ時間帯・同じ方向、200 seed）",
                  ["", "監査後の基準です（除くのは比べるトリガ自身の前後だけ）。候補の数と元の値は"
                       "第 11 節にあります。"])
    _insert_after(lines, "## 6. 因子ごとの上乗せ", trend, skip=2)
    _insert_after(lines, "## 7. 探索の表（p 値なし）", trend, skip=2)
    i = next(k for k, x in enumerate(lines) if x.startswith("## 7. "))
    lines[i:i] = _stratified_section(audit) + [""]
    lines += [""] + R._section("11. 監査で見つかった問題と修正", _fix_section(before, after, audit))
    return "\n".join(lines).rstrip() + "\n"
