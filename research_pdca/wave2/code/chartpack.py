"""30 real detections for the owner (seed 20261223, TRAIN period only, half wins / half losses, across pairs and
pattern classes) -> docs/research/waveform_v2_check/. Detector: E; detector B fills any class E cannot."""
import numpy as np
import pandas as pd

import chartlib
import skeleton
import trade
import w2data

DOC = w2data.ROOT / "docs" / "research" / "waveform_v2_check"
JA = {"double_top": "ダブルトップ", "double_bottom": "ダブルボトム", "head_and_shoulders": "三尊",
      "inverse_head_and_shoulders": "逆三尊", "triangle_asc": "上昇三角形", "triangle_desc": "下降三角形",
      "triangle_sym": "対称三角形"}
REASON = {"stop": "損切り", "target": "目標到達", "time": "時間切れ", "week_end": "週末決済", "data_end": "データ末尾"}


def candidates():
    tr = pd.read_pickle(trade.CACHE / "trades_TRAIN.pkl")
    q = tr[(tr.tf == "H1") & (tr.group == "real") & (tr.target_kind == "wave") & (tr.entry_kind == "E1")
           & tr.det.isin(["E", "B"])]
    e = q[q.det == "E"].drop_duplicates(["pair", "signal_close", "side"])
    b = q[q.det == "B"].drop_duplicates(["pair", "signal_close", "side"])
    used = set(zip(e.pair, e.signal_close, e.side))
    b = b[[k not in used for k in zip(b.pair, b.signal_close, b.side)]]
    return e, b


def choose(rng, pool, n, taken):
    """Round-robin over (family, pair), preferring classes not used yet."""
    out = []
    pool = pool.iloc[rng.permutation(len(pool))]
    groups = {k: list(g.index) for k, g in pool.groupby(["family", "pair"])}
    while len(out) < n and any(groups.values()):
        keys = sorted((k for k in groups if groups[k]), key=lambda k: (taken.get(("f", k[0]), 0),
                                                                       taken.get(("p", k[1]), 0), rng.random()))
        k = keys[0]
        out.append(pool.loc[groups[k].pop()])
        taken[("f", k[0])] = taken.get(("f", k[0]), 0) + 1
        taken[("p", k[1])] = taken.get(("p", k[1]), 0) + 1
    return out


def draw(no, r, cache):
    pair = r.pair
    if pair not in cache:
        b, _, ev = trade.events_for(pair, "H1", "TRAIN")
        cache[pair] = (b, ev, skeleton.compute(b))
    b, ev, ws = cache[pair]
    e = ev[r.det][int(r.eid)]
    sec = w2data.TF_SEC["H1"]
    i_in = int(np.searchsorted(b.t, r.entry_time.timestamp(), "right")) - 1
    i_out = int(np.searchsorted(b.t, r.exit_time.timestamp(), "right")) - 1
    first = e.span()[0]
    w = max(20, e.width)
    a, z = first - int(1.5 * w), max(i_out + 12, i_in + 30)
    fig, ax = chartlib.plt.subplots(figsize=(15, 8), dpi=80)
    a, z = chartlib.candles(ax, b, a, z)
    seq = [p for p in skeleton.pivot_seq(ws, max(e.level, 0)) if a <= p.i < z and p.conf_i <= e.t_broken]
    ax.plot([p.i for p in seq], [p.price for p in seq], color="#999999", lw=.8, alpha=.8, label="骨格 (確定した山谷)")
    chartlib.shape(ax, b, e, a, z, levels=False)
    ax.axvspan(i_in - .5, z, color="#888888", alpha=.13)
    ax.annotate("この影の部分は判定した時点では見えていない未来", (i_in, ax.get_ylim()[1]), xytext=(5, -14),
                textcoords="offset points", fontsize=10)
    for price, col, name in ((r.entry, "#000000", "入った値段"), (r.stop, "#b2182b", "損切り"),
                             (r.target, "#1b7837", "目標")):
        ax.hlines(price, i_in, z - 1, colors=col, lw=1.3, linestyles="-" if col == "#000000" else "--", label=name)
    ax.scatter([i_in], [r.entry], marker="^" if r.side > 0 else "v", s=130, color="black", zorder=5)
    ax.scatter([i_out], [r.exit_price], marker="X", s=130, color="#7b3294", zorder=5, label="決済")
    ticks = np.linspace(a, z - 1, 8).astype(int)
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(pd.Timestamp(int(b.t[i]), unit="s"))[:13] + "時" for i in ticks], fontsize=8)
    win = "勝ち" if r.R > 0 else "負け"
    ax.set_title(f"No.{no:02d}  {pair} 1時間足  {JA[r.family]}  {'買い' if r.side > 0 else '売り'}  "
                 f"結果: {win} {r.R:+.2f}R ({REASON.get(r.exit_reason, r.exit_reason)})  "
                 f"検出器 {r.det}  {str(pd.Timestamp(int(b.t[e.t_broken]) + sec, unit='s'))[:16]} UTC", fontsize=12)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(DOC / f"{no:02d}.png")
    chartlib.plt.close(fig)


def main():
    rng = np.random.default_rng(w2data.SEED)
    e, b = candidates()
    DOC.mkdir(parents=True, exist_ok=True)
    taken, picks = {}, []
    for win in (True, False):
        got = choose(rng, e[(e.R > 0) == win], 15, taken)
        if len(got) < 15:
            got += choose(rng, b[(b.R > 0) == win], 15 - len(got), taken)
        picks += got
    picks = [picks[i] for i in rng.permutation(len(picks))]
    cache, lines = {}, []
    for no, r in enumerate(picks, 1):
        draw(no, r, cache)
        lines.append(f"## No.{no:02d}  {r.pair} {JA[r.family]}\n\n![{no:02d}]({no:02d}.png)\n\n"
                     "自分でも同じ形と認めるか: はい / いいえ / 微妙\n\nメモ:\n")
    n_e = sum(r.det == "E" for r in picks)
    head = ("# 波形認識 (作り直し版) の目視確認\n\n"
            f"実データの検出 {len(picks)} 件です (2022〜2023年、1時間足、勝ち負け半数ずつ、乱数で抽出)。"
            f"合議の検出器 E が {n_e} 件、件数が足りない分を幾何ルールの検出器 B が {len(picks) - n_e} 件。\n"
            "各画像の下の「はい / いいえ / 微妙」に印を付けてください。勝ち負けは無視して、**形だけ**で判断してください。\n\n"
            "絵の見方: 青い折れ線と文字 = 装置が形の部品と認識した場所 (T1/T2=山または底、NL=ネック、LS/H/RS=肩と頭)。"
            "黒い破線 = ネックライン。灰色の影 = 入った後の未来。▲▼ = 入った場所、X = 決済。\n\n"
            "注意: この30件は「装置が何を形と呼んだか」を見るためのもので、勝率の見本ではありません "
            "(勝ちと負けを同数にそろえています)。\n\n")
    (DOC / "README.md").write_text(head + "\n".join(lines))
    pd.DataFrame(picks)[["pair", "family", "det", "signal_close", "side", "R", "exit_reason"]].to_csv(
        DOC / "list.csv", index=False)
    print("chartpack:", len(picks), "from E", n_e)


if __name__ == "__main__":
    main()
