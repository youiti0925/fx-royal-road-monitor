"""実験。観測専用 / 売買未使用。step_ix_bsbe の確かめ(作り物の足だけ。2001 年の日付)。走らせ方: python3 -B step_ix_bsbe.py test
(1) 手で答えを出した例 (2) わざと先の足を見る・向きを逆にした作りで (1) が落ちる (3) royal の sim と同じ (4) 入る時より後を消しても値段が同じ。"""
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

M = sys.modules["ix_bsbe_main"]; B = M.B
D = "2001-03-05 "


def T(hm, day=D):
    return np.datetime64(pd.Timestamp(day + hm), "ns")


# ---------------- 作り物の組み立て(買いで書く。売りは 200 で裏返す) ----------------
def df_of(parts, 売り=False, sp=None, s0=None):
    """parts = [(始まりの時刻, [(o,h,l,c), ...]), ...]。後の物が前の物を上書きする。sp = {時刻: 差(円)}"""
    rows = {}
    for start, bars in parts:
        t = pd.Timestamp(start if len(start) > 5 else D + start)
        for i, b in enumerate(bars): rows[t + pd.Timedelta(minutes=i)] = b
    if s0 is None: s0 = 0.0 if 売り else .01       # 売りは差 0 で作ると、買いの例のちょうど裏返しになる(Bid で見る山谷・線がずれない)
    t = sorted(rows); o, h, l, c = (np.array([rows[x][i] for x in t], float) for i in range(4))
    s = np.array([(sp or {}).get(x.strftime("%H:%M"), s0) for x in t])
    if 売り: o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c; o, h, l, c = o - s, h - s, l - s, c - s      # 出る側(Ask)が買いの Bid の裏返し
    d = {"t": pd.DatetimeIndex(t)}
    for k, v in (("Open", o), ("High", h), ("Low", l), ("Close", c)):
        d["Bid" + k] = np.round(v, 3); d["Ask" + k] = np.round(v + s, 3)
    return pd.DataFrame(d)


def flat(n, p, h=0.0):
    return [(p, p + h, p - h, p)] * n


# ================= S =================
RUN = dict(   # 入る 100.00(12:00)、主の損切り 99.90、利確 100.40、S の損切り 99.80(幅 0.2)
    普通=[(100, 100.02, 99.85, 99.95), (99.95, 99.97, 99.79, 99.80)],
    窓=[(100, 100.02, 99.95, 99.96), (99.70, 99.75, 99.65, 99.72)],
    両方=[(100, 100.02, 99.95, 99.97), (99.97, 100.45, 99.79, 100.20)],
    生き残る=[(100, 100.02, 99.85, 99.95), (99.95, 100.45, 99.94, 100.40)],
)
RUN_ANS = dict(普通=("損切り", 99.80, -1.0), 窓=("損切り", 99.70, -1.5), 両方=("損切り", 99.80, -1.0), 生き残る=("利確", 100.40, 2.0))


def mirror(x):
    return None if x is None else round(200 - x, 3)


def q_of(売り=False, **kw):
    q = dict(id="t", 形="e2", s=1, T=D + "12:00", E=100.0, stop=99.9, tp=100.4, kind="水平", name="x", stf="M5", ltf="M5", brk=D + "11:30", e0=D + "12:00", 触=None)
    q.update(kw)
    if 売り:
        q["s"] = -1
        for k in ("E", "stop", "tp", "線値", "波0", "波1", "b_px", "底", "山", "e0px"):
            if q.get(k) is not None: q[k] = mirror(q[k])
        if q.get("節目"): q["節目"] = [mirror(v) for v in q["節目"]]
    q["T"] = str(pd.Timestamp(q["T"]))[:19].replace(" ", "T")
    return q


def run_form(parts, q, form, 売り=False, gap=False):
    """parts の後ろに 12:00 から走る足を足して走らせる。"""
    sc = B.場面(q["s"], q["T"], q["E"], q["stop"], q["tp"])
    d = df_of(parts, 売り)
    return B.走らせる(B.足(d), sc, form)


def s_case(name, f, hist, good, edges, 売り対象=True):
    """good = q の材料(stop 99.80 になるはず)。edges = [(材料の上書き, 足の上書き, 状態, 値段)]"""
    bad = []
    base_hist = hist or [("11:00", flat(60, 100.0, .005))]
    for 売り in ((False, True) if 売り対象 else (False,)):
        q = q_of(売り, **good)
        P = M.値段(df_of(base_hist + [("12:00", RUN["普通"])], 売り))
        r = f(P, q); want = mirror(99.8) if 売り else 99.8
        if r != dict(状態="使う", 損切り=want): bad.append((name, "値段", 売り, r))
        # (4) 入る時より後を消しても同じ
        cut = M.値段(M.切る(df_of(base_hist + [("12:00", RUN["普通"])], 売り), pd.Timestamp(q["T"])))
        if f(cut, q) != r: bad.append((name, "後を消すと違う", 売り, f(cut, q), r))
        for nm, bars in RUN.items():
            if r["状態"] != "使う": break
            got = run_form(base_hist + [("12:00", bars)], q, M.損切り形(r["損切り"]), 売り)
            why, px, R = RUN_ANS[nm]
            px = mirror(px) if 売り else px
            g = (got["理由"], None if not got["部分"] else round(got["部分"][-1]["値段"], 3), None if got["R"] is None else round(got["R"], 3))
            if g != (why, px, R): bad.append((name, "走り " + nm, 売り, g, (why, px, R)))
    for kw, h, 状態, px in edges:
        q = q_of(False, **(good | kw))
        r = f(M.値段(df_of((h or base_hist) + [("12:00", RUN["普通"])])), q)
        if r["状態"] != 状態 or (px is not None and r["損切り"] != px): bad.append((name, "端", kw, r, 状態, px))
    # データの穴をまたぐ走り: 生き残った後に 70 時間切れる -> R は分からない
    q = q_of(False, **good)
    got = run_form(base_hist + [("12:00", RUN["普通"][:1]), ("2001-03-08 12:00", [(99.97, 100.45, 99.96, 100.4)])], q, M.損切り形(99.8))
    if not (got["穴"] and got["R"] is None and got["R_穴込み"] == 2.0): bad.append((name, "走り 穴", got["穴"], got["R"]))
    return bad


H_ATR = [("10:00", [(100, 100.1, 99.9, 100)] * 120)]          # 5 分足の幅 0.2 が続く = ATR 0.2


def days(low0=99.3, low1=99.81, low2=99.85, today=99.5, at=100.0):
    one = lambda lo: [(at, at + .005, lo, at)] + flat(9, at, .005)
    return [("2001-03-02 10:00", one(low0)), ("2001-03-05 10:00", one(low1)), ("2001-03-06 10:00", one(low2)), ("2001-03-07 10:00", one(today))]


def yokobai(far=101.0, n=6, low=99.81):
    b = [(far, far + .05, far - .05, far)] * 5                       # 5 分足 1 本。終値が遠い
    mid = flat(5 * n, 100.0, .05); mid[7] = (100, 100.05, low, 100)
    start = pd.Timestamp(D + "11:25") - pd.Timedelta(minutes=5 * (n + 1))
    return [(str(start), b + mid), ("11:25", flat(35, 100.3, .01))]          # 抜け始めの足 = 11:25〜11:30


def s_tests(name):
    f = getattr(M, name)
    day = dict(T="2001-03-07 12:00")
    if name == "S1":
        return s_case(name, f, None, dict(波0=99.596, 波1=100.596), [(dict(波0=None), None, "対象外", None), (dict(波0=100.0, 波1=101.0), None, "置けない", 100.204), (dict(波0=101.0, 波1=100.0), None, "分からない", None)])
    if name == "S2":
        return s_case(name, f, H_ATR, dict(線値=99.90), [(dict(線値=100.5), None, "使う", 99.9), (dict(線値=None), None, "分からない", None), (dict(線値=99.80), None, "使う", 99.7)])
    if name == "S3":
        return s_case(name, f, None, dict(kind="首", b_px=99.81), [(dict(kind="水平"), None, "対象外", None), (dict(b_px=None), None, "分からない", None), (dict(b_px=100.2), None, "置けない", 100.19)])
    if name == "S4":
        return s_case(name, f, None, dict(底=99.81), [(dict(底=None), None, "対象外", None), (dict(底=100.05), None, "置けない", 100.04), (dict(底=99.95), None, "使う", 99.94)])
    if name == "S7":
        return s_case(name, f, None, dict(固定幅=.2), [(dict(固定幅=None), None, "分からない", None), (dict(固定幅=.05), None, "使う", 99.95), (dict(固定幅=.5), None, "使う", 99.5)])
    if name == "S8":
        return s_case(name, f, None, dict(L11="有", 節目=[99.85, 99.82]), [(dict(L11="無", 節目=[]), None, "対象外", None), (dict(L11="分からない", 節目=[]), None, "分からない", None), (dict(節目=[100.03]), None, "置けない", 100.01)])
    if name == "S6":
        # s_case の走る足は D(03-05)の 12:00。ここは日をずらすので別に組む
        bad = []
        for 売り in (False, True):
            q = q_of(売り, **day); P = M.値段(df_of(days(), 売り)); r = f(P, q); want = mirror(99.8) if 売り else 99.8
            if r != dict(状態="使う", 損切り=want): bad.append((name, "値段", 売り, r))
            cut = M.値段(M.切る(df_of(days() + [("2001-03-07 12:00", RUN["普通"])], 売り), pd.Timestamp(q["T"])))
            if f(cut, q) != r: bad.append((name, "後を消すと違う", 売り))
            for nm, bars in RUN.items():
                got = B.走らせる(B.足(df_of(days() + [("2001-03-07 12:00", bars)], 売り)), B.場面(q["s"], q["T"], q["E"], q["stop"], q["tp"]), M.損切り形(want))
                why, px, R = RUN_ANS[nm]; px = mirror(px) if 売り else px
                if (got["理由"], round(got["部分"][-1]["値段"], 3), round(got["R"], 3)) != (why, px, R): bad.append((name, "走り " + nm, 売り, got["理由"], got["R"]))
        for hist, 状態, px in ((days(low1=99.9, low2=99.7), "使う", 99.69), (days()[1:2] + days()[3:], "分からない", None), (days(low2=100.02, low1=100.03, at=100.1), "置けない", 100.01),
                              ([("2001-02-28 10:00", flat(9, 100.0, .005))] + days()[1:2] + [("2001-03-12 10:00", flat(9, 100.0, .005))], "分からない", None)):
            q = q_of(False, **dict(day, T="2001-03-07 12:00" if "2001-03-12 10:00" not in [a for a, _ in hist] else "2001-03-12 12:00"))
            r = f(M.値段(df_of(hist)), q)
            if r["状態"] != 状態 or (px is not None and r["損切り"] != px): bad.append((name, "端", 状態, r))
        return bad
    if name == "S9":
        return s_case(name, f, yokobai(), dict(), [(dict(), yokobai(n=3), "対象外", None), (dict(), yokobai(low=99.7), "使う", 99.69), (dict(), yokobai(low=99.95), "使う", 99.94),
                                                 (dict(), [("2001-03-01 11:00", yokobai()[0][1][:5])] + [(yokobai()[0][0][:16], yokobai()[0][1])][:0] + [("10:55", yokobai()[0][1][5:]), yokobai()[1]], "分からない", None)])
    raise KeyError(name)


def s5_tests():
    bad = []
    cases = [   # 名前, 足, 分, (理由, 値段, R)。幅 0.1、保険 99.80
        ("終値で切る", [(100, 100.01, 99.85, 99.88), (99.87, 99.90, 99.86, 99.89)], 1, ("終値", 99.87, -1.3)),
        ("ひげは残る", [(100, 100.01, 99.85, 99.95), (99.95, 100.45, 99.94, 100.4)], 1, ("利確", 100.40, 4.0)),
        ("ちょうど線の終値は切らない", [(100, 100.01, 99.90, 99.90), (99.9, 100.45, 99.89, 100.4)], 1, ("利確", 100.40, 4.0)),
        ("窓", [(100, 100.02, 99.95, 99.96), (99.70, 99.75, 99.65, 99.72)], 1, ("損切り", 99.70, -3.0)),
        ("終値の後の窓(先に終値の合図)", [(100, 100.01, 99.85, 99.88), (99.60, 99.65, 99.55, 99.6)], 1, ("終値", 99.60, -4.0)),
        ("同じ分に保険と利確", [(100, 100.45, 99.79, 100.2)], 1, ("損切り", 99.80, -2.0)),
        ("同じ分に利確と終値割れ", [(100, 100.45, 99.85, 99.88), (99.9, 99.9, 99.9, 99.9)], 1, ("利確", 100.40, 4.0)),
        ("5分: 途中の終値は見ない", [(100, 100.01, 99.85, 99.88), (99.88, 99.96, 99.87, 99.95)] + flat(3, 99.95) + [(99.95, 100.45, 99.94, 100.4)], 5, ("利確", 100.40, 4.0)),
        ("5分: 5分の終値で切る", flat(4, 99.95) + [(99.95, 99.96, 99.85, 99.86), (99.84, 99.9, 99.83, 99.85)], 5, ("終値", 99.84, -1.6)),
    ]
    for 売り in (False, True):
        for nm, bars, 分, (why, px, R) in cases:
            q = q_of(売り)
            got = run_form([("11:00", flat(60, 100.0, .005)), ("12:00", bars)], q, M.S5(q, 分), 売り)
            g = (got["理由"], None if not got["部分"] else round(got["部分"][-1]["値段"], 3), None if got["R"] is None else round(got["R"], 3))
            if g != (why, mirror(px) if 売り else px, R): bad.append(("S5", nm, 売り, g))
    q = q_of(False)
    got = run_form([("11:00", flat(60, 100.0, .005)), ("12:00", [(100, 100.01, 99.95, 99.97)]), ("2001-03-08 12:00", [(99.97, 100.45, 99.96, 100.4)])], q, M.S5(q))
    if not (got["穴"] and got["R"] is None): bad.append(("S5", "穴", got["R"]))
    return bad


# ================= E =================
HIST = [("08:00", flat(60, 100.30, .02))]
TOUCH = [("09:00", [(100.30, 100.30, 100.10, 100.12), (100.12, 100.12, 100.00, 100.02)] + flat(3, 100.02, .01))]
AFTER = [("09:05", flat(70, 100.02, .01))]
BASE = HIST + TOUCH + AFTER
SHAPE = [(100.16, 100.16, 100.00, 100.01), (100.01, 100.03, 100.01, 100.02), (100.02, 100.05, 100.02, 100.04), (100.04, 100.09, 100.03, 100.06),
         (100.06, 100.07, 100.04, 100.05), (100.05, 100.06, 100.02, 100.03), (100.03, 100.05, 100.025, 100.04), (100.04, 100.06, 100.03, 100.05), (100.05, 100.12, 100.05, 100.11)]
E2P = BASE + [("09:05", [(100.02, 100.20, 100.02, 100.18)] + [(100.18, 100.19, 100.15, 100.16)] * 4), ("09:10", SHAPE), ("09:19", flat(60, 100.11, .005))]


def q_e(売り=False, **kw):
    q = q_of(売り, **(dict(tp=100.6, 触=D + "09:05", e0=D + "09:00", T=D + "09:19", E=100.12) | kw))
    q["線"] = (lambda P, j: 100.0)
    return q


def E_run(name, parts, 売り=False, sp=None, 切らない=False, **kw):
    q = q_e(売り, **kw); P = M.値段(df_of(parts, 売り, sp))
    f = getattr(M, name); 前も = kw.get("前も")
    q.pop("前も", None)
    return (f(P, q) if 前も is None else f(P, q, 前も=前も)), P, q


def E_check(name, cases):
    """cases = [(名前, parts, 材料の上書き, (状態, 時刻, 値段 or None, 途中))]。買いと売りの両方(値段は裏返し)。"""
    bad = []
    for 売り in (False, True):
        for nm, parts, kw, (状態, hm, px, mid) in cases:
            kw = dict(kw); sp = kw.pop("sp", None)
            r, _, q = E_run(name, parts, 売り, sp, **kw)
            want = None
            if px is not None:                                   # 始値で入る形は Ask(Bid+0.01)。材料の値段で入る形(E6・主と同じ)はそのまま裏返す
                want = round(200 - px + (0 if name in ("E6", "E7") else .01), 3) if 売り else px
            got = (r["状態"], None if r["t"] is None else str(r["t"])[11:16], r["値段"] if 状態 == "入る" else None, r["途中"])
            if got != (状態, hm if 状態 in ("入る", "置けない") else got[1], want if 状態 == "入る" else None, mid): bad.append((name, nm, 売り, got, (状態, hm, want, mid)))
            # (4) 入る所より後を消しても同じ
            if not 売り and r["状態"] == "入る" and r["t"] is not None:
                full = df_of(parts, 売り, sp); cut = M.切る(full, pd.Timestamp(r["t"]))
                if r["途中"]:
                    cut = full[full.t <= pd.Timestamp(r["t"])]
                f = getattr(M, name); qq = q_e(売り, **{k: v for k, v in kw.items() if k != "前も"})
                r2 = f(M.値段(cut), qq) if "前も" not in kw else f(M.値段(cut), qq, 前も=kw["前も"])
                if r2 != r: bad.append((name, nm, "後を消すと違う", r, r2))
    return bad


def hole(parts, after="09:07"):
    """after より後の足を 70 時間先へ飛ばす(その間は無い)。"""
    d = df_of(parts)
    t0 = pd.Timestamp(D + after); a, z = d[d.t < t0], d[d.t >= t0].copy(); z["t"] = z.t + pd.Timedelta("70h")
    return [(str(r.t), [(r.BidOpen, r.BidHigh, r.BidLow, r.BidClose)]) for r in pd.concat([a, z]).itertuples()]


STOPPED = ("09:07", [(100.02, 100.03, 99.89, 100.02)])


def e_tests(name):
    IN = lambda hm, px, mid=False: ("入る", hm, px, mid)
    NO = lambda x="入らない": (x, None, None, False)
    PUT = lambda hm: ("置けない", hm, None, False)
    if name == "E1":
        strong = ("09:10", [(100.02, 100.05, 100.02, 100.05), (100.05, 100.07, 100.05, 100.07), (100.07, 100.09, 100.07, 100.09), (100.09, 100.11, 100.09, 100.11), (100.11, 100.12, 100.11, 100.12)])
        P = BASE + [strong, ("09:15", flat(40, 100.12, .005))]
        return E_check(name, [("普通", P, {}, IN("09:15", 100.13)), ("窓で損切りの下", P + [("09:15", flat(5, 99.80))], {}, PUT("09:15")),
                              ("先に損切りに触れた", P + [STOPPED], {}, NO()), ("穴", hole(P), {}, NO("分からない")), ("e0 より後", P, dict(e0=D + "09:30", 前も=False), IN("09:30", 100.13)),
                              ("実体が小さい", BASE, {}, NO()), ("触れ無し", P, dict(触=None), NO("対象外"))])
    if name == "E2":
        return E_check(name, [("普通", E2P, {}, IN("09:19", 100.12)), ("窓で損切りの下", E2P + [("09:19", flat(3, 99.80))], {}, PUT("09:19")),
                              ("先に損切りに触れた", E2P + [STOPPED], {}, NO()), ("穴", hole(E2P), {}, NO("分からない")), ("離れない", BASE, {}, NO()),
                              ("5分足が線の下で閉じた", E2P + [("09:07", flat(3, 99.97))], {}, NO()), ("e0 より後", E2P, dict(e0=D + "09:30"), IN("09:30", 100.12)),
                              ("前も", E2P, dict(e0=D + "09:30", 前も=True), IN("09:19", 100.12))])
    if name == "E3":
        hi = [("08:40", [(100.30, 100.50, 100.30, 100.30)]), ("08:44", [(100.30, 100.44, 100.30, 100.30)]), ("08:49", [(100.30, 100.40, 100.30, 100.30)])]
        brk = ("09:20", [(100.02, 100.20, 100.02, 100.20)])
        flat_hi = [hi[0], ("08:44", [(100.30, 100.400, 100.30, 100.30)]), ("08:49", [(100.30, 100.399, 100.30, 100.30)])]
        P = HIST + hi + TOUCH + AFTER + [brk, ("09:21", flat(50, 100.20, .005))]
        kw = dict(brk=D + "08:40")
        return E_check(name, [("普通(一番急でない線)", P, kw, IN("09:21", 100.21)), ("窓で損切りの下", P + [("09:21", flat(3, 99.80))], kw, PUT("09:21")),
                              ("先に損切りに触れた", P + [STOPPED], kw, NO()), ("穴", hole(P), kw, NO("分からない")), ("線が引けない", BASE, kw, NO("対象外")),
                              ("抜けない(ほぼ平らな線)", HIST + flat_hi + TOUCH + AFTER, kw, NO()), ("前も", P, dict(kw, e0=D + "09:40", 前も=True), IN("09:21", 100.21))])
    if name == "E4":
        kw = dict(山=100.09, 底=100.00, 底時=D + "09:10", 押し時=D + "09:15")
        mid = lambda hm: ("入る", hm, 100.091, True)
        bad = E_check_mid(name, [("普通", E2P, kw, "09:18", 100.091, True), ("窓", E2P + [("09:18", [(100.15, 100.16, 100.14, 100.15)])], kw, "09:18", 100.16, False),
                                 ("同じ分に底も", E2P + [("09:18", [(100.05, 100.12, 99.89, 100.0)])], kw, "09:18", 100.091, True),
                                 ("e0 より後に置く", E2P, dict(kw, e0=D + "09:30"), "09:30", 100.12, False)])
        bad += E_check(name, [("先に底を割る", E2P + [("09:18", [(100.05, 100.06, 99.99, 100.0)])], kw, NO()),
                              ("分かる前に越えただけ", BASE + [("09:10", SHAPE[:8]), ("09:16", [(100.03, 100.11, 100.025, 100.04)]), ("09:18", flat(45, 100.05, .005))], kw, NO()),
                              ("穴", hole(E2P, "09:17"), kw, NO("分からない")), ("山が無い", E2P, {}, NO("対象外"))])
        return bad
    if name == "E5":
        kw = dict(山=100.09)
        P = E2P + [("09:19", [(100.11, 100.14, 100.10, 100.13), (100.13, 100.13, 100.07, 100.08)] + flat(40, 100.08, .005))]
        bad = E_check_mid(name, [("普通", P, kw, "09:20", 100.09, True), ("窓", P + [("09:20", [(100.02, 100.03, 100.01, 100.02)])], kw, "09:20", 100.03, False),
                                 ("同じ分に損切りも", P + [("09:20", [(100.13, 100.13, 99.85, 99.9)])], kw, "09:20", 100.09, True)])
        bad += E_check(name, [("60分 戻らない", E2P + [("09:19", flat(90, 100.15, .005))], kw, NO()), ("窓で損切りの下", P + [("09:20", flat(1, 99.80))], kw, PUT("09:20")),
                              ("穴", hole(E2P + [("09:19", flat(90, 100.15, .005))], "09:25"), kw, NO("分からない")), ("山が無い", P, {}, NO("対象外"))])
        return bad
    if name == "E6":
        kw = dict(山=100.09, e0=D + "09:05", e0px=100.035)
        bad = E_check(name, [("普通", E2P, kw, IN("09:05", 100.035)), ("損切りの下", E2P, dict(kw, e0px=99.85), PUT("09:05")), ("三角", E2P, {}, NO("対象外"))])
        for nm, bars, R in (("普通", [(100.02, 100.65, 100.02, 100.6)], 4.185), ("窓", [(99.80, 99.85, 99.75, 99.8)], -1.741), ("両方", [(100.02, 100.65, 99.89, 100.0)], -1.0), ("穴", None, None)):
            for 売り in (False, True):
                if bars is None:
                    parts = hole(HIST + TOUCH + [("09:05", flat(5, 100.02, .01)), ("09:10", [(100.02, 100.65, 100.02, 100.6)])])
                else:
                    parts = HIST + TOUCH + [("09:05", [(100.025, 100.025, 100.02, 100.02)]), ("09:06", bars)]
                r, _, q = E_run(name, parts, 売り, **kw)
                if r["状態"] != "入る": bad.append((name, "走り", nm, r)); continue
                got = B.走らせる(B.足(df_of(parts, 売り)), B.場面(q["s"], r["t"], r["値段"], q["stop"], q["tp"]), B.xA())["R"]
                if (got is None) != (R is None) or (R is not None and abs(got - R) > .002): bad.append((name, "走り", nm, 売り, got, R))
        return bad
    if name == "E7":
        u = dict(ふだん差=.4)
        P = E2P
        wide = {f"09:{m:02d}": .05 for m in range(19, 22)}
        all_wide = {f"{h:02d}:{m:02d}": .05 for h in (9, 10) for m in range(60) if not (h == 9 and m < 19)}
        bad = E_check(name, [("差がふつう = 主と同じ", P, u, IN("09:19", 100.12)), ("先に損切りに触れた", P + [("09:20", [(100.11, 100.11, 99.89, 100.11)])], dict(u, sp=wide), NO()),
                             ("30分戻らない", P, dict(u, sp=all_wide), NO()), ("穴", hole(P, "09:21"), dict(u, sp=wide), NO("分からない")), ("ふだんが分からない", P, {}, NO("分からない"))])
        for 売り in (False, True):
            r, Px, q = E_run(name, P, 売り, wide, **u)
            ans = ("入る", "09:22", round(200 - 100.11, 3) if 売り else 100.12)
            got = (r["状態"], str(r["t"])[11:16], r["値段"])
            if got != ans: bad.append((name, "差が戻ってから", 売り, got, ans))
            r, _, _ = E_run(name, P + [("09:22", flat(3, 99.80))], 売り, wide, **u)
            if r["状態"] != ("置けない" if r["状態"] == "置けない" else "入らない"): bad.append((name, "窓", 売り, r))
        return bad
    if name == "E8":
        sig = ("09:25", [(100.02, 100.02, 99.95, 99.96), (99.96, 100.05, 99.96, 100.05)])
        P = BASE + [sig, ("09:27", flat(40, 100.05, .005))]
        return E_check(name, [("普通", P, {}, IN("09:27", 100.06)), ("窓で損切りの下", P + [("09:27", flat(3, 99.80))], {}, PUT("09:27")),
                              ("先に損切りに触れた", P + [STOPPED], {}, NO()), ("穴", hole(P), {}, NO("分からない")), ("中へ戻らない", BASE, {}, NO()),
                              ("e0 より後", P, dict(e0=D + "09:40"), IN("09:40", 100.06))])
    raise KeyError(name)


def E_check_mid(name, cases):
    """指値・逆指値: (名前, parts, 材料, 時刻, 値段, 途中)。"""
    bad = []
    for 売り in (False, True):
        for nm, parts, kw, hm, px, mid in cases:
            r, _, q = E_run(name, parts, 売り, **kw)
            # 売りは山の値段と注文の向きを裏返す。指値の値段は Ask/Bid の差 0.01 を裏返しで吸収する
            # 指値・逆指値の値段はそのまま裏返し。始値で約定した時は Ask の 0.01 を戻す。E4「e0 より後」と E4/E5「窓」は始値
            at_open = nm in ("窓", "e0 より後に置く")
            want = round(200 - px + (.01 if at_open else 0), 3) if 売り else px
            got = (r["状態"], str(r["t"])[11:16], r["値段"], r["途中"])
            ok = got == ("入る", hm, want, mid)
            if not ok: bad.append((name, nm, 売り, got, (hm, want, mid)))
    return bad


# ================= R =================
def r_tests(name):
    bad = []
    if name == "R1":
        parts = BASE + [("09:10", [(100.02, 100.03, 99.89, 100.02)]), ("09:20", SHAPE), ("09:29", flat(30, 100.11, .005))]
        for 売り in (False, True):
            q = q_e(売り, T=D + "09:05")
            r = dict(終わった=True, 理由="損切り", 出た時刻=T("09:10"), 部分=[])
            got = M.R1(M.値段(df_of(parts, 売り)), q, r)
            ans = ("入る", "09:29", 99.89, 100.12) if 売り else ("入る", "09:29", 100.12, 99.88)
            g = (got["状態"], str(got["t"])[11:16], got["値段"], got["損切り"])
            if g != ans: bad.append((name, "普通", 売り, g, ans)); continue
            cut = M.R1(M.値段(M.切る(df_of(parts, 売り), pd.Timestamp(D + "09:29"))), q, r)
            if cut != got: bad.append((name, "後を消すと違う", 売り, cut))
            w = abs(got["値段"] - got["損切り"])
            for nm, bars, R in (("利確", [(100.11, 100.65, 100.10, 100.6)], None), ("窓", [(99.70, 99.75, 99.65, 99.7)], None), ("両方", [(100.11, 100.65, 99.80, 100.0)], -1.0), ("穴", None, None)):
                p2 = parts + [("09:30", bars)] if bars else hole(parts[:-1] + [("09:29", flat(1, 100.11)), ("09:30", [(100.11, 100.65, 100.10, 100.6)])], "09:30")
                x = B.走らせる(B.足(df_of(p2, 売り)), B.場面(q["s"], got["t"], got["値段"], got["損切り"], q["tp"]), B.xA())
                s = q["s"]
                ans_R = dict(利確=s * (q["tp"] - got["値段"]) / w, 両方=-1.0, 穴=None,
                             窓=s * ((mirror(99.70) if 売り else 99.70) - got["値段"]) / w)[nm]
                if (x["R"] is None) != (ans_R is None) or (ans_R is not None and abs(x["R"] - ans_R) > .01): bad.append((name, "走り " + nm, 売り, x["R"], ans_R))
        q = q_e(False, T=D + "09:05")
        P = M.値段(df_of(parts))
        if M.R1(P, q, dict(終わった=True, 理由="利確", 出た時刻=T("09:10"), 部分=[]))["状態"] != "対象外": bad.append((name, "利確なら入り直さない"))
        x = M.R1(M.値段(df_of(BASE)), q, dict(終わった=True, 理由="損切り", 出た時刻=T("09:10"), 部分=[]))
        if x["状態"] != "入らない": bad.append((name, "線に来ない", x))
        x = M.R1(M.値段(df_of(hole(parts, "09:22"))), q, dict(終わった=True, 理由="損切り", 出た時刻=T("09:10"), 部分=[]))
        if x["状態"] != "分からない": bad.append((name, "穴", x))
        return bad
    # R2: 主 買い 100.00 / 99.90。切られたら 99.90 で売り、損切り 100.00、利確 99.70
    for 売り in (False, True):
        for nm, first, second, ans_px, R in (("普通", (99.95, 99.96, 99.89, 99.9), (99.9, 99.91, 99.65, 99.68), 99.90, 2.0),
                                             ("窓", (99.80, 99.81, 99.79, 99.8), (99.8, 99.81, 99.55, 99.58), 99.80, 2.0),
                                             ("両方", (99.95, 99.96, 99.89, 99.9), (99.9, 100.05, 99.65, 99.7), 99.90, -1.0),
                                             ("切られた分の中で反対の損切りにも触れた", (99.95, 100.02, 99.89, 99.9), (99.9, 99.91, 99.65, 99.68), 99.90, -1.0),
                                             ("穴", (99.95, 99.96, 99.89, 99.9), None, 99.90, None)):
            q = q_of(売り, tp=100.4)
            parts = [("11:00", flat(60, 100.0, .005)), ("12:00", [(100, 100.005, 99.995, 100.0), first])]
            parts += [("12:02", [second])] if second else [("2001-03-08 12:00", [(99.9, 99.91, 99.65, 99.68)])]
            Bk = B.足(df_of(parts, 売り))
            main = B.走らせる(Bk, B.場面(q["s"], q["T"], q["E"], q["stop"], q["tp"]), B.xA())
            sc = M.R2(M.値段(df_of(parts, 売り)), q, main)
            if sc is None: bad.append((name, nm, 売り, "場面が無い", main["理由"])); continue
            want = mirror(ans_px) if 売り else ans_px
            if 売り: want = round(want, 3)
            x = B.走らせる(Bk, sc, B.xA())
            t_ok = sc.入る時刻 == T("12:01")
            px_ok = abs(sc.入る値段 - want) <= 1e-6
            R_ok = (x["R"] is None) if R is None else (x["R"] is not None and abs(x["R"] - R) <= .11)
            if not (t_ok and px_ok and sc.s == -q["s"] and R_ok): bad.append((name, nm, 売り, str(sc.入る時刻)[11:16], sc.入る値段, want, x["R"], R))
        q = q_of(売り)
        if M.R2(M.値段(df_of([("11:00", flat(70, 100.0, .005))], 売り)), q, dict(終わった=True, 理由="利確", 部分=[])) is not None: bad.append((name, "利確なら無し"))
    want = (-1, 99.9, 100.0, 99.7)
    if M.R2値(q_of(False)) != want: bad.append((name, "値段", M.R2値(q_of(False))))
    return bad


NAMES = [f"S{i}" for i in range(1, 10)] + [f"E{i}" for i in range(1, 9)] + ["R1", "R2"]


def hand(name):
    try:
        if name == "S5": return s5_tests()
        if name[0] == "S": return s_tests(name)
        if name[0] == "E": return e_tests(name)
        return r_tests(name)
    except Exception as e:                                                    # 落ちたのも「違い」
        return [(name, "例外", type(e).__name__, str(e)[:150])]


# ================= royal の sim と同じ =================
def vs_sim(count=160, seeds=(1, 2)):
    diff, n, entered = [], {}, {}
    for seed in seeds:
        Bk = B.作り物の足(seed, n=60000); G = B._royal(Bk); P = M.値段(Bk.df); rng = np.random.RandomState(100 + seed)
        m5 = P.B["M5"]
        for i in range(count):
            k0 = int(rng.randint(8000, P.n - 600)); s = int(rng.choice([1, -1])); E = float(P.ao[k0] if s > 0 else P.bo[k0])
            stop = round(E - s * rng.uniform(.05, .4), 3); tp = round(E + s * rng.uniform(.05, .8), 3)
            j = P.j5(k0) - 1; touch = j - int(rng.randint(2, 20))
            line = float(m5["l"][touch] if s > 0 else m5["h"][touch])
            seg_hi, seg_lo = (P.bh, P.bl) if s > 0 else (P.al, P.ah)
            kb = k0 - 40 + int(np.argmin(s * seg_lo[k0 - 40:k0 - 12])); kp = kb + 1 + int(np.argmax(s * seg_hi[kb + 1:k0 - 4]))
            q = dict(id=str(i), 形="e2", s=s, T=str(P.t[k0])[:19], E=E, stop=stop, tp=tp, kind="首", name="x", stf=("M5", "M15", "H1", "H4")[i % 4], ltf="M5",
                     brk=str(m5["end"][touch - 5])[:19], 固定幅=.15, e0=str(P.t[k0 - int(rng.randint(0, 10))])[:19], 触=str(m5["end"][touch])[:19], 線値=line,
                     波0=E - s * rng.uniform(.2, 1.0), 波1=E + s * rng.uniform(0, .3), b_px=E - s * rng.uniform(0, .3), 底=float(seg_lo[kb]), 山=float(seg_hi[kp]),
                     底時=str(P.t[kb])[:19], 押し時=str(P.t[kp + 2])[:19], e0px=E - s * rng.uniform(0, .02), ふだん差=float(rng.choice([.1, .4, 1.5])), L11=str(rng.choice(["有", "無"])),
                     節目=[E - s * rng.uniform(.02, .3)])
            q["線"] = (lambda P_, j_, v=line: v)

            def compare(name, sc, form, st, k, tp_=tp):
                got = B.走らせる(Bk, sc, form)
                if got["できない"]: return
                why, kk, px, _ = G.sim(sc.s, k, st, tp_, "xA", lambda j_, t_: 0)
                mine = ("まだ", None, None) if not got["終わった"] else (got["理由"], got["部分"][-1]["足"], round(got["部分"][-1]["値段"], 6))
                theirs = ("まだ", None, None) if why == "まだ" else (why, kk, round(px, 6))
                n[name] = n.get(name, 0) + 1
                if mine != theirs: diff.append((seed, i, name, mine, theirs))
            k_T = Bk.index(q["T"]); main = B.場面(s, Bk.t[k_T], E, stop, tp)
            compare("主", main, B.xA(), stop, k_T)
            compare("S5(保険1倍=主)", main, M.S5(q, 1, 1.0), stop, k_T)
            for name, f in M.S_FORMS.items():
                r = f(P, q)
                if r["状態"] == "使う": compare(name, main, M.損切り形(r["損切り"]), r["損切り"], k_T)
                same = dict(q)                                  # 主と同じ値段になる材料にした時
                compare(name + "=主", main, M.損切り形(stop), stop, k_T)
            for name, f in M.E_FORMS.items():
                r = f(P, q)
                if r["状態"] != "入る": continue
                entered[name] = entered.get(name, 0) + 1
                if r["途中"]: continue
                k = Bk.index(r["t"])
                compare(name, B.場面(s, r["t"], r["値段"], stop, tp), B.xA(), stop, k)
            main_r = B.走らせる(Bk, main, B.xA())
            r = M.R1(P, q, main_r)
            if r["状態"] == "入る":
                entered["R1"] = entered.get("R1", 0) + 1; compare("R1", B.場面(s, r["t"], r["値段"], r["損切り"], tp), B.xA(), r["損切り"], Bk.index(r["t"]))
            sc = M.R2(P, q, main_r)
            if sc is not None and not sc.途中入り:
                compare("R2", sc, B.xA(), sc.損切り, Bk.index(sc.入る時刻), sc.利確)
    return diff, n, entered


def test():
    total = 0
    for name in ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9"] + NAMES[9:]:
        M.MUT = None; bad = hand(name); total += len(bad)
        caught = {}
        for mut in ("先", "逆"):
            M.MUT = mut; caught[mut] = len(hand(name)); total += 0 if caught[mut] else 1
        M.MUT = None
        print(f"{name}: 手の例の違い {len(bad)} / わざと先の足を見る {caught['先']} 件落ちた / 向きを逆 {caught['逆']} 件落ちた")
        for b in bad[:6]: print("   ", b)
    diff, n, entered = vs_sim()
    print("royal の sim との比べ", sum(n.values()), "回、違い", len(diff)); print("  ", n); print("  入った数(作り物)", entered)
    for d in diff[:5]: print("   ", d)
    total += len(diff)
    print("全部の違い", total)
    sys.exit(1 if total else 0)
