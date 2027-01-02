"""実験・観測専用。DN5 A: K27(ためる)の線の場面に、安値切り上げ/高値切り下げ(k27_step)を足した K27_line2 を作る。元の表は変えない。勝ち負けは読まない。
資料: docs/doctrine_v7.md 134 行「①ビルドアップ: ブレイク直前に安値切り上げ/高値切り下げ + エネルギー蓄積」。20 本は指示の数字。
python3 -B step_dn5_k27.py table | check | cut | pics"""
import sys, gzip, importlib.util
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def rd(f): return pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
def put(df, f, head): (T / f).write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。" + head + "\n" + df.to_csv(index=False)).encode(), mtime=0))
OX = lambda b: "○" if b else "×"
NONE = "山谷が2つ無い"

def t(d, tf, q): return str(d.end[tf][q])[:16]

def step(d, read, tf, brk, sg):
    ref = d.n_at(tf, np.datetime64(brk, "ns") - np.timedelta64(5, "m"))           # 抜けた足より前に閉じた本数
    P = read.pivots(d, tf)[1 if sg > 0 else 0]                                      # 買い=谷、売り=山
    got = sorted(q for q in P if ref - 20 <= q <= ref - 1 - read.WING[tf])[-2:]     # 確かめの足も抜けた足より前
    px = d.arr[tf][2 if sg > 0 else 1]
    if len(got) < 2: return ref, got, NONE
    return ref, got, OX(sg * (px[got[1]] - px[got[0]]) > 1e-9)

def rows():
    m = rd("step_dw6_main.csv.gz"); m = m[m.形 == "e2"]; bi = rd("step_bi_table.csv.gz").set_index("id"); it = rd("step_ck_items.csv.gz").set_index("id")
    return m, bi, it

def table():
    U = L("u", "step_du_build.py"); d = U.load_all()[2]; read = L("b2", "step_bi2_table.py").read; m, bi, it = rows(); out = []
    for r in m.to_dict("records"):
        i = r["id"]; b = bi.loc[i]; tf, brk = b.k27_line_tf, b.k27_brk; sg = 1 if r["向き"] == "買い" else -1
        assert brk <= r["入る時刻_utc"][:16], (i, brk)
        ref, got, st = step(d, read, tf, brk, sg); px = d.arr[tf][2 if sg > 0 else 1]
        now = it.K27.get(i, "") or OX((b.k27_squeeze_10, b.k27_stops_other, b.k27_dir_brk) == ("○", "○", "○"))
        o = dict(id=i, 組=r["組_合わせ"], 向き=r["向き"], 足=tf, 抜けた足=brk, K27_今=now, 値幅の比=b.k27_squeeze_ratio_10, 値幅が縮んだ=b.k27_squeeze_10,
                 線の向こうに注文=b.k27_stops_other, 上の足と同じ向き=b.k27_dir_brk, k27_step=st)
        for k, q in zip(("山谷1", "山谷2"), got if len(got) == 2 else []): o[k + "_時刻"], o[k + "_値"] = t(d, tf, q), round(float(px[q]), 3)
        if len(got) == 2: o["切り上げ幅_pips"] = round(float(100 * sg * (px[got[1]] - px[got[0]])), 1); o["2つの間の本数"] = got[1] - got[0]
        o["K27_line2"] = OX(st == "○" and (b.k27_squeeze_10, b.k27_stops_other, b.k27_dir_brk) == ("○", "○", "○"))
        out.append(o)
    X = pd.DataFrame(out).fillna(""); put(X, "step_dn5_k27.csv.gz", "線の行。K27_line2=k27_step○かつ値幅の比<1かつ残り2つ○。")
    for g in ("主", "重ね"):
        Y = X[X.組 == g]
        print(g, len(Y), "K27今○", int((Y.K27_今 == "○").sum()), "line2○", int((Y.K27_line2 == "○").sum()), "今○→×", int(((Y.K27_今 == "○") & (Y.K27_line2 == "×")).sum()),
              "step", Y.k27_step.value_counts().to_dict(), "値幅○かつstep○", int(((Y.値幅が縮んだ == "○") & (Y.k27_step == "○")).sum()), "値幅○", int((Y.値幅が縮んだ == "○").sum()),
              "step○で差1pip以下", int(((Y.k27_step == "○") & (pd.to_numeric(Y.切り上げ幅_pips, errors="coerce") <= 1.0)).sum()), "step○で2つが2本以内", int(((Y.k27_step == "○") & (pd.to_numeric(Y["2つの間の本数"], errors="coerce") <= 2)).sum()))

def check():
    """別の書き方: 生の高値・安値から左右2本を 1 本ずつ見る。値幅の比も作り直す。"""
    d = L("u", "step_du_build.py").load_all()[2]; X = rd("step_dn5_k27.csv.gz")
    S = X.iloc[np.sort(np.random.RandomState(20270121).choice(len(X), 200, replace=False))]; bad = 0
    for r in S.itertuples():
        sg = 1 if r.向き == "買い" else -1; end = d.end[r.足]; _, h, l, _ = d.arr[r.足]
        cut = np.datetime64(r.抜けた足, "ns") - np.timedelta64(5, "m"); ref = 0
        ref = int((end <= cut).sum())
        v = [float(x) * -1 for x in l] if sg < 0 and False else None
        found = []
        for j in range(ref - 20, ref - 2):
            if sg > 0 and all(l[j] <= l[k] for k in range(j - 2, j + 3)): found.append((j, float(l[j])))
            if sg < 0 and all(h[j] >= h[k] for k in range(j - 2, j + 3)): found.append((j, float(h[j])))
        if len(found) < 2: st = NONE
        else: st = "○" if (found[-1][1] > found[-2][1] if sg > 0 else found[-1][1] < found[-2][1]) else "×"
        a = max(h[ref - 10:ref]) - min(l[ref - 10:ref]); b = max(h[ref - 20:ref - 10]) - min(l[ref - 20:ref - 10])
        l2 = OX(st == "○" and a < b and r.線の向こうに注文 == "○" and r.上の足と同じ向き == "○")
        same = st == r.k27_step and l2 == r.K27_line2 and abs(a / b - float(r.値幅の比)) < .0011
        if len(found) >= 2: same = same and abs(found[-1][1] - float(r.山谷2_値)) < .0006 and abs(found[-2][1] - float(r.山谷1_値)) < .0006
        bad += not same
        if not same and bad < 5: print("違う", r.id, st, r.k27_step, a / b, r.値幅の比)
    print("別の書き方 200 行 違い", bad)

def cut():
    B2 = L("b2", "step_bi2_table.py"); m1, c = B2.S.load(B2.CACHE); read = B2.read; d = read.prep(c); X = rd("step_dn5_k27.csv.gz")
    S = X.iloc[np.sort(np.random.RandomState(20270122).choice(len(X), 30, replace=False))]; bad = 0
    part, n_ = int(sys.argv[2]), int(sys.argv[3])
    for r in S.iloc[part::n_].itertuples():
        sg = 1 if r.向き == "買い" else -1; ref = d.n_at(r.足, np.datetime64(r.抜けた足, "ns") - np.timedelta64(5, "m")); Tc = pd.Timestamp(d.end[r.足][ref - 1])
        d2 = read.prep(read.v5.C(m1[m1.t < Tc].reset_index(drop=True), Tc))             # 抜けた足より前の足だけ
        a, b = step(d, read, r.足, r.抜けた足, sg), step(d2, read, r.足, r.抜けた足, sg)
        same = a[2] == b[2] == r.k27_step and [t(d, r.足, q) for q in a[1]] == [t(d2, r.足, q) for q in b[1]]
        _, h, l, _ = d2.arr[r.足]; ratio = (h[ref - 10:ref].max() - l[ref - 10:ref].min()) / (h[ref - 20:ref - 10].max() - l[ref - 20:ref - 10].min())
        same = same and abs(ratio - float(r.値幅の比)) < .0011; bad += not same
        if not same: print("違う", r.id, a, b)
    print("抜けた足から後を消す試し 分け", part, len(S.iloc[part::n_]), "行 違い", bad)

def pics():
    sys.path.insert(0, str(ROOT / "scripts")); import picture_gate as PG
    N = L("dn5n", "step_cz_bn.py"); P = L("dn5p", "step_cz_pics.py"); plt = P.plt
    d = L("u", "step_du_build.py").load_all()[2]; X = rd("step_dn5_k27.csv.gz"); M = rd("step_dw6_main.csv.gz").set_index("id")
    X = X[(X.組 == "主") & ~X.id.isin(N.banned())]; R = np.random.RandomState(20270123)
    out = ROOT / "docs/research/v7_scenes/step_dn5"; out.mkdir(parents=True, exist_ok=True)
    sets = (("DN5_K27_01", "今 ○ → K27_line2 ×", X[(X.K27_今 == "○") & (X.K27_line2 == "×")]),
            ("DN5_K27_02", "今の K27 は × だが、切り上げ/切り下げの印 k27_step は ○", X[(X.K27_今 == "×") & (X.k27_step == "○")]))
    for stem, what, Y in sets:
        ids = [str(i) for i in R.choice(Y.id.values, 3, replace=False)]; print(stem, "引く元", len(Y), ids)
        fig, axs = plt.subplots(3, 1, figsize=(13, 13.5))
        for ax, i in zip(axs, ids):
            r = Y.set_index("id").loc[i]; y = M.loc[i]; tf = r.足; sg = 1 if y.向き == "買い" else -1; Te = np.datetime64(y.入る時刻_utc[:16], "ns")
            E, sp, tp = float(y.入る値段), float(y.損切り), float(y.利確); brk = np.datetime64(r.抜けた足, "ns")
            o_, h, l, cl = d.arr[tf]; end = d.end[tf]; ref = d.n_at(tf, brk - np.timedelta64(5, "m")); lo = ref - 24
            bars = [(o_[q], h[q], l[q], cl[q], end[q]) for q in range(lo, ref)]
            if end[ref] <= Te: bars.append((o_[ref], h[ref], l[ref], cl[ref], end[ref]))
            else:                                                                        # 抜けた足がまだ閉じていない: 抜けた5分足までで作る
                a5, b5 = d.n_at("M5", end[ref - 1]), d.n_at("M5", brk); O, Hh, Ll, C = (v[a5:b5] for v in d.arr["M5"]); bars.append((O[0], Hh.max(), Ll.min(), C[-1], brk))
            assert bars[-1][4] <= Te, (i, str(bars[-1][4]), str(Te))
            for k, (o, hh, ll, c, _) in enumerate(bars):
                col = "#d84a3a" if c >= o else "#2b6fb3"; ax.vlines(k, ll, hh, color=col, lw=1); ax.add_patch(plt.Rectangle((k - .32, min(o, c)), .64, max(abs(c - o), .002), color=col))
            txt = []
            for a, b, col, nm in ((ref - 20, ref - 10, "#999999", "その前の10本"), (ref - 10, ref, "#ffb300", "抜ける前の10本")):
                ax.add_patch(plt.Rectangle((a - lo - .5, l[a:b].min()), b - a, h[a:b].max() - l[a:b].min(), fc=col, alpha=.15, ec=col, lw=1.2))
                txt.append(f"{nm} 値幅 {100 * (h[a:b].max() - l[a:b].min()):.1f}pips")
            word = "谷" if sg > 0 else "山"; qs = []
            for k in ("山谷1", "山谷2"):
                if r[k + "_時刻"]:
                    q = int(np.searchsorted(end, np.datetime64(r[k + "_時刻"], "ns"))); qs.append(q); v = float(r[k + "_値"])
                    ax.plot([q - lo], [v], "^" if sg > 0 else "v", color="#000", ms=11)
                    ax.annotate(f"{word}{k[-1]} {v:.3f}\n{str(end[q])[11:16]}", (q - lo, v), xytext=(0, -sg * 28), textcoords="offset points", ha="center", va="center", fontsize=9)
            if len(qs) == 2: ax.plot([q - lo for q in qs], [float(r.山谷1_値), float(r.山谷2_値)], "k--", lw=1)
            ax.annotate("抜けた足", (len(bars) - 1, bars[-1][1]), xytext=(0, 20), textcoords="offset points", ha="center", arrowprops=dict(arrowstyle="->"))
            ylo, yhi = min(b[2] for b in bars), max(b[1] for b in bars); w = yhi - ylo; ax.set_ylim(ylo - w * .35, yhi + w * .35)
            tk = list(range(0, len(bars), 5)); ax.set_xticks(tk); ax.set_xticklabels([str(bars[k][4])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.set_xlim(-1, len(bars) + 24); ax.grid(alpha=.15)
            step_txt = r.k27_step if r.k27_step == NONE else f"{r.k27_step}({word}2 − {word}1 を{'上げ' if sg > 0 else '下げ'}の向きに {r.切り上げ幅_pips}pips)"
            ax.text(.995, .97, "\n".join(txt) + f"\n値幅の比 {r.値幅の比} → {r.値幅が縮んだ}\n{'安値切り上げ' if sg > 0 else '高値切り下げ'} k27_step = {step_txt}\n線の向こうに注文 {r.線の向こうに注文}・上の足と同じ向き {r.上の足と同じ向き}\n今の K27 {r.K27_今} → K27_line2 {r.K27_line2}",
                    transform=ax.transAxes, va="top", ha="right", fontsize=9, bbox=dict(fc="#fff", alpha=.9))
            ax.set_title(f"{i} {y.向き} 入る時刻 {str(Te)[:16].replace('T', ' ')} {dict(M5='5分', M15='15分')[tf]}足 抜けた足 {r.抜けた足.replace('T', ' ')}(UTC)\n{PG.headline(sg, E, sp, tp)}", fontsize=10)
            assert str(Te)[:10] >= str(bars[-1][4])[:10] and all(str(end[q])[:16] < r.抜けた足 for q in qs)
            print(f"  {i} 題の入る時刻 {str(Te)[:16]} / 描いた最後の足 {str(bars[-1][4])[:16]} / {word} " + "・".join(str(end[q])[:16] for q in qs))
        fig.suptitle(f"実験・観測専用・入ってよいではない  K27 ためる: {what}\n資料「ブレイク直前に安値切り上げ/高値切り下げ + エネルギー蓄積」", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .96)); p = out / f"{stem}.png"; k = 2
        while p.exists(): p = out / f"{stem}_v{k}.png"; k += 1
        N.save(plt, fig, p)

if __name__ == "__main__":
    dict(table=table, check=check, cut=cut, pics=pics)[sys.argv[1]]()
