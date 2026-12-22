import dataclasses
import re
from functools import lru_cache
from pathlib import Path

from fx_monitor.research.exits import EXITS, ExitSpec
from fx_monitor.research.params import FAMILY_RANK
from fx_monitor.research.sim import SimResult
from fx_monitor.research.triggers import KINDS, Trigger, find_triggers
from tests.helpers.realdata import small_ctx

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=None)
def _triggers(tf: str):
    return tuple(find_triggers(small_ctx(), tf))


def test_find_triggers_real_smoke():
    ctx = small_ctx()
    trig = _triggers("M5")
    assert {t.kind for t in trig} == set(KINDS)
    assert {t.source for t in trig} == {"REAL", "PLACEBO"}
    c = ctx.store.tfs["M5"].bars.c
    for t in trig:
        assert t.atr_pips > 0
        assert t.stop < c[t.k] if t.side == "LONG" else t.stop > c[t.k]
    print("triggers", len(trig), {k: sum(t.kind == k for t in trig) for k in KINDS})


def test_dup_of_marks_not_removes():
    groups: dict = {}
    for t in _triggers("M5"):
        groups.setdefault((t.source, t.kind, t.side, t.k), []).append(t)
    assert any(len(m) > 1 for m in groups.values())
    for members in groups.values():
        reps = [t for t in members if t.dup_of is None]
        assert len(reps) == 1
        best = min(members, key=lambda t: (FAMILY_RANK.index(t.family), t.object_id))
        assert reps[0] is best
        assert all(t.dup_of == best.id for t in members if t is not best)
        origins = len({t.origin for t in members})
        for t in members:
            assert dict(t.attrs)["t_cluster_n"] == len(members)
            assert dict(t.attrs)["t_cluster_origins"] == origins


def test_trigger_ids_unique_and_sorted():
    for tf in ("M5", "M15"):
        trig = _triggers(tf)
        assert trig
        assert len({t.id for t in trig}) == len(trig)
        keys = [(t.k, t.source != "REAL", KINDS.index(t.kind), t.side,
                 FAMILY_RANK.index(t.family), t.object_id) for t in trig]
        assert keys == sorted(keys)


def test_timeout_t_is_clock_time():
    assert {t.timeout_t - t.t_close_k for t in _triggers("M5")} == {28800}
    assert {t.timeout_t - t.t_close_k for t in _triggers("M15")} == {43200}


def test_trigger_attrs_cover_registry():
    from fx_monitor.research.factor_registry import factor_columns

    want = set(factor_columns(("TRIGGER",)))
    for t in _triggers("M5"):
        keys = [k for k, _ in t.attrs]
        assert keys == sorted(keys) and set(keys) == want


def test_safe_names():
    text = (ROOT / ".github/workflows/safety_lint.yml").read_text(encoding="utf-8")
    text = re.sub(r"\\\n\s*", " ", text)
    patterns = re.findall(r'grep -rn -E "((?:[^"\\]|\\.)*)"', text)
    assert len(patterns) == 4
    names = [f.name for cls in (Trigger, SimResult, ExitSpec) for f in dataclasses.fields(cls)]
    names += list(KINDS) + [e.exit_id for e in EXITS]
    for name in names:
        assert not any(re.search(p, name) for p in patterns)
        assert not name.endswith(("_order", "_trade"))
