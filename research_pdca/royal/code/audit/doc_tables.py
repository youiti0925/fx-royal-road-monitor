"""Markdown fragments for docs/research/royal_road_grounds.md (judge's own numbers)."""
from judge import *
PER["ALL"] = pd.period_range("2022-01", "2026-12", freq="M")
DRAW["ALL"] = np.random.default_rng(3).integers(0, 60, (NB, 60))
JP = {"TRAIN": "発見用", "TEST": "検証用", "LATE": "最近"}
NAMES = [("G1_h4", "with", "G1 4時間足のダウ（高値・安値とも切り上げ／切り下げ）が同じ向き"),
         ("G1_d1", "with", "G1 日足のダウが同じ向き"),
         ("G1_both", "with", "G1 4時間足と日足のダウが両方とも同じ向き"),
         ("G2", "with", "G2 移動平均3条件すべて同じ向き（20本線の上・75本線の上・20本線が上向き）"),
         ("G2_sma20", "with", "G2 4時間足20本線より順方向側"),
         ("G2_sma75", "with", "G2 4時間足75本線より順方向側"),
         ("G2_slope", "with", "G2 4時間足20本線の傾きが同じ向き"),
         ("G3_broke", "yes", "G3 みんなが見る線も同時に抜けた"),
         ("G3_room", "room", "G3 次の水平線まで1R以上の余地がある"),
         ("G4_line", "supports", "G4 きれいな斜め線が味方している"),
         ("G4_broke", "yes", "G4 逆向きの斜め線も同時に抜けた"),
         ("G5", "with", "G5 完成した形（ダブルトップ・三尊など）が同じ向き"),
         ("G8_round", "clear", "G8 行く手10pips以内にキリ番（00/50）が無い"),
         ("G8_event", "no", "G8 4時間以内に重要指標が無い（2024年3月以降のみ）"),
         ("G8", "clear", "G8 キリ番も指標も無い")]
def c(s):
    return "0回" if s is None else f"{s['n']}回 {s['wr']:.1f}% / {s['be']:.1f}% {s['r']:+.3f}R"
out = []
for rule, rn in (("original", "元のルール"), ("frozen", "固定ルール")):
    t = T[T.rule == rule]
    for per in ("TRAIN", "TEST", "LATE"):
        out.append(f"\n**{rn}・{JP[per]}**\n\n| 根拠 | 根拠あり（回数 勝率/損益分岐 平均R） | 根拠なし（同） | 差（あり−なし）[誤差の幅] | あり が上の通貨ペア |\n|---|---|---|---|---|")
        for col, a, nm in NAMES:
            x = t[t.period == per]
            if col == "G8_event":
                x = x[x[col] != "unknown"]
            A, B = x[x[col] == a], x[x[col] != a]
            d = d2(A, B, per)
            o = signs(t, col, a, "rest", None)[per]
            out.append(f"| {nm} | {c(st(A, per))} | {c(st(B, per))} | " + ("測れない" if d is None else f"{d[0]:+.3f} [{d[1]:+.2f}, {d[2]:+.2f}]") + f" | {o[1]}/{o[2]} |")
    out.append(f"\n**{rn}・根拠の数ごと**\n\n| そろった根拠の数 | 発見用 | 検証用 | 最近 |\n|---|---|---|---|")
    for lab, lo, hi in (("0〜1個", 0, 1), ("2個", 2, 2), ("3個", 3, 3), ("4個", 4, 4), ("5個以上", 5, 9)):
        out.append(f"| {lab} | " + " | ".join(c(st(t[(t.period == per) & t.G9.between(lo, hi)], per)) for per in ("TRAIN", "TEST", "LATE")) + " |")
out.append("\n**組み合わせルール**\n")
RULES = [("元のルール（比較用）", T[T.rule == "original"]),
         ("元のルール＋G3「見られている線も抜けた」", T[(T.rule == "original") & (T.G3_broke == "yes")]),
         ("固定ルール（比較用）", T[T.rule == "frozen"]),
         ("固定ルール＋G2「75本線より順方向側」", T[(T.rule == "frozen") & (T.G2_sma75 == "with")]),
         ("固定ルール＋G2「移動平均3条件すべて」", T[(T.rule == "frozen") & (T.G2 == "with")])]
out.append("| ルール | 期間 | 回数 | 月あたり | 勝率 [誤差の幅] / 損益分岐 | 平均R [誤差の幅] | 合計R | 最大下落 | 最悪の月 | プラスの通貨ペア |\n|---|---|---|---|---|---|---|---|---|---|")
for nm, t in RULES:
    for per, jp in (("TRAIN", "発見用"), ("TEST", "検証用"), ("LATE", "最近"), ("ALL", "全期間")):
        x = t if per == "ALL" else t[t.period == per]
        s = st(x, per)
        xs = x.sort_values(["exit_time", "entry_time"], kind="stable")
        eq = np.r_[0, xs.R.cumsum().values]
        mr = x.groupby("m").R.sum().reindex(PER[per], fill_value=0)
        out.append(f"| {nm} | {jp} | {s['n']} | {s['tm']:.1f} | {s['wr']:.1f}% [{s['wlo']:.0f}, {s['whi']:.0f}] / {s['be']:.1f}% | {s['r']:+.3f} [{s['lo']:+.3f}, {s['hi']:+.3f}] | {s['tot']:+.1f} | {(np.maximum.accumulate(eq) - eq).max():.1f}R | {mr.min():+.1f}R（{mr.idxmin()}） | {sum(x[x.pair == p].R.mean() > 0 for p in PAIRS)}/5 |")
open("doc_tables.md", "w").write("\n".join(out) + "\n")
