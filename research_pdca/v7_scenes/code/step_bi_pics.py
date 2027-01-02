"""実験。観測専用 / READY通知不可 / 売買未使用。手順BI の絵。行の時刻までに閉じた足だけ(後の足は描かない)。1枚の項目は3つまで。
python -B step_bi_pics.py DIR list.csv q|a   (list.csv: pic,type,id)
python -B step_bi_pics.py DIR pick           -> DIR/list16.csv(表から選ぶ)"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7bit", HERE / "code/step_bi_table.py")
gate = _load("picture_gate_bi", ROOT / "scripts/picture_gate.py")
np, pd, F, I, read, TAB = B.np, B.pd, B.F, B.I, B.read, B.TAB
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
OUT = ROOT / "docs/research/v7_scenes/step_bi"
JST = np.timedelta64(9, "h")
ITEMS = dict(A="K53 損切りの置き方", B="K31 戻りの帯 / K30 軸の数", C="K13 ダウの分類 / K14 押し安値・戻り高値", D="K22 線の種類 / K25 2本の線の内側 / K20 消えた線",
             E="K40 上の足の帯の反転 / K42 1ATR・2ATRの足", F="K45 指標 / K38 型と流れ",
             G="K27 抜ける前の3つの印")


def candles(ax, d, tf, a, n, title):
    o, h, l, c = d.arr[tf]
    for j in range(a, n):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((j - .33, min(o[j], c[j])), .66, max(abs(c[j] - o[j]), .003), color=col))
    ticks = list(range(a, n, max(1, (n - a) // 6)))
    fmt = "D" if tf in ("W", "D") else "m"
    ax.set_xticks(ticks); ax.set_xticklabels([str(np.datetime64(d.end[tf][j] + JST, fmt))[5 if fmt == "m" else 2:].replace("T", " ") for j in ticks], fontsize=8)
    ax.set_title(title, fontsize=11, loc="left"); ax.grid(alpha=.25); ax.set_xlim(a - 1, n + 2)


def seg(ax, d, tf, ln, a, n, **kw):
    xs = np.arange(max(a, int(ln[0])), n + 1)
    ax.plot(xs, [float(I.v6h.at(ln, i)) for i in xs], **kw)


def fig_one(h=7.4):
    fig = plt.figure(figsize=(14, h), dpi=80); ax = fig.add_axes([.05, .34, .93, .55]); return fig, ax


def footer(fig, lines, y=.20):
    row = 0
    for t in lines:
        for s in textwrap.wrap(t, 118) or [""]:
            fig.text(.02, y - .033 * row, s, fontsize=11); row += 1
    assert y - .033 * (row - 1) > 0, "下の字がはみ出す"


def draw(d, name, typ, r, mode, x_t=None):
    o = B.row(d, r); s = B.setup(d, r); T, sg, x, xl, rep = s["T"], s["sg"], s["x"], s["xl"], s["rep"]
    ans = mode == "a"; tf = s["tf"]; E = float(r["entry"]); t7 = E + sg * float(r["t7_pips"]) / 100
    head = f"{name}  {r['id']}  {r['side']}  {str(np.datetime64(T + JST, 'm')).replace('T', ' ')}(日本時間)  {ITEMS[typ]}"
    n5 = d.n_at("M5", T); i0 = d.n_at("M5", np.datetime64(rep.time_utc, "ns")) - 1
    text = []
    if typ == "A":
        fig, ax = fig_one(9.2); ax.set_position([.05, .42, .93, .49]); a = max(0, min(i0 - 30, n5 - 120)); candles(ax, d, "M5", a, n5, "5分足(右端=場面の時刻。後の足は描かない)")
        ax.axhline(E, color="black", lw=1.2, label=f"入る値段 {E:.3f}")
        if rep.type != "1": ax.axhline(float(rep.line_px), color="gray", lw=1, ls=":", label=f"場面の線({B.M.CLS[rep.type]}) {float(rep.line_px):.3f}")
        if ans:
            ax.axhline(t7, color="#2e7d32", lw=1.4, label=f"利確 t7 {t7:.3f}")
            for key, col, word in (("s786", "#c62828", "78.6%の外 B(4時間足の流れ全部)"), ("s786A", "#ad1457", "78.6%の外 A(4時間足の一区切り)"), ("s786S", "#00838f", f"78.6%の外 場面の足{tf}の流れ"), ("sshoulder", "#6a1b9a", "右肩の外"), ("cline", "#ef6c00", "水平線の終値で切る"), ("cline03", "#8d6e63", "線から0.3ATRの終値で切る")):
                if o[f"{key}_px"] != "":
                    ax.axhline(o[f"{key}_px"], color=col, lw=1.3, ls="--", label=f"{word} {o[f'{key}_px']:.3f}")
                    risk = o[f"{key}_pips"]
                    say = gate.headline(sg, E, o[f"{key}_px"], t7) if risk > 0 else "入る値段の損切り側に無い"
                    text.append(f"{word}: {say}")
                else: text.append(f"{word}: 対象外({o[f'{key}_note']})")
        cl = [float(d.arr["M5"][2][a:n5].min()), float(d.arr["M5"][1][a:n5].max())]; span = cl[1] - cl[0]
        shown = [E, t7] if ans else [E]
        shown += [o[f"{k}_px"] for k in ("s786", "s786A", "s786S", "sshoulder", "cline", "cline03") if ans and o[f"{k}_px"] != "" and abs(o[f"{k}_px"] - E) <= 2 * span]
        lo, hi = min(cl + shown), max(cl + shown); ax.set_ylim(lo - (hi - lo) * .08, hi + (hi - lo) * .12)
        far = [f"{w} {o[k + '_px']:.3f}" for k, w in (("s786", "78.6%の外B"), ("s786A", "78.6%の外A"), ("s786S", "78.6%の外(場面の足)"), ("sshoulder", "右肩の外")) if ans and o[k + "_px"] != "" and abs(o[k + "_px"] - E) > 2 * span]
        if far: ax.text(.99, .97, "図の外: " + " / ".join(far), transform=ax.transAxes, ha="right", va="top", fontsize=11, color="#c62828")
    elif typ == "B":
        fig, ax = fig_one(); n = d.n_at("H4", T); a = max(0, n - 120)
        wB, wA = x["R"]["wave"]["H4"], I.wave_a(x)
        if wB["ok"]: a = max(0, min(a, d.n_at("H4", np.datetime64(wB["start_t"], "ns")) - 5), n - 300)
        candles(ax, d, "H4", a, n, "4時間足(閉じた足だけ)")
        ax.axhline(E, color="black", lw=1, label=f"入る値段 {E:.3f}")
        if ans:
            for w, col, word in ((wB, "#c62828", "B 流れ全部"), (wA, "#1565c0", "A 最後の一区切り")):
                if not (w["dir"] and w["ok"]): continue
                F_, S_ = w["end_px"], w["start_px"]
                ax.plot([d.n_at("H4", np.datetime64(w["start_t"], "ns")) - 1, d.n_at("H4", np.datetime64(w["end_t"], "ns")) - 1], [S_, F_], color=col, lw=1.6, marker="o", label=f"{word} {S_:.3f}→{F_:.3f}")
                for p, ls in ((.5, "-"), (.618, "--"), (.786, ":")):
                    ax.axhline(F_ - p * (F_ - S_), color=col, lw=.9, ls=ls, label=f"{word[0]} {100 * p:.1f}%")
            for h_ in ("k31B", "k31A"):
                text.append(f"{h_[-1]}: {o[h_ + '_state']} 一番深い戻り={o[h_ + '_depth'] or '-'} 50%に届く={o[h_ + '_reach50']} 50〜61.8の中={o[h_ + '_in_zone']} 61.8を通り過ぎ={o[h_ + '_past618']} 78.6も越えた={o[h_ + '_past786']}")
            text.append(f"K30 軸の数: Bで数える {o['k30B_n']}{'(小ロット)' if o['k30B_small_lot'] else ''} / Aで数える {o['k30A_n']}{'(小ロット)' if o['k30A_small_lot'] else ''}")
    elif typ == "C":
        fig = plt.figure(figsize=(14, 8.6), dpi=80)
        spots = (("w", "W", [.05, .60, .43, .31], 60, "週足"), ("d", "D", [.55, .60, .43, .31], 90, "日足"),
                 ("h4", "H4", [.05, .22, .43, .31], 100, "4時間足"), ("m5", "M5", [.55, .22, .43, .31], 120, "5分足"))
        for key, t, box, cnt, word in spots:
            ax = fig.add_axes(box); n = d.n_at(t, T); a = max(0, n - cnt); candles(ax, d, t, a, n, word)
            if ans:
                H, L = B.swings(d, T, t)
                ax.plot([q for q in H if q >= a], [d.arr[t][1][q] for q in H if q >= a], "v", ms=9, color="black")
                ax.plot([q for q in L if q >= a], [d.arr[t][2][q] for q in L if q >= a], "^", ms=9, color="black")
                if key != "w":
                    px = o[f"k14_{key}_px"]
                    if px != "": ax.axhline(px, color="#6a1b9a", lw=1.2, ls="--")
        if ans:
            text.append("K13(▼▲=使った山谷): " + " / ".join(f"{w}={o['k13_' + k]}" for k, w in (("w", "週"), ("d", "日"), ("h4", "4時間"), ("h1", "1時間"), ("m15", "15分"), ("m5", "5分"))))
            text.append(f"K14(紫の点線={'押し安値' if sg > 0 else '戻り高値'}。○=実体で崩れていない): 日={o['k14_d_held']} 4時間={o['k14_h4_held']} 場面の足({tf})={o['k14_scene_held']} 5分={o['k14_m5_held']}")
    elif typ == "D":
        fig, ax = fig_one(); n = d.n_at(tf, T); a = max(0, n - 160); candles(ax, d, tf, a, n, f"場面の足 {tf}")
        if ans:
            lo, hi = float(d.arr[tf][2][a:n].min()), float(d.arr[tf][1][a:n].max())
            for side, col in (("upper", "#c62828"), ("lower", "#1565c0")):
                L_ = x["R"]["slant"][tf][side]; e = next((e for e in L_ if e["pat"]), L_[0] if L_ else None)
                if e is not None: seg(ax, d, tf, e["ln"], a, n, color=col, lw=1.5, label="斜めの上の線" if side == "upper" else "斜めの下の線")
            near = I.atr_h4(x); now = x["R"]["close_px"]
            lv = sorted((q for q in x["R"]["levels"] if abs(100 * (now - q["px"])) <= near), key=lambda q: abs(q["px"] - now))[:3]
            for k, q in enumerate(lv): ax.axhline(q["px"], color="gray", lw=.9, label="近い水平の線(3本まで)" if not k else None)
            for key in ("tops", "bottoms"):
                nk = x["R"]["neck"][tf][key]
                if nk["name"] != "なし": ax.axhline(nk["neck_px"], color="#6a1b9a", lw=1, ls="-.", label=f"首 {nk['name']}")
            got = {}
            up = sg > 0
            born = d.n_at(tf, np.datetime64(rep.time_utc, "ns") - np.timedelta64(5, "m"))
            for N in I.v6h.WINDOWS:
                for q in I.owner_lines(d, tf, up, born, N, pairs=True)[1]: got.setdefault((q["a"], q["b"]), q)
            lost = [q for q in got.values() if (q["touches"] >= 2 and (q["cross"] or q["dead"])) or (q["touches"] < 2 and q["within"] >= 2)]
            px = d.arr[tf][1 if up else 2]
            for k, q in enumerate(sorted(lost, key=lambda q: abs(float(px[q["a"]]) + (1 if up else -1) * q["slope"] * (born - q["a"]) - now))[:2]):
                seg(ax, d, tf, (q["a"], float(px[q["a"]]), q["b"], (1 if up else -1) * q["slope"]), a, n, color="#ef6c00", lw=5, ls="-", alpha=.45, zorder=0, label="足した条件で消えた線(2本まで。太い橙)" if not k else None)
            ax.set_ylim(lo - (hi - lo) * .08, hi + (hi - lo) * .08)
            text.append("K22 有った: " + " ".join(f"{w}={o['k22_' + k]}" for k, w in (("horizontal", "水平"), ("slant", "斜め"), ("neck", "首"), ("support", "支え"), ("resistance", "抵抗"))))
            text.append(f"K25 名前の付く型({o['k25a_pattern']}): {o['k25a_state']} 入る向きに抜けた={o['k25a_dir']} / 狭くなる上下2本の外にいる={o['k25b_outside']}")
            text.append(f"K20 所有者の決まりの線 {o['k20_lines_owner']}本、足した条件で消えた {o['k20_lines_owner'] - o['k20_left']}本")
    elif typ == "E":
        fig, ax = fig_one(); a = max(0, min(i0 - 20, n5 - 80)); candles(ax, d, "M5", a, n5, "5分足")
        ax.axvline(i0, color="gray", lw=1, ls=":", label="線を抜けた足")
        if rep.type != "1": ax.axhline(float(rep.line_px), color="black", lw=1, label=f"場面の線 {float(rep.line_px):.3f}")
        else:
            j = np.arange(a, n5); ax.plot(j, [float(I.v6h.at(s["e"]["ln"], d.n_at(s["line_tf"], read.prev5(d, k)))) for k in j], color="black", lw=1, label="場面の線(斜め)")
        if ans:
            lo, hi = float(d.arr["M5"][2][a:n5].min()), float(d.arr["M5"][1][a:n5].max()); pad = (hi - lo) * .15
            w = x["R"]["wave"]["H4"]; q = I._role(xl)[0]
            if w["ok"] and w["dir"] == sg: ax.axhspan(w["band_lo_px"], w["band_hi_px"], color="#1565c0", alpha=.12, label="4時間足の戻りの帯(a・b)")
            if q is not None: ax.axhspan(q["px"] - read.Z, q["px"] + read.Z, color="#c62828", alpha=.25, label="役割の線±3pips(a。下の足の線のことも)")
            lines = [float(v["px"]) for v in x["R"]["levels_raw"] if v["tf"] == "H4"] + [float(v) for v in read.upper_swings(d, T, "H4")[0]]
            k = 0
            for p in lines:
                if lo - pad <= p <= hi + pad: ax.axhspan(p - read.Z, p + read.Z, color="#2e7d32", alpha=.2, label="4時間足・日足の山谷±3pips(b)" if not k else None); k += 1
            bars = I._m5(xl, i0, n5)
            for j, kk in zip(range(i0, n5), bars):
                if B.MI.confirm(kk, sg): ax.plot(j, d.arr["M5"][2 if sg > 0 else 1][j], "*" , ms=14 if kk["body"] >= 2 else 9, color="#ff8f00")
            ax.set_ylim(lo - pad, hi + pad)
            text.append(f"K40 上の足の帯の中の反転の足: a(戻りの帯+役割の線。15分・1時間の線も入る)={o['k40_up_a']} / b(上の足だけ: 戻りの帯+4時間足・日足の線)={o['k40_up_b']}")
            text.append(f"K42 抜けた足から(★大=2ATR以上): 1ATR={o['k42_from_break_1atr']} 2ATR={o['k42_from_break_2atr']} / 抜けた足を除く: 1ATR={o['k42_after_break_1atr']} 2ATR={o['k42_after_break_2atr']}")
    elif typ == "G":
        ltf = s["line_tf"]; n = d.n_at(ltf, T); brk = np.datetime64(rep.time_utc, "ns"); ref = d.n_at(ltf, brk - np.timedelta64(5, "m"))
        fig, ax = fig_one(); a = max(0, min(ref - 60, n - 100)); candles(ax, d, ltf, a, n, f"線の足 {ltf}")
        ax.axvline(ref, color="gray", lw=1, ls=":", label="抜けた足")
        seg(ax, d, ltf, s["e"]["ln"] if rep.type != "4" else (a, float(rep.line_px), a, 0.0, []), a, n, color="black", lw=1.2, label="場面の線")
        if ans:
            h_, l_ = d.arr[ltf][1], d.arr[ltf][2]
            for z0, col, word in ((ref - 20, "#9e9e9e", "その前の10本の高安"), (ref - 10, "#ff8f00", "抜ける直前10本の高安")):
                ax.add_patch(plt.Rectangle((z0 - .5, l_[z0:z0 + 10].min()), 10, h_[z0:z0 + 10].max() - l_[z0:z0 + 10].min(), fill=False, ec=col, lw=2, label=word))
            _lv, _A, near, other = I.k27_cluster(xl, s["e"], ref)
            if rep.type == "4":
                k = B.S.pivot_i(d, rep.tf, rep.a_t); other = [q for q in near if not (d.end[rep.tf][k - 1] < d.end[ltf][q] <= d.end[rep.tf][k])]
            px = d.arr[ltf][1 if sg > 0 else 2]
            for group, mk, word in (([q for q in near if q not in other and q >= a], "x", "線を作った点(数えない)"), ([q for q in other if q >= a], "o", "たまる所の山谷")):
                if group: ax.plot(group, [px[q] for q in group], mk, ms=9, color="#6a1b9a", mfc="none", label=word)
            text.append(f"(1)幅が縮んだ: 10本 {o['k27_squeeze_ratio_10']}倍={o['k27_squeeze_10']} / 20本 {o['k27_squeeze_ratio_20']}倍={o['k27_squeeze_20']}  (2)線に触れた点を除く山谷 {o['k27_stops_other_n']}個={o['k27_stops_other']}")
            text.append(f"(3)抜けた時の上の足と同じ向き={o['k27_dir_brk']}(行の時刻の BH の列={o['k27_dir_bhrow']})  そろった数 10本で{o['k27_n10']} 20本で{o['k27_n20']}  元の K27={o['K27_orig']}")
    else:
        bars = B.C.bars(d, tf, T); Iv = B.MI.indicators(bars); m = len(bars); a = max(0, m - 120)
        fig = plt.figure(figsize=(14, 8), dpi=80)
        ax = fig.add_axes([.05, .50, .93, .40]); ax.plot(bars.c.values[a:], color="black", lw=1, label="終値")
        for k, col, word in (("s20", "#ef6c00", "SMA20"), ("up", "gray", "BB±2σ"), ("dn", "gray", None)): ax.plot(Iv[k].values[a:], color=col, lw=.9, label=word)
        ax.set_title(f"{tf} 足", fontsize=11, loc="left"); ax.legend(fontsize=9, loc="upper left", ncol=3)
        ax2 = fig.add_axes([.05, .36, .93, .11]); ax2.bar(range(m - a), Iv["his"].values[a:], color="gray"); ax2.plot(Iv["mac"].values[a:], color="#c62828", lw=1); ax2.plot(Iv["sig"].values[a:], color="#1565c0", lw=1); ax2.axhline(0, color="black", lw=.6); ax2.set_title("MACD", fontsize=9, loc="left")
        ax3 = fig.add_axes([.05, .22, .93, .10]); ax3.plot(Iv["rsi"].values[a:], color="black", lw=1); ax3.axhline(70, color="gray", lw=.6); ax3.axhline(30, color="gray", lw=.6); ax3.set_title("RSI", fontsize=9, loc="left")
        if ans:
            text.append(f"K45 待ち={o['k45_wait'] or 'なし'} 状態で読んだ答え={o['k45_state_verdict']} / MACD ゼロライン={o['k45_macd_zero']} クロス={o['k45_macd_cross']} ヒストグラム={o['k45_macd_hist']}")
            text.append(f"K38 型={o['k38_name']}(型の向き={o['k38_pattern_dir']}) 4時間足の流れと同じ={o['k38_with_flow_h4']} 1時間足の流れと同じ={o['k38_with_flow_h1']}")
    if typ != "A" and typ != "B":
        for axx in (fig.axes if typ == "C" else fig.axes[:1]):
            if typ == "F":                                     # 下の指標の段には描かない
                axx.axhline(E, color="#000000", lw=1.2, ls="-."); axx.legend(*axx.get_legend_handles_labels(), fontsize=9, loc="upper left", ncol=3)
            else: axx.axhline(E, color="#000000", lw=1.2, ls="-.", label=f"入る値段 {E:.3f}")
    text.insert(0, f"入る値段 {E:.3f}({'黒い実線' if typ in 'AB' else '黒い一点鎖線'}) / 場面の線からの距離 {r['entry_from_line_pips']} pips(+は入る向きの側)")
    fig.suptitle(head, fontsize=13, x=.01, ha="left")
    if typ in "ABDEG":
        h, l = fig.axes[0].get_legend_handles_labels()
        if h: fig.legend(h, l, loc="upper left", bbox_to_anchor=(.02, .375 if typ == "A" else .295), ncol=4 if typ == "A" else 5, fontsize=10, frameon=False)
    footer(fig, text, y=.255 if typ == "A" else .18 if typ in "ABDEG" else .16)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / (f"{name}_q.png" if mode == "q" else f"{name}.png"); fig.savefig(p); plt.close(fig)
    assert p.stat().st_size <= 300_000, (p, p.stat().st_size)


def pick(folder):
    T = pd.read_csv(TAB / "step_bi_table.csv.gz", comment="#", dtype=str, keep_default_na=False)
    rng = np.random.RandomState(20270108); used, out = [], []
    flat = T.cline_px != ""
    pools = [("A", T[T.sshoulder_px != ""]), ("B", T[(T.k31B_past618 == "○")]), ("C", T[(T.k14_h4_held == "×")]), ("D", T[T.k25a_state != "型なし"]),
             ("E", T[T.k42_from_break_2atr == "○"]), ("F", T[T.k45_wait != ""]), ("G", T[T.K27_strict_10 == "○"]),
             ("A", T[flat & (T.s786_px != "")]), ("B", T[T.k30B_n == "2"]), ("C", T[T.k13_d == "レンジ"]), ("D", T[T.k20_no_loss == "×"]),
             ("E", T[T.k40_up_a == "○"]), ("G", T[(T.K27_orig == "○") & (T.K27_strict_10 == "×")]),
             ("A", T[flat & (T.cline_2x == "×")]), ("B", T[T.k31B_in_zone == "○"]), ("G", T[(T.k27_squeeze_10 == "×") & (T.rep_type == "1")])]
    for i, (typ, pool) in enumerate(pools):
        for j in rng.permutation(len(pool)):
            r = pool.iloc[j]; t = np.datetime64(r.time_utc, "ns")
            if all(abs(t - u) >= np.timedelta64(72, "h") for u in used): used.append(t); out.append(dict(pic=f"BI_{i + 1:02d}", type=typ, id=r.id)); break
    pd.DataFrame(out).to_csv(Path(folder) / "list16.csv", index=False); print(len(out), "枚")


if __name__ == "__main__":
    if sys.argv[2] == "pick": pick(sys.argv[1])
    else:
        d = F.load(B.CACHE); A = B.base().set_index("id", drop=False)
        for q in pd.read_csv(sys.argv[2]).to_dict("records"):
            draw(d, q["pic"], q["type"], A.loc[q["id"]].to_dict(), sys.argv[3]); print(q["pic"], "ok", flush=True)
