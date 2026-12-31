"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride50_closer.csv の X=0.3・W=30・S=swing・entered・rr_ok=yes を描く(40 回を超えるなら new_entry_utc 順で 1 つおき)。
形は dride49_pics.py と同じ(新しい入る足まで)。元の損切りは灰色の細い破線。出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride50_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402

base.DOC = ROOT / "docs/research/v9_maride/dride50"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
X, W, S = 0.3, 30, "swing"
_panel = base.panel


def panel(ax, f, q, title):
    title += "   縦の点線: 紫 = 元の合図、緑がかった青 = 確かめの足 / 灰 = 元の損切り"
    _panel(ax, f, q, title)
    for when, color in ((q.signal_utc, "#8030a0"), (q.entry_utc, "#008b8b")):
        i = f.index.searchsorted(when - pd.Timedelta("1min"), side="right") - 1
        if i >= 0:
            ax.axvline(i + .5, color=color, lw=1.4, ls=":", zorder=6)
    lo, hi = ax.get_ylim()
    if lo <= q.old_stop <= hi:
        ax.axhline(q.old_stop, color="#808080", lw=.9, ls="--", zorder=1.5)
        ax.text(.005, q.old_stop, f"元の損切り {q.old_stop:.3f}", color="#606060", fontsize=9, va="bottom",
                transform=ax.get_yaxis_transform(), zorder=7)
    else:
        ax.set_title(ax.get_title(loc="left") + f"(元の損切り {q.old_stop:.3f} は枠の外)", fontsize=11, loc="left")


base.panel = panel


def select():
    use = KEY + ["X", "W", "S", "status", "rr_ok", "new_entry_utc", "new_entry_price", "new_stop_price",
                 "new_stop_pips", "new_target_pips"]
    d = pd.read_csv(base.TAB / "dride50_closer.csv", comment="#", usecols=use, parse_dates=["entry_utc", "new_entry_utc"])
    d = d[(d.X == X) & (d.W == W) & (d.S == S) & (d.status == "entered") & (d.rr_ok == "yes")]
    d = d.sort_values(["new_entry_utc", "entry_utc", "row", "N"])
    p = d if len(d) <= 40 else d.iloc[::2]
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", parse_dates=["entry_utc"],
                    usecols=KEY + ["stop_price", "target_price", "range_top", "range_bot", "line"])
    p = p.merge(t, on=KEY, how="left", validate="one_to_one")
    assert p.stop_price.notna().all()
    p.insert(0, "name", [f"Y{i + 1:02d}" for i in range(len(p))])
    p["signal_utc"], p["old_stop"] = p.entry_utc, p.stop_price
    p["entry_utc"], p["entry_price"], p["stop_price"] = p.new_entry_utc, p.new_entry_price, p.new_stop_price
    p["stop_pips"], p["target_pips"] = p.new_stop_pips, p.new_target_pips
    p["rr"] = p.target_pips / p.stop_pips
    assert all(picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price, r.target_price)[0]
               for r in p.itertuples())
    print("pool", len(d), "->", len(p), "same side+entry time", int(p.duplicated(["side", "entry_utc"]).sum()),
          "stop = original (drawn lines overlap)", int(((p.stop_price - p.old_stop).abs() < 1e-6).sum()))
    return p


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, m1)
    key = p[["name"] + KEY].assign(entry_utc=p.signal_utc, new_entry_utc=p.new_entry_utc, X=X, W=W, S=S)
    with open(base.TAB / "dride50_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at new_entry_utc. X=0.3, W=30, S=swing, "
                 "status=entered, rr_ok=yes rows of dride50_closer.csv in new_entry_utc order (all if <=40, else every "
                 "2nd). entry_utc = original signal time. Join on row,N,rng_rule,side,entry_utc,X,W,S.\n")
        key.to_csv(fh, index=False)
    files = list(base.DOC.glob("Y*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
