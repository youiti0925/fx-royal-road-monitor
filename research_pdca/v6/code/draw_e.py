"""実験。観測専用 / READY通知不可 / 売買未使用。v6e の絵(全部の入り)。すべて判断の足まで。
python -B draw_e.py sheets A B(20枚のうち A〜B 番目)   /   contact   /   list
20枚の選び方: 時刻順の全部の入りから k=件数/20 ごとに1つ(i*k の切り捨て)。選んでいない。"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6e                                                  # noqa: E402  (先に読んで向きを差し替える)
from v6e import v6, pd                                      # noqa: E402

_s = importlib.util.spec_from_file_location("drawc", HERE / "code/draw_c.py")
dc = importlib.util.module_from_spec(_s); _s.loader.exec_module(dc)
db, plt = dc.db, dc.plt
db.SHORT.update(K08="日足・4時間に逆らわない(M450)")


def line(row):
    a = row["m5_far_after_break"]
    return (f"記録(止めない): 高い安値の合図 {row['trig_dow']} / 5分足の終値が線の向こう(1pips超) {int(row['m5_far_closes'])}本・またぎ{int(row['m5_crosses'])}回(線ができてから)・抜けの後{'—' if pd.isna(a) else int(a)}本 / "
            f"直前6本が毎回更新 {row['straight_fall']}\n落ち方 {row['fall_pips']}pips・{int(row['fall_bars'])}本 / 損切りが型の底の内側 {row['stop_inside_base']} / "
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


if __name__ == "__main__":
    E = db.csv("entries_e")
    E = E.iloc[[int(i * len(E) / 20) for i in range(20)]]
    if sys.argv[1] == "list":
        print(len(db.csv("entries_e")) / 20, ",".join(E.name))
    elif sys.argv[1] == "contact":
        db.contact(list(E.name), "contact_e")
    else:
        m1, c = v6.load_all()
        for row in E.iloc[int(sys.argv[2]):int(sys.argv[3])].to_dict("records"):
            sheet(c, row); print(row["name"], flush=True)
