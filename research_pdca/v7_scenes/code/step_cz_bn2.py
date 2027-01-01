"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負け・到達は計算しない。入る時刻より後の足は使わない。
tri : 三角の K24 の主 K24_tri_main を作り直す。抜けた足 = 今の抜けが始まった足:
      見つけた後の足から「届いた足」までで、終値が線の反対側へ帯の幅 w より深く戻った最後の足の次から見て(無ければ見つけた次の足から)、
      最初に終値が線の外へ 5分足ATR(14, ewm)×0.3 以上で閉じた足。その後の足を step_cz_k24t.one で見る。前の主は K24_tri_lastbar に残す。今の形の106行は変えない。
wick: ○ の根拠の足のうち高値−安値が一番大きい 1 本の 線の側のひげ÷ATR と 高値−安値÷ATR(ATR はその足まで)を sign2_wick_atr・sign2_range_atr に入れる。○× は変えない。
pics: BL0010・BL0407(_v2)と、前の主と答えが変わった行から種を決めて 4 枚。
python -B step_cz_bn2.py tri|wick|pics"""
import hashlib
import importlib.util
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("bn2_n", HERE / "code/step_cz_bn.py"); X, T, K, np, pd, S, rd, TAB, GZ = N.X, N.T, N.K, N.np, N.pd, N.S, N.rd, N.TAB, N.GZ


def put(F, name):
    tmp = TAB / (name + ".tmp"); F.to_csv(tmp, index=False, compression=GZ); os.replace(tmp, TAB / name)     # ほかの人が途中の表を読まないように
    print(name, "sha256", hashlib.sha256((TAB / name).read_bytes()).hexdigest()[:12])


class Tri:
    def __init__(self):
        D = self.D = _load("bn2_db", HERE / "code/step_db_tri.py"); m1, c, d = D.A.load(); self.d = d; assert str(m1.t.max()) < "2024-02-01"
        self.B = rd("step_bl_tri.csv.gz").set_index("id", drop=False); self.cf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
        self.J = S.Judge(); self.b = self.J.b5; self.e5 = d.end["M5"]

    def ix(self, t): return int(np.searchsorted(self.b["end"], np.datetime64(t, "ns"), "left"))

    def at(self, ln, tf, j):
        d = self.d; return float(self.D.at(ln, d.n_at(tf, self.D.CY.read.prev5(d, int(np.searchsorted(self.e5, self.b["end"][j], "left"))))))

    def row(self, r):
        """r = step_cz_k24_tri の確かめ後の行。-> dict(brk, last(届いた足), o(T.one の結果), tn, w, n, found, restart, lines)"""
        i = r.id; y = self.B.loc[i]; b = self.b; sg = 1 if r.向き == "買い" else -1; Tn = np.datetime64(r.入る時刻_utc, "ns"); n = K.V.n_at(b, Tn)
        lines = {tag: self.D.line(self.d, y, tag) for tag in ("upper", "lower")}; ln = lines["upper" if sg > 0 else "lower"]
        tn = lambda j: self.at(ln, y.tf, j); w = float(r.band_pips) / 100
        found = int(np.searchsorted(b["end"], np.datetime64(y.found_t, "ns"), "right")); last = self.ix(self.cf.at[i, "届いた足_終わり"]); assert found <= last < n
        back = next((j for j in range(last - 1, found - 1, -1) if sg * (b["c"][j] - tn(j)) < -w - 1e-9), None)
        start = found if back is None else back + 1
        brk = next((j for j in range(start, last + 1) if sg * (b["c"][j] - tn(j)) >= 0.3 * self.J.atr[j] - 1e-9), None)
        fallback = brk is None; brk = last if fallback else brk
        self.J.R[i] = dict(ev=dict(side=r.向き)); self.J.one = lambda _i, _T: dict(_brk=brk, _n=n, _w=w, _line=tn, _o=dict(K24="まだ"))
        return dict(brk=brk, last=last, o=T.one(self.J, i, r.入る時刻_utc), tn=tn, w=w, n=n, sg=sg, found=found, back=back, fallback=fallback, lines=lines, y=y)


def tri():
    A = Tri(); F = rd("step_cz_k24_tri.csv.gz")
    if "K24_tri_lastbar" not in F: F["K24_tri_lastbar"] = F.K24_tri
    F["K24_tri_main"] = F.K24_tri_lastbar; F["brk_t"] = ""; F["bars_after_brk"] = ""; F["brk_fallback"] = ""
    for k, r in F[F.組 == "確かめ後"].iterrows():
        q = A.row(r); F.at[k, "K24_tri_main"] = q["o"]["K24_sign2"]; F.at[k, "brk_t"] = str(A.b["end"][q["brk"]])[:16]
        F.at[k, "bars_after_brk"] = str(q["n"] - q["brk"] - 1); F.at[k, "brk_fallback"] = "○" if q["fallback"] else "×"
    put(F, "step_cz_k24_tri.csv.gz")
    z = F[F.組 == "確かめ後"]; print("新しい主", z.K24_tri_main.value_counts().to_dict(), "前", z.K24_tri_lastbar.value_counts().to_dict())
    print("変わる", (z.K24_tri_lastbar + "→" + z.K24_tri_main)[z.K24_tri_lastbar != z.K24_tri_main].value_counts().to_dict(), "0.3ATRの足が無く届いた足を使った", int((z.brk_fallback == "○").sum()),
          "後の本数", z.bars_after_brk.astype(int).describe().round(1).to_dict())
    print(z.set_index("id").loc[["BL0010", "BL0072", "BL0267", "BL0394", "BL0407", "BL0415"], ["K24_tri_main", "brk_t", "bars_after_brk"]].to_string())


def measure(A_J, o, sg):
    b = A_J.b5; j = max({j for j, _k in o["_signs"]}, key=lambda j: b["h"][j] - b["l"][j]); a = float(A_J.atr[j])
    wick = min(b["o"][j], b["c"][j]) - b["l"][j] if sg > 0 else b["h"][j] - max(b["o"][j], b["c"][j])
    return round(float(wick) / a, 3), round(float(b["h"][j] - b["l"][j]) / a, 3)


def dist(nm, z):
    for col in ("sign2_wick_atr", "sign2_range_atr"):
        v = pd.to_numeric(z[col], errors="coerce").dropna()
        print(nm, col, "n", len(v), "10/25/50", [round(float(x), 2) for x in v.quantile([.1, .25, .5])], "<0.1", int((v < .1).sum()), "<0.3", int((v < .3).sum()))


def wick():
    # 線の行
    J = S.Judge(); F = rd("step_cz_k24t.csv.gz"); m = rd("step_cm_trades.csv.gz"); m = m[m.形 != "c"]; add = set(rd("step_db_k23_ids.csv").id)
    ids = set(m.id) | add; F["sign2_wick_atr"] = ""; F["sign2_range_atr"] = ""
    for k, r in F[F.id.isin(ids) & (F.K24_sign2 == K.OK)].iterrows():
        o = T.one(J, r.id, r.time_used); assert o["K24_sign2"] == K.OK
        F.loc[k, ["sign2_wick_atr", "sign2_range_atr"]] = [str(v) for v in measure(J, o, 1 if J.R[r.id]["ev"]["side"] == "買い" else -1)]
    put(F, "step_cz_k24t.csv.gz")
    dist("線(表の行+55)", F[F.id.isin(ids)]); dist("線の主", F[F.id.isin(set(m.id[m.数える組 == "主"]))])
    # 三角
    A = Tri(); G = rd("step_cz_k24_tri.csv.gz"); G["sign2_wick_atr"] = ""; G["sign2_range_atr"] = ""
    for k, r in G[(G.組 == "確かめ後") & (G.K24_tri_main == K.OK)].iterrows():
        q = A.row(r); assert q["o"]["K24_sign2"] == K.OK
        G.loc[k, ["sign2_wick_atr", "sign2_range_atr"]] = [str(v) for v in measure(A.J, q["o"], q["sg"])]
    put(G, "step_cz_k24_tri.csv.gz")
    z = G[G.組 == "確かめ後"]; dist("三角89", z); dist("三角の主(今の数える組)", z[z.今の数える組 == "主"])


def pics():
    P = _load("bn2_p", HERE / "code/step_cz_pics.py"); plt = P.plt; A = Tri(); b = A.b; PG = N.PG
    G = rd("step_cz_k24_tri.csv.gz"); G = G[G.組 == "確かめ後"].set_index("id", drop=False)
    pool = sorted(G.id[(G.K24_tri_main != G.K24_tri_lastbar) & ~G.id.isin(N.banned() | {"BL0010", "BL0407"})])
    got = ["BL0010", "BL0407"] + [str(i) for i in np.random.RandomState(20270105).choice(pool, 4, replace=False)]
    print("引いた", got, "引く元", len(pool))
    for i in got:
        r = G.loc[i]; q = A.row(r); cf = A.cf.loc[i]; brk, last, n, sg, w, tn, o, y = (q[k] for k in ("brk", "last", "n", "sg", "w", "tn", "o", "y"))
        assert o["K24_sign2"] == r.K24_tri_main
        a = max(0, min(q["found"] - 12, brk - 36, last - 36))
        E, st, tp = (float(cf[k]) for k in ("確かめ_入る値段", "確かめ_損切り", "確かめ_利確"))
        fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, b["o"], b["h"], b["l"], b["c"], a, n, 520)
        js = range(a, n); xs = [j - a for j in js]
        for tag, col, nm in (("upper", "#6a1b9a", "三角の上の線"), ("lower", "#00695c", "三角の下の線")):
            ax.plot(xs, [A.at(q["lines"][tag], y.tf, j) for j in js], color=col, lw=1.2, label=nm)
        ax.fill_between(xs, [tn(j) - w for j in js], [tn(j) + w for j in js], color="#ffca28", alpha=.25, label=f"抜けた線の帯 ±{r.band_pips} pips")
        ax.axvspan(brk - a - .5, brk - a + .5, color="#1e88e5", alpha=.25, label=f"抜けた足(今の抜けの始まり) {str(b['end'][brk])[5:16].replace('T', ' ')}")
        ax.axvspan(last - a - .5, last - a + .5, color="#f9a825", alpha=.3, label=f"届いた足 {str(b['end'][last])[5:16].replace('T', ' ')}")
        ends = [A.at(q["lines"][tag], y.tf, j) for tag in ("upper", "lower") for j in (a, n - 1)]
        lo = min(b["l"][a:n].min(), st, E, *ends); hi = max(b["h"][a:n].max(), st, E, *ends); pad = (hi - lo) * .1; ax.set_ylim(lo - pad, hi + pad)
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", ":", "損切り"), (tp, "#2e7d32", ":", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=1.1, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - a], [E], "<", color="#000", ms=10, label="入る所(最後の足の次)")
        marks = sorted({j for j, _k in o["_signs"]})
        if marks: ax.plot([j - a for j in marks], [(b["l"][j] - pad * .4) if sg > 0 else (b["h"][j] + pad * .4) for j in marks], "o", mfc="none", mec="#d81b60", mew=1.6, ms=11, label="○=反転の足(" + "・".join(dict.fromkeys(T.KIND[k] for _j, k in o["_signs"])) + ")")
        ax.set_xlim(-1, n - a + 2)
        tk = list(range(0, n - a, max(1, (n - a) // 8))); ax.set_xticks(tk); ax.set_xticklabels([str(b["end"][a + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, .5), fontsize=9)
        ax.set_title(f"5分足(入る直前まで)。三角は {y.tf} の {y['name']}", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  {i} {r.向き}  入る時刻 {r.入る時刻_utc.replace('T', ' ')}(UTC)。右端=入る前に閉じた足\n{PG.headline(sg, E, st, tp)}\n"
                     f"三角の K24: {r.K24_tri_main}(主=今の抜けの始まりから)。前の主(届いた足から): {r.K24_tri_lastbar}。比べる形: {r.K24_tri_close}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .93)); N.save(plt, fig, N.new_path(f"K24TRI_{i}"))


if __name__ == "__main__":
    dict(tri=tri, wick=wick, pics=pics)[sys.argv[1]]()
