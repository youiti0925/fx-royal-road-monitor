"""実験。観測専用 / READY通知不可 / 売買未使用。手順TW: 両側に仕掛ける形の部品(MOMENTUM_EXIT_PLAN.md「両側に仕掛ける形(手順 TW)」)。
ここには合計・勝率・もうけは無い。1 行 = 1 つの計画。本物の表で数える入口は run()(門を通し、ROYAL1_TRADES が無ければ止まる)。
試し(作り物の 1 分足だけ): nice python3 -B research_pdca/v7_scenes/code/step_tw_both.py test

place(plans, m1): plans の列 = PRE + 「交わるまでの本数」(2 本の線が交わるまで、計画の足から線の足で何本か。交わらなければ空。plans_real が計画の時の線の傾きから作る)
m1 の列 = t(足の始まり)・Bid/Ask の Open High Low Close。

文に無い所と、仮の読み(全部 AI の仮。番号はコードの〔仮n〕):
 1 組の 3 つ目「2倍の側だけ置く形」: 2 倍に足りる側の注文だけを置く。足りない側は置かないので、そちらが先に当たっても残った注文は消えない。
   主の列とは当たった時刻・側が違うことがあるので「片_」の列に別に持つ。「片側を置いて両側とも取り消す」読みの印は 参考_当たった側が2倍。
 2 交わる時刻まで: 計画の足の次を 1 本目として、j <= x の j 本目の足の終わりまで有効(線の点は足の終わりの時刻で置くので、x が整数の時の x 本目の足は交点の時刻までに閉じる)。
   x が小数の時は、足の途中では消さず floor(x) 本目まで。x が空か負(交点が過去=先では交わらない)は 48 本。x = 0 は置けない。
   交点が 48 本より先でも交点まで。本数は 1 分足がある枠だけを数える(週末・欠けは本数に入らない)。
 3 当たり足で利確にも届いた: 損切りに当たっていなければ利確(損切りが先)。
 4 置いた値段で入った足(足の途中)は、始値の判定をしない(始値の時はまだ持っていない)。損切りに当たれば損切りの値段。始値で入った足は xA と同じ判定を全部する。
 5 始値がもう利確の先で入る時も入る。出方は xA のまま(利確は利確の値段なので、理由が「利確」でも値段は損になり得る)。印 始値が利確の先。
 6 2倍以上は計画の値段(線)の列のまま。始値で入って幅が変わっても当て直さない。
 7 同じ向きを持っているかは見ない(持っている・いないの当てはめは無し)。足・時刻・2本の線(値段・傾き・交点までの本数)・損切り・利確が全部同じ計画は 1 つ(TW の決まりの足し)。
 8 データの終わりまでに期限が来ない物は 当たらず・消えた時刻 空。
 9 当たった行の 消えた時刻 は空(反対側は当たった時刻に消える)。分からない はその 1 分。
10 損切り・利確が無い・違う側の計画があれば、置かずに止まる(本物の表の使える行では 0 件)。
11 場面は計画の表 step_tw4_plans.csv.gz の使える ○(見つけた三角の全部から FINAL32 の最後の 20 の三角 4 個を除く。TW の決まりの足し)。
   run() は、この表に三角の欠けか 2本の線があれば、数えずに止まる(scene_problems)。「主の三角と並べる」印は ROYAL1_TRADES の c_cf の行の 組=主 と 三角だけの主=○ の両方を付ける。
12 数える前の絵の門(looked_gate)の名前は TW_<id>_<up|down>(CLAUDE.md の決まり。文には無い)。
"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
import importlib.util as _ilu
_sp_bn = _ilu.spec_from_file_location("tw_both_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = _ilu.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, FOLDER / "code" / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E2 = _load("tw_ed", "step_ed_engine.py")          # 1分足と xA の判定(hit・exit_xA)。読むだけの部品
EPS, OK, MAX_BARS = 1e-9, "○", 48
TF_SEC = {"M5": 300, "M15": 900}
SIDES = (("up", 1), ("down", -1))
PRE = ["id", "元", "線の足", "計画の時刻", "抜ける前の計画として使える"] + [f"{p}_計画_{k}" for p, _ in SIDES for k in ("線", "損切り", "利確", "2倍以上")]


_GATED = False          # 本物の入口(run())が門を通した後だけ True


def _guard(ids):
    """門を通した入口から呼ばれた時か、作り物(id が SYN で始まる)の時だけ集計できる。"""
    if _GATED: return
    bad = [str(i) for i in ids if not str(i).startswith("SYN")]
    if bad: raise SystemExit(f"数えない: 門を通っていないのに本物の id {bad[:3]}")


def plan_problems(plans):
    """使える行で、損切り・利確が無いか、入る値段の違う側にある物。-> [(id, up/down, 何が)]"""
    bad = []
    for r in plans[plans["抜ける前の計画として使える"] == OK].to_dict("records"):
        for p, s in SIDES:
            E, st, tp = (pd.to_numeric(r[f"{p}_計画_{k}"], errors="coerce") for k in ("線", "損切り", "利確"))
            if not s * (E - st) > EPS: bad.append((r["id"], p, "損切り"))
            if not s * (tp - E) > EPS: bad.append((r["id"], p, "利確"))
    return bad


def live_bars(x):
    """交点まで x 本 -> 有効な線の足の本数〔仮2〕。"""
    if pd.isna(x) or str(x) == "": return MAX_BARS
    x = float(x)
    if x < 0: return MAX_BARS                          # 交点が過去 = 先で交わらない
    return int(np.floor(x + 1e-9))


def window(t, sec, P, L):
    """t = 1分足の始まり(秒)。計画の時刻 P から線の足 L 本。-> (始めの番号, 終わりの番号(含まない), 期限の秒, 期限まで来たか)"""
    i0 = int(np.searchsorted(t, P, "left"))
    if L == 0: return i0, i0, P, True
    slots = np.unique(t[i0:i0 + (L + 1) * (sec // 60)] // sec)
    if len(slots) < L: return i0, len(t), None, False
    end = int((slots[L - 1] + 1) * sec)
    return i0, int(np.searchsorted(t, end, "left")), end, bool(t[-1] + 60 >= end)


def first_hit(b, i0, i1, orders):
    """orders = {"up": 値段, "down": 値段}(置いた側だけ)。買いは Ask の高値、売りは Bid の安値。-> (側, 番号 か None)"""
    got = {}
    for p, E in orders.items():
        w = np.flatnonzero(b.ah[i0:i1] >= E - EPS) if p == "up" else np.flatnonzero(b.bl[i0:i1] <= E + EPS)
        if len(w): got[p] = i0 + int(w[0])
    if not got: return "当たらず", None
    k = min(got.values()); at_k = [p for p, i in got.items() if i == k]
    return (at_k[0] if len(at_k) == 1 else "分からない"), k


def _ts(sec):
    return "" if sec is None else str(np.datetime64(int(sec), "s"))[:16]


def _bars(m1):
    assert m1.t.is_monotonic_increasing and m1.t.is_unique, "1分足の時刻が並んでいない・重なる"
    return E2.Bars(m1)


def place(plans, m1):
    """-> 1 行 = 1 つの計画(使える ○ だけ)。使う 1 分足は、当たった足・期限の足まで。"""
    _guard(plans["id"] if "id" in plans.columns else [])
    missing = [c for c in PRE + ["交わるまでの本数"] if c not in plans.columns]
    if missing: raise ValueError(f"計画の列が無い: {missing}")
    bad = plan_problems(plans)
    if bad: raise ValueError(f"計画の値段の側がおかしい {len(bad)} 件: {bad[:20]}")          # 〔仮10〕
    b = _bars(m1); t = b.t.astype("datetime64[s]").astype(np.int64); rows = []
    for r in plans[plans["抜ける前の計画として使える"] == OK].to_dict("records"):
        P = int(np.datetime64(str(r["計画の時刻"])[:16], "s").astype(np.int64))
        i0, i1, end, done = window(t, TF_SEC[r["線の足"]], P, live_bars(r["交わるまでの本数"]))
        px = {p: {k: float(r[f"{p}_計画_{k}"]) for k in ("線", "損切り", "利確")} for p, _ in SIDES}
        two = {p: r[f"{p}_計画_2倍以上"] == OK for p, _ in SIDES}
        o = {"id": r["id"], "元": r["元"]}
        for pre, placed in (("", ["up", "down"]), ("片_", [p for p, _ in SIDES if two[p]])):      # 〔仮1〕
            side, k = first_hit(b, i0, i1, {p: px[p]["線"] for p in placed}) if placed else ("置かない", None)
            v = dict(当たった側=side, 当たった時刻="" if k is None else _ts(t[k]), 入った値段="", 損切り="", 利確="", 消えた時刻="", 始値で入った="", 始値が利確の先="")
            if side == "分からない": v["消えた時刻"] = _ts(t[k])
            elif side == "当たらず": v["消えた時刻"] = _ts(end) if done else ""                      # 〔仮8〕
            elif side in ("up", "down"):
                s = 1 if side == "up" else -1; E = px[side]["線"]; op = float(b.entry_px(s, "o")[k])
                gap = s * (op - E) >= -EPS; fill = op if gap else E
                v.update(入った値段=round(fill, 3), 損切り=px[side]["損切り"], 利確=px[side]["利確"], 始値で入った=OK if gap else "",
                         始値が利確の先=OK if s * (fill - px[side]["利確"]) >= -EPS else "")
            o.update({pre + key: val for key, val in v.items()})
        hit, one = o["当たった側"] in px, o["片_当たった側"] in px
        o["組_全部"] = OK if hit else ""
        o["組_両側2倍"] = OK if hit and two["up"] and two["down"] else ""
        o["組_2倍の側だけ"] = OK if one else ""
        o["参考_当たった側が2倍"] = OK if hit and two[o["当たった側"]] else ""
        rows.append(o)
    return pd.DataFrame(rows)


def _exit(b, s, k, gap, stop, target):
    """入った足 k から xA。-> (足, 値段, 理由)"""
    if gap:
        got = E2.hit(b, s, k, stop, target)
    else:                                                          # 〔仮3・4〕
        adverse = float((b.bl if s > 0 else b.ah)[k]); favor = float((b.bh if s > 0 else b.al)[k]); got = None
        if s * (adverse - stop) <= E2.EPS: got = float(stop), E2.STOP
        elif s * (favor - target) >= -E2.EPS: got = float(target), E2.TARGET
    if got: return (k, *got)
    return E2.exit_xA(b, s, k + 1, stop, target)


def outcome(placed, m1):
    """place の表に、出た時刻(その1分足の始まり)・出た値段・理由(損切り/利確/まだ)を足す。当たっていない行は空。"""
    _guard(placed["id"])
    b = _bars(m1); out = placed.copy()
    for pre in ("", "片_"):
        cols = {k: [] for k in ("出た時刻", "出た値段", "理由")}
        for r in placed.to_dict("records"):
            side = r[pre + "当たった側"]; v = ("", "", "")
            if side in ("up", "down"):
                s = 1 if side == "up" else -1
                k = b.entry_index(np.datetime64(r[pre + "当たった時刻"], "ns"))
                i, px, why = _exit(b, s, k, r[pre + "始値で入った"] == OK, float(r[pre + "損切り"]), float(r[pre + "利確"]))
                v = ("" if i is None else str(b.t[i])[:16], "" if px is None else round(float(px), 3), why)
            for key, val in zip(cols, v): cols[key].append(val)
        for key, val in cols.items(): out[pre + key] = val
    return out


# ---------------- 本物の表(run からだけ呼ぶ) ----------------

PLANS = "step_tw4_plans.csv.gz"          # 手順TW4(決め 45。線の値は閉じた足の本数 n の番号): 見つけた三角の全部。計画の時刻=見つけた時刻。全部の値はその時刻までの足だけ
EXCLUDE20 = ("BL0137", "BL0125", "BL0184", "BL0256")          # FINAL32 の最後の 20 のうちの三角(見ない場面)
SAME_PLAN = ["線の足", "計画の時刻", "交わるまでの本数", "up_線の傾き", "down_線の傾き"] + [f"{p}_計画_{k}" for p, _ in SIDES for k in ("線", "損切り", "利確")]


def one_each(X):
    """足・時刻・2本の線・損切り・利確が全部同じ計画は 1 つ(先の番号を残す)。同じ計画の番号 = まとめた id の全部。"""
    same = X.groupby(SAME_PLAN, sort=False, dropna=False)["id"].transform(lambda v: " ".join(v))
    return X.assign(同じ計画の番号=same).drop_duplicates(SAME_PLAN).reset_index(drop=True)


def plans_real():
    """計画の表(PLANS)の使える ○ を読み、同じ計画を 1 つにする。-> (計画, 足 d)"""
    X = pd.read_csv(TAB / PLANS, comment="#", dtype=str, keep_default_na=False)
    X = X[X["抜ける前の計画として使える"] == OK].reset_index(drop=True)
    out = one_each(X)
    print("使える行", len(X), "-> 同じ計画を 1 つにして", len(out))
    _m1, d, _m = _load("tw_rc4", "step_rc4_both.py").data()
    return out, d


def scene_problems(scenes, found_ids):
    """場面の選び方が後の足を使っていないか。scenes = 場面の表の id・元、found_ids = 見つけた三角の id の全部。-> 理由の一覧(空なら通る)"""
    out = []
    tri = set(scenes.id[scenes["元"] == "三角"]); missing = set(found_ids) - tri
    if missing: out.append(f"三角: 見つけた {len(set(found_ids))} のうち {len(missing)} が場面に無い(後で抜けた物だけを選んでいる)")
    two = int((scenes["元"] == "2本の線").sum())
    if two: out.append(f"2本の線 {two} 行: 後で抜けた場面から選び、線を計画の時刻より後の時刻で読んでいる")
    return out


def check_slots(plans, m1, d):
    """本数の数え方(1分足がある枠)が、線の足の表 d の足と同じか。違えば止まる。"""
    t = m1.t.values.astype("datetime64[s]").astype(np.int64)
    for r in plans.to_dict("records"):
        tf = r["線の足"]; P = np.datetime64(r["計画の時刻"][:16], "ns"); L = live_bars(r["交わるまでの本数"])
        _i0, _i1, end, done = window(t, TF_SEC[tf], int(P.astype("datetime64[s]").astype(np.int64)), L)
        n = int(np.searchsorted(d.end[tf], P, "right"))
        if L and done and n + L - 1 < len(d.end[tf]) and np.datetime64(d.end[tf][n + L - 1], "s").astype(np.int64) != end:
            raise SystemExit(f"数えない: 線の足の本数の数え方が合わない {r['id']}")


def run():
    """数える入口。royal_count.py が結果を出した後に呼ぶ。-> 1 行 = 1 つの計画(合計はしない)。何も書かない。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate
    conditions_gate.require(FOLDER)
    royal = TAB / "ROYAL1_TRADES.csv.gz"
    if not royal.exists(): raise SystemExit("数えない: ROYAL1_TRADES が無い(王道を数えた後に呼ぶ)")
    BN.check_counted(TAB)
    read_ids = lambda name, cols: pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False, usecols=cols)
    found = read_ids("step_bl_tri.csv.gz", ["id"]).id
    why = scene_problems(read_ids(PLANS, ["id", "元"]), found[~found.isin(EXCLUDE20)])
    if why: raise SystemExit("数えない: 場面の選び方が後の足を使っている。" + " / ".join(why))
    global _GATED
    _GATED = True
    try:
        return _counted(royal)
    finally:
        _GATED = False


def _counted(royal):
    plans, d = plans_real()
    m1, _g = _load("tw_eng1", "royal_engine_by_designer.py").load()
    check_slots(plans, m1, d)
    P = place(plans, m1)
    import looked_gate
    looked_gate.require(FOLDER, look_names(P))                                               # 〔仮12〕
    R = pd.read_csv(royal, dtype=str, keep_default_na=False, usecols=["id", "組", "三角だけの主"])
    return mark_main(outcome(P, m1), plans, R)


def look_names(P):
    return sorted({f"TW_{r['id']}_{r[pre + '当たった側']}" for r in P.to_dict("records") for pre in ("", "片_") if r[pre + "当たった側"] in ("up", "down")})


def mark_main(out, plans, R):
    """主の三角(c_cf)と並べる印を足す。R = ROYAL1_TRADES の id・組・三角だけの主。"""
    same = dict(zip(plans["id"], plans["同じ計画の番号"]))
    R = R[R.id.str.endswith("_cf")]
    for name, ids in (("比べる_主の三角", set(R.id[R["組"] == "主"])), ("比べる_三角だけの主", set(R.id[R["三角だけの主"] == OK]))):
        out[name] = [OK if r["元"] == "三角" and any(i + "_cf" in ids for i in same[r["id"]].split()) else "" for r in out.to_dict("records")]
    return out


# ---------------- 試し(作り物の 1 分足だけ) ----------------

SPREAD = .004


def _mini(rows, spread=SPREAD):
    """rows = [(時刻, Bid の o h l c)] -> 1分足の表。Ask = Bid + spread。"""
    out = []
    for t, o, h, l, c in rows:
        r = {"t": pd.Timestamp(t)}
        for k, v in zip(("Open", "High", "Low", "Close"), (o, h, l, c)):
            r["Bid" + k] = round(v, 3); r["Ask" + k] = round(v + spread, 3)
        out.append(r)
    return pd.DataFrame(out)


def _plan(i="SYN1", P="2022-03-04T21:00", up=(100.100, 100.000, 100.400, OK), down=(99.900, 100.000, 99.600, OK), x="", tf="M5"):
    r = {"id": i, "元": "三角", "線の足": tf, "計画の時刻": P, "抜ける前の計画として使える": OK, "交わるまでの本数": x}
    for p, v in (("up", up), ("down", down)):
        r.update({f"{p}_計画_{k}": str(val) for k, val in zip(("線", "損切り", "利確", "2倍以上"), v)})
    return r


def _one(bars, **kw):
    m1 = _mini(bars); return outcome(place(pd.DataFrame([_plan(**kw)]), m1), m1).iloc[0].to_dict()


def _check(o, **want):
    bad = {k: (o[k], v) for k, v in want.items() if o[k] != v}
    assert not bad, (o["id"], bad)


def test_hand():
    F = (100.0, 100.01, 99.99, 100.0)                        # 何も起きない足
    at = lambda m, *v: (pd.Timestamp("2022-03-04T21:00") + pd.Timedelta(minutes=m), *(v or F))
    n = 0
    # 1 pip ちょうど: 買い 100.100。Ask の高値 = Bid の高値 + 0.004。ちょうど届けば当たり、0.001 足りなければ当たらない
    o = _one([at(0), at(1, 100.05, 100.096, 100.04, 100.05), at(2, 100.05, 100.397, 100.04, 100.39), at(3, 100.39, 100.400, 100.38, 100.39)]); n += 1
    _check(o, 当たった側="up", 当たった時刻="2022-03-04T21:01", 入った値段=100.1, 理由="利確", 出た時刻="2022-03-04T21:03", 出た値段=100.4)
    o = _one([at(0), at(1, 100.0, 100.095, 99.99, 100.05)]); n += 1
    _check(o, 当たった側="当たらず", 消えた時刻="", 理由="")
    # 売りは Bid の安値そのもの。損切り 100.000 は Ask の高値がちょうど届く(Bid 99.996)
    o = _one([at(0), at(1, 99.95, 99.96, 99.900, 99.92), at(2, 99.92, 99.996, 99.91, 99.95)]); n += 1
    _check(o, 当たった側="down", 入った値段=99.9, 理由="損切り", 出た値段=100.0, 出た時刻="2022-03-04T21:02")
    # 同じ 1 分で両方 -> 分からない。2倍の側が片方だけなら、その形は分からなくならない
    both = [at(0), at(1, 100.0, 100.12, 99.88, 100.0)]
    o = _one(both); n += 1
    _check(o, 当たった側="分からない", 当たった時刻="2022-03-04T21:01", 消えた時刻="2022-03-04T21:01", 組_全部="", 組_両側2倍="", 理由="", 片_当たった側="分からない")
    o = _one(both, down=(99.900, 100.000, 99.600, "×")); n += 1
    _check(o, 当たった側="分からない", 片_当たった側="up", 組_2倍の側だけ=OK, 片_理由="損切り", 片_出た値段=100.0)
    # 入った足で損切りにも当たる -> 負け(利確にも届いていても)
    o = _one([at(0), at(1, 100.0, 100.45, 99.95, 100.2)], down=(99.800, 100.000, 99.600, OK)); n += 1
    _check(o, 当たった側="up", 理由="損切り", 出た値段=100.0, 出た時刻="2022-03-04T21:01")
    # 足の途中で入った足は、始値が損切りの外でも損切りの値段(始値ではない)
    o = _one([at(0, 99.95, 99.96, 99.95, 99.96), at(1, 99.95, 100.2, 99.95, 100.2)], down=(99.800, 100.000, 99.600, OK)); n += 1
    _check(o, 当たった側="up", 理由="損切り", 出た値段=100.0, 始値で入った="")
    # 入った後、同じ 1 分で損切りと利確の両方 -> 損切り
    o = _one([at(0), at(1, 100.05, 100.11, 100.05, 100.1), at(2, 100.1, 100.45, 99.95, 100.2)]); n += 1
    _check(o, 当たった側="up", 理由="損切り", 出た時刻="2022-03-04T21:02", 出た値段=100.0)
    # 週末の穴: 月曜の始値がもう越えている -> 始値で入る(Ask)。本数は足のある枠だけ
    gap = [at(0), (pd.Timestamp("2022-03-06T22:00"), 100.2, 100.22, 100.19, 100.21)]
    o = _one(gap, x=2.5); n += 1
    _check(o, 当たった側="up", 入った値段=100.204, 始値で入った=OK, 当たった時刻="2022-03-06T22:00", 理由="まだ", 出た時刻="", 出た値段="")
    # 始値が利確の先(仮5): 入って、利確の値段で出る
    o = _one([at(0), (pd.Timestamp("2022-03-06T22:00"), 100.5, 100.52, 100.49, 100.5)]); n += 1
    _check(o, 当たった側="up", 入った値段=100.504, 始値が利確の先=OK, 理由="利確", 出た値段=100.4)
    # 下への窓: 売りは Bid の始値。出る足の始値が損切りの外なら始値
    o = _one([at(0), at(1, 99.85, 99.86, 99.84, 99.85), (pd.Timestamp("2022-03-06T22:00"), 100.3, 100.31, 100.29, 100.3)]); n += 1
    _check(o, 当たった側="down", 入った値段=99.85, 始値で入った=OK, 理由="損切り", 出た値段=100.304)
    # 期限: 交点まで 2.5 本 -> 2 本(21:00, 21:05)。3 本目で届いても当たらない。ちょうど 3.0 本は 3 本目(終わりが交点の時刻)まで入る
    late = [at(0), at(5), at(10, 100.0, 100.2, 99.99, 100.1)]
    for x in (2.0, 2.5):
        o = _one(late, x=x); n += 1; _check(o, 当たった側="当たらず", 消えた時刻="2022-03-04T21:10", 組_全部="")
    for x in (3.0, 3.2, -1.0):                     # 負 = 交点が過去 = 先では交わらないので 48 本
        o = _one(late, x=x); n += 1; _check(o, 当たった側="up", 当たった時刻="2022-03-04T21:10")
    for x in (0.0, 0.5):
        o = _one(late, x=x); n += 1; _check(o, 当たった側="当たらず", 消えた時刻="2022-03-04T21:00")
    # 場面の選び方: 見つけた三角が欠ける・2本の線がある -> 理由が出る。全部そろえば空
    S = pd.DataFrame({"id": ["a", "b"], "元": ["三角", "三角"]}); n += 1
    assert not scene_problems(S, ["a", "b"]) and len(scene_problems(S, ["a", "b", "c"])) == 1
    assert len(scene_problems(S.assign(元=["三角", "2本の線"]), ["a"])) == 1
    # 交わらない -> 48 本。欠けた枠(21:05〜21:09)は数えないので、48 本目は 01:00 の枠(期限 01:05)
    rows = [at(0)] + [at(5 * j) for j in range(2, 48)]
    o = _one(rows + [at(240, 100.0, 100.2, 99.99, 100.1)]); n += 1; _check(o, 当たった側="up", 当たった時刻="2022-03-05T01:00")
    o = _one(rows + [at(240), at(245, 100.0, 100.2, 99.99, 100.1)]); n += 1; _check(o, 当たった側="当たらず", 消えた時刻="2022-03-05T01:05")
    # 2倍の側だけ置く形: 2倍でない下が先に当たっても、上の注文は残る
    seq = [at(0), at(1, 99.95, 99.96, 99.88, 99.9), at(2, 99.9, 100.15, 99.9, 100.1)]
    o = _one(seq, down=(99.900, 100.000, 99.600, "×"), up=(100.100, 99.850, 100.600, OK)); n += 1
    _check(o, 当たった側="down", 片_当たった側="up", 片_当たった時刻="2022-03-04T21:02", 組_全部=OK, 組_両側2倍="", 組_2倍の側だけ=OK, 参考_当たった側が2倍="")
    o = _one(seq, down=(99.900, 100.000, 99.600, "×"), up=(100.100, 99.850, 100.600, "×")); n += 1
    _check(o, 片_当たった側="置かない", 組_2倍の側だけ="", 片_理由="")
    # 使えない行は出ない。側のおかしい計画は止まる
    q = _plan("SYN_X"); q["抜ける前の計画として使える"] = "×"
    assert len(place(pd.DataFrame([_plan(), q]), _mini([at(0)]))) == 1; n += 1
    bad = pd.DataFrame([_plan("SYN_B", up=(100.1, 100.2, 100.4, OK), down=(99.9, 100.0, 99.95, OK))])
    assert plan_problems(bad) == [("SYN_B", "up", "損切り"), ("SYN_B", "down", "利確")]
    try: place(bad, _mini([at(0)]))
    except ValueError: n += 1
    else: raise AssertionError("側のおかしい計画が通った")
    return n


def synth(seed, minutes=20000):
    """作り物の 1 分足(乱数の種で決まる)。週末の穴・欠けた分・Bid と Ask の差・時々の大きい足。"""
    rs = np.random.RandomState(seed); t = pd.date_range("2022-03-01", periods=minutes, freq="1min")
    wd, h = t.dayofweek.values, t.hour.values
    shut = (wd == 5) | ((wd == 4) & (h >= 22)) | ((wd == 6) & (h < 22))
    t = t[~shut & (rs.rand(len(t)) > .03)]; n = len(t)
    o = np.empty(n, int); hi = o.copy(); lo = o.copy(); c = o.copy(); last = 115000; prev = t[0]
    for i in range(n):
        jump = int(rs.randint(-300, 301)) if (t[i] - prev) > pd.Timedelta(hours=1) else int(rs.randint(-3, 4))
        wide = 20 if rs.rand() < .01 else 1
        o[i] = last + jump; c[i] = o[i] + int(rs.randint(-12, 13)) * wide
        hi[i] = max(o[i], c[i]) + int(rs.randint(0, 8)) * wide; lo[i] = min(o[i], c[i]) - int(rs.randint(0, 8)) * wide
        last, prev = c[i], t[i]
    sp = rs.randint(2, 31, n); m = {"t": t}
    for k, v in (("Open", o), ("High", hi), ("Low", lo), ("Close", c)):
        m["Bid" + k] = v / 1000; m["Ask" + k] = (v + sp) / 1000
    return pd.DataFrame(m)


def synth_plans(m1, seed, n=200):
    rs = np.random.RandomState(seed); rows = []
    for j in range(n):
        tf = ("M5", "M15")[rs.randint(2)]
        P = m1.t.iloc[rs.randint(100, len(m1) - 2000)].floor(f"{TF_SEC[tf] // 60}min")
        mid = float(m1.BidClose.iloc[m1.t.searchsorted(P) - 1]); px = {}
        for p, s in SIDES:
            E = round(mid + s * rs.randint(1, 200) / 1000, 3); st = round(E - s * rs.randint(10, 150) / 1000, 3); tp = round(E + s * rs.randint(10, 500) / 1000, 3)
            px[p] = (E, st, tp, OK if s * (tp - E) >= 2 * s * (E - st) - EPS else "×")
        x = ["", -1.0, 0.0, 0.4, 1.0, 2.0, 3.0, 3.7, 10.0, 25.5, 200.0][rs.randint(11)]
        r = _plan(f"SYN{j:04d}", str(P)[:16].replace(" ", "T"), px["up"], px["down"], x, tf)
        if j % 17 == 0: r["抜ける前の計画として使える"] = "×"
        rows.append(r)
    return pd.DataFrame(rows)


def slow(plans, m1):
    """別の書き方(1分ずつ順に読む)。place・outcome と突き合わせる。"""
    M = m1.to_dict("records"); out = {}; times = m1.t.values; stamp = lambda v: v.strftime("%Y-%m-%dT%H:%M")
    for r in plans[plans["抜ける前の計画として使える"] == OK].to_dict("records"):
        P = pd.Timestamp(r["計画の時刻"]); width = pd.Timedelta(seconds=TF_SEC[r["線の足"]]); x = r["交わるまでの本数"]; res = {}
        limit = MAX_BARS if x == "" or pd.isna(x) or float(x) < 0 else float(x) + 1e-9
        for pre in ("", "片_"):
            live = {p: s for p, s in SIDES if pre == "" or r[f"{p}_計画_2倍以上"] == OK}
            if not live: res[pre] = ("置かない", "", "", "", ""); continue
            slots, pos, got, side = [], None, None, "当たらず"
            for i in range(int(np.searchsorted(times, np.datetime64(P))), len(M)):
                m = M[i]
                if pos is None:
                    slot = m["t"].floor(width)
                    if not slots or slots[-1] != slot: slots.append(slot)
                    j = len(slots)
                    if j > limit: break
                    hits = [p for p, s in live.items() if (m["AskHigh"] >= float(r["up_計画_線"]) - 1e-9 if s > 0 else m["BidLow"] <= float(r["down_計画_線"]) + 1e-9)]
                    if not hits: continue
                    if len(hits) == 2: side, got = "分からない", (stamp(m["t"]), "", "", ""); break
                    side = hits[0]; s = live[side]; E, st, tp = (float(r[f"{side}_計画_{k}"]) for k in ("線", "損切り", "利確"))
                    op = m["AskOpen" if s > 0 else "BidOpen"]; gap = s * (op - E) >= -1e-9; pos = (s, st, tp, gap, i, stamp(m["t"]), round(op if gap else E, 3))
                s, st, tp, gap, i_in, t_in, fill = pos; pre_x = "Bid" if s > 0 else "Ask"
                op, worst, best = m[pre_x + "Open"], m[pre_x + ("Low" if s > 0 else "High")], m[pre_x + ("High" if s > 0 else "Low")]
                check_open = i > i_in or gap
                if check_open and s * (op - st) <= 1e-9: got = (t_in, fill, stamp(m["t"]), round(op, 3), "損切り")
                elif s * (worst - st) <= 1e-9: got = (t_in, fill, stamp(m["t"]), st, "損切り")
                elif s * (best - tp) >= -1e-9: got = (t_in, fill, stamp(m["t"]), tp, "利確")
                if got: break
            if side in ("up", "down"): got = got or (pos[5], pos[6], "", "", "まだ"); res[pre] = (side, got[0], got[1], got[2], got[4], got[3])
            else: res[pre] = (side, got[0] if got else "", "", "", "")
        out[r["id"]] = res
    return out


def compare(plans, m1):
    A = outcome(place(plans, m1), m1); B = slow(plans, m1); bad = []
    assert list(A.id) == list(B)
    for r in A.to_dict("records"):
        for pre in ("", "片_"):
            mine = (r[pre + "当たった側"], r[pre + "当たった時刻"])
            if mine[0] in ("up", "down"): mine += (r[pre + "入った値段"], r[pre + "出た時刻"], r[pre + "理由"], r[pre + "出た値段"])
            else: mine += ("", "", "")
            if mine != B[r["id"]][pre]: bad.append((r["id"], pre, mine, B[r["id"]][pre]))
    assert not bad, (len(bad), bad[:5])
    return A


def future(plans, m1, seed, cuts=25):
    """T より後の足を変える・消しても、T より前に決まった事(当たり・期限・出方)が変わらない。"""
    rs = np.random.RandomState(seed); base = outcome(place(plans, m1), m1); checked = 0
    for T in m1.t.iloc[np.sort(rs.choice(np.arange(200, len(m1) - 200), cuts, replace=False))]:
        T = T.ceil("5min") if rs.rand() < .5 else T
        past = m1[m1.t < T]; other = synth(seed + 1 + checked % 7, minutes=15000); other = other[other.t >= T]
        T_s = str(T)[:16].replace(" ", "T")
        for m2 in (past, pd.concat([past, other], ignore_index=True)):
            got = outcome(place(plans, m2), m2)
            for a, b in zip(base.to_dict("records"), got.to_dict("records")):
                for pre in ("", "片_"):
                    keys = [pre + k for k in ("当たった側", "当たった時刻", "入った値段", "損切り", "利確", "始値で入った", "始値が利確の先")]
                    for x, y in ((a, b), (b, a)):                       # どちらの側でも、T より前に決まった事はもう片方も同じ
                        if x[pre + "当たった時刻"] and x[pre + "当たった時刻"] < T_s:
                            assert [x[k] for k in keys] == [y[k] for k in keys], (a["id"], T_s, [x[k] for k in keys], [y[k] for k in keys])
                        if x[pre + "当たった側"] == "当たらず" and x[pre + "消えた時刻"] and x[pre + "消えた時刻"] <= T_s:
                            assert (y[pre + "当たった側"], y[pre + "消えた時刻"]) == ("当たらず", x[pre + "消えた時刻"]), (a["id"], T_s)
                        if x[pre + "出た時刻"] and x[pre + "出た時刻"] < T_s:
                            keys2 = [pre + k for k in ("出た時刻", "出た値段", "理由")]
                            assert [x[k] for k in keys2] == [y[k] for k in keys2], (a["id"], T_s)
            checked += 1
    return checked


def test_gate():
    """入口は、門 2 つの後、ROYAL1_TRADES が無ければ、何も読まずに止まる(門は偽物に差し替えて順番だけ見る)。"""
    import types
    g = globals(); keep = {k: sys.modules.get(k) for k in ("study_gate", "conditions_gate")}; keep_tab, keep_load = g["TAB"], g["_load"]; calls = []

    def no_load(*a): raise AssertionError("門の前後で読みに行った")

    def stop(*a): raise SystemExit("stop")
    try:
        for k in keep: sys.modules[k] = types.SimpleNamespace(require=lambda f, k=k: calls.append(k))
        g["TAB"], g["_load"] = FOLDER / "tables/_no_such_dir_tw", no_load
        try: run()
        except SystemExit as e: assert "ROYAL1_TRADES" in str(e)
        else: raise AssertionError("ROYAL1_TRADES が無いのに進んだ")
        assert calls == ["study_gate", "conditions_gate"]
        for k in keep:                                                      # 門が落ちたら、そこで止まる
            sys.modules[k].require = stop
            try: run()
            except SystemExit as e: assert str(e) == "stop"
            else: raise AssertionError(k + " が落ちても進んだ")
            sys.modules[k].require = lambda f: None
    finally:
        g["TAB"], g["_load"] = keep_tab, keep_load
        for k, v in keep.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v


def test_new_table():
    """本物の計画の表(id・元だけ)は場面の点検を通り、前の表(step_rc4_both)は止まる。"""
    rd = lambda n, c: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False, usecols=c)
    found = rd("step_bl_tri.csv.gz", ["id"]).id; found = found[~found.isin(EXCLUDE20)]
    assert scene_problems(rd(PLANS, ["id", "元"]), found) == []
    old = scene_problems(rd("step_rc4_both.csv.gz", ["id", "元"]), found)
    assert len(old) == 2, old
    return old


def test_guard():
    """門なしで本物の id を渡すと止まる。"""
    real = pd.DataFrame({"id": ["BL0001"]})
    for f in (lambda: place(real, None), lambda: outcome(real, None)):
        try: f()
        except SystemExit as e: assert "門を通っていない" in str(e)
        else: raise AssertionError("本物の id が通った")
    X = pd.DataFrame([dict(id=i, **{k: "1" for k in SAME_PLAN}) for i in ("SYN_a", "SYN_b")] + [dict({k: "1" for k in SAME_PLAN}, id="SYN_c", 計画の時刻="2")])
    y = one_each(X); assert list(y.id) == ["SYN_a", "SYN_c"] and list(y["同じ計画の番号"]) == ["SYN_a SYN_b", "SYN_c"]


def test():
    test_guard(); print("門なしの本物の id: 止まった")
    print("新しい表は場面の点検を通る / 前の表は止まる:", test_new_table())
    hand = test_hand(); print("手の答えの場面", hand, "通った")
    seen = {}
    for seed in (20270101, 20270102):
        m1 = synth(seed); plans = synth_plans(m1, seed); A = compare(plans, m1)
        for k, v in (("計画", len(A)), ("分からない", (A.当たった側 == "分からない").sum()), ("当たらず", (A.当たった側 == "当たらず").sum()), ("始値で入った", (A.始値で入った == OK).sum()),
                     ("始値が利確の先", (A.始値が利確の先 == OK).sum()), ("入った足で出た", ((A.出た時刻 == A.当たった時刻) & (A.出た時刻 != "")).sum()), ("片側の形が主と違う", (A.当たった時刻 != A.片_当たった時刻).sum())):
            seen[k] = seen.get(k, 0) + int(v)
    assert all(v for k, v in seen.items() if k != "始値が利確の先"), seen          # それは手の答えの場面で確かめる
    print("1分ずつの別の書き方と違い 0。作り物の中の場面の数", seen)
    m1 = synth(20270103, minutes=12000); plans = synth_plans(m1, 20270103, n=50)
    print("後の足を消す・変える", future(plans, m1, 20270103, cuts=8), "回で、前の判断の違い 0")
    test_gate(); print("入口の門: 通った")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]: raise SystemExit("python3 -B step_tw_both.py test(本物の表は royal_count の後に run() を呼ぶ)")
    test()
