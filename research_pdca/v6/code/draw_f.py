"""実験。観測専用 / READY通知不可 / 売買未使用。v6f の絵(20枚)。すべて判断の足まで。
python -B draw_f.py sheets A B(20枚のうち A〜B 番目)   /   contact   /   list
20枚の選び方: 向きの直しで増えた入りは全部(最大20)。残りは、E の20枚で描いた入りを除いた入りを時刻順に並べ、等間隔の真ん中の位置を取る。選んでいない。"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6f                                                  # noqa: E402  (先に読んで向きを差し替える)
from v6f import v6, pd                                      # noqa: E402

_s = importlib.util.spec_from_file_location("drawc", HERE / "code/draw_c.py")
dc = importlib.util.module_from_spec(_s); _s.loader.exec_module(dc)
db, plt = dc.db, dc.plt
db.SHORT.update(K08="日足・4時間に逆らわない(M450)")


def line(row):
    a = row["m5_far_after_break"]
    return (f"記録(止めない): 高い安値の合図 {row['trig_dow']} / 5分足の終値が線の向こう(1pips超) {int(row['m5_far_closes'])}本・またぎ{int(row['m5_crosses'])}回(線ができてから)・抜けの後{'—' if pd.isna(a) else int(a)}本 / "
            f"まっすぐの落ち {row['straight_fall']}({row['sf_fall_pips']}pips・戻り最大{row['sf_max_bounce']}・Lから{row['sf_L_to_trigger']}本)\n落ち方 {row['fall_pips']}pips・{int(row['fall_bars'])}本 / 損切りが型の底の内側 {row['stop_inside_base']} / "
            f"キリのいい円まで {row['yen_pips']}pips / 2年の高値まで {row['to_2y_high_pips']}pips・安値まで {row['to_2y_low_pips']}pips")


def sheet(c, row):
    old = dc.plt.figure

    def figure(*a, **k):
        fig = old(*a, **k); save = fig.savefig

        def savefig(*p, **q):
            for t in fig.texts:
                if "向き(M166)" in t.get_text(): t.set_text(t.get_text().replace("向き(M166)", "向き(M450)"))
            for ax in fig.axes:
                for t in ax.texts:
                    if "資格なし" in t.get_text(): t.set_text(t.get_text().replace("(資格なし=数えない)", "(K36は×)"))
            fig.text(.008, .019, line(row), fontsize=14, va="bottom", linespacing=1.3, bbox=dict(fc="#fff6d5", ec="none", pad=2))
            for t in fig.texts:
                if t.get_text().startswith("絵は判断の足で終わり"): t.set_y(.003); t.set_fontsize(12)
            save(*p, **q)
        fig.savefig = savefig
        return fig
    dc.plt.figure = figure
    try: dc.sheet(c, row)
    finally: dc.plt.figure = old


def direction(c):
    np = v6f.np; GRN, RED, GRAY = dc.GRN, dc.RED, dc.GRAY
    y, end = v6f.v6d.tf_bars(c, "H4"); dend = v6f.v6d.tf_bars(c, "D")[1]
    a, b = int(np.searchsorted(end, np.datetime64("2022-10-01"))), int(np.searchsorted(end, np.datetime64("2023-08-01")))
    st = dict(D=v6f.state(c, "D"), H4=v6f.state(c, "H4"))
    fig = plt.figure(figsize=(30, 13)); ax = fig.add_axes([.07, .34, .91, .58])
    for j in range(a, b):
        o_, h_, l_, c_ = (float(y[q].iat[j]) for q in "ohlc")
        ax.vlines(j - a, l_, h_, color="black", lw=.5); ax.vlines(j - a, min(o_, c_), max(o_, c_), color=GRN if c_ >= o_ else RED, lw=1.2)
    ax.set_xlim(-1, b - a)
    ax.set_title("4時間足のローソク 2022-10〜2023-07(下の2段=向き。緑=上 赤=下)  " + db.NOTE, fontsize=20, loc="left")
    i = int(np.searchsorted(end, np.datetime64("2022-11-24T06:00"), "right")) - 1 - a
    ax.axvline(i, color="black", ls=":"); ax.annotate("11/24 15:00(M450)", (i, ax.get_ylim()[1]), xytext=(4, -18), textcoords="offset points", fontsize=16)
    ticks = list(range(0, b - a, 90))
    for n_, (tf, name) in enumerate((("D", "日足"), ("H4", "4時間足"))):
        band = fig.add_axes([.07, .20 - .11 * n_, .91, .08], sharex=ax)
        v = [int(st["H4"][j]) if tf == "H4" else int(st["D"][int(np.searchsorted(dend, end[j], "right")) - 1]) for j in range(a, b)]
        start = 0
        for j in range(1, len(v) + 1):
            if j == len(v) or v[j] != v[start]:
                band.axvspan(start - .5, j - .5, color={1: GRN, -1: RED, 0: GRAY}[v[start]], lw=0)
                if j - start >= 25: band.text(start + 3, .5, f"{ {1: '上', -1: '下', 0: '不明'}[v[start]]} {str(y.t.iat[a + start])[5:10] if start else ''}", fontsize=17, color="white", va="center", fontweight="bold")
                start = j
        band.set_yticks([]); fig.text(.06, .24 - .11 * n_, name, fontsize=26, ha="right", va="center", fontweight="bold")
        band.set_xticks(ticks); band.set_xticklabels([str(y.t.iat[a + t])[:10] for t in ticks], fontsize=12)
    fig.savefig(dc.OUT / "direction_check.png", dpi=60); plt.close(fig)


if __name__ == "__main__":
    A = db.csv("entries_f"); E20 = db.csv("entries_e"); E20 = {E20.name.iat[int(i * len(E20) / 20)] for i in range(20)}
    new = A[A.e_name.isna()].index.tolist()
    if len(new) > 20: new = [new[int(i * len(new) / 20)] for i in range(20)]
    rest = [i for i in A.index if not A.e_name.isna()[i] and A.e_name[i] not in E20]
    m = 20 - len(new)
    E = A.loc[sorted(new + [rest[int((i + .5) * len(rest) / m)] for i in range(m)])]
    if sys.argv[1] == "direction":
        direction(v6.load_all()[1])
    elif sys.argv[1] == "list":
        print("新", len(new), "ほか", m, "/", len(rest), ",".join(E.name), "E:", ",".join(str(x) for x in E.e_name.fillna("新")))
    elif sys.argv[1] == "contact":
        db.contact(list(E.name), "contact_f")
    else:
        m1, c = v6.load_all()
        for row in E.iloc[int(sys.argv[2]):int(sys.argv[3])].to_dict("records"):
            sheet(c, row); print(row["name"], flush=True)
