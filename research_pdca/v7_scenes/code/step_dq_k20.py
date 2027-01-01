"""実験。観測専用 / READY通知不可 / 売買未使用。手順DQ: K20「足した条件で線が消える」の中身。勝ち負け・到達は読まない。入る時刻より後の足は使わない。元の列は変えない。
消えた線は step_bi3_table.k20 と同じ作り(3 つの窓の owner_lines。手前の足 = 抜けの 5 分前)。A = 触れの間 4 本(触れ<2 だが幅の中の山谷>=2)、B = 両端の間を終値で割った。
そば = 入る時の線の値段が入る値段から 5分足ATR14×2 以内。まだ割れていない = 2 つ目の端の後から入る時までの(その足の)終値が割っていない、かつ最後の 5分足の終値も割っていない。
python -B step_dq_k20.py table / pics"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("dq_n", HERE / "code/step_cz_bn.py"); K, np, pd, S, rd, TAB, GZ = N.K, N.np, N.pd, N.S, N.rd, N.TAB, N.GZ
Q3 = _load("dq_bi3", HERE / "code/step_bi3_table.py"); I, read, F_ = Q3.I, Q3.read, Q3.F
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_dq"
OK, NG = K.OK, K.NG


class C:
    def __init__(self):
        self.d = F_.load(Q3.CACHE); self.J = S.Judge(); self.b = self.J.b5
        self.cy = rd("step_cy_trades.csv.gz"); self.main = self.cy[self.cy.数える組 == "主"].set_index("id", drop=False)
        self.bi = rd("step_bi_table.csv.gz").set_index("id"); self.bn = rd("step_bn_items.csv.gz").set_index("id"); self.tri = rd("step_bl_tri.csv.gz").set_index("id", drop=False)

    def scene(self, i):
        """-> (tf, up, 抜けの時刻)"""
        x = self.main.loc[i]; up = x.向き == "買い"
        if x.形 == "c": return self.bn.at[i, "tf"], up, np.datetime64(self.tri.at[i, "c_break_t"], "ns")
        r = self.bi.loc[i]; assert (r.side == "買い") == up, i
        return r.tf, up, np.datetime64(self.J.R[i]["ev"]["time_utc"], "ns")          # 場面の線が抜けた時刻(step_bi3 の rep.time_utc)

    def lines(self, i):
        d = self.d; tf, up, brk = self.scene(i); x = self.main.loc[i]; Te = np.datetime64(x.入る時刻_utc[:16], "ns")
        ref = d.n_at(tf, brk - np.timedelta64(5, "m")); got = {}
        for W in I.v6h.WINDOWS:
            for k, q in Q3.owner(d, tf, up, ref, W).items(): got.setdefault(k, q)
        o, h, l, c = d.arr[tf]; sign = 1 if up else -1; y = sign * (h if up else l); yc = sign * c
        n5 = K.V.n_at(self.b, Te); atr = float(self.J.atr[n5 - 1]); n = d.n_at(tf, Te); E = float(x.入る値段); last = sign * float(self.b["c"][n5 - 1]); out = []
        for (a, b_), q in got.items():
            A = q["touches"] < 2 and q["within"] >= 2; B = q["cross"] and (q["touches"] >= 2 or A)
            if not (A or (q["touches"] >= 2 and q["cross"])): continue
            val = lambda k, a=a, s=q["slope"]: y[a] + s * (np.asarray(k) - a)
            kk = np.arange(a, b_ + 1); over = yc[kk] - val(kk); hit = kk[over > .001]
            now = float(val(n)); after = np.arange(b_ + 1, n)
            alive = not (yc[after] > val(after) + .001).any() and not last > now + .001
            out.append(dict(id=i, tf=tf, a=int(a), b=int(b_), kind="両方" if A and B else "A" if A else "B", touches=q["touches"], within=q["within"], slope=q["slope"],
                            line_now=round(sign * now, 3), dist_atr=round(abs(sign * now - E) / atr, 2), near=abs(sign * now - E) <= 2 * atr, alive=bool(alive),
                            cross_n=int(len(hit)), cross_depth_atr=round(float(over.max()) / atr, 2) if len(hit) else 0.0,
                            a_t=str(d.end[tf][a])[:16], b_t=str(d.end[tf][b_])[:16]))
        return out, dict(tf=tf, up=up, ref=ref, n=n, Te=Te, atr=atr, y=y, yc=yc, sign=sign, x=x)


def table():
    X = C(); rows = []; L = []
    old = rd("step_bi3_table.csv.gz").set_index("id"); bad = []
    for i in X.main.id:
        q, _ = X.lines(i); L += q; k = {m: [z for z in q if z["kind"] == m] for m in ("A", "B", "両方")}
        lost = len(q); x = X.main.loc[i]
        if (x.K20 == NG) != (lost > 0) or (x.形 != "c" and int(float(old.at[i, "k20_lost_true"])) != lost): bad.append(i)
        cr = k["B"] + k["両方"]; r = dict(id=i, 形=x.形, K20=x.K20, k20_lost_spacing=len(k["A"]), k20_lost_cross=len(k["B"]), k20_lost_both=len(k["両方"]),
                                         k20_cross_depth_atr=max((z["cross_depth_atr"] for z in cr), default=""), k20_cross_closes=max((z["cross_n"] for z in cr), default=""))
        for m, nm in (("A", "a"), ("B", "b"), ("両方", "ab")): r[f"k20_near_alive_{nm}"] = sum(z["near"] and z["alive"] for z in k[m])
        rows.append(r)
    T = pd.DataFrame(rows); Z = pd.DataFrame(L)
    T.to_csv(TAB / "step_dq_k20.csv.gz", index=False, compression=GZ); Z.to_csv(TAB / "step_dq_k20_lines.csv.gz", index=False, compression=GZ)
    print("主", len(T), "K20", T.K20.value_counts().to_dict(), "表と合わない行", len(bad), bad[:5])
    print("消えた線の本数", Z.kind.value_counts().to_dict(), "行(1本以上) A", int((T.k20_lost_spacing > 0).sum()), "B", int((T.k20_lost_cross > 0).sum()), "両方", int((T.k20_lost_both > 0).sum()))
    z = Z[Z.kind != "A"]; print("B(両方も)割った深さ ATR 10/25/50/75/90", [round(float(v), 2) for v in z.cross_depth_atr.quantile([.1, .25, .5, .75, .9])], "割った終値の本数", [float(v) for v in z.cross_n.quantile([.1, .25, .5, .75, .9])])
    for nm, col in (("Aだけ", "k20_near_alive_a"), ("Bだけ", "k20_near_alive_b"), ("両方", "k20_near_alive_ab")):
        print("そばで割れていない消えた線がある行", nm, int((T[col] > 0).sum()), "本", int(T[col].sum()))
    print("どれか", int(((T.k20_near_alive_a + T.k20_near_alive_b + T.k20_near_alive_ab) > 0).sum()))
    inc = Z[Z.kind.isin(["A", "両方"]) & Z.near]; up = X.main.向き
    u = lambda z: len(set(zip(z.tf, z.a, z.b, up.reindex(z.id).values)))
    print("A を外すと増える、そばの線(行×線)", len(inc), "別々の線", u(inc), "うち両端の間を割っていない", int((inc.kind == "A").sum()), "さらに割れていない", int(((inc.kind == "A") & inc.alive).sum()), "別々", u(inc[(inc.kind == "A") & inc.alive]))


def pics():
    X = C(); T = rd("step_dq_k20.csv.gz").set_index("id", drop=False)
    P = _load("dq_p", HERE / "code/step_cz_pics.py"); plt = P.plt; PG = N.PG; d = X.d; b = X.b
    D = _load("dq_db", HERE / "code/step_db_tri.py")
    got = []
    for col, kind, num in (("k20_near_alive_a", "A", 2), ("k20_near_alive_b", "B", 3)):
        pool = sorted(T.id[(T[col].astype(int) > 0) & ~T.id.isin(N.banned() | {i for i, _ in got})])
        got += [(str(i), kind) for i in np.random.RandomState(20270108 + num).choice(pool, num, replace=False)]
        print(kind, "引く元", len(pool))
    OUT.mkdir(parents=True, exist_ok=True)
    for i, kind in got:
        q, m = X.lines(i); tf, sign, n, y, yc, x = (m[k] for k in ("tf", "sign", "n", "y", "yc", "x"))
        cand = sorted((z for z in q if z["kind"] == kind and z["near"] and z["alive"]), key=lambda z: z["dist_atr"]); z = cand[0]; a, b_ = z["a"], z["b"]
        o, h, l, c = d.arr[tf]; lo0 = max(0, min(a - 10, n - 60))
        fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, o, h, l, c, lo0, n, 600); ks = np.arange(lo0, n + 1)
        val = lambda k: sign * (y[a] + z["slope"] * (np.asarray(k) - a))
        kk = ks[ks >= a]; ax.plot(kk - lo0, val(kk), ":", color="#ef6c00", lw=3, label=f"消えた線(そばで割れていない中で一番近い 1 本)。今 {z['line_now']:.3f}")
        px = h if m["up"] else l; dy = (h[lo0:n].max() - l[lo0:n].min()) * .03 * sign
        ax.plot([a - lo0, b_ - lo0], [px[a] + dy, px[b_] + dy], "o", mfc="none", mec="#000", ms=15, mew=1.8, ls="none", label="両端")
        piv = sorted(read.pivots(d, tf)[0 if m["up"] else 1]); tol = .25 * float(d.X["atr"][tf][m["ref"] - 1])
        tch = [k for k in piv if a < k < b_ and abs(sign * px[k] - (y[a] + z["slope"] * (k - a))) <= tol]
        if tch: ax.plot([k - lo0 for k in tch], [px[k] + dy for k in tch], "o", mfc="none", mec="#d81b60", ms=10, mew=1.5, ls="none", label=f"幅の中の山谷(触れ){len(tch)} 個。4 本あけると {z['touches']}")
        hit = [k for k in range(a, b_ + 1) if yc[k] > y[a] + z["slope"] * (k - a) + .001]
        if hit: ax.plot([k - lo0 for k in hit], [c[k] for k in hit], "x", color="#000", ms=8, mew=1.8, ls="none", label=f"両端の間で終値が割った所 {len(hit)} 本(深さ ATR の {z['cross_depth_atr']} 本)")
        # 今の場面の線(実線)
        if x.形 == "c":
            yv = X.tri.loc[i]; ln = D.line(d, yv, "upper" if m["up"] else "lower"); ltf = yv.tf
            sc = [float(D.at(ln, d.n_at(ltf, D.CY.read.prev5(d, int(np.searchsorted(d.end["M5"], d.end[tf][k], "left")))))) for k in range(lo0, n)]
        else:
            f = X.J.line(X.J.R[i]["ev"]); sc = [f(min(max(1, int(np.searchsorted(b["end"], d.end[tf][k], "left"))), len(b["end"]) - 1)) for k in range(lo0, n)]
        E, st, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
        lo = min(l[lo0:n].min(), E, st); hi = max(h[lo0:n].max(), E, st); pad = (hi - lo) * .12; ax.set_ylim(lo - pad, hi + pad)
        ax.plot(np.arange(len(sc)), sc, "-", color="#1565c0", lw=1.4, label="今の場面の線")
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", "--", "損切り"), (tp, "#2e7d32", "--", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=.9, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - lo0], [E], "<", color="#000", ms=10, label="入る所")
        ax.set_xlim(-1, n - lo0 + 2); tk = list(range(0, n - lo0, max(1, (n - lo0) // 7)))
        ax.set_xticks(tk); ax.set_xticklabels([str(d.end[tf][lo0 + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.07), ncol=3, fontsize=9)
        ax.set_title(f"{I.TFJ[tf]}足(入る時までに閉じた足。時刻は足の終わり、UTC)", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  K20 で消えた線({'A 触れの間4本' if kind == 'A' else 'B 両端の間を終値で割った'})  {i} {x.向き}  入る時刻 {x.入る時刻_utc[:16].replace('T', ' ')}\n{PG.headline(sign, E, st, tp)}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .94)); p = OUT / f"DQ_K20_{i}.png"; k = 2
        while p.exists(): p = OUT / f"DQ_K20_{i}_v{k}.png"; k += 1
        N.save(plt, fig, p)


if __name__ == "__main__":
    dict(table=table, pics=pics)[sys.argv[1]]()
