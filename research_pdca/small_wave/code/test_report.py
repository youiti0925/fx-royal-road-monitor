"""report.py の表を作る部品を、作り物の足と入りだけで動かして確かめる。本物の値段は読まない(読もうとしたら止める)。 python test_report.py"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data
import report


def stop(*a, **k):
    raise AssertionError("作り物の試験で本物の値段を読もうとした")


data._read = data.load_bars = stop


def test():
    n = 3000
    rng = np.random.default_rng(7)
    c = 100 + np.cumsum(rng.normal(0, 0.02, n))
    t = (np.datetime64("2000-01-03T00:00") + np.arange(n) * np.timedelta64(1, "m")).astype("datetime64[ns]")
    q = dict(t=t, bo=c, bh=c + 0.03, bl=c - 0.03, ao=c + 0.01, ah=c + 0.04, al=c - 0.02)
    end = pd.Series(t + np.timedelta64(1, "m"))
    bars = {tf: pd.DataFrame(dict(c=c, atr=np.full(n, 0.05), end=end)) for tf in ("M1", "M5", "M15")}
    ctx = SimpleNamespace(near_release=lambda x: False, h4_end=end.values, h4_dir=np.ones(n, int))
    spread = (t, np.ones(n))
    rows = [dict(ladder="P05", side="long" if k % 2 else "short", time=str(pd.Timestamp(t[i])), etype="抜け", form="C2", entry=float(c[i]),
                 stop=float(c[i]) - (0.1 if k % 2 else -0.1), wave_end=float(c[i]) + (0.3 if k % 2 else -0.3), spread_pips=1.0,
                 level=float(c[i]), low_i=i - 10, axes=2, five=3) for k, i in enumerate(range(100, 2000, 200))]
    table = report.settle(q, rows, 0.0)
    assert set(table.result) <= {"win", "loss", "open"} and len(table) == len(rows)
    text = report.line("試し", table)
    assert "損益がゼロになる勝率" in text and "95%の幅" in text
    real_b01 = report.V.V["B01"]
    report.V.V["B01"] = "3"
    res = report.controls(np.random.default_rng(1), bars, ctx, q, spread, rows, 0.0)
    report.V.V["B01"] = real_b01
    assert len(report.show_controls(res, table)) == 3
    assert "二番底" in report.reason(rows[0])
    print("test_report OK")


if __name__ == "__main__":
    test()
