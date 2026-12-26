"""小さい波の版の成績。    python report.py
門(study_gate.require)を通るまで何も読まず、何も計算しない。まだ一度も本物の値段で動かしていない。
止まる時: 門が FAIL / 登録した指紋と今のファイルが違う / 主の利確の線(B13)が未決 / 指標の表が期間をおおっていない。
主の表は1つ(B13 の利確の線、足の組7 × 抜け・戻り = 14行)。ほかの表は全部「参考」。計算は arith.py。"""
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
import choose
import data
import run
import values as V

NAMES = {"S1": "1時間足の波→5分足", "S6": "1時間足の波→15分足", "S4": "1時間足の波→1分足", "S2": "30分足の波→5分足",
         "P15": "15分足の波→5分足", "S3": "15分足の波→1分足", "P05": "5分足の波→1分足"}
TARGET_NAMES = {"near": "近い線(波の足の直近の高値・安値。AIの仮定)", "far": "波の端(AIの仮定)"}
WAYS = ("抜け", "戻り")
QUOTES = dict(bo="BidOpen", bh="BidHigh", bl="BidLow", bc="BidClose", ao="AskOpen", ah="AskHigh", al="AskLow", ac="AskClose")


def m1_quotes():
    d = data._read(list(QUOTES.values()))
    return dict(t=d.t.values, **{k: d[c].values.astype(float) for k, c in QUOTES.items()})


# ---------------------------------------------------------------- 計算(作り物の足でも同じ物を使う)
def to_rows(d):
    """入りの表 → 計算に渡す行。"""
    return [dict(sign=1 if r["side"] == "long" else -1, time=np.datetime64(pd.Timestamp(r["time"])), entry=r["entry"], stop=r["stop"], goal=r["goal"],
                 wave_start=r["wave_start"], wave_end=r["wave_end"], level=r["level"], way=r["etype"], ladder=r["ladder"])
            for r in d.to_dict("records")]


class Market:
    """比べる相手に要る物(1分足ごとの、入ってよい時か)。"""

    def __init__(self, q, bars, ctx):
        self.q, self.bars, self.ctx = q, bars, ctx
        t = q["t"]
        gap = np.timedelta64(int(V.num("A41") * 60), "s")
        calm = np.ones(len(t), bool)
        for e in ctx.ev:                                          # 指標の前後は引かない(本物と同じ決まり)
            calm[np.searchsorted(t, e - gap):np.searchsorted(t, e + gap, side="right")] = False
        n = np.searchsorted(ctx.h4_end, t, side="right")
        h4 = np.where(n > 0, ctx.h4_dir[np.maximum(n - 1, 0)], 0)
        self.calm, self.same_way = {1: calm, -1: calm}, {s: calm & (h4 == s) for s in (1, -1)}
        self.arrays = {}

    def entry_bars(self, ladder):
        tf = run.C.ladders()[ladder][1]
        if tf not in self.arrays:
            d = self.bars[tf]
            self.arrays[tf] = dict({k: d[k].values.astype(float) for k in ("o", "h", "l", "c", "atr")}, end=d.end.values)
        return self.arrays[tf]

    def near_release(self, when):
        return self.ctx.near_release(when)


def params():
    lo, hi = V.nums("B03")
    return dict(arith.DEFAULTS, fake_lo=lo, fake_hi=hi, fake_bars=V.whole("B04"), brk=V.num("A17"), away=V.num("A36"), touch=V.num("A37"),
                back=V.num("A38"), z=V.num("B06"), boot=V.whole("B09"), trim=V.num("B10"), step=V.whole("B17"), days=V.whole("B23"))


def verdict(cells):
    """主の表の合否。1行の p = max(平均が0以下、偶然2種類以下、にせの線以下)。行の数だけホルムの補正(B12・B22)。
    ほかに: 別々の波が B11 以上、一番の勝ち1回を除いても平均がプラス、「持っている間は次を入らない」でも平均がプラス。費用は B19。"""
    pips = V.num("B19")
    assert len(cells) == V.whole("B22"), len(cells)
    p, notes = [], []
    for name, c in cells.items():
        s = c and c["tables"].get((pips, "全部"))
        if not s:
            p.append(1.0)
            notes.append("入りなし")
            continue
        p.append(max([s["p"]] + [x["p"] for x in s["compare"].values()]))
        one = c["tables"].get((pips, "持っている間は次を入らない"))
        bad = [t for t, x in ((f"波が{V.text('B11')}より少ない(回数が足りない)", s["waves"] < V.whole("B11")), ("一番の勝ち1回を除くと平均がプラスでない", not s["without1"] > 0),
                              ("重ねない数え方で平均がプラスでない", not (one and one["mean"] > 0))) if x]
        notes.append("、".join(bad))
    fixed = arith.holm(p)
    return {name: dict(p=a, p_holm=float(b), ok=bool(b <= V.num("B12") and not n), note=n) for name, a, b, n in zip(cells, p, fixed, notes)}


# ---------------------------------------------------------------- 表の言葉
def parts(d, c, rng):
    """分けた表(参考)。ふるいには使わない。ここから良い所を選んで決まりを変えない。"""
    keep = (c["real"].hit != "none").values
    r = arith.cost_r(c["real"], V.num("B19"))
    lo, mid, hi = V.nums("B20")
    small = V.num("B21")
    x = d.reset_index(drop=True).assign(
        比の帯=np.select([d.rr < mid, d.rr < hi], [f"{lo:g}〜{mid:g}倍", f"{mid:g}〜{hi:g}倍"], f"{hi:g}倍以上"),
        損切りの幅=np.where(d.stop_pips < small, f"{small:g}pips未満", f"{small:g}pips以上"), 年=d.time.astype(str).str[:4],
        一時間足=np.where(d.h1_against, "逆", "逆でない"), 指標を切っても残る=np.where(d.no_ind_ok, "残る", "残らない"), 向き=d.side.map({"long": "買い", "short": "売り"}),
        資料どおりのトリプル=np.where(d.triple_as_written, "3つそろう", "そろわない"),                 # K29: 帯50〜61.8%・二番底/三回/三尊・役目が逆の線
        日足レンジ=np.where(d.day_range, "レンジ", "レンジでない"),                                    # K11
        上の足の食い違い=np.where(d.higher_split, "食い違う", "食い違わない"),                         # K12
        戻りの回数と深さ=d.ret_ideal.map({True: "1〜2回で深さも中", False: "外"}), 利確の手前の壁=np.where(d.wall_before_goal, "ある", "無い"))
    out = ["  参考の分け方(差+1pips、全部の入り)。ここから良い所を選ばない"]
    for col, title in (("比の帯", "利確÷損切り"), ("向き", "向き"), ("shape_name", "形"), ("axes", "根拠の数"), ("一時間足", "1時間足の向き"), ("指標を切っても残る", "指標を切ると"),
                       ("戻りの回数と深さ", "戻りの回数と深さ"),
                       ("資料どおりのトリプル", "資料どおりのトリプル根拠"), ("日足レンジ", "日足がレンジ"), ("上の足の食い違い", "上の足の食い違い"), ("損切りの幅", "損切りの幅"), ("利確の手前の壁", "利確の手前の大きな線"), ("年", "年")):
        for key, g in x[keep].groupby(col):
            k = g.index.values
            out.append("  " + arith.line(f"{title}={key}", arith.summary(r[k], c["real"].hit.values[k], c["waves"][k], c["weeks"][k], rng, boot=2000, trim=V.num("B10"))))
    return out


REVERSAL = {"pin": "長いひげの足", "engulf": "前の足を包む足", "big": "大きな実体の足"}


def reason(r):
    """入る理由を普通の言葉で。r は入りの表の1行。"""  # K64
    buy = r["side"] == "long"
    how = "の線を終値で抜けて、次の足も続いた" if r["etype"] == "抜け" else f"の抜けた線まで戻って反発した({int(r['ret_no'])}回目の戻り)"
    ground = "・".join(n for n, k in (("半分より深い戻り", "axis_a"), ("反転の形", "axis_b"), ("昔の線の役目が逆になった所", "axis_c")) if r[k])
    return (f"{NAMES[r['ladder']]} {'買い' if buy else '売り'} {str(r['time'])[:16]}(世界標準時): {r['shape_name']}{how}。線 {r['level']}、戻しの深さ {100 * r['retrace']:.0f}%"
            f"(最後の一区間だけだと {'不明' if pd.isna(r['lastleg_retrace']) else format(100 * r['lastleg_retrace'], '.0f') + '%'})。根拠: {ground}。"
            f"帯の中の反転の足 {str(r['rev_time'])[:16]}({REVERSAL.get(r['rev_kind'], '無い')})。"
            f"週足 {r['week_name']}・日足 {r['day_name']}・1時間足は{'逆' if r['h1_against'] else '逆でない'}。損切り {r['stop']}、利確 {r['goal']}({r['goal_name']})")


# 所有者の形ごとに、見るか・コードの場所・根拠Bに数えるか
COVERAGE = (("二番底・二番天井", "見る", "rules.py:second_bottom・candidates.py:higher_low", "数える"),
            ("三回の底・天井", "専用の探し方は無い。底の形の中で、同じ高さの底が3つ以上あれば名前を付ける(首は最後の高値)", "rules.py:shape_name", "数える"),
            ("三尊・逆三尊", "見る", "candidates.py:hs_points", "数える"), ("上昇フラッグ・下降フラッグ", "見る(戻りの向きに傾く平行)", "shapes.py:classify", "数える"),
            ("上昇三角・下降三角(抜ける側が平ら)", "見る", "shapes.py:classify", "数える"), ("対称三角", "見る", "shapes.py:classify", "数える"),
            ("抜ける側と反対が平らな三角", "見ない", "", ""), ("くさび", "見る", "shapes.py:classify", "数える"),
            ("抜けて戻って反発(第2波)", "見る", "candidates.py:retests", "入り方「戻り」として別の表"), ("横ばいの箱", "見ない", "", ""))


def coverage():
    """見る形と見ない形。"""  # K38
    return ["■ 見る形・見ない形"] + [f"- {a}: {b}{'。根拠Bに' + d if d else ''}{'(' + c + ')' if c else ''}" for a, b, c, d in COVERAGE]


def release_counts(ctx, t):
    """指標の幅・介入の帯・急な値動きの中の入りの数(0 のはず)と、使った幅。"""  # K03 K05 K06
    when = [np.datetime64(pd.Timestamp(x)) for x in t.time]
    lo, hi = V.nums("A42")
    inside = sum(ctx.near_release(x) for x in when)
    band = t[(t.side == "long") & (t.entry >= lo) & (t.entry <= hi)]
    sharp = sum(ctx.crisis(run.C.ladders()[n][1], x) for n, x in zip(t.ladder, when))
    return [f"■ 指標の前後{V.text('A41')}分の中の入り: {inside}(幅は所有者が未決)。見た指標: {V.text('A40')}。表の期間: {V.text('A101')}。要人発言は集めていない",
            f"■ {lo:g}〜{hi:g}円の買い: {len(band)}。要人発言は集めていない",
            f"■ 急な値動き(ATRの{V.text('A43')}倍)の最中の入り: {sharp}(決め方は AI の仮定、所有者は未決)",
            f"■ すぐ先の大きな線(日足・週足の山谷と節目)までがATRの{V.text('A44')}倍以内の入り: {int((t.wall_atr <= V.num('A44')).sum())}。測ったATRは入る足(1分・5分・15分)の物。1分足の3倍は数pipsしかない",
            f"■ 1時間足の向きと逆の入り: {int(t.h1_against.sum())}/{len(t)}(止めていない。どれが上の足かは所有者が未決)"]


def record_lists(t):
    """入りの記録から出す行(成績は使わない)。分けて出す組、8項目の反対、集めていない物、線が落ちた場面。"""  # K20 K48
    n = len(t)
    on = lambda c: int(t[c].astype(bool).sum())
    lost = t[t.lines_lost > 0]
    return [f"■ 資料どおりのトリプル根拠(帯50〜61.8%・二番底/三回/三尊・役目が逆の線)の入り: {on('triple_as_written')}/{n}。ほかは別の組",
            f"■ 日足がレンジの入り(別の組): {on('day_range')}/{n}。週足・日足・4時間足・1時間足が食い違う入り(別の組): {on('higher_split')}/{n}(どれが上の足かは所有者が未決)",
            f"■ 8項目に反対が1つでもある入り: {int((t.eight_against > 0).sum())}/{n}(見送っていない。所有者が未決)",
            f"■ ファンダ: 未収集 {int((t.fundamentals == '未収集').sum())}/{n}",
            f"■ 所有者の線の決まりに当てはまるのに落とした線がある場面: {len(lost)}/{n}(落とすのは「一番急な1本」以外だけ)"] \
        + [f"- {r.time[:16]} {r.ladder}: {r.lines_count}" for r in lost.itertuples()]


def cut_test():
    """打ち切り試験の記録。今のコードの物かも書く。"""
    f = STUDY / "data/truncation_check.csv"
    if not f.exists():
        return "打ち切り試験: 記録が無い"
    t = pd.read_csv(f, encoding="utf-8-sig")
    same = int((t.rows_same & t.entries_same & t.record_same).sum())
    now = set(t.rule_id) == {run.rule_id()}
    return f"打ち切り試験: {same}/{len(t)}件が同じ({'今のコードの物' if now else '前のコードの物。やり直しが要る'})"


def checked_lists():
    """確かめた物と確かめていない物。原因と対策の場所。"""  # K62 K67 K69
    with open(STUDY / "FIDELITY.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = [r["id"] for r in rows if r["status"] == "missing"]
    with open(V.PATH, encoding="utf-8-sig") as f:
        ai = [r for r in csv.DictReader(f) if r["basis"] not in ("owner", "material")]
    done = [r["id"] for r in rows if r["status"] == "implemented"]
    return ["■ 確かめていない物", f"■ できていない・足りない資料の項目 {len(missing)} 個: {' '.join(missing)}", f"■ AI が選んだ値(所有者は未決) {len(ai)} 個(ASSUMPTIONS.csv)",
            "■ 楽天の値段と費用は確かめていない。FXCM の値段。ファンダと要人発言は集めていない",
            f"■ コードがある項目 {len(done)} 個: {' '.join(done)}", "■ " + cut_test(),
            "■ 前の調査の原因と対策: research_pdca/triple2_draft/causes/causes.md"]


def header(tables, pooled):
    """何を調べたか: 王道(波と形)の調査。時間帯の手法は使っていない。通貨・足の組・期間・件数。"""  # K64 K68
    out = [f"調査の種類: 王道(波の形)。時間帯を選んで入る手法は使っていない。通貨の組: {V.text('A01')}。期間 {V.text('A02')}(終わりの日は入らない)。値段 {V.text('A04')}"]
    for k in run.TARGETS:
        for e in WAYS:
            out.append(f"件数 利確={TARGET_NAMES[k]} 入り方={e}: " + "、".join(f"{NAMES[n]} {int((d.etype == e).sum())}" for n, d in tables[k].items())
                       + f"、まとめ {int((pooled[k].etype == e).sum())}")
    return out


def analyse(rng, market, tables, pooled, draws, boot=None):
    """{(利確の版, 入り方, 足の組かまとめ): 結果}。"""
    out = {}
    for k in run.TARGETS:
        for e in WAYS:
            for n, d in [*((n, tables[k][n]) for n in V.words("A83")), ("まとめ", pooled[k])]:
                d = d[d.etype == e] if len(d) else d
                out[k, e, n] = (d, arith.cell(rng, market, to_rows(d), draws, V.nums("B05"), dict(params(), boot=boot or V.whole("B09"))))
    return out


def primary(got, target):
    """主の表の14行。"""
    return {(e, n): got[target, e, n][1] for e in WAYS for n in V.words("A83")}


def show_all(got, target, rng):
    out = [f"\n# 主の表: 利確={TARGET_NAMES[target]}(所有者の答え)。14行。これだけで合否を言う"]
    result = verdict(primary(got, target))
    for (e, n), v in result.items():
        out += arith.show(f"{e} {NAMES[n]}", got[target, e, n][1])
        out.append(f"  → {'合格' if v['ok'] else '不合格'}(p {v['p']:.4f}、14行の補正の後 {v['p_holm']:.4f}。線は {V.text('B12')}{'。' + v['note'] if v['note'] else ''})")
    out.append("\n# ここから下は全部、参考。合否には使わない")
    for (k, e, n), (d, c) in got.items():
        if k == target and n != "まとめ":
            continue
        out += arith.show(f"(参考) 利確={TARGET_NAMES[k]} {e} {NAMES.get(n, 'まとめ(組をまたいで1時間あけ)')}", c)
        if c and n == "まとめ":
            out += parts(d, c, rng)
    return out


def main():
    study_gate.require(STUDY)                        # 門が通らなければここで止まる。これより前に何も読まない
    V.assert_no_override()
    assert data.CUT is None
    arith.check_fingerprints(STUDY, (STUDY / "PREREG.md").read_text(encoding="utf-8-sig"))       # K63 登録した時のコードと値だけで動かす
    target = V.text("B13")
    if target not in run.TARGETS:
        raise SystemExit(f"主の利確の線(B13)が {target} なので止める。所有者が絵で決めてから登録する")
    bars = data.load_bars()
    import rules
    ctx = rules.Ctx(bars)                            # 指標の表が期間をおおっていなければ、ここで止まる
    tables, _ = run.build(list(run.C.ladders()), jobs=4)
    tables = {k: {n: tables[k][n] for n in V.words("A83")} for k in tables}
    pooled = {k: choose.pool(tables[k]) for k in tables}
    print("\n".join(checked_lists() + coverage() + header(tables, pooled) + release_counts(ctx, pooled[target])))
    print("\n".join(record_lists(pooled[target])))
    rng = np.random.default_rng(V.whole("B02"))
    got = analyse(rng, Market(m1_quotes(), bars, ctx), tables, pooled, V.whole("B01"))
    print("\n".join(show_all(got, target, rng)))
    print("\n■ 入る理由(主の表の1回ずつ)")
    review = []
    for e in WAYS:                                                                                 # K59
        for n in V.words("A83"):
            d, c = got[target, e, n]
            for r, hit, x in zip(d.to_dict("records"), c["real"].hit if c else [], arith.cost_r(c["real"], V.num("B19")) if c else []):
                word = {"goal": "利確", "stop": "損切り", "open": "期間の終わり", "none": "入らない"}[hit]
                print(reason(r), "→", word)
                review.append(dict(足の組=NAMES[n], 時刻=r["time"], 向き="買い" if r["side"] == "long" else "売り", 結果=word, 損益=x))
    review = pd.DataFrame(review)
    for col in ("そろっていた物", "欠けていた物", "入るべきでなかった条件", "損切りの位置", "入る位置", "上の足に逆らったか", "ファンダ", "線と理由", "原因と対策"):
        review[col] = ""
    review.to_csv(STUDY / "data/review.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
