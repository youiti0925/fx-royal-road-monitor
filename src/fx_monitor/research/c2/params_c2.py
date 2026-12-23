"""段階 2 の定数 (CYCLE2_PLAN 2.2)。事前登録する。結果を見てから変えない。"""

from __future__ import annotations

import json

from fx_monitor.research.triggers import KINDS

LINE_GENS: tuple[str, ...] = ("OWNER", "P3")
LINE_MAX_LIVE: int = 4  # (source, gen, kind) ごとに同時に持つ線の上限 [C2-12]
LINE_MAX_GEN: int = 2  # 終端になった後の作り直しは 2 回まで
LINE_EXT_MIN: int = 12
LINE_EXT_MAX: int = 60
LINE_TAU: float = 0.25  # 「近い」の幅 (ATR 倍)
P3_LEVEL: int = 0  # 波のピボットの段 s [C2-13]
P3_MAX_PIVOTS: int = 12
P3_MIN_SEP: int = 10
P3_MIN_TOUCHES: int = 3  # 端点を含む
P3_NEW_PER_UPDATE: int = 2
PLACEBO_LINE_MIN_POOL: int = 5  # [C2-14]
PLACEBO_LINE_SHIFT_ATR: tuple[float, float] = (1.0, 3.0)
CH_MIN_OVERLAP: int = 20
CH_CONTAINMENT: float = 0.85
CH_CONV_RATIO: float = 0.8
CH_DIV_RATIO: float = 1.25
CH_APEX_MAX_MULT: float = 2.0
PN_LEVEL: int = 0
PN_TOL_DOUBLE_ATR: float = 0.6
PN_TOL_TRIPLE_ATR: float = 0.8
PN_HEAD_MIN_ATR: float = 0.3  # [C2-15]
PN_WAIT_BARS: int = 48
DIV_LEVEL: int = 0
LV_RSI_LO: float = 30.0
LV_RSI_HI: float = 70.0
LV_BB_LO: float = 0.2
LV_BB_HI: float = 0.8
LV_MIN_VOTES: int = 3
LV_STOP_ATR: float = 2.0
LINE_KINDS: tuple[str, ...] = ("LB1_TOUCH", "LT3_REJECTION", "LB2_BREAK", "LT2_BREAK_CONFIRM",
                               "LT1_BREAK_RETEST")
EXTRA_KINDS: tuple[str, ...] = ("CV_BREAK", "PN_BREAK", "LEGACY_VOTE")
ALL_KINDS: tuple[str, ...] = KINDS + LINE_KINDS + EXTRA_KINDS


def params_json() -> str:
    data = {k: v for k, v in globals().items() if k.isupper() and k != "KINDS"}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
