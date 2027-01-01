"""実験。観測専用 / READY通知不可 / 売買未使用。手順FH: 数える 2,575 行(主・重ね)を id の順に 1 枚 6 場面で全部見る紙。step_dg_sheet.py を写して直した物(元は変えない)。
1 場面 = 上 1時間足 60 本・下 5分足 72 本(K14 が × の場面は下が K14 の足で、割った足まで延ばす)+右に 45 項目の ○×。**入る時刻までに閉じた足だけ**。勝ち負けは読まない。
○× は tables/step_ck_items3.csv.gz。まだ無い時は step_ck_plan3.csv の元の列を直に読む(上書きは未反映)。無い列は「未」。
python3 -B code/step_fh_sheets.py prep 分け 分けの数     線と足を控える(重いのはここだけ)
python3 -B code/step_fh_sheets.py sheet 番号 [番号 …]    番号の枚を描く(同じ名前があれば描かない)
nice python3 -B code/step_fh_sheets.py run k 4 秒        番号を 4 で割った余り k の枚を、秒の間だけ描く
python3 -B code/step_fh_sheets.py sample                  見本 2 枚(つないだ表が無くても描く)
python3 -B code/step_fh_sheets.py index                   紙の組み方(主は6つの時期から1場面ずつ→境目の主→重ね)の表 step_fh_index.csv と空の表 step_fh_look_template.csv
sheet・run は step_ck_items3 が無いと止まる。prep の控えは scratchpad(消えたら、また prep。4 つ並べて約 6 分)。"""
import pickle, re, sys, time, textwrap, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


picture_gate = _load("fhpg", ROOT / "scripts/picture_gate.py"); CHK = _load("fhck", HERE / "code/check_fixed_defects_by_designer.py")
import numpy as np, pandas as pd
rd = CHK.rd
OUT = ROOT / "docs/research/v7_scenes/step_fh"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fh")
JST = np.timedelta64(9, "h"); MIN = dict(M5=5, M15=15, H1=60); N = 6
ITEMS = [f"K{int(k):02d}" for k in "1 2 3 5 6 7 8 9 10 13 14 15 17 18 20 22 23 24 25 27 28 29 30 31 33 34 36 38 39 40 41 42 43 44 45 47 48 49 50 52 53 54 56 57 59".split()]
assert len(ITEMS) == 45


def main_rows():
    m = rd("step_dw7_main"); return m[m["組_合わせ"].isin(["主", "重ね"]) & m["形"].isin(["e2", "c_cf"])].sort_index()


P = 6


def periods(M, drop):
    """主を時刻の順に 6 つの時期に切る(境目の主を外した後がほぼ同じ数)。境目は、等分の所の前後 8 件の中で、時刻の間が一番空いた所。drop = 時期ごとの外す数の見込み。"""
    rows = sorted(M.index[M["組_合わせ"] == "主"], key=lambda i: (M.at[i, "入る時刻_utc"], i)); n = len(rows)
    t = np.array([M.at[i, "入る時刻_utc"] for i in rows], dtype="datetime64[m]"); cuts = [0]
    for k in range(1, P):
        c = round((n - sum(drop)) * k / P) + sum(drop[:k]); cuts.append(max(range(c - 8, c + 9), key=lambda q: (t[q] - t[q - 1], -abs(q - c))))
    cuts.append(n)
    return [rows[cuts[k]:cuts[k + 1]] for k in range(P)]


def seen_by(b, sheets):
    """-> {id: (枚, 番)}: その場面の入った後 24 時間以内の足が、前の枚か同じ枚の絵(1時間足と下の段の、描く足の範囲)に写る、最初の所。伏せの場面は描かないので数えない。"""
    day = np.timedelta64(24, "h"); ids = [i for sh in sheets for i in sh]
    T = {i: np.datetime64(b.M.at[i, "入る時刻_utc"], "ns") for i in ids}; tv = np.array([T[i] for i in ids]); when = tv.astype("int64")
    first = {}
    for no, sh in enumerate(sheets, 1):
        for slot, j in enumerate(sh, 1):
            if j in b.hidden: continue
            for tf, a_, n in b.panels(j):
                end = b.bars[tf][1][a_:n]; k = np.searchsorted(end, tv, "right")          # その場面の入る時刻より後に終わる最初の足
                ok = k < len(end); ok[ok] = end[k[ok]] - np.timedelta64(MIN[tf], "m") < tv[ok] + day
                for q in np.flatnonzero(ok):
                    i = ids[q]
                    if i != j and i not in b.hidden: first.setdefault(i, (no, slot, None))
    at = {i: (no, slot) for no, sh in enumerate(sheets, 1) for slot, i in enumerate(sh, 1)}
    return {i: (v[0], v[1]) for i, v in first.items() if v[0] <= at[i][0]}


def layout(b):
    """-> (紙の一覧, {id: 時期}, 隠し読みでない主の id)。主(各時期から 1 場面ずつ)→ 境目の主(先が写る物)→ 重ね。"""
    M = b.M; drop = [0] * P; best = None
    for _ in range(4):                                         # 外す数を見込んで切り直し、枚が一番少ない切り方を残す
        per = periods(M, drop); out = set()
        while True:
            streams = [[i for i in rows if i not in out] for rows in per]
            sheets = [[s[k] for s in streams if k < len(s)] for k in range(max(map(len, streams)))]
            seen = seen_by(b, sheets)
            if not seen: break
            out |= set(seen)
        drop = [len(out & set(rows)) for rows in per]
        if best is None or (len(sheets), len(out)) < (len(best[1]), len(best[2])): best = (per, sheets, out)
    per, sheets, out = best; period = {i: k + 1 for k, rows in enumerate(per) for i in rows}
    key = lambda i: (M.at[i, "入る時刻_utc"], i)
    for group in (sorted(out, key=key), sorted(M.index[M["組_合わせ"] == "重ね"], key=key)):
        sheets += [group[k:k + N] for k in range(0, len(group), N)]
    assert sorted(i for sh in sheets for i in sh) == sorted(M.index)
    return sheets, period, out


def write_index():
    b = Book(need_items3=False); sheets, period, out = layout(b); seen = seen_by(b, sheets)
    rows = [dict(枚=no, 番=slot, id=i, 組=b.M.at[i, "組_合わせ"], 時期=period.get(i, ""), 伏せ="○" if i in b.hidden else "",
                 隠し読み="○" if b.M.at[i, "組_合わせ"] == "主" and i not in out and i not in b.hidden else "×",
                 先に見える="○" if i in seen else "", 写る枚=seen[i][0] if i in seen else "", 写る番=seen[i][1] if i in seen else "")
            for no, sh in enumerate(sheets, 1) for slot, i in enumerate(sh, 1)]
    X = pd.DataFrame(rows); X.to_csv(TAB / "step_fh_index.csv", index=False)
    X[["枚", "番", "id"]].assign(入るか="", 理由="").to_csv(TAB / "step_fh_look_template.csv", index=False)
    main = X[X.組 == "主"]; blind = X[X.隠し読み == "○"]
    print("対応表", len(X), "行", X.枚.max(), "枚 | 隠し読みの主", len(blind), "行", blind.枚.min(), "〜", blind.枚.max(), "枚", "| 境目で外した主", len(out), "枚", int(main[main.id.isin(out)].枚.min()), "〜", int(main[main.id.isin(out)].枚.max()),
          "| 重ねの最初の枚", int(X[X.組 == "重ね"].枚.min()), "| 主の伏せ", int((main.伏せ == "○").sum()))
    print("隠し読みの主で先に見える", int((blind.先に見える == "○").sum()), "| 主の全部で先に見える", int((main.先に見える == "○").sum()), "| 6 未満の主の枚", int((blind.groupby("枚").size() < 6).sum()))


def hidden():
    """最後の確かめ用の場面と、隠して読んだ場面(step_dg_sheet.banned と同じ)。絵にしない。"""
    pat = r"\b(?:BL|R|X)\d{4}\b"; got = set(re.findall(pat, (HERE / "FINAL32.md").read_text()))
    for f in (HERE / "notes").glob("*.md"):
        for line in f.read_text().splitlines():
            if "最後の" in line: got |= set(re.findall(pat, line))
    return got | set(pd.read_csv(TAB / "step_dd_blind_key_after.csv", comment="#", dtype=str).id)


def prep(k, n):
    C = _load("fhd65", HERE / "code/step_d65_cols.py"); c = C.Ctx(); d, NS = c.d, C.NS; W.mkdir(parents=True, exist_ok=True)
    if not (W / "bars.pkl").exists():
        (W / f"bars.tmp{k}").write_bytes(pickle.dumps({tf: (tuple(np.asarray(v) for v in d.arr[tf]), np.asarray(d.end[tf])) for tf in MIN})); (W / f"bars.tmp{k}").replace(W / "bars.pkl")
    M = main_rows(); _ = c.S
    cy = c.T.set_index("id")["線の種類"]; tri = rd("step_cx2_tri_confirmed"); brk27 = rd("step_dn5_k27b")["抜けた足"]; e5 = d.end["M5"]; out = {}
    brk_fix = c.T.set_index("id")["brk_fix"]
    for i, r in M.iloc[k::n].iterrows():
        T = NS(r["入る時刻_utc"]); back = None; name = ""
        if r["形"] == "c_cf":
            j = i[:-3]; fns = [c.tri_fn(j, True), c.tri_fn(j, False)]; name = f"三角の線({tri.at[j, 'name']}・上下2本)"
        else:
            x, G, B3 = c.S[i]; s = C.J.scene(d, x, G, B3[i]); fns = [s["fn"]]; back = NS(s["r"].after_touch_t)
            name = cy.get(i, "") or c.pre.at[i, "line_name"]
            if name == "型の線:型なしの線": name = "線(型なし)"
        b = brk_fix.get(i, "") or brk27.get(i, "")
        lines = {}
        for tf, nb in (("H1", 60), ("M5", 330), ("M15", 330)):
            n_ = d.n_at(tf, T); end = d.end[tf][max(0, n_ - nb):n_]
            lines[tf] = [np.array([float(fn(int(np.searchsorted(e5, t, "right")) - 1)) if t >= e5[0] else np.nan for t in end]) for fn in fns]
        out[i] = dict(name=name, back=back, brk=NS(b) if b else None, lines=lines)
    (W / f"scene_{k}.pkl").write_bytes(pickle.dumps(out)); print("prep", k, len(out), round(time.time() - T0), "秒")


class Book:
    def __init__(self, need_items3=True):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        for f in font_manager.findSystemFonts():
            if "ipag" in f.lower() or "NotoSansCJK" in f: font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
        self.mpl, self.plt = matplotlib, plt
        self.bars = pickle.loads((W / "bars.pkl").read_bytes()); self.S = {}
        for p in sorted(W.glob("scene_*.pkl")): self.S.update(pickle.loads(p.read_bytes()))
        self.M = main_rows(); self.hidden = hidden(); self.fa2 = rd("step_fa2_cols")
        plan = not (TAB / "step_ck_items3.csv.gz").exists()
        if plan and need_items3: sys.exit("tables/step_ck_items3.csv.gz が無いので描かない")
        T = CHK.Table(plan); self.source = "つなぐ前の元の列" if plan else "step_ck_items3"
        self.ids = list(self.M.index); self.ox = pd.DataFrame({c: self.column(T, c) for c in ITEMS}).loc[self.ids]
        f = TAB / "step_fh_index.csv"; self.index = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else None

    def column(self, T, col):
        if not T.plan: return T.X[col].reindex(T.ids).fillna("") if col in T.X else pd.Series("", index=T.ids)
        out = pd.Series("", index=T.ids, dtype=object)
        for p in T.P:
            if p["項目"] != col or p["種類"] != "答え": continue
            ii = T.ids[T.B.loc[T.ids, "形"] == p["形"]]
            for name in p["元の表"].split("+"):
                try: t = T.B if name == "@土台" else T.src(name); got = ii[ii.isin(t.index)]; out[got] = t.loc[got, p["列"]]
                except (StopIteration, KeyError): pass                  # 表か列がまだ無い -> 未
        return out

    def k14(self, i):
        """K14 が × の行だけ -> dict(tf, px, pivot, brk, pips)。割った足が表に無ければ brk=None。"""
        if self.ox.at[i, "K14"] != "×" or i not in self.fa2.index: return None
        a = self.fa2.loc[i]; tf = a["K14_足"]; ns = lambda s: np.datetime64(s, "ns") if s else None
        if not a["K14_main_値段"]: return None
        o = dict(tf=tf, px=float(a["K14_main_値段"]), pivot=ns(a["K14_main_山谷の足"]), brk=ns(a["K14_main_割った足"]), pips=None)
        if o["brk"] is not None:
            (arr, end) = self.bars[tf]; q = int(np.searchsorted(end, o["brk"])); sg = 1 if self.M.at[i, "向き"] == "買い" else -1
            assert end[q] == o["brk"]; o["pips"] = round(float(sg * (o["px"] - arr[3][q]) * 100), 1); o["q"] = q
            assert o["pips"] > -.05, (i, o["pips"])
        return o

    def panels(self, i):
        """絵に描く足の範囲 -> [(足, 始め, 終わり)](上 1時間足・下)。"""
        k14 = self.k14(i); T = np.datetime64(self.M.at[i, "入る時刻_utc"], "ns"); out = []
        for tf, n_bars, k in (("H1", 60, None), (k14["tf"] if k14 else "M5", 72, k14)):
            n = int(np.searchsorted(self.bars[tf][1], T, "right"))
            if k and k["brk"] is not None: n_bars = min(max(n_bars, n - k["q"] + 6), 320)
            out.append((tf, max(0, n - n_bars), n))
        return out

    def sheets(self):
        return [g.sort_values("番", key=lambda v: v.astype(int)).id.tolist() for _, g in self.index.groupby(self.index.枚.astype(int), sort=True)]

    def draw(self, ax, i, tf, k14=None):
        r = self.M.loc[i]; s = self.S[i]; T = np.datetime64(r["入る時刻_utc"], "ns"); sg = 1 if r["向き"] == "買い" else -1
        arr, end_all = self.bars[tf]; _tf, a, n = self.panels(i)[0 if tf == "H1" else 1]; assert _tf == tf
        o, h, l, cl = (v[a:n] for v in arr); end = end_all[a:n]
        assert end[-1] <= T, (i, tf, "入った後の足が混じる")
        x = np.arange(len(o)); col = np.where(cl >= o, "#d62728", "#1f77b4")
        ax.vlines(x, l, h, color=col, lw=.8, zorder=2)
        body = np.minimum(o, cl); ax.vlines(x, body, body + np.maximum(np.abs(cl - o), 2e-3), color=col, lw=max(.9, .7 * 235 / (len(o) + 2)), zorder=2)
        px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        vals = [h.max(), l.min(), px, stop, tp] + ([k14["px"]] if k14 else [])
        pad = (max(vals) - min(vals)) * .14; lo, hi = min(vals) - pad, max(vals) + pad
        for y in s["lines"][tf]:
            y = y[-len(o):]; assert len(y) == len(o), (i, tf, len(y), len(o))
            ax.plot(x, y, color="#ff7f0e", lw=1.6, zorder=3)
        for v, color in ((px, "#000000"), (stop, "#e60000"), (tp, "#2ca02c")): ax.axhline(v, color=color, lw=1.2, zorder=1.5)
        off = (hi - lo) * .05
        for t, shape, color in ((s["brk"], "^" if sg > 0 else "v", "#7b2cbf"), (s["back"], "o", "#8c564b")):
            if t is None or t > T or t <= end[0] - np.timedelta64(MIN[tf], "m"): continue
            k = int(np.searchsorted(end, t, "left"))
            if k >= len(end): continue
            y = l[k] - off if sg > 0 else h[k] + off
            if color == "#8c564b": y -= sg * off
            ax.plot([k], [y], shape, color=color, ms=8, zorder=4, ls="none")
        if k14:
            j = 0 if k14["pivot"] is None else int(np.searchsorted(end, k14["pivot"], "left"))
            ax.hlines(k14["px"], j, len(o) - 1, color="#008b8b", lw=1.5, ls="--", zorder=3.5)
            if k14["brk"] is not None and k14["brk"] >= end[0]:
                k = int(np.searchsorted(end, k14["brk"])); assert end[k] == k14["brk"] <= T
                ax.plot([k], [cl[k]], "X", color="#008b8b", mec="#000000", ms=11, zorder=5, ls="none"); ax.axvline(k, color="#008b8b", lw=.8, ls=":", zorder=1)
        ax.set_ylim(lo, hi); ax.set_xlim(-1, len(o) + .5)
        ticks = [0, len(o) // 2, len(o) - 1]
        ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(end[k] + JST).strftime("%m/%d %H:%M") for k in ticks], fontsize=8)
        for lab, ha in zip(ax.get_xticklabels(), ("left", "center", "right")): lab.set_horizontalalignment(ha)
        ax.tick_params(axis="y", labelsize=8); ax.yaxis.set_major_formatter(self.mpl.ticker.FormatStrFormatter("%.2f"))
        ax.text(.005, .99, dict(H1="1時間足", M5="5分足", M15="15分足")[tf], transform=ax.transAxes, va="top", ha="left", fontsize=10, bbox=dict(fc="white", ec="none", alpha=.7, pad=1))

    def sheet(self, ids, path, title):
        plt = self.plt; fig = plt.figure(figsize=(22, 12.6), dpi=90)
        outer = fig.add_gridspec(2, 3, left=.028, right=.994, top=.9, bottom=.028, wspace=.1, hspace=.2)
        for slot, i in enumerate(ids):
            cell = outer[slot].subgridspec(1, 2, width_ratios=[3.5, 1], wspace=.02); inner = cell[0].subgridspec(2, 1, hspace=.24)
            ax = [fig.add_subplot(inner[k]) for k in (0, 1)]; side = fig.add_subplot(cell[1]); side.axis("off")
            if i in self.hidden:
                for a_ in ax: a_.axis("off")
                ax[0].text(.5, .5, f"{slot + 1}) {i}\n伏せ(最後の確かめ用・隠し読み)", ha="center", va="center", fontsize=14, transform=ax[0].transAxes); continue
            r = self.M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); k14 = self.k14(i)
            self.draw(ax[0], i, "H1")
            self.draw(ax[1], i, k14["tf"] if k14 else "M5", k14)
            try:
                ok, risk, gain, rr = picture_gate.check(sg, px, stop, tp); sizes = f"損切り {risk} pips / 利確 {gain} pips({rr:.2f}倍)"
            except ValueError:
                ok, sizes = False, "損切りが置けない"
            when = pd.Timestamp(np.datetime64(r["入る時刻_utc"], "ns") + JST).strftime("%Y/%m/%d %H:%M")
            ax[0].set_title(f"{'' if ok else '【見送り】'}{slot + 1}) {i}  {r['向き']}  日本 {when}\n{sizes}\n橙の線 = {self.S[i]['name']}", fontsize=11, loc="left", color="black" if ok else "#c00000")
            if k14:
                word = "押し安値" if sg > 0 else "戻り高値"
                if k14["brk"] is None: t = f"K14×: {word} {k14['px']:.3f}(点線)。割った足は表に無い"
                else:
                    out_ = "(窓の外)" if k14["brk"] < self.bars[k14["tf"]][1][max(0, int(np.searchsorted(self.bars[k14['tf']][1], np.datetime64(r['入る時刻_utc'], 'ns'), 'right')) - 320)] else ""
                    t = f"K14×: {word} {k14['px']:.3f} を {pd.Timestamp(k14['brk'] + JST).strftime('%m/%d %H:%M')} の終値で{k14['pips']}pips{'割れ' if sg > 0 else '超え'}{out_}"
                ax[1].set_title(t, fontsize=9.5, loc="left", color="#006d6d")
            side.text(.02, 1.07, "45項目", fontsize=10, va="top", transform=side.transAxes)
            marks = [{"○": "○", "×": "×", "対象外": "外", "まだ": "まだ", "分からない": "?", "": "未"}.get(v, v[:2]) for v in self.ox.loc[i, ITEMS]]
            for col in (0, 1):
                part = list(zip(ITEMS, marks))[col * 23:(col + 1) * 23]
                for color, want, weight in (("#c00000", lambda m: m == "×", "bold"), ("#000000", lambda m: m == "○", "normal"), ("#888888", lambda m: m not in "○×", "normal")):
                    side.text(.02 + .5 * col, 1.02, "\n".join(f"{k} {m}" if want(m) else "" for k, m in part), fontsize=9.5, va="top", linespacing=1.33, transform=side.transAxes, color=color, fontweight=weight, gid="ox")
        fig.suptitle(f"実験・観測専用(入ってよいではない)  {title}   橙=線  黒=入る値段  赤=損切り  緑=利確  紫の三角=抜けた足  茶の丸=戻った足  日本時間・入る時刻までの足だけ\n"
                     f"○×の出どころ: {self.source}  外=対象外  ?=分からない  未=列がまだ無い", fontsize=12.5, y=.992)
        fig.canvas.draw(); hit = overlaps(self.mpl, fig)
        from PIL import Image
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)       # 描き直さない
        img.quantize(palette=palette(), dither=Image.Dither.NONE).save(path, optimize=True)
        return hit

    def number(self, no, path=None):
        path = path or OUT / f"FH_{no:04d}.png"
        if path.exists(): return None
        S = self.sheets(); return self.sheet(S[no - 1], path, f"FH {no:04d} / {len(S):04d}")

    def check_blind(self):
        """描く前の確かめ: 隠し読みと書いた場面の先が、前の枚・同じ枚に写らないこと(K14 の列が替わると下の段の足の数が変わる)。"""
        bad = set(seen_by(self, self.sheets())) & set(self.index.id[self.index.隠し読み == "○"])
        if bad: sys.exit(f"先が写る隠し読みの場面がある {len(bad)}: {sorted(bad)[:5]} → index を作り直す")


def palette():
    from PIL import Image
    base = ("#000000", "#e60000", "#2ca02c", "#ff7f0e", "#d62728", "#1f77b4", "#7b2cbf", "#8c564b", "#c00000", "#008b8b")
    cols = [(g, g, g) for g in range(0, 256, 17)]
    for c in base:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        cols += [tuple(round(255 + (v - 255) * a) for v in rgb) for a in (1, .75, .5, .25)]
    flat = [v for c in cols for v in c]; p = Image.new("P", (1, 1)); p.putpalette(flat + flat[-3:] * (256 - len(cols)))
    return p


def overlaps(mpl, fig):
    """-> (重なった字の組, はみ出した字)"""
    rend = fig.canvas.get_renderer(); texts = [t for t in fig.findobj(mpl.text.Text) if t.get_visible() and t.get_text().strip()]
    for ax in fig.axes:
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            if not ax.axison: texts = [t for t in texts if t not in [tk.label1 for tk in axis.get_major_ticks()]]
            for tk in axis.get_major_ticks():
                if not min(lim) <= tk.get_loc() <= max(lim): texts = [t for t in texts if t is not tk.label1 and t is not tk.label2]
    box = [(t.get_text(), t.get_window_extent(rend), t.get_gid()) for t in texts]
    pairs = [(a[:25], b[:25]) for n, (a, p, g) in enumerate(box) for b, q, g2 in box[n + 1:] if not (g == g2 == "ox") and min(p.x1, q.x1) - max(p.x0, q.x0) > 1 and min(p.y1, q.y1) - max(p.y0, q.y0) > 1]
    gone = [t[:25] for t, p, _g in box if p.x0 < -1 or p.y0 < -1 or p.x1 > fig.bbox.width + 1 or p.y1 > fig.bbox.height + 1]
    return pairs, gone


def sample(book):
    R = np.random.RandomState(20270129); free = [i for i in book.ids if i not in book.hidden]
    name = {i: book.S[i]["name"] for i in free}; bad = {i for i in free if book.ox.at[i, "K14"] == "×"}
    used = set(); sets = []
    for s in (1, 2):
        pick = []
        for want, k14 in (("水平", True), ("斜め", True), ("三角", None), ("水平", False), ("斜め", False), (("首" if s == 1 else "型なし"), None)):
            pool = [i for i in free if want in name[i] and i not in used and (k14 is None or (i in bad) == k14)]
            i = pool[R.randint(len(pool))]; used.add(i); pick.append(i)
        sets.append(sorted(pick))
    for s, ids in enumerate(sets, 1):
        p = OUT / f"FH_SAMPLE_{s:02d}.png"; k = 2
        while p.exists(): p = OUT / f"FH_SAMPLE_{s:02d}_v{k}.png"; k += 1
        t = time.time(); pairs, gone = book.sheet(ids, p, f"FH 見本 {s}")
        print(p.name, p.stat().st_size, "bytes", round(time.time() - t, 1), "秒 重なり", len(pairs), pairs[:4], "はみ出し", gone[:4])
        for i in ids:
            r = book.M.loc[i]; print("  ", i, r["向き"], r["入る時刻_utc"], "K14", book.ox.at[i, "K14"], name[i], {k: str(v)[:16] for k, v in (book.k14(i) or {}).items() if k != "q"})


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "prep": prep(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "index": write_index()
    else:
        b = Book(need_items3=cmd != "sample"); print("読み込み", round(time.time() - T0, 1), "秒")
        if cmd == "sample": sample(b)
        elif cmd == "sheet":
            b.check_blind()
            for no in map(int, sys.argv[2:]):
                t = time.time(); h = b.number(no); print(no, "もうある" if h is None else f"{time.time() - t:.1f} 秒 重なり {len(h[0])} はみ出し {len(h[1])}")
        else:
            assert cmd == "run"; b.check_blind(); total = len(b.sheets()); k, n, sec = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); done = 0; bad = []
            for no in range(1, total + 1):
                if no % n != k: continue
                if time.time() - T0 > sec: break
                h = b.number(no)
                if h is None: continue
                done += 1
                if h[0] or h[1]: bad.append(no)
            print("分け", k, "描いた", done, "字の重なりがある枚", bad[:20], "まだ無い", sum(not (OUT / f"FH_{x:04d}.png").exists() for x in range(1, total + 1) if x % n == k))
