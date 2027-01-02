"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは PREREG_dride106。AI の仮の決め方。
L001〜L072 の結果まで描いた絵と、後から足す列の表。作りは dride105k_reveal_pics.py のまま(中の判定は scripts/picture_gate)。
先の答え(dride106_blind)が書いてある時だけ動く。合計・勝率・平均は計算しない。pips は往復 0.5 pips を引いた値、pips_raw は引く前。
run_after(AI 仮):抜けた場面だけ。抜けたと決まった 5 分足の終値(Bid)から、その後 240 分の Bid の安値(買いの帯が下に抜けた)・高値(売り)まで、抜けた向きへ進んだ pips。
  python -B research_pdca/v9_maride/code/dride106r_pics.py table
  python -B research_pdca/v9_maride/code/dride106r_pics.py pics 1 36"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride105k_reveal_pics as rv  # noqa: E402

k, g, sc, H, M = rv.k, rv.g, rv.sc, rv.H, rv.M
picture_gate, pic_first = rv.picture_gate, rv.pic_first
NAME, CSV = "dride106_pick72.csv", "dride106_cols_after.csv"
DOC = sc.ROOT / "docs/research/v9_maride/dride106r"


def run_after(x, r, one):
    if r["result"] != "抜けた":
        return ""
    E = r["end_utc"]
    base = float(one[(one.index >= E - 5 * M) & (one.index < E)].BidClose.iat[-1]) if "BidClose" in one else float(one[(one.index >= E - 5 * M) & (one.index < E)].Close.iat[-1])
    w = one[(one.index >= E) & (one.index < E + 240 * M)]
    low, high = ("BidLow", "BidHigh") if "BidLow" in one else ("Low", "High")
    return round(float(base - w[low].min() if x.side == "買い" else w[high].max() - base) * 100, 1)


def main():
    pic_first.require("dride106_blind")
    g.load()  # 2024-02-01 以降の行は持たない
    q, m1, one = g.DATA["q"], g.DATA["m1"], g.DATA["one"]
    assert m1.index.max() < sc.END
    pick = k.read(NAME)
    assert len(pick) == 72
    if sys.argv[1] == "table":
        out = []
        for row in pick.itertuples():
            x, r, forms, res = rv.scene(row, q, m1, one)
            o = rv.table_row(row, x, forms, res)
            o.update(approach30=row.approach30, range24="" if pd.isna(row.range24) else row.range24, run_after=run_after(x, r, one),
                     data_cut_240=("○" if r["result"] == "抜けた" and r["end_utc"] + 240 * M > one.index[-1] + M else "×"))
            out.append(o)
        with open(sc.TAB / CSV, "w", encoding="utf-8", newline="") as fh:
            pd.DataFrame(out).to_csv(fh, index=False)
        print("rows", len(out), "columns", len(out[0]), "run_after filled", sum(o["run_after"] != "" for o in out), "cut", sum(o["data_cut_240"] == "○" for o in out))
        return
    first, last = int(sys.argv[2]), int(sys.argv[3])
    DOC.mkdir(parents=True, exist_ok=True)
    for row in pick.iloc[first - 1:last].itertuples():
        x, r, forms, res = rv.scene(row, q, m1, one)
        (DOC / f"{row.name}.png").write_bytes(rv.draw(x, r, forms, res, one))
    files = list(DOC.glob("L*.png"))
    print("pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
