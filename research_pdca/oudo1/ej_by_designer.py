"""実験。観測専用 / READY通知不可 / 売買未使用。手順 EJ(MOMENTUM_EXIT_PLAN.md、PREREG_ROYAL1 追記 23・25)を 1 回だけ動かす。所有者 M559 M792。計算は step_ej_before.run_real のまま。"""
import sys, json
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes"; sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "scripts"), str(V / "code")]
import study_gate, conditions_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V)
O = V / "tables/ROYAL1_EJ1.csv"
if O.exists(): raise SystemExit("もう 1 回動かした")
import step_ej_before as E
T, J = E.run_real()
T.to_csv(O, index=False, encoding="utf-8"); J.to_csv(V / "tables/ROYAL1_EJ1_JUDGE.csv", index=False, encoding="utf-8")
