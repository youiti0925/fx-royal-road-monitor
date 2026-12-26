"""Live observation-only layer.

This package implements the live judgment pipeline. It is **observation-only**:
no order placement, no broker integration, no notification dispatch.

Loading this package runs an import-time safety guard
(:mod:`fx_monitor.live.safety_guard`) that fails fast if forbidden modules
have been imported into the same Python process.

> 追補 (2026-12-22, owner の方針変更): 「発注・ブローカー・通知のコードは永久禁止」は取り下げられた。隔離した src/fx_monitor/execution/ の中だけが例外で、
> 既定は dry-run・模擬・ネットワークなし。本物のお金の発注経路は無い。この層 (この文書の対象) の決まりは変わらない。詳細: docs/CYCLE2_PLAN.md §4、docs/DECISIONS.md C2-25。
"""

from __future__ import annotations

# Run the import-time guard. Importing the module is sufficient: it executes
# the guard at module-load time. We re-export the function for explicit calls
# in tests.
from .safety_guard import assert_safe_environment

__all__ = ["assert_safe_environment"]

# Trigger the guard once at package load.
assert_safe_environment()
