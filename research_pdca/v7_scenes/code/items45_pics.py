"""実験。観測専用 / READY通知不可 / 売買未使用。「戻って返した」の行の絵(5分足と45項目の答え)。場面の記録で、入る所ではない。
python -B items45_pics.py DIR [枚数 [置き場所]]   (tables/items45_5days.csv の時刻の早い順)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Gp = _load("v7group", HERE / "code/group_pics.py")
B, S, P, read, np, pd, plt, dr = Gp.B, Gp.S, Gp.P, Gp.read, Gp.np, Gp.pd, Gp.plt, Gp.dr
from PIL import Image                                        # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_d"
NAMES = dict(pd.read_csv(HERE / "items45.csv").values)
OWNER = "K08 K03 K05 K06 K56 K30".split()
ACOL = {"○": "#1b7f3b", "×": "#c62828", "まだ": "#b26a00", "分からない": "#6a1b9a", "対象外": "#757575", "付けられない": "#9e9e9e"}


def one(d, r, L):
    T = np.datetime64(r.time_utc, "ns"); H = np.timedelta64(1, "h"); sg = 1 if r.side == "買い" else -1
    Q = L[(L.after_outcome == "戻って返した") & (L.after_back_t == r.time_utc) & (L.side == r.side)]
    broke = sorted(set(Q.time_utc)); b0 = np.datetime64(broke[0], "ns")
    first = int(np.searchsorted(d.end["M5"], min(T - 3 * H, b0 - H / 2), "left"))
    fig = plt.figure(figsize=(22, 13)); fig.canvas.draw()
    p = P.Panel(fig, [.035, .045, .60, .66], d, "M5", T + 2 * H, first)
    rows = Gp.draw_lines(fig, p, d, Q, .012, .925, 11, .17)
    p.ax.set_position([.035, .045, .60, .925 - min(.0235, .17 / len(rows)) * len(rows) - .085])
    _, h, l, c = d.arr["M5"]; span = p.hi - p.lo; col = Gp.UP if sg > 0 else Gp.DOWN
    for t, word, marker, ms in [(b, "抜けた足", "^" if sg > 0 else "v", 10) for b in broke] + [(r.time_utc, "戻って返した足", "*", 18)]:
        i = d.n_at("M5", np.datetime64(t, "ns")) - 1; j = i - p.a
        y = float(l[i] - .02 * span if sg > 0 else h[i] + .02 * span); c2 = "#000000" if marker == "*" else col
        p.ax.plot(j, y, marker, ms=ms, color=c2, zorder=5); p.ax.plot(j, float(c[i]), "o", ms=5, mfc="none", mec="black", zorder=6)
        if marker == "*" or t == broke[0]:
            p.label(word, (j, y), c2, 12, [(0, -16 if sg > 0 else 16, "center", "top" if sg > 0 else "bottom")] + P.around(sg < 0, "center"))
    p.ax.axvline(p.x(r.time_utc) + .5, color="gray", lw=.9, ls=":")
    p.ax.set_title("5分足(日本時間・足が閉じた時刻)。点線より右は後の足(参考。答えには使っていない)", fontsize=12, loc="left")
    P.place(fig, p)
    fig.text(.008, .972, f"場面の記録。入る所ではない。  {r.id}  {r.time_jst[:16]}(日本時間)戻って返した {r.side}  実験。観測専用 / READY通知不可 / 売買未使用", fontsize=16)
    fig.text(.008, .947, f"抜けた足 {', '.join(B.S.pd.Timestamp(b).__add__(pd.Timedelta('9h')).strftime('%H:%M') for b in broke)} / この場面の線 {len(rows)} 本 / 項目に渡した場面の線: "
                         + f"{r.line_passed}の線(行の線 {r.rep_line_id}。今の状態 {r.line_state})", fontsize=12.5, color=col)
    y = .972
    for head, ks in (("所有者の6個", OWNER), ("ほかの39個", [k for k in NAMES if k not in OWNER])):
        fig.text(.652, y, head, fontsize=13, va="top"); y -= .022
        half = len(ks) if len(ks) <= 6 else (len(ks) + 1) // 2
        for n, k in enumerate(ks):
            a = getattr(r, k); x = .652 if n < half else .826; yy = y - .0228 * (n % half)
            extra = f"(買いだけ止める案 {r.K06_buy_only})" if k == "K06" else ""
            fig.text(x, yy, f"{a}  {k} {NAMES[k]}{extra}", fontsize=10.5, color=ACOL[a], va="top")
        y -= .0228 * half + .02
    out = OUT / f"{r.id}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(out.name, "線", len(rows), out.stat().st_size, flush=True)


if __name__ == "__main__":
    _, c = S.load(sys.argv[1]); d = read.prep(c)
    A = B.read_csv(HERE / "tables/items45_5days.csv"); L = B.read_csv(HERE / "tables/scene_lines_5days.csv")
    if len(sys.argv) > 3: OUT = OUT.parent / sys.argv[3]
    OUT.mkdir(parents=True, exist_ok=True)
    for r in A.sort_values(["time_utc", "side"]).head(int(sys.argv[2]) if len(sys.argv) > 2 else 6).itertuples(): one(d, r, L)
