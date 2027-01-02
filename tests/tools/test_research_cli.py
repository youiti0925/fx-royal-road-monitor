import json

from fx_monitor.research.splits import T_DISCOVERY_START, T_VALIDATION_START
from fx_monitor.tools import research_build, research_report
from tests.helpers.synth import make_h1_from_m5, make_m5

CANDIDATE = {"slot": "A", "desc_ja": "テスト", "tf": "M5", "kinds": "ALL", "exit_id": "X_P10_10",
             "cost_tag": "x1", "filter": {"col": "c_groups_tech", "op": ">=", "value": 2},
             "discovery": {"n": 100, "win_rate": 0.6, "breakeven": 0.5, "exp_r": 0.1,
                           "exp_r_lo_w": 0.01, "exp_r_hi_w": 0.2}}


def _csv(path, bars):
    from datetime import datetime, timezone

    lines = ["t_utc,open,high,low,close"]
    for t, o, h, l, c in zip(bars.t.tolist(), bars.o, bars.h, bars.l, bars.c):
        stamp = datetime.fromtimestamp(t, timezone.utc)
        lines.append(f"{stamp},{o:.6f},{h:.6f},{l:.6f},{c:.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _inputs(tmp_path, start_t):
    m5 = make_m5(1500, 0, start_t=start_t, sigma_pips=4.0)
    _csv(tmp_path / "m5.csv", m5)
    _csv(tmp_path / "h1.csv", make_h1_from_m5(m5))
    return ["--m5", str(tmp_path / "m5.csv"), "--h1", str(tmp_path / "h1.csv"),
            "--events", str(tmp_path / "none.csv")]


def _candidates(state, items):
    path = state / "prereg" / "candidates_c1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"candidates": items}, ensure_ascii=False), encoding="utf-8")
    return path


def test_validation_requires_candidates(tmp_path):
    assert research_build.main(["--split", "VALIDATION", "--state", str(tmp_path)]) == 2


def test_validation_with_no_candidates_computes_nothing(tmp_path):
    args = ["--split", "VALIDATION", "--state", str(tmp_path / "s")]
    args += _inputs(tmp_path, T_VALIDATION_START)
    _candidates(tmp_path / "s", [])
    assert research_build.main(args) == 0
    assert not (tmp_path / "s/validation").exists()
    assert "候補なし" in (tmp_path / "s/validation_log.jsonl").read_text(encoding="utf-8")


def test_validation_runs_once(tmp_path):
    state = tmp_path / "s"
    args = ["--split", "VALIDATION", "--state", str(state)]
    args += _inputs(tmp_path, T_VALIDATION_START)
    _candidates(state, [CANDIDATE])
    assert research_build.main(args) == 0
    assert research_build.main(args) == 2
    assert research_build.main(args + ["--force-revalidate", "テスト"]) == 0
    log = (state / "validation_log.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(log) == 2
    assert json.loads(log[1])["reason"] == "テスト"
    assert json.loads(log[1])["run"] == 2


def test_report_does_not_overwrite_candidates(tmp_path):
    state = tmp_path / "s"
    inputs = _inputs(tmp_path, T_DISCOVERY_START)
    assert research_build.main(["--split", "DISCOVERY", "--state", str(state)] + inputs) == 0
    path = _candidates(state, [CANDIDATE])
    before = path.read_bytes()
    out = tmp_path / "report.md"
    assert research_report.main(["--state", str(state), "--out", str(out)]) == 0
    assert path.read_bytes() == before
    assert out.exists()
    assert research_build.main(["--split", "VALIDATION", "--state", str(state)] + inputs) == 0
    assert research_report.main(["--state", str(state), "--out", str(out)]) == 0
    assert "検証の記録（validation_log.jsonl）: 1 回" in out.read_text(encoding="utf-8")


def test_cli_help_exits_zero(capsys):
    assert research_build.main(["--help"]) == 0
    assert research_report.main(["--help"]) == 0
