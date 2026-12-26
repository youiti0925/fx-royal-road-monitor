"""大きい波の版の報告。
python report.py header   … 何を見たか(版ごとの入りと理由、確かめた物・確かめていない物)。成績は使わない。
python report.py results  … 成績。最初に門(study_gate.require)を通る。門が通るまで動かない。
成績の部分は下書き。本物の値段では一度も動かしていない。"""
import csv
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import study_gate

import numpy as np
import pandas as pd
import arith
import selfcheck
import values as V

CHARTS = STUDY / "charts"                       # この版の見本の絵(charts.py)
CAUSES = "research_pdca/triple2_draft/causes/causes.md"      # CORE K67: 前の調査の原因と対策
# CORE K38: 所有者の形ごとに、見るか・見ないか・コードの場所・根拠Bに数えるか
COVERAGE = (("二番底・二番天井", "見る", "finder.py pattern_rows", "数える"), ("3回の底・天井", "見る(2回以上の試しの中)", "finder.py pattern_rows", "数える"),
            ("三尊・逆三尊", "見る", "finder.py pattern_rows", "数える"), ("上昇フラッグ・下降フラッグ", "見る(戻りの向きに傾く平行だけ)", "shapes.py classify", "数える"),
            ("片側が平らな三角(抜ける側が平ら)・両側がせばまる三角", "見る", "shapes.py classify", "数える"), ("片側が平らな三角(抜ける側と反対が平ら)", "見ない", "", ""),
            ("くさび", "見る", "shapes.py classify", "数える"), ("横ばいの箱", "見ない", "", ""),
            ("抜けて戻って反発(第2波)", "見る(二番底・三尊だけ。旗・三角・くさびでは見ない)", "finder.py pattern_rows", "数える"))
# CORE K22: 引く線と引かない線
LINES = (("支えの斜め線・抑えの斜め線", "引く。2番の質問・5軸の線・収束で使う"), ("水平の線(ネック・損切り・利確の値段)", "引く。3回以上止まった物を2番の質問と5軸の線で使う"),
         ("レジサポ転換の線", "引く。根拠Cで使う"), ("日足・週足の山谷とキリ番", "すぐ先の壁として使う"), ("ネック", "引く。水平だけ"), ("チャネル線", "引かない"))
VERSION_NAMES = {False: "版1: 売りも買いと同じ", True: "版2: 売りは4時間足に合わせる"}


def reason(row):
    """入る理由を普通の言葉で。row は run.table の1行。"""
    buy = row["side"] == "long"
    if row["kind"] == "S":
        how = "旗・三角・くさびの線を終値で抜けた"
    elif row["kind"] == "T":
        how = "旗・三角・くさびの抜けた線まで戻って反発した"
    else:
        how = f"{'二番底・三尊' if buy else '二番天井・三尊'}のネックを終値で抜けた"
        how += "。抜けてすぐ" if row["kind"] == "A" else "。戻って反発してから"
    out = f"{row['帯']}で、{how}"
    return out + (f"。帯の中の反転の足: {row['反転の足']}({str(row['反転の足が閉じた時'])[:16]})" if row["反転の足"] else "")


def rule_counts(t):
    """決まりごとの、残った入りの中の数。K03・K05・K06・K10・K12 の報告の行。"""
    n = len(t)
    on = lambda c: int(t[c].astype(bool).sum())
    band = t[(t.entry >= V.nums("N16", r"(\d+) から (\d+)")[0]) & (t.entry <= V.nums("N16", r"(\d+) から (\d+)")[1])]
    ups = [sum(1 for c in ("向き_W", "向き_D", "向き_H4") if r[c] == "上") for r in t.to_dict("records")]
    downs = [sum(1 for c in ("向き_W", "向き_D", "向き_H4") if r[c] == "下") for r in t.to_dict("records")]
    return ["■ 決まりごとの数",
            f"- 発表の前後 {V.ROWS['N15']} の中の入り: {on('発表の幅の中')}/{n}(幅は所有者が未決)。予定表の外の入り: {int((t['予定表'] != 'あり').sum())}/{n}",
            f"- 介入の帯({V.ROWS['N16']}円)の中の入り: {len(band)}/{n}" + "".join(f"、{r.entry_no}番 {'買い' if r.side == 'long' else '売り'} {r.entry}" for r in band.itertuples()) + "。要人発言は未収集",
            f"- 急な値動きの最中の入り: 5分足 {on('急な値動き')}/{n}、4時間足・日足 {on('大きい足の急な値動き')}/{n}(決め方は {V.ROWS['N14']}、{V.ROWS['N45']}。AI の仮定、所有者は未決)",
            f"- すぐ先の壁まで {V.ROWS['N12']} の入り: {int((t['手前の壁ATR'] <= V.num('N12', r'ATR×([0-9.]+)')).sum())}/{n}(測った ATR は入る足の5分足。AI の仮定)",
            f"- 週足・日足・4時間足の向きが食い違う入り: {sum(1 for u, d in zip(ups, downs) if u and d)}/{n}(どれに従うかは所有者が未決)",
            f"- 資料どおりのトリプル根拠(帯50〜61.8%・二番底か三尊・役目が逆の線の3つ全部): {on('資料どおりのトリプル')}/{n}。そのほかは別の組",
            f"- 日足がレンジの入り(別の組): {on('日足がレンジ')}/{n}。上の足(週足・日足・4時間足・1時間足)が食い違う入り(別の組): {on('上の足が食い違う')}/{n}",
            f"- 8項目に反対がある入り: {int((t['点_K48_反対の項目'] != 'なし').sum())}/{n}。水平の線と転換の線の4つの答えは、入りごとに点として書くだけで、ふるい落としていない(所有者は未決)"]


def undecided():  # CORE K41
    """AI が選んだ値で、所有者が決めていない物の一覧(ピンバーのひげの比、線に触れたとする幅、指標の設定など)。"""
    with open(STUDY / "ASSUMPTIONS.csv", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["basis"] not in ("owner", "material")]
    return [f"■ AI が選んだ値(所有者は未決) {len(rows)} 個"] + [f"- {r['item']}: {r['value']}" for r in rows]


def coverage():  # CORE K38
    return ["■ 見る形・見ない形"] + [f"- {a}: {b}{'。根拠Bに' + d if d else ''}{'(' + c + ')' if c else ''}" for a, b, c, d in COVERAGE] \
        + ["■ 引く線・引かない線"] + [f"- {a}: {b}" for a, b in LINES]


def header(table, name=""):  # CORE K64, K68
    """CORE K64: 通貨の組・足・期間・件数・数えた入りごとの理由を、普通の日本語で出す。"""
    out = ["■ 何を見たか " + name,
           # CORE K68: 王道(波の形)の調査が先。時間帯の手法はこの調査では使わない
           "調査の種類: 王道(4時間足の波 → 5分足の形の抜け)。時間帯を選んで入る手法は使っていない",
           f"通貨の組: {V.ROWS['D01']}", "足: 大きい波は4時間足、入るのは5分足", f"期間: {V.ROWS['D02']}",
           f"値段: {V.ROWS['D03']}", f"発表の前後を避ける幅: {V.ROWS['N15']}(所有者は未決)", f"件数: {len(table)} 回",
           f"費用の決め方: {V.ROWS['T06']}(楽天の実際の費用は未確認)", f"前の調査の原因と対策: {CAUSES}",
           *rule_counts(table), "", "■ 入る理由(1回ずつ)"]
    for r in table.fillna("").to_dict("records"):
        out.append(f"{r['entry_no']}番 {'買い' if r['side'] == 'long' else '売り'} {str(r['time'])[:16]}(世界標準時): {reason(r)}")
    return "\n".join(out + coverage() + undecided())


def checked_lists(table, fidelity=STUDY / "FIDELITY.csv"):  # CORE K69
    """CORE K69: 確かめた物と確かめていない物を分けて出す。弱い所を先に書く。"""
    with open(fidelity, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = [r["id"] for r in rows if r["status"] == "missing"]
    done = [r["id"] for r in rows if r["status"] == "implemented"]
    n = len(table)
    lines = ["■ 確かめていない・分からない物", f"- 資料の項目でできていない物 {len(missing)} 個: {' '.join(missing)}(FIDELITY.csv)"]
    if n:
        lines += [f"- ファンダ: 未収集 {int((table['ファンダ'] == '未収集').sum())}/{n}",
                  f"- 要人発言: 未収集 {int((table['要人発言'] == '未収集').sum())}/{n}",
                  f"- 抜けた先の損切りの溜まり: 測れない {int((table['損切りの溜まり'] == '測れない').sum())}/{n}"]
    lines += ["- 元のスライド2つ(.pptx)は未読(SOURCES.md)",
              f"- AI が見た記録の無い絵: {len(selfcheck.unchecked(CHARTS, STUDY / 'charts/selfcheck.csv'))} 件(code/selfcheck.py)",
              "■ 確かめた物", f"- コードがある資料の項目 {len(done)} 個: {' '.join(done)}(FIDELITY.csv)",
              f"- 入り {n} 回を1分足から作り直せる(code/repro.py)"]
    return "\n".join(lines)


# ---------------------------------------------------------------- ここから下は門が通ってから
# 1回の結果・比べる相手・幅の計算は arith.py(小さい波と同じ物の写し)。48回目の点検で見つかった間違いは、そこで直した
KINDS = (("A", "抜けてすぐ"), ("B", "戻ってから"), ("S", "旗・三角・くさびの抜け"), ("T", "旗・三角・くさびの戻り"))


def params():
    """比べる相手の決まりの数字。資料と ASSUMPTIONS.csv の物。"""
    low, high = V.nums("T03", r"ATR×([\d.]+) から ([\d.]+)")
    return dict(arith.DEFAULTS, fake_lo=low, fake_hi=high, fake_bars=V.whole("T03", r"(\d+)本"), brk=V.num("E01", r"ATR×([\d.]+)"))


def to_rows(table):
    """入りの表 → 計算に渡す行。"""
    return [dict(sign=1 if r["side"] == "long" else -1, time=np.datetime64(pd.Timestamp(r["time"])), entry=r["entry"], stop=r["stop"], goal=r["g1"], wave_start=r["wave_start"],
                 wave_end=r["wave_end"], level=r["neck"], way="抜け" if r["kind"] in ("A", "S") else "戻り", ladder="E") for r in table.to_dict("records")]


class Market:
    """比べる相手に要る物。q は1分足の買値と売値、blocked は判断の時が発表の前後なら True を返す物、h4 は4時間足の (終わりの時刻, 向き)。"""

    def __init__(self, q, entry, near_release, h4):
        self.q, self.near_release = q, near_release
        calm = np.array([not near_release(t) for t in q["t"].astype("datetime64[m]")])
        n = np.searchsorted(h4[0], q["t"], side="right")
        way = np.where(n > 0, np.asarray(h4[1])[np.maximum(n - 1, 0)], 0)
        self.calm, self.same_way = {1: calm, -1: calm}, {k: calm & (way == k) for k in (1, -1)}
        self.arrays = dict({k: entry[k].values.astype(float) for k in ("o", "h", "l", "c", "atr")}, end=entry.end.values)

    def entry_bars(self, ladder):
        return self.arrays


def win_table(trades, by):  # CORE K65
    """CORE K65: 勝率の横に、損益がゼロになる勝率を必ず並べる。ゼロになる勝率は、負けの平均の損 ÷(負けの平均の損+勝ちの平均の得)。
    費用を引いて得なら勝ち。期間の終わりで閉じた物も入れる。入らなかった物は r0 が空。"""
    rows = []
    for key, g in trades.groupby(by, sort=True):
        r = g.r0.dropna().astype(float).values
        even = arith.breakeven(r)
        rows.append({by: key, "件数": len(r), "勝ち": int((r > 0).sum()), "負け": int((r <= 0).sum()), "入らなかった": len(g) - len(r),
                     "勝率%": round(100 * (r > 0).mean(), 1) if len(r) else None,
                     "損益がゼロになる勝率%": None if even is None else round(100 * even, 1),
                     "損益÷損切り幅の平均(差だけ)": round(r.mean(), 3) if len(r) else None,
                     "同(さらに1pip)": round(float(g.r1.mean()), 3) if len(r) else None})
    return pd.DataFrame(rows)


def compare_line(label, sets, real):  # CORE K65
    """比べる相手(偶然・にせの線)の1行。sets は組ごとの [件数, 勝率, 損益がゼロになる勝率, 差だけ, さらに1pip]。勝率の横に必ず損益がゼロになる勝率。"""
    t = pd.DataFrame(sets, columns=["件数", "勝率%", "損益がゼロになる勝率%", "損益÷損切り幅(差だけ)", "同(さらに1pip)"])
    mid = " ".join(f"{k} {v}" for k, v in t.median().round(3).items())
    return f"■ {label}({len(t)}組)の中央の値: {mid} / 本物以上の組の割合: {(1 + (t.iloc[:, 3] >= real).sum()) / (len(t) + 1):.3f}"


def review_table(trades):
    """10段階の10番の振り返りの表。機械で埋められる列だけ埋め、人が見る列は空にする。"""
    cols = [c for c in trades.columns if c.startswith("8_")]
    out = trades[["entry_no", "time", "result"]].copy()
    out["そろっていた物"] = [" ".join(c[2:] for c in cols if r[c] == 1) for r in trades.to_dict("records")]
    out["欠けていた・反対の物"] = [" ".join(c[2:] for c in cols if r[c] != 1) for r in trades.to_dict("records")]
    out["上の足に逆らったか"] = trades["8_上の足"] == -1
    out["ファンダに逆らったか"] = "不明(未収集)"
    for c in ("入るべきでなかった条件", "損切りの位置は悪かったか", "入る位置は悪かったか", "原因と対策"):
        out[c] = ""
    return out


def m1_quotes(P):
    """1分足の買値と売値の4本値。期間の中だけ読んで切る。"""
    from common import DATA
    cols = dict(bo="BidOpen", bh="BidHigh", bl="BidLow", bc="BidClose", ao="AskOpen", ah="AskHigh", al="AskLow", ac="AskClose")
    out = []
    for year in range(int(str(P.start)[:4]), int(str(P.end)[:4]) + 1):
        d = pd.read_csv(DATA / f"USDJPY_m1_{year}.csv.gz", usecols=["DateTime", *cols.values()])
        d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(d[(d.t >= P.start) & (d.t < P.end)])
    d = pd.concat(out).sort_values("t").reset_index(drop=True)
    assert d.t.max() < pd.Timestamp("2025-07-01")
    return dict(t=d.t.values, **{k: d[c].values.astype(float) for k, c in cols.items()})


def calendar_covers(book):
    """発表の表が期間をおおっていなければ止まる。"""
    import record as Rc
    gap = dict(FOMC=70, BOJ=70, ECB=70, BOE=70, NFP=45, CPI=45, GDP=45, PCE=45)
    arith.check_calendar([(e["event"], e["date_utc"]) for e in book.events], Rc.CAL_TYPES, book.P.start, book.P.end, (Rc.CAL_FROM, Rc.CAL_TO), gap)


def analyse(rng, market, table, draws, p):
    """入り方ごと(A・B・S・T。混ぜない)の結果。{名前: (入りの表, arith.cell の結果)}。"""
    out = {}
    for kind, name in KINDS:
        d = table[table.kind == kind].reset_index(drop=True)
        out[f"{kind} {name}"] = (d, arith.cell(rng, market, to_rows(d), draws, (0, 1), p))
    return out


def show_all(got):
    """結果の文。最後に、向き・根拠の数・5軸の数・年で分けた表と、場面の1回目だけの表(R04・R05)。"""
    out, done = [], []
    for name, (d, c) in got.items():
        out += arith.show(name, c)
        if c:
            done.append(d.assign(result=c["real"].hit.values, r0=arith.cost_r(c["real"], 0), r1=arith.cost_r(c["real"], 1)))
    if done:
        t = pd.concat(done).sort_values("time")
        t = t.assign(年=t.time.astype(str).str[:4], 全部="全部")
        for by in ("side", "根拠の数", "5軸の数", "年"):
            for kind, g in t.groupby("kind"):
                out += [f"■ 参考: {kind} を {by} で分けた表", win_table(g, by).to_string(index=False)]
        out += ["■ 参考: 場面の1回目だけ", win_table(t.drop_duplicates(["side", "end_i"]), "全部").to_string(index=False)]
        return out, t
    return out, None


def results():
    study_gate.require(STUDY)                      # 門が通らなければここで止まる。これより前に何も読まない
    import os
    assert not (os.environ.get("BW_OVERRIDE") or os.environ.get("BW_PAIR")), "数え比べ用の切り替えを付けたまま成績は出せない"
    arith.check_fingerprints(STUDY, (STUDY / "PREREG.md").read_text(encoding="utf-8-sig"))
    import run
    judge = run.Q.load()
    calendar_covers(judge.book)
    bars = judge.book.bars
    times = np.array([np.datetime64(f"{e['date_utc']}T{e['time_utc']}") for e in judge.book.events if e["time_utc"] and e["event"] in run.Rc.USD_JPY])
    gap = np.timedelta64(int(run.Rc.EVENT_MIN), "m")
    near = lambda t: bool((np.abs(times - np.datetime64(t)) <= gap).any())
    import finder
    h4 = (bars["H4"].end.values, [{"up": 1, "down": -1}.get(x, 0) for x in finder.push_states(bars["H4"], judge.book.P.k_h4)[0]])
    market = Market(m1_quotes(judge.book.P), bars["E"], near, h4)
    draws, seed = V.whole("T01", r"(\d+)回"), V.whole("T04")
    for sell4h, name in VERSION_NAMES.items():
        table = run.table(judge, judge.choose(sell4h))
        print(header(table, name))
        print(checked_lists(table))
        text, trades = show_all(analyse(np.random.default_rng(seed), market, table, draws, params()))
        print("\n".join(text))
        if trades is not None:
            print(review_table(trades).to_string(index=False))


def records():
    import run
    judge = run.Q.load()
    return {name: run.table(judge, judge.choose(sell4h)) for sell4h, name in VERSION_NAMES.items()}


if __name__ == "__main__":
    if sys.argv[1:] == ["results"]:
        results()
    elif sys.argv[1:] == ["header"]:
        for name, t in records().items():
            print(header(t, name))
            print(checked_lists(t))
    else:
        print(__doc__)
