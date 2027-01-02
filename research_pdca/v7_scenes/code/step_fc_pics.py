"""実験。観測専用 / READY通知不可 / 売買未使用。手順FC の絵 3 枚(K20 の違う行・ダイバージェンスの印・逆向きの足が変わる三角)。乱数 seed=302。
入る時刻までに閉じた足だけ。結果は描かない。同じ名前で上書きしない。"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate as PG
sp = importlib.util.spec_from_file_location("fcp", HERE / "code/step_fc_cols.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
np, pd, rd, read, NG = F.np, F.pd, F.rd, F.read, F.NG
sp = importlib.util.spec_from_file_location("fcp_cz", HERE / "code/step_cz_pics.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
plt = P.plt
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_fc"


def frame(ax, X, T_, i, tf, lo, n):
    d = X.d; x = X.main.loc[i]; T = np.datetime64(x.入る時刻_utc[:16], "ns"); assert d.end[tf][n - 1] <= T
    P.candles(ax, d, tf, lo, n)
    sg = 1 if x.向き == "買い" else -1; E, st, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
    o, h, l, c = d.arr[tf]; a, b = min(l[lo:n].min(), E, st), max(h[lo:n].max(), E, st); pad = (b - a) * .12; ax.set_ylim(a - pad, b + pad)
    for v, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", "--", "損切り"), (tp, "#2e7d32", "--", "利確")):
        ax.axhline(v, color=col, ls=ls, lw=.8, label=f"{nm} {v:.3f}" + ("" if a - pad <= v <= b + pad else "(枠の外)"))
    date = x.入る時刻_utc[:16].replace("T", " ")
    assert str(d.end[tf][n - 1])[:10] <= date[:10]
    return x, sg, f"{i} {x.向き}  入る {date}  {F.I.TFJ[tf]}足  {PG.headline(sg, E, st, tp)}"


def page(name, title, X, ids, draw):
    fig, axes = plt.subplots(len(ids), 1, figsize=(17, 5.2 * len(ids)), squeeze=False)
    for ax, i in zip(axes[:, 0], ids):
        draw(ax, X, i); ax.ticklabel_format(axis="y", useOffset=False)
    fig.suptitle(f"実験・観測専用・入ってよいではない  {title}(足は入る時刻まで。UTC)", fontsize=12)
    for ax in axes[:, 0]: ax.legend(loc="center left", bbox_to_anchor=(1.005, .5), fontsize=9)
    h = fig.get_size_inches()[1]; fig.subplots_adjust(left=.05, right=.74, top=1 - 1.4 / h, bottom=.4 / h, hspace=.3)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}.png"; k = 2
    while p.exists(): p = OUT / f"{name}_v{k}.png"; k += 1
    fig.savefig(p, dpi=80); plt.close(fig); print(p, ids)


def main():
    T_ = rd("step_fc_cols.csv.gz").set_index("id"); X = F.Lines(); d = X.d
    rs = np.random.RandomState(302)
    pick = lambda pool: [str(i) for i in rs.choice(sorted(pool), min(3, len(pool)), replace=False)] if len(pool) else []
    a = T_.index[T_.K20_今.isin(["○", "×"]) & (T_.K20_今 != T_.K20_k28) & (T_.組_合わせ != "落ちた(数えない)")]
    b = T_.index[(T_.ダイバ_警戒 == "○") & (T_.組_合わせ != "落ちた(数えない)")]
    c = T_.index[T_.形.isin(["c", "c_cf"]) & (T_.逆向きの足_前 != T_.逆向きの足_line)]
    print("引く元", len(a), len(b), len(c))

    def k20(ax, X, i):
        r = T_.loc[i]; q, mm = X.cands(i); tf, sign, n, y, Te = (mm[k] for k in ("tf", "sign", "n", "y", "Te"))
        old = F.Q.pick(q, "tf", ("ア", "イ", "両方")) or F.Q.pick(q, "tf", ("端の後だけ浅い",))
        new = [z for z in q if z["near"] and z["a_t"] + "→" + z["b_t"] == r.get("K20_線", "")]
        z = (new or old or [z for z in q if z["near"]])[0]; val = lambda k: sign * (y[z["a"]] + z["slope"] * (np.asarray(k) - z["a"]))
        t = F.broke_k28(d, X.b, tf, z["a"], lambda m: y[z["a"]] + z["slope"] * (m - z["a"]), sign, Te)
        lo = max(0, min(z["a"] - 8, n - 70)); x, sg, head = frame(ax, X, T_, i, tf, lo, n)
        ks = np.arange(z["a"], n + 1); ax.plot(ks - lo, val(ks), ":", color="#ef6c00", lw=2.5, label=f"比べる線(端 {z['a_t'][5:]} / {z['b_t'][5:]})")
        ax.plot([z["a"] - lo, z["b"] - lo], [val(z["a"]), val(z["b"])], "o", mfc="none", mec="#000", ms=13, ls="none", label="線の両端")
        if t:
            k = int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
            if k < n: ax.axvline(k - lo, color="#6a1b9a", lw=1.2, label=f"K28 で抜けを確かめた {t[5:]}")
            else: ax.plot([], [], " ", label=f"K28 で抜けを確かめた {t[5:]}")
        else: ax.plot([], [], " ", label="K28 の抜け(5分足の実体0.3本+次の足)は無い")
        ax.set_title(f"{head}\n今の主 K20={r.K20_今} → K28 で見ると {r.K20_k28}", loc="left", fontsize=10)

    def div(ax, X, i):
        r = T_.loc[i]; tf = r.場面の足; T = np.datetime64(r.入る時刻_utc[:16], "ns"); n = d.n_at(tf, T)
        a_, b_ = (int(np.searchsorted(d.end[tf], np.datetime64(r[k], "ns"), "left")) for k in ("ダイバ_t1", "ダイバ_t2"))
        lo = max(0, min(a_ - 10, n - 70)); x, sg, head = frame(ax, X, T_, i, tf, lo, n); px = d.arr[tf][2 if sg > 0 else 1]
        ax.plot([a_ - lo, b_ - lo], [px[a_], px[b_]], "o-", color="#6a1b9a", mfc="none", ms=13, label="比べた2つの" + ("谷" if sg > 0 else "山"))
        why = r.ダイバ_理由.split("。", 1)[1]
        ax.set_title(f"{head}\n警戒の印 RSI={r.ダイバ_RSI} MACD={r.ダイバ_MACD}  {why}", loc="left", fontsize=10)

    def rev(ax, X, i):
        r = T_.loc[i]; T = np.datetime64(r.入る時刻_utc[:16], "ns"); n = d.n_at("M5", T); lo = n - 50
        x, sg, head = frame(ax, X, T_, i, "M5", lo, n)
        ax.axvspan(n - 1 - lo - .5, n - 1 - lo + .5, color="#ffd54f", alpha=.4, label="入る直前の5分足(新しい決まり)")
        ax.set_title(f"{head}\n逆向きの足: 前(抜けた後の全部の足)={r.逆向きの足_前} → 直前の1本={r.逆向きの足_line}  {r.逆向きの足_line_理由.split('5分足', 1)[1][:70]}", loc="left", fontsize=10)

    for name, title, pool, fn in (("FC_K20", "K20 今の主と K28 の決まりで違う場面", a, k20), ("FC_divergence", "ダイバージェンスの警戒の印", b, div), ("FC_K48", "逆向きの足の答えが変わる三角", c, rev)):
        ids = pick(pool)
        if ids and (len(sys.argv) < 2 or name in sys.argv[1:]): page(name, title, X, ids, fn)


if __name__ == "__main__":
    main()
