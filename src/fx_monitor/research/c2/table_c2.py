"""第 2 周の因子表 (CYCLE2_PLAN 3.2)。1 行 = 1 トリガ。結果は別の表で 1 行 = (トリガ, 出口, コスト)。

行は消さない。区分より後の足は読み込んだ直後に捨てる。出力に時刻・ホスト名・所要時間を入れない。
"""

from __future__ import annotations

import json
from dataclasses import asdict, fields
from pathlib import Path
from typing import Sequence

import numpy as np

from fx_monitor.market.bars import load_ohlc_csv, quality_summary
from fx_monitor.market.event_coverage import coverage_summary, load_covered_calendar
from fx_monitor.research.c2.baseline_c2 import FairBaseline, bar_outcomes, fair_baseline
from fx_monitor.research.c2.exits_c2 import SENS_EXITS, exits_for
from fx_monitor.research.c2.factors_c2 import compute_factors_c2
from fx_monitor.research.c2.params_c2 import ALL_KINDS
from fx_monitor.research.c2.prereg_c2 import PREREG_DIR, prereg_hash
from fx_monitor.research.c2.profiles import (
    Profile,
    block_id,
    build_context_c2,
    build_store_c2,
    month_id,
    nights_held,
    split_of,
    truncate_for_split,
)
from fx_monitor.research.c2.provenance import (
    Provenance,
    load_run,
    make_provenance,
    write_manifest,
)
from fx_monitor.research.c2.registry_c2 import c2_columns
from fx_monitor.research.c2.triggers_c2 import find_triggers_c2, prepare_books
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.factor_registry import factor_columns
from fx_monitor.research.sim import CLOSED, mark_overlap, simulate
from fx_monitor.research.splits import day_id, week_id
from fx_monitor.research.table import (
    OUTCOME_COLS,
    TRIGGER_META_COLS,
    _write_rows,
    join_row,
    parse_value,
    read_csv_gz,
    read_csv_gz_raw,
    write_csv_gz,
)

TRIGGER_META_COLS_C2: tuple[str, ...] = TRIGGER_META_COLS + (
    "profile_id", "month_id", "block_a", "block_b", "family", "level_type", "origin")
OUTCOME_COLS_C2: tuple[str, ...] = OUTCOME_COLS + ("nights_held",)
BASELINE_COLS_C2: tuple[str, ...] = tuple(f.name for f in fields(FairBaseline))
TABLE_FILES_C2 = ("triggers.csv.gz", "outcomes.csv.gz", "baseline_fair.csv")
BUILD_SPLITS: tuple[str, ...] = ("DISCOVERY", "VALIDATION")
# 前の実行の集計。表を作り直すと run_id が変わるので、残すと読めなくなる
_DERIVED = ("summary.json", "candidates.json")
_COST_TAG_SEQ = ("x1", "zero", "x2")


def trigger_columns() -> list[str]:
    return (list(TRIGGER_META_COLS_C2)
            + factor_columns(("TRIGGER", "BAR", "LEVEL", "GROUP"))
            + c2_columns(("TRIGGER", "BAR")))


def _baseline_rows(ctx, profile: Profile, split: str, trigs, results, by_id) -> list[list]:
    rows: list[list] = []
    for tf in profile.trigger_tfs:
        t_close = ctx.store.tfs[tf].bars.t_close.tolist()
        mask = np.array([split_of(profile, x) == split for x in t_close], dtype=bool)
        for exit_id in profile.baseline_exits:
            tbl = bar_outcomes(ctx, profile, tf, exit_id)
            # 主要行: 本物・代表・重なりなし・損益が確定
            main: dict[str, list] = {}
            for res in results:
                if (res.exit_id != exit_id or res.cost_tag != "x1" or res.outcome not in CLOSED
                        or res.overlap):
                    continue
                t = by_id[res.trigger_id]
                if t.tf == tf and t.source == "REAL" and t.dup_of is None:
                    main.setdefault(t.kind, []).append((t, res.r))
            for kind in ALL_KINDS:
                base = fair_baseline(ctx, profile, tf, kind, main.get(kind, []), tbl, mask)
                rows.append([getattr(base, c) for c in BASELINE_COLS_C2])
            r = tbl.r[tbl.ok & mask[:, None]]
            every = dict.fromkeys(BASELINE_COLS_C2)
            every.update(tf=tf, kind="ALL_BARS", exit_id=exit_id, n_real=int(len(r)),
                         real_exp_r=float(r.mean()) if len(r) else None)
            rows.append([every[c] for c in BASELINE_COLS_C2])
    return rows


def build_tables_c2(profile: Profile, split: str, out_dir: Path, *, m5_path: Path | None,
                    h1_path: Path, owner_dir: Path = Path("owner_inputs"),
                    prereg_dir: Path = Path(PREREG_DIR), repo_root: Path = Path("."),
                    progress: bool = False) -> Provenance:
    if split not in BUILD_SPLITS:
        raise ValueError(f"この区分は第 2 周では作れません: {split}")

    def say(text: str) -> None:
        if progress:
            print(text, flush=True)

    owner_dir, out_dir = Path(owner_dir), Path(out_dir)
    # 1. 読んだ直後に、区分より後の足を捨てる
    h1 = truncate_for_split(profile, split, load_ohlc_csv(Path(h1_path), "H1"))
    inputs = [Path(h1_path)]
    m5 = None
    if profile.base_tf == "M5":
        if m5_path is None:
            raise ValueError("この設定には M5 の足が要ります")
        m5 = truncate_for_split(profile, split, load_ohlc_csv(Path(m5_path), "M5"))
        inputs.append(Path(m5_path))
    cal = load_covered_calendar(owner_dir)
    coverage_path = owner_dir / "event_coverage.json"
    if coverage_path.exists():
        inputs.append(coverage_path)
    inputs += [owner_dir / d.file for d in cal.decls]
    store = build_store_c2(profile, m5=m5, h1=h1)
    ctx = build_context_c2(profile, store, calendar=cal)
    pip = ctx.pip
    base = ctx.store.tfs[profile.base_tf].bars

    # 3. トリガ (全部。絞らない)
    prepare_books(ctx, profile)
    trigs: list = []
    for tf in profile.trigger_tfs:
        mine = [t for t in find_triggers_c2(ctx, profile, tf)
                if split_of(profile, t.t_close_k) == split]
        trigs.extend(mine)
        say(f"  {tf}: トリガ {len(mine)} 件")
    trigs.sort(key=lambda t: (t.tf, t.k, t.source, t.kind, t.side, t.id))
    by_id = {t.id: t for t in trigs}
    if len(by_id) != len(trigs):
        raise ValueError("トリガの id が重複しています")

    out_dir.mkdir(parents=True, exist_ok=True)
    for name in _DERIVED + ("manifest.json",):
        (out_dir / name).unlink(missing_ok=True)

    # 4. トリガの表。因子は (時間足, 足, 向き) ごとに 1 回だけ計算する
    columns = trigger_columns()

    def trigger_rows():
        bar, cache = None, {}
        for t in trigs:
            if (t.tf, t.k) != bar:
                bar, cache = (t.tf, t.k), {}
            fac = cache.get(t.side)
            if fac is None:
                fac = cache[t.side] = compute_factors_c2(ctx, profile, t.tf, t.k, t.side)
            meta = {name: getattr(t, name, None) for name in TRIGGER_META_COLS_C2}
            meta.update(split=split, week_id=week_id(t.t_close_k), day_id=day_id(t.t_close_k),
                        month_id=month_id(t.t_close_k), profile_id=profile.profile_id,
                        block_a=block_id(profile.block_a, t.t_close_k),
                        block_b=block_id(profile.block_b, t.t_close_k))
            row = {**fac, **dict(t.attrs), **meta}
            yield [row.get(c) for c in columns]

    write_csv_gz(out_dir / "triggers.csv.gz", columns, trigger_rows())
    say("  トリガの表を書きました")

    # 5. 結果の表
    events = ctx.usable_events()
    sens = SENS_EXITS[profile.profile_id]
    specs = [s for s in exits_for(profile.profile_id) if s.status == "COMPUTED"]
    results = []
    for t in trigs:
        for spec in specs:
            for tag in (_COST_TAG_SEQ if spec.exit_id in sens else ("x1",)):
                results.append(simulate(base, t, spec, COST_TAGS[tag], pip, events=events,
                                        cost_tag=tag))
    results = mark_overlap(results, by_id)

    def outcome_rows():
        for res in results:
            nights = (nights_held(res.entry_t, res.exit_t) if res.outcome in CLOSED else None)
            yield [getattr(res, c) for c in OUTCOME_COLS] + [nights]

    write_csv_gz(out_dir / "outcomes.csv.gz", OUTCOME_COLS_C2, outcome_rows())
    say(f"  結果の表を書きました ({len(results)} 行)")

    # 6. 公平なランダム基準。検証期間では計算しない (候補の行だけを見る。C2-44)
    base_rows = (_baseline_rows(ctx, profile, split, trigs, results, by_id)
                 if split == "DISCOVERY" else [])
    with open(out_dir / "baseline_fair.csv", "w", encoding="utf-8", newline="") as f:
        _write_rows(f, BASELINE_COLS_C2, base_rows)
    say("  ランダム基準を書きました")

    # 7. 出どころと manifest
    prov = make_provenance(profile.profile_id, split, inputs, prereg_hash(Path(prereg_dir)),
                           repo_root=Path(repo_root))
    write_manifest(out_dir, prov, TABLE_FILES_C2)
    counts: dict[str, dict[str, int]] = {}
    for t in trigs:
        by_source = counts.setdefault(t.kind, {})
        by_source[t.source] = by_source.get(t.source, 0) + 1
    quality = {"h1": quality_summary(h1, pip)}
    n_bars = {"H1": len(h1)}
    if m5 is not None:
        quality["m5"] = quality_summary(m5, pip)
        n_bars["M5"] = len(m5)
    extra = {"coverage": coverage_summary(cal), "quality": quality, "n_bars": n_bars,
             "n_triggers": counts, "n_trigger_rows": len(trigs), "n_outcome_rows": len(results)}
    path = out_dir / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest.update(extra)
    path.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                    encoding="utf-8", newline="")
    assert manifest["_provenance"]["run_id"] == asdict(prov)["run_id"]
    return prov


def load_joined_c2(run_dir: Path, profile: Profile, split: str, exit_id: str,
                   cost_tag: str = "x1") -> list[dict]:
    """出どころの検査を通らない表は読まない。"""
    run_dir = Path(run_dir)
    load_run(run_dir, profile_id=profile.profile_id, split=split)
    _, triggers = read_csv_gz(run_dir / "triggers.csv.gz")
    by_id = {t["id"]: t for t in triggers}
    columns, rows = read_csv_gz_raw(run_dir / "outcomes.csv.gz")
    i_exit, i_cost = columns.index("exit_id"), columns.index("cost_tag")
    out = []
    for row in rows:
        if row[i_exit] == exit_id and row[i_cost] == cost_tag:
            res = {c: parse_value(v) for c, v in zip(columns, row)}
            out.append(join_row(by_id[res["trigger_id"]], res))
    return out


def baseline_from_csv(rows: Sequence[dict]) -> list[dict]:
    return [{k: parse_value(v) for k, v in row.items()} for row in rows]
