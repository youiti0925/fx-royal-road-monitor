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
def resolve(m1, spread, side, decided, entry, stop, target):
    """R01・R02・T06: 判断の時より後の1分足で、損切りと利確の先に届いた方。同じ1分足なら負け。
    m1 は t, h, l の表、spread は判断の時の買値と売値の差(値段)。戻り値: (結果, 費用を引いた損益÷損切り幅 の2通り)。"""
    after = m1[m1.t >= decided]
    sign = 1 if side == "long" else -1
    hit_stop = (after.l <= stop) if sign > 0 else (after.h >= stop)
    hit_target = (after.h >= target) if sign > 0 else (after.l <= target)
    first = lambda s: int(np.argmax(s.values)) if s.any() else len(s)
    s, t = first(hit_stop), first(hit_target)
    if s == t == len(after):
        return "open", None, None
    result, price = ("loss", stop) if s <= t else ("win", target)
    risk = abs(entry - stop)
    net = lambda pips: float((sign * (price - entry) - spread - pips / 100) / risk)     # 1pip = 0.01円(ドル円)
    return result, net(0), net(1)


def random_entries(rng, bars, blocked, trade, draws):
    """T01・T02: 同じ暦の月の入る足を無作為に引き、向き・損切り幅・利確幅は本物と同じにする。
    blocked は入れない足(発表の前後)の True/False。"""
    m15 = bars["E"]
    month = pd.Timestamp(trade["time"]).strftime("%Y-%m")
    pool = np.nonzero((m15.end.dt.strftime("%Y-%m") == month).values & ~blocked)[0]
    sign = 1 if trade["side"] == "long" else -1
    risk, reward = abs(trade["entry"] - trade["stop"]), abs(trade["g1"] - trade["entry"])
    for i in rng.choice(pool, size=draws):
        price = float(m15.c.iat[i])
        yield dict(side=trade["side"], time=str(m15.end.iat[i]), entry=price, stop=price - sign * risk, g1=price + sign * reward)


def fake_line_entries(rng, bars, trade, draws):
    """T03: 本物の首をずらした線を、同じ波の一番深い足の後で最初に終値で抜けた足。抜けなければ、その回は無し(None)。"""
    low_high = V.nums("T03", r"ATR×([\d.]+) から ([\d.]+)")
    window = V.whole("T03", r"(\d+)本")
    margin = V.num("E01", r"ATR×([\d.]+)")
    m15 = bars["E"]
    sign = 1 if trade["side"] == "long" else -1
    low_i = int(trade["low_i"])
    atr = float(m15.atr.iat[low_i])
    risk, reward = abs(trade["entry"] - trade["stop"]), abs(trade["g1"] - trade["entry"])
    for _ in range(draws):
        line = trade["neck"] + rng.choice((-1, 1)) * rng.uniform(*low_high) * atr
        close = m15.c.values[low_i + 1:low_i + 1 + window]
        over = np.nonzero(sign * (close - line) >= margin * atr)[0]
        if not len(over):
            yield None
            continue
        i = low_i + 1 + int(over[0])
        price = float(m15.c.iat[i])
        yield dict(side=trade["side"], time=str(m15.end.iat[i]), entry=price, stop=price - sign * risk, g1=price + sign * reward)


def win_table(trades, by):  # CORE K65
    """CORE K65: 勝率の横に、損益がゼロになる勝率を必ず並べる。未決着は勝率に入れない。"""
    rows = []
    for key, g in trades.groupby(by, sort=True):
        done = g[g.result.isin(["win", "loss"])]
        wins = int((done.result == "win").sum())
        rows.append({by: key, "件数": len(g), "勝ち": wins, "負け": len(done) - wins, "未決着": len(g) - len(done),
                     "勝率%": round(100 * wins / len(done), 1) if len(done) else None,
                     "損益がゼロになる勝率%": round(float((100 / (1 + done.rr)).mean()), 1) if len(done) else None,
                     "損益÷損切り幅の平均(差だけ)": round(float(done.r0.mean()), 3) if len(done) else None,
                     "同(さらに1pip)": round(float(done.r1.mean()), 3) if len(done) else None})
    return pd.DataFrame(rows)


def tables(trades):
    """R04・R05: 全部、入り方ごと、向き、根拠の数、5軸の数、年、場面の1回目だけ。"""
    t = trades.assign(全部="全部", 年=trades.time.str[:4])
    first = t.sort_values("time").drop_duplicates(["side", "end_i"])
    for by in ("全部", "kind", "side", "根拠の数", "5軸の数", "年"):
        print(win_table(t, by).to_string(index=False))
    print("■ 場面の1回目だけ")
    print(win_table(first, "全部").to_string(index=False))


def compare_line(label, sets, real):  # CORE K65
    """比べる相手(偶然・にせの線)の1行。sets は組ごとの [件数, 勝率, 損益がゼロになる勝率, 差だけ, さらに1pip]。勝率の横に必ず損益がゼロになる勝率。"""
    t = pd.DataFrame(sets, columns=["件数", "勝率%", "損益がゼロになる勝率%", "損益÷損切り幅(差だけ)", "同(さらに1pip)"])
    mid = " ".join(f"{k} {v}" for k, v in t.median().round(3).items())
    return f"■ {label}({len(t)}組)の中央の値: {mid} / 本物以上の組の割合: {(t.iloc[:, 3] >= real).mean():.3f}"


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


def spreads(P):
    """判断の時の直前の1分足の 売値−買値。期間の中だけ読んで切る。"""
    from common import DATA
    out = []
    for year in range(int(P.start[:4]), int(P.end[:4]) + 1):
        d = pd.read_csv(DATA / f"USDJPY_m1_{year}.csv.gz", usecols=["DateTime", "BidClose", "AskClose"])
        d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        d = d[(d.t >= P.start) & (d.t < P.end)]
        out.append(pd.DataFrame({"t": d.t, "s": d.AskClose - d.BidClose}))
    return pd.concat(out).sort_values("t").reset_index(drop=True)


def results():
    study_gate.require(STUDY)                      # 門が通らなければここで止まる。これより前に何も読まない
    import run
    judge = run.Q.load()
    bars, m1 = judge.book.bars, judge.book.bars["M1"]
    sp = spreads(judge.book.P)
    spread_at = lambda when: float(sp.s.iat[int(np.searchsorted(sp.t.values, np.datetime64(pd.Timestamp(when)))) - 1])
    blocked = np.array([bool(run.Rc.calendar(judge.book, end)["near"]) for end in bars["E"].end.values])
    draws, seed = V.whole("T01", r"(\d+)回"), V.whole("T04")

    def one(e):
        result, r0, r1 = resolve(m1, spread_at(e["time"]), e["side"], pd.Timestamp(e["time"]), e["entry"], e["stop"], e["g1"])
        rr = abs(e["g1"] - e["entry"]) / abs(e["entry"] - e["stop"])
        return dict(e, result=result, r0=r0, r1=r1, rr=rr)

    for sell4h, name in VERSION_NAMES.items():
        table = run.table(judge, judge.choose(sell4h))
        trades = pd.DataFrame([one(e) for e in table.to_dict("records")])
        print(header(trades, name))
        print(checked_lists(trades))
        tables(trades)
        rng = np.random.default_rng(seed)
        for label, make in (("偶然の入り", lambda e: random_entries(rng, bars, blocked, e, draws)),
                            ("にせの線", lambda e: fake_line_entries(rng, bars, e, draws))):
            sets = [[None if x is None else one(x) for x in make(e)] for e in table.to_dict("records")]
            totals = []
            for k in range(draws):
                got = pd.DataFrame([s[k] for s in sets if s[k] is not None])
                got = got[got.result != "open"]
                if len(got):
                    totals.append((len(got), 100 * (got.result == "win").mean(), (100 / (1 + got.rr)).mean(), got.r0.mean(), got.r1.mean()))
            real = trades[trades.result != "open"].r0.mean()
            print(compare_line(label, totals, real))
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
