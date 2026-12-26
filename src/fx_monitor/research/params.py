"""段階 3 の定数 (計画 3.2)。結果を見てから変えない。"""

from __future__ import annotations

TRIGGER_TFS: tuple[str, ...] = ("M5", "M15")
TOL_MIN_PIPS: float = 0.6  # 価格の刻み 1.2 pips の半分 [C1-06]
TOL_ATR: float = 0.30
THR_ATR: float = 0.3
TOUCH_GAP_BARS: int = 3
REJECT_WAIT_BARS: int = 3
RETEST_WAIT_BARS: int = 36
CONFIRM_WAIT_BARS: int = 12
MAX_RETEST_EVENTS: int = 2
FAIL_ATR: float = 1.0
STOP_BUF_ATR: float = 0.5
TIMEOUT_BARS: dict[str, int] = {"M5": 96, "M15": 48}
MIN_EVAL_PIPS: float = 5.0  # これ未満の損切り幅・利確幅は評価しない [C1-01]
ENTRY_MAX_DELAY_S: int = 300
MAX_GAP_S: int = 1800
FAMILY_RANK: tuple[str, ...] = ("PDHL", "PWHL", "SW_HTF", "SW_LTF", "ROUND", "PP_TRAD", "PP_FIB",
                                "PP_CAM", "FIBR", "FIBE")  # 代表を選ぶ順 [C1-07]
BASELINE_SEEDS: int = 200
BASELINE_SEED0: int = 20261222
BASELINE_MAX_DAYS: int = 28
BASELINE_EXCLUDE_RADIUS: int = 3
