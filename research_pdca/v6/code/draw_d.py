"""実験。観測専用 / READY通知不可 / 売買未使用。v6d の絵(12枚と向きの絵)。すべて判断の足まで。
python -B draw_d.py sheets D001,D002,...   /   direction"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6d                                                  # noqa: E402  (先に読んで v6b を差し替える)
from v6d import v6, v6b, v6c, np, pd, Z                     # noqa: E402

_s = importlib.util.spec_from_file_location("drawc", HERE / "code/draw_c.py")
dc = importlib.util.module_from_spec(_s); _s.loader.exec_module(dc)
db, plt, GRN, RED, BLUE, GRAY, ORG, TFJ, OUT = dc.db, dc.plt, dc.GRN, dc.RED, dc.BLUE, dc.GRAY, dc.ORG, dc.TFJ, dc.OUT
db.SHORT.update(K23="線: 2回以上止まる・抜け3回未満", K08="日足・4時間に逆らわない(M450)")


def left(ax, c, m):
    dc.left_panel(ax, c, m)
    v, k, sg = m["v"], m["k"], m["sg"]; x = v["x"]
    for t in ax.texts:
        if "資格なし" in t.get_text(): t.set_text(t.get_text().replace("(資格なし=数えない)", "(K36は×。線はK23で採用)"))
    if x["trigger_kind"] != "dow": return
    p, q = x["H1"], x["L2"]
    n = len([a for a in ax.patches if isinstance(a, plt.Rectangle) and abs(a.get_width() - .7) < 1e-6])
    z = int(np.searchsorted(c.ends["M5"], m["T"], "right"))
    at = lambda j: n - 1 - (z - 1 - j)
    for t in ax.texts:
        if t.get_text().startswith("合図の足"): t.set_text("合図の足(H1を終値で超えた)")
        if t.get_text() in ("安値L", "高値L"): t.set_text("")
    for j, val, lab, col, dy in ((x["L"], c.d.l[x["L"]] if sg > 0 else c.d.h[x["L"]], "L", "black", -34), (p, c.d.h[p] if sg > 0 else c.d.l[p], "H1", ORG, 22),
                                 (q, c.d.l[q] if sg > 0 else c.d.h[q], "L2", RED, -34)):
        a = at(j)
        if not 0 <= a < n: continue
        ax.plot(a, float(val), "o", ms=12, mfc="none", mec=col, mew=2.5, zorder=14)
        ax.annotate(lab, (a, float(val)), xytext=(0, dy if sg > 0 else -dy - 10), textcoords="offset points", ha="center", fontsize=19, fontweight="bold", color=col, zorder=15,
                    bbox=dict(fc="white", ec="none", alpha=.85, pad=.5))
    h1 = float(c.d.h[p] if sg > 0 else c.d.l[p])
    if 0 <= at(p) < n: ax.plot([at(p), n - 1], [h1, h1], color=ORG, lw=1.6, zorder=13)


def sheet(c, row):
    m = db.get(c, row); r, s, v = m["r"], m["s"], m["v"]; x = v["x"]; ko = v["k23_on"]; sg = m["sg"]
    fig = plt.figure(figsize=(30, 20))
    fig.text(.008, .972, f"{row['name']}  {db.title(m)}  大きさ={row['sizes']}  {db.NOTE}", fontsize=27, fontweight="bold")
    axl = fig.add_axes([.035, .065, .45, .875]); left(axl, c, m)
    axr = fig.add_axes([.605, .60, .30, .34]); db.right(axr, c, m)
    stop = v["stop_pips"]; far = "近い" if stop <= 10 else "やや遠い" if stop <= 18 else "遠い"
    dj = {1: "上", -1: "下", 0: "不明"}
    head = [(f"損切りは{far}: {stop}pips({'L2の外' if x['trigger_kind'] == 'dow' else '直前の押しの外'}) / 線・首から {v['chase']}pips / Lまで {x['to_L_pips'] if x['to_L_pips'] is not None else '—(dow以外)'}pips / 落ち方 {x['fall_pips']}pips・{x['fall_bars']}本", GRN if stop <= 10 else RED),
            (f"利確 {v['t_pips']}pips({v['tname']}) = {v['rr']}倍   向き 日足{dj[v['dirs']['D']['leg']]}・4時間{dj[v['dirs']['H4']['leg']]}・1時間{dj[v['dirs']['H1']['leg']]}", "black"),
            (f"線 {ko['line']:.3f}: 止まり{ko['touches']}回・抜け{ko['breaks']}回({'首ができてから' if r['type'] != 'flip' else '抜けの約10日前から'})   型 {'なし(線)' if r['type'] == 'flip' else v6.KINDJ[r['kind']]}", "black"),
            (f"合図の種類 {x['trigger_kind']}(breakout/retest は -)。下は全45項目(★=止める)", "black")]
    y = .545
    for t, col in head:
        fig.text(.565, y, t, fontsize=16, color=col); y -= .021
    for i, key in enumerate(db.IDS):
        a = m["ans"][key]; col = {"○": GRN, "×": RED}.get(a, GRAY)
        fig.text(.565 + .145 * (i // 15), y - .008 - .0275 * (i % 15), f"{a} {key}{'★' if key in v6b.STOPS else ''} {db.SHORT[key]}", fontsize=14, color=col)
    fig.text(.008, .012, "絵は判断の足で終わり(後の値動きは描いていません)・ 所有者は未確認 ・ " + db.NOTE, fontsize=16)
    fig.savefig(OUT / f"{row['name']}.png", dpi=60); plt.close(fig)


def direction(c):
    y, end = v6d.tf_bars(c, "H4")
    a, b = int(np.searchsorted(end, np.datetime64("2022-10-01"))), int(np.searchsorted(end, np.datetime64("2023-04-01")))
    dd, dend = v6d.tf_bars(c, "D")
    st = dict(D=v6d.held(dd), H4=v6d.held(y))
    fig = plt.figure(figsize=(30, 13))
    ax = fig.add_axes([.07, .34, .91, .58])
    for j in range(a, b):
        o_, h_, l_, c_ = (float(y[q].iat[j]) for q in "ohlc")
        ax.vlines(j - a, l_, h_, color="black", lw=.5); ax.vlines(j - a, min(o_, c_), max(o_, c_), color=GRN if c_ >= o_ else RED, lw=1.4)
    ax.set_xlim(-1, b - a)
    ax.set_title("4時間足のローソク 2022-10-01〜2023-03-31(下の2段=向き。緑=上 赤=下)  " + db.NOTE, fontsize=20, loc="left")
    i = int(np.searchsorted(end, np.datetime64("2022-11-24T06:00"), "right")) - 1 - a
    ax.axvline(i, color="black", ls=":"); ax.annotate("11/24 15:00(M450)", (i, ax.get_ylim()[1]), xytext=(4, -18), textcoords="offset points", fontsize=16)
    ticks = list(range(0, b - a, 60))
    for n_, (tf, name) in enumerate((("D", "日足"), ("H4", "4時間足"))):
        band = fig.add_axes([.07, .20 - .11 * n_, .91, .08], sharex=ax)
        for j in range(a, b):
            v = int(st["H4"][j]) if tf == "H4" else int(st["D"][int(np.searchsorted(dend, end[j], "right")) - 1])
            band.axvspan(j - a - .5, j - a + .5, color={1: GRN, -1: RED, 0: GRAY}[v], lw=0)
            run = 1
            while j + run < b and int(st["H4"][j + run] if tf == "H4" else st["D"][int(np.searchsorted(dend, end[j + run], "right")) - 1]) == v: run += 1
            if (j == a or v != last) and run >= 20:
                band.text(j - a + 3, .5, {1: "上", -1: "下", 0: "不明"}[v], fontsize=20, color="white", va="center", fontweight="bold")
            last = v
        band.set_yticks([]); fig.text(.06, .24 - .11 * n_, name, fontsize=26, ha="right", va="center", fontweight="bold")
        band.set_xticks(ticks); band.set_xticklabels([str(y.t.iat[a + t])[5:10] for t in ticks], fontsize=13)
    fig.savefig(OUT / "direction_check.png", dpi=60); plt.close(fig)


if __name__ == "__main__":
    m1, c = v6.load_all()
    if sys.argv[1] == "direction": direction(c)
    else:
        E = db.csv("entries_d")
        for row in E[E.name.isin(sys.argv[2].split(","))].to_dict("records"):
            sheet(c, row); print(row["name"], flush=True)
