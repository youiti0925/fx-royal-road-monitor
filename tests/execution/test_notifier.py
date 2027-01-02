import io

from fx_monitor.execution.notifier import (EVENTS, ConsoleNotifier, FileNotifier, NullNotifier,
                                           format_alert)


def test_console_and_file(tmp_path):
    stream = io.StringIO()
    ConsoleNotifier(stream).emit("一行")
    assert stream.getvalue() == "一行\n"
    notifier = FileNotifier(tmp_path / "n.txt")
    notifier.emit("a")
    notifier.emit("b\nc")
    assert (tmp_path / "n.txt").read_text(encoding="utf-8").splitlines() == ["a", "b c"]
    assert NullNotifier().emit("x") is None


def test_format_has_mogi_and_no_imperative():
    payload = {"t": 1736949600, "tf": "H1", "kind": "LB1_TOUCH", "side": "LONG",
               "currency": "JPY", "units": 16000, "risk_pips": 20.0, "risk_account": 4800.0,
               "blocks": ["DAILY_LOSS"], "price": 1.1, "outcome": "STOP", "pips": -20.5,
               "r": -1.02, "pnl_account": -4900.0}
    for event in EVENTS:
        for side in ("LONG", "SHORT"):
            text = format_alert(event, {**payload, "side": side})
            assert text.startswith("[模擬]")
            assert not any(w in text for w in ("買え", "売れ", "今すぐ"))
    assert "1.6 万通貨" in format_alert("SIGNAL_TAKE", payload)
