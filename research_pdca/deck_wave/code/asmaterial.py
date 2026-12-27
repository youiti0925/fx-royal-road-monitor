"""資料に数字がある決まりを、資料の字のとおりに本筋の一覧へ当てて回数を数える。字で決まらない所は読みを全部並べる(選ばない)。
勝ち負けは計算しない。どの列も判断の足まで。元の一覧と scan.py は変えない。
出力: tables/asmaterial_{sources,counts,cumulative,entries_big,check}.csv、docs/research/round75/。

使い方: python asmaterial.py 5分→1分の出力(core_rows_lists.pkl がある所)"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import core_rows as C
import data as D
import mainline as ML
import pics70 as Q          # シード付きのくじ(Q.P)と 3枚組の絵
import signs as G

REPO = D.REPO
OUT = REPO / "docs" / "research" / "round75"
SEED = 83
BROKEN = 0.786              # CORE K53
SMALL = C.SMALL5 + C.SMALL1


# ---------------------------------------------------------------- 行ごとの列

def line_of(r, L, s):
    """その入りが抜けた線(買いの向き・入る足の位置 → 値段)。"""
    if r.pattern == "SLANT":
        y0, g, a = s * r.y0, s * r.slope, int(r.a_i)
        return lambda i: y0 + g * (i - a)
    if r.pattern == "LINE":
        y = s * r.line
        return lambda i: y + 0.0 * i
    if r.source == ML.METHODS[0]:
        n = int(r.p_N)
        if r.pattern == "IHS":
            return G.through(r.p_N, L.h[n], r.p_N2, L.h[int(r.p_N2)])
        return G.flat(L.h[n])
    return G.through(r.q_h1, L.h[int(r.q_h1)], r.q_h2, L.h[int(r.q_h2)])


def candle(L, i):
    """(実体 ÷ 前の足の ATR(14), 逆向きのひげ>実体, 逆向きのひげ>=実体の2倍)。向きは買いにそろえてある。"""
    body = L.c[i] - L.o[i]
    wick = L.h[i] - max(L.o[i], L.c[i])
    return float(body / L.a[i - 1]), bool(wick > abs(body)), bool(wick > 0 and wick >= 2 * abs(body))


def columns(mk, d):
    sg, bars, out = G.Ctx(), {}, []
    h4 = mk.bars("H4")
    for r in d.itertuples():
        s = 1 if r.side == "long" else -1
        ltf = r.ladder.split(">")[1]
        if (ltf, s) not in bars:
            bars[ltf, s] = D.mirror(mk.bars(ltf), s)
        L, e, b = bars[ltf, s], int(r.i), int(r.break_i)
        line = line_of(r, L, s)
        row = dict(h4_atr=float(h4.a[int(np.searchsorted(h4.end, L.end[e], side="right")) - 1]))
        for name, i in (("entry", e), ("break", e - 1 if r.etype == "break" else e)):
            row[f"{name}_body"], row[f"{name}_wick1"], row[f"{name}_wick2"] = candle(L, i)
        row.update(k28_beyond=np.nan, k28_next=np.nan, k43_past=np.nan, rising=np.nan, pool=np.nan, same=np.nan)
        if r.etype == "break":
            assert e == b + 1
            row["k28_beyond"] = float((L.c[b] - line(b)) / L.a[b])
            row["k28_next"] = float(L.c[e] > L.c[b] and L.c[e] > L.o[e])
            if r.source == ML.METHODS[0]:
                start, lower = int(r.p_A), None
                brk = b
            else:
                start, brk = int(min(r.q_h1, r.q_l1)), int(r.brk_i)
                lower = G.through(r.q_l1, L.l[int(r.q_l1)], r.q_l2, L.l[int(r.q_l2)])
            m = G.measure(sg, r.ladder, s, ltf, e, brk, start, line, lower, etype="break")
            row["rising"] = float(m["k27_lows_toward_line"] == "yes")
            row["pool"] = float(m["k27_stop_pool"] == "yes")
            row["same"] = float(bool(r.daily_same) and m["k27_same_way_htf"] == "yes")
        else:                                      # 線より向こうへ戻った深さ(プラス=線を越えて戻った)
            u = np.arange(b + 1, e + 1)
            if len(u):
                row["k43_past"] = float(np.max(line(u) - L.l[u]) / L.a[e])
        out.append(row)
    return pd.concat([d, pd.DataFrame(out, index=d.index)], axis=1)


# ---------------------------------------------------------------- 決まりと読み

def keep_wall(col, atr):
    def keep(d):
        dist = d[f"wall_{col}_dist_atrD"] * d.atr_d
        return ~(dist <= 3.0 * d[atr])
    return keep


def keep_candle(who, scope, body, wick):
    """who: next=抜けの次の足 / break=抜けの足 / either=どちらか。scope: break=抜けの入りだけ / all=戻りの入りは入る足も見る。"""
    def test(d, name):
        ok = np.ones(len(d), bool)
        if body:
            ok &= (d[f"{name}_body"] >= 1.0).values
        if wick:
            ok &= ~d[f"{name}_{wick}"].astype(bool).values
        return ok

    def keep(d):
        brk = (d.etype == "break").values
        nxt, b = test(d, "entry"), test(d, "break")
        ok = dict(next=nxt, **{"break": b}, either=nxt | b)[who]
        other = test(d, "entry") if scope == "all" else np.ones(len(d), bool)
        return np.where(brk, ok, other)
    return keep


def build_rules():
    """[(番号, 名前, 段, [(読み, 残す行)])]。段 A=測り方も資料で足りる / B=数字はあるが中の部品の測り方は AI。"""
    k53 = [("大きい波・上の足の終値が78.6%を越えた", lambda d: d.big_lapsed != 1),
           ("大きい波・入る足の終値が越えた", lambda d: d.big_lapsed_entry_frame != 1),
           ("最後の波・上の足の終値が越えた", lambda d: ~(d.depth_close_htf > BROKEN)),
           ("最後の波・入る足の終値が越えた", lambda d: ~(d.depth_close_entry > BROKEN))]
    k10 = [(f"{ln}・ATRは{an}", keep_wall(col, atr))
           for col, ln in (("line", "日足・週足の線だけ"), ("r1", "線とキリ番1円"), ("r10", "線とキリ番10円"))
           for atr, an in (("atr_ltf", "入る足"), ("h4_atr", "4時間足"), ("atr_d", "日足"))]
    k17 = [(f"端を除くタッチ2回以上(タッチの幅 ATR×{w})", lambda d, c=c: (d.pattern != "SLANT") | (d[c] >= 2))
           for c, w in (("sep_touches", 0.6), ("sep_touches_03", 0.3), ("sep_touches_01", 0.1))]
    k28 = [("首・線の抜けは ATR×0.3 以上+次の足が同じ向き",
            lambda d: (d.etype != "break") | ((d.k28_beyond >= 0.3) & (d.k28_next == 1)))]
    k42 = []
    for who, wn in (("next", "次の足"), ("break", "抜けの足"), ("either", "どちらかの足")):
        for scope, sn in (("break", "抜けの入りだけ"), ("all", "戻りの入りも")):
            for wick, kn in (("wick1", "ひげ>実体を外す"), ("wick2", "ひげ>=実体の2倍を外す")):
                k42.append((f"実体1倍以上・{wn}・{sn}・{kn}", keep_candle(who, scope, True, wick)))
                k42.append((f"実体は望ましいだけ・{wn}・{sn}・{kn}", keep_candle(who, scope, False, wick)))
    ret = lambda d: d.etype != "break"
    neck = lambda d: ~d.pattern.isin(("SLANT", "WEDGE", "SYM", "FLAT", "FLATBREAK", "TRI"))
    past = lambda d: d.k43_past.between(0.3, 1.0)
    near = lambda d: d.k43_past.abs().between(0.3, 1.0)
    high = lambda d: d.ret_from_high_atr.between(0.3, 1.0)
    k43 = []
    for f, n in ((past, "線を越えて戻った深さ0.3〜1.0"), (near, "線からの離れ(手前も可)0.3〜1.0"), (high, "抜けた後の高値からの戻り0.3〜1.0")):
        k43.append((f"{n}・戻りの入り全部", lambda d, f=f: ~ret(d) | f(d)))
        k43.append((f"{n}・首と水平の線の戻りだけ", lambda d, f=f: ~(ret(d) & neck(d)) | f(d)))
    k43.append(("理想なので外さない", lambda d: np.ones(len(d), bool)))
    k27 = [("3サイン(ため=安値切り上げ+値幅の縮み)",
            lambda d: (d.etype != "break") | ((d.sign_build == 1) & (d.same == 1) & (d.pool == 1))),
           ("3サイン(ため=安値切り上げだけ)",
            lambda d: (d.etype != "break") | ((d.rising == 1) & (d.same == 1) & (d.pool == 1)))]
    k30 = [("3つの根拠が2つ以上(重なりの幅はAI)", lambda d: d["axes"] >= 2)]
    k49 = [("5つの根拠が3つ以上", lambda d: d.five >= 3), ("同じ(指標を外した5軸)", lambda d: d.five_noind >= 3)]
    k50 = [("質問1・2・3・5・6が全部はい", lambda d: d.six_block == 0)]
    return [("K53", "78.6%を実体で抜けた波は入らない", "A", k53), ("K10", "すぐ先の大きい線が3ATR以内", "A", k10),
            ("K17", "斜めの線はタッチ2回以上", "A", k17), ("K28", "抜けは0.3ATR+次の足", "A", k28),
            ("K42", "確認足", "A", k42), ("K43", "戻りの深さ", "A", k43), ("K27", "抜けは3サイン", "B", k27),
            ("K30", "3つの根拠", "B", k30), ("K49", "5つの根拠", "B", k49), ("K50", "6つの質問", "B", k50)]


# ---------------------------------------------------------------- 回数

def numbers(x, span):
    big = ML.count(x[x.ladder.isin(C.BIG)], span, "big")
    s5 = ML.count(x[x.ladder.isin(C.SMALL5)], span, "small")
    s = ML.count(x[x.ladder.isin(SMALL)], span, "small")
    return dict(entries=len(x), big_per_week=big["per_unit"], big_weeks_none=big["weeks_none"],
                small5_per_day=s5["per_unit"], small5_days_none=s5["days_none"],
                small5and1_per_day=s["per_unit"], small5and1_days_none=s["days_none"])


GOALS = dict(goal_big="週1回(M202)", goal_small="1日数回(M200)", weeks=None, days=None)


def count_all(all_, rules, span):
    """1つずつの回数と、順に重ねた回数(ゆるい読み/きびしい読み。大の週の回数が最大/最小の読み)。"""
    goal = dict(GOALS, days=span[0], weeks=span[1])
    base = numbers(all_, span)
    single, masks = [dict(id="", rule="本筋のまま", tier="", reading="", **base, **goal)], {}
    for rid, name, tier, readings in rules:
        for k, (rn, f) in enumerate(readings):
            m = np.asarray(f(all_), bool)
            masks[rid, k] = m
            single.append(dict(id=rid, rule=name, tier=tier, reading=rn, **numbers(all_[m], span), **goal))
    for row in single:                                             # K53 の4つの読みの上に、その決まりを足した時
        m = np.ones(len(all_), bool) if not row["id"] else None
        if m is None:
            k = [rn for rn, _ in dict((r[0], r[3]) for r in rules)[row["id"]]].index(row["reading"])
            m = masks[row["id"], k]
        for j in range(len(rules[0][3])):
            n = numbers(all_[m & masks["K53", j]], span)
            row.update({f"K53読み{j + 1}の上で_大週": n["big_per_week"], f"K53読み{j + 1}の上で_小5分日": n["small5_per_day"],
                        f"K53読み{j + 1}の上で_小5分1分日": n["small5and1_per_day"]})
    single = pd.DataFrame(single)
    pick = {}
    for rid, _, _, readings in rules:
        order = sorted(range(len(readings)), key=lambda k: (-int(masks[rid, k][all_.ladder.isin(C.BIG)].sum()),
                                                            -int(masks[rid, k].sum()), k))
        pick[rid] = dict(ゆるい=order[0], きびしい=order[-1])
    cum, final = [], {}
    for side in ("ゆるい", "きびしい"):
        keep = np.ones(len(all_), bool)
        cum.append(dict(side=side, step="本筋のまま", tier="", reading="", **base, **goal))
        for rid, name, tier, readings in rules:
            keep = keep & masks[rid, pick[rid][side]]
            cum.append(dict(side=side, step=f"+{rid} {name}", tier=tier, reading=readings[pick[rid][side]][0],
                            **numbers(all_[keep], span), **goal))
        final[side] = keep
        for rid, name, tier, readings in rules:                    # 1つだけ抜いた時
            m = np.ones(len(all_), bool)
            for other, *_ in rules:
                if other != rid:
                    m &= masks[other, pick[other][side]]
            cum.append(dict(side=side, step=f"全部から {rid} だけ抜く", tier=tier, reading=readings[pick[rid][side]][0],
                            **numbers(all_[m], span), **goal))
    return single, pd.DataFrame(cum), masks, pick, final


# ---------------------------------------------------------------- 資料の文

DOC = "docs/doctrine_v7.md"
SOURCES = [  # (番号, ファイル, 文の目印, 何に当てるか, 字で決まらない所)
    ("K10", DOC, ["ATR×3 以内なら強制 HOLD"], "全部の入り。日足・週足の主要な線とキリ番が、入る向きのすぐ先(直上/直下)。幅は ATR の3倍(「3本」ではない)",
     "どの足の ATR か / 何が「主要」か(左右5本の山谷で終値がまだ越えていない物にした=AI) / キリ番の幅(1円・10円・見ない)"),
    ("K17", "research_pdca/materials/owner_messages.txt", ["タッチ数が2回", "最小値っていったのは"], "斜めの線の入りだけ。端どうし20本以上(全部の行で満たす)+端を除くタッチ2回以上",
     "どこまで近ければタッチか / 期間"),
    ("K27", DOC, ["①ビルドアップ: ブレイク直前に", "『抜けたから買う/売る』の単純思考は禁止", "ビルドアップ確認"], "抜けの入りだけ。3つのサイン全部",
     "「ため」に数字は無い。損切りのたまりの測り方も無い(どちらも AI の測り方)。buildup_check は「信頼度UP」とだけ書き、条件にしない読みもある"),
    ("K28", DOC, ["実体抜けの幅は ATR×0.3 以上を目安"], "首の線と線の抜け(抜けの足)と、その次の足。一覧を作る時に当て済み",
     "どの足の ATR か(入る足) / 「次足の方向継続」(終値が抜けの終値より先で陽線、にしてある=AI) / 「目安」"),
    ("K30", DOC, ["`1軸以下`: 見送り", "との3軸が同一価格帯で重なるか確認"], "全部の入り", "「同一価格帯」の幅は資料に無い(AI の ATR×0.5)"),
    ("K42", DOC, ["ブレイク方向への中型実体足(ATR×1.0以上)", "ブレイク方向を支持する次足。中型以上の実体足", "ネックライン回帰時、または確認足のクローズ近辺"],
     "確認足。用語集は「ブレイク方向を支持する次足」=抜けの次の足。entry_price は「ネックライン回帰時、または確認足のクローズ」なので戻りの入りには要らない読みがある。ATR×2 と包み足・ピンバーは優先度だけで、外す条件ではない",
     "手順の文は「次足」と言わない(抜けの足の読み) / 用語集は「望ましい」(条件にしない読み) / 「長ヒゲ」の長さ(実体より長い、は用語集ピンバーの「明確に長い」から。2倍は AI) / ATR の足(入る足の前の足=AI)"),
    ("K43", DOC, ["深さ ATR×0.3〜1.0、戻り回数は1〜2回が理想", "ATRの0.3〜1.0倍程度の戻りが理想"], "戻りの入りだけ(touch1・touch2・return)。回数1〜2回は一覧の作りで満たしている",
     "深さをどこから測るか / 用語集は「ネックラインや水平線」(斜め・三角の線に当てるか) / 「理想」(条件にしない読み)"),
    ("K49", DOC, ["`見送り`: 2軸以下"], "全部の入り", "各軸の賛成の決め方と指標の設定は AI"),
    ("K50", DOC, ["全て YES でない場合は WAIT/HOLD に倒す"], "全部の入り。4番(指標)は所有者の決まりと食い違うので止めない", "「支える線」などの決め方は AI"),
    ("K53", DOC, ["78.6% を実体で抜けた外側"], "元は損切りを置く場所の文(フィボゾーンで入る時)。「それ以上戻すとトレンド失効」を入らない条件に読んだのは指示による読み",
     "どの波か(大きい波・最後の波) / どの足の終値か"),
]


def sources():
    rows = []
    for rid, path, marks, applies, open_ in SOURCES:
        lines = (REPO / path).read_text(encoding="utf-8").splitlines()
        for mark in marks:
            hit = [(n, x) for n, x in enumerate(lines, 1) if mark in x]
            assert hit, (rid, mark)
            n, text = hit[0]
            rows.append(dict(id=rid, file=path, line=n, sentence=text.strip(), applies_to=applies, open_choice=open_))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 絵

def cards(mk, all_, rules, masks, keep, step):
    """keep の大きい波からくじ83で10場面。戻り値: (元の場面の数, 行, 各場面が他の読みで残るか)。"""
    d = all_[keep & all_.ladder.isin(C.BIG)]
    d = d.sort_values(["time", "ladder"], kind="stable").drop_duplicates(["side", "time"])
    rows = Q.P.draw([(lambda r: True, min(10, len(d)))], d, SEED, lambda r: (r.side, r.opp))
    OUT.mkdir(parents=True, exist_ok=True)
    paths, info = [], []
    for n, r in enumerate(rows, 1):
        paths.append(OUT / f"card_{n:02d}.png")
        Q.scene(mk, r, n, paths[-1])
        at = all_.index.get_loc(r.name)
        fails = [f"{rid}({sum(not masks[rid, k][at] for k in range(len(rs)))}/{len(rs)})" for rid, _, _, rs in rules
                 if any(not masks[rid, k][at] for k in range(len(rs)))]
        info.append(dict(n=n, ladder=r.ladder, side=r.side, time=r.time, etype=r.etype, pattern=r.pattern,
                         source=r.source, fails=" ".join(fails)))
    Q.sheet(paths[:5], OUT / "cards_1-5.png")
    Q.sheet(paths[5:], OUT / "cards_6-10.png")
    return len(d), info


def main(m51):
    mk = D.Market()
    got = pd.read_pickle(Path(m51) / "core_rows_lists.pkl")
    all_ = pd.concat([got[n] for n in ML.METHODS], ignore_index=True)
    all_ = columns(mk, all_)
    span = ML.span(mk)
    rules = build_rules()
    single, cum, masks, pick, final = count_all(all_, rules, span)
    T = D.STUDY / "tables"
    save = lambda t, n: t.to_csv(T / n, index=False, encoding="utf-8-sig")
    save(sources(), "asmaterial_sources.csv")
    save(single, "asmaterial_counts.csv")
    save(cum, "asmaterial_cumulative.csv")
    brk = all_[all_.etype == "break"]
    save(pd.DataFrame([("抜けの入り", len(brk)), ("K28 抜けの幅が0.3ATR未満", int((brk.k28_beyond < 0.3).sum())),
                       ("K28 次の足が続いていない", int((brk.k28_next != 1).sum())),
                       ("K04 60分以内の指標がある入り", int(all_.news.sum())),
                       ("K04 30分の読みは、60分で外した後の一覧では戻せないので数えていない", "")],
                      columns=["item", "value"]), "asmaterial_check.csv")
    flags = all_[["source", "ladder", "side", "time", "etype", "pattern"]].copy()
    for rid, _, _, rs in rules:
        for k in range(len(rs)):
            flags[f"{rid}_{k + 1}"] = masks[rid, k].astype(int)
    save(flags[flags.ladder.isin(C.BIG)], "asmaterial_entries_big.csv")
    pool, info = cards(mk, all_, rules, masks, final["ゆるい"], "all")
    print("span", span, "card pool", pool)
    for r in info:
        print(r)
    pd.set_option("display.width", 250)
    cols = ["id", "reading", "entries", "big_per_week", "big_weeks_none", "small5_per_day", "small5_days_none",
            "small5and1_per_day", "small5and1_days_none"]
    print(single[cols].to_string(index=False))
    print(cum[["side", "step"] + cols[1:]].to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
