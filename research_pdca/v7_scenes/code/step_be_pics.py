"""実験。観測専用 / READY通知不可 / 売買未使用。手順BE の点検の絵(1時間足・15分足・5分足と、12項目の○×と理由)。時刻 T より後の足は描かない。
python -B step_be_pics.py DIR list / DIR draw BE01 BE02 ...   (DIR/c.pkl を使う。入った後の線(止める線・目標の線)は描かない)"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("step_be_rows_p", HERE / "code/step_be_rows.py")
TB = _load("step_be_table_p", HERE / "code/step_be_table.py")
M, S, read, np, pd, C, I, OLD = B.M, B.S, B.read, B.np, B.pd, B.C, B.I, B.OLD
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_be"
SEED = 20270101
JST = np.timedelta64(9, "h")


def rows_all():
    out = []
    for p in TB.PERIODS:
        t = TB.read_table(HERE / f"tables/step_be_{p}.csv.gz"); t["period"] = p; out.append(t)
    return pd.concat(out, ignore_index=True)


def picks():
    """K49 の○の行から6、×の行から6。種を決めて無作為。どの2枚も24時間以上離す。K48 の○は0行なので使えない。"""
    T = rows_all(); rng = np.random.default_rng(SEED); got = []; times = []
    for ans in ("○", "×"):
        pool = T[T.K49 == ans]; n = 0
        for i in rng.permutation(len(pool)):
            r = pool.iloc[int(i)]; t = np.datetime64(r.time_utc, "m")
            if any(abs((t - q) / np.timedelta64(1, "h")) < 24 for q in times): continue
            got.append(r); times.append(t); n += 1
            if n == 6: break
    return [(f"BE{i + 1:02d}", r) for i, r in enumerate(got)]


def jst(t):
    return str(np.datetime64(t, "m") + JST)[5:].replace("T", " ")


def candles(ax, d, tf, a, n):
    o, h, l, c = (x[a:n] for x in d.arr[tf]); x = np.arange(n - a); up = c >= o
    ax.vlines(x, l, h, color=np.where(up, "#c0392b", "#1a5fb4"), lw=.8)
    ax.bar(x, np.maximum(np.abs(c - o), .002), bottom=np.minimum(o, c), width=.65, color=np.where(up, "#ffffff", "#1a5fb4"), edgecolor=np.where(up, "#c0392b", "#1a5fb4"), lw=.8)
    step = max(1, (n - a) // 8)
    ax.set_xticks(x[::step]); ax.set_xticklabels([jst(d.end[tf][a + i]) for i in x[::step]], fontsize=8)
    ax.tick_params(axis="y", labelsize=8); ax.set_xlim(-1, n - a + 9)
    ax.set_ylim(l.min() - (h.max() - l.min()) * .10, h.max() + (h.max() - l.min()) * .10)
    return x, h, l, c


def xof(d, tf, a, n, t):
    """時刻 t に閉じた足の、絵の横の位置。窓の外は None。"""
    j = int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
    return j - a if a <= j < n else None


def hline(ax, px, n, text, color, used, lw=.9, ls="--", left=False):
    """横線と名前。名前が近くの名前と重なる時は、横にずらす。"""
    lo, hi = ax.get_ylim()
    if not lo <= px <= hi: return False
    ax.axhline(px, color=color, lw=lw, ls=ls)
    slots = (2, n * .22, n * .44) if left else (n + 8.5, n * .68, n * .48, n * .28)
    x = next((x for x in slots if all(abs(px - q) > (hi - lo) * .045 or x != y for q, y in used)), slots[-1]); used.append((px, x))
    ax.text(x, px, f"{text} {px:.3f}", fontsize=8, color=color, ha="left" if left else "right", va="bottom", bbox=dict(fc="white", ec="none", alpha=.7, pad=0))
    return True


def draw(d, daily, name, row):
    T = np.datetime64(row.time_utc, "ns"); sg = 1 if row.side == "買い" else -1; tf = row.tf
    R = read.read_data(d, T); f = TB.load_facts(row.period)[row.id]["facts"]
    Tb, groups = B.table(row.period); r = next(Tb[Tb.id == row.id].itertuples(index=False)); rep = B.rep_line(groups, r)
    e, word, line_tf = M.row_line(d, T, rep, sg)
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    mark = I.k40_mark(xl) if row.K40 == "○" else None
    fig = plt.figure(figsize=(21, 14.5), dpi=75)
    panes = [(fig.add_axes([.035, .70, .585, .255]), "H1", 150), (fig.add_axes([.035, .385, .585, .255]), "M15", 110), (fig.add_axes([.035, .06, .585, .265]), "M5", 96)]
    for ax, t, count in panes:
        n = d.n_at(t, T); a = n - count
        _x, h, l, c = candles(ax, d, t, a, n); w = n - a; used = []
        reached = [float(q.split("(")[0].split()[-1]) for q in TB._reached(row.K09_why) if "の線" in q]
        ax.set_title({"H1": "1時間足", "M15": "15分足", "M5": "5分足"}[t], fontsize=11, loc="left")
        # 場面の線(K44・K40)
        ln = e["ln"]; times = d.end[line_tf]; j0 = max(int(ln[0]), int(np.searchsorted(times, d.end[t][a], "left")) - 1); j1 = d.n_at(line_tf, T)
        js = np.arange(max(0, j0), j1)
        if len(js):
            vals = np.array([float(read.v6h.at(ln, int(j))) for j in js]) if rep.type == "1" else np.full(len(js), float(ln[1]))
            xs = np.interp(times[js].astype("int64"), d.end[t][a:n].astype("int64"), np.arange(w), left=np.nan)
            ax.plot(xs, vals, color="#8e24aa", lw=1.6)
            ax.text(w * .6, vals[int(np.nanargmin(np.abs(np.nan_to_num(xs, nan=1e9) - w * .6)))] if np.isfinite(xs).any() and np.nanmax(xs) >= w * .6 else vals[-1],
                    f"場面の線({M.CLS[rep.type]}) 今{vals[-1]:.3f}", fontsize=8, color="#8e24aa", ha="left", va="top")
        brk, back = xof(d, t, a, n, rep.time_utc), xof(d, t, a, n, row.time_utc)
        if brk is not None: ax.annotate("抜けた足", (brk, l[brk] if sg > 0 else h[brk]), (brk - 6, ax.get_ylim()[0 if sg > 0 else 1]), fontsize=8, va="bottom" if sg > 0 else "top", arrowprops=dict(arrowstyle="->", lw=.8))
        if back is not None: ax.annotate(f"返した足=この時刻({row.side})", (back, h[back] if sg > 0 else l[back]), (back - 22, ax.get_ylim()[1 if sg > 0 else 0]), fontsize=8, va="top" if sg > 0 else "bottom", arrowprops=dict(arrowstyle="->", lw=.8))
        # K09 上の足の線・戻りの先・戻りの帯
        if t in ("H1", "M15"):
            for lines, nm, color, lw, ls in ((f["h4_lines"], "K09 4時間足の線", "#2e7d32", .8, "--"), (f["d_lines"], "K09 日足の線", "#8d6e63", 1.2, "-.")):
                for px in lines:
                    hit = any(abs(px - q) < .0006 for q in reached)
                    hline(ax, px, w, nm + ("◀届いた" if hit else ""), color, used, lw * (2.4 if hit else 1), ls)
            if f["extreme"] is not None: hline(ax, f["extreme"], w, "K09 戻りの先" + ("(割れた後の一番深い所)" if f["base_broken"] == "yes" else ""), "#ef6c00", used, 1.0, ":", left=True)
        wv = R["wave"]["H4"]
        if wv["ok"] and wv["dir"] == sg:
            lo, hi = ax.get_ylim()
            if wv["band_hi_px"] >= lo and wv["band_lo_px"] <= hi:
                ax.axhspan(wv["band_lo_px"], wv["band_hi_px"], color="#90caf9", alpha=.18); ax.set_ylim(lo, hi)
                ax.text(0, min(hi, wv["band_hi_px"]), ("K40が使う4時間足の戻りの帯(K31の文では失効)" if "戻りの帯B(K31): 失効" in row.K09_why else "K09・K40 4時間足の戻りの帯(K31)"), fontsize=8, color="#0d47a1", va="top")
        # K39 山谷: ○=新しい読み、×=前のアプリ
        if t in (tf, "H1"):
            m = max(0, n - 1000); o_, h_, l_, c_ = (v[m:n] for v in d.arr[t]); H, L = read.pivots(d, t); k = read.WING[t]
            new = [(q, "H") for q in H if m <= q and q + k <= n - 1] + [(q, "L") for q in L if m <= q and q + k <= n - 1]
            Q = OLD.compare(dict(o=o_, h=h_, l=l_, c=c_, end=d.end[t][m:n], new=sorted((q - m, s) for q, s in new), wing=k, off=m))
            for q, s in new:
                if q >= a: ax.plot(q - a, d.arr[t][1 if s == "H" else 2][q], "o", mfc="none", mec="#000000", ms=8, mew=1.1)
            for q, s, _src in Q["piv"]:
                if q + m >= a: ax.plot(q + m - a, d.arr[t][1 if s == "H" else 2][q + m], "x", color="#e91e63", ms=7, mew=1.5)
            ax.text(.995, 1.01, "K39 黒○=新しい読みの山谷  赤×=前のアプリの山谷", transform=ax.transAxes, fontsize=8, ha="right")
        if t == tf:                                                    # K45・K49 指標(補助)
            s = pd.Series(d.arr[t][3][a - 30:n]); mid = s.rolling(20).mean().values[30:]; sd = s.rolling(20).std(ddof=0).values[30:]
            lim = ax.get_ylim()
            ax.plot(mid, color="#9e9e9e", lw=1); ax.plot(mid + 2 * sd, color="#bdbdbd", lw=.8); ax.plot(mid - 2 * sd, color="#bdbdbd", lw=.8); ax.set_ylim(lim)
            ax.text(0, lim[0], f"K45 灰色=SMA20とBB±2σ(補助)。状態={row.K45_state} BB={row.K45_bb}", fontsize=8, color="#616161", va="bottom")
        # K40 の足
        if mark is not None and t == ("M5" if mark["tf"] == "5分足" else "M15"):
            j = int(np.searchsorted(d.end[t], np.datetime64(mark["t"], "ns"), "left")) - a
            if 0 <= j < w:
                ax.plot(j, mark["tip"], "*", color="#ffb300", ms=17, mec="#000000")
                ax.annotate(f"K40の足・K41={row.K41_why.split(':', 2)[-1].split('(')[0].strip()}", (j, mark["tip"]), (min(j, w * .7), ax.get_ylim()[0 if sg > 0 else 1]),
                            fontsize=8.5, color="#8d6200", ha="right", va="bottom" if sg > 0 else "top", arrowprops=dict(arrowstyle="->", lw=.8, color="#8d6200"))
        # K02 指標の時刻(T 以前だけ)
        ev = TB.events_named()
        for q in ev[(ev.group == "named_in_K02") & (ev.t <= pd.Timestamp(T)) & (ev.t >= pd.Timestamp(d.end[t][a]))].itertuples():
            j = xof(d, t, a, n, np.datetime64(q.t))
            if j is not None: ax.axvline(j, color="#d32f2f", lw=.8, ls=":"); ax.text(j, ax.get_ylim()[1], f"K02 {q.type}", fontsize=8, color="#d32f2f", va="top", rotation=90)
    draw_text(fig, row)
    fig.suptitle(f"実験・観測専用・入ってよいではない   {name}  {row.id}  {jst(T)}(日本時間) {row.side}  場面の足={tf}", fontsize=15, y=.99)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}.png"; fig.savefig(p); plt.close(fig)
    from PIL import Image
    Image.open(p).convert("RGB").quantize(colors=96).save(p, optimize=True)
    print(name, row.id, p.stat().st_size // 1024, "KB", flush=True)


_K53 = {}


def k53_line(row, k):
    """手順BAの K53 の案(s1〜s5)を差し込んで付け直した答え。値段・線は出さない。"""
    if row.period not in _K53: _K53[row.period] = TB.read_table(HERE / f"tables/step_be_k53_{row.period}.csv.gz").set_index("id")
    r = _K53[row.period].loc[row.id]
    return "別の係の K53(入る前の決め)を差し込んだ案: " + " ".join(f"{n}={r[f'{k}_{n}_今']}" for n in ("s1", "s2", "s3", "s4", "s5"))


def draw_text(fig, row):
    def short(s, n):
        s = str(s).replace("〔渡せていない項目: K53〕", "")
        return s if len(s) <= n else s[:n - 1] + "…"
    items = [
        ("K02 危険の予定表", f"今={row.K02} / 指標だけ={row.K02_a_calendar} 講演の日まで={row.K02_b_cal_speechday} 全部={row.K02_c_all}", row.K02_new_why),
        ("K09 上の足の帯か線に届いた", f"案g1={row.K09_g1} 案g2={row.K09_g2}", row.K09_why),
        ("K18 一番急/一番外の線", f"どちら={row.K18_j1_either} 両方={row.K18_j2_both}(急{row.K18_steep or '-'} 外{row.K18_outer or '-'})", row.K18_why),
        ("K39 前のアプリの波と一致", f"半分以上={row.K39_v1_half} 直近の山谷={row.K39_v2_last} 型の名前={row.K39_v3_name}(1時間足 {row.K39_v1_half_H1}/{row.K39_v2_last_H1})", row.K39_why),
        ("K40 帯の中の反転の足", f"h1={row.K40_h1_with_break} h2={row.K40_h2_with_break_near} h3={row.K40_h3_no_break} h4={row.K40_h4_no_break_near}", row.K40_why),
        ("K41 足の名前", f"k1={row.K41_k1_named} k2(逆向きは×)={row.K41_k2_same_side}", row.K41_why),
        ("K44 指標を外しても同じ時刻", f"{row.K44}({row.K44_lines})", row.K44_why),
        ("K45 指標は状態で読む", f"今={row.K45} 案v2={row.K45_v2_range_walk}", row.K45_why),
        ("K47 8項目の記録", f"{row.K47}(○{row.K47_agree} ×{row.K47_disagree} 分からない{row.K47_unknown})",
         " ".join(f"{k}{row[f'K47_{k}']}" for k in C.EIGHT) + "。" + "".join(f" [{k}]{short(row[f'K47_{k}_why'], 44)}" for k in C.EIGHT if row[f'K47_{k}'] != "○")),
        ("K48 割れたら入らない", f"今={row.K48} 案v2(分からないが1つでも)={row.K48_v2_any_unknown}", row.K48_why + "\n" + k53_line(row, "K48")),
        ("K49 5軸", f"m1={row.K49_m1} m2={row.K49_m2_supporting_line}", " ".join(f"{k}{row[f'K49_{k}']}" for k in C.AXES) + "。" + row.K49_why),
        ("K50 6問", f"m1={row.K50_m1} m2={row.K50_m2_q1_same}", " / ".join(f"{q}={row[f'K50_{q}']}" for q in C.QS) + "\n" + k53_line(row, "K50")),
    ]
    fig.text(.635, .968, "(理由の文の中の時刻は UTC。絵の横軸と題は日本時間)", fontsize=9, va="top", color="#616161")
    y = .950
    for title, ans, why in items:
        fig.text(.635, y, f"{title}: {ans}", fontsize=10.5, va="top", color="#0d1b4c")
        y -= .0155
        lines = textwrap.wrap(short(why, 330), 66)[:5]
        fig.text(.645, y, "\n".join(lines), fontsize=8.6, va="top", linespacing=1.2)
        y -= .0117 * len(lines) + .0080


def main(folder, cmd, names):
    P = picks()
    if cmd == "list":
        for name, r in P: print(name, r.period, r.id, r.time_jst, r.side, r.tf, "K49", r.K49, "K44", r.K44)
        return
    B.fast_dtw(folder); _, c = S.load(folder); d = read.prep(c); daily = M.data()["daily"]
    for name, r in P:
        if not names or name in names: draw(d, daily, name, r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
