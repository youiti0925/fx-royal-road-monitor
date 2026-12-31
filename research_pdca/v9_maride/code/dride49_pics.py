"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride49_pullback.csv の X=0.5・W=30・P=60・entered・rr_ok=yes を描く(40 回以下なら全部、多ければ fill_utc 順で 1 つおき)。
形は dride48_pics.py と同じ。元の合図と確かめの足の時刻に点線の縦線。約定の足は約定した値段で打ち切る
(その 1 分の中の約定後の動きは描かない)。出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride49_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402

base.DOC = ROOT / "docs/research/v9_maride/dride49"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
X, W, P = 0.5, 30, 60
_panel = base.panel


def panel(ax, f, q, title):
    _panel(ax, f, q, title + "   点線の縦線: 紫 = 元の合図、緑がかった青 = 確かめの足")
    for when, color in ((q.signal_utc, "#8030a0"), (q.confirm_utc, "#008b8b")):
        i = f.index.searchsorted(when - pd.Timedelta("1min"), side="right") - 1
        if i >= 0:
            ax.axvline(i + .5, color=color, lw=1.4, ls=":", zorder=6)


base.panel = panel


def select():
    use = KEY + ["X", "W", "P", "status", "rr_ok", "confirm_utc", "fill_utc", "fill_price", "new_stop_pips", "new_target_pips"]
    d = pd.read_csv(base.TAB / "dride49_pullback.csv", comment="#", usecols=use,
                    parse_dates=["entry_utc", "confirm_utc", "fill_utc"])
    d = d[(d.X == X) & (d.W == W) & (d.P == P) & (d.status == "entered") & (d.rr_ok == "yes")]
    d = d.sort_values(["fill_utc", "entry_utc", "row", "N"])
    p = d if len(d) <= 40 else d.iloc[::2]
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", parse_dates=["entry_utc"],
                    usecols=KEY + ["entry_price", "stop_price", "target_price", "range_top", "range_bot", "line"])
    p = p.merge(t, on=KEY, how="left", validate="one_to_one")
    assert p.stop_price.notna().all()
    p.insert(0, "name", [f"W{i + 1:02d}" for i in range(len(p))])
    p["signal_utc"] = p.entry_utc
    p["level"] = p.entry_price
    p["entry_utc"], p["entry_price"] = p.fill_utc, p.fill_price
    p["stop_pips"], p["target_pips"] = p.new_stop_pips, p.new_target_pips
    p["rr"] = p.target_pips / p.stop_pips
    assert all(picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price, r.target_price)[0]
               for r in p.itertuples())
    print("pool", len(d), "->", len(p), "same side+fill time", int(p.duplicated(["side", "entry_utc"]).sum()))
    return p


def cut(q, m1):
    """約定の足を、指値の値段(元の入る値段)に届いた所で打ち切った 1 分足。"""
    m = m1.iloc[m1.index.searchsorted(q.entry_utc - pd.Timedelta("13D")):m1.index.searchsorted(q.entry_utc)].copy()
    t = q.entry_utc - pd.Timedelta("1min")
    assert m.index[-1] == t
    sg, s = (1, "Bid") if q.side == "BUY" else (-1, "Ask")
    o = m.at[t, s + "Open"]
    level = o if sg * (o - q.level) <= 0 else q.level
    m.at[t, s + "Close"] = level
    m.at[t, s + "High"], m.at[t, s + "Low"] = max(o, level), min(o, level)
    return m


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, cut(q, m1))
    key = p[["name"] + KEY].assign(entry_utc=p.signal_utc, confirm_utc=p.confirm_utc, fill_utc=p.fill_utc, X=X, W=W, P=P)
    with open(base.TAB / "dride49_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at the fill (fill bar drawn only from its open to "
                 "the limit price). X=0.5, W=30, P=60, status=entered, rr_ok=yes rows of dride49_pullback.csv in fill_utc "
                 "order (all if <=40, else every 2nd). entry_utc = original signal time. Join on row,N,rng_rule,side,entry_utc,X,W,P.\n")
        key.to_csv(fh, index=False)
    files = list(base.DOC.glob("W*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
