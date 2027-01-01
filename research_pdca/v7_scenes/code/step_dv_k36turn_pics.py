"""実験。観測専用 / READY通知不可 / 売買未使用。手順DV-K36: K36_turn の絵 DV3_K36_<id>.png。帯への1回の出入りを薄い枠で囲み、数えた回は番号、数えない回は × と理由。
同じ名前は書き換えない。足は入る時刻まで。勝ち負けは読まない。python -B step_dv_k36turn_pics.py 固定 | 違う | id..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


P = _load("dvp3", "step_dv_pics.py"); N = _load("dvt3", "step_dv_k36turn.py")
np, pd, plt = P.np, P.pd, P.plt
FIX = "X0986 R2390 R0389 X5015 X3900 X4057 X4144".split()


def draw(ctx, i):
    d = ctx.d; sg = ctx.sg(i); res = sg > 0; T = P.NS(ctx.X.loc[i]["入る時刻_utc"]); o, V = N.turned(d, T, sg)
    rp = o["rp"]; v = rp["v6"]; lo, hi = rp["lo"], rp["hi"]; bi, kr = v["bi"], v["kr"]
    if o["again"] is not None: bi, kr = o["again"]["bi"], o["again"]["kr"]
    ans = N.K.table_word(o["kept"]); n = d.n_at("H1", T); _o, h, l, c = d.arr["H1"]; good = [x for x in V if x["ok"]]
    first = [x["a"] for x in good[-3:]] + [x["a"] for x in V[-7:]] + [n - 120]
    a = max(min(first) - 6, n - 220, 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .76]); P.candles(ax, d, "H1", a, n, 10, extra=16)
    ax.axhspan(lo, hi, color="#90caf9", alpha=.35, zorder=0); ax.text(n - a + .3, (lo + hi) / 2, f"帯 {lo:.3f}〜{hi:.3f}", fontsize=10, va="center", color="#1565c0")
    y0, y1 = ax.get_ylim(); ax.set_ylim(y0 - (y1 - y0) * .25, y1 + (y1 - y0) * .25); span = y1 - y0; num = 0; last = [-99, -99]; lv = 0
    before_win = sum(x["ok"] for x in V if x["b"] < a)
    for x in V:
        if x["b"] < a: continue
        s, e = max(x["a"], a), x["b"]; top, bot = float(h[s:e + 1].max()), float(l[s:e + 1].min())
        col = "#1565c0" if x["ok"] else "#555555"
        ax.add_patch(plt.Rectangle((s - a - .5, bot - span * .012), e - s + 1, top - bot + span * .024, fill=False, ec=col, lw=1.1 if x["ok"] else .7, ls="-" if x["ok"] else ":", zorder=4))
        if x["ok"]: num += 1; text = str(before_win + num)
        else: text = "×" + dict(通り抜けた="通", 来た側が逆="逆", 決まっていない="未")[x["why"]]
        mid = (s + e) / 2 - a
        lv = (lv + 1) % 3 if mid - last[0] < 6 else 0
        last = [mid, lv]
        yy = (top + span * (.025 + .05 * lv)) if res else (bot - span * (.025 + .05 * lv))
        ax.text(mid, yy, text, ha="center", va="bottom" if res else "top", fontsize=11 if x["ok"] else 9, color=col, zorder=6, bbox=dict(fc="white", ec=col if x["ok"] else "none", lw=.7, alpha=.85, pad=1))
    mark = lambda k, text, col, fx, fy: ax.annotate(text, (k - a, float((h if res else l)[k])), (fx, fy), textcoords="axes fraction", ha="center", va="center", fontsize=9.5, color=col, zorder=6,
                                                     arrowprops=dict(arrowstyle="->", color=col, lw=.8), bbox=dict(fc="white", ec=col, lw=.7, pad=2))
    if bi is not None and a <= bi < n: mark(bi, f"強く抜けた\n{P.jst(d.end['H1'][bi])} の1時間足", "#c62828", min(max((bi - a) / (n - a + 17), .1), .6), .94 if res else .06)
    if kr is not None and a <= kr < n: mark(kr, f"戻って{'支え' if res else '抑え'}になった\n{P.jst(d.end['H1'][kr])}", "#2e7d32", .9, .06 if res else .94)
    else: ax.text(.9, .08 if res else .92, "抜けた後に戻って\n止まった所はまだ無い", transform=ax.transAxes, ha="center", fontsize=10, color="#6d4c41", bbox=dict(fc="white", ec="#6d4c41", pad=3))
    ax.set_xlim(-1, n - a + 16)
    ax.set_title(f"1時間足。青の帯=前に{'上値' if res else '下値'}を抑えていた所。枠=帯への1回の出入り。数字=押し返された回。×通=通り抜けた、×逆=来た側が逆、×未=抜けの前に決まっていない", fontsize=10.5)
    side = "下" if res else "上"; k = len(good)
    if k < 2: reason = f"{side}から来て{side}へ押し返された回が {k}回で、2回に足りない"
    elif ans == "×": reason = f"押し返された回は {k}回あるが、ほかの決まり(抜け・戻り・抜け返し)で ×"
    else: reason = f"{side}から来て{side}へ押し返された回が {k}回(2回以上)、強く抜けた" + (f"後、帯に戻って{'支え' if res else '抑え'}になった" if ans == "○" else "が、戻って止まった形はまだ無い")
    P.head(fig, ctx, i, "K36_turn", ans, T, reason)
    why = {w: sum(x["why"] == w for x in V) for w in ("通り抜けた", "来た側が逆", "決まっていない")}
    fig.text(.01, .89, f"帯への出入り {len(V)}回:押し返された {k}(うち絵の左の外 {before_win})・通り抜けた {why['通り抜けた']}・来た側が逆 {why['来た側が逆']}・決まっていない {why['決まっていない']}。帯の幅 {100 * (hi - lo):.1f}pips(1時間足ATRの {(hi - lo) / v['atr1']:.2f}本分)", fontsize=10.5)
    name = P.OUT / f"DV3_K36_{i}.png"; m = 1
    while name.exists():
        m += 1; name = P.OUT / f"DV3_K36_{i}_v{m}.png"
    from PIL import Image
    fig.savefig(name, dpi=85); plt.close(fig)
    if name.stat().st_size > 300_000: Image.open(name).convert("RGB").quantize(128).save(name, optimize=True)
    print(name.name, name.stat().st_size, ans, f"{k}/{len(V)}", flush=True)


def main():
    ctx = P.Ctx(); ids = []
    for a in sys.argv[1:]:
        if a == "固定": ids += FIX
        elif a == "違う":
            R = N.M.rd("step_dv_k36turn.csv.gz"); q = R[(R.K36_held != R.K36_turn) & (R.reason_turn == "")]
            pool = sorted(i for i in q.id if i not in ctx.used and i not in FIX and i in ctx.side.index and i in ctx.X.index and not i.startswith("BL"))
            ids += [pool[k] for k in np.random.RandomState(P.SEED + 38).permutation(len(pool))[:3]]
        else: ids.append(a)
    for i in ids: draw(ctx, i)


if __name__ == "__main__":
    main()
