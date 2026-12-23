import json

import pytest

from fx_monitor.execution.ledger import Ledger, LedgerError, verify_chain


def _three(path):
    ledger = Ledger(path)
    for n in range(3):
        ledger.append("SIGNAL", {"trigger_id": f"t{n}", "t": n})
    return ledger


def _close(position_id, pnl, t=10):
    return {"position_id": position_id, "pnl_account": pnl, "r": -1.0, "fill": {"fill_t": t}}


def test_chain_and_verify(tmp_path):
    path = tmp_path / "a.jsonl"
    _three(path)
    assert verify_chain(path) == (True, None)
    lines = path.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[1])
    rec["payload"]["t"] = 99
    lines[1] = json.dumps(rec, sort_keys=True, separators=(",", ":"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
    assert verify_chain(path) == (False, 2)


def test_append_only_reopen(tmp_path):
    path = tmp_path / "a.jsonl"
    _three(path)
    before = path.read_bytes()
    rec = Ledger(path).append("RUN_END", {"t": 3})
    assert rec["seq"] == 4 and path.read_bytes().startswith(before)
    assert verify_chain(path) == (True, None)


def test_reopen_broken_raises(tmp_path):
    path = tmp_path / "a.jsonl"
    _three(path)
    path.write_text(path.read_text(encoding="utf-8").replace("t1", "tX"), encoding="utf-8",
                    newline="")
    with pytest.raises(LedgerError):
        Ledger(path)
    path.write_text("{half", encoding="utf-8")
    assert verify_chain(path) == (False, 1)


def test_balance_and_open_positions():
    ledger = Ledger(None)
    ledger.append("RUN_START", {"account": {"balance": 1_000_000}})
    ledger.append("OPEN", {"position_id": "a"})
    ledger.append("OPEN", {"position_id": "b"})
    ledger.append("CLOSE", _close("a", -4800.0))
    assert ledger.balance() == 995200
    assert len(ledger.open_positions()) == 1
    assert [p["position_id"] for p in ledger.closed_trades()] == ["a"]


def test_no_wallclock_in_records(tmp_path):
    _three(tmp_path / "a.jsonl")
    _three(tmp_path / "b.jsonl")
    assert (tmp_path / "a.jsonl").read_bytes() == (tmp_path / "b.jsonl").read_bytes()


def test_memory_ledger_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _three(None)
    assert list(tmp_path.iterdir()) == []
