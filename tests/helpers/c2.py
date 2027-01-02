"""第 2 周のテスト用の補助。"""

from __future__ import annotations

import atexit
import shutil
import tempfile
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from fx_monitor.market.bars import BarArray, resample
from fx_monitor.research.c2.analysis_c2 import run_discovery_c2
from fx_monitor.research.c2.prereg_c2 import PREREG_DIR
from fx_monitor.research.c2.profiles import (P_H1, P_M5, Profile, build_context_c2,
                                             build_store_c2)
from fx_monitor.research.c2.table_c2 import build_tables_c2
from fx_monitor.research.context import ResearchContext
from tests.helpers.realdata import real_h1, real_m5, small_real
from tests.helpers.synth import make_m5


def synth_h1(n: int, seed: int, sigma_pips: float = 9.0) -> BarArray:
    return resample(make_m5(n * 12, seed, sigma_pips=sigma_pips / 12**0.5), "H1")


@lru_cache(maxsize=None)
def small_h1_ctx() -> ResearchContext:
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 3000))
    return build_context_c2(P_H1, store)


@lru_cache(maxsize=None)
def small_m5_ctx_c2() -> ResearchContext:
    m5, h1 = small_real()
    return build_context_c2(P_M5, build_store_c2(P_M5, m5=m5, h1=h1))


# ---- 段階 3: 小さい実データで表を作る (区分の境界を前に寄せた設定) ----

_ROOT = Path(__file__).resolve().parents[2]
_H1_CSV = _ROOT / "data/ohlc/yf_eurusd_h1_730d_20261222.csv"
_M5_CSV = _ROOT / "data/ohlc/yf_eurusd_m5_60d_20261222.csv"


@lru_cache(maxsize=None)
def work_dir() -> Path:
    path = Path(tempfile.mkdtemp(prefix="c2s3-"))
    atexit.register(shutil.rmtree, path, ignore_errors=True)
    return path


def _head_csv(source: Path, n: int, name: str) -> Path:
    lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
    out = work_dir() / name
    out.write_text("".join(lines[:n + 1]), encoding="utf-8", newline="")
    return out


@lru_cache(maxsize=None)
def small_h1_csv() -> Path:
    return _head_csv(_H1_CSV, 3000, "h1_3000.csv")


@lru_cache(maxsize=None)
def small_p_h1() -> Profile:
    t = real_h1().t_close
    return replace(P_H1, t_discovery_start=int(t[800]), t_validation_start=int(t[2200]),
                   t_lockbox_start=int(t[2600]), t_data_end=int(t[2999]))


@lru_cache(maxsize=None)
def small_m5_csv() -> Path:
    return _head_csv(_M5_CSV, 3000, "m5_3000.csv")


@lru_cache(maxsize=None)
def small_p_m5() -> Profile:
    t = real_m5().t_close
    return replace(P_M5, t_discovery_start=int(t[600]), t_validation_start=int(t[2400]),
                   t_data_end=int(t[2999]))


def build_small(out: Path, *, profile: Profile | None = None, split: str = "DISCOVERY",
                h1: Path | None = None, owner: Path | None = None):
    profile = profile or small_p_h1()
    m5 = small_m5_csv() if profile.profile_id == "P_M5" else None
    h1 = h1 or (_H1_CSV if m5 else small_h1_csv())
    return build_tables_c2(profile, split, out, m5_path=m5, h1_path=h1,
                           owner_dir=owner or _ROOT / "owner_inputs",
                           prereg_dir=_ROOT / PREREG_DIR, repo_root=_ROOT)


@lru_cache(maxsize=None)
def built_h1() -> Path:
    """state (…/p_h1) を返す。discovery の表と集計まで。テストは書き換えない (複製して使う)。"""
    state = work_dir() / "state" / "p_h1"
    build_small(state / "discovery")
    run_discovery_c2(state, small_p_h1())
    return state


@lru_cache(maxsize=None)
def built_m5() -> Path:
    state = work_dir() / "state" / "p_m5"
    build_small(state / "discovery", profile=small_p_m5())
    run_discovery_c2(state, small_p_m5())
    return state
