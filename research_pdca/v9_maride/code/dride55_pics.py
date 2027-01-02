"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride55_after.py の 57 回を dride54_pics と同じ絵にする(後から見る絵。picture_gate は dride54_pics.draw の中で使う)。
  python -B research_pdca/v9_maride/code/dride55_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride54_pics as p54  # noqa: E402  (scripts/picture_gate を読み込んで使う)
import dride55_after as tab  # noqa: E402

p54.DOC = p54.ROOT / "docs/research/v9_maride/dride55"


def main():
    p54.DOC.mkdir(parents=True, exist_ok=True)
    d = tab.chosen()
    qn = pd.read_csv(tab.TAB / "dride53_key.csv", comment="#", dtype=str).rename(columns={"name": "q_name"})
    p = d.merge(qn, on=tab.KEY, how="left", validate="one_to_one")
    assert p.q_name.notna().all()
    p.insert(0, "name_", [f"V{i + 1:02d}" for i in range(len(p))])
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = p54.base.load()
    data = tab.t54.sides(m1)
    for q in p.iloc[a:b].itertuples(index=False):
        p54.draw(q, m1, data)
    with open(tab.TAB / "dride55_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. AFTER-ENTRY pictures (result visible). The 57 entries of the 97 "
                 "with h4_sma20_slope_pips <= 4.5, in entry_utc order. q_name = picture in dride53.\n")
        p.rename(columns={"name_": "name"})[["name"] + tab.KEY + ["q_name"]].to_csv(fh, index=False)
    files = list(p54.DOC.glob("V*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
