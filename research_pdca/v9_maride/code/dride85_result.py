"""別ルートの実験。観測専用。決まりは全部 AI の仮の決め方。結果の表を作る(中身も合計も表示しない)。
  python -B research_pdca/v9_maride/code/dride85_result.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride85_scenes as s85  # noqa: E402


def main():
    results = s85.build()[4]
    d = pd.DataFrame(results)[["form", "name", "src", "k", "r_reason", "r_pips", "r_minutes", "r_mfe_pips", "gap"]]
    with open(s85.sc.TAB / "dride85_result.csv", "w", encoding="utf-8") as fh:
        fh.write("# 絵を見る前に開かない。experiment only / not traded / AI-assumed. One row per form per entry. BUY Bid, SELL Ask, stop first, 10 days.\n")
        d.to_csv(fh, index=False)
    print("result rows", len(d), d.form.value_counts().to_dict())


if __name__ == "__main__":
    main()
