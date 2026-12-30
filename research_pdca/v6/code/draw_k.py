"""実験。観測専用 / READY通知不可 / 売買未使用。v6k の絵(bar の入りのうち、J の12枚と重ならない物から時刻順の等間隔で12枚。選んでいない)。すべて判断の足まで。
python -B draw_k.py sheets   /   contact"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import draw_j as dj                                          # noqa: E402  (v6j の絵をそのまま使い、損切りを3本にする)

di, db, dc, plt, v6, pd = dj.di, dj.db, dj.dc, dj.plt, dj.v6, dj.di.pd
RED, GOLD = dj.RED, dj.GOLD
BARC, LINEC, SWC = RED, "#0097a7", "#e67e00"       # 赤=bar / 青緑=line / 橙=swing
_get = dj.get


def get(c, row):
    m = _get(c, row)
    v = dict(m["v"], stop_line=float(row["stop_line"]), stop_line_pips=float(row["stop_line_pips"]))
    return dict(m, v=v)


def levels(ax, v, xr):
    sell = v["stop"] > v["entry"]
    out, inn = ("bottom", "top") if sell else ("top", "bottom")          # bar の字は線の外側、line の字は内側(重ならないように)
    for y, col, ls, lw, t, x, ha, va in (
            (v["entry"], "black", ":", 1.6, f"★入る {v['entry']:.3f}", xr, "right", "bottom"),
            (v["stop"], BARC, "-", 2.0, f"bar(合図の足の外) {v['stop']:.3f} = {v['stop_pips']}pips", -1.5, "left", out),
            (v["stop_line"], LINEC, "--", 1.8, f"line(線の内側) {v['stop_line']:.3f} = {v['stop_line_pips']}pips", xr * .42, "left", inn),
            (v["stop_swing"], SWC, "-.", 1.8, f"swing(山谷の外) {v['stop_swing']:.3f} = {v['stop_swing_pips']}pips", xr * .30, "left", out),
            (v["target"], GOLD, "-.", 1.6, "" if v["target"] is None else f"利確 {v['target']:.3f}", xr, "right", "bottom")):
        if y is None: continue
        ax.axhline(y, color=col, ls=ls, lw=lw)
        ax.text(x, y, t, color=col, fontsize=13, va=va, ha=ha, bbox=dict(fc="white", ec="none", alpha=.8, pad=.2), zorder=13)


di.levels, di.get, db.get = levels, get, get


def sheet(c, row):
    old = dc.plt.figure

    def figure(*a, **k):
        fig = old(*a, **k); save = fig.savefig

        def savefig(*p, **q):
            for t in fig.texts:
                s = t.get_text()
                if s.startswith("損切りは"):
                    t.set_text(f"損切り: bar={row['stop_pips']}pips(赤) / line={row['stop_line_pips']}pips(青緑) / swing={row['stop_swing_pips']}pips(橙・赤丸) / 線から {row['chase']}pips")
                    t.set_color("black")
                if s.startswith("利確"): t.set_text(s.replace("倍", "倍(bar の損切りで)", 1))
                if s.startswith("記録(止めない)"): t.set_text(s + f" / 足の安値高値と直近の山谷={row['bar_vs_swing']}")
            save(*p, **q)
        fig.savefig = savefig
        return fig
    dc.plt.figure = figure
    try: di.sheet(c, row)
    finally: dc.plt.figure = old


def pick():
    E = db.csv("entries_k_bar_new").sort_values("time_utc").reset_index(drop=True)
    seen = set(pd.read_csv(HERE / "LOOK_J_BY_DESIGNER.csv", comment="#").picture)
    pool = E[~E.j_name.isin(seen)].reset_index(drop=True)
    return pool, pool.iloc[[int((i + .5) * len(pool) / 12) for i in range(12)]]


def contact(names):
    from PIL import Image
    for n in range(0, len(names), 4):
        ims = [Image.open(dc.OUT / f"{nm}.png").convert("RGB") for nm in names[n:n + 4]]
        w, h = ims[0].size
        page = Image.new("RGB", (2 * w, 2 * h), "white")
        for j, im in enumerate(ims): page.paste(im, ((j % 2) * w, (j // 2) * h))
        page.save(dc.OUT / f"contact_k_{n // 4 + 1:02d}.png")


if __name__ == "__main__":
    E, S = pick()
    if sys.argv[1] == "contact":
        contact(list(S.name))
    else:
        m1, c = v6.load_all()
        for row in S.to_dict("records"):
            sheet(c, row); print(row["name"], row["source"], row["size"], flush=True)
