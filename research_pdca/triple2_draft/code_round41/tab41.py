"""数の表(成績は計算しない)。  python tab41.py → round41/funnel.csv, conditions_effect.csv, costs.csv"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import lib41 as G
L, W = G.L, G.L.W

ROWS = G.SCR / "rows"
P, BARS = L.Z.load()
m1 = BARS["M1"]
per = m1[m1.t >= G.FROM].t.dt.date.value_counts()
DAYS = int((per >= 600).sum())              # 値段が600分以上ある日
BAND = (0.382, 0.618)

# ---------------------------------------------------------------- 向き(2通りの作り方 × 足)
CHAIN = ["M5", "M15", "H1", "H4", "D"]
ABOVE = {"S1": ("H4", "D"), "S4": ("H4", "D"), "S6": ("H4", "D"), "S2": ("H1", "H4"), "P15": ("H1", "H4"), "S3": ("H1", "H4"),
         "P05": ("M15", "H1")}
_st = {}


def state(tf, how):
    if (tf, how) not in _st:
        d = BARS[tf].reset_index(drop=True)
        lf = L.low_first(d, m1, 5)
        if how == "hl":                     # round39 の式: 直近の山2つと谷2つが両方切り上げ(切り下げ)
            v = np.array([W.trend_of(z)[0] for z in W.zigzag(d, 5, lf)])
        else:                               # 所有者 M166: 押し安値・戻り高値を終値で割るまで同じ
            v = np.array([{"up": 1, "down": -1}.get(x, 0) for x in L.push_states(d, 5, lf)[0]])
        _st[tf, how] = (d.end.values, v)
    return _st[tf, how]


def direction(d, tf, how):
    end, v = state(tf, how)
    n = np.searchsorted(end, pd.to_datetime(d.time).values, side="right")
    s = np.where(d.side == "long", 1, -1)
    return np.where(n > 0, v[np.maximum(n - 1, 0)], 0) * s


# ---------------------------------------------------------------- 読み込み
def feats(name, walk):
    out = {}
    walks = ["leg"] if walk == "leg" else ["base", walk]
    for w in dict.fromkeys(walks):
        for f in ROWS.glob(f"feat_{name}_{w}_*.pkl"):
            out.update(pd.read_pickle(f))
    return out


def frame(name, rows, F):
    if not rows:
        return pd.DataFrame()
    d = pd.DataFrame([dict(r, **F[G.fkey(r)]) for r in rows])
    d["h4_r39"] = d.h4
    if "brk_retrace" not in d:
        d["brk_retrace"] = np.nan
    d["brk_retrace"] = d.brk_retrace.fillna(d.retrace)           # 抜けの行は、抜けた時の深さ(lib36.make と同じ)
    b = BARS[L.B.LADDERS[name][1]]
    d["wave_end_time"] = b.t.values[d.end_i.values]
    e, s, t = d.entry.values, d.stop.values, d.wave_end.values
    sg = np.where(d.side == "long", 1, -1)
    with np.errstate(divide="ignore"):
        d["rr_w"] = (t - e) * sg / ((e - s) * sg)                # 値段を丸めると損切り幅が0になる行がある(下で落とす)
    d["target_pips"] = np.round((t - e) * sg * 100, 1)
    for how in ("hl", "push"):
        for k, tf in zip(("h4", "a1", "a2"), ("H4",) + ABOVE[name]):
            d[f"dir_{k}_{how}"] = direction(d, tf, how)
    assert (d.dir_h4_hl == d.h4_r39).all(), "4時間足の向きが round39 の式と合わない"
    return d


def load(name, walk="base"):
    o = pd.read_pickle(ROWS / f"gen_{name}_{walk}.pkl")
    F = feats(name, walk)
    return {k: frame(name, v, F) for k, v in o["rows"].items()}, o["waves"]


# ---------------------------------------------------------------- 決まり(True=残る)
def flags(d, off=(), h4="dir_h4_hl", leg=False):
    off = set(off)
    lo, hi = BAND
    z = "rev_z38"
    if "k40_zone" in off:
        z = "rev_z786"
    rev = d[z].astype(bool)
    delta = (rev | d.confirm).astype(int) - (d.reversal.astype(bool) | d.confirm).astype(int)
    five = d.five_all + delta
    third = d.axes_all - d.axis_a.astype(int) - d.axis_b.astype(int) > 0
    pa = rev | d.confirm | third
    brk = d.etype == "抜け"
    dirok = d[h4] == 1 if h4 != "not_opposite" else d.dir_h4_hl != -1
    if "h4" in off:
        dirok = pd.Series(True, index=d.index)
    depth_hi = 0.786 if "depth" in off else hi
    out = [
        ("損切りの値段に先に届いた形は使わない", "dead", ~d.dead0.astype(bool)),
        ("利確(波の端)が損切りの2倍以上 K56", "rr", (d.rr_w >= 2 - 1e-9) & np.isfinite(d.rr_w)),
        ("押しの深さが38.2〜61.8%", "depth", d.retrace.between(lo, depth_hi) & d.brk_retrace.between(lo, depth_hi)),
        ("指標の前後60分 K03", "k03", ~d.k03.astype(bool)),
        ("158〜162円で買わない K05", "k05", ~d.k05.astype(bool)),
        ("急な値動きの最中 K06", "k06", ~d.k06.astype(bool)),
        ("週足・日足が逆でない K08", "k08", (d.wk != -1) & (d.dy != -1)),
        ("すぐ先の大きな線・節目 K10", "k10", ~d.wall.astype(bool)),
        ("線が狭まる形の中 K25", "k25", ~d.conv.astype(bool)),
        ("帯の中の反転の足 K40", "k40", rev),
        ("4時間足が同じ向き", "h4only", dirok),
        ("抜けの入りだけ: ため+4時間足 K27", "k27", ~brk | (d.bu.astype(bool) & dirok)),
        ("5つの見方が3つ以上 K49", "k49", five >= 3),
        ("根拠が2つ以上 K30", "k30", d.axes_all >= 2),
        ("根拠の線が引ける K50-2", "line", d.line_all.astype(bool)),
        ("値動きの根拠がある K50-5", "pa", pa),
        ("形の端も帯の中", "pat", d.pattern_frac.between(lo - 1e-9, (0.786 if "pat" in off else hi) + 1e-9)),
    ]
    if leg:
        out.insert(-1, ("1時間足の直近の山谷の向き(最後の脚の版)", "h1zig", d.h1_zig == 1))
    keep = []
    for label, key, m in out:
        if key in off and key not in ("depth", "pat"):      # depth / pat は帯を広げる(外しきらない。候補は78.6%まで)
            continue
        if key == "k27" and "bu" in off:
            m = ~brk | dirok
        keep.append((label, key, m.astype(bool)))
    return keep


def passed(d, off=(), h4="dir_h4_hl", leg=False):
    if not len(d):
        return d
    m = np.ones(len(d), bool)
    for _, _, x in flags(d, off, h4, leg):
        m &= x.values
    return d[m]


# ---------------------------------------------------------------- 選ぶ(Q.both と同じ。切り替え付き)
def select(d, off=()):
    if not len(d):
        return d
    out = []
    for e in ("抜け", "戻り"):
        x = d[d.etype == e]
        if not len(x):
            continue
        parts = []
        for f in ("C3", "C2", "SH"):
            y = x[x.form == f].sort_values(["i", "side"], kind="stable")
            if "once" not in off:
                y = y.drop_duplicates(["side", "start_p", "end_i"])
            parts.append(y.drop_duplicates(["i", "side"]))
        y = pd.concat(parts)
        y = y.assign(_t=pd.to_datetime(y.time)).sort_values(["_t", "side", "form", "ladder"], kind="stable")
        if "hour1" not in off:
            last, k = {}, []
            for t, s in zip(y._t, y.side):
                ok = s not in last or t - last[s] > pd.Timedelta(hours=1)
                k.append(ok)
                if ok:
                    last[s] = t
            y = y[k]
        out.append(y)
    if not out:
        return d.iloc[:0]
    y = pd.concat(out)
    if "onebar" not in off:
        y = y.sort_values(["_t", "side", "etype"], key=lambda c: c.map({"抜け": 0, "戻り": 1}) if c.name == "etype" else c,
                          kind="stable").drop_duplicates(["_t", "side"])
    return y.sort_values("_t", kind="stable").drop(columns="_t").reset_index(drop=True)


def pool(T, nxt="nxt", ret="ret"):
    x = [T[k] for k in (nxt, ret) if len(T[k])]
    return pd.concat(x, ignore_index=True) if x else pd.DataFrame()


def count(d):
    if not len(d):
        return dict(rows=0, indep=0, spaced4=0, spaced1=0)
    return dict(rows=len(d), indep=G.independent(d), spaced4=G.spaced(d, 4), spaced1=G.spaced(d, 1))


def merged(parts):
    parts = [p[["time", "side", "wave_end_time"]] for p in parts if len(p)]
    if not parts:
        return dict(rows=0, indep=0, spaced4=0, spaced1=0)
    d = pd.concat(parts, ignore_index=True)
    d["start_p"] = 0
    d["pull_end"] = pd.to_datetime(d.wave_end_time).dt.floor("1h").astype(str)
    return count(d)


def per_day(c):
    return dict(c, **{k + "_per_day": round(v / DAYS, 4) for k, v in c.items()})


# ---------------------------------------------------------------- 条件の表
Q_ = {   # 条件: (札, 重さ, 引用, 場所)
    "dead": ("AIの仮定", "未決", "資料の文なし(K53は損切りを置く場所の文)", "CORE.csv 54行(K53) / code_round34/s34.py・round39 conditions.csv"),
    "rr": ("資料", "必須", "RR 1:2以上 / 2.0未満なら final_status を HOLD に強制降格", "CORE.csv 57行(K56)"),
    "depth": ("資料+AIの仮定(帯の外の幅)", "候補", "フィボナッチ 50-61.8% プライムゾーン / M162: 帯の少し外でもよい / 38.2%=1/3ロット", "CORE.csv 32行(K31)・31行(K30) / doctrine_v7.md 568行"),
    "pat": ("AIの仮定", "未決", "との3軸が同一価格帯で重なるか確認(幅も「形の端」も書いていない)", "CORE.csv 38行(K37)"),
    "band_all": ("資料+AIの仮定", "候補", "帯を使う3か所(押しの深さ・形の端・反転の足)をまとめて78.6%まで", "K31・K37・K40"),
    "k40": ("資料", "必須", "上位足の根拠ゾーンで下位足の反転が出ているか", "CORE.csv 41行(K40)"),
    "k40_zone": ("AIの仮定", "未決", "資料は「根拠ゾーン」。帯38.2〜61.8%だけにしたのはAI", "CORE.csv 41行(K40)"),
    "k03": ("資料", "必須", "発表直後60分は新規エントリー禁止が原則", "CORE.csv 4行(K03)"),
    "k05": ("資料", "必須", "ロング戦略全面禁止(円売り側) / USD/JPY 158-162帯等", "CORE.csv 6行(K05)"),
    "k06": ("資料(ATR×3と本数はAIの仮定)", "必須", "急落中の自律反発でのカウンタートレード(逆張り買い) = ギャンブル. 絶対禁止。", "CORE.csv 7行(K06)"),
    "k08": ("資料", "必須", "上位足に逆らわない", "CORE.csv 9行(K08)"),
    "k10": ("資料(どの足のATRかはAI)", "必須", "D1/W1 の主要ラインが直上/直下 ATR×3 以内なら強制 HOLD", "CORE.csv 11行(K10)"),
    "k25": ("資料(線の引き方はAI)", "必須", "最終的に収束して爆発するけど、それがどっちに行くか判断不能", "CORE.csv 26行(K25)"),
    "h4": ("資料+所有者(4時間足を下の足の組に使うのはAI)", "必須(どの足かは未決)", "entry direction must equal the Dow direction of the stated timeframe / M164: 4時間足の向きに進める(日足がレンジの時の答え)", "CORE.csv 16行(K15)・9行(K08) / owner_messages M164"),
    "k27": ("資料", "必須(抜けの入りだけ)", "3サイン揃いを必ず確認", "CORE.csv 28行(K27)"),
    "bu": ("資料(ためを小さい谷2つにしたのはAI)", "必須(抜けの入りだけ)", "①ビルドアップ: ブレイク直前に安値切り上げ/高値切り下げ", "CORE.csv 28行(K27)"),
    "k28": ("資料", "必須(抜けの入りだけ)", "次足の方向継続(フェイク除外)", "CORE.csv 29行(K28)"),
    "k49": ("資料(MA・MACDの数字はAI)", "必須", "`見送り`: 2軸以下", "CORE.csv 50行(K49)"),
    "k30": ("資料", "必須", "`1軸以下`: 見送り / `2軸`: 候補", "CORE.csv 31行(K30)"),
    "line": ("資料(線の幅はAI)", "必須", "a supporting line can be drawn … a \"no\" means wait", "CORE.csv 51行(K50)"),
    "pa": ("資料", "必須", "clear price action occurred(K50の6問)", "CORE.csv 51行(K50)"),
    "once": ("AIの仮定", "未決", "資料の文なし(形ごと・押しごとに最初の1回だけ)", "round39/conditions.csv「数え方・点」"),
    "hour1": ("AIの仮定", "未決", "資料の文なし(同じ向き1時間以内は1つ)。M200は1日数回を認めている", "round39/conditions.csv「数え方・点」"),
    "onebar": ("AIの仮定", "未決", "資料の文なし(同じ足の抜けと戻りは1回)。M162は両方を別々に記録", "owner_messages M162"),
    "noleave": ("AIの仮定", "未決", "資料の文なし(線から一度はっきり離れてから戻った時だけ)", "code_round36/lib36.py retests"),
    "turnhigh": ("AIの仮定(別の読み。厳しい方)", "未決", "戻って反発したか(反発の形は書いていない)", "CORE.csv 44行(K43)"),
    "die_off": ("AIの仮定(78.6%を100%にする)", "未決", "78.6% を実体で抜けた外側(損切りの場所の文)", "CORE.csv 54行(K53)"),
    "kwave3": ("所有者の4時間足の答えをAIが持ち込み(5本→3本)", "未決", "M166: あってる", "owner_messages M166"),
    "look_ext": ("AIの仮定(250本→最大2000本)", "未決", "資料の文なし", "code_round36/lib36.py"),
    "両方の波を数える(主B+別記録A)": ("所有者(Aは別に記録。混ぜて数えるのは不可。参考の合計)", "参考", "M167: Bの方がわかりやすいけど / M168: うん", "owner_messages M167・M168"),
    "leg": ("所有者(別に記録)。波を最後の脚に入れ替え", "別の版", "M167: Bの方がわかりやすいけど / M168: うん(Aは別に記録)", "owner_messages M167・M168"),
}
NAME = {"dead": "損切りの値段に先に届いた形は使わない", "rr": "利確が損切りの2倍以上", "depth": "押しの深さ38.2〜61.8%(→78.6%)",
        "pat": "形の端も帯の中(→78.6%)", "band_all": "帯の3か所まとめて(→78.6%)", "k40": "帯の中の反転の足(条件ごと)",
        "k40_zone": "反転の足を帯に限る(→78.6%)", "k03": "指標の前後60分", "k05": "158〜162円で買わない", "k06": "急な値動き",
        "k08": "週足・日足が逆でない", "k10": "すぐ先の大きな線・節目", "k25": "線が狭まる形", "h4": "4時間足が同じ向き(抜けの2つ目の印も)",
        "k27": "抜け: ため+4時間足(戻り以外)", "bu": "抜け: ためだけ", "k28": "抜け: 次の足を待つ", "k49": "5つの見方が3つ以上",
        "k30": "根拠が2つ以上", "line": "根拠の線が引ける", "pa": "値動きの根拠がある", "once": "形ごと・押しごとに1回",
        "hour1": "同じ向き1時間以内は1つ", "onebar": "同じ足の抜けと戻りは1回", "noleave": "戻り: 一度離れてから",
        "turnhigh": "戻りの反発を「前の足の高値超え」に(厳しい方)", "die_off": "波の終わり78.6%→100%", "kwave3": "波の山谷 左右5本→3本",
        "look_ext": "波の始まりを探す本数を広げる", "leg": "波を「最後の脚」にする"}
OFFS = {k: (k,) for k in ("dead", "rr", "depth", "pat", "k40", "k40_zone", "k03", "k05", "k06", "k08", "k10", "k25", "h4", "k27",
                          "bu", "k49", "k30", "line", "pa", "once", "hour1", "onebar")}
OFFS["band_all"] = ("depth", "pat", "k40_zone")
OFFS["h4"] = ("h4",)
AI_OFF = ("dead", "pat", "once", "hour1", "onebar")            # + 戻りの「一度離れてから」も外す
CAND_OFF = ("depth", "k40_zone")                              # 資料が「候補」の帯(2つの根拠は K30 で別に見る)


def run_base(T, off=(), h4="dir_h4_hl", nxt="nxt", ret="ret", leg=False):
    return select(passed(pool(T, nxt, ret), off, h4, leg), off)


if __name__ == "__main__":
    pairs = G.MAIN6 + ["S6"]
    data, waves = {}, {}
    for n in pairs:
        data[n], waves[n] = load(n)
        print("読んだ", n, {k: len(v) for k, v in data[n].items()}, flush=True)

    # ---- 検算: round39 の場面と同じになるか
    base = {n: run_base(data[n]) for n in pairs}
    for n in G.R39:
        old = pd.read_csv(G.ROOT / f"round39/scenes_{n}_z38.csv", encoding="utf-8-sig")
        a = sorted(zip(base[n].time, base[n].side)), sorted(zip(old.time, old.side))
        print("round39 と比べる", n, len(base[n]), len(old), "同じ" if a[0] == a[1] else "違う", G.independent(base[n]) if len(base[n]) else 0)
        assert a[0] == a[1], n
    # 選び方と数え方の検算(元の関数と同じか)
    for n in ("S3", "S1"):
        x = passed(pool(data[n]), off=("pat", "depth", "k40", "k49"))
        a = L.select(x.to_dict("records"), True)
        b = select(x)
        assert sorted(zip(a.time, a.side, a.etype)) == sorted(zip(b.time, b.side, b.etype)), "select"
        assert L.independent(a) == G.independent(a), "independent"
    print("DAYS", DAYS)

    # ---- 1. 漏斗
    fun = []
    stage_rows = {}
    for n in pairs:
        T = data[n]
        add = lambda stage, rows, **c: fun.append(dict(pair=G.PAIRS[n], stage=stage, rows=rows, rows_per_day=round(rows / DAYS, 3), **c))
        w = pd.DataFrame(waves[n])
        add("波(別々の大きい波)", len(w.drop_duplicates(["side", "i0"])))
        add("押し(波の端ごと)", len(w))
        add("帯に届いた押し(38.2%以上)", int(w.t38.notna().sum()))
        add("帯で止まっている押し(一番深い所が38.2〜61.8%)", int(w.deepest.between(*BAND).sum()))
        def cnt(d, stage=None):
            return {k + "_per_day": round(v / DAYS, 3) for k, v in count(d).items() if k != "rows"}

        def keep(stage, d):
            stage_rows.setdefault(stage, {})[n] = d
        brk, ret = T["brk"], T["ret"]
        both = pd.concat([brk, ret], ignore_index=True)
        add("反転の形が完成(線の抜け。帯38.2〜78.6%)", len(brk), **cnt(brk))
        keep("反転の形が完成(線の抜け。帯38.2〜78.6%)", brk)
        z = brk[brk.pattern_frac.between(*BAND) & brk.retrace.between(*BAND)]
        add("うち形の端も押しも帯38.2〜61.8%の中", len(z), **cnt(z))
        keep("うち形の端も押しも帯38.2〜61.8%の中", z)
        add("戻りの足(抜けた線まで戻って反発)", len(ret), **cnt(ret))
        keep("戻りの足(抜けた線まで戻って反発)", ret)
        add("抜け+戻り(ここから決まりを掛ける)", len(both), **cnt(both))
        keep("抜け+戻り(ここから決まりを掛ける)", both)
        cur = pool(T)
        add("抜けは次の足を待つ K28", len(cur), **cnt(cur))
        keep("抜けは次の足を待つ K28", cur)
        m = np.ones(len(cur), bool)
        for label, key, x in flags(cur):
            m &= x.values
            add(label, int(m.sum()), **cnt(cur[m]))
            keep(label, cur[m])
        s = select(cur[m])
        add("場面(1回ずつ・1時間・同じ足をまとめる)", len(s), **cnt(s))
        keep("場面(1回ずつ・1時間・同じ足をまとめる)", s)
        add("別々の機会(4時間でつなぐ。round39の数え方)", G.independent(s) if len(s) else 0)
    for stage, per_pair in stage_rows.items():
        c = merged([per_pair[n] for n in G.MAIN6])
        fun.append(dict(pair="6組まとめ", stage=stage, rows=c["rows"], rows_per_day=round(c["rows"] / DAYS, 3),
                        **{k + "_per_day": round(c[k] / DAYS, 3) for k in ("indep", "spaced4", "spaced1")}))
    f = pd.DataFrame(fun)
    f.to_csv(G.OUT / "funnel.csv", index=False, encoding="utf-8-sig")
    print(f.to_string(index=False), flush=True)

    # ---- 2・3. 条件を1つずつ
    res = {}

    def put(key, per_pair):
        res[key] = dict({G.PAIRS[n]: count(d) for n, d in per_pair.items()},
                        **{"6組まとめ": merged([per_pair[n] for n in G.MAIN6 if n in per_pair]),
                           "round39の5組": merged([per_pair[n] for n in G.R39 if n in per_pair]),
                           "資料の名指し(1h->5m,15m)": merged([per_pair[n] for n in ("S1", "S6")])})
        print(key, {k: v["indep"] for k, v in res[key].items()}, flush=True)

    put("基本", base)
    for k, off in OFFS.items():
        put(k, {n: run_base(data[n], off) for n in pairs})
    put("k28", {n: run_base(data[n], nxt="brk") for n in pairs})
    put("noleave", {n: run_base(data[n], ret="ret_noleave") for n in pairs})
    put("turnhigh", {n: run_base(data[n], ret="ret_turnhigh") for n in pairs})
    for w in ("die_off", "kwave3", "look_ext", "leg"):
        put(w, {n: run_base(load(n, w)[0], leg=w == "leg") for n in pairs})
    for h4, lab in (("dir_h4_push", "向き: 4時間足(M166の式)"), ("dir_a1_hl", "向き: 1つ上の足(今の式)"), ("dir_a1_push", "向き: 1つ上の足(M166の式)"),
                    ("dir_a2_hl", "向き: 2つ上の足(今の式)"), ("dir_a2_push", "向き: 2つ上の足(M166の式)"), ("not_opposite", "向き: 4時間足が逆でなければよい")):
        put(lab, {n: run_base(data[n], h4=h4) for n in pairs})
    leg = {n: run_base(load(n, "leg")[0], leg=True) for n in pairs}
    both_w = {n: pd.concat([x for x in (base[n], leg[n]) if len(x)], ignore_index=True) for n in pairs}
    put("両方の波を数える(主B+別記録A)", both_w)
    ai = {n: run_base(data[n], AI_OFF, ret="ret_noleave") for n in pairs}
    put("AIの仮定を全部外す(必須は残す)", ai)
    opened = {n: run_base(data[n], AI_OFF + CAND_OFF, ret="ret_noleave") for n in pairs}
    put("AIの仮定+候補の帯を外す", opened)
    for h4, lab in (("dir_a1_push", "一番開いた版+向き1つ上(M166の式)"), ("dir_h4_push", "一番開いた版+向き4時間(M166の式)"),
                    ("dir_a1_hl", "一番開いた版+向き1つ上(今の式)")):
        put(lab, {n: run_base(data[n], AI_OFF + CAND_OFF, h4=h4, ret="ret_noleave") for n in pairs})
    oleg = {n: run_base(load(n, "leg")[0], AI_OFF + CAND_OFF, h4="dir_h4_push", ret="ret", leg=True) for n in pairs}
    op = {n: run_base(data[n], AI_OFF + CAND_OFF, h4="dir_h4_push", ret="ret_noleave") for n in pairs}
    put("参考: 一番開いた版+向き4時間(M166)+別記録の波Aも足す", {n: pd.concat([x for x in (op[n], oleg[n]) if len(x)], ignore_index=True) for n in pairs})
    pd.to_pickle(op, G.SCR / "opened_push.pkl")
    put("参考: 一番開いた版で抜けの次の足も待たない(必須を外すので使えない)", {n: run_base(data[n], AI_OFF + CAND_OFF, nxt="brk", ret="ret_noleave") for n in pairs})

    rows = []
    for k, v in res.items():
        lab, weight, quote, where = Q_.get(k, ("", "", "", ""))
        if k.startswith("向き"):
            lab, weight, quote, where = ("AIの仮定(式と足の選び方)", "未決", "M171: 同じ見方を、足を1段ずつ下げてやる(文はAIが書き所有者が返した) / M166: 押し安値・戻り高値を終値で割るまで同じ向き",
                                         "owner_messages M171・M166")
        for pair, c in v.items():
            b = res["基本"][pair]
            rows.append(dict(condition=NAME.get(k, k), key=k, label=lab, weight=weight, pair=pair, **per_day(c),
                             delta_indep_per_day=round((c["indep"] - b["indep"]) / DAYS, 4),
                             delta_spaced4_per_day=round((c["spaced4"] - b["spaced4"]) / DAYS, 4), quote=quote, where=where))
    e = pd.DataFrame(rows)
    order = e[e.pair == "6組まとめ"].sort_values(["delta_indep_per_day", "delta_spaced4_per_day"], ascending=False).key.tolist()
    e["_o"] = e.key.map({k: i for i, k in enumerate(order)})
    e = e.sort_values(["_o", "pair"]).drop(columns="_o")
    e.to_csv(G.OUT / "conditions_effect.csv", index=False, encoding="utf-8-sig")
    print(e[e.pair == "6組まとめ"][["condition", "rows", "indep", "indep_per_day", "delta_indep_per_day", "spaced4_per_day", "spaced1_per_day", "rows_per_day"]].to_string(index=False))
    pv = e.pivot_table(index="condition", columns="pair", values="indep", sort=False)
    print(pv.to_string())

    days = sorted(d for d, c in per.items() if c >= 600)
    for lab, per_pair in (("今の作り", base), ("一番開いた版", opened), ("一番開いた版+M166", {n: run_base(data[n], AI_OFF + CAND_OFF, h4="dir_h4_push", ret="ret_noleave") for n in pairs})):
        x = pd.concat([per_pair[n][["time", "side", "wave_end_time"]] for n in G.MAIN6], ignore_index=True)
        for hours in (1, 4):
            keepi = []
            for side, g in x.groupby("side"):
                last = None
                for t in np.sort(pd.to_datetime(g.time).values):
                    if last is None or t - last > np.timedelta64(hours, "h"):
                        keepi.append(t)
                        last = t
            c = pd.Series(pd.to_datetime(keepi).date).value_counts()
            v = np.array([c.get(d, 0) for d in days])
            print("1日の分布", lab, f"{hours}時間あけ", "0回", int((v == 0).sum()), "1回", int((v == 1).sum()), "2回", int((v == 2).sum()),
                  "3回以上", int((v >= 3).sum()), "日数", len(v))

    # ---- 4. 費用
    cost = []
    for n in pairs:
        cur = pool(data[n])
        sets = {"候補(抜け+戻り、帯38.2〜61.8%、決まりの前)": cur[cur.retrace.between(*BAND) & ~cur.dead0.astype(bool)],
                "候補のうち利確が2倍以上": cur[cur.retrace.between(*BAND) & ~cur.dead0.astype(bool) & (cur.rr_w >= 2 - 1e-9)],
                "今の作りの場面(round39と同じ)": base[n], "一番開いた版の場面": opened[n]}
        for lab, d in sets.items():
            if not len(d):
                cost.append(dict(pair=G.PAIRS[n], set=lab, n=0))
                continue
            s, t = d.stop_pips.values.astype(float), d.target_pips.values.astype(float)
            c = np.asarray(L.spread(d.time), float)
            q = lambda x, p: round(float(np.percentile(x, p)), 2)
            ok = t > 0
            cost.append(dict(pair=G.PAIRS[n], set=lab, n=len(d), stop_p10=q(s, 10), stop_p25=q(s, 25), stop_med=q(s, 50), stop_p75=q(s, 75), stop_p90=q(s, 90),
                             target_p10=q(t, 10), target_med=q(t, 50), target_p90=q(t, 90), spread_med=q(c, 50), spread_p90=q(c, 90),
                             spread_of_stop_med_pct=q(c / s * 100, 50), share_stop_under5_pct=round(float((s < 5).mean() * 100), 1),
                             share_spread_over10pct=round(float((c > 0.1 * s).mean() * 100), 1),
                             breakeven_nocost_med_pct=q(s[ok] / (s[ok] + t[ok]) * 100, 50), breakeven_rise_med_pt=q(c[ok] / (s[ok] + t[ok]) * 100, 50),
                             breakeven_rise_p90_pt=q(c[ok] / (s[ok] + t[ok]) * 100, 90), rise_at_rr2_med_pt=q(c / (3 * s) * 100, 50),
                             rise_at_rr2_p90_pt=q(c / (3 * s) * 100, 90)))
    cost = pd.DataFrame(cost)
    cost.to_csv(G.OUT / "costs.csv", index=False, encoding="utf-8-sig")
    print(cost.to_string(index=False))
    pd.to_pickle(opened, G.SCR / "opened.pkl")
