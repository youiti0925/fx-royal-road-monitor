"""実験。観測専用 / READY通知不可 / 売買未使用。確かめ後の三角(step_dw5_main の id …_cf)の K20_need を、step_dq2_k20 と同じ作り方で作る。勝ち負けは読まない。入る時刻より後の足は使わない。
向き・入る時刻・入る値段 = step_dw5_main。足 = step_bl_tri の三角の足(step_bn_items にある 83 行は同じ値)。抜け = step_cx2_tri_confirmed の「0.3 本分に届いた足」。作れない行は「分からない」と理由。
python -B step_dq2_k20_tri.py table / pics(pics は端の後の行の絵 3 枚。種 2801)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate as PG
sp = importlib.util.spec_from_file_location("dq2t_k", HERE / "code/step_dq2_k20.py"); T2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(T2)
Q, K, np, pd, rd, TAB, GZ, I, read, OK, NG, N = T2.Q, T2.K, T2.np, T2.pd, T2.rd, T2.TAB, T2.GZ, T2.I, T2.read, T2.OK, T2.NG, T2.N
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_dq"


class C(T2.C):
    def __init__(self):
        super().__init__()
        M = rd("step_dw5_main.csv.gz"); M = M[M.形 == "c_cf"]; self.cf = M.set_index("id", drop=False); self.tc = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
        self.main = pd.concat([self.main, self.cf.rename(columns=dict(組_合わせ="数える組"))])

    def scene(self, i):
        if i.endswith("_cf"):
            b = i[:-3]; return self.tri.at[b, "tf"], self.main.loc[i].向き == "買い", np.datetime64(self.tc.at[b, "届いた足_終わり"], "ns")
        return super().scene(i)


def table():
    X = C(); rows = []
    for i in X.cf.id:
        x = X.cf.loc[i]; r = dict(id=i, 形="c_cf", 数える組=x.組_合わせ)
        try:
            q, mm = X.cands(i)
        except (KeyError, AssertionError, ValueError, IndexError) as e:
            r.update(K20_need="分からない", 作れない理由=f"{type(e).__name__}: {e}"); rows.append(r); continue
        for m, sfx in (("tf", ""), ("m5", "_5分ATR")):
            v1 = T2.pick(q, m, ("ア", "イ", "両方")); w = {z[f"why_{m}"] for z in v1}; aft = T2.pick(q, m, ("端の後だけ浅い",)); got = v1 or aft
            r[f"K20_need{sfx}"] = "対象外" if not q else NG if got else OK
            r[f"理由{sfx}"] = "両方" if "両方" in w or {"ア", "イ"} <= w else (w.pop() if w else "端の後" if aft else "")
            r[f"本数{sfx}"] = len(got) if not v1 else len(v1) + len(aft); r[f"端の後だけ浅い本数{sfx}"] = len(aft)
            r[f"K20_need{sfx}_v1"] = "対象外" if not q else NG if v1 else OK
            if not sfx:
                z = got[0] if got else None
                r.update(線の足=mm["tf"] if z else "", 端1_t=z["a_t"] if z else "", 端1=z["a_px"] if z else "", 端2_t=z["b_t"] if z else "", 端2=z["b_px"] if z else "",
                         今の値段=z["line_now"] if z else "", 触れ=z["touches"] if z else "", 幅の中の山谷=z["within"] if z else "", 割れの深さ=max(z["depth_tf"], z["after_tf"]) if z else "")
        rows.append(r)
    R = pd.DataFrame(rows); R.to_csv(TAB / "step_dq2_k20_tri.csv.gz", index=False, compression=GZ)
    print(len(R), R.groupby("数える組").K20_need.value_counts().to_dict(), "理由", R.理由.value_counts().drop("", errors="ignore").to_dict())


def pics():
    X = C(); R = rd("step_dq2_k20.csv.gz")
    sp = importlib.util.spec_from_file_location("dq2t_p", HERE / "code/step_cz_pics.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    plt = P.plt; d = X.d
    pool = sorted(R.id[(R.理由 == "端の後") & (R.K20_need == NG) & (R.K20_need_v1 == OK) & ~R.id.isin(N.banned())])
    got = [str(i) for i in np.random.RandomState(2801).choice(pool, 3, replace=False)]; print("引く元", len(pool), got)
    for num, i in enumerate(got, 1):
        q, m = X.cands(i); tf, sign, n, y, yc, x = (m[k] for k in ("tf", "sign", "n", "y", "yc", "x"))
        z = T2.pick(q, "tf", ("端の後だけ浅い",))[0]; a, b = z["a"], z["b"]
        o, h, l, c = d.arr[tf]; lo0 = max(0, min(a - 10, n - 60))
        fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, o, h, l, c, lo0, n, 600)
        val = lambda k: sign * (y[a] + z["slope"] * (np.asarray(k) - a))
        ks = np.arange(a, n + 1); ax.plot(ks - lo0, val(ks), "-", color="#ef6c00", lw=2.4, label=f"消えていた線(触れ {z['touches']})")
        px = h if m["up"] else l; dy = (h[lo0:n].max() - l[lo0:n].min()) * .03 * sign
        ax.plot([a - lo0, b - lo0], [px[a] + dy, px[b] + dy], "o", mfc="none", mec="#000", ms=15, mew=1.8, ls="none", label="線の 2 つの端")
        atr = d.X["atr"][tf]; off = d.off.get(tf, 0)
        hit = [k for k in range(b + 1, n) if yc[k] > y[a] + z["slope"] * (k - a) + .001]
        last = float(X.b["c"][K.V.n_at(X.b, m["Te"]) - 1])
        if hit: ax.plot([k - lo0 for k in hit], [c[k] for k in hit], "x", color="#000", ms=11, mew=2.2, ls="none", label=f"2 つ目の端の後で浅く割った足 {len(hit)} 本(一番深くて {z['after_tf']} 本分。0.3 本分で抜け)")
        else: ax.plot([n - lo0], [last], "x", color="#000", ms=11, mew=2.2, ls="none", label=f"浅く割ったのは入る直前の 5分足の終値 {last:.3f}({z['after_tf']} 本分)")
        E = float(x.入る値段); now = z["line_now"]
        ax.axhline(E, color="#000", lw=.9, label=f"入る値段 {E:.3f}"); ax.plot([n - lo0], [E], "<", color="#000", ms=11, label="入る所")
        ax.plot([n - lo0], [now], "D", color="#ef6c00", ms=9, label=f"線の今の値段 {now:.3f}(入る値段から {abs(now - E) * 100:.1f}pips)")
        lo = min(l[lo0:n].min(), E, now); hi = max(h[lo0:n].max(), E, now); pad = (hi - lo) * .12; ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlim(-1, n - lo0 + 2); tk = list(range(0, n - lo0, max(1, (n - lo0) // 7)))
        ax.set_xticks(tk); ax.set_xticklabels([str(d.end[tf][lo0 + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.07), ncol=3, fontsize=9)
        side = "上" if m["up"] else "下"
        ax.set_title(f"なぜ必要な線か: まだ抜けていない(0.3 本分より深く閉じていない)この{side}の線が、入る値段の {abs(now - E) * 100:.1f}pips の所にある。\n{I.TFJ[tf]}足(入る時までに閉じた足。時刻は足の終わり、UTC)", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  K20_need × 端の後  {i} {x.向き}  入る時刻 {x.入る時刻_utc[:16].replace('T', ' ')}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .95)); p = OUT / f"DQ2_{num:02d}.png"; k = 2
        while p.exists(): p = OUT / f"DQ2_{num:02d}_v{k}.png"; k += 1
        N.save(plt, fig, p)


if __name__ == "__main__":
    dict(table=table, pics=pics)[sys.argv[1]]()
