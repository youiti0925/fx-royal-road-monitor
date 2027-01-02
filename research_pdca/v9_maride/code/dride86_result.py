"""別ルートの実験。観測専用。決まりは全部 AI の仮の決め方。結果の表を作る(中身も合計も表示しない)。
  python -B research_pdca/v9_maride/code/dride86_result.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride86_scenes as s86  # noqa: E402


def main():
    d = pd.DataFrame(s86.build()["results"])[["form", "name", "src", "k", "r_reason", "r_pips", "r_minutes", "r_mfe_pips", "gap"]]
    with open(s86.sc.TAB / "dride86_result.csv", "w", encoding="utf-8") as fh:
        fh.write("# 絵を見る前に開かない。experiment only / not traded / AI-assumed. form a = first entry (k=0), p5 / p10 = re-entries. BUY Bid, SELL Ask, stop first, 10 days.\n")
        d.to_csv(fh, index=False)
    print("result rows written", len(d))


if __name__ == "__main__":
    main()
