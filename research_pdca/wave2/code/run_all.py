"""python run_all.py --stage port|bench|stab|pack|train|test|late|charts|report
late needs PDCA_OPEN_CONFIRM=1 and out/FREEZE.json."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGES = {"port": [["verify_old_port.py"]], "bench": [["bench_score.py"]], "stab": [["stability.py"]],
          "pack": [["pack.py", "make"], ["pack.py", "fit"], ["vision2/make.py"]], "train": [["trade.py", "TRAIN"]],
          "test": [["trade.py", "TEST"]], "late": [["trade.py", "LATE"]], "charts": [["chartpack.py"]],
          "report": [["report.py"]]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=STAGES)
    for cmd in STAGES[ap.parse_args().stage]:
        os.environ.setdefault("OMP_NUM_THREADS", "1")
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
        subprocess.check_call([sys.executable, "-B", str(HERE / cmd[0]), *cmd[1:]])
