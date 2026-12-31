"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。dride75 の「入った」回のうち、まだ絵が無い回を S25 から描き、key に行を足す。
  python -B research_pdca/v9_maride/code/dride75_pics_rest.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride75_pics as p75  # noqa: E402
import picture_gate  # noqa: E402,F401  (p75.draw の中で使う)

sc = p75.sc


def main():
    d = pd.read_csv(sc.TAB / "dride75_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc", "orig_in_utc"])
    p = d[d.state == "入った"].sort_values(["in_utc", "side"])
    key = pd.read_csv(sc.TAB / "dride75_key.csv", comment="#", parse_dates=["in_utc"])
    seen = set(zip(key.side, key.in_utc))
    total = len(p)
    p = p[[(a, b) not in seen for a, b in zip(p.side, p.in_utc)]].reset_index(drop=True)
    assert len(key) == 24 and len(p) == total - 24
    p.insert(0, "name", [f"S{25 + i:02d}" for i in range(len(p))])
    m1, old = sc.load()
    for i in range(len(p)):
        p75.draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride75_key.csv", "a", encoding="utf-8") as fh:
        p[["name", "side", "in_utc"]].to_csv(fh, index=False, header=False)
    R = p.R_pips.astype(float)
    print("added", len(p), "| key rows", len(pd.read_csv(sc.TAB / "dride75_key.csv", comment="#")))
    print("stop<5", p.name[R < 5].tolist(), "| stop>20", p.name[R > 20].tolist())
    print("line>=20", p.name[p.line_to_entry_pips >= 20].tolist(), "| stop inside box", p.name[p.stop_vs_line_pips < 0].tolist())
    print("wait>=180", p.name[p.wait_min >= 180].tolist(), "| wait<=10", p.name[p.wait_min <= 10].tolist())
    print("max png KB", max(f.stat().st_size for f in p75.DOC.glob("S*.png")) // 1000)


if __name__ == "__main__":
    main()
