import dataclasses

from fx_monitor.execution.ledger import Ledger, verify_chain
from fx_monitor.execution.mark_loop import reconcile
from fx_monitor.execution.risk_gate import GateLimits
from fx_monitor.market import clock
from fx_monitor.market.bars import load_ohlc_csv
from tests.execution.helpers import (ACCOUNT, ALL_LEVELS, RETEST, cached, run, small_ctx,
                                     window)
from tests.helpers.c2 import small_h1_csv, small_p_h1


def test_replay_reconciles():
    result = cached(RETEST)
    rec = reconcile(result.ledger, small_ctx(), small_p_h1(), result.triggers)
    assert rec["n_closed"] >= 1 and rec["n_match"] == rec["n_closed"], rec["mismatches"]
    assert rec["mismatches"] == []
    assert result.n_signals == len(result.triggers)
    assert result.n_signals == result.n_taken + result.n_blocked + result.n_skipped
    assert sum(rec["not_taken"].values()) == result.n_signals - result.n_taken


def test_one_position_at_a_time():
    result = cached(ALL_LEVELS)
    held = 0
    for rec in result.ledger.records():
        held += {"OPEN": 1, "CLOSE": -1}.get(rec["type"], 0)
        assert 0 <= held <= 1
    blocked = [r["payload"] for r in result.ledger.records("SIGNAL")
               if r["payload"]["decision"] != "TAKE"]
    assert any(s["first_block"] == "MAX_OPEN" for s in blocked)
    assert any(s["first_block"] == "POSITION_OPEN" for s in blocked)
    # 時刻で見ても重ならない
    opens = {r["payload"]["position_id"]: r["payload"]["fill"]["fill_t"]
             for r in result.ledger.records("OPEN")}
    spans = sorted((opens[p["position_id"]], p["fill"]["fill_t"])
                   for p in result.ledger.closed_trades())
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))


def test_signal_written_before_open():
    records = cached(ALL_LEVELS).ledger.records()
    opens = [(n, r) for n, r in enumerate(records) if r["type"] == "OPEN"]
    assert opens
    for n, rec in opens:
        before = records[n - 1]
        assert before["type"] == "SIGNAL" and before["payload"]["decision"] == "TAKE"
        assert before["payload"]["trigger_id"] == rec["payload"]["trigger_id"]


def test_daily_limit_blocks_following_signals():
    result = run(ALL_LEVELS, limits=GateLimits(daily_loss_r=-1.0))
    closes = result.ledger.closed_trades()
    blocked = [r["payload"] for r in result.ledger.records("SIGNAL")
               if r["payload"]["first_block"] == "DAILY_LOSS"]
    assert blocked
    for s in blocked:
        day = clock.trading_day_start(s["t"])
        lost = sum(p["r"] for p in closes if day <= p["fill"]["fill_t"] <= s["t"])
        assert lost <= -1.0 and s["state"]["r_today"] == lost


def test_replay_deterministic(tmp_path):
    for name in ("a.jsonl", "b.jsonl"):
        run(ledger=Ledger(tmp_path / name))
    assert (tmp_path / "a.jsonl").read_bytes() == (tmp_path / "b.jsonl").read_bytes()
    assert verify_chain(tmp_path / "a.jsonl") == (True, None)


def test_replay_never_reads_after_t_to(tmp_path):
    t_from, end = window()
    t_to = (t_from + end) // 2
    bars = load_ohlc_csv(small_h1_csv(), "H1")
    lines = small_h1_csv().read_text(encoding="utf-8").splitlines()
    changed = [lines[0]]
    n_changed = 0
    for line, t_close in zip(lines[1:], bars.t_close.tolist()):
        if t_close > t_to:
            t, *prices = line.split(",")
            line = ",".join([t] + [f"{float(p) + 1.0:.6f}" for p in prices])
            n_changed += 1
        changed.append(line)
    assert n_changed > 500
    other = tmp_path / "h1.csv"
    other.write_text("\n".join(changed) + "\n", encoding="utf-8", newline="")
    run(ledger=Ledger(tmp_path / "a.jsonl"), t_to=t_to)
    run(ledger=Ledger(tmp_path / "b.jsonl"), t_to=t_to, h1=other)
    assert (tmp_path / "a.jsonl").read_bytes() == (tmp_path / "b.jsonl").read_bytes()


def test_balance_feeds_sizing():
    account = dataclasses.replace(ACCOUNT, unit_step=1)
    result = run(ALL_LEVELS, account=account)
    balance, lost, after_loss = account.balance, False, 0
    for rec in result.ledger.records():
        p = rec["payload"]
        if rec["type"] == "CLOSE":
            balance += p["pnl_account"]
            lost = lost or balance < account.balance
        elif rec["type"] == "OPEN":
            plan = p["plan"]
            per_unit = abs(plan["entry"] - plan["stop"]) * account.quote_to_account
            budget = balance * account.risk_pct
            assert budget - per_unit - 1e-6 < plan["units"] * per_unit <= budget + 1e-9
            after_loss += lost and balance < account.balance
    assert after_loss > 0


def test_closed_range_is_refused():
    import pytest

    _t_from, end = window()
    with pytest.raises(ValueError, match="閉じています"):
        run(t_to=end + 3600)
