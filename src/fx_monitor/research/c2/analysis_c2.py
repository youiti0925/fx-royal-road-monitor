"""事前登録した第 2 周の分析 (CYCLE2_PLAN 3.4・3.7)。結果を見てから変えない。

「主要行」は research.analysis.main_rows と同じ条件。まとめた行の集まり (F4〜F8・関門・候補 A) には
LEGACY_VOTE を入れない (基準のトリガで、採用候補にしない。C2-42)。
"""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Callable, Mapping, Sequence

import numpy as np

from fx_monitor.research import stats
from fx_monitor.research.analysis import _funnel, _uneval_rate, main_rows
from fx_monitor.research.c2 import stats_c2 as S
from fx_monitor.research.c2.concentration import concentration
from fx_monitor.research.c2.exits_c2 import SENS_EXITS, exits_for
from fx_monitor.research.c2.gate_effect import gate_table
from fx_monitor.research.c2.params_c2 import ALL_KINDS, LINE_KINDS
from fx_monitor.research.c2.profiles import SWAP_SENS_PIPS_PER_NIGHT, Profile
from fx_monitor.research.c2.provenance import (
    append_jsonl_once,
    load_run,
    stamp,
    write_manifest,
    Provenance,
)
from fx_monitor.research.c2.registry_c2 import (
    C1_NOT_TESTED_IN_H1,
    REGISTRY_C2,
    TESTED_IN,
)
from fx_monitor.research.c2.table_c2 import TABLE_FILES_C2, baseline_from_csv
from fx_monitor.research.factor_registry import REGISTRY
from fx_monitor.research.table import parse_value, read_csv_gz_raw
from fx_monitor.research.triggers import KINDS

SUPPORT, NOT_SUPPORT, SHORT_N, UNMEASURABLE = "支持", "不支持", "件数不足", "測定不能"
POSITIVE, SAME_DIR, NOT_REPRODUCED = "検証期間でも正", "向きは同じ・未確定", "再現せず"
FAMILY_IDS: tuple[str, ...] = tuple(f"F{i}" for i in range(1, 9))
F2_KINDS: tuple[str, ...] = KINDS + LINE_KINDS + ("CV_BREAK",)
F3_PAIRS: tuple[tuple[str, str], ...] = (
    ("T3_REJECTION", "B1_TOUCH"), ("T2_BREAK_CONFIRM", "B2_BREAK"),
    ("T1_BREAK_RETEST", "B2_BREAK"), ("LT3_REJECTION", "LB1_TOUCH"),
    ("LT2_BREAK_CONFIRM", "LB2_BREAK"), ("LT1_BREAK_RETEST", "LB2_BREAK"))
F6_REGIMES: tuple[str, ...] = ("PRE_2H", "POST_2H", "POST_DAY", "EVENT_DAY_PRE")
SESSIONS: tuple[str, ...] = ("TOKYO", "LONDON", "OVERLAP", "NY", "OFF")
SLOT_GS: tuple[int, ...] = (2, 3, 4, 5)
LEGACY = "LEGACY_VOTE"
_NAMES_JA: dict[str, str] = {col: fd.name_ja for fd in REGISTRY + REGISTRY_C2
                             for col in fd.columns}
_PLACEBO_COL = {"f_ln_near_behind": "f_lnp_near_behind", "f_ln_near_ahead": "f_lnp_near_ahead",
                "f_lv_confl": "f_lvp_confl", "f_lnh_near_behind": None}


class ValidationAlreadyRun(RuntimeError):
    pass


def main_rows_c2(rows: Sequence[Mapping]) -> list[Mapping]:
    return main_rows(rows)


def f7_columns(profile: Profile) -> list[str]:
    c1 = [c for fd in REGISTRY if fd.test for c in fd.columns if c.startswith("f_")]
    if profile.profile_id == "P_H1":
        c1 = [c for c in c1 if c not in C1_NOT_TESTED_IN_H1]
    c2 = [fd.columns[0] for fd in REGISTRY_C2
          if fd.test and profile.profile_id in TESTED_IN[fd.columns[0]]]
    return c1 + c2


def _wanted(col: str) -> bool:
    """分析で読むトリガの列 (メモリを抑えるため)。"""
    return not (col.startswith(("d_", "lv_", "lvp_", "grp_"))
                or (col.startswith("x_") and col not in
                    ("x_session", "x_hour_utc", "x_ev2_cov_s", "x_ev2_regime")))


class _Tables:
    """1 つの区分の表。作る時に出どころを検査する。"""

    def __init__(self, directory: Path, profile: Profile, split: str) -> None:
        self.primary = profile.primary_exit
        self.dir = Path(directory)
        self.manifest = load_run(self.dir, profile_id=profile.profile_id, split=split)
        columns, rows = read_csv_gz_raw(self.dir / "triggers.csv.gz")
        keep = [(i, c) for i, c in enumerate(columns) if _wanted(c)]
        self.triggers = [{c: parse_value(row[i]) for i, c in keep} for row in rows]
        del rows
        self.by_id = {t["id"]: t for t in self.triggers}
        self.columns, raw = read_csv_gz_raw(self.dir / "outcomes.csv.gz")
        i_exit, i_cost = self.columns.index("exit_id"), self.columns.index("cost_tag")
        self.raw: dict[tuple[str, str], list[list[str]]] = {}
        for row in raw:
            self.raw.setdefault((row[i_exit], row[i_cost]), []).append(row)
        self._cache: dict[tuple[str, str], list] = {}

    def joined(self, exit_id: str, cost_tag: str = "x1") -> list:
        key = (exit_id, cost_tag)
        out = self._cache.get(key)
        if out is None:
            out = []
            for row in self.raw.get(key, []):
                res = {c: parse_value(v) for c, v in zip(self.columns, row)}
                res["exit_stop"] = res.pop("stop")
                out.append({**self.by_id[res["trigger_id"]], **res})
            if exit_id == self.primary and cost_tag in ("x1", "x2"):
                self._cache[key] = out
        return out

    def prov(self) -> Provenance:
        d = dict(self.manifest["_provenance"])
        d["inputs"] = tuple(tuple(x) for x in d["inputs"])
        return Provenance(**d)


def _arr(rows: Sequence[Mapping], key: str, dtype=np.float64) -> np.ndarray:
    return np.array([r[key] for r in rows], dtype=dtype)


def _swap_r(rows: Sequence[Mapping]) -> float:
    cost = [(r["nights_held"] or 0) * SWAP_SENS_PIPS_PER_NIGHT / r["risk_pips"] for r in rows]
    return float(np.mean(_arr(rows, "r") - np.array(cost)))


def full_cell(rows: Sequence[Mapping], x2_rows: Sequence[Mapping] | None, profile: Profile) -> dict:
    """1 つのセル: 件数・勝率・区間・偏り・コスト 2 倍・スワップの感度。"""
    r = _arr(rows, "r")
    block_a, block_b = _arr(rows, "block_a", np.int64), _arr(rows, "block_b", np.int64)
    out = asdict(S.cell2(r, _arr(rows, "pips"), block_a, block_b))
    out.update(warnings=[], exp_r_x2=None, exp_r_swap=None)
    if out["flag"] == "INSUFFICIENT":
        return out
    axes = {"block_a": block_a, "block_b": block_b,
            "session": np.array([str(x.get("x_session")) for x in rows])}
    out["warnings"] = [asdict(w) for w in concentration(r, axes)]
    if x2_rows:
        out["exp_r_x2"] = float(np.mean(_arr(x2_rows, "r")))
    if profile.profile_id == "P_H1":
        out["exp_r_swap"] = _swap_r(rows)
    return out


Pred = Callable[[Mapping], bool]


class _Frame:
    """1 つの時間足の主要行 (主軸の出口、x1 と x2)。"""

    def __init__(self, profile: Profile, real: Sequence[Mapping], real_x2: Sequence[Mapping]):
        self.profile = profile
        self.rows = list(real)
        self.x2 = list(real_x2)

    def cell(self, pred: Pred) -> dict:
        return full_cell([r for r in self.rows if pred(r)], [r for r in self.x2 if pred(r)],
                         self.profile)


def _diff_row(rows1: Sequence[Mapping], rows0: Sequence[Mapping]) -> dict:
    rows = list(rows1) + list(rows0)
    group = np.r_[np.ones(len(rows1)), np.zeros(len(rows0))]
    d = S.diff2(_arr(rows, "r"), group, _arr(rows, "block_a", np.int64),
                _arr(rows, "block_b", np.int64))
    return {"diff": d["diff"] if d["n1"] >= S.MIN_CELL and d["n0"] >= S.MIN_CELL else None,
            "lo_a": d["lo_a"], "hi_a": d["hi_a"], "p": d["p_a"], "lo_b": d["lo_b"],
            "hi_b": d["hi_b"], "n1": d["n1"], "n0": d["n0"]}


def _lift_row(rows: Sequence[Mapping], col: str) -> dict:
    flag = np.array([-1 if r.get(col) not in (0, 1) else r[col] for r in rows])
    side = np.array([r["side"] for r in rows])
    res = S.stratified_lift(_arr(rows, "r"), flag, side, _arr(rows, "block_a", np.int64),
                            _arr(rows, "block_b", np.int64))
    return {"diff": res["lift"], "lo_a": res["lo_a"], "hi_a": res["hi_a"], "p": res["p_a"],
            "lo_b": res["lo_b"], "hi_b": res["hi_b"], "n1": int(np.sum(flag == 1)),
            "n0": int(np.sum(flag == 0)), "lift_long": res["lift_long"],
            "lift_short": res["lift_short"], "sign_agree": res["sign_agree"],
            "single_side": res["single_side"]}


def finish_family(rows: list[dict], *, effect: str = "diff", n_keys=("n1", "n0")) -> dict:
    """族の中で BH。支持 = BH を通り、差が正で、比べる群が全部 100 件以上。MDE も出す。"""
    for res in rows:
        if res.get("status") == "UNMEASURABLE":
            res["p"] = None
    passed = stats.bh_fdr([r["p"] for r in rows], S.FDR_Q)
    tested = []
    for res, ok in zip(rows, passed):
        res["bh"] = ok
        if res["p"] is None:
            small = any((res.get(k) or 0) < S.MIN_CELL for k in n_keys)
            res["verdict"] = (UNMEASURABLE if res.get("status") == "UNMEASURABLE" or not small
                              else SHORT_N)
            continue
        tested.append(res)
        big = all(res[k] >= S.REF_CELL for k in n_keys)
        value = res[effect]
        res["verdict"] = SUPPORT if ok and big and value is not None and value > 0 else NOT_SUPPORT
    return {"rows": rows, "m": len(tested),
            "n_supported": sum(1 for r in rows if r["verdict"] == SUPPORT),
            "mde": S.family_mde([(r["lo_a"], r["hi_a"]) for r in tested])}


def _f1(profile: Profile, baseline: Sequence[Mapping]) -> dict:
    rows = []
    for b in baseline:
        if b["kind"] == "ALL_BARS":
            continue
        rows.append({**b, "name": f"{b['kind']}|{b['tf']}|{b['exit_id']}",
                     "p": b["p_real_ge"], "n1": b["n_real"]})
    return finish_family(rows, n_keys=("n1",))


def _f2(profile: Profile, mains: Mapping[str, list]) -> dict:
    rows = []
    for tf in profile.trigger_tfs:
        for kind in F2_KINDS:
            sub = [r for r in mains[tf] if r["kind"] == kind]
            one = [r for r in sub if r["source"] == "REAL"]
            zero = [r for r in sub if r["source"] == "PLACEBO"]
            rows.append({"tf": tf, "kind": kind, "name": f"{kind}|{tf}",
                         **_diff_row(one, zero), "cell1": full_cell(one, None, profile),
                         "cell0": full_cell(zero, None, profile)})
    return finish_family(rows)


def _f3(profile: Profile, frames: Mapping[str, _Frame]) -> dict:
    tests: list[tuple[str, Pred, Pred]] = [
        (f"{a} − {b}", lambda r, a=a: r["kind"] == a, lambda r, b=b: r["kind"] == b)
        for a, b in F3_PAIRS]
    for label, col, one, zero in (("PN_BREAK pn_break_thr 1 − 0", "pn_break_thr", 1, 0),
                                  ("PN_BREAK pn_late 0 − 1", "pn_late", 0, 1)):
        tests.append((label,
                      lambda r, c=col, v=one: r["kind"] == "PN_BREAK" and r.get(c) == v,
                      lambda r, c=col, v=zero: r["kind"] == "PN_BREAK" and r.get(c) == v))
    rows = []
    for tf in profile.trigger_tfs:
        f = frames[tf]
        for label, one, zero in tests:
            rows.append({"tf": tf, "label": label, "name": f"{label}|{tf}",
                         **_diff_row([r for r in f.rows if one(r)],
                                     [r for r in f.rows if zero(r)]),
                         "cell1": f.cell(one), "cell0": f.cell(zero)})
    return finish_family(rows)


def _slope(rows: Sequence[Mapping], col: str) -> dict:
    out = {"n": len(rows), "slope": None, "lo_a": None, "hi_a": None, "p": None}
    if len(rows) < S.MIN_CELL:
        return out
    slope, lo, hi, p, _b = stats.block_bootstrap_slope(
        _arr(rows, col), _arr(rows, "r"), _arr(rows, "block_a", np.int64), n_boot=S.N_BOOT,
        seed=S.BOOT_SEED)
    out.update(slope=S._num(slope), lo_a=S._num(lo), hi_a=S._num(hi), p=S._num(p))
    return out


def _f4(profile: Profile, frames: Mapping[str, _Frame], placebo: Mapping[str, list]) -> dict:
    rows = []
    for tf in profile.trigger_tfs:
        res = _slope(frames[tf].rows, "c2_groups_tech")
        fake = _slope(placebo[tf], "c2_groups_placebo")
        above = (None if res["lo_a"] is None or fake["slope"] is None
                 else int(res["lo_a"] > fake["slope"]))
        rows.append({"tf": tf, "name": f"c2_groups_tech|{tf}", **res,
                     "slope_placebo": fake["slope"], "n_placebo": fake["n"],
                     "lo_above_placebo": above,
                     "table": [{"g": g, "cell": frames[tf].cell(
                         lambda r, g=g: r.get("c2_groups_tech") == g)} for g in range(10)
                         if any(r.get("c2_groups_tech") == g for r in frames[tf].rows)]})
    return finish_family(rows, effect="slope", n_keys=("n",))


def _factor_row(frame: _Frame, tf: str, col: str, base: Pred = lambda r: True) -> dict:
    sub = [r for r in frame.rows if base(r)]
    row = {"tf": tf, "col": col, "name": f"{col}|{tf}", "name_ja": _NAMES_JA.get(col, col),
           **_lift_row(sub, col),
           "cell1": frame.cell(lambda r: base(r) and r.get(col) == 1),
           "cell0": frame.cell(lambda r: base(r) and r.get(col) == 0),
           "none_rate": (sum(1 for r in sub if r.get(col) not in (0, 1)) / len(sub)) if sub else None,
           "filters": [{"col": col, "op": "==", "value": 1}]}
    twin = _PLACEBO_COL.get(col)
    row["placebo_diff"] = _lift_row(sub, twin)["diff"] if twin else None
    return row


def _f5(profile: Profile, frames: Mapping[str, _Frame]) -> dict:
    cols = ["f_htf2_all", "f_htf2_none"] + [f"f_ma_side_{h.lower()}" for h in profile.htf_tfs]
    rows = [_factor_row(frames[tf], tf, col) for tf in profile.trigger_tfs for col in cols]
    out = finish_family(rows)
    out["slope_c_htf2_n"] = {
        tf: _slope([r for r in frames[tf].rows if r.get("c_htf2_known") == 3], "c_htf2_n")
        for tf in profile.trigger_tfs}
    return out


def _covered(r: Mapping) -> bool:
    return r.get("x_ev2_cov_s") == 1


def _f6(profile: Profile, frames: Mapping[str, _Frame]) -> dict:
    rows = []
    for tf in profile.trigger_tfs:
        f = frames[tf]
        row = _factor_row(f, tf, "f_ev2_s_clear", _covered)
        row.update(label="f_ev2_s_clear 1 − 0",
                   filters=[{"col": "x_ev2_cov_s", "op": "==", "value": 1}] + row["filters"])
        rows.append(row)
        first = len(rows) - 1
        for regime in F6_REGIMES:
            one: Pred = lambda r, v=regime: _covered(r) and r.get("x_ev2_regime") == v
            zero: Pred = lambda r: _covered(r) and r.get("x_ev2_regime") == "CLEAR"
            rows.append({"tf": tf, "col": "x_ev2_regime", "label": f"{regime} − CLEAR",
                         "name": f"{regime}|{tf}", "name_ja": f"局面 {regime}",
                         **_diff_row([r for r in f.rows if one(r)],
                                     [r for r in f.rows if zero(r)]),
                         "cell1": f.cell(one), "cell0": f.cell(zero),
                         "filters": [{"col": "x_ev2_cov_s", "op": "==", "value": 1},
                                     {"col": "x_ev2_regime", "op": "==", "value": regime}]})
        if not any(_covered(r) for r in f.rows):  # 範囲内の行が 1 つも無ければ測れない
            for res in rows[first:]:
                res["status"] = "UNMEASURABLE"
    out = finish_family(rows)
    covered = {tf: sum(1 for r in frames[tf].rows if _covered(r)) / len(frames[tf].rows)
               if frames[tf].rows else None for tf in profile.trigger_tfs}
    out["covered_share"] = covered
    return out


def _f7(profile: Profile, frames: Mapping[str, _Frame]) -> dict:
    rows = [_factor_row(frames[tf], tf, col)
            for tf in profile.trigger_tfs for col in f7_columns(profile)]
    out = finish_family(rows)
    out["rows"] = S.sort_lifts(out["rows"])
    return out


def _f8(profile: Profile, frames: Mapping[str, _Frame]) -> dict:
    rows = []
    for tf in profile.trigger_tfs:
        f = frames[tf]
        for session in SESSIONS:
            one: Pred = lambda r, v=session: r.get("x_session") == v
            zero: Pred = lambda r, v=session: r.get("x_session") not in (None, v)
            rows.append({"tf": tf, "session": session, "name": f"{session}|{tf}",
                         **_diff_row([r for r in f.rows if one(r)],
                                     [r for r in f.rows if zero(r)]),
                         "cell1": f.cell(one), "cell0": f.cell(zero)})
    return finish_family(rows)


def _exploratory(profile: Profile, tables: _Tables, frames: Mapping[str, _Frame],
                 legacy: Mapping[str, list]) -> dict:
    primary = profile.primary_exit
    sens = SENS_EXITS[profile.profile_id]
    exits, costs, hold, old = [], [], [], []
    for spec in exits_for(profile.profile_id):
        if spec.status != "COMPUTED":
            continue
        real = [r for r in main_rows(tables.joined(spec.exit_id)) if r["source"] == "REAL"]
        for tf in profile.trigger_tfs:
            sub = [r for r in real if r["tf"] == tf and r["kind"] != LEGACY]
            exits.append({"tf": tf, "exit_id": spec.exit_id,
                          "cell": full_cell(sub, None, profile)})
    for exit_id in sens:
        for tag in ("zero", "x1", "x2"):
            real = [r for r in main_rows(tables.joined(exit_id, tag)) if r["source"] == "REAL"]
            for tf in profile.trigger_tfs:
                for kind in ALL_KINDS:
                    sub = [r for r in real if r["tf"] == tf and r["kind"] == kind]
                    costs.append({"tf": tf, "kind": kind, "exit_id": exit_id, "cost_tag": tag,
                                  "n": len(sub),
                                  "exp_r": float(np.mean(_arr(sub, "r")))
                                  if len(sub) >= S.MIN_CELL else None})
    old_exits = [e for e in ("X_HA20_30", primary)
                 if any(s.exit_id == e for s in exits_for(profile.profile_id))]
    for exit_id in old_exits:
        for tag in ("zero", "x1", "x2"):
            if (exit_id, tag) not in tables.raw:
                continue
            real = [r for r in main_rows(tables.joined(exit_id, tag))
                    if r["source"] == "REAL" and r["kind"] == LEGACY]
            for tf in profile.trigger_tfs:
                old.append({"tf": tf, "exit_id": exit_id, "cost_tag": tag,
                            "cell": full_cell([r for r in real if r["tf"] == tf], None, profile)})
    hours, r8 = [], []
    for tf in profile.trigger_tfs:
        rows = frames[tf].rows
        for hour in range(24):
            sub = [r for r in rows if r.get("x_hour_utc") == hour]
            if sub:
                hours.append({"tf": tf, "hour": hour, "cell": full_cell(sub, None, profile)})
        # R6: NY の時間は弱いか。R8: 損切りと利確で保有時間が違うか (どちらも表示だけ)
        hold.append({"tf": tf, **_diff_row([r for r in rows if r.get("x_session") == "NY"],
                                           [r for r in rows if r.get("x_session") != "NY"])})
        entry = {"tf": tf}
        for name in ("TARGET", "STOP"):
            sub = [r["bars_held"] for r in rows if r["outcome"] == name]
            entry[name] = {"n": len(sub), "mean_bars": float(np.mean(sub)) if sub else None,
                           "median_bars": float(np.median(sub)) if sub else None}
        r8.append(entry)
    out = {"exits": exits, "costs": costs, "legacy_vote": old, "hours": hours, "R6": hold,
           "R8": r8}
    out["legacy_gates"] = {
        tf: [asdict(g) for g in gate_table(legacy[tf], _arr(legacy[tf], "block_a", np.int64))]
        for tf in profile.trigger_tfs}
    return out


def _concentration_all(frames: Mapping[str, _Frame]) -> dict:
    out = {}
    for tf, f in frames.items():
        axes = {"block_a": _arr(f.rows, "block_a", np.int64),
                "block_b": _arr(f.rows, "block_b", np.int64),
                "session": np.array([str(r.get("x_session")) for r in f.rows])}
        out[tf] = [asdict(w) for w in concentration(_arr(f.rows, "r"), axes)]
    return out


def _read_baseline(directory: Path) -> list[dict]:
    with open(Path(directory) / "baseline_fair.csv", encoding="utf-8", newline="") as f:
        return baseline_from_csv(list(csv.DictReader(f)))


def _dump(path: Path, data: object) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True,
                                     allow_nan=False) + "\n", encoding="utf-8", newline="")


def _rewrite_manifest(directory: Path, prov: Provenance, files: Sequence[str]) -> None:
    """write_manifest で書き直し、表を作った時の情報 (範囲・品質・件数) は残す。"""
    path = Path(directory) / "manifest.json"
    old = json.loads(path.read_text(encoding="utf-8"))
    write_manifest(Path(directory), prov, files)
    new = json.loads(path.read_text(encoding="utf-8"))
    _dump(path, {**old, **new})


def run_discovery_c2(state_dir: Path, profile: Profile) -> dict:
    directory = Path(state_dir) / "discovery"
    tables = _Tables(directory, profile, "DISCOVERY")
    primary = profile.primary_exit
    rows = tables.joined(primary)
    mains = {tf: [r for r in main_rows(rows) if r["tf"] == tf] for tf in profile.trigger_tfs}
    x2 = (main_rows(tables.joined(primary, "x2"))
          if primary in SENS_EXITS[profile.profile_id] else [])

    def pooled(source: str, rows_of: Sequence[Mapping], tf: str) -> list:
        return [r for r in rows_of if r["tf"] == tf and r["source"] == source
                and r["kind"] != LEGACY]

    frames = {tf: _Frame(profile, pooled("REAL", mains[tf], tf), pooled("REAL", x2, tf))
              for tf in profile.trigger_tfs}
    placebo = {tf: pooled("PLACEBO", mains[tf], tf) for tf in profile.trigger_tfs}
    legacy = {tf: [r for r in mains[tf] if r["source"] == "REAL" and r["kind"] == LEGACY]
              for tf in profile.trigger_tfs}

    cells, uneval = [], []
    for tf in profile.trigger_tfs:
        f = _Frame(profile, [r for r in mains[tf] if r["source"] == "REAL"],
                   [r for r in x2 if r["tf"] == tf and r["source"] == "REAL"])
        for kind in ALL_KINDS:
            cells.append({"tf": tf, "kind": kind,
                          "cell": f.cell(lambda r, k=kind: r["kind"] == k)})
            uneval.append({"tf": tf, "kind": kind, "rate": _uneval_rate(
                [r for r in rows if r["tf"] == tf and r["kind"] == kind
                 and r["source"] == "REAL"])})

    covered = sum(1 for t in tables.triggers if t.get("x_ev2_cov_s") == 1)
    summary = {
        "profile_id": profile.profile_id,
        "split": "DISCOVERY",
        "primary_exit": primary,
        "funnel": _funnel(tables, primary),
        "cells": cells,
        "all_bars": [b for b in _read_baseline(directory) if b["kind"] == "ALL_BARS"],
        "F1": _f1(profile, _read_baseline(directory)),
        "F2": _f2(profile, mains),
        "F3": _f3(profile, frames),
        "F4": _f4(profile, frames, placebo),
        "F5": _f5(profile, frames),
        "F6": _f6(profile, frames),
        "F7": _f7(profile, frames),
        "F8": _f8(profile, frames),
        "slot_a": {tf: {str(g): frames[tf].cell(
            lambda r, g=g: (r.get("c2_groups_tech") or 0) >= g) for g in SLOT_GS}
            for tf in profile.trigger_tfs},
        "exploratory": _exploratory(profile, tables, frames, legacy),
        "gates": {tf: [asdict(g) for g in gate_table(
            frames[tf].rows, _arr(frames[tf].rows, "block_a", np.int64))]
            for tf in profile.trigger_tfs},
        "concentration": _concentration_all(frames),
        "coverage": {"share_of_trigger_rows": covered / len(tables.triggers)
                     if tables.triggers else 0.0,
                     "share_of_main_rows": {tf: _f_share(frames[tf].rows)
                                            for tf in profile.trigger_tfs}},
        "uneval_rate": uneval,
    }
    prov = tables.prov()
    summary = json.loads(json.dumps(stamp(summary, prov), ensure_ascii=False, allow_nan=False))
    candidates = select_candidates_c2(summary, profile)
    _dump(directory / "summary.json", summary)
    _dump(directory / "candidates.json", stamp({"candidates": candidates}, prov))
    _rewrite_manifest(directory, prov, TABLE_FILES_C2 + ("summary.json", "candidates.json"))
    return summary


def _f_share(rows: Sequence[Mapping]) -> float | None:
    return sum(1 for r in rows if _covered(r)) / len(rows) if rows else None


def passes_gate(cell: Mapping, profile: Profile) -> bool:
    """候補の関門 (1)〜(5)。全部必要。"""
    if cell["n"] < S.REF_CELL or not S.gate_both(cell["lo_a"], cell["lo_b"]):
        return False
    if any(w["axis"] == "block_a" and w["kind"] == "PNL" for w in cell["warnings"]):
        return False
    if profile.primary_exit in SENS_EXITS[profile.profile_id]:
        if cell["exp_r_x2"] is None or not cell["exp_r_x2"] > 0:
            return False
    if profile.profile_id == "P_H1":
        if cell["exp_r_swap"] is None or not cell["exp_r_swap"] > 0:
            return False
    return True


def _candidate(slot: str, desc: str, tf: str, kinds, filters: list, profile: Profile,
               cell: Mapping) -> dict:
    return {"slot": slot, "desc_ja": desc, "tf": tf, "kinds": kinds,
            "exit_id": profile.primary_exit, "cost_tag": "x1", "filters": filters,
            "discovery": dict(cell)}


def select_candidates_c2(summary: Mapping, profile: Profile) -> list[dict]:
    """プロファイルごとに最大 3。人は選ばない。同じ下限なら先に並ぶ方。"""
    out: list[dict] = []

    best = None
    for tf in profile.trigger_tfs:
        for g in SLOT_GS:
            c = summary["slot_a"].get(tf, {}).get(str(g))
            if c is not None and passes_gate(c, profile):
                if best is None or c["lo_a"] > best[2]["lo_a"]:
                    best = (tf, g, c)
                break
    if best:
        tf, g, c = best
        out.append(_candidate("A", f"{tf}: 重なりの数 (c2_groups_tech) が {g} 以上", tf, "ALL",
                              [{"col": "c2_groups_tech", "op": ">=", "value": g}], profile, c))

    supported = [r for fam in ("F5", "F6", "F7") for r in summary[fam]["rows"]
                 if r["verdict"] == SUPPORT and r["lo_a"] is not None]
    if supported:
        top = max(supported, key=lambda r: r["lo_a"])
        if passes_gate(top["cell1"], profile):
            out.append(_candidate(
                "B", f"{top['tf']}: {top['name_ja']} ({top.get('label') or top['col']}) が成立",
                top["tf"], "ALL", top["filters"], profile, top["cell1"]))

    base = {(r["tf"], r["kind"]): r for r in summary["F1"]["rows"]
            if r["exit_id"] == profile.primary_exit}
    pool = []
    for entry in summary["cells"]:
        tf, kind, c = entry["tf"], entry["kind"], entry["cell"]
        if kind == LEGACY or not passes_gate(c, profile):
            continue
        b = base.get((tf, kind))
        if b is not None and b["status"] == "OK" and not (b["lo_a"] is not None and b["lo_a"] > 0):
            continue
        pool.append((tf, kind, c))
    if pool:
        tf, kind, c = max(pool, key=lambda x: x[2]["lo_a"])
        out.append(_candidate("C", f"{tf}: トリガ {kind}", tf, [kind], [], profile, c))
    return out[:S.MAX_CANDIDATES]


def _matches(row: Mapping, cand: Mapping) -> bool:
    if row["tf"] != cand["tf"] or row["source"] != "REAL":
        return False
    if cand["kinds"] == "ALL":
        if row["kind"] == LEGACY:
            return False
    elif row["kind"] not in cand["kinds"]:
        return False
    for filt in cand["filters"]:
        v = row.get(filt["col"])
        if v is None:
            return False
        if filt["op"] == ">=":
            if not v >= filt["value"]:
                return False
        elif filt["op"] == "==":
            if v != filt["value"]:
                return False
        else:
            raise ValueError(f"使えない条件です: {filt['op']}")
    return True


def verdict_validation_c2(cell: Mapping) -> str:
    if cell["n"] < S.MIN_CELL:
        return SHORT_N
    if S.gate_both(cell["lo_a"], cell["lo_b"]):
        return POSITIVE
    if cell["exp_r"] > 0:
        return SAME_DIR
    return NOT_REPRODUCED


def read_log(state_dir: Path) -> list[dict]:
    path = Path(state_dir) / "validation_log.jsonl"
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def candidates_sha256(candidates: Sequence[Mapping]) -> str:
    text = json.dumps(list(candidates), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


def run_validation_c2(state_dir: Path, profile: Profile, candidates: Sequence[Mapping], *,
                      force: bool = False) -> dict:
    """検証は 1 回。記録は計算の前に書く。候補が無ければ表を読まない。"""
    state_dir = Path(state_dir)
    log_path = state_dir / "validation_log.jsonl"
    disc = load_run(state_dir / "discovery", profile_id=profile.profile_id, split="DISCOVERY")
    prereg = disc["_provenance"]["prereg_hash"]
    if not candidates:
        append_jsonl_once(log_path, {"profile_id": profile.profile_id, "prereg_hash": prereg,
                                     "result": "NO_CANDIDATE",
                                     "run_id": disc["_provenance"]["run_id"]},
                          ("profile_id", "prereg_hash", "result"))
        return {"split": "VALIDATION", "results": []}
    if read_log(state_dir) and not force:
        raise ValidationAlreadyRun(
            "検証の記録がもうあります。やり直すには --force-revalidate が要ります")
    directory = state_dir / "validation"
    manifest = load_run(directory, profile_id=profile.profile_id, split="VALIDATION")
    record = {"profile_id": profile.profile_id, "prereg_hash": prereg, "result": "RUN",
              "run_id": manifest["_provenance"]["run_id"], "forced": bool(force),
              "candidates_sha256": candidates_sha256(candidates)}
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8", newline="") as f:
        f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    tables = _Tables(directory, profile, "VALIDATION")
    results = []
    for cand in candidates:
        sub = [r for r in main_rows(tables.joined(cand["exit_id"], cand["cost_tag"]))
               if _matches(r, cand)]
        x2 = []
        if cand["exit_id"] in SENS_EXITS[profile.profile_id]:
            x2 = [r for r in main_rows(tables.joined(cand["exit_id"], "x2")) if _matches(r, cand)]
        cell = full_cell(sub, x2, profile)
        results.append({"candidate": dict(cand), "cell": cell,
                        "verdict": verdict_validation_c2(cell)})
    prov = tables.prov()
    summary = {"split": "VALIDATION", "profile_id": profile.profile_id, "results": results}
    _dump(directory / "summary.json", stamp(summary, prov))
    _rewrite_manifest(directory, prov, TABLE_FILES_C2 + ("summary.json",))
    return summary
