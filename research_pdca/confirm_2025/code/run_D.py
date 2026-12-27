"""python -B run_D.py repro | run   (rules: ../PREREG_ADDENDUM.md). Experiment. study_gate.py not passed.
Shape D = confirm_2024/code/confirm.py + zone_year2/check/own.py, both unedited on disk. confirm.py is executed
with the literal date window / output lines replaced in memory (REPS below lists every line touched).
repro = its published window (2024-02-01..2025-06-30), must be byte-identical to confirm_2024/tables.
run   = entries 2025-07-01..last bar. Once. The twin shape is NOT computed here."""
import gzip, sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parent / "confirm_2024/code/confirm.py"
T = pd.Timestamp
mode = sys.argv[1]
assert mode in ("repro", "run")

if mode == "repro":
    w = dict(PRE="D_repro_", WSTART=T("2024-02-01"), WCUT=T("2025-07-01"), WSTOP=(2025, 7), WYEARS=(2022, 2023, 2024, 2025),
             WSHAPES=(("s786", "main"), ("sstart", "twin")),
             WCUTS=[("2024-02..07", "2024-02-01", "2024-08-01"), ("2024-08..2025-01", "2024-08-01", "2025-02-01"),
                    ("2025-02..06", "2025-02-01", "2025-07-01")])
else:
    for f in ("summary", "random", "trades", "losses"):
        assert (HERE / f"tables/D_repro_{f}.csv").read_bytes() == (HERE.parent / f"confirm_2024/tables/{f}.csv").read_bytes(), f
    with gzip.open(HERE.parents[1] / "data/ohlc/fxcm_m1/USDJPY_m1_2026.csv.gz", "rt", encoding="utf-8-sig") as f:
        for line in f:
            pass
    last = pd.to_datetime(line.split(",")[0], format="%m/%d/%Y %H:%M:%S.%f")
    end = (last + pd.Timedelta("1min")).ceil("D")
    print("last bar", last, "cut", end)
    w = dict(PRE="D_", WSTART=T("2025-07-01"), WCUT=end, WSTOP=(2027, 1), WYEARS=(2022, 2023, 2024, 2025, 2026),
             WSHAPES=(("s786", "main"),),
             WCUTS=[("2025-07..12", "2025-07-01", "2026-01-01"), ("2026-01..06", "2026-01-01", "2026-07-01"),
                    ("2026-07..12", "2026-07-01", "2027-01-01")])

REPS = [
    ('HERE = Path(__file__).resolve().parents[1]\n', 'HERE = OUT\n'),
    ('assert not (HERE / "tables/summary.csv").exists()', 'assert not (HERE / f"tables/{PRE}summary.csv").exists()'),
    ('own.CUT = T("2025-07-01"); own.YEARS = {1: (T("2024-02-01"), T("2025-07-01"))}', 'own.CUT = WCUT; own.YEARS = {1: (WSTART, WCUT)}'),
    ('for y in (2022, 2023, 2024, 2025):', 'for y in WYEARS:'),
    ('if (int(line[6:10]), int(line[:2])) >= (2025, 7):', 'if (int(line[6:10]), int(line[:2])) >= WSTOP:'),
    ('assert m.t.max() < T("2025-07-01")', 'assert m.t.max() < WCUT'),
    ('for read, name in (("s786", "main"), ("sstart", "twin")):', 'for read, name in WSHAPES:'),
    ('''        cuts = [("2024-02..07", "2024-02-01", "2024-08-01"), ("2024-08..2025-01", "2024-08-01", "2025-02-01"),
                ("2025-02..06", "2025-02-01", "2025-07-01")]''', '        cuts = WCUTS'),
    ('HERE / "tables/summary.csv", index=False', 'HERE / f"tables/{PRE}summary.csv", index=False'),
    ('HERE / "tables/random.csv"', 'HERE / f"tables/{PRE}random.csv"'),
    ('HERE / "tables/trades.csv"', 'HERE / f"tables/{PRE}trades.csv"'),
    ('HERE / "tables/losses.csv"', 'HERE / f"tables/{PRE}losses.csv"'),
]
src = SRC.read_text()
for old, new in REPS:
    assert src.count(old) == 1, old
    src = src.replace(old, new)
sys.argv = [str(SRC), "new"]
exec(compile(src, str(SRC), "exec"), dict(w, OUT=HERE, __file__=str(SRC), __name__="__main__"))
