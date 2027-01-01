"""実験。観測専用 / 売買未使用。手順OS4: 所有者に見せる紙 OWNER_SHEET_v4.md と対応表 owner_sheet_v4_map.csv を作る。勝ち負けは読まない。
python -B step_os4_sheet.py            書く(v3 は読むだけ)
python -B step_os4_sheet.py --check    紙・対応表・プログラムを読み直して照らす(違えば止まる)
python -B step_os4_sheet.py --break 名前  紙の中の 1 つの数字をわざと変えて、照らしが止まるのを見る(書かない)
紙の数字は 3 通り: {P:名} = プログラムの file:line から取った数を言葉にした物 / {C:名} = 表から数えた物 / そのまま書いた数(=「照らせない」として対応表に出す)。
つないだ後: step_fn_docs.py → step_as_numbers.py → この道具。"""
import csv
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
R = H.parent                                    # research_pdca
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
MD, MAP = H / "draft_count/OWNER_SHEET_v4.md", H / "draft_count/owner_sheet_v4_map.csv"
TAB = H / "tables"

# ---------------- プログラムの数: 名前 -> (ファイル, 正規表現(群1が数), 控えの値, 言葉にする形) ----------------
S, RD = "v7_scenes/code/", "v7_reading/code/read.py"
n = lambda x: x
bun = {"0.25": "4分の1", "0.75": "4分の3", "0.5": "半分", "0.3": "0.3倍", "0.618": "6割1分8厘", "0.1": "1割", "0.10": "0.1倍", "1.0": "1倍"}
F = {
 "n": n, "bun": lambda x: bun[x.lstrip() if x.startswith("0") else "0" + x if x.startswith(".") else x], "bai": lambda x: f"{float(x):g}倍",
 "sen": lambda x: f"{round(float(x) * 100)}銭", "pct": lambda x: f"{round(float(x) * 100)}%",
}
P = {
 "kiri_step": (S + "step_dw6_k10.py", r"yen = float\(np\.floor\(E \+ 1e-9\) \+ (\d+) if", "1", n),
 "zone9": ("v7_checks/code/checks.py", r"^TOL_ATR = (\.25)", ".25", "bun"),
 "k22": (S + "step_bm3_build.py", r"\"斜めが(\d)ATR以内\"", "2", "bai"),
 "wing_s": (RD, r"^WING = dict\(W=(\d+)", "5", n),
 "wing_m": (RD, r"^WING = .*M15=(\d+)", "2", n),
 "k39_near": (S + "step_fb2.py", r"<= (\.25) \* atr", ".25", "bun"),
 "k39_bars": (S + "step_fb2.py", r"abs\(i - j\) <= (\d+) and", "2", n),
 "look_h4": (RD, r"^LEVEL_LOOK = dict\(H4=(\d+)", "60", n),
 "look_h1": (RD, r"^LEVEL_LOOK = .*H1=(\d+)", "240", n),
 "look_m15": (RD, r"^LEVEL_LOOK = .*M15=(\d+)", "960", n),
 "strong": (RD, r"^STRONG, .*= (1\.0),", "1.0", "bai"),
 "break": (RD, r"^STRONG, .*= 1\.0, (0\.3),", "0.3", "bai"),
 "back": (RD, r"^STRONG, .*= 1\.0, 0\.3, (0\.10),", "0.10", "bun"),
 "z": (RD, r"^STRONG, .*0\.10, (0\.03),", "0.03", "sen"),
 "touch": (RD, r"^STRONG, .*0\.03, (0\.01)", "0.01", "sen"),
 "line_back": (RD, r"^LINE_BACK, DOUBLE_ATR = (\d+),", "24", n),
 "double_atr": (RD, r"^LINE_BACK, DOUBLE_ATR = 24, (0\.5)", "0.5", "bun"),
 "deep": (RD, r"^DEEP = (\.618)", ".618", lambda x: "6割1分8厘"),
 "big": (RD, r"^BIG_LOOK = (\d+)", "250", n),
 "pull": (RD, r"q >= n - (\d+)\)", "500", n),
 "win1": ("v6/code/v6h.py", r"^WINDOWS = \((\d+),", "210", n),
 "win2": ("v6/code/v6h.py", r"^WINDOWS = \(210, (\d+),", "120", n),
 "win3": ("v6/code/v6h.py", r"^WINDOWS = \(210, 120, (\d+)\)", "60", n),
 "own_gap": ("v6/code/v6h.py", r"if abs\(e - s\) < (\d+): continue", "20", n),
 "own_touch_gap": ("v6/code/v6h.py", r"i - touches\[-1\] >= (\d+)", "4", n),
 "flag_w": ("v6/code/v6h.py", r"wn <= (\.75) \* w0", ".75", lambda x: f"{round(float(x) * 100)}%"),
 "par_w": ("v6/code/v6h.py", r"wn <= (1\.25) \* w0", "1.25", lambda x: f"{round(float(x) * 100)}%"),
 "flag_span": ("v6/code/v6h.py", r"SHORT_FLAG = 2\.0, (\d+)", "100", n),
 "touch_n": ("v5/code/v5.py", r"^TOUCH_N, TOUCH_OUT = (\d+),", "6", n),
 "touch_out": ("v5/code/v5.py", r"^TOUCH_N, TOUCH_OUT = 6, (1\.0)", "1.0", "bai"),
 "wait48": (S + "step_bl_table.py", r"^BACK_BARS = (\d+)", "48", n),
 "lv_d": ("v7_stops/code/stops.py", r"^LOOK = dict\(D=(\d+),", "800", n),
 "lv_h4": ("v7_stops/code/stops.py", r"^LOOK = dict\(D=800, H4=(\d+)\)", "600", n),
 "atr_n": (S + "step_ed_engine.py", r"ATR は (\d+) 本", "14", n),
 "tri_n": (S + "step_cx2b.py", r"n - left < (\d+) else", "10", n),
 "crash_mult": (S + "step_fa_cols.py", r"max\(fall, rise\) < (\d+) \* Aw", "3", "bai"),
 "crash_h": (S + "step_fa_cols.py", r"np\.timedelta64\((\d+), \"h\"\), \"right\"", "24", n),
 "kiri_near": (S + "step_dw6_k10.py", r"<= (\d+) \* a \+ EPS", "3", "bai"),
 "fund_days": ("v7_checks/code/checks.py", r"if len\(u\) > (\d+) and", "20", n),
 "days3": (S + "step_bh_table.py", r"for days, bars in \(\(3, (\d+)\)", "72", n),
 "days5": (S + "step_bh_table.py", r"\(5, (\d+)\)\):", "120", n),
 "remark_min": (S + "step_cx2b.py", r"Timedelta\(\"(\d+)min\"\)", "60", n),
 "flat_part": (S + "step_bu_neck.py", r"SIDE_BARS, HEAD_ATR, WICK_PART, FLAT_PART.*= 20, \.5, \.5, (\.10)", ".10", lambda x: "1割"),
 "head_atr": (S + "step_bu_neck.py", r"SIDE_BARS, HEAD_ATR.*= 20, (\.5),", ".5", "bun"),
 "side_bars": (S + "step_bu_neck.py", r"SIDE_BARS, HEAD_ATR.*= (\d+), \.5", "20", n),
 "own_tol": ("v6/code/v6h.py", r"tol = (\.25) \* float", ".25", "bun"),
 "wick": (S + "step_fd_cols.py", r"wick >= (0\.5) \* body", "0.5", "bun"),
 "opp_body": (S + "step_cx2_trirows5.py", r"c\[\"body\"\] >= (1\.0) - 1e-9: opp", "1.0", "bai"),
 "k36_void": ("v7_items/code/items.py", r"^VOID = (\.786)", ".786", lambda x: f"{float(x) * 100:.1f}%"),
 "gap_atr": (S + "step_fr5_brk.py", r"return max\((0\.25) \* float\(z\[\"w\"\]", "0.25", "bun"),
 "gap_min": (S + "step_fr5_brk.py", r"- 1\]\), (0\.01)\)", "0.01", "sen"),
 "m1_wing": (S + "step_bj_e2.py", r"x\[p\] > x\[p - (\d)\] and x\[p\] >= x\[p \+ 1\]", "2", n),
}


def prog(k):
    f, pat, want, form = P[k]
    for no, line in enumerate((R / f).read_text(encoding="utf-8").splitlines(), 1):
        m = re.search(pat, line)
        if m:
            assert m[1] == want, ("プログラムの数が控えと違う。紙を直すまで止まる", k, f, no, "プログラム", m[1], "控え", want)
            return (F[form] if isinstance(form, str) else form)(m[1]), f"{f}:{no}"
    raise AssertionError(("プログラムにこの行が無い", k, f, pat))


# ---------------- 表から数える ----------------
def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")


def counts():
    main = rd("step_dw7_main.csv.gz")
    m = main[main["組_合わせ"] == "主"]
    both = main[main["組_合わせ"].isin(["主", "重ね"])].index
    items = TAB / "step_ck_items3.csv.gz"
    C = {}
    put = lambda k, v, src: C.__setitem__(k, (f"{int(v):,}", src))
    put("main", len(m), "step_dw7_main.csv.gz 組_合わせ=主")
    put("line", (m["形"] == "e2").sum(), "step_dw7_main.csv.gz 形=e2")
    put("both", len(both), "step_dw7_main.csv.gz 主+重ね")
    put("both_line", (main.loc[both, "形"] == "e2").sum(), "step_dw7_main.csv.gz 主+重ね の e2")
    A = pd.read_csv(TAB / "step_as_numbers.csv", comment="#", dtype=str, keep_default_na=False).set_index("id")

    def doc(k, i, pat, g=1):
        x = re.search(pat, A.at[i, "変わる行数"])
        assert x, ("数の文が無い", i, pat)
        put(k, x[g], f"step_as_numbers.csv {i}(文の中の数)")

    for k, i, pat, g in (("a04", "A04", r"50銭刻み: (\d+)行", 1), ("a04n", "A04", r"50銭刻み: \d+行.*?比べた主 (\d+)", 1),
                         ("a00", "A00", r"同じ数は○: (\d+)行", 1), ("a00n", "A00", r"比べた主 (\d+)", 1),
                         ("a20", "A20", r"抜けた動きの高さ.*?: (\d+)行", 1), ("a20n", "A20", r"比べた主 (\d+)", 1),
                         ("a03w", "A03", r"0\.5倍: (\d+)行", 1), ("a03s", "A03", r"0\.15倍: (\d+)行", 1), ("a03n", "A03", r"比べた主 (\d+)", 1),
                         ("a08s", "A08", r"1倍: (\d+)行", 1), ("a08w", "A08", r"3倍: (\d+)行", 1), ("a08n", "A08", r"比べた主 (\d+)", 1),
                         ("a17", "A17", r"左右3本: (\d+)行", 1), ("a17n", "A17", r"比べた主 (\d+)", 1),
                         ("a14w", "A14", r"2\.0倍: (\d+)行", 1), ("a14s", "A14", r"1\.0倍: (\d+)行", 1), ("a14n", "A14", r"比べた主 (\d+)", 1)):
        doc(k, i, pat, g)
    if items.exists():
        t = rd(items.name).reindex(m.index).fillna("")
        put("k48", (t["K48"] == "○").sum(), "step_ck_items3.csv.gz K48=○")
        put("k48n", (t["K48"] != "").sum(), "step_ck_items3.csv.gz K48")
    else:
        h = pd.read_csv(TAB / "step_k48_hist.csv", comment="#")
        put("k48", h["K48=○"].sum(), "step_k48_hist.csv K48=○の合計(つなぐ前の試し)")
        put("k48n", h["行"].sum(), "step_k48_hist.csv 行の合計")
    t = rd(items.name if items.exists() else "step_fb_cols.csv.gz").reindex(m.index).fillna("")
    put("four", (t["K23"] == "○").sum(), ("step_ck_items3" if items.exists() else "step_fb_cols") + ".csv.gz K23=○(主)")
    d = rd("step_dl2_detail.csv.gz").reindex(m.index).fillna("")
    put("broke3", (d["K23_場面の線_抜け3回未満"] == "×").sum(), "step_dl2_detail.csv.gz K23_場面の線_抜け3回未満=×(主)")
    z = rd("step_fz_marks.csv.gz").reindex(both).fillna("")
    put("inside", (z["山の内側へ戻っている"] == "○").sum(), "step_fz_marks.csv.gz 山の内側へ戻っている=○(主+重ね)")
    late = z["足が無くて遅れた分"].astype(int)
    put("late", (late > 0).sum(), "step_fz_marks.csv.gz 足が無くて遅れた分>0(主+重ね)")
    C["late_max"] = (str(late.max()), "同じ列の最大")
    e = rd("step_bj_e2.csv.gz").reindex(both).fillna("")
    put("early", (e["e2_status"] == "e0 の前にそろっていた").sum(), "step_bj_e2.csv.gz e2_status=e0 の前にそろっていた(主+重ね)")
    k = rd("step_bt_k14.csv.gz").reindex(both).fillna("")
    put("k14", (k["k14_scene_held_fix"] != k["k14_m5_held_fix"]).sum(), "step_bt_k14.csv.gz k14_scene_held_fix と k14_m5_held_fix の違い(主+重ね)")
    # 損切りを「山(谷)から普段の値幅の半分だけ外」にした時(足の値を読んで数える)
    import step_fj_pics as PJ
    X = PJ.Env(); end = X.d.end["M5"].astype("datetime64[ns]"); a5 = X.d.X["atr"]["M5"]; c = 0
    for i in m.index:
        _, Te, sg, E, st, tp = X.row(i)
        atr = float(a5[np.searchsorted(end, np.datetime64(Te, "ns"), "right") - 1])
        wide = st - sg * (0.5 * atr - 0.01)
        c += (sg * (tp - E) >= 2 * sg * (E - st) - 1e-9) and not (sg * (tp - E) >= 2 * sg * (E - wide) - 1e-9)
    put("stop", c, "この道具が足から数える(損切り−(普段の値幅の半分−1銭))。主")
    return C


# ---------------- 紙の中身: (見出し, 文, 元の文書, 元の文書で探す言葉) ----------------
V3, TODO, TWO = "draft_count/OWNER_SHEET_v3.md", "draft_count/OWNER_SHEET_todo.md", "TWO_RULES_DECISIONS_BY_DESIGNER.csv"
PRE = "draft_count/PREREG_clean.md"
TOP = [
 ("してほしいこと:下の数字と決め方で、勝ち負けを1回だけ数えてよいか答えてください。直したい所があれば、その番号だけ言ってください。", V3, "してほしいこと"),
 ("言葉:「場面」は入るチャンス1回分。「普段の値幅」はろうそく足1本の平均の幅。1銭は0.01円。数字の多くは私(AI)が決めた物です。勝ち負けはまだ数えていません(同じ期間は、前の作りでは何度も数えています)。", V3, "普段の値幅"),
 ("大事:資料どおりなら1回も入らない条件が1つあります(下の1番)。", TODO, "資料どおりなら 1 回も入らない"),
]
BIG = [
 ("今の決め:資料の「サインが割れているなら見送り」は、8つの印が全部そろった時だけ合格。ただし入るのは止めず、記録して数える。",
  "変えると:文字どおり見送りにすると、試しに数えた{C:k48n}場面のうち入れるのは{C:k48}場面。", TODO, "サインが割れている"),
 ("今の決め:水平の線の資料の4条件は、そろわなくても入り、いくつ満たしたかを記録して比べる。",
  "変えると:4つ全部を必須にすると、線の{C:line}場面のうち{C:four}場面だけになる(「抜かれたのが3回未満」を満たさない場面が{C:broke3})。", TODO, "水平の線の場面のほとんど"),
 ("今の決め:キリ番(ちょうどの値段)は、{P:kiri_step}円ごとに見る。",
  "変えると:50銭ごとにすると、{C:a04n}場面のうち{C:a04}場面で答えが変わる。", V3, "キリ番(ちょうどの値段)は"),
 ("今の決め:金利などの4つの材料で、味方と反対が同じ数なら「味方ではない」にする。",
  "変えると:味方に数えると、{C:a00n}場面のうち{C:a00}場面で答えが変わる。", V3, "味方と反対が同じ数"),
 ("今の決め:線を抜けた後の戻りの深さは、抜けた後に一番離れた所から戻りの先までを、普段の値幅と比べる。",
  "変えると:抜けた動きの高さに対する割合にすると、{C:a20n}場面のうち{C:a20}場面で答えが変わる。", V3, "戻りの深さ"),
 ("今の決め:損切りは、直近の5分足の山(谷)の1銭外に置く。",
  "変えると:普段の値幅の半分だけ外にすると、{C:main}場面のうち{C:stop}場面で「利確が損切りの2倍以上」に足りなくなる(この形も並べて作る)。", V3, "損切りは、直近の5分足"),
 ("今の決め:上の足の線に「届いた」と見る幅は、4時間足の普段の値幅の{P:zone9}。",
  "変えると:半分まで広げると{C:a03n}場面のうち{C:a03w}場面、0.15倍に狭めると{C:a03s}場面で答えが変わる。", V3, "上の足の線に"),
 ("今の決め:斜めの線が「近くにある」と見る幅は、5分足の普段の値幅の{P:k22}。",
  "変えると:1倍にすると{C:a08n}場面のうち{C:a08s}場面、3倍にすると{C:a08w}場面で答えが変わる。", V3, "斜めの線が「近くにある」"),
]
G = [
 ("近い・触れたと見る幅", [
  ("自分で線を引く時は、山(谷)どうしを{P:own_gap}本以上離し(あなたの言葉)、触れと触れの間は{P:own_touch_gap}本あける。「触れた」は普段の値幅の{P:own_tol}まで。", V3, "斜めの線に「触れた」"),
  ("戻りが「浅い」は普段の値幅の0.3倍、線の「そば」は2倍。", V3, "戻りが「浅い」"),
  ("役割が変わった線が「近い」は、1時間足の普段の値幅1本分まで。三つの根拠や戻りの帯が「同じ所」も1本分まで。", V3, "役割が変わった線が「近い」"),
  ("支えと抵抗の入れ替わり:離れたは普段の値幅の{P:strong}、帯は線の上下{P:z}、触れたは{P:touch}、戻されたは{P:back}(抜けの{P:break}は資料)。", V3, "強く離れた"),
  ("線の「止まった」は、{P:touch_n}本以内に普段の値幅の{P:touch_out}はね返る事。", V3, "触れて止まった"),
  ("型の点が「合う」は、普段の値幅の{P:k39_near}以内で前後{P:k39_bars}本まで。", V3, "波の点が「合う」"),
  ("抜けた後に戻ったと見る帯は、線の上下に普段の値幅の{P:gap_atr}か{P:gap_min}の大きい方。", V3, "抜けて戻った所の帯"),
  ("反転の足を探す帯は、線の上下に普段の値幅の4分の1か3銭。見るのは5分足と15分足の新しい1本。帯の端の許しは3銭で、帯に戻っていない時は直近の2本を見る。", V3, "帯の中の反転の足"),
  ("抜けた後の戻りの反転の足の決め方は4通り。", V3, "反転の足の決め方は4通り"),
  ("「同じ値段」と見る幅は普段の値幅の4分の1。役割の線は4時間足の普段の値幅1本分まで見て、線の幅は上下3銭。", V3, "「同じ値段」と見る幅"),
  ("利確の先で大きいと見る線は、1時間足の小さい山谷より大きい線、または利確の前後3銭にある大きい線。", V3, "利確の先の「主な線」"),
  ("支えと抵抗の入れ替わりは、出入りを3本あけて別と数える。", V3, "出入りは3本あけて"),
 ]),
 ("何本さかのぼるか・何本待つか", [
  ("水平の線を拾うのは、4時間足{P:look_h4}本・1時間足{P:look_h1}本・15分足{P:look_m15}本の中。", V3, "水平の線を拾うのは"),
  ("大きい波の始まりは{P:big}本の中、押し安値(戻り高値)は直近の5分足{P:pull}本の中で探す。", V3, "大きい波の始まり"),
  ("斜めの線を引く範囲は{P:win1}本・{P:win2}本・{P:win3}本。今の足から{P:line_back}本前までに引けた線も使う。", V3, "線を引く範囲"),
  ("昔の山谷(利確の壁)は、日足{P:lv_d}本・4時間足{P:lv_h4}本の中で探す。", V3, "日足800本"),
  ("抜けて戻るのは5分足{P:wait48}本まで待つ。入る形ができるのは30分まで待つ。", V3, "48本まで待つ"),
  ("抜ける前の「ため」は直前の10本と、その前の10本を比べる。損切りのたまる所は直近100本の中で、普段の値幅の0.5倍を目安に見る。", V3, "抜ける前の「ため」"),
  ("前に作った道具と同じ波の点は最大1,000本の中で取る。三角を抜けた後は5分足48本まで見る。", V3, "前に作った道具と同じ波の点"),
  ("戻りの帯は、帯まで普段の値幅の半分以内、15分足24本以内に触れる、波の始まりは250本の中(深さ78.6%までは資料)。", V3, "戻りの帯:帯まで"),
  ("斜めの線を読む範囲は24本、首の高さの差は普段の値幅の半分まで。型をゆるく読む時の幅は普段の値幅の半分。旗は、柱を全部より多く戻したら旗にしない。", V3, "型をゆるく読む時"),
  ("「普段の値幅」は直近{P:atr_n}本の値幅をならした物。三角は2本の線が{P:tri_n}本以上重なる物だけ。", V3, "直近14本"),
 ]),
 ("型とローソク足の形の倍率", [
  ("二つの山(底)は4本以上離れ、高さの差が普段の値幅の{P:double_atr}以内(0.5倍は資料)。4本(5分足なら20分)は私の決め。", TODO, "二つの山は 4 本離れて"),
  ("二つの山の型は、間の振れが普段の値幅の1.5倍以上で「はっきりした型」(2倍にすると{C:a14n}場面のうち{C:a14w}場面、1倍なら{C:a14s}場面が変わる)。", V3, "二つの山(底)の型は"),
  ("波の{P:deep}より深く戻したら「様子見」。", V3, "6割1分8厘"),
  ("型の「平ら」は、2本の線がそろった時から抜けた時までの動きが、そろった時の幅の{P:flat_part}以内。", TODO, "型の「平ら」は"),
  ("三角の線:幅が{P:flag_w}以下ならすぼまる、{P:par_w}までは平行。旗は{P:flag_span}本以内。", V3, "三角の形"),
  ("三尊の「はっきりした形」は、頭が肩より普段の値幅の{P:head_atr}以上出て、直前{P:side_bars}本の中で一番高い(安い)事。", V3, "三尊の「はっきりした形」"),
  ("ローソク足の形は、長いひげは実体の2倍、足の幅は普段の値幅の半分以上など(1倍と2倍の大きい足は資料)。二つの山は直近210本の中で探し、間の振れはひげでなく実体で測る。", V3, "ローソク足の形:"),
  ("抜けを確かめる大きい足は、抜けてから入るまでのどの足でもよい。", V3, "確かめの大きい足は"),
  ("反転の足は、ひげが実体の{P:wick}以上。逆向きの大きい足は、実体が普段の値幅の{P:opp_body}以上。", V3, "反転の足は、ひげが"),
 ]),
 ("山と谷を数える本数", [
  ("週・日・4時間・1時間足は左右{P:wing_s}本、15分・5分足は左右{P:wing_m}本。15分足の左右2本の小さい山谷も線に使う(本数は私の決め)。", TODO, "15 分足の左右 2 本"),
  ("入る所の山と谷は、1分足の左右{P:m1_wing}本で決める。型の点も左右2本(3本にすると{C:a17n}場面のうち{C:a17}場面が変わる)。", V3, "入る所の山と谷"),
 ]),
 ("入る所の細かい決め", [
  ("5分足が線の外へ戻って閉じるまでは入らない。先に1分足の形がそろっていても待つ(同じ抜けの2回目以降も含む{C:both_line}場面のうち{C:early}場面)。", TODO, "5 分足が線の外へ戻って"),
  ("山を越えた後に値段が山の下へ戻っていても入る({C:both}場面のうち{C:inside}場面。印を付けて分けて見る)。", TODO, "山を越えた"),
  ("1分足が無い時は次にある足で入る({C:late}場面、最大{C:late_max}分あと)。", TODO, "1 分足が無い時は"),
  ("三角の「次の足も同じ向き」は、次の5分足の終値が1本目より外へ進む事(陽線か陰線かは見ない)。", TODO, "次の足も同じ向き"),
  ("流れの始まりは、途中でもっと先の値段が付いたら、そこを過ぎた後から取り直す。", TODO, "流れの始まり"),
  ("押し安値を割ったかは、場面の足(5分か15分)で見る。5分足だけで見ると{C:both}場面のうち{C:k14}場面で答えが変わる。", TODO, "K14 の文"),
  ("型の首と、役割が変わった線が同じ線でも、根拠は2つと数える(違うのは1場面)。", TODO, "型の首と"),
 ]),
 ("同じ言葉を1つの決まりにした時に、私が決めた事(資料に文が無い)", [
  ("戻りの帯は、終値で{P:k36_void}を超えて戻した時だけ無効(ひげだけでは無効にしない)。", TWO, "終値で 78.6%"),
  ("上の足の線は、4時間足600本の中の、まだ越えられていない山谷と、役割が変わった線を見る。", TWO, "600本の中の"),
  ("上の足の線が「越えられた」は、4時間足・日足の終値が1銭以上向こうへ出た時。", TWO, "線の足(4時間足)の終値"),
  ("型の首の抜けも、線と同じく5分足の終値と5分足の普段の値幅で見る。", TWO, "首も、線や三角と同じく"),
  ("役割が変わった線の「近い」は、入る値段から帯の端までで測る(帯の中なら0)。", TWO, "入る値段から帯の端"),
  ("4時間足の山谷は左右5本。急な値動きは、取引のある1時間足24本で測る。", TWO, "左右 5 本"),
  ("間の深さは、型の完成や形の答えには入れない(深さは別の条件で見る。三つの山だけは入れる)。", TWO, "深さを見るのは"),
 ]),
 ("金利などの材料・急落・指標の切り方", [
  ("急落は、直近{P:crash_h}時間の下げが普段の値幅の{P:crash_mult}以上(3倍は資料の「ATR×3以上の急落/急騰検出」(ATRは普段の値幅の事)、24時間は私)。3日・5日は{P:days3}本・{P:days5}本で2倍・3倍。", V3, "急落は"),
  ("キリ番までの近さは、場面の足の普段の値幅の{P:kiri_near}(3倍は資料)。", V3, "キリ番までの近さ"),
  ("指標は、直近120本の下2割なら「待ち」、48本の進みが0.2以下なら「行ったり来たり」、傾きは10本。", V3, "指標は、直近120本"),
  ("日足の大下げは普段の値幅の2倍・3倍、72本・120本で見る。", V3, "日足の大下げは"),
  ("線は3回抜かれたら弱い(資料)。キリ番は20銭以内を「近い」にする。", V3, "線は3回抜かれたら"),
  ("終わりの時刻が分からない発言は、始まりから{P:remark_min}分までと見る。", V3, "終わりの時刻が分からない"),
  ("平均線は20本と75本、勢いの目安は14本と9本、幅の帯は20本(資料の例の25本の平均線も並べる)。", V3, "平均線は20本と75本"),
  ("世の中の怖がり具合は米国株の指数の20日の動きで見る(資料の不安の指数も並べる)。金利と通貨の強さも{P:fund_days}日。", V3, "世の中の怖がり具合"),
 ]),
 ("入り方の組と数え方", [
  ("水平の線は5分足で追う。線が1時間足・4時間足の時は15分足を使う。60分以内かつ10銭以内の抜けは、同じ1つの抜け。", V3, "水平の線は5分足で追う"),
  ("入る所・損切り・利確・持ち方の組は、先に1つに決めて数える。同じ抜けで何度も入れる時は、先の1回だけ数える。", V3, "組は、1つを主に"),
  ("時間が来ても降りない。同じ1分で損切りと利確の両方に届いたら損切り。", V3, "時間が来ても降りない"),
  ("1回の損は元手の1%と2%の両方を並べる(あなたの返事の「2」の意味が確かめられていないため)。", V3, "1回の損は元手"),
  ("日本の日付の2023-12-25・12-26・2024-01-02は、年末年始で足が抜けたため場面を探していない。入れるかは勝ち負けを見る前に決める。", PRE, "読んでいない 3 日"),
 ]),
]
LAST = ("この数字で 1 回数えてよいですか。", V3, "この数字で 1 回数えて")
TOK = re.compile(r"\{([PC]):(\w+)\}")
FREE = re.compile(r"[1-5]\d?分足|[14]時間足|\d(?=番)|1場面|1つ|1回|1銭は0\.01円|1本分|4つ|三つ|2本|二つ")


def where(doc, word):
    for no, line in enumerate((H / doc).read_text(encoding="utf-8").splitlines(), 1):
        if word in line: return f"{doc}:{no}"
    raise AssertionError(("元の文書にこの言葉が無い", doc, word))


def build(C):
    out, rows = ["# 数えてよいかの確認", ""], []

    def line(text, doc, word, prefix=""):
        used = []

        def sub(x):
            kind, k = x[1], x[2]
            v, src = prog(k) if kind == "P" else C[k]
            used.append((kind, k, v, src))
            return v

        s = prefix + TOK.sub(sub, text)
        out.append(s)
        hand = re.findall(r"\d[\d,.]*", FREE.sub("", TOK.sub("", text)))
        rows.append(dict(紙の行=len(out), 紙の文=s, 元の文書の行=where(doc, word),
                         プログラム=" ".join(f"{k}={v}@{src}" for kd, k, v, src in used if kd == "P"),
                         数の出どころ=" ".join(f"{k}={v}@{src}" for kd, k, v, src in used if kd == "C"),
                         手で書いた数=" ".join(hand)))

    for t, d, w in TOP: line(t, d, w)
    out += ["", "## 答えで結果が大きく変わる8個", ""]
    for no, (a, b, d, w) in enumerate(BIG, 1):
        line(a, d, w, f"{no}. "); line(b, d, w, "   ")
    out += ["", "## 残り(組ごと)", ""]
    no = len(BIG)
    for head, L in G:
        out += [f"### {head}", ""]
        if head.startswith("同じ言葉"): line("(この組は、今プログラムに入れている途中です。まだ照らせていません。)", TWO, "作業中")
        for t, d, w in L:
            no += 1; line(t, d, w, f"{no}. ")
        out.append("")
    line(*LAST)
    return "\n".join(out) + "\n", rows


def check(text, rows):
    """紙と対応表を、プログラムと表から取り直した数で 1 行ずつ作り直して照らす(1 文字でも違えば止まる)。"""
    want, wrows = build(counts_cache)
    L, W = text.splitlines(), want.splitlines()
    for r in rows:
        k = int(r["紙の行"]) - 1
        assert L[k] == r["紙の文"] == W[k], ("紙の数字(文)がプログラム・表から作った物と違う", k + 1, "紙", L[k], "今作ると", W[k])
    assert L == W and len(rows) == len(wrows), "紙の行が増えたか減った"
    for r, w in zip(rows, wrows):
        assert all(str(r[c]) == str(w[c]) for c in w), ("対応表が違う(file:line か元の文書の行が動いた)", r["紙の行"])


def main():
    global counts_cache
    counts_cache = counts()
    if "--check" in sys.argv:
        rows = list(csv.DictReader(MAP.open(encoding="utf-8")))
        check(MD.read_text(encoding="utf-8"), rows)
        print("照らし OK", len(rows), "行")
        return
    text, rows = build(counts_cache)
    if "--break" in sys.argv:
        k = sys.argv[sys.argv.index("--break") + 1]
        r = next(r for r in rows if re.search(rf"(^| ){k}=", r["プログラム"] + " " + r["数の出どころ"]))
        v = (prog(k) if k in P else counts_cache[k])[0]
        bad = r["紙の文"].replace(v, "7" + v, 1).replace("7" + v, "9999", 1)
        L = text.splitlines(); L[r["紙の行"] - 1] = bad; r["紙の文"] = bad
        check("\n".join(L), rows)
        print("止まらなかった", k); sys.exit(1)
    check(text, rows)
    MD.write_text(text, encoding="utf-8")
    with MAP.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    hand = [r for r in rows if r["手で書いた数"]]
    none = [r for r in rows if not r["プログラム"] and not r["数の出どころ"]]
    print("紙の行", len(rows), "| プログラムで照らした数", sum(len(re.findall(r"\w+=", r["プログラム"])) for r in rows),
          "| 表の数", sum(len(re.findall(r"(?:^| )\w+=", r["数の出どころ"])) for r in rows),
          "| 手書きの数がある行", len(hand), "| 何も照らせない行", len(none), "| 番号の付いた決め", max(int(m[1]) for m in re.finditer(r"^(\d+)\. ", text, re.M)))


if __name__ == "__main__":
    main()
