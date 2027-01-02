"""実験。観測専用 / READY通知不可 / 売買未使用。v6g の項目の絵(○の例と×の例。すべて判断の足まで)。
python -B draw_g.py items K01,K06,...   /   contact"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6g                                                  # noqa: E402  (先に読んで中身を差し替える)
from v6g import v6, v6b, v6f, np, pd                        # noqa: E402

_s = importlib.util.spec_from_file_location("drawf", HERE / "code/draw_f.py")
df = importlib.util.module_from_spec(_s); _s.loader.exec_module(df)
dc = df.dc; db, plt, GRN, RED, BLUE, GRAY, PUR, TFJ, OUT = dc.db, dc.plt, dc.GRN, dc.RED, dc.BLUE, dc.GRAY, dc.db.PUR, dc.TFJ, dc.OUT
_item = db.d_item
ITEMS = "K01 K02 K05 K06 K08 K15 K23 K25 K36 K38 K39 K41 K44 K47 K48 K49 K50 K52 K59".split()
db.SHORT.update(K08="日足・4時間に逆らわない(M450)", K15="入りの波と同じ向き", K25="収束の中でない(幅が4分の1以上せまい)", K47="8項目が全部○×で出た",
                K48="8項目の×が1個以下", K49="5軸の○が3以上", K50="6つの質問(①②③⑤⑥)")
NAME = {1: "上", -1: "下", 0: "不明"}


def d_item(key, c, m, h):
    r, s, v, sg, T, k, size = (m[a] for a in ("r", "s", "v", "sg", "T", "k", "size"))
    tf = m["tf"]
    if key == "K08":
        for i, t_ in enumerate(("D", "H4")):
            y, end = v6f.v6d.tf_bars(c, t_); n = int(np.searchsorted(end, T, "right")); a = max(0, n - 140); w = y.iloc[a:n]
            st = v6f.state(c, t_)[a:n]; ax = h.ax(i, 2)
            for j, (o_, hh, ll, cc) in enumerate(w[["o", "h", "l", "c"]].values):
                ax.vlines(j, ll, hh, color="black", lw=.8); ax.vlines(j, min(o_, cc), max(o_, cc), color=GRN if cc >= o_ else RED, lw=3)
                ax.axvspan(j - .5, j + .5, 0, .04, color={1: GRN, -1: RED, 0: GRAY}[int(st[j])])
            ax.set_title(f"{TFJ[t_]} 下の色=向き(緑=上 赤=下)。今={NAME[int(st[-1])]}  形={c.struct(t_, T)['word']}", fontsize=15, loc="left")
        return ["日足=M166。4時間足は日足と同じ向きの側を61.8%戻すまで変えない。向きか形が逆なら×"]
    if key == "K15":
        w = v["k15"]; n = c.n_at(tf, T)
        a = max(90, n - w["s"] + 20) if w["S"] is not None else 150
        ax, p = db.chart(c, m, h, tf, n=min(900, a))
        if w["S"] is not None:
            ax.plot([w["s"] - p.a, min(w["e"] - p.a, p.n - 1)], [w["S"], w["F"]], color=PUR, lw=2.5)
            db.mark(p, w["s"] - p.a, w["S"], "流れの始点", PUR, -18); db.mark(p, min(w["e"] - p.a, p.n - 1), w["F"], "端", PUR)
        p.done()
        return [f"入りと同じ波(流れの始点→一番新しい端)。{TFJ[tf]} 始点={w['S']} 端={w['F']}  判定={w['value']}",
                "波の向きが売買と同じなら○、逆(legdir)なら×、波が作れない(noleg)なら？"]
    if key == "K25":
        w = v["k25g"]; lines = _item(key, c, m, h)
        if w["w0"] is None: return ["山2つ・谷2つが無く、線が2本引けない → ？"]
        return [f"2本の線の幅: 左端 {w['w0']:.1f}pips → 右端 {w['w1']:.1f}pips(左の{100 * w['w1'] / w['w0']:.0f}%)。75%以下なら収束={'はい' if w['conv'] else 'いいえ'}" if w["w0"] > 0
                else f"2本の線の幅: 左端 {w['w0']:.1f}pips → 右端 {w['w1']:.1f}pips(左端で線が交差していて比べられない → 収束でない)",
                f"線の間にいる={'はい' if w['between'] else 'いいえ'}  どちらか抜けた={'はい' if w['broke'] else 'いいえ'}。収束・間にいる・抜けていない → ×"]
    if key in ("K47", "K48", "K49", "K50"):
        _item(key, c, m, h)                                   # 左の値動きと表はそのまま
        d = v["k49"]
        return [{"K47": "8項目が全部○か×で出れば○。1つでも？があれば？",
                 "K48": f"8項目のうち×={v['k48']['against']}個 ？={v['k48']['unknown']}個。×2個以上→× / ×と？を足して1個以下→○ / 他は？",
                 "K49": f"○={d['n']}/5 ？={d['unknown']}。○3以上→○ / ？を全部○にしても3未満→× / 他は？",
                 "K50": "①②③⑤⑥が全部○→○ / ×が1つでもあれば× / 他は？。④は記録だけ"}[key],
                "指標が割れている(unknown)時と、金利の変化が無い時は？(○に数えない)"]
    return _item(key, c, m, h)


db.d_item = d_item

if __name__ == "__main__":
    if sys.argv[1] == "contact":
        db.contact([f"item_{k}_g" for k in ITEMS], "contact_item_g")
    else:
        import shutil, tempfile
        m1, c = v6.load_all()
        E, M = db.csv("entries_g"), db.csv("all_moments_g")
        tmp = Path(tempfile.mkdtemp(dir="/tmp/claude-0/s/297670254253/scratchpad/v6g_work")); db.OUT = tmp
        for key in sys.argv[2].split(","):
            db.items_one(c, key, E, M); shutil.move(tmp / f"item_{key}.png", OUT / f"item_{key}_g.png"); print(key, flush=True)
