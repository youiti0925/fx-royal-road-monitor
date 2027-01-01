"""実験。観測専用 / READY通知不可 / 売買未使用。手順DV-K36(3): K36_held の絵。○のまま 3・○→× 3。docs/research/v7_scenes/step_dv/DV2_K36_<id>.png。
同じ名前があれば書かない(_v2 にする)。足は入る時刻まで。勝ち負けは読まない。python -B step_dv_k36held_pics.py ○ | ×"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.modules["dvp"] = P = importlib.util.module_from_spec(importlib.util.spec_from_file_location("dvp", H / "step_dv_pics.py")); P.__spec__ = None
importlib.util.spec_from_file_location("dvp", H / "step_dv_pics.py").loader.exec_module(P)
sp = importlib.util.spec_from_file_location("dvk", H / "step_dv_k36held.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
np, pd, plt = P.np, P.pd, P.plt


def draw(ctx, i, ans, o, T):
    d = ctx.d; sg = ctx.sg(i); res = sg > 0; rp = o["rp"]; v = rp["v6"]; lo, hi = rp["lo"], rp["hi"]; bi, kr = v["bi"], v["kr"]
    n = d.n_at("H1", T); _o, h, l, c = d.arr["H1"]; Px = h if res else l
    ok = o["ok"][-3:]; out = [k for k in o["now"] if k not in o["ok"]]
    a = max(min([k - 12 for k in ok + out[-4:]] + [n - 120]), 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .73]); P.candles(ax, d, "H1", a, n, 10, extra=16)
    ax.axhspan(lo, hi, color="#90caf9", alpha=.4, zorder=0); ax.text(n - a + .3, (lo + hi) / 2, f"帯 {lo:.3f}〜{hi:.3f}", fontsize=10, va="center", color="#1565c0")
    y0, y1 = ax.get_ylim(); ax.set_ylim(y0 - (y1 - y0) * .22, y1 + (y1 - y0) * .25); step = (y1 - y0) * .035
    for k in out:
        if k >= a: ax.plot(k - a, float(Px[k]) + (step if res else -step), "x", color="#333333", ms=7, mew=1.1, zorder=5)
    ev = [(k, f"{'①②③'[no]}押し返された {float(Px[k]):.3f}\n{P.jst(d.end['H1'][k])}", "#1565c0") for no, k in enumerate(ok)]
    if bi is not None and bi < n: ev.append((bi, f"強く抜けた\n{P.jst(v['brk_t'])}", "#c62828"))
    for no, (k, t, col) in enumerate(sorted(ev)):
        ax.annotate(t, (k - a, float(Px[k])), (.16 + .21 * no, .93 if res else .07), textcoords="axes fraction", ha="center", va="center", fontsize=9, color=col, zorder=6,
                    arrowprops=dict(arrowstyle="->", color=col, lw=.8), bbox=dict(fc="white", ec=col, lw=.7, pad=2))
    y0, y1 = ax.get_ylim()
    if kr is None: ax.text(n - a + .3, y0 + (y1 - y0) * (.2 if res else .8), "抜けた後に戻って\n止まった所はまだ無い", fontsize=10.5, color="#6d4c41", bbox=dict(fc="white", ec="#6d4c41", pad=3))
    elif a <= kr: P.note(ax, kr - a, float((l if res else h)[kr]), f"戻って{'支え' if res else '抑え'}になった\n{P.jst(d.end['H1'][kr])}", not res, "#2e7d32", 40)
    ax.set_xlim(-1, n - a + 28)
    ax.set_title(f"1時間足。青の帯=前に{'上値' if res else '下値'}を抑えていた所。①②③=下の決まりで数えた足(直近3つ)。小さい×=前は数えたが外した足", fontsize=11)
    from_, to = ("下", "上") if res else ("上", "下")
    why = []
    for k in out[-4:]:
        w = []
        if not (c[k - 1] < lo - M.EPS if res else c[k - 1] > hi + M.EPS): w.append(f"{from_}から来ていない")
        if k + 1 >= n: w.append("次の足が未確定")
        elif not (c[k + 1] < lo - M.EPS if res else c[k + 1] > hi + M.EPS): w.append(f"次の足が帯の{from_}で終わらない")
        why.append(f"{P.jst(d.end['H1'][k])} {'・'.join(w)}")
    num = len(o["ok"])
    reason = (f"下から来て押し返された足が {num}回(2回以上)、強く抜けた後、帯に戻って{'支え' if res else '抑え'}になった" if ans == "○"
              else f"{from_}から来て押し返された足が {num}回だけで、2回に足りない(前の数え方では {len(o['now'])}回)")
    if not res: reason = reason.replace("下から来て", "上から来て")
    P.head(fig, ctx, i, "K36_held", ans, T, reason)
    diff = f"数えた直近2点 {float(Px[ok[-2]]):.3f} と {float(Px[ok[-1]]):.3f} の差 {100 * abs(float(Px[ok[-1]] - Px[ok[-2]])):.1f}pips" if len(ok) >= 2 else "数えた点が2つ無い"
    fig.text(.01, .893, f"数える決まり:前の1時間足も次の1時間足も、終値が帯の{from_}。 帯の幅 {100 * (hi - lo):.1f}pips(1時間足ATRの {(hi - lo) / v['atr1']:.2f}本分)。{diff}", fontsize=10.5)
    fig.text(.01, .868, f"外した足(新しい方から最大4つを表示、全部で{len(out)}):" + ("なし" if not out else " / ".join(why)), fontsize=9)
    name = P.OUT / f"DV2_K36_{i}.png"; k = 1
    while name.exists():
        k += 1; name = P.OUT / f"DV2_K36_{i}_v{k}.png"
    from PIL import Image
    fig.savefig(name, dpi=85); plt.close(fig)
    if name.stat().st_size > 300_000: Image.open(name).convert("RGB").quantize(128).save(name, optimize=True)
    print(name.name, name.stat().st_size, "外した", len(out), flush=True)


def main():
    ctx = P.Ctx(); R = M.rd("step_dv_k36held.csv.gz").set_index("id")
    for ans in sys.argv[1:]:
        q = R[(R.K36_kept == "○") & (R.K36_held == ans) & (R.reason == "")]
        ids = sorted(i for i in q.index if i not in ctx.used and i in ctx.side.index and i in ctx.X.index and not i.startswith("BL"))
        ids = [ids[k] for k in np.random.RandomState(P.SEED + (36 if ans == "○" else 37)).permutation(len(ids))]
        done = 0; seen = []
        for i in ids:
            T = P.NS(ctx.X.loc[i]["入る時刻_utc"]); o = M.held(ctx.d, T, ctx.sg(i)); n = ctx.d.n_at("H1", T)
            ks = o["ok"][-3:] + o["now"][-4:]; bi, kr = o["rp"]["v6"]["bi"], o["rp"]["v6"]["kr"]
            # 絵に入る長さで、同じ帯・同じ抜けを2枚出さない
            if not ks or n - min(ks) > 220 or bi is None or bi >= n or (kr is not None and kr >= n) or (o["rp"]["lo"], bi) in seen: continue
            seen.append((o["rp"]["lo"], bi)); draw(ctx, i, ans, o, T); done += 1
            if done == 3: break


if __name__ == "__main__":
    main()
