"""実験。観測専用 / READY通知不可 / 売買未使用。手順DQ2の(1)(2): K20_need = 抜けでもない理由(浅い終値・触れの間4本)だけで消えた線が、入る値段のそばでまだ抜けていないか。
勝ち負け・到達は読まない。入る時刻より後の足は使わない。元の列は K20_anyloss として残す。線の作りは step_dq_k20(owner_lines)と同じ。
そば = 入る時の線の値段が入る値段から 5分足ATR×2 以内。深さ・まだ抜けていない は 0.3 本分で測る: 主 = 線の足の ATR(その足ごと)、別 = 入る時の 5分足 ATR。
両端の後だけ浅く割れた線も K28 ではまだ抜けていないので ×(理由「端の後」)。それを入れない前の答えは K20_need_v1。
python -B step_dq2_k20.py table 控えの場所 / pics"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dq2_q", HERE / "code/step_dq_k20.py"); Q = importlib.util.module_from_spec(sp); sp.loader.exec_module(Q)
N, K, np, pd, rd, TAB, GZ, Q3, I, read, OK, NG, OUT = (Q.N, Q.K, Q.np, Q.pd, Q.rd, Q.TAB, Q.GZ, Q.Q3, Q.I, Q.read, Q.OK, Q.NG, Q.OUT)
TH = .3


class Light:
    """step_cz_k24s.Judge の作成は 1 分を超えるので、要る物だけ軽く作る: 5分足(読み込みの控え)、ATR、行の抜けの時刻(step_cc_k24.inputs と同じ結び方)。"""
    def __init__(self, d):
        o, h, l, c = d.arr["M5"]; self.b5 = dict(o=o, h=h, l=l, c=c, end=d.end["M5"])
        self.atr = Q.S.CD.atr(pd.DataFrame(dict(o=o, h=h, l=l, c=c, t=d.end["M5"])))
        self.R = {}
        for p in ("halfyear", "2y_extra"):
            s = pd.read_csv(TAB / f"scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False); s = s[s.after_outcome == "戻って返した"]
            a = rd(f"items45_{p}.csv.gz")[["id", "time_utc", "side", "rep_line_id"]]
            q = a.merge(s[["after_back_t", "side", "line_id", "time_utc"]].rename(columns=dict(time_utc="brk")), left_on=["time_utc", "side", "rep_line_id"],
                        right_on=["after_back_t", "side", "line_id"], validate="one_to_one")
            self.R.update({r.id: dict(ev=dict(time_utc=r.brk)) for r in q.itertuples()})


class C(Q.C):
    def __init__(self):
        self.d = Q.F_.load(Q3.CACHE); self.J = Light(self.d); self.b = self.J.b5; self.cy = rd("step_cy_trades.csv.gz")
        self.bi = rd("step_bi_table.csv.gz").set_index("id"); self.bn = rd("step_bn_items.csv.gz").set_index("id"); self.tri = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
        self.main = self.cy[self.cy.数える組.isin(["主", "重ね"])].set_index("id", drop=False); assert self.main.index.is_unique

    def cands(self, i):
        """引ける線の全部(触れ>=2 か、幅の中の山谷>=2)と、深さ。"""
        d = self.d; tf, up, brk = self.scene(i); x = self.main.loc[i]; Te = np.datetime64(x.入る時刻_utc[:16], "ns")
        ref = d.n_at(tf, brk - np.timedelta64(5, "m")); got = {}
        for W in I.v6h.WINDOWS:
            for k, q in Q3.owner(d, tf, up, ref, W).items(): got.setdefault(k, q)
        o, h, l, c = d.arr[tf]; sign = 1 if up else -1; y = sign * (h if up else l); yc = sign * c
        n5 = K.V.n_at(self.b, Te); atr5 = float(self.J.atr[n5 - 1]); n = d.n_at(tf, Te); E = float(x.入る値段); last = sign * float(self.b["c"][n5 - 1])
        off = d.off.get(tf, 0); A = d.X["atr"][tf]; out = []
        for (a, b), q in got.items():
            if not (q["touches"] >= 2 or q["within"] >= 2): continue
            val = lambda k, a=a, s=q["slope"]: y[a] + s * (np.asarray(k) - a)
            kk = np.arange(a, b + 1); after = np.arange(b + 1, n); now = float(val(n)); assert a - off >= 0
            ob, oa, ol = yc[kk] - val(kk), yc[after] - val(after), last - now
            z = dict(a=int(a), b=int(b), touches=q["touches"], within=q["within"], slope=q["slope"], line_now=round(sign * now, 3), near=abs(sign * now - E) <= 2 * atr5,
                     a_t=str(d.end[tf][a])[:16], b_t=str(d.end[tf][b])[:16], a_px=round(float(sign * y[a]), 3), b_px=round(float(sign * y[b]), 3), dist_atr=round(abs(sign * now - E) / atr5, 2))
            spacing = q["touches"] < 2; cross = bool((ob > .001).any()); aft = bool((oa > .001).any() or ol > .001)
            for m, den_b, den_a, den_l in (("tf", A[kk - off], A[after - off], A[n - 1 - off]), ("m5", atr5, atr5, atr5)):
                db = float((ob / den_b).max()); da = max(float((oa / den_a).max()) if len(after) else -9.0, float(ol / den_l))
                alive = db < TH and da < TH
                why = "" if not alive else ("両方" if spacing and cross else "イ" if spacing else "ア" if cross else "端の後だけ浅い" if aft else "")
                z.update({f"depth_{m}": round(max(db, 0.0), 2), f"after_{m}": round(max(da, 0.0), 2), f"why_{m}": why})
            out.append(z)
        return out, dict(tf=tf, up=up, ref=ref, n=n, Te=Te, atr=atr5, y=y, yc=yc, sign=sign, x=x)


def pick(q, m, whys):
    got = sorted((z for z in q if z["near"] and z[f"why_{m}"] in whys), key=lambda z: z["dist_atr"])
    return got


def table():
    # 1 回 1 分以内にするため、控え(DIR を渡した時)へ足しながら進む
    import pickle, time
    t0 = time.time(); X = C(); cache = Path(sys.argv[2]) / "dq2_k20.pkl"; done = pickle.loads(cache.read_bytes()) if cache.exists() else {}
    for i in X.main.id:
        if i in done: continue
        if time.time() - t0 > 40: break
        q, mm = X.cands(i); x = X.main.loc[i]; r = dict(id=i, 数える組=x.数える組, 形=x.形, K20_anyloss=x.K20)
        for m, sfx in (("tf", ""), ("m5", "_5分ATR")):
            v1 = pick(q, m, ("ア", "イ", "両方")); w = {z[f"why_{m}"] for z in v1}; aft = pick(q, m, ("端の後だけ浅い",)); got = v1 or aft
            r[f"K20_need{sfx}"] = "対象外" if not q else NG if got else OK
            r[f"理由{sfx}"] = "両方" if "両方" in w or {"ア", "イ"} <= w else (w.pop() if w else "端の後" if aft else "")
            r[f"本数{sfx}"] = len(v1) + len(aft); r[f"端の後だけ浅い本数{sfx}"] = len(aft)
            r[f"K20_need{sfx}_v1"] = "対象外" if not q else NG if v1 else OK
            if not sfx:
                z = got[0] if got else None
                r.update(線の足=mm["tf"] if z else "", 端1_t=z["a_t"] if z else "", 端1=z["a_px"] if z else "", 端2_t=z["b_t"] if z else "", 端2=z["b_px"] if z else "",
                         今の値段=z["line_now"] if z else "", 触れ=z["touches"] if z else "", 幅の中の山谷=z["within"] if z else "", 割れの深さ=z["depth_tf"] if z else "")
        done[i] = r
    cache.write_bytes(pickle.dumps(done))
    if len(done) < len(X.main): print("途中", len(done), "/", len(X.main)); return
    rows = [done[i] for i in X.main.id]
    T = pd.DataFrame(rows); T.to_csv(TAB / "step_dq2_k20.csv.gz", index=False, compression=GZ)
    for g, t in T.groupby("数える組"):
        for sfx in ("", "_5分ATR"):
            extra = int(((t[f"K20_need{sfx}_v1"] == OK) & (t[f"K20_need{sfx}"] == NG)).sum())
            print(g, len(t), f"K20_need{sfx}", t[f"K20_need{sfx}"].value_counts().to_dict(), "理由", t[f"理由{sfx}"].value_counts().drop("", errors="ignore").to_dict(), "端の後で ○→×", extra)
        print(g, "K20_anyloss", t.K20_anyloss.value_counts().to_dict())


def pics():
    X = C(); X.J = Q.S.Judge(); T = rd("step_dq2_k20.csv.gz")
    sp = importlib.util.spec_from_file_location("dq2_p", HERE / "code/step_cz_pics.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    plt = P.plt; PG = N.PG; d = X.d
    sp = importlib.util.spec_from_file_location("dq2_db", HERE / "code/step_db_tri.py"); D = importlib.util.module_from_spec(sp); sp.loader.exec_module(D)
    pool = sorted(T.id[(T.理由 == "ア") & (T.K20_need == NG) & ~T.id.isin(N.banned())])
    got = [str(i) for i in np.random.RandomState(20270112).choice(pool, 4, replace=False)]; print("引く元", len(pool), got)
    OUT.mkdir(parents=True, exist_ok=True); b = X.b
    for i in got:
        q, m = X.cands(i); tf, sign, n, y, yc, x = (m[k] for k in ("tf", "sign", "n", "y", "yc", "x"))
        z = pick(q, "tf", ("ア",))[0]; a, b_ = z["a"], z["b"]
        o, h, l, c = d.arr[tf]; lo0 = max(0, min(a - 10, n - 60))
        fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, o, h, l, c, lo0, n, 600); ks = np.arange(lo0, n + 1)
        val = lambda k: sign * (y[a] + z["slope"] * (np.asarray(k) - a))
        kk = ks[ks >= a]; ax.plot(kk - lo0, val(kk), ":", color="#ef6c00", lw=3, label=f"浅い終値で消えた線(そばで一番近い 1 本)。今 {z['line_now']:.3f}、触れ {z['touches']}")
        px = h if m["up"] else l; dy = (h[lo0:n].max() - l[lo0:n].min()) * .03 * sign
        ax.plot([a - lo0, b_ - lo0], [px[a] + dy, px[b_] + dy], "o", mfc="none", mec="#000", ms=15, mew=1.8, ls="none", label="両端")
        atr = d.X["atr"][tf]; off = d.off.get(tf, 0)
        hit = [k for k in range(a, b_ + 1) if yc[k] > y[a] + z["slope"] * (k - a) + .001]
        deep = max(hit, key=lambda k: (yc[k] - y[a] - z["slope"] * (k - a)) / atr[k - off])
        ax.plot([k - lo0 for k in hit], [c[k] for k in hit], "x", color="#000", ms=10, mew=2, ls="none", label=f"両端の間で終値が割った足 {len(hit)} 本。一番深くて {z['depth_tf']} 本分(0.3 本分で抜け)")
        ax.annotate(f"割れの深さ {z['depth_tf']} 本分", (deep - lo0, c[deep]), xytext=(0, 45 * sign), textcoords="offset points", ha="center", fontsize=12, fontweight="bold",
                    arrowprops=dict(arrowstyle="->", lw=1.2), bbox=dict(fc="#fff", ec="#000", alpha=.9))
        if x.形 == "c":
            yv = X.tri.loc[i]; ln = D.line(d, yv, "upper" if m["up"] else "lower"); ltf = yv.tf
            sc = [float(D.at(ln, d.n_at(ltf, D.CY.read.prev5(d, int(np.searchsorted(d.end["M5"], d.end[tf][k], "left")))))) for k in range(lo0, n)]
        else:
            f = X.J.line(X.J.R[i]["ev"]); sc = [f(min(max(1, int(np.searchsorted(b["end"], d.end[tf][k], "left"))), len(b["end"]) - 1)) for k in range(lo0, n)]
        E, st, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
        lo = min(l[lo0:n].min(), E, st); hi = max(h[lo0:n].max(), E, st); pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad)
        ax.plot(np.arange(len(sc)), sc, "-", color="#1565c0", lw=1.4, label="今の場面の線")
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", "--", "損切り"), (tp, "#2e7d32", "--", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=.9, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - lo0], [E], "<", color="#000", ms=10, label="入る所")
        ax.set_xlim(-1, n - lo0 + 2); tk = list(range(0, n - lo0, max(1, (n - lo0) // 7)))
        ax.set_xticks(tk); ax.set_xticklabels([str(d.end[tf][lo0 + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.07), ncol=3, fontsize=9)
        ax.set_title(f"{I.TFJ[tf]}足(入る時までに閉じた足。時刻は足の終わり、UTC)。本分 = {I.TFJ[tf]}足の ATR の何本分", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  浅い終値で消えた線(K20_need ×)  {i} {x.向き}  入る時刻 {x.入る時刻_utc[:16].replace('T', ' ')}\n{PG.headline(sign, E, st, tp)}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .94)); p = OUT / f"DQ2_K20_{i}.png"; k = 2
        while p.exists(): p = OUT / f"DQ2_K20_{i}_v{k}.png"; k += 1
        N.save(plt, fig, p)


if __name__ == "__main__":
    dict(table=table, pics=pics)[sys.argv[1]]()
