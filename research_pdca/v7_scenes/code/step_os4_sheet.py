"""実験。観測専用 / 売買未使用。手順OS4・OS5: 所有者に見せる紙 OWNER_SHEET_v5.md、対応表 owner_sheet_v5_map.csv、仮の表 owner_sheet_v5_assump.csv を作る。
紙に無い仮・決まりの文の数が 1 つでもあれば止まる(手順OS6: draft_count/owner_sheet_v5_numbers.csv と assump_add.csv。控え step_os6_spec.py)。
仮の突き合わせ(仮の一覧 = draft_count/ASSUMPTIONS_v5.csv の全行 + step_as_numbers.csv の漏れ M。ASSUMP に紙の行を答える)。勝ち負けは読まない。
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
MD, MAP = H / "draft_count/OWNER_SHEET_v5.md", H / "draft_count/owner_sheet_v5_map.csv"
ASM = H / "draft_count/owner_sheet_v5_assump.csv"
TAB = H / "tables"

# ---------------- プログラムの数: 名前 -> (ファイル, 正規表現(群1が数), 控えの値, 言葉にする形) ----------------
S, RD = "v7_scenes/code/", "v7_reading/code/read.py"
n = lambda x: x
bun = {"0.25": "4分の1", "0.75": "4分の3", "0.5": "半分", "0.3": "0.3倍", "0.618": "6割1分8厘", "0.1": "1割", "0.10": "0.1倍", "1.0": "1倍"}
F = {
 "n": n, "bun": lambda x: bun[x.lstrip() if x.startswith("0") else "0" + x if x.startswith(".") else x], "bai": lambda x: f"{float(x):g}倍",
 "sen": lambda x: f"{round(float(x) * 100)} pip" + ("" if round(float(x) * 100) == 1 else "s"), "pct": lambda x: f"{round(float(x) * 100)}%",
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
    d = rd("step_tr5_k23.csv.gz").reindex(m.index).fillna("")      # 今の K23 の表。条件4 = 抜けた回数が 3 回未満
    put("broke3", (d["場面の線_条件4"] == "×").sum(), "step_tr5_k23.csv.gz 場面の線_条件4=×(主)")
    z = rd("step_fz_marks.csv.gz").reindex(both).fillna("")
    put("inside", (z["山の内側へ戻っている"] == "○").sum(), "step_fz_marks.csv.gz 山の内側へ戻っている=○(主+重ね)")
    late = z["足が無くて遅れた分"].astype(int)
    put("late", (late > 0).sum(), "step_fz_marks.csv.gz 足が無くて遅れた分>0(主+重ね)")
    C["late_max"] = (str(late.max()), "同じ列の最大")
    e = rd("step_bj_e2.csv.gz").reindex(both).fillna("")
    put("early", (e["e2_status"] == "e0 の前にそろっていた").sum(), "step_bj_e2.csv.gz e2_status=e0 の前にそろっていた(主+重ね)")
    k = rd("step_bt_k14.csv.gz").reindex(both).fillna("")
    put("k14", (k["k14_scene_held_fix"] != k["k14_m5_held_fix"]).sum(), "step_bt_k14.csv.gz k14_scene_held_fix と k14_m5_held_fix の違い(主+重ね)")
    for k, v in (("n_all", len(ASSUMP)), ("n_doc", sum(a[0] != "AI" for a in ASSUMP.values())), ("n_ai", sum(a[0] == "AI" for a in ASSUMP.values()))):
        put(k, v, "この道具の ASSUMP(仮の一覧。step_assump で ASSUMPTIONS_v2 と照らす)")
    e = pd.read_csv(R / "funda_data/data/k02_k03_events.csv", comment="#")
    ev = pd.to_datetime(e[e["type"] == "RETAIL"].event_utc, utc=True).values
    for k, sel in (("retail", main["組_合わせ"].isin(["主", "重ね"])), ("retail_main", main["組_合わせ"] == "主")):
        t = pd.to_datetime(main[sel]["入る時刻_utc"], utc=True).values
        put(k, (np.abs(t[:, None] - ev[None, :]) <= np.timedelta64(60, "m")).any(1).sum(), "k02_k03_events.csv type=RETAIL の前後60分(" + ("主+重ね" if k == "retail" else "主") + ")")
    ev2 = pd.read_csv(TAB / "step_bn_events.csv.gz", dtype=str, comment="#").set_index("id")
    nth = pd.to_numeric(ev2.reindex(main.index[main["組_合わせ"] == "主"])["nth_same_line"], errors="coerce")
    assert nth.notna().sum() == int(C["line"][0].replace(",", "")), "線の主の数と同じ線の何回目の数が合わない"
    put("again", (nth >= 2).sum(), "step_bn_events.csv.gz nth_same_line>=2(主の線)")
    k6 = pd.read_csv(TAB / "step_tr2_k06k01.csv.gz", dtype=str, comment="#", keep_default_na=False).set_index("id")
    x = main[main["組_合わせ"] == "主"]
    k6 = k6.reindex(x.index); mark = k6["K06_印"] == "急騰"; up = mark & (k6["K06_新"] == "○")          # すでに×の行は「変わる」に数えない
    put("surge_ng", (mark & ~up).sum(), "step_tr2_k06k01.csv.gz 急騰の印で、もう不合格の主")
    for k, sel in (("surge", up), ("surge_buy", up & (x["向き"] == "買い")), ("surge_sell", up & (x["向き"] == "売り"))):
        put(k, sel.sum(), "step_tr2_k06k01.csv.gz K06_印=急騰(主)")
    # 損切りを「山(谷)から普段の値幅の半分だけ外」にした時(足の値を読んで数える)
    import step_fj_pics as PJ
    X = PJ.Env(); end = X.d.end["M5"].astype("datetime64[ns]"); a5 = X.d.X["atr"]["M5"]; c = 0
    for i in m.index:
        _, Te, sg, E, st, tp = X.row(i)
        atr = float(a5[np.searchsorted(end, np.datetime64(Te, "ns"), "right") - 1])
        wide = st - sg * (0.5 * atr - 0.01)
        c += (sg * (tp - E) >= 2 * sg * (E - st) - 1e-9) and not (sg * (tp - E) >= 2 * sg * (E - wide) - 1e-9)
    put("stop", c, "この道具が足から数える(損切り−(普段の値幅の半分−1 pip))。主")
    return C


# ---------------- 紙の中身: (見出し, 文, 元の文書, 元の文書で探す言葉) ----------------
V3, TODO, TWO = "draft_count/OWNER_SHEET_v3.md", "draft_count/OWNER_SHEET_todo.md", "TWO_RULES_DECISIONS_BY_DESIGNER.csv"
PRE = "draft_count/PREREG_clean.md"
TOP = [
 ("してほしいこと:勝ち負けを1回だけ数えてよいか答えてください。直す所は番号で。", V3, "してほしいこと"),
 ("言葉:「場面」は入るチャンス1回。「普段の値幅」はろうそく1本の平均の幅。1 pip は0.01円。勝ち負けはまだ数えていません(同じ期間は、前の作りで何度も数えています)。", V3, "普段の値幅"),
]
BIG = [
 ("今の決め:資料の「サインが割れているなら見送り」は、8つの印が全部そろえば合格。欠けても入り、記録だけ。",
  "変えると:本当に見送ると、試しの{C:k48n}場面のうち入れるのは{C:k48}場面。", TODO, "サインが割れている"),
 ("今の決め:水平の線の資料の4条件は、欠けても入り、何個満たしたかを記録。",
  "変えると:4つ全部を必須にすると、線の{C:line}場面のうち{C:four}場面だけ(「抜かれたのが3回未満」に合わないのが{C:broke3})。", TODO, "水平の線の場面のほとんど"),
 ("今の決め:キリ番(ちょうどの値段)は、{P:kiri_step}円ごとに見る。",
  "変えると:50 pips(0.5円)ごとにすると、{C:a04n}場面のうち{C:a04}場面で答えが変わる。", V3, "キリ番(ちょうどの値段)は"),
 ("今の決め:金利などの4つの材料で、後押しと反対が同じ数なら「後押しなし」。",
  "変えると:後押しありに数えると、{C:a00n}場面のうち{C:a00}場面で答えが変わる。", V3, "味方と反対が同じ数"),
 ("今の決め:線を抜けた後の戻りの深さは、普段の値幅と比べる。",
  "変えると:抜けた動きの何割戻ったかで見ると、{C:a20n}場面のうち{C:a20}場面で答えが変わる。", V3, "戻りの深さ"),
 ("今の決め:損切りは、直近の5分足の山(谷)の1 pip外。",
  "変えると:普段の値幅の半分だけ外にすると、{C:main}場面のうち{C:stop}場面で利確が損切りの2倍に届かなくなる。", V3, "損切りは、直近の5分足"),
 ("今の決め:大きい時間の線に「届いた」と見る幅は、4時間足の普段の値幅の{P:zone9}。",
  "変えると:半分まで広げると{C:a03n}場面のうち{C:a03w}場面、0.15倍に狭めると{C:a03s}場面で答えが変わる。", V3, "上の足の線に"),
 ("今の決め:斜めの線が「近くにある」と見る幅は、5分足の普段の値幅の{P:k22}。",
  "変えると:1倍にすると{C:a08n}場面のうち{C:a08s}場面、3倍にすると{C:a08w}場面で答えが変わる。", V3, "斜めの線が「近くにある」"),
 ("今の決め:線は何回目の抜けでも場面にする。",
  "変えると:1回目だけにすると大きく減る。線の{C:line}場面のうち{C:again}場面は、代表の線の2回目以降の抜け。", TODO, "足す(一番大事)"),
 ("今の決め:急に上がった直後に買う・売るのは、不合格にせず印だけ(資料に決めが無い)。",
  "変えると:不合格にすると、買い{C:surge_buy}・売り{C:surge_sell}の{C:surge}場面が変わる。", TODO, "足す(一番大事)"),
]
G = [
 ("近い・触れたと見る幅", [
  ("自分で線を引く時は、山(谷)どうしを{P:own_gap}本以上離し(あなたの言葉)、触れと触れの間は{P:own_touch_gap}本あける。触れは2回以上要る。「触れた」は普段の値幅の{P:own_tol}まで。", V3, "斜めの線に「触れた」"),
  ("戻りが「浅い」は普段の値幅の0.3倍、線の「そば」は2倍。", V3, "戻りが「浅い」"),
  ("役割が変わった線が「近い」は、1時間足の普段の値幅1本分まで。三つの根拠や戻りの帯が「同じ所」も1本分まで。", V3, "役割が変わった線が「近い」"),
  ("支えと抵抗の入れ替わり:離れたは普段の値幅の{P:strong}、帯は線の上下{P:z}、触れたは{P:touch}、戻されたは{P:back}(抜けの{P:break}は資料)。", V3, "強く離れた"),
  ("線の「止まった」は、{P:touch_n}本以内に普段の値幅の{P:touch_out}はね返る事。", V3, "触れて止まった"),
  ("型の点が「合う」は、普段の値幅の{P:k39_near}以内で前後{P:k39_bars}本まで。点の4分の3以上が合えば合格。", V3, "波の点が「合う」"),
  ("抜けた後に戻ったと見る帯は、線の上下に普段の値幅の{P:gap_atr}か{P:gap_min}の大きい方。", V3, "抜けて戻った所の帯"),
  ("反転の足を探す帯は、根拠の帯か線の上下(場面の線は普段の値幅の4分の1、役割が変わった線は3 pips)。見るのは、入る直前の戻りの中の5分足と15分足。", V3, "帯の中の反転の足"),
  ("抜けた後の戻りの反転の足の決め方は4通り。", V3, "反転の足の決め方は4通り"),
  ("「同じ値段」と見る幅は普段の値幅の4分の1。役割の線は4時間足の普段の値幅1本分まで見て、線の幅は上下3 pips。", V3, "「同じ値段」と見る幅"),
  ("利確の先で大きいと見る線は、1時間足の小さい山谷より大きい線、または利確の前後3 pipsにある大きい線(4時間足の線は、まだ抜かれていない物だけ)。利確の線と6 pips以内は同じ線と数える(記録の列)。", V3, "利確の先の「主な線」"),
  ("支えと抵抗の入れ替わりは、出入りを3本あけて別と数える。", V3, "出入りは3本あけて"),
 ]),
 ("何本さかのぼるか・何本待つか", [
  ("水平の線を拾うのは、4時間足{P:look_h4}本・1時間足{P:look_h1}本・15分足{P:look_m15}本の中。", V3, "水平の線を拾うのは"),
  ("大きい波の始まりは{P:big}本の中(500本・1000本にした時も横に並べる)、押し安値(戻り高値)は直近の5分足{P:pull}本の中で探す。", V3, "大きい波の始まり"),
  ("斜めの線を引く範囲は{P:win1}本・{P:win2}本・{P:win3}本。今の足から{P:line_back}本前までに引けた線も使う。", V3, "線を引く範囲"),
  ("昔の山谷(利確の壁)は、日足{P:lv_d}本・4時間足{P:lv_h4}本の中で探す。", V3, "日足800本"),
  ("抜けて戻るのは5分足{P:wait48}本まで待つ。入る形ができるのは30分まで待つ。", V3, "48本まで待つ"),
  ("抜ける前の「ため」は直前の10本と、その前の10本を比べる。損切りのたまる所は直近100本の中で、普段の値幅の0.5倍を目安に、10本の幅と20本の幅の比が1より小さい事で見る。", V3, "抜ける前の「ため」"),
  ("前に作った道具と同じ波の点は最大1,000本の中で取る。三角を抜けた後は5分足48本まで見る。", V3, "前に作った道具と同じ波の点"),
  ("戻りの帯は、帯まで普段の値幅の半分以内、15分足24本以内に触れる、波の始まりは250本の中(深さ78.6%までは資料)。", V3, "戻りの帯:帯まで"),
  ("斜めの線を読む範囲は24本、首の高さの差は普段の値幅の半分まで。型をゆるく読む時の幅は普段の値幅の半分。旗は、柱を全部(100%)より多く戻したら旗にしない。", V3, "型をゆるく読む時"),
  ("「普段の値幅」は直近{P:atr_n}本の値幅をならした物。三角は2本の線が{P:tri_n}本以上重なる物だけ。", V3, "直近14本"),
 ]),
 ("型とローソク足の形の倍率", [
  ("二つの山(底)は4本以上離れ、高さの差が普段の値幅の{P:double_atr}以内(0.5倍は資料)。4本(5分足なら20分)は私の決め。", TODO, "二つの山は 4 本離れて"),
  ("二つの山の型は、間の振れが普段の値幅の1.5倍以上で「はっきりした型」(2倍にすると{C:a14n}場面のうち{C:a14w}場面、1倍なら{C:a14s}場面が変わる)。", V3, "二つの山(底)の型は"),
  ("波の{P:deep}より深く戻したら「様子見」。", V3, "6割1分8厘"),
  ("型の「平ら」は、2本の線がそろった時から抜けた時までの動きが、そろった時の幅の{P:flat_part}以内。", TODO, "型の「平ら」は"),
  ("三角の線:幅が{P:flag_w}以下ならすぼまる、{P:par_w}までは平行、傾きの差が25%以内は平ら(三角を探す時の見方)。旗は{P:flag_span}本以内。", V3, "三角の形"),
  ("三尊の「はっきりした形」は、頭が肩より普段の値幅の{P:head_atr}以上出て、直前{P:side_bars}本の中で一番高い(安い)事。", V3, "三尊の「はっきりした形」"),
  ("ローソク足の形は、長いひげは実体の2倍、足の幅は普段の値幅の半分以上など(1倍と2倍の大きい足は資料)。二つの山は直近210本の中で探し、間の振れはひげでなく実体で測る(比べる列は普段の値幅の0.5倍)。", V3, "ローソク足の形:"),
  ("抜けを確かめる大きい足は、抜けてから入るまでのどの足でもよい。", V3, "確かめの大きい足は"),
  ("反転の足は、ひげが実体の{P:wick}以上でよいのは、抜けた線の外で閉じた足の時。ほかに数えるのは、ピンバー・包み足・はらみ足(入る向きの色)・大きい陽線か陰線・ひげが実体より長い片ひげの足(ひげは普段の値幅の{P:wick}以上)。体が大きいだけの足は数えない。逆向きの大きい足は、実体が普段の値幅の{P:opp_body}以上。", V3, "反転の足は、ひげが"),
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
  ("上の足の線が「越えられた」は、4時間足・日足の終値が1 pip以上向こうへ出た時。一度だけ越えられて、初めて戻って支えになった線は、主では数えず記録だけ。", TWO, "線の足(4時間足)の終値"),
  ("日足の線も4時間足と同じく、終値でまだ越えられていない山谷と、役割が変わった線(2度以上止まった後に強く抜け、反対側で支えた線)の2つを見る。", TWO, "日足も 4 時間足と同じ"),
  ("2本の線の型の抜けは、線が引けた時より前の抜けからも数える(入る時には線は引けているので、先の足は使わない)。", TWO, "収束の線(2 本の線・型)の抜け"),
  ("抜けが決まった足は、普段の値幅の0.3倍外で閉じた足の次の、さらに外で閉じた足。戻りはその次の足から数える。", TWO, "確かめた足は"),
  ("型の首の抜けも、線と同じく5分足の終値と5分足の普段の値幅で見る。", TWO, "首も、線や三角と同じく"),
  ("間の深さは、型の完成や形の答えには入れない(深さは別の条件で見る。三つの山だけは入れる)。", TWO, "深さを見るのは"),
 ]),
 ("金利などの材料・急落・指標の切り方", [
  ("急落は、直近{P:crash_h}時間の下げが普段の値幅の{P:crash_mult}以上(3倍は資料の「ATR×3以上の急落/急騰検出」(ATRは普段の値幅の事)、24時間は私)。3日・5日は{P:days3}本・{P:days5}本で2倍・3倍。", V3, "急落は"),
  ("キリ番までの近さは、場面の足(5分か15分)の普段の値幅の{P:kiri_near}(3倍は資料)。", V3, "キリ番までの近さ"),
  ("指標は、直近120本の下2割なら「待ち」、48本の進みが0.2以下なら「行ったり来たり」、傾きは10本。", V3, "指標は、直近120本"),
  ("指標は、発表の前後60分を避ける印にする(資料には30分の文もある。60分を選んだのは私)。", V3, "指標は、直近120本"),
  ("円を売る向き(買い)は、値段が158円以上か、直近24時間に要人の強い発言があれば不合格の印(158は資料の帯の下の値段、24時間は私の決め)。", V3, "急落は"),
  ("まとめの点は8つの印と5つの目印の軸で見る。軸は3つ以上で合格、2つ以下で不合格(3と2は資料、軸の中身は私)。", V3, "線は3回抜かれたら"),
  ("日足の大下げは普段の値幅の2倍・3倍、72本・120本で見る。", V3, "日足の大下げは"),
  ("線は3回抜かれたら弱い(資料)。キリ番は20 pips以内を「近い」にする。", V3, "線は3回抜かれたら"),
  ("終わりの時刻が分からない発言は、始まりから{P:remark_min}分までと見る。", V3, "終わりの時刻が分からない"),
  ("平均線は20本と75本、勢いの目安は14本と9本、幅の帯は20本(資料の例の25本の平均線も並べる)。勢いは14本で70以上と30以下(この2つは資料)、もう1つは12本・26本・9本。幅の帯は上下2倍の散らばりで、下の20%(0.2)は狭いと見る。順位は1000本の中。", V3, "平均線は20本と75本"),
  ("世の中の怖がり具合は米国株の指数の20日の動きで見る(資料の不安の指数も並べる)。金利と通貨の強さも{P:fund_days}日。", V3, "世の中の怖がり具合"),
 ]),
 ("入り方の組と数え方", [
  ("水平の線は5分足で追う。線が1時間足・4時間足の時は15分足を使う。60分以内かつ10 pips以内の抜けは、同じ1つの抜け。", V3, "水平の線は5分足で追う"),
  ("入る所・損切り・利確・持ち方の組は、先に1つに決めて数える(入る所は5分足の線の場面の1分足の形、損切りは5分足の山谷の外、利確は一番近い壁、損切りか利確まで持つ)。同じ抜けで何度も入れる時は、先の1回だけ数える。", V3, "組は、1つを主に"),
  ("時間が来ても降りない。同じ1分で損切りと利確の両方に届いたら損切り。", V3, "時間が来ても降りない"),
  ("1回の損は元手の1%と2%の両方を並べる。1万通貨で計算する(あなたの返事の「2」の意味が確かめられていないため)。", V3, "1回の損は元手"),
  ("数える期間は2022-02-11〜2024-01-31(前にも何度も使った期間)。年は2022-02-11〜01-31と02-01〜01-31の2つに分ける。", V3, "勝つために選んだ"),
 ]),
 ("比べるためだけの列(入る・入らないは変えない)", [
  ("降り方は、20本の平均線が逆になったら降りる形も並べる。降りた後の入り直しは1回だけ。", V3, "時間が来ても降りない"),
  ("たまたまでないかは、でたらめに入る形200個と比べる。年ごとに30回以上、2つの年で同じ向き、5%の基準(いくつも比べる分は厳しくする)。勝ちは上位5回を抜いた数も出す。", V3, "1回の損は元手"),
  ("印を付ける区切り:損切りが手数料の3倍未満/線から入る値段が5分足の普段の値幅の1倍・2倍/足の穴は1日以上や1時間足60本の中/押しは1分足2本分/入るまで5分より長い/利確が100 pipsより遠い/損切りが直前の5分足12本の内側。", V3, "勝つために選んだ"),
  ("似た場面を探す時は、5分足72本を線でそろえて比べる(数えには使わない)。", V3, "勝つために選んだ"),
 ]),
]
DOC = [  # 資料か所有者の言葉で決まる物(答えは要らない)
 ("片側のひげの足は、ひげが実体より長い物だけ(資料「片側のヒゲが実体より明確に長い足」)。", V3, "反転の足は、ひげが"),
 ("根拠の軸が2つ以上で合格(資料「ダブル根拠=候補」)。数えるのは入る値段から1時間足の普段の値幅1本分以内の根拠だけ。", V3, "三つの根拠や戻りの帯"),
 ("二つの山・底の型の損切りは、直近の5分足の山谷の外なら合格(あなたの言葉「5分足で合ってる」)。", V3, "損切りは、直近の5分足"),
]
LAST = ("この数字で 1 回数えてよいですか。", V3, "この数字で 1 回数えて")
TOK = re.compile(r"\{([PC]):(\w+)\}")
LIST = H / "draft_count/OWNER_SHEET_v5_list.md"
LIST_HEAD = "# 残りの細かい決め"
FREE = re.compile(r"[1-5]\d?分足|[14]時間足|\d(?=番)|1場面|1つ|1回|1 pip は0\.01円|1本分|4つ|三つ|2本|二つ")


# 仮の id -> (分け, 紙の行にある言葉...)。分け: 資料 / 所有者 / AI
_T = """A00|AI|味方と反対が同じ数
A01|AI|発表の前後60分
A02|AI|急落は、直近
A03|AI|大きい時間の線に「届いた」
A04|AI|キリ番(ちょうどの値段)は
A05|AI|キリ番までの近さ
A06|AI|自分で線を引く時は
A07|AI|戻りが「浅い」
A08|AI|斜めの線が「近くにある」
A09|AI|役割が変わった線が「近い」は
A10|AI|抜ける前の「ため」
A11|AI|役割が変わった線が「近い」は
A12|AI|戻りの帯は、帯まで
A13|AI|二つの山(底)は~ローソク足の形は
A14|AI|二つの山の型は
A15|AI|支えと抵抗の入れ替わり:~出入りを3本
A16|AI|型をゆるく読む時
A17|AI|点の4分の3以上~型の点も左右
A18|AI|反転の足を探す帯
A19|AI|抜けを確かめる大きい足
A20|AI|戻りの深さ
A21|AI|指標は、直近120本
A22|AI|利確の先で大きいと見る線
A23|資料|片側のひげの足は
A24|AI|週・日・4時間・1時間足は左右
A25|AI|水平の線を拾うのは
A26|AI|支えと抵抗の入れ替わり:
A27|AI|より深く戻したら「様子見」
A28|AI|斜めの線を読む範囲
A29|AI|大きい波の始まりは
A30|AI|斜めの線を引く範囲
A31|AI|自分で線を引く時は
A32|AI|三角の線:
A33|AI|線の「止まった」
A34|AI|ローソク足の形は
A35|AI|数える期間は
A36|AI|水平の線は5分足で追う
A37|AI|抜けて戻るのは
A38|AI|抜けた後に戻ったと見る帯
A39|AI|水平の線は5分足で追う
A40|AI|急落は、直近
A41|AI|大きい時間の線に「届いた」
A42|AI|昔の山谷~キリ番(ちょうどの値段)は
A43|AI|大きい波の始まりは
A44|AI|線は3回抜かれたら
A45|AI|抜ける前の「ため」
A46|資料|根拠の軸が2つ以上
A47|AI|「同じ値段」と見る幅
A48|AI|「同じ値段」と見る幅
A49|AI|反転の足を探す帯
A50|AI|抜けた後に戻ったと見る帯~反転の足の決め方は
A51|AI|前に作った道具と同じ波の点
A52|AI|平均線は20本と75本
A53|AI|まとめの点は8つの印
A54|AI|世の中の怖がり具合
A55|AI|日足の大下げ
A56|AI|入る形ができるのは30分
A57|AI|入る所の山と谷は
A58|AI|組は、先に1つに決めて
A59|AI|降り方は、20本の平均線
A60|AI|降り方は、20本の平均線
A61|AI|三角を抜けた後は
A62|AI|たまたまでないかは
A63|AI|1万通貨で計算
A64|AI|組は、先に1つに決めて
A65|AI|先の1回だけ数える
A66|AI|時間が来ても降りない
A67|AI|印を付ける区切り
A68|AI|印を付ける区切り
A69|AI|印を付ける区切り
A70|AI|印を付ける区切り
A71|AI|印を付ける区切り
A72|AI|印を付ける区切り
A73|AI|たまたまでないかは
A74|AI|数える期間は
A75|AI|数える期間は
A76|AI|1万通貨で計算
A77|AI|たまたまでないかは
A78|AI|斜めの線が「近くにある」
A79|AI|型の「平ら」は
A80|AI|三尊の「はっきりした形」
A81|AI|役割が変わった線が「近い」は
A82|所有者|二つの山・底の型の損切り
A83|AI|印を付ける区切り
A84|AI|比べる列は普段の値幅の0.5倍
A85|AI|似た場面を探す時
M01|AI|損切りは、直近の5分足の山
M02|AI|直近14本の値幅
M03|AI|反転の足は、ひげが実体の
M04|AI|逆向きの大きい足は
M05|AI|型の点が「合う」
M06|AI|本以上重なる
M07|AI|同じ線と数える
M08|AI|終わりの時刻が分からない
M09|AI|円を売る向き"""
ASSUMP = {i: (k, a.split("~")) for i, k, a in (x.split("|") for x in _T.splitlines())}
FORMS = {"0.01": ["1 pip", "0.01"], "0.25": ["4分の1", "0.25"], "0.5": ["半分", "0.5"], "0.75": ["4分の3"], "61.8": ["6割1分8厘"], "10": ["10", "1割"], "20": ["20", "2割"], "0.2": ["0.2"]}


def assumptions():
    """仮の一覧(下書きの全行 + 漏れ M)。-> [(id, 項目, 数字, 引用, 引用の場所, プログラム)]"""
    v2 = pd.read_csv(H / "draft_count/ASSUMPTIONS_v5.csv", comment="#", dtype=str, keep_default_na=False)
    A = pd.read_csv(TAB / "step_as_numbers.csv", comment="#", dtype=str, keep_default_na=False).set_index("id")
    new = {(r[2], r[3]) for r in SP.NEW}
    v2 = v2[[(a, b) not in new for a, b in zip(v2.item, v2.value)]]          # NEW を step_fn_docs が読み込んだ後も二重にしない
    ids = [f"A{i:02d}" for i in range(len(v2))] + [i for i in A.index if i.startswith("M")]
    assert set(ids) | {r[0] for r in SP.NEW} == set(ASSUMP), ("紙に行を答えていない仮(または無くなった仮)がある。「通った」にできないので止まる", sorted((set(ids) | {r[0] for r in SP.NEW}) ^ set(ASSUMP)))
    out = []
    for j, i in enumerate(ids):
        item, val = (v2.item.iat[j], v2.value.iat[j]) if i[0] == "A" else (A.at[i, "項目"], A.at[i, "数字"])
        assert i in A.index and A.at[i, "数字"] == val, ("下書きと step_as_numbers の並びが違う。step_as_numbers.py を回し直す", i, val)
        out.append((i, item, val, A.at[i, "引用"], A.at[i, "ファイル:行"], A.at[i, "作るプログラム:行"]))
    for r in SP.NEW:
        out.append((r[0], r[2], r[3], "", "", "draft_count/assump_add_v5.csv(元の文の行は owner_sheet_v5_numbers.csv)"))
    return out


LINES = {}          # 仮の id → 紙の中のその仮の行(番号ではなく行で突き合わせる)


def assump_rows(text):
    miss = []
    """仮 1 つずつに紙の番号を付け、仮の数字が紙のその番号の文に全部あるかを見る。"""
    nums, cur, body = [], "", {}
    for s in text.splitlines():
        m = re.match(r"(資?\d+)\. ", s)
        cur = m[1] if m else cur if s.startswith("   ") else ""
        if cur: body[cur] = body.get(cur, "") + s
    rows = []
    for i, item, val, quote, qat, progline in assumptions():
        kind, anchors = ASSUMP[i]
        nos, mine = [], []
        for a in anchors:
            hit = [k for k, v in body.items() if a in v]
            assert hit, ("紙にこの仮の行が無い", i, item, val, a)
            nos += [k for k in hit if k not in nos]
            mine += [l for l in text.splitlines() if a in l and l not in mine]
        paper = LINES[i] = "".join(mine).replace(",", "")
        core = re.sub(r"S&P500|body05|ならし1/14|K\d+|M\d{3}|e2×s6×t10|e2|\(xA\)|xA|xC|\d+分足|\d+分と\d+分|[14]時間足|1h/4h", "", val)
        for x in re.findall(r"\d+(?:\.\d+)?", core.replace(",", "")):
            x2 = x if re.fullmatch(r"0\d", x) else f"{float(x):g}"
            forms = FORMS.get(x2, []) + [x2, x]
            if not any(re.search(rf"(?<![\d.]){re.escape(f)}(?![\d.])", paper) for f in forms): miss.append((i, item, x, nos))
        cls = {"資料": "資料の文", "所有者": "所有者の言葉", "AI": "AI の仮(資料の数字を一部使う)" if quote else "AI の仮"}[kind]
        rows.append(dict(仮のid=i, 項目=item, 数字=val, 紙の番号=" ".join(nos), 分け=cls, 引用=quote, 根拠の場所=(qat if quote else "") or progline))
    assert not miss, ("仮の数字が紙のその番号に無い", miss)
    return rows


def how(rows, asm):
    """手で書いた数がある行は、何が出来れば照らせるか。"""
    for r in rows:
        no = re.match(r"(資?\d+)\. ", r["紙の文"])
        if not r["手で書いた数"]:
            r["照らし方"], r["照らせるようになる物"] = ("自動(照らし済み)" if r["プログラム"] or r["数の出どころ"] else "数が無い"), ""
            continue
        two = r["元の文書の行"].startswith("TWO_RULES")
        files = sorted({x.split(":")[0].replace("research_pdca/", "") for a in asm if no and no[1] in a["紙の番号"].split() and a["分け"].startswith("AI") for x in a["根拠の場所"].split("; ") if ".py" in x})
        if "流し忘れ" in r["紙の文"] or "探し忘れ" in r["紙の文"]:
            r["照らし方"], r["照らせるようになる物"] = "手(表が出来たら結ぶ)", "tables/step_dw8_main.csv.gz(行の数)"
        elif two:
            r["照らし方"], r["照らせるようになる物"] = "手(つないだ後にプログラムの行を結ぶ)", "step_gb2_cols / step_fr6_cols / step_fs11_cols / step_tr_small を作るプログラム"
        elif files:
            r["照らし方"], r["照らせるようになる物"] = "手(今あるプログラムの行を結べば自動)", " ".join(files[:4])
        else:
            r["照らし方"], r["照らせるようになる物"] = "手で見る", "結ぶ表もプログラムも無い(資料・所有者の文、数え方の決まり)"


import step_os6_spec as SP

for _r in SP.NEW:
    ASSUMP[_r[0]] = (_r[5] if len(_r) > 5 else "AI", [_r[4].split("{")[0][:24]])
NUM, ADD = H / "draft_count/owner_sheet_v5_numbers.csv", H / "draft_count/assump_add_v5.csv"
ADD_COLS = ["item", "value", "basis", "quote", "where_used", "資料", "変えると変わる主の行", "比べた列", "所有者の答え", "出どころ"]


def nums(s):
    s = re.sub(r"`[^`]*`|決まり ?\d+(?:・\d+)*|\d+段階|[A-Za-z_]+\d*[A-Za-z_]*\d*(?:\.\w+)?|\d{4}-\d\d-\d\d[T ]?[\d:]*|(?<!\d)[KDMF]\d+|\d+ ?分足|\d+ ?時間足|\d+ ?(?:分|時間)(?=足|・)", "", s)
    return [x.replace(",", "").rstrip("%") for x in re.findall(r"\d[\d,]*(?:\.\d+)?%?", s)]


def sources():
    """決まりの文の 1 行ずつ: (出所, 文, 仮の id の並び, 決めでない数)。"""
    def tags(t):
        out = {}
        for m in re.finditer(r"(\d+):((?:(?!\s\d+:).)*)", " ".join(t.split())):
            ids, skip = [], []
            for w in m[2].split():
                if w == "x*": skip = ["*"]
                elif w[0] == "x": skip += w[1:].split(",")
                else: ids.append(w)
            out[int(m[1])] = (ids, skip)
        return out

    for f, t in (("draft_count/PREREG_clean.md", SP.P), ("RULES_STAGE2_BY_DESIGNER.md", SP.RULES)):
        tg = tags(t)
        head = SP.P_HEAD if t is SP.P else SP.RULES_HEAD
        for no, line in enumerate((H / f).read_text(encoding="utf-8").splitlines(), 1):
            at = [n for n, h in head.items() if line.startswith(h)]
            ids, skip = tg[at[0]] if len(at) == 1 else ([], [])
            yield f"{f}:{no}", line, ids + [i for (k, h), v in SP.EXTRA.items() if k == ("P" if t is SP.P else "R") and line.startswith(h) for i in v], skip
    files = sorted(x.name[len("items_text_"):-4] for x in (H / "draft_count").glob("items_text_*.csv"))
    assert set(files) == set(SP.ITEMS), ("項目の文の表が増えた(減った)。step_os6_spec.ITEMS に足すまで止まる", files)
    for f in files:
        tg = tags(SP.ITEMS[f])
        t = pd.read_csv(H / f"draft_count/items_text_{f}.csv", dtype=str, keep_default_na=False)
        for no, r in enumerate(t.itertuples(), 1):
            ids, skip = tg.get(no, ([], []))
            yield f"draft_count/items_text_{f}.csv:{no}({r.項目})", f"{r.場所} {r.文}", ids + SP.EXTRA.get((f, no), []), skip
    two = tags(SP.TWO)
    t = pd.read_csv(H / TWO, dtype=str, keep_default_na=False)
    for _, r in t.iterrows():
        yield f"{TWO}:番号{r['番号']}", f"{r['言葉']} {r['決め']}", *two.get(int(r["番号"]), ([], []))


def why_noise(line, x, ids):
    """決めではないと言える理由。言えなければ分けを「未確認」にする(-> 分け, 理由)。"""
    noise = "ただの計算の書き方・記録の数(答えに効かない)"
    if re.match(rf"\s*{re.escape(x)}\. ", line): return noise, "箇条の番号"
    if re.fullmatch(r"20\d\d|0\d", x): return noise, "日付・時刻の書き方の一部"
    m = re.search(rf"(?<![\d.]){re.escape(x)} ?(行|場面|件|枚)(?!以上|以下|まで|目)", line.replace(",", ""))
    if m: return noise, f"出た数の記録(単位「{m[1]}」)。決めではない"
    return "未確認(効かないと言い切れない)", "3人の係は漏れに挙げなかったが、私は1件ずつ確かめていない。" + ("同じ行の決めは紙にある(" + " ".join(ids) + ")" if ids else "行ごと決めではないと私が分けた")


def number_rows(text, asm):
    """決まりの文の数 1 つずつが、紙のどの番号にあるか。無ければ止まる。数の無い行は仮があれば「(選び方)」。"""
    A = {a["仮のid"]: a for a in asm}
    rows, bad = [], []
    for src, line, ids, skip in sources():
        found = nums(line)
        if not found and not ids: continue
        bad += [(src, "仮の id が無い", i) for i in ids if i not in A]
        refs = [A[i] for i in ids if i in A]
        plain = re.sub(r"\s+", " ", line)
        seen = set()
        for x in found or ["(選び方)"]:
            if x in seen: continue
            seen.add(x)
            at = plain.replace(",", "").find(x) if x[0].isdigit() else 0
            snip = plain.replace(",", "")[max(0, at - 18):][:40]
            hit = None
            for a in refs:
                x2 = x if re.fullmatch(r"0\d+", x) else f"{float(x):g}" if x[0].isdigit() else x
                
                if not x[0].isdigit() or any(re.search(rf"(?<![\d.]){re.escape(f)}(?![\d.])", LINES[a["仮のid"]]) for f in FORMS.get(x2, []) + [x2, x]):
                    hit = a; break
            if hit:
                rows.append(dict(出所の行=src, 数字か選び方=x, 元の文=snip, 分け=hit["分け"], 理由="", 根拠の場所=hit["根拠の場所"], 仮のid=hit["仮のid"], 紙の番号=hit["紙の番号"]))
            elif "*" in skip or x in skip or x == "(選び方)":
                rows.append(dict(出所の行=src, 数字か選び方=x, 元の文=snip, **dict(zip(("分け", "理由"), why_noise(line, x, ids))), 根拠の場所="", 仮のid="", 紙の番号=""))
            else:
                bad.append((src, x, snip))
    assert not bad, ("決まりの文の数で、紙のどの番号にも無い物がある。「よい」と言われても承認にならないので止まる", len(bad), bad[:40])
    return rows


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
        rows.append(dict(紙の行=len(out), 紙の文=s, 元の文書の行=where(doc, word) if word else doc,
                         プログラム=" ".join(f"{k}={v}@{src}" for kd, k, v, src in used if kd == "P"),
                         数の出どころ=" ".join(f"{k}={v}@{src}" for kd, k, v, src in used if kd == "C"),
                         手で書いた数=" ".join(hand)))

    groups = [(h, list(L)) for h, L in G]
    for key, head in SP.GROUPS:
        L = [(r[4].replace("{retail", "{C:retail"), "draft_count/PREREG_clean.md" if key != "同じ言葉の決め" else TWO, None) for r in SP.NEW if r[1] == key]
        if key in SP.JOIN: next(g for g in groups if g[0].startswith(SP.JOIN[key]))[1].extend(L)          # 同じ組は 1 つに
        else: groups.append((head, L))
    C = dict(C, rest=(str(sum(len(L) for _, L in groups) + len(DOC)), "紙の ・ と 資 の行の数"))
    for t, d, w in TOP: line(t, d, w)
    out += ["", "## 大きく変わる10個(1番と2番は、資料の文と今の決めが違う所)", ""]
    for no, (a, b, d, w) in enumerate(BIG, 1):
        line(a, d, w, f"{no}. "); line(b, d, w, "   ")
    out.append("")
    line("残りの細かい決めは OWNER_SHEET_v5_list.md に全部書きました({C:rest}個)。読まなくても答えられます(数えて大きく変わった物は上に。数えていない物も多い)。", TODO, "足す(一番大事)")
    line(*LAST)
    out += [LIST_HEAD, ""]
    line("気になる所だけ見てください。下の決めの元になる仮は{C:n_all}個で、資料かあなたの言葉で決まる物は{C:n_doc}個、私(AI)が決めた物は{C:n_ai}個です。1 pip は0.01円。「味方」は入る向きを後押しする材料、「根拠」は入る理由、「帯」は線の上下の幅のある範囲です。", TODO, "足す(一番大事)")
    out.append("")
    no = len(BIG)
    for head, L in groups:
        no += 1
        out.append(f"{no}. {head}")
        if head.startswith("同じ言葉を1つの決まりにした時に、"): line("(この組は、今プログラムに入れている途中です。まだ照らせていません。)", TWO, "作業中", "   ")
        for t, d, w in L:
            line(t, d, w, "   ・")
        out.append("")
    out += ["## 資料どおりの物(答えは要らない)", ""]
    for i, (t, d, w) in enumerate(DOC, 1): line(t, d, w, f"資{i}. ")
    return "\n".join(out) + "\n", rows


def paper():
    return MD.read_text(encoding="utf-8") + LIST.read_text(encoding="utf-8")


def check(text, rows, numbers=None):
    """紙と対応表を、プログラムと表から取り直した数で 1 行ずつ作り直して照らす(1 文字でも違えば止まる)。"""
    want, wrows = build(counts_cache)
    how(wrows, assump_rows(want))
    now = number_rows(text, assump_rows(text))                 # 紙に無い数が 1 つでもあれば、ここで止まる
    if numbers is None:
        saved = list(csv.DictReader(NUM.open(encoding="utf-8")))
        assert saved == [{k: str(v) for k, v in r.items()} for r in now], "数の表(owner_sheet_v5_numbers.csv)が今の文・紙と違う。作り直す"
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
        text = paper()
        assert len(MD.read_text(encoding="utf-8")) <= 1200, ("1枚目が 1,200 字を超えた", len(MD.read_text(encoding="utf-8")))
        number_rows(text, assump_rows(text))
        check(text, rows)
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
    asm = assump_rows(text)
    if "--nums" in sys.argv: number_rows(text, asm); return
    if ASM.exists():                                   # 前に紙へ入れた値と違えば止まる(紙の文を直してから表を消して作り直す)
        old = {r["仮のid"]: r["数字"] for r in csv.DictReader(ASM.open(encoding="utf-8"))}
        diff = [(a["仮のid"], old[a["仮のid"]], a["数字"]) for a in asm if a["仮のid"] in old and old[a["仮のid"]] != a["数字"]]
        assert not diff, ("仮の値が前に紙へ入れた時と違う", diff)
    how(rows, asm)
    numbers = number_rows(text, asm)
    check(text, rows, numbers)
    for f, cols, data in ((NUM, list(numbers[0]), numbers),
                          (ADD, ADD_COLS, [dict(zip(ADD_COLS, [r[2], r[3], "ai_assumption" if len(r) <= 5 else "owner", "", "", "", "数えていない", "", "", f"手順OS6 {r[0]}"])) for r in SP.NEW])):
        with f.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(data)
    with ASM.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(asm[0])); w.writeheader(); w.writerows(asm)
    i = text.index(LIST_HEAD)
    assert i <= 1200, ("1枚目が 1,200 字を超えた", i)
    MD.write_text(text[:i], encoding="utf-8"); LIST.write_text(text[i:], encoding="utf-8")
    with MAP.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    hand = [r for r in rows if r["手で書いた数"]]
    none = [r for r in rows if not r["プログラム"] and not r["数の出どころ"]]
    print("1枚目の字数", i, "| 紙の行", len(rows), "| プログラムで照らした数", sum(len(re.findall(r"\w+=", r["プログラム"])) for r in rows),
          "| 表の数", sum(len(re.findall(r"(?:^| )\w+=", r["数の出どころ"])) for r in rows),
          "| 手書きの数がある行", len(hand), "| 何も照らせない行", len(none), "| 番号の付いた決め", max(int(m[1]) for m in re.finditer(r"^(\d+)\. ", text, re.M)),
          "\n仮", len(asm), {k: sum(a["分け"].startswith(k) for a in asm) for k in ("AI", "資料", "所有者")}, "\n数の表", len(numbers), pd.Series([n["分け"][:4] for n in numbers]).value_counts().to_dict(), "\n番号", sorted({int(m[1]) for m in re.finditer(r"^(\d+)\. ", text, re.M)})[-1], "| 足した仮", len(SP.NEW), "\n照らし方", pd.Series([r["照らし方"] for r in rows]).value_counts().to_dict())


if __name__ == "__main__":
    main()
