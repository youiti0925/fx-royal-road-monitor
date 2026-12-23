"""第 2 周の因子表 (CYCLE2_PLAN 3.2・3.9)。小さい実データ (区分の境界を前に寄せた設定) で動かす。"""

import shutil

import pytest

from fx_monitor.research.c2.profiles import build_context_c2, build_store_c2, split_of, truncate_for_split
from fx_monitor.research.c2.provenance import ProvenanceError, file_sha256, load_run
from fx_monitor.research.c2.table_c2 import TABLE_FILES_C2, load_joined_c2
from fx_monitor.research.c2.triggers_c2 import find_triggers_c2
from fx_monitor.market.bars import load_ohlc_csv
from fx_monitor.market.event_coverage import load_covered_calendar
from fx_monitor.research.table import read_csv_gz
from tests.helpers.c2 import _ROOT, build_small, built_h1, small_h1_csv, small_p_h1


def _digests(directory):
    return {name: file_sha256(directory / name) for name in TABLE_FILES_C2}


def test_build_writes_files_and_manifest():
    directory = built_h1() / "discovery"
    for name in TABLE_FILES_C2 + ("manifest.json",):
        assert (directory / name).exists(), name
    load_run(directory, profile_id="P_H1", split="DISCOVERY")
    columns, _ = read_csv_gz(directory / "triggers.csv.gz")
    for col in ("f_ev2_s_clear", "ln_dist_behind_atr", "block_a"):
        assert col in columns


def test_rows_never_filtered():
    profile = small_p_h1()
    h1 = truncate_for_split(profile, "DISCOVERY", load_ohlc_csv(small_h1_csv(), "H1"))
    cal = load_covered_calendar(_ROOT / "owner_inputs")
    ctx = build_context_c2(profile, build_store_c2(profile, m5=None, h1=h1), calendar=cal)
    expected = [t for t in find_triggers_c2(ctx, profile, "H1")
                if split_of(profile, t.t_close_k) == "DISCOVERY"]
    directory = built_h1() / "discovery"
    _, rows = read_csv_gz(directory / "triggers.csv.gz")
    assert len(rows) == len(expected)
    assert {r["id"] for r in rows} == {t.id for t in expected}
    assert any(r["dup_of"] is not None for r in rows)
    _, outcomes = read_csv_gz(directory / "outcomes.csv.gz")
    assert any(o["outcome"] == "NO_ENTRY" for o in outcomes)
    assert {o["trigger_id"] for o in outcomes} == {t.id for t in expected}


def test_discovery_never_reads_validation_bars(tmp_path):
    lines = small_h1_csv().read_text(encoding="utf-8").splitlines()
    cut = small_p_h1().t_validation_start
    bars = load_ohlc_csv(small_h1_csv(), "H1")
    changed = [lines[0]]
    n_changed = 0
    for line, t_close in zip(lines[1:], bars.t_close.tolist()):
        if t_close > cut:  # 検証の開始より後に確定する足
            t, *prices = line.split(",")
            line = ",".join([t] + [f"{float(p) + 1.0:.6f}" for p in prices])
            n_changed += 1
        changed.append(line)
    assert n_changed > 500
    other = tmp_path / small_h1_csv().name
    other.write_text("\n".join(changed) + "\n", encoding="utf-8", newline="")
    build_small(tmp_path / "discovery", h1=other)
    assert _digests(tmp_path / "discovery") == _digests(built_h1() / "discovery")


def test_lockbox_rejected(tmp_path):
    with pytest.raises(ValueError):
        build_small(tmp_path / "x", split="LOCKBOX")
    assert not (tmp_path / "x").exists()


def test_load_joined_requires_provenance(tmp_path):
    source = built_h1() / "discovery"
    a, b = tmp_path / "a", tmp_path / "b"
    shutil.copytree(source, a)
    shutil.copytree(source, b)
    profile = small_p_h1()
    assert load_joined_c2(a, profile, "DISCOVERY", "X_H20_20")
    (a / "manifest.json").unlink()
    with pytest.raises(ProvenanceError):
        load_joined_c2(a, profile, "DISCOVERY", "X_H20_20")
    with open(b / "outcomes.csv.gz", "ab") as f:
        f.write(b"x")
    with pytest.raises(ProvenanceError):
        load_joined_c2(b, profile, "DISCOVERY", "X_H20_20")


def test_deterministic(tmp_path):
    build_small(tmp_path / "discovery")
    assert _digests(tmp_path / "discovery") == _digests(built_h1() / "discovery")


def test_nights_held_only_closed():
    _, rows = read_csv_gz(built_h1() / "discovery" / "outcomes.csv.gz")
    closed = ("TARGET", "STOP", "TIMEOUT", "WEEKEND")
    assert all((r["nights_held"] is not None) == (r["outcome"] in closed) for r in rows)
    assert any(r["outcome"] not in closed for r in rows)
    assert any((r["nights_held"] or 0) > 0 for r in rows)
