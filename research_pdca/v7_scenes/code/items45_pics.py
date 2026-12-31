"""実験。観測専用 / READY通知不可 / 売買未使用。「戻って返した」の行の絵(5分足と45項目の答え)。場面の記録で、入る所ではない。
python -B items45_pics.py DIR [枚数 [置き場所]]  (置き場所が step_f なら、先頭の枚数に加えて斜め3・首3も。step_g なら R0009・R0012 と left_pips の小さい4行。step_h なら半年分の表から等間隔。step_i は代表が変わった行。4つ目の引数=直す前の表)   (tables/items45_5days.csv の時刻の早い順)"""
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


def one(d, r, L, old_id=None):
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
    k = d.n_at("M5", np.datetime64(Q[Q.line_id == r.rep_line_id].time_utc.iat[0], "ns")) - 1 + int(r.K43_left_bars)          # 戻りで線に触れた足
    p.ax.plot(k - p.a, float(l[k] - .012 * span if sg > 0 else h[k] + .012 * span), "D", ms=8, color="#6a1b9a", zorder=5)
    if old_id is not None:                                             # 手順I: 前の代表の線を薄く太く、今の代表を黒の点線で重ねる
        I45 = _load("v7items45", HERE / "code/items45.py")
        for lid, kw, word in ((old_id, dict(color="#757575", lw=9, alpha=.28), "前の代表"), (r.rep_line_id, dict(color="#000000", lw=1.8, ls="--"), "今の代表")):
            q = next(Q[Q.line_id == lid].itertuples()); e, _w, tf = I45.row_line(d, T, q, sg)
            xs = np.arange(p.a, d.n_at("M5", T + 2 * H)); ys = [float(I45.I.v6h.at(e["ln"], d.n_at(tf, d.end["M5"][j - 1]))) for j in xs]
            p.ax.plot(xs - p.a, ys, zorder=3, **kw)
            p.ax.text(.01, .99 if word == "今の代表" else .955, f"{word}: {lid} {float(q.line_px):.3f}({'黒の点線' if word == '今の代表' else '薄い太線'})", transform=p.ax.transAxes, va="top", fontsize=11)
    p.ax.axvline(p.x(r.time_utc) + .5, color="gray", lw=.9, ls=":")
    p.ax.set_title("5分足(日本時間・足が閉じた時刻)。点線より右は後の足(参考。答えには使っていない)", fontsize=12, loc="left")
    P.place(fig, p)
    fig.text(.008, .972, f"場面の記録。入る所ではない。  {r.id}  {r.time_jst[:16]}(日本時間)戻って返した {r.side}  実験。観測専用 / READY通知不可 / 売買未使用", fontsize=16)
    fig.text(.008, .947, f"抜けた足 {', '.join(B.S.pd.Timestamp(b).__add__(pd.Timedelta('9h')).strftime('%H:%M') for b in broke)} / この場面の線 {len(rows)} 本 / 項目に渡した場面の線: "
                         + f"{r.line_passed}の線 {float(r.rep_line_px):.3f}(行の線 {r.rep_line_id}。今の状態 {r.line_state})", fontsize=12.5, color=col)
    y = .972
    for head, ks in (("所有者の6個", OWNER), ("ほかの39個", [k for k in NAMES if k not in OWNER])):
        fig.text(.652, y, head, fontsize=13, va="top"); y -= .022
        half = len(ks) if len(ks) <= 6 else (len(ks) + 1) // 2
        for n, k in enumerate(ks):
            a = getattr(r, k); x = .652 if n < half else .826; yy = y - .0228 * (n % half)
            extra = f"(買いだけ止める案 {r.K06_buy_only})" if k == "K06" else ""
            fig.text(x, yy, f"{a}  {k} {NAMES[k]}{extra}", fontsize=10.5, color=ACOL[a], va="top")
        y -= .0228 * half + .02
    y -= .012
    fig.text(.652, y, "別の案の列(記録だけ。上の答えは今のまま)", fontsize=13, va="top"); y -= .026
    for k in ("K24", "K40"):
        fig.text(.652, y, f"{k} 今 {getattr(r, k)}", fontsize=11, color=ACOL[getattr(r, k)], va="top")
        for n, v in enumerate(("v2", "v3")):
            a = getattr(r, f"{k}_{v}"); why = getattr(r, f"{k}_{v}_why"); wide = why.split("幅 ")[1].split("。")[0] if "幅 " in why else "帯なし"
            fig.text(.722 + .09 * n, y, f"{v} {a}({wide})", fontsize=10.5, color=ACOL[a], va="top")
        y -= .025
    fig.text(.652, y, "帯の半分の幅: 今=0.25×場面の足ATR / v2=3pips / v3=0.25×15分足ATR", fontsize=9.5, va="top"); y -= .03
    n1, n2 = (f"(抜け{v}回" if str(v).isdigit() else "(" for v in (r.K23_breaks, r.K23_v2_breaks))
    fig.text(.652, y, f"K23 今 {r.K23}{n1 + ")" if n1 != "(" else ""}   v2 {r.K23_v2}{n2 + "。" if n2 != "(" else "("}線が出来てから抜けの前まで)", fontsize=10.5, va="top"); y -= .027
    fig.text(.652, y, f"K43 今 {r.K43}  返すまで{r.K43_back_bars}本・線から最大{r.K43_run_pips}pips・反対側の終値{r.K43_wrong_side_closes}本", fontsize=10.5, va="top"); y -= .022
    fig.text(.652, y, f"抜けた後、戻りで触れるまで: 終値が線から最大{r.K43_left_pips}pips・抜けた足から{r.K43_left_bars}本後に触れた(◆の足)", fontsize=10.5, va="top")
    out = OUT / f"{r.id}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(out.name, "線", len(rows), out.stat().st_size, flush=True)


if __name__ == "__main__":
    _, c = S.load(sys.argv[1]); d = read.prep(c)
    suf = "halfyear" if len(sys.argv) > 3 and sys.argv[3] in ("step_h", "step_i") else "5days"
    A = B.read_csv(HERE / f"tables/items45_{suf}.csv"); L = B.read_csv(HERE / f"tables/scene_lines_{suf}.csv")
    if len(sys.argv) > 3: OUT = OUT.parent / sys.argv[3]
    OUT.mkdir(parents=True, exist_ok=True)
    A = A.sort_values(["time_utc", "side"]); pick = A.head(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    if len(sys.argv) > 3 and sys.argv[3] == "step_f":                  # 斜め・首の行も、時刻の早い順に3つずつ(前の6行と重ねない)
        rest = A[~A.id.isin(pick.id)]; pick = pd.concat([pick, rest[rest.line_passed == "斜め"].head(3), rest[rest.line_passed == "首"].head(3)])
    if len(sys.argv) > 3 and sys.argv[3] == "step_g":                  # R0009・R0012 と、left_pips が一番小さい4行
        two = A[A.id.isin(["R0009", "R0012"])]; rest = A[~A.id.isin(two.id)]
        pick = pd.concat([two, rest.assign(v=pd.to_numeric(rest.K43_left_pips)).sort_values(["v", "id"]).head(4)])
    if len(sys.argv) > 3 and sys.argv[3] == "step_h":                  # 半年分。5日に入らない日の行から、番号の等間隔で
        five = {str(t)[:10] for t in B.read_csv(HERE / "tables/scene_lines_5days.csv").time_jst}
        rest = A[~A.time_jst.astype(str).str[:10].isin(five)].sort_values("id"); n = int(sys.argv[2])
        pick = rest.iloc[[int((i + .5) * len(rest) / n) for i in range(n)]]
    old = {}
    if len(sys.argv) > 3 and sys.argv[3] == "step_i":                  # 代表の線が変わった行から等間隔。argv[4]=直す前の表
        o = B.read_csv(sys.argv[4]); old = {(t, s): l for t, s, l in zip(o.time_utc, o.side, o.rep_line_id)}
        rest = A[[old[(t, s)] != l for t, s, l in zip(A.time_utc, A.side, A.rep_line_id)]].sort_values("id"); n = int(sys.argv[2])
        pick = rest.iloc[[int((i + .5) * len(rest) / n) for i in range(n)]]
    for r in pick.itertuples(): one(d, r, L, old.get((r.time_utc, r.side)))
