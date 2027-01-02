"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 35 回:r33_late.py の計算をそのまま N=1,2,3,6,8 時間で行い、mfe_R / mae_R の列を足す。表を作るだけ。合計・勝率は計算しない。
  python -B r35_late.py"""
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r33_late as R                                                            # noqa: E402

np, pd, F = R.np, R.pd, R.F
NS = (1, 2, 3, 6, 8)
EXTRA = (" | r35: N=1,2,3,6,8. mfe_R / mae_R: best / worst price from the signal minute to the late entry (bars before "
         "the late bar, plus its open) on Bid (SELL Ask), as (price-signal_price) in favour / |signal_price-s4|, signed "
         "(mae_R negative = adverse), not clipped at 0; blank if alive=0")


def late_table(ns, m, sig):
    """r33_late.main() を中身を変えずに呼ぶ。出力先だけ一時フォルダにして、文字のまま読み戻す。"""
    with tempfile.TemporaryDirectory() as d:
        keep = R.NS, R.F, R.signals
        R.NS, R.signals = ns, lambda: sig
        R.F = SimpleNamespace(load_m1=lambda: m, CUT=F.CUT, LIFE=F.LIFE, TABLES=Path(d))
        try:
            with redirect_stdout(io.StringIO()):
                R.main()
        finally:
            R.NS, R.F, R.signals = keep
        return pd.read_csv(Path(d) / "r33_late.csv", comment="#", dtype=str, keep_default_na=False)


def main():
    m, sig = F.load_m1(), R.signals()
    assert m.DateTime.max() < F.CUT
    out = late_table(NS, m, sig)
    T = m.DateTime.values
    BO, BH, BL, AO, AH, AL = (m[c].values for c in ("BidOpen", "BidHigh", "BidLow", "AskOpen", "AskHigh", "AskLow"))
    mfe, mae = [], []
    for r in out.itertuples():
        if r.alive != "1":
            mfe.append("")
            mae.append("")
            continue
        sg = 1 if r.side == "buy" else -1
        E, S = float(r.signal_price), float(r.s4)
        i, a = (int(np.searchsorted(T, np.datetime64(pd.Timestamp(t)))) for t in (r.signal_utc, r.late_utc))
        O, H, L = (BO, BH, BL) if sg > 0 else (AO, AH, AL)
        hi, lo = np.append(H[i:a], O[a]).max(), np.append(L[i:a], O[a]).min()
        best, worst = (hi, lo) if sg > 0 else (lo, hi)
        mfe.append(round(float(sg * (best - E) / abs(E - S)), 3))
        mae.append(round(float(sg * (worst - E) / abs(E - S)), 3))
    out["mfe_R"], out["mae_R"] = mfe, mae
    with open(F.TABLES / "r35_late.csv", "w", encoding="utf-8") as fh:
        fh.write(R.RULES + EXTRA + "\n")
        out.to_csv(fh, index=False)
    print("rows", len(out), "per N", out.N.value_counts().to_dict())


if __name__ == "__main__":
    main()
