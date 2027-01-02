"""再生する規則 (CYCLE2_PLAN 4.6)。組み込みの 3 つは結果を見る前に決めた配管の確認用。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from fx_monitor.research.c2.analysis_c2 import candidates_sha256, read_log
from fx_monitor.research.c2.params_c2 import ALL_KINDS
from fx_monitor.research.c2.profiles import PROFILES, Profile
from fx_monitor.research.c2.provenance import load_run
from fx_monitor.research.triggers import Trigger

_STATE_ROOT = Path("research_state/c2")
_LEGACY = "LEGACY_VOTE"


@dataclass(frozen=True)
class PaperRule:
    rule_id: str
    profile_id: str
    tf: str
    kinds: tuple[str, ...]
    source: str = "REAL"
    filt: tuple[str, str, object] | None = None  # (列, 演算, 値)
    exit_id: str = "X_H20_20"
    note_ja: str = ""
    extra_filt: tuple[tuple[str, str, object], ...] = ()  # 候補に条件が 2 つ以上ある時の残り

    def filters(self) -> tuple[tuple[str, str, object], ...]:
        return (() if self.filt is None else (self.filt,)) + self.extra_filt


BUILTIN_RULES: dict[str, PaperRule] = {
    "PR_LEGACY_VOTE_H1": PaperRule(
        "PR_LEGACY_VOTE_H1", "P_H1", "H1", (_LEGACY,), exit_id="X_HA20_30",
        note_ja="旧アプリの 4 指標の多数決。配管の確認用。成績の裏づけは無い"),
    "PR_LEVEL_RETEST_H1": PaperRule(
        "PR_LEVEL_RETEST_H1", "P_H1", "H1", ("T1_BREAK_RETEST",), exit_id="X_H20_20",
        note_ja="水準のブレイク後のリテスト。配管の確認用。成績の裏づけは無い"),
    "PR_LINE_TOUCH_HTF_H1": PaperRule(
        "PR_LINE_TOUCH_HTF_H1", "P_H1", "H1", ("LB1_TOUCH",), filt=("f_htf2_all", "==", 1),
        exit_id="X_HRR1",
        note_ja="斜め線のタッチで上位足がそろう時。配管の確認用。成績の裏づけは無い"),
}


def _candidates(state_dir: Path) -> list[dict]:
    """出どころの検査を通った候補だけを返す。"""
    directory = Path(state_dir) / "discovery"
    path = directory / "candidates.json"
    if not path.exists():
        raise ValueError(f"候補の記録がありません: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    load_run(directory, profile_id=data["_provenance"]["profile_id"], split="DISCOVERY")
    return data["candidates"]


def rule_from_candidate(state_dir: Path, slot: str) -> PaperRule:
    directory = Path(state_dir) / "discovery"
    found = [c for c in _candidates(state_dir) if c["slot"] == slot]
    if not found:
        raise ValueError(f"この枠の候補はありません: {slot}")
    cand = found[0]
    pid = json.loads((directory / "candidates.json").read_text(
        encoding="utf-8"))["_provenance"]["profile_id"]
    kinds = (tuple(k for k in ALL_KINDS if k != _LEGACY) if cand["kinds"] == "ALL"
             else tuple(cand["kinds"]))
    filters = tuple((f["col"], f["op"], f["value"]) for f in cand["filters"])
    return PaperRule(f"candidate:{pid}:{slot}", pid, cand["tf"], kinds,
                     filt=filters[0] if filters else None, exit_id=cand["exit_id"],
                     note_ja=f"研究の候補（暫定）: {cand['desc_ja']}", extra_filt=filters[1:])


def load_rule(name: str, state_root: Path = _STATE_ROOT) -> PaperRule:
    if name in BUILTIN_RULES:
        return BUILTIN_RULES[name]
    parts = name.split(":")
    if len(parts) == 3 and parts[0] == "candidate" and parts[1] in PROFILES:
        return rule_from_candidate(Path(state_root) / parts[1].lower(), parts[2])
    raise ValueError(f"規則がありません: {name}")


def is_validated(rule: PaperRule, state_root: Path = _STATE_ROOT) -> bool:
    """いまの候補について検証の記録と判定がある時だけ True。組み込み規則は常に False。"""
    parts = rule.rule_id.split(":")
    if len(parts) != 3 or parts[0] != "candidate" or parts[1] not in PROFILES:
        return False
    state_dir = Path(state_root) / parts[1].lower()
    summary_path = state_dir / "validation" / "summary.json"
    if not summary_path.exists() or rule != load_rule(rule.rule_id, state_root):
        return False
    sha = candidates_sha256(_candidates(state_dir))
    if not any(r.get("result") == "RUN" and r.get("candidates_sha256") == sha
               for r in read_log(state_dir)):
        return False
    load_run(state_dir / "validation", profile_id=parts[1], split="VALIDATION")
    results = json.loads(summary_path.read_text(encoding="utf-8"))["results"]
    return any(r["candidate"]["slot"] == parts[2] for r in results)


def _value(trig: Trigger, factors: Mapping, col: str):
    """研究の表と同じ優先順 (トリガの属性が因子の列より先)。"""
    attrs = dict(trig.attrs)
    if col in attrs:
        return attrs[col]
    if col in factors:
        return factors[col]
    return getattr(trig, col, None)


def rule_matches(rule: PaperRule, trig: Trigger, factors: Mapping) -> bool:
    if (trig.dup_of is not None or trig.tf != rule.tf or trig.source != rule.source
            or trig.kind not in rule.kinds):
        return False
    for col, op, want in rule.filters():
        v = _value(trig, factors, col)
        if v is None:
            return False
        if op == "==":
            ok = v == want
        elif op == ">=":
            ok = v >= want
        else:
            raise ValueError(f"使えない条件です: {op}")
        if not ok:
            return False
    return True


def allowed_range(rule: PaperRule, profile: Profile, validated: bool) -> tuple[int, int]:
    """再生してよい期間 (足の終値の時刻。終わりは含まない)。LOCKBOX はどの規則でも入らない。"""
    lo = profile.t_discovery_start
    if not validated or rule.rule_id in BUILTIN_RULES:
        return lo, profile.t_validation_start
    end = profile.t_lockbox_start
    return lo, profile.t_data_end if end is None else end
