"""大きい波の版の報告。
python report.py header   … 何を見たか(場面と入る理由、確かめた物・確かめていない物)。成績は使わない。
python report.py results <表.csv> … 成績の表。最初に門(study_gate.require)を通る。門が通るまで動かない。
この中では勝ち負けを判定しない(判定の表は、門が通った後に別に作る)。"""
import contextlib
import csv
import io
import sys
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import selfcheck
import study_gate
import values as V

CHARTS = STUDY.parent / "triple2_draft/round29"          # 今の見本の絵(charts/)と、見た記録(selfcheck.csv)


def reason(row):
    """入る理由を普通の言葉で。row は record.table の1行。"""
    parts = [f"{row['帯']}で、{'二番底・三尊' if row['side'] == 'long' else '二番天井・三尊'}のネックを終値で抜けた"]
    parts.append("抜けてすぐ" if row["kind"] == "A" else "戻って反発してから")
    if row["反転の足"]:
        parts.append(f"帯の中の反転の足: {row['反転の足']}")
    return "。".join(parts)


def header(table):  # CORE K64, K68
    """CORE K64: 通貨の組・足・期間・件数・数えた入りごとの理由を、普通の日本語で出す。"""
    cost = "費用は入れていない"
    out = ["■ 何を見たか",
           # CORE K68: 王道(波の形)の調査が先。時間帯の手法はこの調査では使わないことを、何を見たかの先頭に出す
           "調査の種類: 王道(4時間足の波 → 15分足の二番底・三尊のネック抜け)。時間帯を選んで入る手法は使っていない",
           f"通貨の組: {V.ROWS['D01']}", "足: 大きい波は4時間足、入るのは15分足", f"期間: {V.ROWS['D02']}",
           f"値段: {V.ROWS['D03']} / {cost}",
           f"件数: {table['scene'].nunique()} 場面、入る回数 {len(table)}", "", "■ 入る理由(1回ずつ)"]
    for r in table.fillna("").to_dict("records"):
        out.append(f"場面{r['scene']} {'買い' if r['side'] == 'long' else '売り'} {str(r['time'])[:16]}(世界標準時): {reason(r)}")
    return "\n".join(out)


def checked_lists(table, fidelity=STUDY / "FIDELITY.csv"):  # CORE K69
    """CORE K69: 確かめた物と確かめていない物を分けて出す。どの行も、元のファイルか数を付ける。弱い所を先に書く。"""
    with open(fidelity, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = [r["id"] for r in rows if r["status"] == "missing"]
    done = [r["id"] for r in rows if r["status"] == "implemented"]
    n = len(table)
    return "\n".join([
        "■ 確かめていない・分からない物",
        f"- 資料の項目でできていない物 {len(missing)} 個: {' '.join(missing)}(FIDELITY.csv)",
        f"- ファンダ: 未収集 {int((table['ファンダ'] == '未収集').sum())}/{n}(記録の表)",
        f"- 指標の予定表が無い入り: {int((table['予定表'] == '表なし').sum())}/{n}(big_wave/data/calendar.csv)",
        f"- 要人発言は予定表に無い入り: {int((table['指標_表に無い物'] != '').sum())}/{n}(記録の表)",
        f"- 要人発言: 未収集 {int((table['要人発言'] == '未収集').sum())}/{n}(記録の表)",
        f"- 抜けた先の損切りの溜まり: 測れない {int((table['損切りの溜まり'] == '測れない').sum())}/{n}(記録の表)",
        "- 元のスライド2つ(.pptx)は未読(SOURCES.md)",
        f"- AI が見た記録の無い絵: {len(selfcheck.unchecked(CHARTS / 'charts', CHARTS / 'selfcheck.csv'))} 件(code/selfcheck.py)",
        "■ 確かめた物",
        f"- コードがある資料の項目 {len(done)} 個: {' '.join(done)}(FIDELITY.csv)",
        f"- 場面の作り直し: {table['scene'].nunique()} 場面・{n} 回(code/repro.py)"])


def win_table(trades, by):  # CORE K65
    """CORE K65: 勝率の横に、その利確と損切りの比で損益がゼロになる勝率を必ず並べる。
    trades の列: result(win / loss / open)、rr(利確÷損切り)、by の列。未決着は勝率に入れない。"""
    rows = []
    for key, g in trades.groupby(by, sort=True):
        done = g[g.result.isin(["win", "loss"])]
        wins = int((done.result == "win").sum())
        rows.append({by: key, "件数": len(g), "勝ち": wins, "負け": len(done) - wins, "未決着": len(g) - len(done),
                     "勝率%": round(100 * wins / len(done), 1) if len(done) else None,
                     "損益がゼロになる勝率%": round(float((100 / (1 + done.rr)).mean()), 1) if len(done) else None})
    return pd.DataFrame(rows)


def review_table(trades):
    """10段階の10番の振り返りの表。機械で埋められる列だけ埋め、人が見る列(損切り・入る位置)は空にする。"""
    cols = [c for c in trades.columns if c.startswith("8_")]
    out = trades[["scene", "time", "result"]].copy()
    out["そろっていた物"] = [" ".join(c[2:] for c in cols if r[c] == 1) for r in trades.to_dict("records")]
    out["欠けていた・反対の物"] = [" ".join(c[2:] for c in cols if r[c] != 1) for r in trades.to_dict("records")]
    out["上の足に逆らったか"] = trades["8_上の足"] == -1
    out["ファンダに逆らったか"] = "不明(未収集)"
    for c in ("入るべきでなかった条件", "損切りの位置は悪かったか", "入る位置は悪かったか", "原因と対策"):
        out[c] = ""
    return out


def results(path):
    study_gate.require(STUDY)                      # 門が通らなければここで止まる
    trades = pd.read_csv(path, encoding="utf-8-sig")
    print(header(trades))
    print(checked_lists(trades))
    for by in ("kind", "軸の数", "side"):
        print(win_table(trades, by).to_string(index=False))
    print(review_table(trades).to_string(index=False))


def records():
    import record as Rc
    with contextlib.redirect_stdout(io.StringIO()):
        book, _, d = Rc.load()
    return Rc.table(book, d)


if __name__ == "__main__":
    if sys.argv[1:2] == ["header"]:
        t = records()
        print(header(t))
        print()
        print(checked_lists(t))
    elif sys.argv[1:2] == ["results"] and len(sys.argv) == 3:
        results(sys.argv[2])
    else:
        print(__doc__)
