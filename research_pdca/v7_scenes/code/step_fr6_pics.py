"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR6 の絵: 線へ戻る回数と深さの答えが変わった 2 場面、消えた線の答えが変わった 2 場面(主の線。id の sha256 の小さい順、FINAL32 を除く)。
入る時刻より後の足は描かない。勝ち負けは読まない。python3 -B code/step_fr6_pics.py 下書きのフォルダ"""
import hashlib, pickle, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code"))
import importlib.util
import step_fr5_pics as P
np, pd, rd, ns, plt, PG = P.np, P.pd, P.rd, P.ns, P.plt, P.PG


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def main(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    R = L("fr6r", "step_fr6_cols.py"); E = R.env(); R.load_extra(E); C = E["C"]; d = C["d"]; J = E["J"]; b = J.b5
    X = rd("step_fr6_cols.csv.gz").set_index("id"); ban = set(re.findall(r"(?:BL|R|X)\d{4}", (H / "FINAL32.md").read_text(encoding="utf-8")))
    order = sorted((i for i in X.index if i not in ban and X.at[i, "組"] == "主" and X.at[i, "形"] == "e2"), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    a43 = [i for i in order if X.at[i, "K43"] != X.at[i, "K43_前"]]; a20 = [i for i in order if X.at[i, "K20"] != X.at[i, "K20_前"] and i not in ("R0625", "R2410", "R2444", "X5027")]
    print("引く元 戻り", len(a43), "消えた線", len(a20), a43[:2], a20[:2])
    fig, axs = plt.subplots(2, 2, figsize=(17, 11.5))
    e5 = d.end["M5"]; ix = lambda j: int(np.searchsorted(e5, b["end"][j]))        # J の足の番号 → d の足の番号
    for ax, i in zip(axs[0], a43[:2]):
        p = R.core(E, i); x = X.loc[i]; sg = p["sg"]; brk, n = ix(p["brk"]), ix(p["n"] - 1) + 1; a = max(brk - 20, 0)
        P.base(C, ax, i, a, n); lv = [p["line"](j) for j in range(p["brk"], p["n"])]; xs = range(brk - a, brk - a + len(lv))
        ax.fill_between(list(xs), [v - p["w"] for v in lv], [v + p["w"] for v in lv], color="#a855f7", alpha=.18)
        P.box(ax, d, brk, a, "#b91c1c", "抜け始め")
        if p["ok"]: P.box(ax, d, ix(p["dec"]), a, "#15803d", "確かめた足", up=False)
        for m, (s0, s1) in enumerate(p["runs"]):
            ax.axvspan(ix(s0) - a - .5, ix(s1) - a + .5, color="#f59e0b", alpha=.25); ax.text(ix(s0) - a, ax.get_ylim()[1], f"戻り{m + 1}", color="#b45309", fontsize=8.5, va="top")
        if p["runs"]:
            far, near = (b["h"], b["l"]) if sg > 0 else (b["l"], b["h"]); t0 = p["q"][0]
            back = next((j for j in range(t0 + 1, p["n"]) if sg * b["c"][j] > sg * far[j - 1] + 1e-9), p["n"] - 1)
            peak = p["brk"] + int(np.argmax(sg * far[p["brk"]:t0])); deep = t0 + int(np.argmin(sg * near[t0:back + 1]))
            ax.plot([ix(peak) - a, ix(deep) - a], [far[peak], far[peak]], color="#16a34a", ls=":", lw=1)
            ax.annotate("", (ix(deep) - a, near[deep]), xytext=(ix(deep) - a, far[peak]), arrowprops=dict(arrowstyle="<->", color="#16a34a", lw=2))
        head(C, ax, i, f"抜けた線へ戻った回数と深さ: 前の答え {x['K43_前']} → 今 {x['K43']}\n{x['K43_理由']}\n紫=線の帯 ±{x['帯の幅_pips']} pips、橙=帯へ戻った足のかたまり、緑の矢印=深さ")
    K = L("fr6k20", "step_dq2_k20.py"); Q = K.C(); k20 = pickle.loads((R.W / "k20.pkl").read_bytes())
    for ax, i in zip(axs[1], a20[:2]):
        x = X.loc[i]; s = E["br"].at[i, "抜けの始まり"]; base0 = Q.scene; Q.scene = lambda j, s=s: (*base0(j)[:2], ns(s))
        try: q, m = Q.cands(i)
        finally: Q.scene = base0
        q0, m0 = Q.cands(i); old_lost = [z for z in q0 if z["why_tf"] and z["near"]]; old_t = base0(i)[2]      # 前の抜けた足で数えた時の、そばにある消えた線
        lost = [z for z in q if z["why_tf"]]; keep = [z for z in q if not z["why_tf"] and z["depth_tf"] < .3 and z["after_tf"] < .3]
        tf, sign, y, nn, atr = m["tf"], m["sign"], m["y"], m["n"], m["atr"]; D = Q.d
        r = C["M"].set_index("id").loc[i]; Ev = float(r["入る値段"]); n = int((e5 <= ns(r["入る時刻_utc"][:16])).sum())
        brk = int(np.searchsorted(e5, ns(s))); a = max(brk - 150, 0); P.candles(ax, d, a, n)
        band = 2 * atr; lo, hi = min(float(d.arr["M5"][2][a:n].min()), Ev - band), max(float(d.arr["M5"][1][a:n].max()), Ev + band); pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad)
        pos = np.array([D.n_at(tf, e5[k]) for k in range(a, n)])
        for z, col, ls in [(z, "#1d4ed8", "-") for z in keep] + [(z, "#ea580c", "--") for z in lost]:
            v = sign * (y[z["a"]] + z["slope"] * (pos - z["a"])); v = np.where(pos >= z["a"], v, np.nan); ax.plot(range(n - a), v, color=col, ls=ls, lw=1.4)
        for z in old_lost:
            v = m0["sign"] * (m0["y"][z["a"]] + z["slope"] * (pos - z["a"])); v = np.where(pos >= z["a"], v, np.nan); ax.plot(range(n - a), v, color="#6b7280", ls=":", lw=2.6)
        j0 = int(np.searchsorted(e5, old_t))
        if a <= j0 < n: ax.axvline(j0 - a, color="#6b7280", ls=":", lw=1.2); ax.text(j0 - a, ax.get_ylim()[0], "前の抜けた足", color="#6b7280", fontsize=8.5, ha="right", va="bottom")
        ax.axhline(Ev, color="black", ls="--", lw=.8); ax.text(0, Ev, f"入る値段 {Ev:.3f}", fontsize=8, va="bottom")
        ax.plot([n - a + .8] * 2, [Ev - band, Ev + band], color="#16a34a", lw=7, alpha=.45)
        P.box(ax, d, brk, a, "#b91c1c", "抜け始め")
        head(C, ax, i, f"引ける線が、抜けでもない理由だけで消えて入る値段のそばに残っていないか: 前の答え {x['K20_前']} → 今 {x['K20']}\n"
                       f"{x['K20_理由']}\n青=残った線 {len(keep)} 本、橙の点線=消えた線 {len(lost)} 本、緑の棒=そば(±{100 * band:.1f} pips)\n灰の点線=前の数え方で、そばに消えた線として残っていた {len(old_lost)} 本")
    fig.tight_layout(); P.save(fig, out, "FR6_01.png")


def head(C, ax, i, text):
    r = C["M"].set_index("id").loc[i]; sg = 1 if r["向き"] == "買い" else -1; st = None if r["損切り"] == "" else float(r["損切り"])
    t = f"{r['向き']} 入る {r['入る時刻_utc'][:16].replace('T', ' ')} UTC(実験・観測専用)\n" + text + ("" if st is None else "\n" + PG.headline(sg, float(r["入る値段"]), st, float(r["利確"])))
    ax.set_title(t, fontsize=9.5, loc="left")


if __name__ == "__main__":
    main(sys.argv[1])
