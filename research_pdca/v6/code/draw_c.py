"""実験。観測専用 / READY通知不可 / 売買未使用。v6c の絵(設計役の指示で 12 枚と、変えた項目の絵だけ)。すべて判断の足まで。
python -B draw_c.py sheets C001,C002,...   /   items K01,K02,...   /   contact C001,...(6枚ずつ)"""
import sys, shutil, importlib.util, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6c                                                  # noqa: E402  (先に読んで v6b を差し替える)
from v6c import v6, v6b, np, pd, Z, JST                     # noqa: E402

_s = importlib.util.spec_from_file_location("drawb", HERE / "code/draw_b.py")
db = importlib.util.module_from_spec(_s); _s.loader.exec_module(db)
plt, GRN, RED, BLUE, PUR, GRAY, ORG, TFJ, OUT = db.plt, db.GRN, db.RED, db.BLUE, db.PUR, db.GRAY, db.ORG, db.TFJ, db.OUT
db.SHORT.update(K01="ファンダ4つ(金利/中銀/強さ/リスク)", K02="危険日(発表±60分・要人の日)でない", K08="日足・4時間(M166)に逆らわない",
                K23="線: 2回以上止まる・抜け3回未満", K38="型か 三角/旗/ウェッジがある", K39="前のアプリの波で底/天井の形", K41="向きの反転の足の名前")
_left = db.d6.left_panel
_item = db.d_item


def left_panel(ax, c, m):
    _left(ax, c, m)
    v, k = m["v"], m["k"]
    if v["strategy"] != "turn": return
    for p in list(ax.patches):                             # v6b の「次の2本」の灰色を消す
        if p.get_alpha() == .25 and hasattr(p, "get_width") and abs(p.get_width() - 2) < 1e-6: p.remove()
    n = len([p for p in ax.patches if isinstance(p, plt.Rectangle) and abs(p.get_width() - .7) < 1e-6])
    z = int(np.searchsorted(c.ends["M5"], m["T"], "right"))
    for t in ax.texts:
        if t.get_text().startswith("折り返しL"): t.set_text("安値L" if m["sg"] > 0 else "高値L")
    x = n - 1 - (z - 1 - k)
    if 0 <= x < n:
        ax.axvspan(x - .5, x + .5, color=BLUE, alpha=.22)
        ax.annotate("合図の足\n(前の足の%sを終値で超えた)" % ("高値" if m["sg"] > 0 else "安値"), (x, float(c.d.c[k])), xytext=(-60, 55 if m["sg"] > 0 else -75),
                    textcoords="offset points", ha="center", fontsize=14, color=BLUE, arrowprops=dict(arrowstyle="->", color=BLUE),
                    bbox=dict(fc="white", ec="none", alpha=.85, pad=.5), zorder=12)


db.d6.left_panel = left_panel


def sheet(c, row):
    m = db.get(c, row); r, s, v, q = m["r"], m["s"], m["v"], m["q"]; x = v["x"]; ko = v["k23_on"]; sg = m["sg"]
    fig = plt.figure(figsize=(30, 20))
    fig.text(.008, .972, f"{row['name']}  {db.title(m)}  大きさ={row['sizes']}  {db.NOTE}", fontsize=27, fontweight="bold")
    axl = fig.add_axes([.035, .065, .45, .875]); left_panel(axl, c, m)
    tf = "M5" if v["strategy"] == "turn" else r["ptf"]
    xb = int(np.searchsorted(c.ends[tf], c.d.end["M5"][v["stop_bar"]], "left")); z = int(np.searchsorted(c.ends[tf], m["T"], "right"))
    n_ = len([p for p in axl.patches if isinstance(p, plt.Rectangle) and abs(p.get_width() - .7) < 1e-6])
    xx = n_ - (z - xb)
    if 0 <= xx < n_: axl.plot(xx, float(c.d.l[v["stop_bar"]] if sg > 0 else c.d.h[v["stop_bar"]]), "o", ms=13, mfc="none", mec=RED, mew=2.5, zorder=13)
    axr = fig.add_axes([.605, .60, .30, .34]); db.right(axr, c, m)
    stop = v["stop_pips"]; far = "近い" if stop <= 10 else "やや遠い" if stop <= 18 else "遠い"
    none = lambda a: "なし" if a is None else f"{a}"
    dj = {1: "上", -1: "下", 0: "不明"}
    head = [(f"損切りは{far}: {stop}pips(赤丸の外) / 線・首から {v['chase']}pips / 線への落ち方 {x['fall_pips']}pips・{x['fall_bars']}本", GRN if stop <= 10 else RED),
            (f"利確 {none(v['t_pips'])}pips({v['tname']}) = {v['rr']}倍   向き(M166) 日足{dj[v['dirs']['D']['leg']]}・4時間{dj[v['dirs']['H4']['leg']]}・1時間{dj[v['dirs']['H1']['leg']]}", "black"),
            (f"線 {ko['line']:.3f}: 止まり{ko['touches']}回・抜け{ko['breaks']}回   戻り{100 * s['depth']:.0f}%   型 {'なし(線)' if r['type'] == 'flip' else v6.KINDJ[r['kind']]}"
             f"   K38={x['k38_name']}  K39={x['k39_name']}", "black"),
            ("止める: 5pips以内・K03・K05・K06・K08・K56(+役割線は K23)。他は記録(★=止める)", "black")]
    y = .545
    for t, col in head:
        fig.text(.565, y, t, fontsize=16, color=col); y -= .021
    for i, key in enumerate(db.IDS):
        a = m["ans"][key]; col = {"○": GRN, "×": RED}.get(a, GRAY)
        star = "★" if key in v6b.STOPS or (key == "K23" and r["type"] == "flip") else ""
        fig.text(.565 + .145 * (i // 15), y - .008 - .0275 * (i % 15), f"{a} {key}{star} {db.SHORT[key]}", fontsize=14, color=col)
    fig.text(.008, .012, "絵は判断の足で終わり(後の値動きは描いていません)・ 所有者は未確認 ・ " + db.NOTE, fontsize=16)
    fig.savefig(OUT / f"{row['name']}.png", dpi=60); plt.close(fig)


def d_item(key, c, m, h):
    if key not in ("K01", "K02", "K05", "K06", "K08", "K15", "K23", "K36", "K38", "K39", "K41", "K44", "K52", "K59"):
        return _item(key, c, m, h)
    r, s, v, sg, T, k, size = (m[a] for a in ("r", "s", "v", "sg", "T", "k", "size"))
    x = v["x"]; Tt = pd.Timestamp(T); tf = m["tf"]; ptf = "M15" if size == "BIG" else "M5"
    if key == "K01":
        us = c.macro["us10"]; us = us[us.index < Tt.normalize()].iloc[-60:]; jp = c.macro["jp10"]
        gap = [float(u - jp[jp.index <= (d_.to_period("M") - 1).to_timestamp()].iat[-1]) for d_, u in us.items()]
        ax = h.ax(); ax.plot(range(len(gap)), gap, lw=2); ax.axvline(len(gap) - 21, color=GRAY, ls=":"); ax.set_title("米10年−日10年の金利差(60日。点線=20日前)", fontsize=16, loc="left"); ax.grid(alpha=.25)
        return x["k01_text"].split(" ") + ["4つのうち向きに味方が多ければ○、逆が多ければ×、同数？。決め方は AI の仮定"]
    if key == "K02":
        ax, p = db.chart(c, m, h, "M5", n=60); ax.axvspan(p.n - 13, p.n + 11, color=ORG, alpha=.12); ax.set_xlim(-1.5, p.n + 13); p.done()
        return [f"判断 {Tt + JST:%m/%d %H:%M}。帯=前後60分(窓は K03 と同じ。K02 の文に窓は無い)", f"この時の危険イベント: {x['k02_text']}",
                "発表: FOMC/日銀/ECB/BOE/CPI/PCE/雇用/GDP。要人: FRB理事と日銀総裁・副総裁(時刻なし→同じ日)", "地区連銀総裁・日銀審議委員・ECB/BOE の発言は未収集"]
    if key == "K05":
        ax, p = db.chart(c, m, h, "D", n=120); p.hline(158.0, RED, "158.00"); db.entry_lines(p, m, False, False); p.done()
        return [x["k05_text"], "158以上の買いは×(この期間の最高は151.9)"]
    if key == "K06":
        h1 = v6c.full(c, "H1")[0]
        ax, p = db.chart(c, m, h, "H1", n=48); ax.axvspan(p.n - 24.5, p.n - .5, color=GRAY, alpha=.12); p.done()
        cr = c.crisis(T)
        return [f"灰色=直近24時間。下げ {100 * cr['fall']:.0f}pips = 4時間足ATR({100 * cr['atr']:.0f}pips)×{cr['fall_atr']:.2f}。3以上なら急落→入らない",
                f"状態: {cr['crisis']}。ATR は 2021年からの足で温めた(この絵の1時間足は窓の中だけ。全部で{len(h1)}本)"]
    if key in ("K08", "K15"):
        tfs = ("D", "H4") if key == "K08" else (tf,)
        for i, t_ in enumerate(tfs):
            y, end = (c.bars["D"], c.tfend["D"]) if t_ == "D" else v6c.full(c, t_)
            n = int(np.searchsorted(end, T, "right")); a = max(0, n - 140); w = y.iloc[a:n]
            st = v6c.dow.direction(y)["state"][a:n]
            ax = h.ax(i, len(tfs))
            for j, (o_, hh, ll, cc) in enumerate(w[["o", "h", "l", "c"]].values):
                ax.vlines(j, ll, hh, color="black", lw=.8); ax.vlines(j, min(o_, cc), max(o_, cc), color=GRN if cc >= o_ else RED, lw=3)
                ax.axvspan(j - .5, j + .5, 0, .04, color={1: GRN, -1: RED, 0: GRAY}[int(st[j])])
            ax.set_title(f"{TFJ[t_]} 下の色=向き(緑=上 赤=下)。今={ {1: '上', -1: '下', 0: '不明'}[int(st[-1])] }  形={c.struct(t_, T)['word']}", fontsize=15, loc="left")
        return [f"向き=持ち主の決まり(左右5本の山谷。最後の押し安値/戻り高値を終値で割るまで同じ)。買いは下なら×", "K08 は日足と4時間の向きと形のどちらかが逆なら×" if key == "K08" else "K15 は波の足の向きが同じで、形が逆でもレンジでもなければ○"]
    if key in ("K23", "K36"):
        o = v["k23_on"]; t_ = o["tf"]
        at = v6c.line_k23(c, s["flip"], k) if r["type"] == "flip" else None
        marks = at["marks"] if at else o["marks"]
        n = c.n_at(t_, T); first = min(marks) if marks else n - 150
        ax, p = db.chart(c, m, h, t_, n=min(1100, max(100, n - first + 15))); p.hline(o["line"], PUR, f"線 {o['line']:.3f}")
        for j in marks: db.mark(p, j - p.a, o["line"], "", BLUE)
        for j in (at["break_bars"] if at else []):
            if 0 <= j - p.a < p.n: ax.plot(j - p.a, o["line"], "x", ms=14, mew=3, color=RED, zorder=10)
        if at:
            fl = s["flip"]
            for j in fl["role_marks"]: db.mark(p, j - p.a, o["line"], "前の役", ORG, 24)
            z = c.n_at(t_, c.d.end["M5"][fl["brk"]]) - 1
            if 0 <= z - p.a < p.n: ax.axvline(z - p.a, color=PUR, lw=1.5, ls=":"); db.mark(p, z - p.a, float(c.arr[t_][3][z]), "抜け", PUR, -20)
            db.mark(p, p.n - 1, o["line"], "今", "black", -20)
        p.done()
        f = o["f"]
        return [f"青丸=止まった {o['touches']}回  赤×=終値が反対へ移った {o['breaks']}回" + ("" if at else "(首は抜けの時点まで。×印なし)"),
                f"4つの問い: 上の足で引ける={f[0]} 3回以上={f[1]} キリ番={f[2]} 抜け3回未満={f[3]}",
                "役割が変わった線は「止まり2回以上・抜け3回未満」で無ければ使わない(3回以上かは資料で強弱。所有者未決)" if key == "K23"
                else f"橙=抜ける前に反対の役で止まった(2回以上)・紫=強い抜け・今=反対の役で反発。軸C={'○' if v['k30']['C'] else '×'}"]
    if key in ("K38", "K39"):
        n = c.n_at(ptf, T)
        if key == "K38":
            d = x["k38_det"]
            ax, p = db.chart(c, m, h, ptf, n=max(80, min(340, (d["n"] - d["first"]) + 40) if d else 80))
            if d:
                cl_h, cl_l = c.arr[ptf][1], c.arr[ptf][2]
                for pts, sl, px, col in ((d["P"], d["su"], cl_h, RED), (d["V"], d["sl"], cl_l, BLUE)):
                    a_, b_ = pts[0] - p.a, d["n"] - 1 - p.a
                    ax.plot([a_, b_], [px[pts[0]], px[pts[0]] + sl * (b_ - a_)], color=col, lw=2)
                    for j in pts: db.mark(p, j - p.a, float(px[j]), "", col)
            p.done()
            return [f"呼び名: {x['k38_name']}" + (f"(線は{d['brk']})" if d else ""), "直近の確定した山2つ・谷2つから 三角/旗/ペナント/ウェッジ(決め方は AI の仮定)",
                    f"二つ底/三尊などの型: {'なし(線の入り)' if r['type'] == 'flip' else v6.KINDJ[r['kind']]}。記録だけ(新しい入り方にはしていない)"]
        pts = x["k39_pts"]; ax, p = db.chart(c, m, h, ptf, n=max(80, min(400, n - pts[0][0] + 15) if pts else 80))
        q = [(j - p.a, val, kind) for j, val, kind in pts if j >= p.a]
        ax.plot([a[0] for a in q], [a[1] for a in q], color=PUR, lw=2)
        for a_, val, kind in q: db.mark(p, a_, val, "山" if kind == "H" else "谷", PUR, 10 if kind == "H" else -18)
        p.done()
        return [f"紫=src/fx_monitor/structure/waves.py の波の骨格(小の段)。呼び名(patterns_c2): {x['k39_name']}",
                "前のアプリのお手本照合(DTW)は src に無い。前の試験で全場面に反応して使えなかった(docs/WAVEFORM_RECOGNITION_PLAN.md)"]
    if key == "K41":
        ax, p = db.chart(c, m, h, "M5", n=50); db.mark(p, p.n - 1, float(p.x.l.iat[-1] if sg > 0 else p.x.h.iat[-1]), "最後の5分足", GRN, -18); db.entry_lines(p, m, False, False); p.done()
        return [f"最後の5分足の名前全部: {x['k41_all'] or 'なし'}", f"{'買い' if sg > 0 else '売り'}の向きの名前: {x['k41_names'] or 'なし'} → あれば○(定義は items.candle)"]
    if key == "K44":
        ax, p = db.line_chart(c, m, h, "M5"); p.done()
        return ["止める項目に指標(RSI/MACD/SMA/BB)は無い。指標を空にして作り直し、入りが同じかを試した(v6c.py noind)"]
    if key == "K52":
        ax, p = db.line_chart(c, m, h, "M5"); p.done()
        return [f"決めた時刻 {x['signal_utc']} UTC ≦ 入る時刻 {x['entry_time_utc']} UTC。入る{v['entry']} 損切り{v['stop']} 利確{v['target']}",
                "『入った後に動かさない』は成績を数える時の出方の決まりで、まだ出方のプログラムは無い"]
    ax, p = db.line_chart(c, m, h, "M5"); p.done()
    return ["振り返りの欄は tables/review_c.csv(1回1行。中身は空)", "成績を数える時に記入"]


db.d_item = d_item


def direction(c):
    """2022-10-21〜2023-01-16 の向き: 前(v5 の波 upper.leg)と後(M166)の表と、4時間足の絵。"""
    dj = {1: "上", -1: "下", 0: "不明"}; rows = []
    for day in pd.date_range("2022-10-21", "2023-01-16", freq="3D"):
        k = int(np.searchsorted(c.d.end["M5"], (day + pd.Timedelta("12h")).to_datetime64(), "right")) - 1
        row = dict(day=str(day.date()), close=round(float(c.d.c[k]), 2))
        for tf in ("D", "H4", "H1"):
            old = v6c._b["side"](c, tf, k)
            row[f"{tf}_before"] = dj[old[0]] if old[2] else "不明"; row[f"{tf}_after"] = dj[c.side(tf, k)[0]]
        rows.append(row)
    import tally_b
    tally_b.tally.save(tally_b.tally.T / "direction_check_c.csv", rows)
    print(pd.DataFrame(rows).to_string(index=False))
    dstate = v6c.dow.direction(c.bars["D"])["state"]
    y, end = v6c.full(c, "H4")
    a, b = int(np.searchsorted(end, np.datetime64("2022-10-14"))), int(np.searchsorted(end, np.datetime64("2023-01-17")))
    st = v6c.dow.direction(y)["state"]
    fig = plt.figure(figsize=(30, 12)); ax = fig.add_axes([.04, .2, .94, .72])
    old = []
    for j in range(a, b):
        o_, h_, l_, c_ = (float(y[q].iat[j]) for q in "ohlc")
        ax.vlines(j - a, l_, h_, color="black", lw=.7); ax.vlines(j - a, min(o_, c_), max(o_, c_), color=GRN if c_ >= o_ else RED, lw=2.6)
        k = int(np.searchsorted(c.d.end["M5"], end[j], "right")) - 1
        for row_, val in ((0, int(st[j])), (1, int(c.tfend["D"].searchsorted(end[j], "right")) - 1)):
            if row_ == 1: val = int(dstate[val])
            ax.axvspan(j - a - .5, j - a + .5, .045 * (1 - row_), .045 * (2 - row_), color={1: GRN, -1: RED, 0: GRAY}[val])
    ticks = list(range(0, b - a, 30)); ax.set_xticks(ticks); ax.set_xticklabels([str(y.t.iat[a + i])[5:10] for i in ticks], fontsize=14)
    lo_, hi_ = ax.get_ylim(); ax.set_ylim(lo_ - (hi_ - lo_) * .12, hi_)
    ax.set_title("4時間足 2022-10-14〜2023-01-16。下の帯: 上の段=日足の向き / 下の段=4時間足の向き(緑=上・赤=下。M166)  " + db.NOTE, fontsize=20, loc="left")
    fig.text(.04, .07, "直す前(v5 の波): 日足はこの期間ずっと「上」(500本の上げ幅の61.8%まで戻っていないため)→ 売りが K08 で全部止まった", fontsize=18)
    fig.savefig(OUT / "direction_check.png", dpi=60); plt.close(fig)

if __name__ == "__main__":
    mode, names = sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else []
    E = db.csv("entries_c")
    if mode == "contact":
        db.contact(names, "contact_c")
    else:
        m1, c = v6.load_all()
        if mode == "direction":
            direction(c)
        elif mode == "sheets":
            for row in E[E.name.isin(names)].to_dict("records"):
                sheet(c, row); print(row["name"], flush=True)
        else:
            M = db.csv("all_moments_c")
            tmp = Path(tempfile.mkdtemp(dir="/tmp/claude-0/s/297670254253/scratchpad/v6c_work")); db.OUT = tmp
            for key in names:
                db.items_one(c, key, E, M); shutil.move(tmp / f"item_{key}.png", OUT / f"item_{key}_c.png"); print(key, flush=True)
