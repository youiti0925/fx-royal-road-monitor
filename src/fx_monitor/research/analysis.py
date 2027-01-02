"""事前登録した分析 (計画 4.5・5)。結果を見てから変えない。"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from fx_monitor.research.exits import EXITS, PRIMARY_EXIT, SENS_EXITS, SIDE_EXITS
from fx_monitor.research.factor_registry import REGISTRY
from fx_monitor.research.params import TRIGGER_TFS
from fx_monitor.research.sim import CLOSED
from fx_monitor.research.splits import WEEKS_IN_SPLIT
from fx_monitor.research.stats import (BOOT_SEED, FDR_Q, MIN_CELL, N_BOOT, REF_CELL, bh_fdr,
                                       block_bootstrap_diff, block_bootstrap_slope, cell_stats)
from fx_monitor.research.table import join_row, parse_value, read_csv_gz, read_csv_gz_raw
from fx_monitor.research.triggers import KINDS

SUPPORT, NOT_SUPPORT, SHORT_N, UNMEASURABLE = "支持", "不支持", "件数不足", "測定不能"
SOURCES: tuple[str, ...] = ("REAL", "PLACEBO")
H3_PAIRS: tuple[tuple[str, str], ...] = (
    ("T3_REJECTION", "B1_TOUCH"), ("T2_BREAK_CONFIRM", "B2_BREAK"),
    ("T1_BREAK_RETEST", "B2_BREAK"))
H5_EXCLUDED: tuple[str, ...] = ("f_htf_ma_all",)
H5_COLUMNS: tuple[str, ...] = tuple(
    col for fd in REGISTRY if fd.test for col in fd.columns
    if not col.startswith("d_") and col not in H5_EXCLUDED and not col.startswith("f_ev_"))
_NAMES_JA: dict[str, str] = {col: fd.name_ja for fd in REGISTRY for col in fd.columns}
H8_ATTRS: tuple[tuple[str, str], ...] = (
    ("x_session", "セッション"), ("x_hour_utc", "時間帯 (UTC の時)"), ("x_vol_regime", "ボラの区分"),
    ("t_family", "水準の family"), ("side", "方向"), ("t_confirm_kind", "確認足の種類"),
    ("t_touches3", "タッチ 3 回以上"), ("t_break_body50", "ブレイク足の実体が半分以上"),
    ("t_cluster_origins", "同じ足の出どころの種類数"), ("t_stop_ge_5x_cost", "損切り幅がコストの 5 倍以上"))
SLOT_GS: tuple[int, ...] = (2, 3, 4, 5)


def _empty(v: object) -> bool:
    return v is None or v == ""


def main_rows(rows: Sequence[Mapping]) -> list[Mapping]:
    """主要統計に入れる行。これ以外の絞り込みを足さない。"""
    return [r for r in rows
            if _empty(r.get("dup_of")) and not r.get("overlap") and r.get("outcome") in CLOSED]


class _Split:
    """1 つの区分の表。結果の行は出口ごとに必要な時だけ辞書にする。"""

    def __init__(self, directory: Path) -> None:
        self.dir = Path(directory)
        _, self.triggers = read_csv_gz(self.dir / "triggers.csv.gz")
        self.by_id = {t["id"]: t for t in self.triggers}
        self.columns, rows = read_csv_gz_raw(self.dir / "outcomes.csv.gz")
        i_exit, i_cost = self.columns.index("exit_id"), self.columns.index("cost_tag")
        self.raw: dict[tuple[str, str], list[list[str]]] = {}
        for row in rows:
            self.raw.setdefault((row[i_exit], row[i_cost]), []).append(row)
        self._cache: dict[tuple[str, str], list[dict]] = {}

    def joined(self, exit_id: str, cost_tag: str = "x1") -> list[dict]:
        key = (exit_id, cost_tag)
        out = self._cache.get(key)
        if out is None:
            out = []
            for row in self.raw.get(key, []):
                res = {c: parse_value(v) for c, v in zip(self.columns, row)}
                out.append(join_row(self.by_id[res["trigger_id"]], res))
            if exit_id == PRIMARY_EXIT and cost_tag == "x1":
                self._cache[key] = out
        return out


def _arr(rows: Sequence[Mapping], key: str, dtype=np.float64) -> np.ndarray:
    return np.array([r[key] for r in rows], dtype=dtype)


def cell(rows: Sequence[Mapping], weeks: float) -> dict:
    return asdict(cell_stats(_arr(rows, "r"), _arr(rows, "pips"), _arr(rows, "t_close_k", np.int64),
                             _arr(rows, "week_id", np.int64), _arr(rows, "day_id", np.int64),
                             weeks_in_split=weeks))


def _fin(v: float) -> float | None:
    return float(v) if math.isfinite(v) else None


def diff_test(ones: Sequence[Mapping], zeros: Sequence[Mapping], weeks: float) -> dict:
    """2 群の期待値 (R) の差。日ブロック。どちらかが MIN_CELL 未満なら検定しない。"""
    out = {"n1": len(ones), "n0": len(zeros), "cell1": cell(ones, weeks),
           "cell0": cell(zeros, weeks), "diff": None, "lo": None, "hi": None, "p": None,
           "n_blocks": 0, "bh": None, "verdict": SHORT_N}
    if len(ones) < MIN_CELL or len(zeros) < MIN_CELL:
        return out
    rows = list(ones) + list(zeros)
    group = np.r_[np.ones(len(ones)), np.zeros(len(zeros))]
    diff, lo, hi, p, b = block_bootstrap_diff(_arr(rows, "r"), group, _arr(rows, "day_id", np.int64))
    out.update(diff=_fin(diff), lo=_fin(lo), hi=_fin(hi), p=_fin(p), n_blocks=b)
    out["verdict"] = UNMEASURABLE if out["p"] is None else NOT_SUPPORT
    return out


def apply_bh(results: Sequence[dict], effect: str = "diff", n_keys=("n1", "n0")) -> int:
    """族の中で BH。支持 = BH を通り、差が正で、比べる群が全部 REF_CELL 件以上。返り値 = 検定の数。"""
    for res, passed in zip(results, bh_fdr([r["p"] for r in results], FDR_Q)):
        res["bh"] = passed
        if res["p"] is None:
            continue
        big = all(res[k] >= REF_CELL for k in n_keys)
        res["verdict"] = SUPPORT if passed and big and res[effect] > 0 else NOT_SUPPORT
    return sum(1 for r in results if r["p"] is not None)


def factor_lift(rows: Sequence[Mapping], col: str, weeks: float) -> dict:
    ones = [r for r in rows if r.get(col) == 1]
    zeros = [r for r in rows if r.get(col) == 0]
    out = diff_test(ones, zeros, weeks)
    out["col"] = col
    out["name_ja"] = _NAMES_JA.get(col, col)
    out["none_rate"] = (len(rows) - len(ones) - len(zeros)) / len(rows) if rows else None
    if rows and not ones and not zeros:
        out["verdict"] = UNMEASURABLE
    return out


def funnel(state_dir: Path, exit_id: str) -> list[dict]:
    """state_dir は区分のフォルダ。"""
    return _funnel(_Split(state_dir), exit_id)


def _funnel(split: _Split, exit_id: str) -> list[dict]:
    out: dict[tuple, dict] = {}
    for r in split.joined(exit_id):
        key = (r["tf"], r["kind"], r["source"])
        row = out.setdefault(key, {"tf": key[0], "kind": key[1], "source": key[2], "total": 0,
                                   "dup": 0, "no_entry": 0, "unevaluable": 0, "no_data": 0,
                                   "closed": 0, "overlap": 0, "main": 0})
        row["total"] += 1
        if not _empty(r["dup_of"]):
            row["dup"] += 1
        elif r["outcome"] == "NO_ENTRY":
            row["no_entry"] += 1
        elif r["outcome"] == "UNEVALUABLE":
            row["unevaluable"] += 1
        elif r["outcome"] == "NO_DATA":
            row["no_data"] += 1
        else:
            row["closed"] += 1
            row["overlap" if r["overlap"] else "main"] += 1
    return [out[k] for k in sorted(out)]


def _uneval_rate(rows: Sequence[Mapping]) -> float | None:
    reps = [r for r in rows if _empty(r["dup_of"])]
    if not reps:
        return None
    return sum(1 for r in reps if r["outcome"] == "UNEVALUABLE") / len(reps)


def _real(rows: Sequence[Mapping]) -> list[Mapping]:
    return [r for r in main_rows(rows) if r["source"] == "REAL"]


def _cells(split: _Split, weeks: float) -> list[dict]:
    """(tf, kind) ごとの、主軸と隣の出口・コスト 3 通り。"""
    exits = (PRIMARY_EXIT,) + SIDE_EXITS
    out = {(tf, kind): {"tf": tf, "kind": kind, "exits": {}, "unevaluable_rate": {}}
           for tf in TRIGGER_TFS for kind in KINDS}
    for exit_id in exits:
        for tag in ("zero", "x1", "x2"):
            if tag != "x1" and exit_id not in SENS_EXITS:
                continue
            rows = split.joined(exit_id, tag)
            real = _real(rows)
            for (tf, kind), entry in out.items():
                sub = [r for r in real if r["tf"] == tf and r["kind"] == kind]
                entry["exits"].setdefault(exit_id, {})[tag] = cell(sub, weeks)
                if tag == "x1":
                    entry["unevaluable_rate"][exit_id] = _uneval_rate(
                        [r for r in rows if r["source"] == "REAL" and r["tf"] == tf
                         and r["kind"] == kind])
    return [out[k] for k in out]


def _read_baseline(directory: Path) -> list[dict]:
    with open(Path(directory) / "baseline.csv", encoding="utf-8", newline="") as f:
        return [{k: parse_value(v) for k, v in row.items()} for row in csv.DictReader(f)]


def _h1(baseline: Sequence[Mapping], cells: Sequence[Mapping]) -> list[dict]:
    base = {(b["tf"], b["kind"]): b for b in baseline
            if b["exit_id"] == PRIMARY_EXIT and b["kind"] != "ALL_BARS"}
    out = []
    for c in cells:
        b = base.get((c["tf"], c["kind"]), {})
        n = b.get("n_matched") or 0
        res = {"tf": c["tf"], "kind": c["kind"], "n": n, "n_unmatched": b.get("n_unmatched"),
               "real": c["exits"][PRIMARY_EXIT]["x1"], "bh": None, "p": None, "verdict": SHORT_N}
        for key in ("real_win_rate", "real_exp_r", "win_rate_mean", "exp_r_mean", "exp_r_lo",
                    "exp_r_hi", "diff_exp_r", "diff_exp_r_lo", "diff_exp_r_hi"):
            res[key] = b.get(key) if n >= MIN_CELL else None
        if n >= MIN_CELL:
            res["p"] = b.get("p_real_ge")
            res["verdict"] = NOT_SUPPORT if res["p"] is not None else UNMEASURABLE
        out.append(res)
    apply_bh(out, effect="diff_exp_r", n_keys=("n",))
    return out


def _h2(rows: Sequence[Mapping], weeks: float) -> list[dict]:
    main = main_rows(rows)
    out = []
    for tf in TRIGGER_TFS:
        for kind in KINDS:
            sub = [r for r in main if r["tf"] == tf and r["kind"] == kind]
            res = diff_test([r for r in sub if r["source"] == "REAL"],
                            [r for r in sub if r["source"] == "PLACEBO"], weeks)
            res.update(tf=tf, kind=kind)
            out.append(res)
    apply_bh(out)
    return out


def _h3(real: Sequence[Mapping], weeks: float) -> list[dict]:
    out = []
    for tf in TRIGGER_TFS:
        for a, b in H3_PAIRS:
            res = diff_test([r for r in real if r["tf"] == tf and r["kind"] == a],
                            [r for r in real if r["tf"] == tf and r["kind"] == b], weeks)
            res.update(tf=tf, a=a, b=b)
            out.append(res)
    apply_bh(out)
    return out


def _group_table(rows: Sequence[Mapping], col: str, weeks: float) -> list[dict]:
    return [{"g": g, "cell": cell([r for r in rows if r.get(col) == g], weeks)} for g in range(9)]


def _slope(rows: Sequence[Mapping], col: str, test: bool) -> dict:
    out = {"n": len(rows), "slope": None, "lo": None, "hi": None, "p": None, "bh": None,
           "verdict": SHORT_N}
    if len(rows) < MIN_CELL:
        return out
    slope, lo, hi, p, _b = block_bootstrap_slope(_arr(rows, col), _arr(rows, "r"),
                                                 _arr(rows, "day_id", np.int64))
    out.update(slope=_fin(slope), lo=_fin(lo), hi=_fin(hi), p=_fin(p) if test else None)
    out["verdict"] = UNMEASURABLE if out["slope"] is None else NOT_SUPPORT
    return out


def _h4(real: Sequence[Mapping], weeks: float) -> list[dict]:
    out = []
    for tf in TRIGGER_TFS:
        rows = [r for r in real if r["tf"] == tf]
        res = _slope(rows, "c_groups_tech", True)
        res.update(tf=tf, table=_group_table(rows, "c_groups_tech", weeks),
                   placebo=_slope(rows, "c_groups_placebo", False),
                   placebo_table=_group_table(rows, "c_groups_placebo", weeks))
        out.append(res)
    apply_bh(out, effect="slope", n_keys=("n",))
    return out


def factor_tests(rows: Sequence[Mapping], columns: Sequence[str], weeks: float,
                 tfs: Sequence[str] = TRIGGER_TFS) -> tuple[list[dict], int]:
    """列 × 時間足を 1 つの族として BH。"""
    out = []
    for tf in tfs:
        sub = [r for r in rows if r["tf"] == tf]
        for col in columns:
            res = factor_lift(sub, col, weeks)
            res["tf"] = tf
            out.append(res)
    return out, apply_bh(out)


def _placebo_col(col: str) -> str | None:
    if col == "f_lv_confl":
        return "f_lvp_confl"
    return "lvp_" + col[3:] if col.startswith("lv_") else None


def _h5(real: Sequence[Mapping], weeks: float) -> dict:
    rows, n_tests = factor_tests(real, H5_COLUMNS, weeks)
    for res in rows:
        other = _placebo_col(res["col"])
        if other is None:
            res["placebo"] = None
            continue
        sub = [r for r in real if r["tf"] == res["tf"]]
        twin = factor_lift(sub, other, weeks)
        res["placebo"] = {k: twin[k] for k in ("n1", "n0", "diff", "lo", "hi", "cell1", "cell0")}
    return {"rows": rows, "n_tests": n_tests}


def _h8(split: _Split, real: Sequence[Mapping], weeks: float) -> dict:
    tables = []
    for col, title in H8_ATTRS:
        rows = []
        for tf in TRIGGER_TFS:
            sub = [r for r in real if r["tf"] == tf]
            values = sorted({r.get(col) for r in sub if not _empty(r.get(col))})
            for v in values:
                rows.append({"tf": tf, "label": str(v),
                             "cell": cell([r for r in sub if r.get(col) == v], weeks)})
        tables.append({"title": title, "rows": rows})
    exit_rows = []
    for spec in EXITS:
        computed = spec.status == "COMPUTED"
        joined = split.joined(spec.exit_id) if computed else []
        for tf in TRIGGER_TFS:
            sub = [r for r in joined if r["tf"] == tf and r["source"] == "REAL"]
            exit_rows.append({"tf": tf, "label": spec.exit_id, "computed": computed,
                              "unevaluable_rate": _uneval_rate(sub),
                              "cell": cell(main_rows(sub), weeks) if computed else None})
    n = sum(len(t["rows"]) for t in tables) + sum(1 for r in exit_rows if r["computed"])
    return {"tables": tables, "exits": exit_rows, "n_comparisons": n}


def _dump(path: Path, data: object) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True,
                                     allow_nan=False) + "\n", encoding="utf-8")


def run_discovery(state_dir: Path) -> dict:
    directory = Path(state_dir) / "discovery"
    split = _Split(directory)
    weeks = WEEKS_IN_SPLIT["DISCOVERY"]
    rows = split.joined(PRIMARY_EXIT)
    real = _real(rows)
    cells = _cells(split, weeks)
    baseline = _read_baseline(directory)
    h6, h7 = [], []
    for tf in TRIGGER_TFS:
        sub = [r for r in real if r["tf"] == tf]
        for target, col in ((h6, "f_htf_ma_all"), (h7, "f_ev_clear60")):
            res = factor_lift(sub, col, weeks)
            res["tf"] = tf
            target.append(res)
    apply_bh(h6)
    apply_bh(h7)

    fac_cols = [c for fd in REGISTRY if fd.scope in ("BAR", "LEVEL") for c in fd.columns
                if c.startswith("f_") or (fd.test and c.startswith("lv_"))]
    all_none = [c for c in fac_cols if split.triggers
                and all(t.get(c) is None for t in split.triggers)]
    fib = {}
    for fam in ("FIBR", "FIBE"):
        known = [t[f"lv_{fam}_separable"] for t in split.triggers
                 if t.get(f"lv_{fam}_separable") is not None]
        fib[fam] = {"n": len(known), "not_separable": sum(1 for v in known if v == 0)}

    summary = {
        "split": "DISCOVERY", "weeks_in_split": weeks, "primary_exit": PRIMARY_EXIT,
        "n_days": len({r["day_id"] for r in real}), "n_weeks": len({r["week_id"] for r in real}),
        "funnel": _funnel(split, PRIMARY_EXIT),
        "cells": cells,
        "all_bars": [b for b in baseline if b["kind"] == "ALL_BARS"],
        "H1": _h1(baseline, cells),
        "H2": _h2(rows, weeks),
        "H3": _h3(real, weeks),
        "H4": _h4(real, weeks),
        "H5": _h5(real, weeks),
        "H6": h6,
        "H7": h7,
        "H8": _h8(split, real, weeks),
        "slot_a": {tf: {str(g): cell([r for r in real if r["tf"] == tf
                                      and r["c_groups_tech"] >= g], weeks) for g in SLOT_GS}
                   for tf in TRIGGER_TFS},
        "all_none_columns": all_none,
        "fib_separable": fib,
    }
    _dump(directory / "summary.json", summary)
    return summary


def _disc(c: Mapping) -> dict:
    return {k: c[k] for k in ("n", "win_rate", "breakeven", "exp_r", "exp_r_lo_w", "exp_r_hi_w")}


def _qualifies(c: Mapping) -> bool:
    return c["n"] >= REF_CELL and c["exp_r_lo_w"] is not None and c["exp_r_lo_w"] > 0


def _candidate(slot: str, desc: str, tf: str, kinds, filt, c: Mapping) -> dict:
    return {"slot": slot, "desc_ja": desc, "tf": tf, "kinds": kinds, "exit_id": PRIMARY_EXIT,
            "cost_tag": "x1", "filter": filt, "discovery": _disc(c)}


def select_candidates(summary: Mapping) -> list[dict]:
    """計画 5.5。最大 3 件。人は選ばない。同じ下限なら先に並ぶ方。"""
    out: list[dict] = []

    best = None
    for tf in TRIGGER_TFS:
        for g in SLOT_GS:
            c = summary["slot_a"].get(tf, {}).get(str(g))
            if c is not None and _qualifies(c):
                if best is None or c["exp_r_lo_w"] > best[2]["exp_r_lo_w"]:
                    best = (tf, g, c)
                break
    if best:
        tf, g, c = best
        out.append(_candidate("A", f"{tf}: 成立グループ数 (ファンダ以外) が {g} 以上", tf, "ALL",
                              {"col": "c_groups_tech", "op": ">=", "value": g}, c))

    passed = [r for r in summary["H5"]["rows"]
              if r["bh"] and r["n1"] >= REF_CELL and r["n0"] >= REF_CELL and r["lo"] is not None]
    if passed:
        top = max(passed, key=lambda r: r["lo"])
        if _qualifies(top["cell1"]):
            out.append(_candidate("B", f"{top['tf']}: {top['name_ja']} ({top['col']}) が成立",
                                  top["tf"], "ALL", {"col": top["col"], "op": "==", "value": 1},
                                  top["cell1"]))

    pool = [(c["tf"], c["kind"], c["exits"][PRIMARY_EXIT]["x1"]) for c in summary["cells"]]
    pool = [x for x in pool if _qualifies(x[2])]
    if pool:
        tf, kind, c = max(pool, key=lambda x: x[2]["exp_r_lo_w"])
        out.append(_candidate("C", f"{tf}: トリガ {kind}", tf, [kind], None, c))
    return out


def _matches(row: Mapping, cand: Mapping) -> bool:
    if row["tf"] != cand["tf"]:
        return False
    if cand["kinds"] != "ALL" and row["kind"] not in cand["kinds"]:
        return False
    filt = cand["filter"]
    if filt is None:
        return True
    v = row.get(filt["col"])
    if v is None:
        return False
    if filt["op"] == ">=":
        return v >= filt["value"]
    if filt["op"] == "==":
        return v == filt["value"]
    raise ValueError(f"使えない条件です: {filt['op']}")


def verdict_validation(c: Mapping) -> str:
    if c["n"] < MIN_CELL:
        return SHORT_N
    if c["exp_r_lo_d"] is not None and c["exp_r_lo_d"] > 0:
        return "検証期間でも正"
    if c["exp_r"] > 0:
        return "向きは同じ・未確定"
    return "再現せず"


def run_validation(state_dir: Path, candidates: Sequence[Mapping]) -> dict:
    directory = Path(state_dir) / "validation"
    split = _Split(directory)
    weeks = WEEKS_IN_SPLIT["VALIDATION"]
    results = []
    for cand in candidates:
        rows = _real(split.joined(cand["exit_id"], cand["cost_tag"]))
        c = cell([r for r in rows if _matches(r, cand)], weeks)
        results.append({"candidate": dict(cand), "cell": c, "verdict": verdict_validation(c)})
    summary = {"split": "VALIDATION", "weeks_in_split": weeks, "results": results}
    _dump(directory / "summary.json", summary)
    return summary


def plan_json() -> str:
    plan = {
        "data_split": "DISCOVERY だけで H1〜H8。VALIDATION は候補だけに 1 回",
        "primary": {"exit_id": PRIMARY_EXIT, "cost_tag": "x1", "statistic": "コスト後の期待値 (R)",
                    "rows": "代表のトリガ・重なりなし・損益が確定・本物の水準 (source == REAL)"},
        "interval": {"cell": "週ブロックと日ブロックのブートストラップ", "p_value": "日ブロック (両側)",
                     "n_boot": N_BOOT, "seed": BOOT_SEED},
        "thresholds": {"MIN_CELL": MIN_CELL, "REF_CELL": REF_CELL, "FDR_Q": FDR_Q,
                       "support": "BH を通り、比べる群が全部 REF_CELL 件以上 (向きが正)"},
        "hypotheses": [
            {"id": "H1", "test": "本物 − ランダム基準 (200 seed)、片側 p_real_ge", "family": 10},
            {"id": "H2", "test": "REAL − PLACEBO、日ブロックの両側 p", "family": 10},
            {"id": "H3", "test": "確認足・続き・リテストの差", "pairs": [list(p) for p in H3_PAIRS],
             "family": 6},
            {"id": "H4", "test": "r を c_groups_tech に回帰した傾き", "family": 2},
            {"id": "H5", "test": "成立 − 不成立", "columns": list(H5_COLUMNS),
             "family": "列の数 × 2 (件数不足を除いた実数を印字)"},
            {"id": "H6", "test": "f_htf_ma_all の 1 − 0", "family": 2},
            {"id": "H7", "test": "f_ev_clear60 の 1 − 0 (出典つきの表が無ければ測定不能)", "family": 2},
            {"id": "H8", "test": "探索 (p 値なし)", "columns": [c for c, _ in H8_ATTRS]},
        ],
        "comparisons": ["本物とプラセボ", "トリガとランダム基準", "コスト 0・1 倍・2 倍",
                        "主軸の出口と X_RR1・X_P5_5"],
        "candidate_rules": {
            "max": 3,
            "A": "時間足ごとに g を 2,3,4,5 の小さい方から: c_groups_tech>=g が 100 件以上かつ "
                 "期待値の週ブロック幅の下限>0 の最初の g。両方なら下限が大きい方",
            "B": "H5 で BH を通り両群 100 件以上の因子のうち差の下限が最大の 1 つ。"
                 "成立行が 100 件以上で期待値の下限>0 の時だけ",
            "C": "(種類, 時間足) のうち 100 件以上で期待値の下限が最大かつ>0",
        },
        "validation_verdicts": ["30 件未満: 件数不足", "日ブロック幅の下限>0: 検証期間でも正",
                                "期待値>0: 向きは同じ・未確定", "期待値<=0: 再現せず"],
    }
    return json.dumps(plan, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
