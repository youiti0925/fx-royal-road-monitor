"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride53 の 97 回のうち h4_sma20_slope_pips <= 4.5 の 57 回の、入った後の表(列は dride54_after と同じ)。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride55_after.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride54_after as t54  # noqa: E402
from dride48_delayed import END, KEY, TAB, load  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d55w")


def chosen():
    s = pd.read_csv(TAB / "dride53_state97.csv", comment="#", usecols=KEY + ["h4_sma20_slope_pips"], dtype=str)
    s = s[s.h4_sma20_slope_pips.astype(float) <= 4.5]
    r = pd.read_csv(TAB / "dride53_results.csv", comment="#", dtype=str)
    t = pd.read_csv(TAB / "dride41_entries.csv", comment="#", dtype=str,
                    usecols=KEY + ["entry_price", "stop_price", "target_price", "range_top", "range_bot", "rr"])
    d = s[KEY].merge(r, on=KEY, validate="one_to_one").merge(t, on=KEY, validate="one_to_one")
    d = d.assign(at=pd.to_datetime(d.entry_utc)).sort_values(["at", "row", "N"]).drop(columns="at")
    assert len(d) == len(s) == 57, len(s)
    return d


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    d = chosen().iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = t54.sides(m1)
    rows = [t54.after(q, data[q.side])[0] for q in d.itertuples(index=False)]
    note = t54.NOTE.replace("with h4_sma20_slope_pips > 4.5", "with h4_sma20_slope_pips <= 4.5 (57)")
    path = (WORK if n else TAB) / "dride55_after.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(note + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    if not n:
        assert list(rows[0]) == pd.read_csv(TAB / "dride54_after.csv", comment="#", nrows=0).columns.tolist()
    print("rows", len(rows), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
