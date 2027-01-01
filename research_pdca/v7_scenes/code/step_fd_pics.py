"""実験・観測専用。勝ち負けは読まない。FD の絵 2 枚(K24 の 3 場面・K41 の 3 場面)。足は入る時刻まで。
python3 -B code/step_fd_pics.py"""
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("fdp_cols", "step_fd_cols.py"); np, rd, OK, NG, S = F.np, F.rd, F.OK, F.NG, F.S
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for f in fm.findSystemFonts():
    if "gothic" in f.lower() or "cjk" in f.lower():
        fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")


class Pics:
    def __init__(self):
        self.X = rd("step_fd_cols.csv.gz").set_index("id"); self.M = rd("step_dw6_main.csv.gz").set_index("id"); self.D = rd("step_dw5_main.csv.gz").set_index("id")
        self.J = F.judge_new(); self.E = F.Env(); self.B = F.Bars(self.E.d); self.K40 = rd(F.K40_TABLE).set_index("id")

    def panel(self, ax, i, head, kind):
        J = self.J; b = J.b5; x = self.X.loc[i]; m = self.D.loc[i]; T_s = self.M.at[i, "入る時刻_utc"][:16]
        r = F.T.one(J, i, T_s); o = r["_o"]; line = o["_line"]; w = o["_w"]; brk = o["_brk"]; n = o["_n"]; dec = o["_o"]["_dec"]; sg = 1 if J.R[i]["ev"]["side"] == "買い" else -1
        ix = lambda t: int(np.searchsorted(b["end"], np.datetime64(t, "ns"), "left"))
        marks = [ix(v) for v in (x.K24_bar_t_prev, x.K24_start_t, x.K24_bar_t) if v]
        a = max(0, min([brk - 8, n - 50] + [j - 6 for j in marks])); a = max(a, n - 170); xs = range(n - a)
        for p, j in enumerate(range(a, n)):
            col = "#d32f2f" if b["c"][j] >= b["o"][j] else "#1565c0"; ax.plot([p, p], [b["l"][j], b["h"][j]], color=col, lw=.8)
            ax.add_patch(Rectangle((p - .35, min(b["o"][j], b["c"][j])), .7, max(abs(b["c"][j] - b["o"][j]), .001), color=col))
        ln = np.array([float(line(j)) for j in range(max(a, brk - 20), n)]); px = np.arange(max(a, brk - 20) - a, n - a)
        ax.plot(px, ln, color="#b7861b", lw=1.5); ax.fill_between(px, ln - w, ln + w, color="#ffb300", alpha=.2)
        E, st, G = float(m["入る値段"]), float(m["損切り"]), float(m["利確"])
        lo = min(b["l"][a:n].min(), st, E, ln.min() - w); hi = max(b["h"][a:n].max(), st, E, ln.max() + w); pad = .2 * (hi - lo); lo, hi = lo - pad, hi + pad
        ax.axhline(E, color="black", lw=.8, ls="--"); ax.axhline(st, color="#6a1b9a", lw=1, ls=":"); ax.text(n - a + .6, E, f"入る {E:.3f}", fontsize=8, va="center"); ax.text(n - a + .6, st, f"損切り {st:.3f}", fontsize=8, va="center", color="#6a1b9a")
        ax.text(n - a + .6, float(np.clip(G, lo + .04 * (hi - lo), hi - .04 * (hi - lo))), f"利確 {G:.3f}" + ("" if lo < G < hi else "(絵の外)"), fontsize=8, color="#2471a3", va="center")
        if lo < G < hi: ax.axhline(G, color="#2471a3", lw=.8, ls="--")

        def note(j, word, col, level, below):
            if not a <= j < n: return
            y = b["l"][j] if below else b["h"][j]; ty = lo + level * (hi - lo) if below else hi - level * (hi - lo)
            ax.annotate(word, (j - a, y), (max(j - a - (n - a) * .12, 0), ty), fontsize=8, color=col, arrowprops=dict(arrowstyle="->", color=col, lw=.8))

        note(brk, f"抜けた足 {jst(b['end'][brk])}", "black", .03, sg < 0); note(dec, f"確かめた足 {jst(b['end'][dec])}", "#00695c", .13, sg < 0)
        start = x.K24_start_t
        if start:
            ax.axvspan(ix(start) - a - .5, n - a - .5, color="#43a047", alpha=.10); ax.text(n - a + .6, lo + .12 * (hi - lo), f"緑の帯=戻りの\nひとかたまり\n{jst(start)[6:]} から", fontsize=8, color="#1b5e20", va="bottom")
        if kind == "K24":
            if x.K24_bar_t_prev: note(ix(x.K24_bar_t_prev), f"前に○とした足 {jst(x.K24_bar_t_prev)}", "#c62828", .10, sg > 0)
            if x.K24_bar_t: note(ix(x.K24_bar_t), f"今の反転の足 {jst(x.K24_bar_t)}\n{x.K24_bar_name}", "#6a1b9a", .22, sg > 0)
        else:
            g = self.K40.loc[i]; tf = F.JT[g["足の分足"]] if g[F.K40_COL] == OK else "M5"
            if x.K41_source == "K40の足": js = [int(np.searchsorted(self.E.d.end[tf], np.datetime64(g["足の時刻"], "ns")))]
            elif x.K41_source == "今の足": js = [int((self.E.d.end["M5"] <= np.datetime64(T_s, "ns")).sum()) - 1]
            else: js = list(range(int(np.searchsorted(self.E.d.end["M5"], np.datetime64(start, "ns"))), int((self.E.d.end["M5"] <= np.datetime64(T_s, "ns")).sum())))
            hit = []
            for q in js:
                names, ratio = self.B.shapes(tf, q, sg); j = ix(self.E.d.end[tf][q])
                if not a <= j < n: continue
                ax.plot([j - a], [b["l"][j] - .03 * (hi - lo) if sg > 0 else b["h"][j] + .03 * (hi - lo)], marker="*" if names else "x", ms=11 if names else 6, color="#6a1b9a" if names else "gray")
                if names: hit.append((self.E.d.end[tf][q], names, ratio))
            listing = " ／ ".join(f"{jst(t)[6:]} {'・'.join(nm)}(ひげ/実体 {rt})" for t, nm, rt in hit[-4:]) or "型に当たる足は無い"
            ax.text(.005, .015, f"★=型に当たる足 ×=数えたが当たらない足。調べた {len(js)} 本({x.K41_source}{'、15分足' if tf == 'M15' else ''})中 {len(hit)} 本: {listing}", transform=ax.transAxes, fontsize=8, color="#4a148c")
        ax.set_xlim(-1, n - a + 14); ax.set_ylim(lo, hi)
        step = max(1, (n - a) // 9); ax.set_xticks(range(0, n - a, step)); ax.set_xticklabels([jst(b["end"][a + p]) for p in range(0, n - a, step)], fontsize=8)
        why = x.get("K24_理由", "")
        ax.set_title(f"{head}  {i} {m['向き']} 入る {jst(T_s)}(日本時間)  {PG.headline(sg, E, st, G)}\nK24: {why}" + (f"\nK41: 前の表 {x.K41_prev or '空'} / 足の型を見ない版 {x['K41_全部○の版']} → 今(型を見る) {x.K41_main}" if kind == "K41" else ""), fontsize=9.5, loc="left")

    def save(self, name, items, kind, title):
        fig, axs = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
        for ax, (i, head) in zip(axs, items): self.panel(ax, i, head, kind)
        fig.suptitle("実験・観測専用(入ってよいではない)  " + title + "。オレンジ=線と帯。右端が入る時(後の足は描いていない)", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .975)); buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
        data = buf.getvalue(); q = 256
        while len(data) > 300000:
            t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
        out = ROOT / "docs/research/v7_scenes/step_fd"; out.mkdir(parents=True, exist_ok=True); p = out / f"{name}.png"; v = 1
        while p.exists(): v += 1; p = out / f"{name}_v{v}.png"
        p.write_bytes(data); print(p.name, [i for i, _ in items], len(data))

    def run(self):
        X = self.X; g = self.D["組_合わせ"].reindex(X.index); shape = self.M["形"].reindex(X.index)
        ban = _load("fdp_tro", "step_cx2_trirows_out.py").ban(); e = X[(shape == "e2") & (g == "主") & ~X.index.isin(ban)]; rs = np.random.RandomState(303)
        pick = lambda z: z.index[rs.randint(len(z))]
        ok = pick(e[(e.K24_main == OK) & (e.K24_change == "変わらない")]); ng = pick(e[(e.K24_main == NG) & (e.K24_prev == OK)])
        self.save("FD_K24_01", [(ok, "① ○(前と同じ)"), (ng, "② 決まりを戻して ○→×"), ("X3231", "③ 決まりを戻して ○→まだ")], "K24", "K24 帯で待ち、反転の足を見る")
        two = e[(e.K41_main == OK) & (e.K41_source == "K24の戻りの足") & e.K41_name.str.contains("包み足")]
        drop = e[(e.K41_main == NG) & (e["K41_全部○の版"] == OK) & (e.K41_source == "K24の戻りの足")]
        self.save("FD_K41_01", [("X1292", "① K41 ○(型: ピンバー)"), (pick(two), "② K41 ○(型: 包み足)"), (pick(drop), "③ 型を見ない版は○ → 今は×")], "K41", "K41 反転の足の型")


if __name__ == "__main__":
    Pics().run()
