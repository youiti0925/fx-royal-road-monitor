"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負け・到達は計算しない。入る時刻より後の足は使わない。
cols : step_cz_k24_tri.csv.gz に主の列 K24_tri_main(=K24_tri。0.3ATR の届いた足から)と比べる列 K24_tri_close(=K24_tri_firstclose)を足す(前の列は残す)。
tripics : 確かめ後の行の絵 6 枚(主の ○2・×2・まだ2、入る時刻は互いに 24 時間以上離す)。
k13 : 6 つの足の形。「レンジ」を、最後の山(谷)の後の終値が 2 つの高い方より上(低い方より下)なら「レンジを上へ(下へ)抜けた」に分ける。<足>_nearly_same(山どうしか谷どうしの差 < ATR×0.1。AI の仮)。
k13pics : 前と同じ 6 場面を _v2 で描き直す。
python -B step_cz_bn.py cols|tripics|k13|k13pics"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cz"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(HERE.parents[1] / "scripts"))
for v in ("v7_reading", "v6", "v5"): sys.path.insert(0, str(HERE.parent / v / "code"))
import picture_gate as PG
X = _load("bn_x", HERE / "code/step_cz_k24x.py"); T, K, np, pd, S, rd = X.T, X.K, X.np, X.pd, X.S, X.rd
GZ = X.GZ
TFS = ("W", "D", "H4", "H1", "M15", "M5"); JA = dict(W="週", D="日", H4="4時間", H1="1時間", M15="15分", M5="5分")


def banned():
    return set(re.findall(r"\b(?:X\d{4}|R\d{4}|BL\d{4})\b", (HERE / "FINAL32.md").read_text(encoding="utf-8"))) | set(pd.read_csv(TAB / "step_dd_blind_key_after.csv", usecols=["id"]).id)


def new_path(stem):
    p = OUT / f"{stem}.png"; k = 2
    while p.exists(): p = OUT / f"{stem}_v{k}.png"; k += 1
    return p


def save(plt, fig, p):
    assert not p.exists()
    for dpi in (100, 85, 70):
        fig.savefig(p, dpi=dpi)
        if p.stat().st_size <= 300000: break
    plt.close(fig); print(p, p.stat().st_size)


def candles(ax, o, h, l, c, a, n, width):
    for k in range(a, n):
        col = "#c0392b" if c[k] >= o[k] else "#1a5fb4"; q = k - a
        ax.vlines(q, l[k], h[k], color=col, lw=.6); ax.vlines(q, min(o[k], c[k]), max(o[k], c[k]) + 1e-4, color=col, lw=max(.8, min(5, width / (n - a))))


def cols():
    F = rd("step_cz_k24_tri.csv.gz"); F["K24_tri_main"] = F.K24_tri; F["K24_tri_close"] = F.K24_tri_firstclose
    F.to_csv(TAB / "step_cz_k24_tri.csv.gz", index=False, compression=GZ)
    z = F[F.組 == "確かめ後"]; print(z.K24_tri_main.value_counts().to_dict(), z.K24_tri_close.value_counts().to_dict())


def tripics():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    P = _load("bn_p", HERE / "code/step_cz_pics.py"); plt = P.plt
    F = rd("step_cz_k24_tri.csv.gz"); F = F[(F.組 == "確かめ後") & ~F.id.isin(banned())].set_index("id", drop=False)
    rng = np.random.RandomState(20270104); got = []
    for ans in (K.OK, K.NG, "まだ"):
        k = 0
        for i in rng.permutation(sorted(F.id[F.K24_tri_main == ans])):
            t = np.datetime64(F.at[i, "入る時刻_utc"])
            if all(abs((t - np.datetime64(F.at[j, "入る時刻_utc"])) / np.timedelta64(1, "h")) >= 24 for j in got):
                got.append(str(i)); k += 1
            if k == 2: break
        assert k == 2, ans
    D = _load("bn_db", HERE / "code/step_db_tri.py"); m1, c_, d = D.A.load(); B = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    cf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); J = S.Judge(); b = J.b5; e5 = d.end["M5"]
    ix = lambda t: int(np.searchsorted(b["end"], np.datetime64(t, "ns"), "left"))
    assert not sys.argv[2:] or set(sys.argv[2:]) <= set(got)
    for i in (sys.argv[2:] or got):
        r = F.loc[i]; y = B.loc[i]; q = cf.loc[i]; sg = 1 if r.向き == "買い" else -1; Ts = r.入る時刻_utc; Tn = np.datetime64(Ts, "ns"); n = K.V.n_at(b, Tn)
        lines = {tag: D.line(d, y, tag) for tag in ("upper", "lower")}
        at = lambda tag, j: float(D.at(lines[tag], d.n_at(y.tf, D.CY.read.prev5(d, int(np.searchsorted(e5, b["end"][j], "left"))))))
        used = "upper" if sg > 0 else "lower"; tn = lambda j: at(used, j)
        w = float(r.band_pips) / 100; brk = ix(q["届いた足_終わり"])
        J.R[i] = dict(ev=dict(side=r.向き)); J.one = lambda _i, _T: dict(_brk=brk, _n=n, _w=w, _line=tn, _o=dict(K24="まだ"))
        o = T.one(J, i, Ts); assert o["K24_sign2"] == r.K24_tri_main
        found = ix(y.found_t); a = max(0, min(found - 12, brk - 36))
        E, st, tp = (float(q[k]) for k in ("確かめ_入る値段", "確かめ_損切り", "確かめ_利確"))
        fig, ax = plt.subplots(figsize=(15, 7.5)); candles(ax, b["o"], b["h"], b["l"], b["c"], a, n, 520)
        js = range(a, n); xs = [j - a for j in js]
        ax.plot(xs, [at("upper", j) for j in js], color="#6a1b9a", lw=1.2, label="三角の上の線")
        ax.plot(xs, [at("lower", j) for j in js], color="#00695c", lw=1.2, label="三角の下の線")
        ax.fill_between(xs, [tn(j) - w for j in js], [tn(j) + w for j in js], color="#ffca28", alpha=.25, label=f"抜けた線の帯 ±{r.band_pips} pips")
        ax.axvspan(brk - a - .5, brk - a + .5, color="#f9a825", alpha=.3, label=f"届いた足 {str(b['end'][brk])[5:16].replace('T', ' ')}")
        ends = [at(tag, j) for tag in ("upper", "lower") for j in (a, n - 1)]          # 2 本の線が両方とも枠に入るようにする
        lo = min(b["l"][a:n].min(), st, E, *ends); hi = max(b["h"][a:n].max(), st, E, *ends); pad = (hi - lo) * .1; ax.set_ylim(lo - pad, hi + pad)
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", ":", "損切り"), (tp, "#2e7d32", ":", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=1.1, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - a], [E], "<", color="#000", ms=10, label="入る所(最後の足の次)")
        marks = sorted({j for j, _k in o["_signs"]})
        if marks: ax.plot([j - a for j in marks], [(b["l"][j] - pad * .4) if sg > 0 else (b["h"][j] + pad * .4) for j in marks], "o", mfc="none", mec="#d81b60", mew=1.6, ms=13, label="○=反転の足(" + "・".join(dict.fromkeys(T.KIND[k] for _j, k in o["_signs"])) + ")")
        ax.set_xlim(-1, n - a + 2)
        tk = list(range(0, n - a, max(1, (n - a) // 8))); ax.set_xticks(tk); ax.set_xticklabels([str(b["end"][a + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, .5), fontsize=9)
        ax.set_title(f"5分足(入る直前まで)。三角は {y.tf} の {y['name']}", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  {i} {r.向き}  入る時刻 {Ts.replace('T', ' ')}(UTC)。右端=入る前に閉じた足\n{PG.headline(sg, E, st, tp)}\n"
                     f"三角の K24(抜けた線の帯に届いて反転の足): {r.K24_tri_main}(主)。比べる形(終値が初めて外から): {r.K24_tri_close}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .93)); save(plt, fig, new_path(f"K24TRI_{i}"))


def _data():
    D = _load("bn_db", HERE / "code/step_db_tri.py"); m1, c, d = D.A.load(); assert str(m1.t.max()) < "2024-02-01"
    I = _load("bn_it", HERE.parent / "v7_items/code/items.py"); return d, I


def shape2(d, I, atrs, Tn, t):
    read = I.read; n = d.n_at(t, Tn); H, L = (I.confirmed(d, t, up, n)[-2:] for up in (True, False))
    _, h, l, c = d.arr[t]; v, br = read.shape_info(d, Tn, t)
    if len(H) < 2 or len(L) < 2: return dict(n=n, H=H, L=L, old="足りない", new="足りない", same=False)
    old = "崩れた" if br is not None else read.SHAPE[v] if hasattr(read, "SHAPE") else I.SHAPE[v]
    new = old
    if old == "レンジ":
        ev = []
        for idx, arr, sg, word in ((H, h, 1, "レンジを上へ抜けた"), (L, l, -1, "レンジを下へ抜けた")):
            px = max(arr[k] for k in idx) if sg > 0 else min(arr[k] for k in idx)
            over = np.flatnonzero(sg * (c[int(max(idx)) + 1:n] - px) > read.TOUCH + read.EPS)
            if len(over): ev.append((int(max(idx)) + 1 + int(over[-1]), word))
        if ev: new = max(ev)[1]                                   # 両方あれば、後の方
    k = n - 1 - (d.off.get(t, 0) if t in ("H4", "H1") else 0)
    atr = float(atrs[t][k])
    same = abs(h[H[0]] - h[H[1]]) < 0.1 * atr or abs(l[L[0]] - l[L[1]]) < 0.1 * atr
    return dict(n=n, H=H, L=L, old=old, new=new, same=bool(same), atr=atr)


def _atrs(d):
    CD = S.CD; atrs = dict(d.X["atr"])
    for t in ("W", "D"):
        o, h, l, c = d.arr[t]; atrs[t] = np.asarray(CD.atr(pd.DataFrame(dict(o=o, h=h, l=l, c=c, t=d.end[t]))), float)
    return atrs


def k13():
    d, I = _data(); atrs = _atrs(d); m = rd("step_cm_trades.csv.gz"); rows = []
    for r in m.itertuples():
        Tn = np.datetime64(r.入る時刻_utc[:16], "ns"); o = dict(id=r.id, 数える組=r.数える組, K13_table=r.K13)
        res = {t: shape2(d, I, atrs, Tn, t) for t in TFS}
        for t in TFS: o.update({f"{t}_shape": res[t]["old"], f"{t}_shape2": res[t]["new"], f"{t}_nearly_same": res[t]["same"]})
        o["K13_new"] = "分からない" if any(res[t]["new"] == "足りない" for t in TFS) else K.OK
        rows.append(o)
    F = pd.DataFrame(rows); F.to_csv(TAB / "step_cz_k13.csv.gz", index=False, compression=GZ)
    for nm, z in (("全部", F), ("主", F[F.数える組 == "主"])):
        print(nm, len(z), "K13_new", z.K13_new.value_counts().to_dict(), "表と違う", int((z.K13_new != z.K13_table).sum()))
        for t in TFS:
            print("  ", JA[t], "レンジ(前)", int((z[f"{t}_shape"] == "レンジ").sum()), "→ レンジ", int((z[f"{t}_shape2"] == "レンジ").sum()), "上へ", int((z[f"{t}_shape2"] == "レンジを上へ抜けた").sum()), "下へ", int((z[f"{t}_shape2"] == "レンジを下へ抜けた").sum()), "nearly_same", int(z[f"{t}_nearly_same"].sum()))


def k13pics():
    P = _load("bn_p", HERE / "code/step_cz_pics.py"); plt = P.plt
    d, I = _data(); atrs = _atrs(d); m = rd("step_cm_trades.csv.gz").set_index("id")
    for i in "X6820 X6067 X5637 X5483 X3313 X1447".split():
        x = m.loc[i]; Tn = np.datetime64(x.入る時刻_utc[:16], "ns")
        fig, axs = plt.subplots(3, 2, figsize=(14, 11))
        for ax, t in zip(axs.ravel(), TFS):
            s = shape2(d, I, atrs, Tn, t); n, H, L = s["n"], s["H"], s["L"]
            o, h, l, c = d.arr[t]; a = max(0, min(list(H) + list(L) + [n - 60]) - 5); candles(ax, o, h, l, c, a, n, 300)
            lo, hi = l[a:n].min(), h[a:n].max(); pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad)
            for idx, arr, mk, dy, nm in ((H, h, "v", 1, "山"), (L, l, "^", -1, "谷")):
                for num, k in enumerate(idx, 1):
                    ax.plot(k - a, arr[k] + dy * pad * .3, mk, color="#000" if dy > 0 else "#8e24aa", ms=7)
                    ax.annotate(f"{nm}{num} {arr[k]:.3f}", (k - a, arr[k] + dy * pad * .3), xytext=(-3 if num == 1 else 3, 5 * dy), textcoords="offset points", ha="right" if num == 1 else "left", va="bottom" if dy > 0 else "top", fontsize=8)
            ax.set_title(f"{JA[t]}  {s['new']}" + ("(山か谷がほぼ同じ)" if s["same"] else ""), fontsize=10, loc="left")
            ax.set_xticks([0, n - a - 1]); ax.set_xticklabels([str(d.end[t][a])[:16].replace("T", " "), str(d.end[t][n - 1])[:16].replace("T", " ")], fontsize=7); ax.grid(alpha=.15)
        f = lambda v: float(v) if v else None
        fig.suptitle(f"実験・観測専用・入ってよいではない  K13 で使った山谷  {i} {x.向き}  入る時刻 {x.入る時刻_utc[:16].replace('T', ' ')}(UTC)。足は入る前に閉じた物だけ\n"
                     + PG.headline(1 if x.向き == "買い" else -1, f(x.入る値段), f(x.損切り), f(x.利確)), fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .95)); p = OUT / f"K13_{i}_v2.png"; save(plt, fig, p)


if __name__ == "__main__":
    dict(cols=cols, tripics=tripics, k13=k13, k13pics=k13pics)[sys.argv[1]]()
