"""実験。観測専用 / READY通知不可 / 売買未使用。
出方の点検(成績ではない)の絵 12 枚。S01-S12 と重ならない合図。合計・勝ち数は出さない。  python -B draw_exits.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                              # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                 # noqa: E402
from draw import OUT, BEFORE, sheet, pick                      # noqa: E402
from look import signals, pick_x                               # noqa: E402
from exits import load, one_trade                              # noqa: E402
from signals import NOTE, indicators, write, pd, np            # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
TITLE = "出方の点検(成績ではない)"


def reason_text(reason, sg):
    s, t, one = ("-2σ", "+2σ", "+1σ") if sg > 0 else ("+2σ", "-2σ", "-1σ")
    back = "下" if sg > 0 else "上"
    return {"S12": f"S12 損切り:{s} にタッチ", "S12_gap": f"S12 損切り:始値がもう {s} の向こう(始値で出る)",
            "S10": f"S10 利確1:{t} にタッチ", "S10_gap": f"S10 利確1:始値がもう {t} の向こう(始値で出る)",
            "S11": f"S11 利確2:終値が {one} の{back}に戻った次の足の始値", "S13": "S13 緊急:窓を開けて 200SMA の逆側(始値で出る)",
            "weekend_gap": "週末・欠けの前の足の終値で出る", "data_end": "データの終わり(終値)",
            "skipped_past_target": "見送り:入る値段がもう利確1の線の向こう"}[reason]


def draw(d, x, r, k, res, name):
    sg = 1 if r.side == "buy" else -1
    e, ex = res["entry_i"], res["exit_i"]
    b = k - int(r.bars_break_to_trigger)
    a = k - BEFORE
    z = min(len(d) - 1, (ex if ex is not None else e) + 10)
    n = z - a + 1
    i = np.arange(n)
    o, h, l, c = (d[v].values[a:z + 1] for v in "ohlc")
    y = {v: x[v][a:z + 1] for v in ("sma200", "sma20", "u1", "l1", "u2", "l2")}
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    ax = fig.add_axes([.045, .07, .64, .83])
    ax.fill_between(i, y["l2"], y["u2"], color="#cfe4ff", alpha=.45, lw=0)
    for v, col, w in (("sma200", "orange", 4.5), ("sma20", "red", 1.4), ("u1", "#00b7d4", 1.4), ("l1", "#00b7d4", 1.4),
                      ("u2", "#0b2c8a", 1.6), ("l2", "#0b2c8a", 1.6)):
        ax.plot(i, y[v], color=col, lw=w, zorder=2)
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(i, l, h, colors=col, lw=1, zorder=3)
    ax.bar(i, np.maximum(np.abs(c - o), .0008), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)
    marks = [res["entry"]] + ([res["price"]] if ex is not None else [])
    lo, hi = min(l.min(), y["l2"].min(), y["sma200"].min(), *marks), max(h.max(), y["u2"].max(), y["sma200"].max(), *marks)
    pad = (hi - lo) * .2
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n + 1)
    ax.axvline(k - a + .5, color="gray", lw=1, ls=":")
    last = ex if ex is not None else k
    ax.axvspan(last - a + .5, n + 1, color="gray", alpha=.12, lw=0)

    def note(j, price, text, fx, fy, color="black"):
        ax.annotate(text, (j - a, price), xytext=(fx, fy if sg > 0 else 1 - fy), textcoords="axes fraction", ha="center", va="center",
                    fontsize=14, color=color, arrowprops=dict(arrowstyle="->", color=color, lw=1.1),
                    bbox=dict(fc="white", ec=color, pad=2), zorder=8)

    tip = d.l if sg > 0 else d.h
    note(b, tip.iat[b], "② 抜けた足", .30, .09)
    note(k, tip.iat[k], "③ 合図の足", .48, .035)
    ax.plot(e - a, res["entry"], "*", ms=22, color="gold", mec="black", zorder=7)
    stop, tgt = (r.l2, r.u2) if sg > 0 else (r.u2, r.l2)
    for val, color, text in ((stop, "#8b0000", "入る時の損切りの線"), (tgt, "#006400", "入る時の利確1の線")):
        ax.hlines(val, k - a - 14, e - a + 2, colors=color, lw=1.8, ls="--", zorder=5)
        ax.text(k - a - 15, val, f"{text} {val:.3f}", ha="right", va="center", fontsize=12, color=color,
                bbox=dict(fc="white", ec="none", alpha=.8, pad=1), zorder=6)
    for key, text, fx in (("armed_i", "終値が1σの外で確定(S11 の準備)", .42), ("back_i", "終値が1σの内に戻った", .66)):
        j = res[key]
        if j is not None and res["reason"] == "S11":
            note(j, d.c.iat[j], text, fx, .80, "#5b2a86")
    if ex is not None:
        ax.plot(ex - a, res["price"], "X", ms=17, color="magenta", mec="black", zorder=9)
        if res["line"] is not None:
            ax.hlines(res["line"], ex - a - 3, ex - a + 3, colors="magenta", lw=2.5, zorder=8)
        line = "" if res["line"] is None else f"\n使った線の値 {res['line']:.3f}"
        note(ex, res["price"], f"× {reason_text(res['reason'], sg)}\n出た値段 {res['price']:.3f}{line}", .68, .93, "#a000a0")
    else:
        note(e, res["entry"], reason_text(res["reason"], sg), .68, .93, "#a000a0")
    step = max(1, n // 6)
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks)
    ax.set_xticklabels([(d.t.iat[a + t] + pd.Timedelta(hours=9)).strftime("%m/%d %H:%M") for t in ticks], fontsize=12)
    ax.tick_params(axis="y", labelsize=12)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.grid(alpha=.25)
    side = "買い" if sg > 0 else "売り"
    fig.text(.008, .962, f"{name}  {TITLE}  {side}  ドル円 1分足  {r.trigger_jst[:16]}(日本時間・合図の足)", fontsize=24)
    fig.text(.008, .925, NOTE + "  /  太いオレンジ=200SMA  赤=20SMA  水色=±1σ  紺=±2σ  ★=入る  ×=出る  灰色=出た後(10本)", fontsize=15)
    jst = lambda j: (d.t.iat[j] + pd.Timedelta(hours=9)).strftime("%H:%M")
    rows = ["この 1 回の中身",
            f"入る:{jst(e)} の始値 {res['entry']:.3f}({'ask' if sg > 0 else 'bid'})"]
    if ex is None:
        rows += [f"利確1の線(合図の足)  {tgt:.3f}", "入らない(skipped_past_target)"]
    else:
        rows += [f"出る:{jst(ex)} の足 {res['price']:.3f}({'bid' if sg > 0 else 'ask'})",
                 f"理由の記号:{res['reason']}", f"入った足から {ex - e} 本後",
                 f"使った線の値:{'—' if res['line'] is None else format(res['line'], '.3f')}",
                 "", "この 1 回の pips(足し上げない)", f"  スプレッド込み + 0.5:{res['pips_cost']:+.1f}",
                 f"  追加の 0.5 なし:{res['pips_no_extra']:+.1f}"]
    rows += ["", "決まり",
             "タッチは 1 本前に確定した線の値で見る", "同じ足で両方なら損切りが先",
             "S11・S13 は始値で出る", "ローソク足は bid。" + ("" if sg > 0 else "売りの出は ask"),
             ("" if sg > 0 else "(× がスプレッド分ずれて見える)")]
    for j, text in enumerate(rows):
        fig.text(.7, .87 - .038 * j, text, fontsize=19 if text in ("この 1 回の中身", "決まり") else 16)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def main():
    s = signals()
    chosen = pick_x(s)
    assert not {r.id for r in chosen} & {r.id for r in pick(s)}
    d = load()
    x = indicators(d)
    index = pd.Series(np.arange(len(d)), index=d.t)
    names, table = [], []
    for num, r in enumerate(chosen, 1):
        name = f"X{num:02d}"
        k = int(index[pd.Timestamp(r.trigger_utc)])
        res = one_trade(d, x, k, r.side)
        draw(d, x, r, k, res, name)
        names.append(name)
        jst = lambda j: None if j is None else str(d.t.iat[j] + pd.Timedelta(hours=9))
        table.append(dict(picture=name, id=r.id, side=r.side, trigger_jst=r.trigger_jst, entry_jst=jst(res["entry_i"]),
                          entry=res["entry"], exit_jst=jst(res["exit_i"]), exit_price=res["price"], line=res["line"],
                          reason=res["reason"], pips_cost=res["pips_cost"], pips_no_extra=res["pips_no_extra"]))
        print(name, r.id, r.side, res["reason"], "bars", None if res["exit_i"] is None else res["exit_i"] - res["entry_i"])
    write(pd.DataFrame(table), "exit_check.csv")
    sheet(names[:6], "contact_x_01", TITLE)
    sheet(names[6:], "contact_x_02", TITLE)


if __name__ == "__main__":
    main()
