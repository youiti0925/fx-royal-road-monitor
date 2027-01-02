"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方・実験。
dride60_scenes.csv の rr>=2 のうち、dride60_key.csv にない 67 場面を in_utc 順に描く。入った足より右は描かない。
dride60_pics.draw(scripts/picture_gate を使う)と同じ形に、60 分足の 20 本平均と、5 分足の段の合図の 60 分足の始まりの線を足す。
結果の表は読まない。
  python -B research_pdca/v9_maride/code/dride61_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/picture_gate を読み込んで使う)

sc = p60.sc
p60.DOC = p60.ROOT / "docs/research/v9_maride/dride61"
_panel = p60.panel
NOW = {}  # 描いている場面の 60 分足の平均(入る時より前の足だけ)


def panel(ax, f, q, title):
    if title.startswith("60分足"):
        _panel(ax, f, q, title + "、青緑の線 = 60分足の20本平均")
        v = NOW["sma1"].loc[f.index]
        ax.plot(np.arange(len(f)), v, color="#008b8b", lw=1.5, zorder=2.5)
        lo, hi = ax.get_ylim()
        if v.min() < lo or v.max() > hi:  # 平均線が枠から出る時は枠を広げ、右の字を線の高さへ置き直す
            lo, hi = min(lo, v.min() - (hi - lo) * .03), max(hi, v.max() + (hi - lo) * .03)
            ax.set_ylim(lo, hi)
            last = -1
            for text, val in zip(ax.texts, sorted([q.in_price, q.stop, q.target])):
                last = max((val - lo) / (hi - lo), last + .075)
                text.set_y(last)
    elif title.startswith("5分足"):
        _panel(ax, f, q, title + "。紫の点線 = 合図の60分足の始まり")
        i = f.index.searchsorted(q.signal_utc - sc.H)
        ax.axvline(i - .5, color="#8030a0", lw=1.3, ls=":", zorder=2)
    else:
        _panel(ax, f, q, title)


p60.panel = panel


def select():
    d = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = d[(d.status == "ok") & (d.rr >= 2)]
    done = pd.read_csv(sc.TAB / "dride60_key.csv", comment="#", usecols=["side", "in_utc"], parse_dates=["in_utc"])
    m = d.merge(done, on=["side", "in_utc"], how="left", indicator=True)
    p = m[m._merge == "left_only"].drop(columns="_merge").sort_values(["in_utc", "side"]).reset_index(drop=True)
    assert len(d) == 91 and len(done) == 24 and len(p) == 67
    p.insert(0, "name", [f"C{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    p60.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1, old = sc.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        past = m1.iloc[:m1.index.searchsorted(q.in_utc)]
        assert past.index.max() < q.in_utc
        h1 = sc.side_px(past, q.side).Close.resample("60min").last().dropna()
        NOW["sma1"] = h1.rolling(20, min_periods=1).mean()
        p60.draw(q, m1, old)
    with open(sc.TAB / "dride61_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at in_utc. The 67 rr>=2 rows of dride60_scenes.csv "
                 "that are not in dride60_key.csv, in in_utc order. No result columns.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    files = list(p60.DOC.glob("C*.png"))
    print("pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
