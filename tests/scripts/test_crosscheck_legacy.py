"""scripts/crosscheck_legacy.py の親の側 (CYCLE2_PLAN 5.4)。旧アプリは要らない。"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np

from fx_monitor.market.bars import BarArray
from fx_monitor.research.c2.profiles import P_H1

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "crosscheck_legacy.py"


def load_script():
    spec = importlib.util.spec_from_file_location("crosscheck_legacy_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_skips_gracefully_without_clone(tmp_path):
    out = tmp_path / "x.md"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--legacy-root", "/nonexistent", "--out", str(out)],
        capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    assert "旧アプリのクローンが見つかりません" in done.stdout
    assert not out.exists()


def test_classify():
    classify = load_script().classify
    assert classify("stop", "STOP", 0.5) == "SAME"
    assert classify("stop", "STOP", 3.0) == "ENTRY_PRICE"
    assert classify("stop", "STOP", -3.0) == "ENTRY_PRICE"
    assert classify("take_profit", "STOP", 0.0) == "EXIT_REASON"
    assert classify("stop", "NO_ENTRY", None) == "NO_ENTRY_HERE"
    assert classify("max_holding", "WEEKEND", 0.0) == "WEEKEND_HERE"
    assert classify("end_of_data", "NO_DATA", None) == "EXIT_REASON"
    assert classify("end_of_data", "NO_DATA", None, entered=False) == "NO_ENTRY_HERE"


def test_never_reads_validation_or_lockbox():
    t = np.arange(P_H1.t_validation_start - 100 * 3600,
                  P_H1.t_validation_start + 100 * 3600, 3600, dtype=np.int64)
    price = np.full(len(t), 1.1)
    bars = BarArray("H1", t, t + 3600, price, price, price, price,
                    np.ones(len(t), dtype=np.int32))
    cut = load_script().cut_bars(bars)
    assert len(cut) == 99
    assert int(cut.t_close[-1]) < P_H1.t_validation_start


def test_script_does_not_import_execution():
    assert "fx_monitor.execution" not in SCRIPT.read_text(encoding="utf-8")
