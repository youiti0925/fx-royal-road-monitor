"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride48_delayed.csv の X=0.3・W=15・entered・rr_ok=yes から 36 回を描く(新しい入る足まで。その先は描かない)。
時刻順で 4 つおきに取り、足りない分は 1 つずらしてもう一周(36 まで)。名前は new_entry_utc 順。
形は dride45_pics.py(dride41_pics.draw)と同じで、元の合図の時刻に点線の縦線を足す。出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride48_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402

base.DOC = ROOT / "docs/research/v9_maride/dride48"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
X, W, N = 0.3, 15, 36
_panel = base.panel


def panel(ax, f, q, title):
    """元の panel に、元の合図の足(終わり = 元の entry_utc)の右端の点線を足す。"""
    _panel(ax, f, q, title + "   紫の点線の縦線 = 元の合図の時刻")
    i = f.index.searchsorted(q.signal_utc - pd.Timedelta("1min"), side="right") - 1
    if i >= 0:
        ax.axvline(i + .5, color="#8030a0", lw=1.4, ls=":", zorder=6)


base.panel = panel


def select():
    use = KEY + ["X", "W", "status", "rr_ok", "new_entry_utc", "new_entry_price", "new_stop_pips", "new_target_pips"]
    d = pd.read_csv(base.TAB / "dride48_delayed.csv", comment="#", usecols=use, parse_dates=["entry_utc", "new_entry_utc"])
    d = d[(d.X == X) & (d.W == W) & (d.status == "entered") & (d.rr_ok == "yes")]
    d = d.sort_values(["new_entry_utc", "entry_utc", "row", "N"]).reset_index(drop=True)
    order = [i for k in range(4) for i in range(k, len(d), 4)][:N]
    p = d.iloc[sorted(order)]
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#",
                    usecols=KEY + ["stop_price", "target_price", "range_top", "range_bot", "line"], parse_dates=["entry_utc"])
    p = p.merge(t, on=KEY, how="left", validate="one_to_one")
    assert p.stop_price.notna().all()
    p.insert(0, "name", [f"V{i + 1:02d}" for i in range(len(p))])
    p["signal_utc"] = p.entry_utc
    p["entry_utc"], p["entry_price"] = p.new_entry_utc, p.new_entry_price
    p["stop_pips"], p["target_pips"] = p.new_stop_pips, p.new_target_pips
    p["rr"] = p.target_pips / p.stop_pips
    assert all(picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price, r.target_price)[0]
               for r in p.itertuples())
    print("pool", len(d), "->", len(p), "same side+new time", int(p.duplicated(["side", "entry_utc"]).sum()))
    return p


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, m1)
    key = p[["name"] + KEY[:-1]].assign(entry_utc=p.signal_utc, new_entry_utc=p.new_entry_utc, X=X, W=W)
    with open(base.TAB / "dride48_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at new_entry_utc. X=0.3, W=15, status=entered, "
                 "rr_ok=yes rows of dride48_delayed.csv in new_entry_utc order: every 4th, then the next offset, until 36. "
                 "entry_utc = original signal time. Join on row,N,rng_rule,side,entry_utc,X,W.\n")
        key.to_csv(fh, index=False)
    files = list(base.DOC.glob("V*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
