"""関門の効果 (CYCLE2_PLAN 3.5)。行を消さずに、見送ったはずの行の損益で関門を測る。p 値は出さない。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

from fx_monitor.research import stats
from fx_monitor.research.c2.stats_c2 import BOOT_SEED, MIN_CELL

GATES: tuple[tuple[str, str, str, object, str], ...] = (
    ("G_EVENT_S", "f_ev2_s_clear", "==", 0, "区分 S の発表の前後（−30〜+60 分）は見送る"),
    ("G_HTF_NONE", "f_htf2_none", "==", 1, "上位足 3 本が全部逆向きなら見送る"),
    ("G_STOP_COST", "t_stop_ge_5x_cost", "==", 0, "損切り幅が往復コストの 5 倍未満なら見送る"),
    ("G_SESSION", "x_session", "==", "OFF", "主要市場が開いていない時間は見送る"),
    ("G_CONFL_LT2", "c2_groups_tech", "<", 2, "重なりが 2 グループ未満なら見送る"),
)


@dataclass(frozen=True)
class GateEffect:
    gate_id: str
    n_total: int
    n_unknown: int  # 列が None の行 (見送りに数えない)
    n_skipped: int
    protected_n: int  # 見送った行のうち負けの数
    protected_r: float  # その損失の合計 (正の数)
    cost_n: int  # 見送った行のうち勝ちの数
    cost_r: float  # 逃した利益の合計
    net_r: float  # protected_r - cost_r
    exp_all: float | None
    exp_kept: float | None
    kept_n: int
    lo_a: float | None  # 見送った行の平均 r の、ブロック A の区間
    hi_a: float | None


def _skip(value: object, op: str, ref: object) -> bool:
    if op == "==":
        return value == ref
    if op == "<":
        return value < ref
    raise ValueError(f"使えない条件です: {op}")


def gate_effect(rows: Sequence[Mapping], gate: tuple, blocks_a: np.ndarray) -> GateEffect:
    gate_id, column, op, ref, _name = gate
    values = [row.get(column) for row in rows]
    r = np.array([row["r"] for row in rows], dtype=np.float64)
    skipped = np.array([v is not None and _skip(v, op, ref) for v in values], dtype=bool)
    gone = r[skipped]
    kept = r[~skipped]
    protected = -float(gone[gone < 0].sum())
    cost = float(gone[gone > 0].sum())
    lo = hi = None
    if len(gone) >= MIN_CELL:
        lo, hi, b = stats.block_bootstrap_mean_ci(gone, np.asarray(blocks_a)[skipped],
                                                  seed=BOOT_SEED)
        if b < 2:
            lo = hi = None
    return GateEffect(
        gate_id, len(r), sum(1 for v in values if v is None), len(gone), int(np.sum(gone < 0)),
        protected, int(np.sum(gone > 0)), cost, protected - cost,
        float(r.mean()) if len(r) else None, float(kept.mean()) if len(kept) else None, len(kept),
        lo, hi)


def gate_table(rows: Sequence[Mapping], blocks_a: np.ndarray) -> list[GateEffect]:
    return [gate_effect(rows, gate, blocks_a) for gate in GATES]
