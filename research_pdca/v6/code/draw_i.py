"""実験。観測専用 / READY通知不可 / 売買未使用。v6i の絵(5分足の型の入りから12枚。時刻順の等間隔で。選んでいない)。すべて判断の足まで。
python -B draw_i.py sheets   /   contact"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6i                                                  # noqa: E402  (先に読んで中身を差し替える)
from v6i import v6, v6b, np, pd, at, mir                    # noqa: E402

_s = importlib.util.spec_from_file_location("drawf", HERE / "code/draw_f.py")
df = importlib.util.module_from_spec(_s); _s.loader.exec_module(df)
dc = df.dc; db, plt = dc.db, dc.plt
GRN, RED, BLUE, GRAY, PUR, GOLD = dc.GRN, dc.RED, dc.BLUE, dc.GRAY, db.PUR, db.GOLD
NOTE = db.NOTE
JST = v6.JST
SRC = dict(tri="三角などを抜けた(tri)", retouch="抜けた斜め線へ戻って返した(retouch)")
CACHE = {}


def m_of(c, row):
    key = (row["source"], row["size"], int(row["k"]), int(row["sg"]))
    if key not in CACHE:
        X, _ = v6i.candidates(c, int(row["k"]), int(row["k"]) + 1, row["size"])
        x = next(x for x in X if x["src"] == row["source"] and x["sg"] == int(row["sg"]))
        g = v6i.judge(c, x)
        assert abs(g["v"]["entry"] - float(row["entry"])) < 1e-6 and abs(g["v"]["stop"] - float(row["stop"])) < 1e-6, (row["name"], g["v"]["entry"], row["entry"])
        CACHE[key] = (x, g)
    return CACHE[key]


def get(c, row):
    x, g = m_of(c, row); v = g["v"]; r = g["r"]; k = x["k"]
    return dict(r=r, s=g["s"], q=None, st=None, f=g["f"], v=v, k=k, size=x["size"], sg=r["sg"], T=c.d.end["M5"][k], row=row, tf=v6b.DTF[x["size"]], x=x,
                ans=dict(v6.answers(g["f"], v, r, x["size"], g["s"]), **(dict(K28="？") if x["src"] == "tri" else {})))


def title(m):
    return (f"{'大きい波' if m['size'] == 'BIG' else '小さい波'}・{'買い' if m['sg'] > 0 else '売り'}・{SRC[m['row']['source']]}  "
            f"{m['row']['time_jst']}(日本時間)")


def candles(ax, o, h, l, cl):
    for j in range(len(o)):
        col = GRN if cl[j] >= o[j] else RED
        ax.vlines(j, l[j], h[j], color=col, lw=.9)
        ax.add_patch(plt.Rectangle((j - .35, min(o[j], cl[j])), .7, max(abs(cl[j] - o[j]), .002), color=col))


def ticks(ax, times):
    n = len(times); t = list(range(0, n, max(1, n // 7)))
    ax.set_xticks(t); ax.set_xticklabels([f"{u.month}/{u.day}\n{u:%H:%M}" for u in (pd.Timestamp(times[i]) + JST for i in t)], fontsize=12)


def levels(ax, v, xr):
    for y, col, ls, t in ((v["entry"], "black", ":", "★入る"), (v["stop"], RED, "--", "損切り"), (v["target"], GOLD, "-.", "利確")):
        if y is None: continue
        ax.axhline(y, color=col, ls=ls, lw=1.6)
        ax.text(xr, y, f"{t} {y:.3f}", color=col, fontsize=13, va="bottom", ha="right", bbox=dict(fc="white", ec="none", alpha=.7, pad=.3))


def left_panel(ax, c, m):
    x, v, k, sg = m["x"], m["v"], m["k"], m["sg"]
    det = x["det"]; T = m["T"]
    ax.set_position([.035, .065, .45, .41])
    top = ax.figure.add_axes([.035, .53, .45, .41])
    # 上: 15分足の型
    ptf = x["ptf"]; mins = dict(M15=15, M5=5)[ptf]
    n15 = int(np.searchsorted(c.ends[ptf], T, "right")); first = det["first"]
    a = max(0, min(det["U"][0], det["D"][0]) - 12)          # 線の端の2点が切れないように
    o, h, l, cl = (c.arr[ptf][i][a:n15] for i in range(4))
    candles(top, o, h, l, cl)
    for name, ln, up in (("上の線", det["U"], True), ("下の線", det["D"], False)):
        i0, i1 = ln[0], x["n"]
        used = (ln is x["ln"]) or ln == x["ln"]
        top.plot([i0 - a, i1 - a], [at(ln, i0), at(ln, i1)], color=PUR if used else BLUE, lw=2.6 if used else 1.8)
        px = c.arr[ptf][1 if up else 2]
        for i in (ln[0], ln[2]): top.plot(i - a, float(px[i]), "o", ms=13, mfc="none", mec=BLUE, mew=2)
        for i in ln[4]: top.plot(i - a, float(px[i]), "s", ms=8, mfc="none", mec=BLUE, mew=1.5)
    top.set_xlim(-2, len(o) + 8); ticks(top, c.ends[ptf][a:n15] - np.timedelta64(mins, "m"))
    lo_, hi_ = min(l.min(), v["stop"]), max(h.max(), v["stop"])
    top.set_ylim(lo_ - .06 * (hi_ - lo_), hi_ + .08 * (hi_ - lo_))
    top.set_title(f"{mins}分足の型: {x['name']}(紫=抜けた線 青=反対の線 ○=線の端の2点(20本以上離れる) □=間のタッチ)", fontsize=15, loc="left")
    # 下: 5分足
    z = k + 1
    j0 = max(0, min(x["j"] - 40, k - 120))
    j0 = max(j0, k - 400)
    o, h, l, cl = (a_[j0:z] for a_ in (c.d.o, c.d.h, c.d.l, c.d.c))
    candles(ax, o, h, l, cl)
    for ln, col, lw in ((x["ln"], PUR, 2.4), ((det["D"] if x["ln"] == det["U"] else det["U"]), BLUE, 1.6)):
        xs, ys = [], []
        for i in range(j0, z):
            n = c.n_at(ptf, c.d.end["M5"][i - 1])
            if n >= ln[0]: xs.append(i - j0); ys.append(at(ln, n))
        ax.plot(xs, ys, color=col, lw=lw)
    levels(ax, v, len(o) + 11)
    jx = x["j"] - j0; price = float(c.d.l[x["j"]] if sg > 0 else c.d.h[x["j"]])
    if 0 <= jx < len(o):
        ax.annotate("損切りはこの%sの外" % ("谷" if sg > 0 else "山"), (jx, price), xytext=(-70, -50 if sg > 0 else 36), textcoords="offset points", ha="center",
                    fontsize=15, color=RED, arrowprops=dict(arrowstyle="->", color=RED), bbox=dict(fc="white", ec="none", alpha=.85, pad=.4), zorder=12)
    ax.axvspan(len(o) - 1.5, len(o) - .5, color=BLUE, alpha=.22)
    ax.annotate("合図の足", (len(o) - 1, float(cl[-1])), xytext=(-20, 45 if sg > 0 else -55), textcoords="offset points", ha="center", fontsize=14, color=BLUE,
                arrowprops=dict(arrowstyle="->", color=BLUE), zorder=12)
    ax.set_xlim(-2, len(o) + 12); ticks(ax, c.d.end["M5"][j0:z] - np.timedelta64(5, "m"))
    ys = [l.min(), h.max(), v["stop"], v["entry"]]
    if v["target"] is not None and abs(v["target"] - v["entry"]) < 2 * (h.max() - l.min()): ys.append(v["target"])
    lo_, hi_ = min(ys), max(ys); ax.set_ylim(lo_ - .12 * (hi_ - lo_), hi_ + .12 * (hi_ - lo_))
    ax.set_title("5分足(右端が合図の足。次の足の始値で入る)", fontsize=15, loc="left")


_right = db.right


def right(ax, c, m):
    if not m["s"]["nowave"]: return _right(ax, c, m)
    tf = m["tf"]; n = c.n_at(tf, m["T"]); a = max(0, n - 120)
    o, h, l, cl = (c.arr[tf][i][a:n] for i in range(4))
    candles(ax, o, h, l, cl); ax.set_xlim(-1, len(o) + 1); ticks(ax, c.ends[tf][a:n] - np.timedelta64(dict(H4=4, H1=1)[tf], "h"))
    ax.set_title(f"{v6i.DJ[tf]}(この向きの波は無い = 向きに逆らう側)", fontsize=15, loc="left")


db.get, db.title, db.right, dc.left_panel = get, title, right, left_panel


def sheet(c, row):
    old = dc.plt.figure
    m = get(c, row); x = m["x"]; v = m["v"]

    def figure(*a, **k):
        fig = old(*a, **k); save = fig.savefig

        def savefig(*p, **q):
            for t in fig.texts:
                s = t.get_text()
                if s.startswith("線 "):
                    d = v["x"]["k38_det"]
                    depth = "—(波なし)" if m["s"]["nowave"] else f"{100 * m['s']['depth']:.0f}%"
                    t.set_text(f"線 {row['line']:.3f}(斜め): 端2点+タッチ{len(x['ln'][4])}回   型={x['name']}  幅 {row['pattern_width_pips']}pips(抜けから同じ幅={row['mm_pips']}pips先)  戻り{depth}")
                if s.startswith("止める:") and row["source"] == "tri": t.set_text("止める: 5pips以内・K03・K05・K06・K56。K08 は記録だけ(所有者の三角の決まり=両方向)。★=止める")
                if s.startswith("止める:") and row["source"] == "retouch" and row["size"] == "SMALL": t.set_text(f"止める: 5pips以内・K03・K05・K06・K56・向き=4時間足だけ({row['k08_h4']})。K08(日足+4時間)は記録。★=止める")
                if row["source"] == "retouch" and row["size"] == "SMALL" and "K08★" in s: t.set_text(t.get_text().replace("K08★", "K08"))
                if row["source"] == "tri" and "K08★" in s: t.set_text(s.replace("K08★", "K08"))
                if "向き(M166)" in s: t.set_text(t.get_text().replace("向き(M166)", "向き(M450)"))
            for axx in fig.axes:
                for t in axx.texts:
                    if "資格なし" in t.get_text(): t.set_text(t.get_text().replace("(資格なし=数えない)", "(K36は×)"))
            fig.text(.008, .03, f"記録(止めない): 5分足の形 m5_holds={row['m5_holds']} / まっすぐの落ち {row['straight_fall']} / キリのいい円まで {row['yen_pips']}pips / 損切りに使った{'谷' if m['sg'] > 0 else '山'} "
                     f"{str(pd.Timestamp(c.d.end['M5'][x['j']]) - pd.Timedelta('5min') + JST)[5:16]} / 1本の足の線 {row['one_leg_line']} / K17左端読み {row['k17_literal']}", fontsize=14, bbox=dict(fc="#fff6d5", ec="none", pad=2))
            for t in fig.texts:
                if t.get_text().startswith("絵は判断の足で終わり"): t.set_y(.006); t.set_fontsize(12)
            save(*p, **q)
        fig.savefig = savefig
        return fig
    dc.plt.figure = figure
    try: dc.sheet(c, dict(row, sizes=row["size"]))
    finally: dc.plt.figure = old


def pick():
    E = db.csv("entries_i_new"); E = E[E["size"] == "SMALL"].sort_values("time_utc").reset_index(drop=True)
    idx = range(len(E)) if len(E) <= 12 else [int((i + .5) * len(E) / 12) for i in range(12)]
    return E, E.iloc[list(idx)]


if __name__ == "__main__":
    E, S = pick()
    if sys.argv[1] == "contact":
        db.contact(list(S.name), "contact_i")
    else:
        m1, c = v6.load_all()
        for row in S.to_dict("records"):
            sheet(c, row); print(row["name"], row["source"], flush=True)
