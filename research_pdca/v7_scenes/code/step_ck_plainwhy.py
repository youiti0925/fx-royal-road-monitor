"""実験。観測専用 / 売買未使用。つないだ理由の文の直し(○× は変えない。勝ち負けは読まない)。つなぎ(step_ck_join3)の理由がそろった後に 1 回呼ぶ。
・K54 は損切りの置き場所の文を値の表から作る(k54_why)。
・ほかの項目は、表の名前・列の名前・英字の言葉が残る行だけ、同じ言葉の表(答えが同じ行)に替える。K01 は理由が新しいので言葉だけ直す。"""
import re
from pathlib import Path
import pandas as pd

BAD = re.compile(r"step_|_cols|(?<![A-Za-z])ax_|\.csv|K\d\d_|[A-Za-z]+_[A-Za-z0-9_]*[A-Za-z]|\b(?:answer|new|old|main|why)\b")
SWAP = [(r"。前の表\(step_bn_items2\)の理由のまま", ""), (r"step_\w+ の列 \w+\(線の場面と同じ決まり\)。(?:前の答え|今の向きの答え)=[^:]*: ", ""), ("no_change", "変更なし"), ("tightening_step", "引き締めへ一歩"), ("easing_kept", "緩和を続ける"),
        (r" hike ", " 利上げ "), (r" cut ", " 利下げ "), (r" hold ", " 据え置き "), ("GDP_advance", "GDP(速報値)"), ("GDP_second", "GDP(改定値)"), ("GDP_third", "GDP(確報値)")]
KEEP_TEXT = ("K01",)          # 言葉の表より後に理由が作り直された項目(言葉の表の中身が古い)


def k54_why(tab):
    """K54 の理由(損切りの置き場所)を、値の表から作る(言葉の表の書き方に頼らない)。-> {id: 文}。作れない行は入れない。
    元: 主の表(向き・入る値段・損切り)、step_wd2_values(元の山谷の値段と時刻)、step_wd3_k54add(後で足した行)、step_wd4_k54mark(目印を越えていた行)。時刻は日本時間。"""
    rd = lambda n: pd.read_csv(Path(tab) / n, comment="#", dtype=str, keep_default_na=False)
    V = rd("step_wd2_values.csv.gz"); vals = {}
    for i, k, name, v in zip(V["id"], V["項目"], V["値の名前"], V["値"]):
        if k == "K54": vals.setdefault(i, {})[name] = v
    add, mark = rd("step_wd3_k54add.csv").set_index("id"), rd("step_wd4_k54mark.csv").set_index("id")

    def jst(s):
        t = pd.Timestamp(s.replace("T", " ")[:16]) + pd.Timedelta(hours=9); return f"{t.month}/{t.day} {t:%H:%M}"

    out = {}
    for r in rd("step_dw7_main.csv.gz").itertuples():
        i, up = r.id, r.向き == "買い"
        if not r.損切り: continue
        sl, px = float(r.損切り), float(r.入る値段); side = "下" if up else "上"
        if i in mark.index:
            hill, broke = ("谷", "割った") if up else ("山", "越えた")
            where = f"目印の{hill}{float(mark.at[i, '目印']):.3f}を{broke}ので、その先の一番端{float(mark.at[i, '一番端']):.3f}の1pip外"
        elif i in vals:
            where = f"{jst(vals[i]['山谷の時刻'])}の山谷{float(vals[i]['山谷の値段']):.3f}の外"
        elif i in add.index:
            sure = add.at[i, "元は確定した5分足の山谷"] == "○"
            where = f"{jst(add.at[i, '元の5分足'])}の{'山谷' if sure else '足の端(山谷はまだ未確定)'}{float(add.at[i, '元の値段']):.3f}の外"
        else: continue
        out[i] = f"損切りの置き場所: 損切り{sl:.3f}。{where}。入る値段{px:.3f}の{side}へ{100 * abs(px - sl):.1f}pips"
    return out


def fix(t):
    for a, b in SWAP: t = re.sub(a, b, t)
    return t


def plain(got, tab):
    """got = {列: {id: 値}}。理由の欄だけ書き換える。-> 替えた行の数 {項目: n}、直せず残った行 [(項目, id, 文)]"""
    w = pd.read_csv(Path(tab) / "step_wd_words_v3.csv.gz", comment="#", dtype=str, keep_default_na=False)
    words = {(i, k): (a, t) for i, k, a, t in zip(w["id"], w["項目"], w["答え"], w["理由_言葉"])}
    n, left = {}, []; k54 = k54_why(tab)
    for col in [c for c in got if c.endswith("_理由")]:
        k = col[:-3]
        for i, t in got[col].items():
            a, new = got.get(k, {}).get(i), t
            v = words.get((i, k))
            if k == "K54":
                if i in k54: new = f"{k54[i]}→{a}"
                else: left.append((k, i, "元の値が無い"))
            else:
                if v and v[0] == a and k not in KEEP_TEXT and BAD.search(t): new = v[1]
                new = fix(new)
            if new != t: got[col][i] = new; n[k] = n.get(k, 0) + 1
            if BAD.search(new): left.append((k, i, new))
    return n, left
