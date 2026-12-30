"""実験。観測専用 / READY通知不可 / 売買未使用。v6j の絵(line の形の型の入りのうち、新しい物と損切りが変わった物から12枚。時刻順の等間隔。選んでいない)。すべて判断の足まで。
python -B draw_j.py sheets   /   contact"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import draw_i as di                                          # noqa: E402  (v6i の絵をそのまま使い、損切りだけ差し替える)

db, dc, plt, v6, RED, ORG, GOLD = di.db, di.dc, di.plt, di.v6, di.RED, di.db.ORG, di.GOLD
_get, _left = di.get, di.left_panel


def get(c, row):
    m = _get(c, dict(row, stop=row["stop_swing"]))
    v = dict(m["v"], stop=float(row["stop"]), stop_pips=float(row["stop_pips"]), rr=float(row["rr"]), stop_swing=float(row["stop_swing"]), stop_swing_pips=float(row["stop_swing_pips"]))
    return dict(m, v=v, f=dict(m["f"], K56=bool(row["K56"])), ans=dict(m["ans"], K56=row["ans_K56"]), row=row)


def levels(ax, v, xr):
    for y, col, ls, t, x, ha in ((v["entry"], "black", ":", f"★入る {v['entry']:.3f}", xr, "right"),
                                 (v["stop"], RED, "--", f"損切り(線の内側) {v['stop']:.3f} = {v['stop_pips']}pips", -1.5, "left"),
                                 (v["stop_swing"], ORG, "-.", f"今までの損切り(山谷の外) {v['stop_swing']:.3f} = {v['stop_swing_pips']}pips", xr * .45, "center"),
                                 (v["target"], GOLD, "-.", f"利確 {v['target']:.3f}" if v["target"] is not None else "", xr, "right")):
        if y is None: continue
        ax.axhline(y, color=col, ls=ls, lw=1.6)
        ax.text(x, y, t, color=col, fontsize=13, va="bottom", ha=ha, bbox=dict(fc="white", ec="none", alpha=.75, pad=.3), zorder=13)


def left_panel(ax, c, m):
    _left(ax, c, m)
    lo, hi = ax.get_ylim(); y = m["v"]["stop_swing"]; pad = .04 * (hi - lo)
    ax.set_ylim(min(lo, y - pad), max(hi, y + pad))
    for t in ax.texts:
        if t.get_text().startswith("損切りはこの"): t.set_text("今まで" + t.get_text().replace("損切りは", "の損切りは"))


di.levels, di.get, db.get, dc.left_panel = levels, get, get, left_panel


def sheet(c, row):
    old = dc.plt.figure

    def figure(*a, **k):
        fig = old(*a, **k); save = fig.savefig

        def savefig(*p, **q):
            for t in fig.texts:
                s = t.get_text()
                if s.startswith("損切りは"):
                    t.set_text(f"損切り(斜め線の内側へ戻ったら)={row['stop_pips']}pips / 今まで(山谷の外・赤丸)={row['stop_swing_pips']}pips / 線から {row['chase']}pips")
                    t.set_color("black")
                if s.startswith("記録(止めない)"): t.set_text(s + f" / thin {row['thin']}({row['thin_ratio']}倍) / leg_before {row['leg_before']}")
            save(*p, **q)
        fig.savefig = savefig
        return fig
    dc.plt.figure = figure
    try: di.sheet(c, row)
    finally: dc.plt.figure = old


def pick():
    E = db.csv("entries_j_line_new").sort_values("time_utc").reset_index(drop=True)
    idx = [int((i + .5) * len(E) / 12) for i in range(12)]       # 全部が新しいか損切りが変わった物
    return E, E.iloc[idx]


if __name__ == "__main__":
    E, S = pick()
    if sys.argv[1] == "contact":
        db.contact(list(S.name), "contact_j")
    else:
        m1, c = v6.load_all()
        for row in S.to_dict("records"):
            sheet(c, row); print(row["name"], row["source"], row["size"], flush=True)
