"""実験。観測専用 / READY通知不可 / 売買未使用。v6l の絵(残った型の入りの全部。12回より少ないので選んでいない)。すべて判断の足まで。
利確1(金)・利確2=型の高さぶん(桃)・target_far=今までの目標(茶)を3枚の図に描く。
python -B draw_l.py sheets [A B]   /   contact"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import draw_k as dk                                          # noqa: E402  (v6k の絵を使い、利確を3本にする)

di, db, dc, pd = dk.di, dk.db, dk.dc, dk.pd
TP1, TP2, FAR = "#b8860b", "#d81b60", "#6d4c41"
_get, _levels, _left, _right = dk.get, di.levels, dc.left_panel, db.right


def get(c, row):
    m = _get(c, row)
    v = dict(m["v"], target=float(row["target"]), tname=row["tname"], t_pips=float(row["t_pips"]), tj=-1, tp2=float(row["tp2"]), tp2_pips=float(row["tp2_pips"]),
             far=float(row["target_far"]), far_pips=float(row["far_pips"]), far_name=row["target_k_name"])
    ans = dict(m["ans"], K22=row["ans_K22"], K56=row["ans_K56"], K57=row["ans_K57"])
    return dict(m, v=v, ans=ans, f=dict(m["f"], K56=bool(row["K56"])))


def targets(ax, v, x=.99, grow=True, size=13):
    """3本の利確。図の高さの 1.5 倍より遠い物は線を描かず、端に字で書く(図がつぶれないように)。"""
    lo, hi = ax.get_ylim(); R = hi - lo
    items = (("利確1", v["target"], v["t_pips"], TP1, "-.", 2.4, x, "right"), ("利確2(型の高さ)", v["tp2"], v["tp2_pips"], TP2, "--", 1.8, .62, "right"),
             ("target_far(今までの目標)", v["far"], v["far_pips"], FAR, ":", 2.2, .36, "right"))
    if grow:
        ys = [y for _, y, *_ in items if lo - 1.5 * R <= y <= hi + 1.5 * R]
        lo, hi = min([lo] + [y - .05 * R for y in ys]), max([hi] + [y + .05 * R for y in ys]); ax.set_ylim(lo, hi)
    off = dict(up=0, down=0)
    tr = ax.get_yaxis_transform()
    for name, y, pips, col, ls, lw, xx, ha in items:
        t = f"{name} {y:.3f} = {pips}pips"
        if lo <= y <= hi:
            ax.axhline(y, color=col, ls=ls, lw=lw, zorder=9)
            ax.text(xx, y, t, transform=tr, color=col, fontsize=size, ha=ha, va="bottom", bbox=dict(fc="white", ec="none", alpha=.8, pad=.2), zorder=14, clip_on=False)
        else:
            d = "up" if y > hi else "down"
            yy = .985 - .045 * off[d] if d == "up" else .015 + .045 * off[d]
            off[d] += 1
            ax.text(.99, yy, f"{'↑' if d == 'up' else '↓'} {t}(図の外)", transform=ax.transAxes, color=col, fontsize=size, ha="right",
                    va="top" if d == "up" else "bottom", bbox=dict(fc="white", ec=col, alpha=.9, pad=.2), zorder=14)


def levels(ax, v, xr):
    _levels(ax, dict(v, target=None), xr)


def left_panel(ax, c, m):
    before = list(ax.figure.axes)
    _left(ax, c, m)
    targets(ax, m["v"])
    for a in ax.figure.axes:
        if a not in before and a is not ax: targets(a, m["v"])


def right(ax, c, m):
    _right(ax, c, m)
    v = m["v"]
    if m["s"]["nowave"]:
        lo, hi = ax.get_ylim()
        ax.axhline(v["entry"], color="black", ls=":", lw=1.6)
    targets(ax, v, size=12)


di.levels, dc.left_panel, db.right, db.get, di.get = levels, left_panel, right, get, get


def sheet(c, row):
    old = dc.plt.figure

    def figure(*a, **k):
        fig = old(*a, **k); save = fig.savefig

        def savefig(*p, **q):
            for t in fig.texts:
                s = t.get_text()
                if s.startswith("利確"):
                    d = s[s.index("向き"):] if "向き" in s else ""
                    t.set_text(f"利確1 {row['t_pips']}pips({row['tname']})={row['rr']}倍 / 利確2 {row['tp2_pips']}pips={row['rr_mm']}倍 / far {row['far_pips']}pips  {d}")
                    t.set_fontsize(13)
            save(*p, **q)
        fig.savefig = savefig
        return fig
    dc.plt.figure = figure
    try: dk.sheet(c, row)
    finally: dc.plt.figure = old


def pick():
    E = db.csv("entries_l_new").sort_values("time_utc").reset_index(drop=True)
    if len(E) <= 12: return E, E
    return E, E.iloc[[int((i + .5) * len(E) / 12) for i in range(12)]]


def contact(names):
    from PIL import Image
    for n in range(0, len(names), 4):
        ims = [Image.open(dc.OUT / f"{nm}.png").convert("RGB") for nm in names[n:n + 4]]
        w, h = ims[0].size
        page = Image.new("RGB", (2 * w, 2 * h), "white")
        for j, im in enumerate(ims): page.paste(im, ((j % 2) * w, (j // 2) * h))
        page.save(dc.OUT / f"contact_l_{n // 4 + 1:02d}.png")


if __name__ == "__main__":
    E, S = pick()
    if sys.argv[1] == "contact":
        contact(list(S.name))
    else:
        m1, c = dk.v6.load_all()
        a, b = (int(q) for q in sys.argv[2:4]) if len(sys.argv) > 3 else (0, len(S))
        for row in S.iloc[a:b].to_dict("records"):
            sheet(c, row); print(row["name"], row["source"], row["size"], flush=True)
