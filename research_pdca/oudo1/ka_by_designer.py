"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 41・42 の 41A(入った後の 15 列)の答え合わせを 1 回だけ行う(AI 設計者)。"""
import sys, hashlib
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes/code"; sys.path.insert(0, str(V)); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import study_gate, conditions_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V.parent)
if hashlib.sha256((V / "step_ka_judge.py").read_bytes()).hexdigest() != "080ce32134eac21b7d7e321cad5361a4791f09c5e91d8292758b337885f0154f": sys.exit("止まる: 道具が固定した時と違う")
import step_ka_judge
step_ka_judge.real()
