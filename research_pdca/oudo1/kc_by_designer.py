"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 41・43 の 41C(波形をそのまま読む)の答え合わせを 1 回だけ行う(AI 設計者)。"""
import sys, hashlib
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes/code"; sys.path.insert(0, str(V)); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import study_gate, conditions_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V.parent)
for f, h in (("step_kc_wave.py", "e2840ca7af8abb5f75d617748d52678ad385e234c87cc4895b304a845412325b"), ("../tables/step_kc_fixed.json", "ef6cd60bc5b16519e1f7fa886c11acd287c783cb0d94bbf1e31e195edda665e0")):
    if hashlib.sha256((V / f).read_bytes()).hexdigest() != h: sys.exit("止まる: 道具が固定した時と違う " + f)
import step_kc_wave
step_kc_wave.main(["--答え合わせ"])
