"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。dride74 でまだ絵にしていない箱戻りの回を R25 から描き、key に行を足す。
  python -B research_pdca/v9_maride/code/dride74_pics_rest.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402
import picture_gate  # noqa: E402,F401  (p74.draw の中で使う)

sc = p74.sc


def main():
    done, total = p74.select()
    r = pd.read_csv(sc.TAB / "dride74_result.csv", comment="#", parse_dates=["in_utc", "g_exit_utc", "h_reentry_utc"])
    s = pd.read_csv(sc.TAB / "dride74_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    keep = ["side", "in_utc", "g_reason", "g_pips", "g_minutes", "g_exit_utc", "h_reentry_utc", "h_reentry_price", "h_stop"]
    p = s.merge(r[keep], on=["side", "in_utc"])
    p = p[p.g_reason == "box"].sort_values(["in_utc", "side"])
    seen = set(zip(done.side, done.in_utc))
    p = p[[(a, b) not in seen for a, b in zip(p.side, p.in_utc)]].reset_index(drop=True)
    p.insert(0, "name", [f"R{len(done) + i + 1:02d}" for i in range(len(p))])
    key = pd.read_csv(sc.TAB / "dride74_key.csv", comment="#")
    assert len(key) == len(done) == 24 and len(p) == total - 24
    m1, old = sc.load()
    for i in range(len(p)):
        p74.draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride74_key.csv", "a", encoding="utf-8") as fh:
        p[["name", "side", "in_utc"]].to_csv(fh, index=False, header=False)
    print("added", len(p), "| key rows", len(pd.read_csv(sc.TAB / "dride74_key.csv", comment="#")))


if __name__ == "__main__":
    main()
