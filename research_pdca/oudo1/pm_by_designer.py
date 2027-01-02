"""降り方と両側に仕掛ける形(追記 23・25・27・29)を 1 回だけ出す入口。計算・門・絵の点検は v7_scenes/code/step_pm_all.py の real() のまま。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import study_gate  # noqa: E402

if __name__ == "__main__":
    study_gate.require(Path(__file__).resolve().parent)
    sys.path.insert(0, str(ROOT / "research_pdca" / "v7_scenes" / "code"))
    import step_pm_all
    step_pm_all.real()
