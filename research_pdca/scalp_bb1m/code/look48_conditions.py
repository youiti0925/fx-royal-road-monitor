"""実験。観測専用 / READY通知不可 / 売買未使用。
保存してある look48 の結果(count_look48.csv)に記録の列を並べて読むだけ。数え直さない。  python -B look48_conditions.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER.parent.parent / "scripts"))
import conditions_gate, looked_gate                            # noqa: E402,E401
import csv                                                     # noqa: E402
BANNER1 = conditions_gate.require(FOLDER)
with open(FOLDER / "tables" / "look_set.csv", encoding="utf-8") as f:
    BANNER2 = looked_gate.require(FOLDER, [r["id"] for r in csv.DictReader(x for x in f if not x.startswith("#"))])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd                                            # noqa: E402
from conditions import COLS, NUM                               # noqa: E402
from signals import NOTE, TABLES                               # noqa: E402


def main():
    t = pd.read_csv(TABLES / "count_look48.csv", comment="#")
    s = pd.read_csv(TABLES / "signals_3.csv", comment="#")
    m = t.merge(s[["id"] + COLS], on="id", how="left", validate="1:1")
    assert len(m) == len(t) == 47
    head = [f"# {NOTE}", BANNER1, BANNER2]
    with open(TABLES / "look48_conditions.csv", "w", encoding="utf-8") as f:
        f.write("".join(f"# {h.lstrip('# ')}\n" for h in head))
        m.to_csv(f, index=False, float_format="%.4f")
    med = s[s.break_by == "close"][NUM].median()

    def line(label, x):
        return f"{label}: {len(x)}回 {int((x.pips_cost05 > 0).sum())}勝 費用込み {x.pips_cost05.sum():+.1f}pips"

    out = head + ["", "47回だけ。まだ何も説明しない(数が少なく、結果を知った後で足した列)。中央値は終値の形の全部の合図の値。", ""]
    out += [line(f"m5_with {v}", m[m.m5_with == v]) for v in ("○", "×", "？")]
    for c in NUM:
        out += ["", line(f"{c} 中央値 {med[c]:.3f} 以下", m[m[c] <= med[c]]), line(f"{c} 中央値 {med[c]:.3f} より上", m[m[c] > med[c]])]
        if m[c].isna().any():
            out.append(line(f"{c} 値なし", m[m[c].isna()]))
    (TABLES / "look48_conditions_summary.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
