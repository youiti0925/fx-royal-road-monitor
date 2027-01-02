"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride10_late.py と同じ計算・同じ列で、待つ時間だけ 4・6・8 時間。合計・勝ち負けは出さない。
  python -B dride11_late.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride10_late as L  # noqa: E402
from dride10_late import R, pd  # noqa: E402

NS = (4, 6, 8)


def table(ns):
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    T = m1.index.values
    col = {s + k: m1[s + k].to_numpy() for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}
    z = L.rows()
    t = pd.DataFrame([L.one(T, col, q, n) for q in z.itertuples() for n in ns])
    cols = ["row", "side", "N", "time_utc", "alive", "late_utc", "late_price", "pos_R", "g1"]
    for k in "AC":
        cols += [f"{c}_{k}" for c in ("valid", "stop", "stop_pips", "target_pips", "rr", "out_utc", "out_price",
                                      "out_reason")]
        cols += [f"{c}_{k}2" for c in ("out_utc", "out_price", "out_reason")]
    t = t[cols]
    for c in ("valid_A", "valid_C"):
        t[c] = t[c].astype("Int64")
    return z, t


def main():
    z, t = table(NS)
    with open(R.OUT / "dride11_late.csv", "w") as f:
        f.write(L.HEADER)
        t.to_csv(f, index=False)
    print("rows", len(z), "lines", len(t))
    for n in NS:
        a = t[(t.N == n) & (t.alive == 1)]
        print("N", n, "alive", len(a), "valid", {k: int(a[f"valid_{k}"].sum()) for k in "AC"})


if __name__ == "__main__":
    main()
