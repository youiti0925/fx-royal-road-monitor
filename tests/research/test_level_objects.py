import numpy as np

from fx_monitor.research.level_objects import LevelBook, classify_bar, is_terminal, step_object
from fx_monitor.structure.level_sets import level_key, levels_asof
from tests.helpers.realdata import small_ctx
from tests.helpers.scripts import PIP, const_atr, res_object, run_script, sup_object

L = 1.1000
FAR = (1.1020, 1.1022, 1.1010, 1.1012)
REJECT = [FAR, FAR, (1.1012, 1.1013, 1.1002, 1.1008), (1.1008, 1.1021, 1.1007, 1.1020)]
BREAK = (1.1010, 1.1012, 1.0990, 1.0992)
CONFIRM = [FAR, BREAK, (1.0992, 1.0993, 1.0980, 1.0982), (1.0982, 1.0998, 1.0981, 1.0995),
           (1.0995, 1.0999, 1.0983, 1.0984)]
LOW = (1.0980, 1.0985, 1.0975, 1.0980)


def _kinds(events):
    return [e.kind for e in events]


def test_touch_then_rejection():
    obj = sup_object()
    out = run_script(obj, [FAR] + REJECT[1:])
    assert out[1] == []
    (touch,), (rej,) = out[2], out[3]
    assert (touch.kind, touch.side) == ("B1_TOUCH", "LONG")
    assert abs(touch.stop - 1.0995) < 1e-12
    assert (rej.kind, rej.side) == ("T3_REJECTION", "LONG")
    assert abs(rej.stop - 1.0995) < 1e-12
    assert dict(rej.attrs)["t_confirm_kind"] == "BODY"
    assert obj.touch_events == 1


def test_break_confirm_retest_confirmed():
    obj = sup_object()
    atr = const_atr(len(CONFIRM))
    o, h, l, c = (list(x) for x in zip(*CONFIRM))
    step = lambda k: step_object(obj, o, h, l, c, atr, k, PIP)  # noqa: E731

    (ev,) = step(1)
    assert (ev.kind, ev.side, obj.state) == ("B2_BREAK", "SHORT", "BROKEN")
    assert abs(ev.stop - 1.1017) < 1e-12
    (ev,) = step(2)
    assert (ev.kind, ev.side) == ("T2_BREAK_CONFIRM", "SHORT")
    assert abs(ev.stop - 1.1017) < 1e-12
    assert step(3) == []
    assert (obj.state, obj.retest_events) == ("RETESTING", 1)
    (ev,) = step(4)
    assert (ev.kind, ev.side, obj.state) == ("T1_BREAK_RETEST", "SHORT", "CONFIRMED")
    assert abs(ev.stop - 1.1005) < 1e-12
    attrs = dict(ev.attrs)
    assert attrs["t_confirm_kind"] == "BODY"
    assert attrs["t_retest_events"] == 1
    assert attrs["t_break_body50"] == 1
    assert is_terminal(obj)


def test_failed():
    obj = sup_object()
    out = run_script(obj, [FAR, BREAK, (1.0992, 1.1015, 1.0991, 1.1012)])
    assert out[2] == []
    assert obj.state == "FAILED"


def test_expired_without_retest():
    rows = [FAR, BREAK] + [LOW] * 37
    obj = sup_object()
    atr = const_atr(len(rows))
    o, h, l, c = (list(x) for x in zip(*rows))
    seen = []
    for k in range(1, len(rows)):
        seen.append(_kinds(step_object(obj, o, h, l, c, atr, k, PIP)))
        # ブレイク (k=1) の後の 36 本目 = k=37 までは BROKEN、37 本目で期限切れ
        assert obj.state == ("BROKEN" if k <= 37 else "EXPIRED")
    assert seen == [["B2_BREAK"], ["T2_BREAK_CONFIRM"]] + [[]] * 36


def test_expired_after_retest_wait():
    wait = (1.0990, 1.0992, 1.0986, 1.0990)
    rows = CONFIRM[:4] + [wait] * 13
    obj = sup_object()
    atr = const_atr(len(rows))
    o, h, l, c = (list(x) for x in zip(*rows))
    for k in range(1, len(rows)):
        events = step_object(obj, o, h, l, c, atr, k, PIP)
        if k >= 4:
            assert events == []
            assert obj.state == ("RETESTING" if k < 16 else "EXPIRED")


def test_third_retest_event_expires():
    retest = (1.0990, 1.0998, 1.0989, 1.0997)  # 確認足にならない戻り
    rows = [FAR, BREAK, LOW, retest, LOW, LOW, LOW, retest, LOW, LOW, LOW, retest]
    obj = sup_object()
    out = run_script(obj, rows)
    assert obj.retest_events == 3
    assert obj.state == "EXPIRED"
    assert out[11] == []


def test_touch_and_break_exclusive():
    rng = np.random.default_rng(0)
    obj = sup_object()
    res = res_object()
    n_touch = n_break = 0
    for _ in range(5000):
        o, c = L + rng.normal(0, 6, 2) * PIP
        h = max(o, c) + abs(rng.normal(0, 4)) * PIP
        l = min(o, c) - abs(rng.normal(0, 4)) * PIP
        atr_k = float(rng.uniform(0.1, 30)) * PIP
        for target in (obj, res):
            touch, broke = classify_bar(target, o, h, l, c, atr_k)
            assert not (touch and broke)
            n_touch += touch
            n_break += broke
    assert n_touch > 0 and n_break > 0


def test_touch_event_grouping():
    touch = (1.1012, 1.1013, 1.1002, 1.1008)
    rows = [FAR] * 10
    for k in (2, 3, 5):
        rows[k] = touch
    rows[9] = touch
    obj = sup_object()
    out = run_script(obj, rows)
    b1 = [k for k, ev in enumerate(out) if "B1_TOUCH" in _kinds(ev)]
    assert b1 == [2, 9]
    assert obj.touch_events == 2
    obj = sup_object()
    run_script(obj, rows[:9])
    assert obj.touch_events == 1


def _mirror(rows):
    return [(2 * L - o, 2 * L - l, 2 * L - h, 2 * L - c) for o, h, l, c in rows]


def test_res_mirror():
    flip = {"LONG": "SHORT", "SHORT": "LONG"}
    for rows in (REJECT, CONFIRM):
        a = run_script(sup_object(), rows)
        obj = res_object()
        assert obj.side == "RES"
        b = run_script(obj, _mirror(rows))
        assert [_kinds(x) for x in a] == [_kinds(x) for x in b]
        assert sum(len(x) for x in a) >= 2
        for x, y in zip(a, b):
            for p, q in zip(x, y):
                assert q.side == flip[p.side]
                assert abs(q.stop - (2 * L - p.stop)) < 1e-12


def test_no_event_on_creation_or_nan_atr():
    obj = sup_object()
    o, h, l, c = (list(x) for x in zip(BREAK, BREAK))
    assert step_object(obj, o, h, l, c, const_atr(2), 0, PIP) == []
    assert step_object(obj, o, h, l, c, np.full(2, np.nan), 1, PIP) == []
    assert obj.state == "INTACT"


def test_levelbook_rearm_and_drop():
    ctx = small_ctx()
    book = LevelBook(ctx, "M5")
    atr = ctx.store.tfs["M5"].atr
    rearmed = dropped = 0
    previous: set[str] = set()
    for k in range(3000):
        events = book.step(k)
        if not atr[k] > 0:
            assert events == []
            continue
        keys = {level_key(lv) for lv in levels_asof(ctx.store, "M5", k).levels}
        assert set(book.objects) == keys
        assert not any(is_terminal(o) for o in book.objects.values())
        dropped += len(previous - keys)
        previous = keys
        for obj, _ in events:
            if is_terminal(obj):
                new = book.objects[obj.key]
                assert (new.gen, new.created_k) == (obj.gen + 1, k)
                rearmed += 1
    assert rearmed > 0 and dropped > 0
