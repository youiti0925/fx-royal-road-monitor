"""実験・観測専用。DN5 A の続き: k27_step10 = 値幅の比と同じ 2 つの箱どうしを比べる(買い=抜ける前10本の一番安い所 > その前10本の一番安い所。売り=高い所が下がる。同じ値段は×)。
K27_line3 = k27_step10○ かつ 値幅の比<1 かつ 残り2つ○。元の表は変えない。三角(c_cf 89行)は比べる列だけ。勝ち負けは読まない。
python3 -B code/step_dn5_k27b.py table | check | cut i n | pics"""
import sys, pickle, time, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = L("a", "step_dn5_k27.py"); np, pd, rd, put, OX, ROOT = A.np, A.pd, A.rd, A.put, A.OX, A.ROOT
W = Path("/tmp/claude-0/s/297670254253/scratchpad/dn5"); W.mkdir(exist_ok=True)
OLD6 = ["X3958", "R0516", "X4252", "R1634", "R0338", "X0321"]
HAND = dict(R0516="○", X4252="×", R1634="×", R0338="×", X3958="○", X0321="○")

def step10(d, tf, brk, sg):
    ref = d.n_at(tf, np.datetime64(brk, "ns") - np.timedelta64(5, "m"))          # 抜けた足より前に閉じた本数
    px = d.arr[tf][2 if sg > 0 else 1]; pick = np.argmin if sg > 0 else np.argmax
    i0 = ref - 20 + int(pick(px[ref - 20:ref - 10])); i1 = ref - 10 + int(pick(px[ref - 10:ref]))
    gap = 100 * sg * (float(px[i1]) - float(px[i0]))
    return ref, i0, i1, OX(gap > 1e-7), round(gap, 1)

def row(d, r, tf, brk):
    sg = 1 if r["向き"] == "買い" else -1; ref, i0, i1, v, gap = step10(d, tf, brk, sg); px = d.arr[tf][2 if sg > 0 else 1]
    return dict(k27_step10=v, 差_pips=gap, 前の箱の端=round(float(px[i0]), 3), 前の箱の端の時刻=A.t(d, tf, i0), 直前の箱の端=round(float(px[i1]), 3), 直前の箱の端の時刻=A.t(d, tf, i1))

def table():
    d = L("u", "step_du_build.py").load_all()[2]; X = rd("step_dn5_k27.csv.gz"); out = []
    for r in X.to_dict("records"):
        s = row(d, r, r["足"], r["抜けた足"])
        three = (r["値幅が縮んだ"], r["線の向こうに注文"], r["上の足と同じ向き"]) == ("○", "○", "○")
        out.append(dict(id=r["id"], 形="e2", 組=r["組"], 向き=r["向き"], 足=r["足"], 抜けた足=r["抜けた足"], K27_今=r["K27_今"], K27_line2=r["K27_line2"],
                        K27_line3=OX(s["k27_step10"] == "○" and three), 値幅の比=r["値幅の比"], 値幅が縮んだ=r["値幅が縮んだ"], 線の向こうに注文=r["線の向こうに注文"], 上の足と同じ向き=r["上の足と同じ向き"], k27_step=r["k27_step"], **s))
    M = rd("step_dw6_main.csv.gz"); D = rd("step_dn4_k27.csv.gz").set_index("id"); tri = rd("step_cx2_trirows5.csv.gz").set_index("id")
    for r in M[M.形 == "c_cf"].to_dict("records"):
        i = r["id"]; tf, brk = D.at[i, "足"], D.at[i, "抜けた足"]
        o = dict(id=i, 形="c_cf", 組=r["組_合わせ"], 向き=r["向き"], 足=tf, 抜けた足=brk, K27_今=tri.at[i, "K27"], 三角のためる_今=D.at[i, "ためる_a_今の内訳"])
        if brk:
            assert brk <= r["入る時刻_utc"][:16], (i, brk, r["入る時刻_utc"]); o.update(row(d, r, tf, brk))
        else: o["k27_step10"] = "分からない"
        out.append(o)
    X = pd.DataFrame(out).fillna(""); put(X, "step_dn5_k27b.csv.gz", "K27_line3=k27_step10(10本の箱どうし)○かつ値幅の比<1かつ残り2つ○。三角は比べる列だけ。")
    e = X[X.形 == "e2"]
    for g in ("主", "重ね"):
        Y = e[e.組 == g]; a, b, c = (Y[k] == "○" for k in ("K27_今", "K27_line2", "K27_line3"))
        print(g, len(Y), "今", int(a.sum()), "line2", int(b.sum()), "line3", int(c.sum()), "| step10○", int((Y.k27_step10 == "○").sum()),
              "| 今≠line2", int((a != b).sum()), "今≠line3", int((a != c).sum()), f"(今○→× {int((a & ~c).sum())}, ×→○ {int((~a & c).sum())})", "line2≠line3", int((b != c).sum()), f"(2○3× {int((b & ~c).sum())}, 2×3○ {int((~b & c).sum())})")
        T_ = X[(X.形 == "c_cf") & (X.組 == g)]
        if len(T_): print("  三角", g, len(T_), "今の K27○", int((T_.K27_今 == "○").sum()), "ためる今○", int((T_.三角のためる_今 == "○").sum()), "step10", T_.k27_step10.value_counts().to_dict(),
                          "ためる今×step10", pd.crosstab(T_.三角のためる_今, T_.k27_step10).to_dict())
    got = e.set_index("id").k27_step10
    for i, h in HAND.items(): print("手の答え", i, h, "表", got.get(i), "OK" if got.get(i) == h else "違う")

def check():
    d = L("u", "step_du_build.py").load_all()[2]; X = rd("step_dn5_k27b.csv.gz"); X = X[X.抜けた足 != ""]
    S = X.iloc[np.sort(np.random.RandomState(20270127).choice(len(X), 200, replace=False))]; bad = 0
    for r in S.itertuples():
        cut = np.datetime64(r.抜けた足, "ns") - np.timedelta64(5, "m"); ref = int((d.end[r.足] <= cut).sum())
        _, h, l, _ = d.arr[r.足]; bars = [(float(h[j]), float(l[j])) for j in range(ref - 20, ref)]
        if r.向き == "買い": a, b = min(x[1] for x in bars[:10]), min(x[1] for x in bars[10:]); gap = 100 * (b - a)
        else: a, b = max(x[0] for x in bars[:10]), max(x[0] for x in bars[10:]); gap = 100 * (a - b)
        v = "○" if round(gap, 4) > 0 else "×"
        same = v == r.k27_step10 and abs(gap - float(r.差_pips)) < .051 and abs(a - float(r.前の箱の端)) < .0006 and abs(b - float(r.直前の箱の端)) < .0006
        if r.形 == "e2": same = same and r.K27_line3 == OX(v == "○" and r.値幅が縮んだ == "○" and r.線の向こうに注文 == "○" and r.上の足と同じ向き == "○")
        bad += not same
        if not same and bad < 5: print("違う", r.id, v, r.k27_step10, gap, r.差_pips)
    print("別の書き方", len(S), "行(三角", int((S.形 == "c_cf").sum()), ") 違い", bad)

def cut():
    i_, n_ = int(sys.argv[2]), int(sys.argv[3]); p = W / f"k27b_cut_{i_}.pkl"; D = pickle.loads(p.read_bytes()) if p.exists() else {}
    B2 = L("b2", "step_bi2_table.py"); m1, c = B2.S.load(B2.CACHE); read = B2.read; d = read.prep(c); X = rd("step_dn5_k27b.csv.gz"); X = X[X.抜けた足 != ""]
    S = X.iloc[np.sort(np.random.RandomState(20270128).choice(len(X), 30, replace=False))]
    for r in S.iloc[i_::n_].to_dict("records"):
        if r["id"] in D: continue
        if time.time() - T0 > 45: break
        ref = d.n_at(r["足"], np.datetime64(r["抜けた足"], "ns") - np.timedelta64(5, "m")); Tc = pd.Timestamp(d.end[r["足"]][ref - 1])
        d2 = read.prep(read.v5.C(m1[m1.t < Tc].reset_index(drop=True), Tc))
        a, b = row(d, r, r["足"], r["抜けた足"]), row(d2, r, r["足"], r["抜けた足"])
        D[r["id"]] = a == b and a["k27_step10"] == r["k27_step10"]; p.write_bytes(pickle.dumps(D))
        if not D[r["id"]]: print("違う", r["id"], a, b)
    print("抜けた足から後を消す試し 分け", i_, len(D), "/", len(S.iloc[i_::n_]), "行 違い", sum(not v for v in D.values()))

def pics():
    sys.path.insert(0, str(ROOT / "scripts")); import picture_gate as PG
    N = L("n", "step_cz_bn.py"); P = L("p", "step_cz_pics.py"); plt = P.plt
    d = L("u", "step_du_build.py").load_all()[2]; X = rd("step_dn5_k27b.csv.gz"); M = rd("step_dw6_main.csv.gz").set_index("id")
    X = X[(X.形 == "e2") & (X.組 == "主") & ~X.id.isin(list(N.banned()) + OLD6)]; R = np.random.RandomState(299)
    out = ROOT / "docs/research/v7_scenes/step_dn5"
    for stem, what, Y in (("DN5_K27b_01", "今の K27 ○ → K27_line3 ×", X[(X.K27_今 == "○") & (X.K27_line3 == "×")]), ("DN5_K27b_02", "今の K27 ○ で K27_line3 も ○", X[(X.K27_今 == "○") & (X.K27_line3 == "○")])):
        ids = [str(i) for i in R.choice(sorted(Y.id.values), 3, replace=False)]; print(stem, "引く元", len(Y), ids)
        fig, axs = plt.subplots(3, 2, figsize=(15, 13.5), gridspec_kw=dict(width_ratios=[3.4, 1]))
        for (ax, side), i in zip(axs, ids):
            r = Y.set_index("id").loc[i]; y = M.loc[i]; tf = r.足; sg = 1 if y.向き == "買い" else -1; Te = np.datetime64(y.入る時刻_utc[:16], "ns"); brk = np.datetime64(r.抜けた足, "ns")
            o_, h, l, cl = d.arr[tf]; end = d.end[tf]; ref, i0, i1, v, gap = step10(d, tf, r.抜けた足, sg); lo = ref - 26
            assert v == r.k27_step10
            bars = [(o_[q], h[q], l[q], cl[q], end[q]) for q in range(lo, ref)]
            if end[ref] <= Te: bars.append((o_[ref], h[ref], l[ref], cl[ref], end[ref]))
            else:
                a5, b5 = d.n_at("M5", end[ref - 1]), d.n_at("M5", brk); O, Hh, Ll, C = (q_[a5:b5] for q_ in d.arr["M5"]); bars.append((O[0], Hh.max(), Ll.min(), C[-1], brk))
            assert bars[-1][4] <= Te
            for k, (o, hh, ll, c, _) in enumerate(bars):
                col = "#d84a3a" if c >= o else "#2b6fb3"; ax.vlines(k, ll, hh, color=col, lw=1); ax.add_patch(plt.Rectangle((k - .32, min(o, c)), .64, max(abs(c - o), .002), color=col))
            txt = [f"{i} {y.向き}"]; px = l if sg > 0 else h; edge = "一番安い所" if sg > 0 else "一番高い所"
            for a, b, q, col, nm in ((ref - 20, ref - 10, i0, "#777777", "その前の10本"), (ref - 10, ref, i1, "#ffb300", "抜ける前の10本")):
                top, bot = h[a:b].max(), l[a:b].min(); ax.add_patch(plt.Rectangle((a - lo - .5, bot), b - a, top - bot, fc=col, alpha=.15, ec=col, lw=1.2))
                ax.plot([q - lo], [px[q]], "^" if sg > 0 else "v", color="#000", ms=11, zorder=4); ax.hlines(px[q], a - lo - .5, b - lo - .5, color=col, lw=1.6, ls="--")
                ax.annotate(f"{px[q]:.3f}", (q - lo, px[q]), xytext=(0, -sg * 22), textcoords="offset points", ha="center", va="center", fontsize=10)
                txt.append(f"{nm}\n  {edge} {px[q]:.3f} ({str(end[q])[11:16]})\n  値幅 {100 * (top - bot):.1f}pips")
            ax.annotate("抜けた足", (len(bars) - 1, bars[-1][1] if sg > 0 else bars[-1][2]), xytext=(0, sg * 22), textcoords="offset points", ha="center", va="center", arrowprops=dict(arrowstyle="->"))
            ylo, yhi = min(b[2] for b in bars), max(b[1] for b in bars); w = yhi - ylo; ax.set_ylim(ylo - w * .25, yhi + w * .25); ax.set_xlim(-1, len(bars) + 2)
            tk = list(range(0, len(bars), 5)); ax.set_xticks(tk); ax.set_xticklabels([str(bars[k][4])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
            txt.append(f"\n{'安値切り上げ' if sg > 0 else '高値切り下げ'}(箱どうし)\n  k27_step10 {v} (差 {gap}pips)\n値幅の比 {r.値幅の比} → {r.値幅が縮んだ}\n線の向こうに注文 {r.線の向こうに注文}\n上の足と同じ向き {r.上の足と同じ向き}\n\n今の K27 {r.K27_今}\n(比べ) K27_line2 {r.K27_line2}\nK27_line3 {r.K27_line3}")
            side.axis("off"); side.text(0, 1, "\n".join(txt), va="top", fontsize=10, transform=side.transAxes)
            E, sp, tp = float(y.入る値段), float(y.損切り), float(y.利確)
            ax.set_title(f"{i} {y.向き} 入る時刻 {str(Te)[:16].replace('T', ' ')} {dict(M5='5分', M15='15分')[tf]}足 抜けた足 {r.抜けた足.replace('T', ' ')}(UTC)\n{PG.headline(sg, E, sp, tp)}", fontsize=10)
            assert str(bars[-1][4])[:10] <= str(Te)[:10] and str(end[i1])[:16] < r.抜けた足 and str(end[i0])[:16] < r.抜けた足
            print(f"  {i} 題の入る時刻 {str(Te)[:16]} / 描いた最後の足 {str(bars[-1][4])[:16]} / 箱の端 {str(end[i0])[:16]}・{str(end[i1])[:16]}")
        fig.suptitle(f"実験・観測専用・入ってよいではない  K27 ためる: {what}\n資料「ブレイク直前に安値切り上げ/高値切り下げ + エネルギー蓄積」(2つの10本の箱どうしで比べる)", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .96)); p = out / f"{stem}.png"; k = 2
        while p.exists(): p = out / f"{stem}_v{k}.png"; k += 1
        N.save(plt, fig, p)

if __name__ == "__main__":
    dict(table=table, check=check, cut=cut, pics=pics)[sys.argv[1]]()
