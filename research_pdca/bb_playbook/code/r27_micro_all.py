"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 27 回:r22 の 290 回すべてについて、r26_micro と同じ定義の「入る直前の動き」。入る分より前の足だけ。勝ち負けの列は読まない。
  python -B r27_micro_all.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r26_micro as micro                                                   # noqa: E402
from signals import TABLES, PIP, np, pd                                     # noqa: E402

MIN = micro.MIN
COLS = ["row", "side", "entry_utc", "entry", "target_b"] + [f"{p}{i}" for p in ("s", "pips_s", "ok2x_b_s") for i in range(1, 5)]
NOTE = (micro.NOTE.replace("; dist_to_stop_pips/target=entry to s4/target_b", "")
        + "; move_480m/move_1440m=same as move_Nm (8h, 24h); range_240m=high-low of last 240 min; "
          "pos_in_range_240m=place of entry in that high-low, 1=extreme in trade direction, clipped to 0..1; "
          "dist_sN_pips=pips_sN of r22; in39=row is one of the 39 non-overlapping trades (rows of r23_path.csv)")


def rows():
    """-> (2024-02-01 より前の 1 分足, r22 の 290 回と in39)。"""
    m1 = micro.r18.read_long()
    assert m1.t.max() < pd.Timestamp("2024-02-01")
    e = pd.read_csv(TABLES / "r22_check_by_designer.csv", usecols=COLS, comment="#")
    e["t"] = pd.to_datetime(e.entry_utc)
    assert len(e) == 290 and e.row.is_unique and e.t.max() < pd.Timestamp("2024-02-01")
    took = pd.read_csv(TABLES / "r23_path.csv", comment="#", usecols=["picture", "row"])   # select() の 39 回
    assert len(took) == 39 and took.row.is_unique and set(took.row) <= set(e.row)
    e["in39"] = e.row.isin(took.row).astype(int)
    return m1.set_index("t"), e


def one(m1, q):
    sg, T = (1 if q.side == "buy" else -1), q.t
    rec, info = micro.measure(m1, type("Q", (), dict(side=q.side, t=T, entry=q.entry, s4=q.s4,
                                                    target_b=q.target_b, micro="", picture="")))
    for k in ("micro", "picture", "dist_to_stop_pips", "dist_to_target_pips"):
        del rec[k]
    b = m1.iloc[:m1.index.searchsorted(T)]
    b = b[b.index >= T - pd.Timedelta(days=4)]
    far = m1.iloc[:len(m1.index[m1.index < T])]
    far = far[far.index >= T - pd.Timedelta(days=10)]                # 週末・年末をまたぐので長めに
    for n in (480, 1440):
        then = far.bc[far.index <= T - (n + 1) * MIN].iat[-1]
        rec[f"move_{n}m"] = round(sg * (b.bc.iat[-1] - then) / PIP, 1)
    w = b[b.index >= T - 240 * MIN]
    hi, lo = w.bh.max(), w.bl.min()
    rec["range_240m"] = round((hi - lo) / PIP, 1)
    p = (q.entry - lo) / (hi - lo) if sg > 0 else (hi - q.entry) / (hi - lo)
    rec["pos_in_range_240m"] = round(float(np.clip(p, 0, 1)), 3)
    for i in range(1, 5):
        rec[f"dist_s{i}_pips"] = getattr(q, f"pips_s{i}")
    return dict(row=q.row, **rec, in39=q.in39), dict(info, raw_pos=p, bars240=len(w))


def main():
    m1, e = rows()
    got = [one(m1, q) for q in e.itertuples()]
    out = pd.DataFrame([r for r, _ in got])
    with open(TABLES / "r27_micro_all.csv", "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        out.to_csv(f, index=False)
    old = pd.read_csv(TABLES / "r26_micro.csv", comment="#")
    old = old.merge(pd.read_csv(TABLES / "r26_key.csv"), on=["micro", "picture"])
    old = old.merge(pd.read_csv(TABLES / "r23_path.csv", comment="#", usecols=["picture", "row"]), on="picture")
    j = old.merge(out, on="row", suffixes=("_old", ""))
    assert len(j) == 39
    bad = sum(int((abs(j[c] - j[c + "_old"]) > .1 + 1e-9).sum()) for c in ("move_240m", "from_extreme_240m"))
    print("rows", len(out), "mismatches", bad)
    assert bad == 0
    print("median move_240m", out.move_240m.median(), "dist_s4", out.dist_s4_pips.median())
    i = pd.DataFrame([i for _, i in got])
    print("pos outside 0..1:", int(((i.raw_pos < 0) | (i.raw_pos > 1)).sum()), "| bars in 240m <200:", int((i.bars240 < 200).sum()),
          "min", i.bars240.min(), "| last bar age max", i.last_age.max(), "| nan", int(out.isna().sum().sum()))
    print("same side+entry time rows:", int(e.duplicated(["side", "entry_utc"]).sum()))


if __name__ == "__main__":
    main()
