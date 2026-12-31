"""実験。観測専用 / READY通知不可 / 売買未使用。手順O の列を目で確かめる絵(場面の記録。入る所・出る所は描かない)。
python -B step_o_pics.py DIR key / draw O01 ..."""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


O = _load("v7stepo", HERE / "code/step_o_table.py")
L = O.L
B, S, read, np, pd, plt, dr, I, END = L.B, L.S, L.read, L.np, L.pd, L.plt, L.dr, L.I, L.END
from PIL import Image                                       # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_o"
KEY = HERE / "tables/step_o_key.csv"
BLUE, PUR, ORG, BLK, RED = L.BLUE, L.PUR, L.ORG, L.BLK, "#c62828"


def table(suf):
    A = L.table(suf)
    N = B.read_csv(HERE / f"tables/step_o_{suf}.csv.gz"); M = B.read_csv(HERE / f"tables/step_m_items_{suf}.csv.gz")
    drop = ["time_utc", "side", "K23", "K29", "K31", "K33", "K36"]
    return A.merge(N.drop(columns=drop), on="id").merge(M[["id", "now_px", "band_lo", "band_hi", "neck_px", "neck_dist_pips", "k31_dist_pips", "h4_atr_pips"]], on="id")


def even(pool, n, days, months):
    """時刻順に n 等分し、各区間の真ん中に近い順で、日(と出来れば月)が重ならない行。"""
    pool = pool.sort_values(["time_utc", "side"]).reset_index(drop=True); out = []
    for k in range(n):
        mid = int((k + .5) * len(pool) / n); order = sorted(range(len(pool)), key=lambda i: abs(i - mid))
        for strict in (True, False):
            hit = next((i for i in order if pool.time_jst[i][:10] not in days and (not strict or pool.time_jst[i][:7] not in months)), None)
            if hit is not None: break
        if hit is None: break
        r = pool.iloc[hit]; out.append(r); days.add(r.time_jst[:10]); months.add(r.time_jst[:7])
    return out


def make_key():
    A = pd.concat([table("halfyear"), table("2y_extra")]); days, months = set(), set()
    up = A[(A.K36 != "○") & (A.k36_v_ep_s2 == "○")]; no = A[(A.K36 == "×") & (A.k36_v_ep_s2 == "×") & (A.k36_v_ep_s1 == "×")]
    three = A[(A.k29_v_s2 == "○") | (A.k29_v_s1 == "○")]; word = "k29_v○"
    if not len(three): three = A[(A.k29_n_s2 == "2") | (A.k29_n_s1 == "2")]; word = "2つだけそろう"
    print("K36が○に変わった(s2)", len(up), "元も案も×", len(no), word, len(three))
    rows = [(r, "K36が○に変わった") for r in even(up, 6, days, months)] + [(r, "元も案も×") for r in even(no, 3, days, months)] + [(r, word) for r in even(three, 3, days, months)]
    out = [dict(name=f"O{i:02d}", kind=k, source="items45_halfyear" if r.id[0] == "R" else "items45_2y_extra", id=r.id, time_utc=r.time_utc, side=r.side,
                **{c: r[c] for c in ("K36", "k36_v_ep_s2", "k36_v_ep_s1", "k31_now_w3", "K33", "k29_v_s2", "k29_n_s2", "k29_v_s1", "k29_n_s1")}) for i, (r, k) in enumerate(rows, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).drop(columns=["source", "time_utc"]).to_string(index=False))


def lines_on(ax, r, q, n, far=None):
    """far=この値より遠い(pips)帯は枠に入れず、字だけ(5分足の段が潰れないように)。"""
    now = float(r.now_px); vals = [now]; box = dict(fc="white", ec="none", alpha=.82, pad=.4)
    if r.band_lo and far is not None and float(r.k31_dist_pips) > far:
        below = float(r.band_hi) < now
        ax.text(.01, .02 if below else .97, f"帯(K31) {float(r.band_lo):.3f}〜{float(r.band_hi):.3f} はこの枠の{'下' if below else '上'}。今から {float(r.k31_dist_pips):.1f}pips(下の4時間足の段)", transform=ax.transAxes, color=ORG, fontsize=12, bbox=box, zorder=7)
    elif r.band_lo:
        lo, hi = float(r.band_lo), float(r.band_hi); vals += [lo, hi]; ax.axhspan(lo, hi, color=ORG, alpha=.2)
        ax.text(n * .01, (lo + hi) / 2, f"帯(K31) {lo:.3f}〜{hi:.3f}  今から {float(r.k31_dist_pips):.1f}pips", color=ORG, fontsize=12, va="center", bbox=box, zorder=7)
    if q is not None:
        v = q["px"]; vals.append(v); ax.plot([0, n], [v, v], color=PUR, ls="--", lw=2, zorder=4)
        ax.text(n * .26, v, f"調べた水平の線 {v:.3f}  今から {q['dist']:.1f}pips", color=PUR, fontsize=12, va="bottom", bbox=box, zorder=7)
    if r.neck_px:
        v = float(r.neck_px); vals.append(v); ax.plot([0, n], [v, v], color=BLUE, lw=1.5, zorder=4)
        ax.text(n * .56, v, f"首の線(K33) {v:.3f}  今から {float(r.neck_dist_pips):.1f}pips", color=BLUE, fontsize=12, va="top", bbox=box, zorder=7)
    ax.plot([0, n], [now, now], color=BLK, ls=":", lw=1.6, zorder=4)
    ax.text(n * .84, now, f"今の値段 {now:.3f}", color=BLK, fontsize=12, va="bottom", bbox=box, zorder=7)
    return min(vals), max(vals)


def draw(d, r, kind, suf, work, name):
    Ls = B.read_csv(HERE / f"tables/scene_lines_{suf}.csv"); Ls = Ls[Ls.time_utc < END]
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    lines_, now = O.near_lines(d, T, near)
    pick = None
    for v in ("s2", "s1"):
        px = getattr(r, f"k36v_px_{v}")
        if px and getattr(r, f"k36_v_ep_{v}") == "○":
            pick = next(q for q in lines_ if q["tf"] == getattr(r, f"k36v_tf_{v}") and q["bar_t"] == getattr(r, f"k36v_bar_t_{v}") and abs(q["px"] - float(px)) < 5e-4); why = f"{v} が○にした線"; break
    if pick is None:
        inside = [q for q in lines_ if q["dist"] <= near + 1e-9]
        pool = [q for q in inside if q["u"] == sg] or inside
        pick = min(pool, key=lambda q: (q["dist"], q["px"])) if pool else None; why = "今の値段に一番近い、入る向きに強く抜けた線"
    q = pick
    lines = [(f"{name}  手順O({kind})   {r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {float(r.now_px):.3f}", BLK, 17),
             (f"K36 元={r.K36} → 固まり・止め2以上={r.k36_v_ep_s2} / 止め1以上={r.k36_v_ep_s1}    k31_now={r.k31_now} → 波3本以上={r.k31_now_w3}(波 {r.k31_wave_bars}本)    K33={r.K33}", RED, 15),
             (f"K29 元={r.K29} → 止め2版={r.k29_v_s2}(3つのうち近くでそろうのは {r.k29_n_s2}個) / 止め1版={r.k29_v_s1}({r.k29_n_s1}個)    近さの限り {.25 * near:.1f}pips    帯を通り過ぎた側か={r.past_band}", BLK, 13)]
    if q is None: lines.append(("今の値段から4時間足ATR以内に、強く抜けた事がある水平の線は無い", PUR, 13))
    else:
        dirs = "入る向き" if q["u"] == sg else "入る向きと逆"
        lines.append((f"調べた線 {q['px']:.3f}({I.TFJ[q['tf']]}足の山谷。{why})  一番新しい強い抜けは{dirs}  行き来 {q['breaks']}回 → 固まり {q['ep']} → 今の抜けの前後16本を外して {q['ep_ex']}   "
                      f"抜ける前の止め {len(q['before'])}回 → 固まり {q['before_eps']}   今の値段/戻し={'守っている' if q['held'] else '割れた'}   戻って返し={'あり' if q['conf'] else 'なし'}", PUR, 13))
        lines.append(("番号: 抜けN=行き来の固まり(赤×) / 今=今の抜けの前後16本で外した行き来(灰色×) / 止N=抜ける前の止めの固まり(青○) / 点線の縦=一番新しい強い抜け", BLK, 12))

    def overlay(fig, p):
        n = p.n - p.a; lo, hi = lines_on(p.ax, r, q, n, far=60); lo, hi = min(p.lo, lo - .03), max(p.hi, hi + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi)
    top = L.base_picture(d, r, Ls, work, overlay)
    fig = plt.figure(figsize=(22, 19.5))
    if q is not None:
        tf, px = q["tf"], q["px"]; _, h, l, c = d.arr[tf]
        fl, rest = q["flips"], q["rest"]; grp = dict(zip(rest, O.groups(rest)))
        bef = [d.off.get(tf, 0) + k for k in q["before"]]; assert set(bef) <= set(q["touches"]); sgrp = dict(zip(bef, O.groups(bef)))
        for rect, start, title in (([.04, .70, .95, .28], q["a"], f"{I.TFJ[tf]}足の数える範囲の全部 {q['n'] - q['a']}本(右端=この場面)。固まりの番号は始めの足に1つ"),
                                   ([.04, .385, .95, .27], max(q["a"], q["n"] - 200), f"右端の拡大: 直近の{I.TFJ[tf]}足 200本まで")):
            ax = fig.add_axes(rect); lo, hi = L.candles(ax, d, tf, start, q["n"]); n = q["n"] - start; lo, hi = min(lo, px - .03), max(hi, px + .03); pad = .15 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
            ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); L.level(ax, n, px, f"調べた線 {px:.3f}", PUR, "--", 1.4)
            seen = set()
            for i in fl:
                if i < start: continue
                if i not in grp: ax.plot(i - start, float(c[i]), "x", ms=7, color="#808080", mew=1.4, zorder=5); word, col, key = "今", "#606060", "今"
                else: ax.plot(i - start, float(c[i]), "x", ms=8, color=RED, mew=1.8, zorder=6); word, col, key = f"抜け{grp[i]}", RED, grp[i]
                if key not in seen:
                    seen.add(key); ax.annotate(word, (i - start, float(c[i])), textcoords="offset points", xytext=(0, 16 + 12 * (len(seen) % 2)), ha="center", color=col, fontsize=11.5, zorder=7,
                                                arrowprops=dict(arrowstyle="-", ls=":", lw=.8, color=col))
            done = set()
            for i in bef:
                if i < start: continue
                y = float(l[i] if c[i - 1] > px else h[i]); ax.plot(i - start, y, "o", ms=8, mfc="none", mec=BLUE, mew=1.8, zorder=6)
                if sgrp[i] not in done:
                    done.add(sgrp[i]); ax.annotate(f"止{sgrp[i]}", (i - start, y), textcoords="offset points", xytext=(0, -20 - 12 * (len(done) % 2)), ha="center", va="top", color=BLUE, fontsize=11.5, zorder=7,
                                                   arrowprops=dict(arrowstyle="-", ls=":", lw=.8, color=BLUE))
            j = q["bk"] - start
            if j >= 0: ax.axvline(j, color=BLK, lw=1, ls=":"); ax.text(j, .99, "一番新しい強い抜け", transform=ax.get_xaxis_transform(), fontsize=11, va="top", ha="right")
            ax.set_title(title, fontsize=13, loc="left")
    m = re.search(r"4時間足の波 ([\d.]+)\(([^)]+)\)(?:\([^)]*\))?→([\d.]+)\(([^)]+)\)", r.K31_why.split(" / 参考")[0])
    z = d.n_at("H4", T); a = min(L.ix(d, "H4", m[2]) - 20, z - 120) if m else z - 200
    bx = fig.add_axes([.04, .035, .95, .30]); lo, hi = L.candles(bx, d, "H4", a, z); l2, h2 = lines_on(bx, r, q, z - a); lo, hi = min(lo, l2), max(hi, h2); pad = .08 * (hi - lo); bx.set_ylim(lo - pad, hi + pad)
    if m:
        for px_, t, word in ((float(m[1]), m[2], "波の始まり"), (float(m[3]), m[4], "波の端")):
            L.tag(bx, L.ix(d, "H4", t) - a, px_, f"{word} {px_:.3f}", ORG, px_ == max(float(m[1]), float(m[3])), 0, ms=11)
    bx.set_title(f"4時間足(右端=この場面)。帯・調べた線・首の線・今の値段。波の長さ {r.k31_wave_bars}本", fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    L.stack([L.banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work_o"; work.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        tables = {}
        for name, i, kind, src in zip(K["name"], K.id, K.kind, K.source):
            if name not in sys.argv[3:]: continue
            suf = src.replace("items45_", "")
            if suf not in tables: tables[suf] = table(suf)
            T2 = tables[suf]; draw(d, next(T2[T2.id == i].itertuples()), kind, suf, work, name)
