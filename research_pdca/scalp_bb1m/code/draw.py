"""実験。観測専用 / READY通知不可 / 売買未使用。
合図の絵 12 枚(終値の形)。右端 = 判断の足。それより後の足は描かない。結果は描かない。  python -B draw.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                           # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                              # noqa: E402
from PIL import Image                                        # noqa: E402
from signals import NOTE, HERE, TABLES, load, indicators, pd, np   # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "scalp_bb1m"
plt.rcParams["font.family"] = "IPAGothic"
BEFORE, N = 120, 12


def pick(s):
    """終値の形を時刻順に並べ、等間隔に取る。買い・売りを交互(良い物は選ばない)。"""
    s = s[s.break_by == "close"].reset_index(drop=True)
    step = len(s) // N
    out = []
    for j in range(N):
        i = step // 2 + j * step
        side = "buy" if j % 2 == 0 else "sell"
        out.append(s.iloc[i:][s.side.iloc[i:] == side].iloc[0])
    return out


def mark(v):
    return "○" if v else "×"


def draw(d, x, r, k, name, marks=()):
    sg = 1 if r.side == "buy" else -1
    b = k - int(r.bars_break_to_trigger)
    a = k - BEFORE
    i = np.arange(a, k + 1) - a
    o, h, l, c = (d[n].values[a:k + 1] for n in "ohlc")
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    ax = fig.add_axes([.045, .07, .64, .84])
    y = {n: x[n][a:k + 1] for n in ("sma200", "sma20", "u1", "l1", "u2", "l2")}
    ax.fill_between(i, y["l2"], y["u2"], color="#cfe4ff", alpha=.45, lw=0)
    for n, col, w in (("sma200", "orange", 4.5), ("sma20", "red", 1.4), ("u1", "#00b7d4", 1.4), ("l1", "#00b7d4", 1.4),
                      ("u2", "#0b2c8a", 1.6), ("l2", "#0b2c8a", 1.6)):
        ax.plot(i, y[n], color=col, lw=w, zorder=2)
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(i, l, h, colors=col, lw=1, zorder=3)
    ax.bar(i, np.maximum(np.abs(c - o), .0008), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)
    lo = min(l.min(), y["l2"].min(), y["sma200"].min(), r.entry)
    hi = max(h.max(), y["u2"].max(), y["sma200"].max(), r.entry)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad * (2.6 if sg > 0 else 1.2), hi + pad * (1.2 if sg > 0 else 2.6))
    ax.set_xlim(-1, BEFORE + 24)
    ax.axvline(BEFORE + .5, color="gray", lw=1, ls=":")
    ax.text(BEFORE + 1.2, .985, "ここより後は\n描いていない", transform=ax.get_xaxis_transform(), va="top", fontsize=13, color="gray")
    # ② ③ の字は、買いは下・売りは上の決まった場所に置いて、足まで矢印(字どうしが重ならない)
    for j, text, fx, fy in ((b, "② -1σ を下抜けた足" if sg > 0 else "② +1σ を上抜けた足", .50, .10),
                            (k, "③ 合図の足(陽線で確定)" if sg > 0 else "③ 合図の足(陰線で確定)", .68, .035)):
        if j < a:
            continue
        tip = d.l.iat[j] if sg > 0 else d.h.iat[j]
        ax.annotate(text, (j - a, tip), xytext=(fx, fy if sg > 0 else 1 - fy), textcoords="axes fraction", ha="center", va="center", fontsize=15,
                    arrowprops=dict(arrowstyle="->", color="black", lw=1.2), bbox=dict(fc="white", ec="black", pad=2), zorder=6)
    for j, price, text, up in marks:                             # 追加の目印(足の番号, 値段, 字, 上に置くか)
        if j >= a:
            ax.plot(j - a, price, "v" if up else "^", ms=9, color="#5b2a86", zorder=7)
            ax.annotate(text, (j - a, price), xytext=(0, 9 if up else -20), textcoords="offset points", ha="center", fontsize=14,
                        color="#5b2a86", bbox=dict(fc="white", ec="none", alpha=.8, pad=1), zorder=8)
    ax.plot(BEFORE + 1, r.entry, "*", ms=22, color="gold", mec="black", zorder=7)
    stop, tgt = (r.l2, r.u2) if sg > 0 else (r.u2, r.l2)
    for val, color in ((stop, "#8b0000"), (tgt, "#006400")):
        ax.hlines(val, BEFORE - 12, BEFORE + 3, colors=color, lw=2, ls="--", zorder=5)
    # 右端の字は重ならないように上下に分ける
    labels = sorted([(tgt, f"利確1(今の{'+' if sg > 0 else '-'}2σ)\n{tgt:.3f}\n{r.target1_pips:+.1f} pips", "#006400"),
                     (r.entry, f"★入る {r.entry:.3f}\n(次の足の始値)", "black"),
                     (stop, f"損切り(今の{'-' if sg > 0 else '+'}2σ)\n{stop:.3f}\n距離 {r.stop_pips:.1f} pips", "#8b0000")], key=lambda t: t[0])
    y0, y1 = ax.get_ylim()
    gap = (y1 - y0) * .095
    pos = [t[0] for t in labels]
    pos[1] = max(pos[1], pos[0] + gap)
    pos[2] = max(pos[2], pos[1] + gap)
    for p, (val, text, color) in zip(pos, labels):
        ax.annotate(text, (BEFORE + 3 if val != r.entry else BEFORE + 1.8, val), xytext=(BEFORE + 6, p), textcoords="data", fontsize=13, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=1), bbox=dict(fc="white", ec=color, pad=2), zorder=8)
    ticks = list(range(0, BEFORE + 1, 20))
    ax.set_xticks(ticks)
    ax.set_xticklabels([(d.t.iat[a + t] + pd.Timedelta(hours=9)).strftime("%m/%d %H:%M") for t in ticks], fontsize=12)
    ax.tick_params(axis="y", labelsize=12)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.grid(alpha=.25)
    side = "買い" if sg > 0 else "売り"
    fig.text(.008, .965, f"{name}  {side}  ドル円 1分足  {r.trigger_jst[:16]}(日本時間・合図の足)", fontsize=25, fontweight="bold")
    fig.text(.008, .928, NOTE + "  /  太いオレンジ=200SMA  赤=20SMA  水色=±1σ  紺=±2σ", fontsize=16)
    # 条件は足の値から確かめ直す
    cl, op = d.c.values, d.o.values
    inner, outer = (x["l1"], x["l2"]) if sg > 0 else (x["u1"], x["u2"])
    q4 = sg * (outer[k] - x["sma200"][k]) > 0
    q6 = bool(np.any(sg * (cl[b:k] - inner[b:k]) < 0))
    q7 = sg * (cl[k - 1] - inner[k - 1]) <= 0 and sg * (cl[k] - inner[k]) > 0
    q8 = sg * (cl[k] - op[k]) > 0
    band, one, up, dn, candle = ("-2σ", "-1σ", "上", "下", "陽線") if sg > 0 else ("+2σ", "+1σ", "下", "上", "陰線")
    diff = f"-2σ − 200SMA" if sg > 0 else "200SMA − +2σ"
    rows = [("条件(資料)", None),
            (f"{mark(q4)} {'S04' if sg > 0 else 'S05'} ①ふるい:バンド全体が 200SMA の{up}", q4),
            (f"    {diff} = {r.filter_pips:+.1f} pips", None),
            (f"    下抜け〜合図の足も 200SMA の{up}:{r.candles_above}(記録だけ)" if sg > 0 else
             f"    上抜け〜合図の足も 200SMA の{up}:{r.candles_above}(記録だけ)", None),
            (f"{mark(q6)} {'S06' if sg > 0 else 'S09'} ②終値で {one} を{dn}抜けた", q6),
            (f"{mark(q7)} {'S07' if sg > 0 else 'S09'} ③その後 終値で {one} を{up}抜けた", q7),
            (f"{mark(q8)} {'S08' if sg > 0 else 'S09'} 抜けた足が{candle}で確定", q8),
            ("", None), ("記録", None),
            (f"下抜けから合図まで:{int(r.bars_break_to_trigger)} 本" if sg > 0 else f"上抜けから合図まで:{int(r.bars_break_to_trigger)} 本", None),
            (f"下抜けの数え方:終値(break_by={r.break_by})" if sg > 0 else f"上抜けの数え方:終値(break_by={r.break_by})", None),
            (f"入る値段:{r.entry:.3f}({'ask' if sg > 0 else 'bid'})", None),
            (f"スプレッド:{r.spread_pips:.1f} pips", None),
            (f"損切り({band})まで:{r.stop_pips:.1f} pips", None),
            (f"利確1({'+2σ' if sg > 0 else '-2σ'})まで:{r.target1_pips:+.1f} pips", None),
            (f"時間帯:{r.session}", None),
            (f"指標の前後60分:{r.news_60m} {r.news_types if isinstance(r.news_types, str) else ''}", None),
            (f"前の合図から10本以内:{r.overlaps_prev}", None),
            ("", None), ("線は合図の足で確定した値。", None), ("結果(勝ち負け)は計算していない。", None)]
    yy = .87
    for text, ok in rows:
        head = text in ("条件(資料)", "記録")
        fig.text(.7, yy, text, fontsize=19 if head else 16.5, fontweight="bold" if head else "normal",
                 color="black" if ok is None else ("#006400" if ok else "#b00000"))
        yy -= .038
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)
    return all((q4, q6, q7, q8))


def sheet(names, out, head="(絵の右端 = 判断の足)", h=506):
    ims = [Image.open(OUT / f"{n}.png").convert("RGB") for n in names]
    w = 900
    im = Image.new("RGB", (w * 2, h * 3 + 50), "white")
    for i, a in enumerate(ims):
        im.paste(a.resize((w, h), Image.LANCZOS), (w * (i % 2), 50 + h * (i // 2)))
    fig = plt.figure(figsize=(18, .5), dpi=100)
    fig.text(.005, .25, f"{out}  {NOTE}  {head}", fontsize=20)
    fig.canvas.draw()
    im.paste(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()), (0, 0))
    plt.close(fig)
    im.save(OUT / f"{out}.png")


def main():
    d = load()
    x = indicators(d)
    s = pd.read_csv(TABLES / "signals.csv", comment="#")
    s["news_types"] = s.news_types.fillna("")
    index = pd.Series(np.arange(len(d)), index=d.t)
    OUT.mkdir(parents=True, exist_ok=True)
    names = []
    for n, r in enumerate(pick(s), 1):
        name = f"S{n:02d}"
        ok = draw(d, x, r, int(index[pd.Timestamp(r.trigger_utc)]), name)
        names.append(name)
        print(name, r.id, r.side, r.trigger_jst, "conditions", ok, r.stop_pips, r.target1_pips, r.filter_pips)
    sheet(names[:6], "contact_s_01")
    sheet(names[6:], "contact_s_02")


if __name__ == "__main__":
    main()
