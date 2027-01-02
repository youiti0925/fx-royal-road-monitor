"""実験。観測専用 / READY通知不可 / 売買未使用。
2段階目の1組目: 14項目の○×を v7 の読み(read.py)から出す。どれも入るのを止めない。勝ち負けは計算しない。
決まりは ../ITEMS_SPEC.md、資料に無い決め方は ../assumptions.csv。
python -B items.py run DIR [秒]  /  python -B items.py report DIR"""
import hashlib
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "v7_reading" / "code"))
import read                                                  # noqa: E402
import test_read                                             # noqa: E402  (読み込みの控えと131の時刻)
from read import np, pd, v6h                                 # noqa: E402

OK, NG, WAIT, UNK, NA = "○", "×", "まだ", "分からない", "対象外"
ANS = (OK, NG, WAIT, UNK, NA)
ITEMS = "K07 K08 K13 K14 K15 K17 K18 K20 K22 K23 K25 K27 K28 K38".split()
PTF = dict(BIG="M15", SMALL="M5")                             # 場面の足(前の作り v6i.PTF と同じ)
TFJ = dict(W="週", D="日", H4="4時間", H1="1時間", M15="15分", M5="5分")
ARROW = {1: "上", -1: "下", 0: "様子見"}
SHAPE = {1: "上", -1: "下", 0: "レンジ"}
CONVERGE = ("上昇ウェッジ", "下降ウェッジ", "対称三角", "上昇三角", "下降三角")
CLEAR = ("はっきり抜けた", "抜けた後に線へ戻った", "戻って返した")
EPS = 1e-9


def yn(b):
    return OK if b else NG


def scenes():
    B = pd.read_csv(HERE.parent / "v6_three_ways/tables/breaks.csv", comment="#")
    return [dict(id=r.id, T=r.break_time_utc, tf=PTF[r["size"]], sg=int(r.sg)) for _, r in B.iterrows()]


def side_of(sg):
    return "upper" if sg > 0 else "lower"


def scene_line(x):
    """場面の線(D01): 入る向きの側で、一番新しく抜けた線(抜け失敗でない物)。同じ時刻なら型の線、次に新しく引けた線。
    抜けた線が無い時だけ: 型の線、無ければ読みの斜めの線の一番新しい物。K17・K18・K20・K22・K24・K27・K28・K43 と絵は全部この1本。
    x["given"] = (線, 呼び名) があれば、選ばずにその線を使う(新しい場面の行の線。given_line で作る)。"""
    if "given" in x:
        e, word = x["given"]
        return (None, "") if e is None else (fix_back(x, e), word)
    S = x["R"]["slant"][x["tf"]][side_of(x["sg"])]
    broke = [e for e in S if e["brk_t"] and e["state"] not in ("抜けていない", "抜け失敗")]
    if broke:
        e = max(broke, key=lambda e: (e["brk_t"], e["pat"], e["born"]))
    else:
        pat = [e for e in S if e["pat"]]
        e = pat[0] if pat else S[0] if S else None
    return (None, "") if e is None else (fix_back(x, e), line_word(x, e))


def given_line(d, T, line_tf, ln, sg, born, **more):
    """外から渡す場面の線(斜め・水平・首)。状態は読みと同じ read.state_of で、時刻 T までの足から読む。
    ln=(a, 値段, b, 傾き, 触れた足)、born=読み始める足の番号(line_tf の足)。水平・首は傾き0。"""
    st = read.state_of(d, T, line_tf, ln, sg, born)
    return {**dict(pat=0, born=born, N=0, a_t="", b_t=""), **more, **st, "ln": ln}


def flat_line(x, what):
    """斜めの線だけの決まり: 場面の線が水平・首なら 対象外。x["flat"] = "水平" か "首"。"""
    return (NA, f"場面の線が{x['flat']}の線。{what}は斜めの線の決まりなので当てない") if x.get("flat") else None


def fix_back(x, e):
    """返した足(資料の「反発」): 線の読みの返し(直前の足の端を終値で越える)のうち、入る向きの色で、終値が帯(±0.25ATR)の入る向きの外にある足だけ。
    read.py は変えず、ここで探し直す。読みの答えは read_state・back_t_read に残す。帯の幅の ATR はその足の時刻の値(AIの仮定)。"""
    st = e.get("read_state", e["state"])
    if st not in ("抜けた後に線へ戻った", "戻って返した") or not e.get("touch_t"): return e
    d, sg = x["d"], x["sg"]; o, h, l, c = d.arr["M5"]; i, n5, line = _after_break(x, e)
    far = h if sg > 0 else l
    t = int(np.searchsorted(d.end["M5"], np.datetime64(e["touch_t"], "ns"), "left"))
    out = dict(e, read_state=st, back_t_read=e.get("back_t_read", e["back_t"]), state="抜けた後に線へ戻った", back_t="")
    for j in range(t + 1, n5):
        if sg * (c[j] - far[j - 1]) > EPS and sg * (c[j] - o[j]) > EPS and sg * (c[j] - line(j)) > .25 * atr_at(x, d.end["M5"][j]) + EPS:
            out.update(state="戻って返した", back_t=str(d.end["M5"][j])[:16]); break
    return out


def line_word(x, e):
    """線の呼び名(D36)。読みの型が「線の抜けだけ(型なし)」の時は「型の線」と書かず「線」。"""
    if not e["pat"]: return "斜めの線"
    return "線" if x["R"]["pattern"][x["tf"]]["name"] == read.NO_NAME else "型の線"


def since_break(x, e):
    """抜けた足から今までの5分足の本数(抜けた足=0)。抜けていなければ None。"""
    if e is None or not e["brk_t"] or e["state"] == "抜けていない": return None
    d = x["d"]; i = int(np.searchsorted(d.end["M5"], np.datetime64(e["brk_t"], "ns"), "left"))
    return d.n_at("M5", np.datetime64(x["R"]["T"], "ns")) - 1 - i


def confirmed(d, tf, up, n):
    """n本閉じた時点で確定している山(up)/谷の足(read の山谷)。"""
    return sorted(q for q in read.pivots(d, tf)[0 if up else 1] if q + read.WING[tf] <= n - 1)


def owner_lines(d, tf, up, born, N, pairs=False):  # K19 K21
    """K18・K20 用。所有者の決まりだけで引ける線を全部: 窓の一番外の山(谷) s と、20本以上離れた山(谷)、間に2回以上触れる。
    山谷は read の物。幅・触れ方の数字は v6h.line_of_side と同じ。-> (s, [dict(a,b,slope,touches,within,cross,dead)])
    pairs=True は触れが2回に満たない組も返す(within = 間4本の決まりを外した、幅の中の山谷の数)。"""
    o, h, l, c = d.arr[tf]; sign = 1 if up else -1; y = sign * (h if up else l); yc = sign * c
    L = np.array(sorted(read.pivots(d, tf)[0 if up else 1]), int)
    L = L[(L >= born - N) & (L <= born - 3)]
    if len(L) == 0: return None, []
    tol = .25 * float(d.X["atr"][tf][born - 1]); s = int(L[np.argmax(y[L])]); out = []
    for e in L:
        e = int(e)
        if abs(e - s) < 20: continue
        a, b = min(s, e), max(s, e); sl = (y[b] - y[a]) / (b - a); touches = []
        for i in L[(L >= a + 4) & (L <= b - 4)]:
            if abs(y[i] - (y[a] + sl * (i - a))) <= tol and (not touches or i - touches[-1] >= 4): touches.append(int(i))
        within = int((np.abs(y[L[(L > a) & (L < b)]] - (y[a] + sl * (L[(L > a) & (L < b)] - a))) <= tol).sum())
        if len(touches) < 2 and not pairs: continue
        over = lambda z0, z1: bool((yc[z0:z1] > y[a] + sl * (np.arange(z0, z1) - a) + .001).any())
        cross = over(a, b + 1)
        out.append(dict(a=a, b=b, slope=float(sl), touches=len(touches), within=within, cross=cross, dead=not cross and over(b + 1, born)))
    return s, out


# ---------------- 14項目。x = dict(R, d, tf, sg) ----------------
def shape_word(R, t):
    """形の言葉。崩れた形は、割った値段と足の時刻(UTC)を出す(D37)。"""
    b = R.get("shape_broken", {}).get(t)
    if b is None: return SHAPE[R["shape"][t]]
    return f"崩れた({'谷' if b['dir'] > 0 else '山'} {b['px']:.3f} を終値で{'割った' if b['dir'] > 0 else '超えた'}。{b['t']})"


def k07(x):  # K07
    R = x["R"]; got = [R["view"].get(t) for t in ("W", "D", "H4", "H1")]
    txt = " ".join(f"{TFJ[t]}{ARROW.get(v, '無し')}" for t, v in zip(("W", "D", "H4", "H1"), got))
    return yn(all(v in ARROW for v in got)), f"4つの足の流れ: {txt}"


def k08(x):
    R, sg = x["R"], x["sg"]; v, s = R["view"], R["shape"]
    txt = f"日足 流れ{ARROW[v['D']]}・形{shape_word(R, 'D')} / 4時間 流れ{ARROW[v['H4']]}・形{shape_word(R, 'H4')} / 入る向き{'買い' if sg > 0 else '売り'}"
    if (v["D"] == 0 or s["D"] == 0) and v["H4"] != 0:
        return yn(v["H4"] == sg), txt + " / 日足が様子見かレンジ→4時間足の流れに従う(M162・M164)"
    return yn(all(v[t] != -sg and s[t] != -sg for t in ("D", "H4"))), txt + " / 日足と4時間足の流れも形も逆でなければ○"


def k13(x):
    d, R = x["d"], x["R"]; T = np.datetime64(R["T"], "ns"); short, parts = [], []
    for t in read.TFS:
        n = d.n_at(t, T); H, L = confirmed(d, t, True, n)[-2:], confirmed(d, t, False, n)[-2:]
        if len(H) < 2 or len(L) < 2: short.append(TFJ[t]); continue
        h, l = d.arr[t][1], d.arr[t][2]
        parts.append(f"{TFJ[t]}={shape_word(R, t)}(山{h[H[0]]:.3f}→{h[H[1]]:.3f} 谷{l[L[0]]:.3f}→{l[L[1]]:.3f})")
    return (UNK if short else OK), " ".join(parts) + (f" / 確定した山谷が2つ無い足: {','.join(short)}" if short else "")


def k14(x):
    sg = x["sg"]; q = x["R"]["pull_low" if sg > 0 else "rally_high"]; nm = "直近の押し安値" if sg > 0 else "直近の戻り高値"
    if not q["found"]: return UNK, f"{nm}が5分足で見つからない"
    return yn(not q["broken"]), f"{nm} {q['px']:.3f}({q['t']} UTC)を終値で{'割った/超えた' if q['broken'] else '割っていない/超えていない'}"


def k14_break(x):
    """K14 が × の時の、終値で割った(超えた)最初の5分足。-> (時刻, 終値) か None。"""
    sg = x["sg"]; q = x["R"]["pull_low" if sg > 0 else "rally_high"]
    if not q["found"] or not q["broken"]: return None
    d = x["d"]; j = int(np.searchsorted(d.end["M5"], np.datetime64(q["t"], "ns"), "left")); c = d.arr["M5"][3]
    for k in range(j + 1, d.n_at("M5", np.datetime64(x["R"]["T"], "ns"))):
        if sg * (c[k] - q["px"]) < -EPS: return str(d.end["M5"][k])[:16], float(c[k])
    return None


def k15(x):
    R, sg, tf = x["R"], x["sg"], x["tf"]; v = R["view"][tf]
    why = "同じ" if v == sg else "逆" if v == -sg else "様子見"
    deep = f"(一番深い戻り{round(100 * R['view_deep_pct'][tf])}%)" if R["view_deep"][tf] else ""
    return yn(v == sg), f"{TFJ[tf]}足の流れ {ARROW[v]}{deep} と入る向き {'買い' if sg > 0 else '売り'} は{why}"


def _window(x):
    e, kind = scene_line(x)
    if e is None: return None
    d, tf, up = x["d"], x["tf"], x["sg"] > 0
    s, lines = owner_lines(d, tf, up, e["born"], e["N"])
    return e, kind, s, lines


def k17(x):  # K17
    if flat_line(x, "引き方(一番外から・20本以上・間に2回)"): return flat_line(x, "引き方(一番外から・20本以上・間に2回)")
    w = _window(x)
    if w is None: return UNK, "場面の線が無い(読みに入る向きの側の線が無い)"
    e, kind, s, _ = w; a, _, b, _, touches = e["ln"]
    c1, c2, c3 = a == s, b - a >= 20, len(touches) >= 2
    end = "" if c1 else (" 一番外は線の終わり側" if b == s else " 一番外の山谷を使っていない")
    return yn(c1 and c2 and c3), (f"{kind} {e['a_t']}〜{e['b_t']}: (1)始まりが{e['N']}本の一番外={yn(c1)}{end} "
                                  f"(2)両端{b - a}本={yn(c2)} (3)間の触れ{len(touches)}回={yn(c3)}")


def k18_flags(x):
    """D40: (一番急か, 一番外からか)。決められない時は None。"""
    w = _window(x)
    if w is None or not w[3]: return None
    e, _, s, lines = w; a, _, _, sl, _ = e["ln"]
    return abs(sl) >= max(abs(q["slope"]) for q in lines) - EPS, a == s


def k18(x):
    if flat_line(x, "一番急か一番外か"): return flat_line(x, "一番急か一番外か")
    w = _window(x)
    if w is None: return UNK, "場面の線が無い"
    e, kind, s, lines = w; a, _, b, sl, _ = e["ln"]
    if not lines: return UNK, "所有者の決まりで引ける線が同じ窓に1本も無い(読みの線と合わない)"
    top = max(abs(q["slope"]) for q in lines); steep = abs(sl) >= top - EPS; outer = a == s
    return yn(steep or outer), (f"同じ{e['N']}本の窓で引ける線は{len(lines)}本(場面の線を含む)。一番急={yn(steep)}"
                                f"(場面 {abs(sl) * 100:.2f}pips/本、一番急な候補 {top * 100:.2f}) 一番外から始まる={yn(outer)}")


def k20(x):
    if flat_line(x, "足した条件で引く線が消えないか"): return flat_line(x, "足した条件で引く線が消えないか")
    d, tf, up = x["d"], x["tf"], x["sg"] > 0; e, _ = scene_line(x)
    if e is not None: born, windows = e["born"], (e["N"],)
    else: born, windows = d.n_at(tf, np.datetime64(x["R"]["T"], "ns")), v6h.WINDOWS      # 場面の線が無い: 今の足から3つの窓を全部
    got = {}
    for N in windows:
        for q in owner_lines(d, tf, up, born, N, pairs=True)[1]: got.setdefault((q["a"], q["b"]), q)
    P = list(got.values())
    ok = [q for q in P if q["touches"] >= 2]; spacing = [q for q in P if q["touches"] < 2 and q["within"] >= 2]; none = len(P) - len(ok) - len(spacing)
    cross = sum(q["cross"] for q in ok); dead = sum(q["dead"] for q in ok); left = len(ok) - cross - dead; total = len(ok) + len(spacing)
    txt = (f"{'場面の線が無いので窓' + '・'.join(map(str, windows)) + '本。' if e is None else ''}足した条件なしで{total}本。足した条件で消えた: "
           f"触れの間4本{len(spacing)}本・両端の間を終値で割った{cross}本・2つ目の端の後で割れた{dead}本。残り{left}本"
           f"(参考: 端が20本以上離れた組{len(P)}のうち、幅0.25ATRの中の触れが2つ無い{none}組は数に入れていない)")
    if cross + dead + len(spacing): return NG, txt
    if e is not None: return OK, txt
    return (NA, txt + "。引ける線が無い") if not total else (UNK, txt + "。残っているのに読みに線が無い")


def k22(x):
    if flat_line(x, "斜めの線を使っているか"): return flat_line(x, "斜めの線を使っているか")
    R, sg, tf = x["R"], x["sg"], x["tf"]; e, kind = scene_line(x); used = []
    if e is not None: used.append(f"斜め({kind} {e['a_t']}〜{e['b_t']})")
    near = atr_h4(x); far = []                                  # 水平と役割の線は、今の終値から4時間足のATR1本分以内の物だけ(AIの仮定)
    lv = _level(x)
    if lv:
        dist = 100 * sg * (R["close_px"] - lv["px"])
        if dist <= near + EPS: used.append(f"水平 {lv['px']:.3f}")
        else: far.append(f"後ろの水平の線は近くに無い(一番近い物まで{dist:.0f}pips)")
    nk = R["neck"][tf]["bottoms" if sg > 0 else "tops"]
    if nk["name"] != "なし": used.append(f"首 {nk['neck_px']:.3f}({nk['name']})")
    role = sorted((q for q in R["levels"] if q["role"] == sg), key=lambda q: q["dist_pips"])
    if role:
        if role[0]["dist_pips"] <= near + EPS: used.append(f"役割が変わった線 {role[0]['px']:.3f}")
        else: far.append(f"役割が変わった線は近くに無い(一番近い物まで{role[0]['dist_pips']:.0f}pips)")
    return yn(e is not None), ("使える線: " + (" / ".join(used) if used else "無し") + ("" if e is not None else " / 斜めの線が無い")
                              + (f" / {'、'.join(far)}。近い=4時間足ATR{near:.0f}pips以内" if far else ""))


def atr_h4(x):
    """今の4時間足のATR(pips)。"""
    d = x["d"]; i = d.n_at("H4", np.datetime64(x["R"]["T"], "ns")) - 1 - d.off.get("H4", 0)
    return 100 * read.atr_i(d, "H4", i)


def _full_dist(x):
    """4条件を全部満たす一番近い水平の線まで: (後ろ側, 前側) pips。無ければ None。"""
    R, sg = x["R"], x["sg"]; now = R["close_px"]
    D = [100 * sg * (now - q["px"]) for q in R.get("levels_raw", R["levels"]) if q["f1_upper"] and q["f2_touch3"] and q["f3_round"] and q["f4_breaks_lt3"]]
    return min((v for v in D if v > 0), default=None), min((-v for v in D if v <= 0), default=None)


def _level(x):
    """入る値段(今の終値)のすぐ後ろの一番近い水平の線。"""
    R, sg = x["R"], x["sg"]; now = R["close_px"]
    pool = [q for q in R.get("levels_raw", R["levels"]) if sg * (now - q["px"]) > 0]      # ±3pipsでまとめる前の線から選ぶ
    n = lambda q: q["f1_upper"] + q["f2_touch3"] + q["f3_round"] + q["f4_breaks_lt3"]
    return min(pool, key=lambda q: (round(sg * (now - q["px"]), 5), -n(q), q["tf"] != "H4", q["tf"], q["bar_t"])) if pool else None


def k23_given(x):
    """場面の行の水平の線(首も水平)の4条件。回数はその線で数える(score4 = read.levels と同じ数え方)。
    x["k23_line"] = (数える足, 値段, 呼び名) か None(斜めの線だけの行)。"""
    if x["k23_line"] is None: return NA, "場面の線が斜めの線だけ。4条件は水平の線の決まりなので当てない"
    tf, px, word = x["k23_line"]; q = score4(x["d"], now64(x), tf, px)
    return yn(all(q["f"])), f"{px:.3f}({word}。{TFJ[tf]}足で数える) {text4(px, q['f'], q['stops'], q['breaks'])}"


def k23(x):
    if "k23_line" in x: return k23_given(x)
    q = _level(x)
    back, front = _full_dist(x); t = lambda v: "無し" if v is None else f"{v:.1f}pips"
    tail = f" / 4条件を全部満たす一番近い線まで: 後ろ側{t(back)}・前側{t(front)}"
    if q is None: return UNK, "今の終値の後ろ側に水平の線が無い" + tail
    f = (q["f1_upper"], q["f2_touch3"], q["f3_round"], q["f4_breaks_lt3"])
    dist = 100 * x["sg"] * (x["R"]["close_px"] - q["px"])
    return yn(all(f)), (f"{q['px']:.3f}({TFJ[q['tf']]}足の山谷、{dist:.1f}pips後ろ) 上の足で引ける={yn(f[0])} "
                        f"止め{q['stops']}回={yn(f[1])} キリ番まで{q['round_pips']}pips={yn(f[2])} 抜け{q['breaks']}回={yn(f[3])}" + tail)


# ---------------- D41: 場面で使う線にも同じ4条件(記録だけ。K23 の答えは変えない) ----------------
NONE4 = "無し"
K23_EXTRA = ("K23_wall", "K23_target", "K23_role", "K23_best_near")
COND4 = ("上の足で引ける", "止め3回以上", "キリ番20pips以内", "抜け3回未満")
SCORE_TF = "H1"                                # 足を持たない値段(壁・利確)を数える足(AI の仮定)
STOPS = HERE.parent / "v7_stops/tables/stops_131.csv"


def flags4(px, UP, UPW, stops, breaks):
    """4条件(read.levels の f1〜f4 と同じ式)。"""
    return (bool((np.abs(UP - px) <= UPW + EPS).any()), stops >= 3, bool(abs(px - np.round(px)) <= .20 + EPS), breaks < 3)


def score4(d, T, tf, px):
    """値段 px を tf の足で、read.levels と同じ数え方で採点する。"""
    off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (v[off:n] for v in d.arr[tf]); atr = d.X["atr"][tf][:max(0, n - off)]; a = max(0, len(c) - read.LEVEL_LOOK[tf])
    got, _ = read.v5.touch_events(o, h, l, c, atr, px, a, len(c))
    side = np.where(c[a:] > px + read.Z, 1, np.where(c[a:] < px - read.Z, -1, 0)); side = side[side != 0]
    breaks = int((np.diff(side) != 0).sum()); UP, UPW = read.upper_swings(d, T, tf)
    return dict(f=flags4(px, UP, UPW, len(got), breaks), stops=len(got), breaks=breaks)


def marks4(f):
    return "".join(yn(v) for v in f)


def text4(px, f, stops, breaks):
    return (f"上の足で引ける={yn(f[0])} 止め{stops}回={yn(f[1])} キリ番まで{100 * abs(px - np.round(px)):.1f}pips={yn(f[2])} 抜け{breaks}回={yn(f[3])}")


def stops_rows():
    T = pd.read_csv(STOPS, comment="#")
    return {(str(np.datetime64(r.T_utc.replace(" ", "T"), "s")), r.side, r.tf): r for r in T.itertuples()}


def _price4(x, px, name):
    """足を持たない値段: 1時間足で数える。ほかの足で数えた形は文に残す。-> (答え, 文, ○×4つ)"""
    d = x["d"]; T = now64(x); q = score4(d, T, SCORE_TF, px)
    other = "、".join(f"{TFJ[t]}足 {marks4(score4(d, T, t, px)['f'])}" for t in ("H4", "M15"))
    return yn(all(q["f"])), f"{px:.3f}({name}。{TFJ[SCORE_TF]}足で数える) {text4(px, q['f'], q['stops'], q['breaks'])} / 参考(4条件の順): {other}", marks4(q["f"])


def k23_lines(x, stops=None):
    """-> {列: (○/×/無し, 文, 4条件の○×)}。壁と利確の値段は v7_stops の表から(場面の時刻の物)。"""
    out = {}; R = x["R"]
    r = (stops if stops is not None else stops_rows()).get((str(now64(x).astype("datetime64[s]")), "買い" if x["sg"] > 0 else "売り", x["tf"]))
    for k, col, name, what in (("K23_wall", "wall_px", "wall_name", "先の壁"), ("K23_target", "tp1", "tp1_name", "利確の線")):
        px = None if r is None else getattr(r, col)
        out[k] = (NONE4, f"{what}の値段が v7_stops の表に無い", "") if px is None or pd.isna(px) else _price4(x, float(px), f"{what}={getattr(r, name)}")
    q = _role(x)[0]
    if q is None: out["K23_role"] = (NONE4, "入る向きの役割が変わった線が無い", "")
    else:
        f = tuple(bool(q[k]) for k in ("f1_upper", "f2_touch3", "f3_round", "f4_breaks_lt3"))
        out["K23_role"] = (yn(all(f)), f"{q['px']:.3f}(役割が変わった線。{TFJ[q['tf']]}足) {text4(q['px'], f, q['stops'], q['breaks'])}", marks4(f))
    near = atr_h4(x); L = [q for q in R.get("levels_raw", R["levels"]) if q["dist_pips"] <= near + EPS]
    fs = lambda q: tuple(bool(q[k]) for k in ("f1_upper", "f2_touch3", "f3_round", "f4_breaks_lt3"))
    if not L: out["K23_best_near"] = (NONE4, f"今の終値の前後 {near:.0f}pips(4時間足ATR)に水平の線が無い", "")
    else:
        q = min(L, key=lambda q: (-sum(fs(q)), q["dist_pips"], q["px"], q["tf"])); f = fs(q)
        bad = "・".join(c for c, v in zip(COND4, f) if not v) or "無し"
        out["K23_best_near"] = (yn(all(f)), f"前後{near:.0f}pipsで一番多く満たす線 {q['px']:.3f}({TFJ[q['tf']]}足の山谷、{q['dist_pips']:.1f}pips) 満たす数{sum(f)}/4 × の条件: {bad}。{text4(q['px'], f, q['stops'], q['breaks'])}", marks4(f))
    return out


def k25(x):
    R, tf = x["R"], x["tf"]; name = R["pattern"][tf]["name"]
    if name not in CONVERGE: return NA, f"{TFJ[tf]}足に狭くなる型が無い(読みの型={name})"
    got = {e_side: e for e_side in ("upper", "lower") for e in R["slant"][tf][e_side] if e["pat"]}
    if len(got) < 2: return UNK, f"{name}の線の状態が2本そろわない"
    st = {k: e["state"] for k, e in got.items()}
    broke = [k for k, s in st.items() if s not in ("抜けていない", "抜け失敗")]
    e, _ = scene_line(x)
    other = "" if e is None or e["pat"] or since_break(x, e) is None else f"(場面の線は型の線でない斜めの線で、{e['brk_t']}に抜けている。型の中かどうかは型の2本で見る)"
    return yn(bool(broke)), f"{name}: 上の線={st['upper']} 下の線={st['lower']} → {'抜けた後' if broke else '型の中'}{other}"


def k27_cluster(x, e, ref):
    """(3) の山谷。-> (線の値, ATR, 全部, D44: 場面の線の両端と間の触れに使った山谷を除いた物)"""
    d, tf, sg = x["d"], x["tf"], x["sg"]
    lv = float(v6h.at(e["ln"], ref)); A = read.atr_i(d, tf, ref - 1 - d.off.get(tf, 0))
    near = [q for q in confirmed(d, tf, sg > 0, ref) if q >= ref - 100 and abs(d.arr[tf][1 if sg > 0 else 2][q] - lv) <= .5 * A + EPS]
    own = {int(e["ln"][0]), int(e["ln"][2])} | {int(j) for j in e["ln"][4]}
    return lv, A, near, [q for q in near if q not in own]


def k27_counts(x):
    """D44 の列。抜けた線が無ければ None。"""
    e, _ = scene_line(x)
    if e is None or not e["brk_t"] or e["state"] == "抜けていない": return None
    ref = x["d"].n_at(x["tf"], np.datetime64(e["brk_t"], "ns") - np.timedelta64(5, "m"))
    _, _, near, other = k27_cluster(x, e, ref)
    return len(near), len(other)


def k27(x):
    d, R, tf, sg = x["d"], x["R"], x["tf"], x["sg"]; e, _ = scene_line(x)
    two, _why = k08(x); note = ""
    if R["view"]["D"] == 0 and R["view"]["H4"] == 0: two, note = NG, "(日足も4時間足も様子見)"
    if e is None: return UNK, f"場面の線が無い。(2)上の足と同じ向き={two}"
    if not e["brk_t"] or e["state"] == "抜けていない": return WAIT, f"まだ抜けていない。(2)上の足と同じ向き={two}{note}"
    brk = np.datetime64(e["brk_t"], "ns"); ref = d.n_at(tf, brk - np.timedelta64(5, "m"))   # 抜けた足より前に閉じた本数=抜けた足を含む足の番号
    # (1) 抜ける前のため
    P = confirmed(d, tf, sg < 0, ref)[-2:]; px = d.arr[tf][2 if sg > 0 else 1]
    if len(P) < 2: one, t1 = UNK, "確定した山谷が2つ無い"
    else:
        one = yn(read.step(px[P[0]], px[P[1]]) == sg)
        t1 = f"{'谷' if sg > 0 else '山'}{px[P[0]]:.3f}→{px[P[1]]:.3f}"
    # (3) 線の向こうに損切りがたまる所: 前の作り(missing_items k27 の印3)= 直近100本の確定した山(売りは谷)が、線の値から0.5ATR以内
    lv, A, near, other = k27_cluster(x, e, ref)
    vals = [f"{d.arr[tf][1 if sg > 0 else 2][q]:.3f}" for q in near[-3:]]
    three = yn(bool(near)); t3 = f"線の値{lv:.3f}の±{.5 * A * 100:.1f}pipsに{'山' if sg > 0 else '谷'}{len(near)}個{' ' + ','.join(vals) if vals else ''}(線の触れた点を除くと {len(other)} 個)"
    all3 = (one, two, three)
    ans = NG if NG in all3 else UNK if UNK in all3 else OK
    failed = e["state"] == "抜け失敗"
    return NG if failed else ans, (f"{'失敗した抜けの採点(抜け失敗なので答えは×)。' if failed else ''}抜けた足{e['brk_t']} (1)ため={one}({t1}) "
                                   f"(2)上の足と同じ向き={two}{note} (3)損切りがたまる所={three}({t3})")


def k28(x):
    d, tf, sg = x["d"], x["tf"], x["sg"]; e, kind = scene_line(x)
    if e is None: return UNK, "場面の線が無い"
    st = e["state"]
    ans = OK if st in CLEAR else WAIT if st in ("次の足待ち", "抜けていない") else NG
    if not e["brk_t"] or st == "抜けていない": return ans, f"{kind}: {st}"
    dec = e.get("dec_t") or e["brk_t"]; reached = e.get("reached", 1)
    i = int(np.searchsorted(d.end["M5"], np.datetime64(dec, "ns"), "left")); n5 = d.n_at("M5", np.datetime64(x["R"]["T"], "ns"))
    c = d.arr["M5"][3]; line = float(v6h.at(e["ln"], d.n_at(tf, read.prev5(d, i)))); w = sg * (c[i] - line); A = float(d.X["atr"]["M5"][i])
    nxt = f"次の足は{'同じ向き' if sg * (c[i + 1] - c[i]) > EPS else '戻った'}({100 * sg * (c[i + 1] - c[i]):+.1f}pips)" if i + 1 < n5 else "次の足はまだ"
    what = "状態を決めた足(0.3ATRに届いた足)" if reached else "0.3ATRに届いた足は無い。線の外の最後の足"
    return ans, f"{kind}: {st}({e['brk_no']}回目、外へ出た足{e['brk_t']})。{what}{dec}の抜け幅{100 * w:.1f}pips=5分ATRの{w / A:.2f}倍(基準0.3)。{nxt}"


def k38(x):
    R, tf = x["R"], x["tf"]; line = R["pattern"][tf]["name"]
    line_ok = line not in ("なし", read.NO_NAME)
    necks = [f"{n['name']}({n['kind']})" for n in (R["neck"][tf]["tops"], R["neck"][tf]["bottoms"]) if n["name"] != "なし"]
    return yn(line_ok or bool(necks)), f"線の型={line} / 首の型={','.join(necks) if necks else 'なし'}"


FUNCS = dict(K07=k07, K08=k08, K13=k13, K14=k14, K15=k15, K17=k17, K18=k18, K20=k20, K22=k22, K23=k23, K25=k25, K27=k27, K28=k28, K38=k38)


# ================ 2組目: 根拠と確かめ(K24 K29 K30 K31 K33 K34 K36 K40 K41 K42 K43) ================
# ローソク足の決め方は前の作りをそのまま使う: missing_items/code/items.py candle(180〜208行)・confirm(211〜214行)、
# v5/code/v5.py rev_candle(234〜237行)。深さと戻りの回数の数え方は v4/code/v4.py 618〜622行。
CANDLE = read.v5.items                                        # missing_items の items.py(名前が同じなので read 経由で取る)
rev_candle = read.v5.rev_candle
ITEMS2 = "K24 K29 K30 K31 K33 K34 K36 K40 K41 K42 K43".split()
AXIS_NAMES = dict(A="戻りの帯(K31)", B="反転の型(K33・M162)", C="役割が変わった線(K36)")


def now64(x):
    return np.datetime64(x["R"]["T"], "ns")


def scene_atr(x):
    d, tf = x["d"], x["tf"]
    return read.atr_i(d, tf, d.n_at(tf, now64(x)) - 1 - d.off.get(tf, 0))


def wave_text(w, sg, name):
    if w["dir"] == 0 or not w["ok"]: return f"{name}の波は読めない"
    band = f"帯{w['band_lo_px']:.3f}〜{w['band_hi_px']:.3f}"
    edge = "(始点は探した範囲の端)" if w.get("edge") else ""
    return (f"{name}の波 {w['start_px']:.3f}({w['start_t']}){edge}→{w['end_px']:.3f}({w['end_t']}){ARROW[w['dir']]}{'(入る向きと逆)' if w['dir'] == -sg else ''} "
            f"{band} 端の後の一番深い戻り{100 * w['depth']:.0f}%")


VOID = .786                                                 # doctrine_v7.md 125・220行「78.6% 最終ライン. その先 = トレンド失効」


def void_at(x, w, tf):
    """波の端の後、その波の足の終値が78.6%より深く戻していたら、その深さ(割合)。失効していなければ None。
    閉じた足だけ。どの足の実体かは資料に無い(AI の仮定: 波を測った足)。"""
    if not w.get("ok"): return None
    d, st = x["d"], w["dir"]; n = d.n_at(tf, now64(x))
    i = int(np.searchsorted(d.end[tf], np.datetime64(w["end_t"], "ns"), "left")); c = d.arr[tf][3][i:n]
    if not len(c): return None
    r = st * (w["end_px"] - float(c.min() if st > 0 else c.max())) / (st * (w["end_px"] - w["start_px"]))
    return float(r) if r > VOID + EPS else None


def voided(v):
    return f" → 失効(終値で{100 * v:.0f}%まで戻した)"


def k31(x):
    R, sg = x["R"], x["sg"]; w, w1 = R["wave"]["H4"], R["wave"]["H1"]
    v1 = void_at(x, w1, "H1")
    cut = ""
    if "wave_wide" in R and read.wave_cut(R, "H4"):
        q = R["wave_wide"]["H4"][max(read.WIDE_LOOK)]
        cut = f"(探す範囲で切れた。広げると始点 {q['start_px']:.3f}({q['start_t']}))"
    return _wave_answer(w, sg, wave_text(w, sg, "4時間足") + cut, " / 参考: " + wave_text(w1, sg, "1時間足") + ("" if v1 is None else voided(v1)), void_at(x, w, "H4"))


def k31_wide(x, tf="H4"):
    """D39 の記録(K31 の答えは変えない)。始点を 1000 本まで広げた波で、帯と届いたか。-> (答え, 文)"""
    look = max(read.WIDE_LOOK); w = x["R"]["wave_wide"][tf][look]; name = "4時間足" if tf == "H4" else "日足"
    a, t = _wave_answer(w, x["sg"], wave_text(w, x["sg"], f"{name}({look}本まで広げた)"), "", void_at(x, w, tf))
    have = w.get("have", look)
    return a, t + (f" / データが足りない(端から前は {have} 本まで)" if have < look else "")


def wave_a(x):
    """A = 4時間足の最後の一区切り(M167・M168。B は流れ全部 = wave.H4)。端は B と同じ。
    始点 = 端の足より前の、確定した一番新しい逆側の山谷(上げは谷)。-> 波の dict。B と同じなら same=1(B の中身)。"""
    w = x["R"]["wave"]["H4"]
    if w["dir"] == 0 or not w["ok"]: return dict(w, same=1)
    d, T, st, k = x["d"], now64(x), w["dir"], read.WING["H4"]
    n = d.n_at("H4", T); _, h, l, _ = d.arr["H4"]; Ft = np.datetime64(w["end_t"], "ns")
    je = d.n_at("H4", Ft - np.timedelta64(1, "m"))                                   # 端がある4時間足
    near = l if st > 0 else h
    P = [j for j in read.pivots(d, "H4")[1 if st > 0 else 0] if j < je and j + k <= n - 1]
    j0 = d.n_at("H4", np.datetime64(w["start_t"], "ns") - np.timedelta64(1, "m"))    # B の始点がある4時間足
    if not P or max(P) <= j0: return dict(w, same=1)
    j = max(P); start = float(near[j]); F = w["end_px"]; size = st * (F - start)
    if size <= 0: return dict(w, same=1)
    n5 = d.n_at("M5", T); s5 = d.n_at("M5", Ft) - 1; _, h5, l5, c5 = d.arr["M5"]      # 端の後の一番深い戻り(B と同じ数え方)
    near5 = l5 if st > 0 else h5
    if s5 >= 0: pb, after = float(c5[s5]), near5[s5 + 1:n5]
    else:                                                                             # 端の時刻に5分足が無い: 5分足が始まる前は4時間足(閉じた足だけ)
        e4, e0 = d.end["H4"], d.end["M5"][0]
        old = [j for j in range(je + 1, n) if e4[j - 1] < e0]                          # 5分足が始まる前に始まった4時間足
        pb, after = float(d.arr["H4"][3][je]), np.concatenate([near[old], near5[:n5]])
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    band = sorted([F - st * .5 * size, F - st * .618 * size])
    return dict(w, same=0, edge=0, start_px=start, start_t=str(d.end["H4"][j])[:16], pips=round(100 * size, 1),
                depth=round(float(st * (F - pb) / size), 3), band_lo_px=band[0], band_hi_px=band[1])


def _wave_answer(w, sg, txt, tail="", void=None):
    """答えの言葉は波の文のすぐ後。tail(参考の1時間足)は最後。"""
    if w["dir"] == 0 or not w["ok"]: return UNK, txt + tail
    if w["dir"] != sg: return NG, "逆: " + txt + ("" if void is None else voided(void)) + tail
    if void is not None: return NG, txt + voided(void) + tail                         # 失効した波に戻りの帯は無い
    reach = w["depth"] >= .5 - EPS
    deep = "(100%より深くまで行った)" if w["depth"] > 1 + EPS else "(61.8%より深くまで行った)" if w["depth"] > .618 + EPS else ""
    return yn(reach), txt + (" → 帯に届いた" if reach else " → 帯に届いていない") + deep + tail


def k31_a(x):
    w = wave_a(x); a, t = _wave_answer(w, x["sg"], wave_text(w, x["sg"], "A(4時間足の最後の一区切り)"), "", void_at(x, w, "H4"))
    return a, ("B と同じ: " if w["same"] else "") + t


def k30_a(x):
    g = dict(axes(x), A=k31_a(x)[0]); n = sum(v == OK for v in g.values()); u = sum(v == UNK for v in g.values())
    return OK if n >= 2 else UNK if n + u >= 2 else NG


def k29_a(x):
    return yn(all(v == OK for v in dict(axes(x), A=k31_a(x)[0]).values()))


def _neck(x, opposite=False):
    key = "bottoms" if (x["sg"] > 0) != opposite else "tops"
    return x["R"]["neck"][x["tf"]][key]


def _pattern_break(x):
    """型(三角・くさび・旗)の抜け(M162)。-> (答え, 文, 入る向きの型の線)"""
    R, tf, sg = x["R"], x["tf"], x["sg"]; name = R["pattern"][tf]["name"]
    if name not in CONVERGE and "フラッグ" not in name: return NG, f"三角・くさび・旗の型は無い(読みの型={name})", None
    got = {s: e for s in ("upper", "lower") for e in R["slant"][tf][s] if e["pat"]}
    mine, other = got.get(side_of(sg)), got.get(side_of(-sg))
    out = lambda e: e is not None and e["state"] not in ("抜けていない", "抜け失敗")
    if out(mine): return OK, f"{name}: 入る向きの線を終値で抜けた({mine['state']})", mine
    if out(other): return NG, f"{name}: 逆の側の線を抜けた(逆の型)", None
    if mine is None: return UNK, f"{name}: 入る向きの線の状態が無い", None
    return WAIT, f"{name}: 入る向きの線はまだ抜けていない({mine['state']})", None


def _neck_answer(x):
    n, o = _neck(x), _neck(x, True)
    if n.get("broke"): return NG, f"{n['name']} 首{n['neck_px']:.3f}。首を抜けた後に{'山を超えた' if x['sg'] < 0 else '底を割った'}(抜け失敗と同じ扱い)"
    if n["name"] != "なし":
        t = f"{n['name']}({n['kind']}) 首{n['neck_px']:.3f} 山谷{n['a_px']:.3f}({n['a_t']})・{n['b_px']:.3f}({n['b_t']})"
        return (OK, t + " 首を終値で抜けた") if n["kind"] == "成立" else (WAIT, t + " 首をまだ終値で抜けていない")
    if o["name"] != "なし": return NG, f"入る向きの型は無い。逆の型 {o['name']}({o['kind']}) 首{o['neck_px']:.3f} がある"
    return NG, "二つの山(底)・三尊(逆三尊)が無い"


def k33(x):
    a, t = _neck_answer(x); b, u, _ = _pattern_break(x)
    return a, t + f" / 型の抜け(M162)={b}: {u}"


def k34(x):
    n = _neck(x)
    if not n["name"].startswith("二つの"):
        o = _neck(x, True)
        return NA, "入る向きの二つの山(底)が無い" + (f"(首の型={n['name']})" if n["name"] != "なし" else "") + (f"。逆向きに{o['name']}はある" if o["name"].startswith("二つの") else "")
    A = scene_atr(x); diff = abs(n["a_px"] - n["b_px"])
    return yn(diff <= .5 * A + EPS), f"{n['name']} {n['a_px']:.3f}と{n['b_px']:.3f}の差{100 * diff:.1f}pips={TFJ[x['tf']]}足ATR{100 * A:.1f}pipsの{diff / A:.2f}倍(基準0.5倍以内)"


def _role(x):
    """入る向きの役割が変わった線。-> (近い物のうち選んだ線 or None, 一番近い線 or None, 近さの幅 pips)"""
    near = atr_h4(x); L = sorted((q for q in x["R"]["levels"] if q["role"] == x["sg"]), key=lambda q: (q["dist_pips"], q["px"]))
    inside = [q for q in L if q["dist_pips"] <= near + EPS]
    full = [q for q in inside if q["role_state"] == "成立"]
    return (full or inside or [None])[0], (L or [None])[0], near


def k36(x):
    q, first, near = _role(x)
    if q is None:
        far = "入る向きの役割が変わった線が無い" if first is None else f"一番近い線{first['px']:.3f}は{first['dist_pips']:.0f}pips先で遠い(4時間足ATR{near:.0f}pipsより遠い)"
        return NG, far
    three = f"止めた足{','.join(q['role_marks'][-2:])} 抜けた足{q['role_brk_t']} 戻って返した足{q['conf_t'] or 'まだ'}"
    back = f" 今は線の反対側に{q['beyond_pips']:.1f}pips出ている" if q["beyond_pips"] > 0 else ""
    return (OK if q["role_state"] == "成立" else WAIT), f"{q['px']:.3f}({q['dist_pips']:.0f}pips): {three}{back}"


def axes(x):
    a = k31(x)[0]
    b1, b2 = _neck_answer(x)[0], _pattern_break(x)[0]
    b = OK if OK in (b1, b2) else WAIT if WAIT in (b1, b2) else UNK if UNK in (b1, b2) else NG
    return dict(A=a, B=b, C=k36(x)[0])


def _axis_text(g):
    return " ".join(f"根拠{k}={v}" for k, v in g.items())


def k30(x):
    g = axes(x); n = sum(v == OK for v in g.values()); w = sum(v == WAIT for v in g.values()); u = sum(v == UNK for v in g.values())
    ans = OK if n >= 2 else UNK if n + u >= 2 else NG
    return ans, f"根拠の○は{n}個(まだ{w}個{'、分からない' + str(u) + '個' if u else ''}): " + _axis_text(g)


def _axis_prices(x):
    """根拠の値段: A=帯(下, 上)、B=首か抜けた型の線、C=役割の線。無ければ None。"""
    R, sg = x["R"], x["sg"]; w = R["wave"]["H4"]
    A = (w["band_lo_px"], w["band_hi_px"]) if w["ok"] and w["dir"] == sg else None
    B = None
    if _neck_answer(x)[0] == OK: B = _neck(x)["neck_px"]
    else:
        line = _pattern_break(x)[2]
        if line is not None: B = line["now_px"]
    q = _role(x)[0]
    return A, B, None if q is None else q["px"]


def k29(x):
    g = axes(x); A, B, C = _axis_prices(x)
    gap = lambda p: None if A is None or p is None else 100 * max(A[0] - p, p - A[1], 0.0)
    f = lambda v: "比べる値段が無い" if v is None else f"{v:.1f}pips"
    bc = None if B is None or C is None else 100 * abs(B - C)
    return yn(all(v == OK for v in g.values())), _axis_text(g) + f"。値段の離れ: 帯と型 {f(gap(B))}・帯と役割の線 {f(gap(C))}・型と役割の線 {f(bc)}(答えには使わない)"


def _m5(x, a, z):
    """5分足 a..z-1 の型(前の作りの candle)。"""
    d = x["d"]; o, h, l, c = d.arr["M5"]; s = max(0, a - 1)
    X = pd.DataFrame(dict(o=o[s:z], h=h[s:z], l=l[s:z], c=c[s:z], t=d.end["M5"][s:z]))
    A = d.X["atr"]["M5"][s:z]
    return [CANDLE.candle(X, i, A) for i in range(a - s, z - s)]


def _m15(x, a, z):
    """15分足 a..z-1 の型(前の作りの candle)。"""
    d = x["d"]; o, h, l, c = d.arr["M15"]; off = d.off.get("M15", 0); s = max(0, a - 1)
    X = pd.DataFrame(dict(o=o[s:z], h=h[s:z], l=l[s:z], c=c[s:z], t=d.end["M15"][s:z]))
    A = d.X["atr"]["M15"][s - off:z - off]
    return [CANDLE.candle(X, i, A) for i in range(a - s, z - s)]


def _m15_last(x):
    n = x["d"].n_at("M15", now64(x))
    return _m15(x, n - 1, n)[0]


def cname(k):
    return "/".join(k["names"]) or "名前なし"


def hhmm(k):
    return str(np.datetime64(k["time"], "m"))[5:]


def _after_break(x, e):
    """抜けた5分足の番号と、今の本数と、各5分足の時の線の値を返す関数。"""
    d, tf = x["d"], x["tf"]
    i = int(np.searchsorted(d.end["M5"], np.datetime64(e["brk_t"], "ns"), "left")); n5 = d.n_at("M5", now64(x))
    line = lambda j: float(v6h.at(e["ln"], d.n_at(tf, read.prev5(d, j))))
    return i, n5, line


def confirm_bar(x):
    """確かめた足(K28 が○になった足 = 0.3ATR に届いた足の次の5分足)の番号。まだ確かめていない・抜け失敗なら None。"""
    e, _ = scene_line(x)
    if e is None or e["state"] not in CLEAR: return None
    k = int(np.searchsorted(x["d"].end["M5"], np.datetime64(e.get("dec_t") or e["brk_t"], "ns"), "left")) + 1
    return k if k < x["d"].n_at("M5", now64(x)) else None


def break_bars(x):
    """K40 で反転の足に数えない5分足の番号: 抜けた足(外へ出た足・0.3ATRに届いた足)と確かめた足。"""
    e, _ = scene_line(x)
    if e is None or not e["brk_t"] or e["state"] == "抜けていない": return set()
    m = lambda t: int(np.searchsorted(x["d"].end["M5"], np.datetime64(t, "ns"), "left"))
    return {m(e["brk_t"]), m(e.get("dec_t") or e["brk_t"])} | ({confirm_bar(x)} - {None})


def line_band(x):
    """場面の線の帯の半分の幅。x["band"](別の案を記録する時だけ)があればその値、無ければ 0.25ATR。"""
    return x["band"] if "band" in x else .25 * scene_atr(x)


def k24_return(x, old=False):
    """K24 の戻り。-> (終値が帯の外に出た5分足, ひげが帯に届いた5分足)。無ければ None。
    戻りは確かめた足より後の足だけで数える(資料 K28)。old=True は前の数え方(確かめの前も数える)。"""
    sg = x["sg"]; e, _ = scene_line(x)
    if e is None or not e["brk_t"] or e["state"] in ("抜けていない", "抜け失敗"): return None, None
    kc = -1 if old else confirm_bar(x)
    i, n5, line = _after_break(x, e); w = line_band(x); _, h, l, c = x["d"].arr["M5"]; near = l if sg > 0 else h
    left = None
    for j in range(i, n5):                                      # 終値が帯の外(抜けた向き)に出た後、ひげが帯に届いた足
        if left is None:
            if sg * (c[j] - line(j)) > w + EPS: left = j
        elif kc is not None and j > kc and sg * (near[j] - line(j)) <= w + EPS: return left, j
    return left, None


def k24_away(x):
    """D45(記録だけ): 確かめた足から戻る足の前まで(まだなら今まで)に、終値が線から一番離れた幅と本数。"""
    sg = x["sg"]; e, _ = scene_line(x); kc = confirm_bar(x)
    if e is None or kc is None: return None
    touch = k24_return(x)[1]; i, n5, line = _after_break(x, e); c = x["d"].arr["M5"][3]; z = n5 if touch is None else touch
    far = max(float(sg * (c[j] - line(j))) for j in range(kc, z))
    return dict(pips=round(100 * far, 1), atr=round(far / scene_atr(x), 2), bars=z - kc)


def k24_away_cols(x):
    a = k24_away(x)
    return dict(K24_max_away_pips="" if a is None else a["pips"], K24_max_away_atr="" if a is None else a["atr"], K24_bars_away="" if a is None else a["bars"])


def k24(x, old=False, prev=False):
    """prev=True は D48 の前の見方(戻った足からの5分足だけ)。"""
    sg = x["sg"]; e, kind = scene_line(x)
    if e is None: return UNK, "場面の線が無い"
    if not e["brk_t"] or e["state"] == "抜けていない": return WAIT, "まだ抜けていないので、帯への戻りを見られない"
    if e["state"] == "抜け失敗": return NG, "抜けに失敗して線の内側へ戻った"
    kc = confirm_bar(x)
    if not old and kc is None: return WAIT, "抜けがまだ確かめられていない(K28 が○になる前)ので、帯にかかっても戻りと数えない"
    i, n5, line = _after_break(x, e); w = line_band(x); left, touch = k24_return(x, old)
    band = f"{kind}の値±{100 * w:.1f}pips(今{line(n5 - 1) - w:.3f}〜{line(n5 - 1) + w:.3f})"
    a = None if old else k24_away(x); gone = "" if a is None else f"。終値が線から離れた幅は最大{a['pips']:.1f}pips(ATR の {a['atr']:.2f} 倍)、離れていた本数 {a['bars']}"
    if touch is None: return WAIT, f"抜けた後、{band}にまだ戻っていない{gone}"
    at_ = str(x["d"].end["M5"][touch])[5:16]
    after = f"。離れてから {touch - left} 本後" if old else f"。確かめた足から {touch - kc} 本後"
    cand = [("5分足", k) for k in _m5(x, touch, n5) if rev_candle(k, sg)] if old or prev else [(tfj, k) for _e, _m, tfj, k in rev_bars(x)]
    for tfj, k in cand:
        return OK, f"{band}に{at_}に戻り、{hhmm(k)}の{tfj}で反転の足({cname(k)}){gone}{after}"
    return NG, f"{band}に{at_}に戻ったが、入る向きの反転の足が無い{gone}{after}"


def _zones(x):
    """K40 の上の足の根拠の帯: [(下, 上, 名前)]。"""
    R, sg = x["R"], x["sg"]; w = R["wave"]["H4"]; out = []
    if w["ok"] and w["dir"] == sg: out.append((w["band_lo_px"], w["band_hi_px"], "戻りの帯(K31)"))
    q = _role(x)[0]
    if q is not None: out.append((q["px"] - read.Z, q["px"] + read.Z, "役割が変わった線(K36)の±3pips"))
    e, _ = scene_line(x)
    if e is not None:
        d, tf = x["d"], x["tf"]; v = float(v6h.at(e["ln"], d.n_at(tf, now64(x)))); h = line_band(x)
        out.append((v - h, v + h, "場面の線の帯(±0.25ATR)"))
    return out


def _flag(x, bars, skip):
    """[(分, 足の名前, candle)] に、数えないか(抜けた足・確かめた足そのもの。15分足はそれを含む足)を付ける。"""
    d = x["d"]; out = []
    for mins, tfj, k in bars:
        end = np.datetime64(k["time"], "ns")
        out.append((mins, tfj, k, any(end - np.timedelta64(mins, "m") < d.end["M5"][j] <= end for j in skip)))
    return out


def _now_bars(x, old=False):
    """今の5分足と、最後に閉じた15分足。"""
    d = x["d"]; n5 = d.n_at("M5", now64(x))
    return _flag(x, [(5, "5分足", _m5(x, n5 - 1, n5)[0]), (15, "15分足", _m15_last(x))], set() if old else break_bars(x))


def _k40_bars(x, old=False):
    """D48: 反転の足を探す範囲。帯に戻った足(k24_return の touch)があれば、そこから今までの5分足と、
    その足が閉じた時刻以降に閉じた15分足。無ければ今の2本(AIの仮定)。old=True は前の数え方(今の2本・外さない)。"""
    touch = None if old else k24_return(x)[1]
    if touch is None: return _now_bars(x, old)
    d = x["d"]; n5 = d.n_at("M5", now64(x)); n15 = d.n_at("M15", now64(x))
    a = int(np.searchsorted(d.end["M15"], d.end["M5"][touch], "left"))
    return _flag(x, [(5, "5分足", k) for k in _m5(x, touch, n5)] + [(15, "15分足", k) for k in (_m15(x, a, n15) if a < n15 else [])], break_bars(x))


def rev_bars(x, old=False):
    """D48: K24・K40・K41・絵の☆が共通で見る、反転の足の候補。-> [(閉じた時刻, 分, 足の名前, candle)] 古い順(同じ時刻は5分足が先)。"""
    got = [(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, skip in _k40_bars(x, old) if not skip and rev_candle(k, x["sg"])]
    return sorted(got, key=lambda q: (q[0], q[1]))


def _where(k, Z):
    return [nm for lo, hi, nm in Z if k["l"] <= hi + EPS and k["h"] >= lo - EPS]


def k40_mark(x):
    """D35 の記録。○ を出した足(反転の足の候補のうち帯に重なる足で、端が帯に一番近い足。同じなら新しい方)の、
    入る向きと逆の端(買い=安値、売り=高値)が、その足が重なった帯の近い方の端からどれだけ離れているか(帯の中は0)。
    抜けた足 = K43 の絵の印と同じ足(dec_t、無ければ brk_t)。15分足は、その5分足を含む足なら同じ足と数える(AIの仮定)。
    -> dict(gap(値段), atr(倍), is_break, tf, t, tip, k) か None。tf・t・tip = その足の種類・閉じた時刻・端の値段(D47: 絵の ☆ はこれを使う)。"""
    sg = x["sg"]; Z = _zones(x)
    if not Z: return None
    e, _ = scene_line(x); best = None
    brk = np.datetime64(e.get("dec_t") or e["brk_t"], "ns") if e is not None and e["brk_t"] and e["state"] != "抜けていない" else None
    for end, mins, tfj, k in sorted(rev_bars(x), key=lambda q: (-q[0].astype("int64"), q[1])):      # 新しい順
        tip = k["l"] if sg > 0 else k["h"]
        for lo, hi, _n in Z:
            if k["l"] <= hi + EPS and k["h"] >= lo - EPS:
                g = float(max(lo - tip, tip - hi, 0.0)); g = 0.0 if g <= EPS else g
                if best is None or g < best[0] - EPS:
                    best = (g, int(brk is not None and end - np.timedelta64(mins, "m") < brk <= end), tfj, str(np.datetime64(k["time"], "m")), float(tip), k)
    return None if best is None else dict(gap=best[0], atr=best[0] / scene_atr(x), is_break=best[1], tf=best[2], t=best[3], tip=best[4], k=best[5])


def k40_star(x):
    """D47: 絵の ☆。K40 が○の時だけ、その○を決めた足(表の「足の端は帯から」の足)。×・まだ・分からないは None。"""
    return k40_mark(x) if k40(x)[0] == OK else None


def k40(x, old=False):
    sg = x["sg"]; Z = _zones(x)
    if not Z: return UNK, "根拠の帯・線が1つも無い"
    cand = rev_bars(x, old); ok = any(_where(k, Z) for *_q, k in cand)
    touch = None if old else k24_return(x)[1]; t0 = None if touch is None else x["d"].end["M5"][touch]
    say = lambda tfj, k: f"{tfj}{hhmm(k)} {cname(k)}: 反転の足={yn(rev_candle(k, sg))} 帯の中={'、'.join(_where(k, Z)) or '×'}"
    seen = []; shown = []
    for _mins, tfj, k, skip in _now_bars(x, old):
        early = t0 is not None and np.datetime64(k["time"], "ns") < t0
        shown.append((tfj, str(np.datetime64(k["time"], "m"))))
        seen.append(say(tfj, k) + ("(抜けた足・確かめた足なので数えない)" if skip else "(戻る前に閉じた足なので数えない)" if early else ""))
    m = None if old else k40_mark(x)
    if touch is not None:
        if m is not None and (m["tf"], m["t"]) not in shown: seen.append(say(m["tf"], m["k"]) + "(戻ってからの前の足)")
        elif m is None and cand: seen.append(f"戻ってからの反転の足 {len(cand)} 本(最初 {cand[0][2]}{hhmm(cand[0][3])})は帯の外")
    tail = "" if m is None else f"。足の端は帯から {100 * m['gap']:.1f} pips(ATR の {m['atr']:.1f} 倍)"
    return yn(ok), " / ".join(seen) + tail


def k40_old2(x):
    """D48 の前の K40(今の5分足と最後の15分足だけ)。"""
    Z = _zones(x)
    if not Z: return UNK
    return yn(any(not skip and rev_candle(k, x["sg"]) and _where(k, Z) for _m, _t, k, skip in _now_bars(x)))


def k41_old(x):
    """D48 の前の K41(今の5分足)。"""
    return yn(bool(_last5(x)["names"]))


def _last5(x):
    n5 = x["d"].n_at("M5", now64(x))
    return _m5(x, n5 - 1, n5)[0]


NAME_SIDE = {"下ヒゲピンバー": 1, "陽の包み足": 1, "大陽線": 1, "陽の確認サイズ": 1, "長い下ヒゲ": 1,
             "上ヒゲピンバー": -1, "陰の包み足": -1, "大陰線": -1, "陰の確認サイズ": -1, "長い上ヒゲ": -1}       # はらみ足は向き無し


def same_side(names, sg):
    """D40: 名前の向き。入る向きの名前が1つでもあれば 1、逆の名前だけなら 0、向きの無い名前だけなら ""(AIの仮定)。"""
    got = {NAME_SIDE[n] for n in names if n in NAME_SIDE}
    return 1 if sg in got else 0 if got else ""


def k41_bar(x):
    """D48: K41 が言う足(K41_same_side も同じ足)。K40 が○なら K40 が選んだ反転の足、ほかは今の5分足。-> (足の名前, candle, 注)"""
    if k40(x)[0] != OK: return "5分足", _last5(x), ""
    m = k40_mark(x); return m["tf"], m["k"], "(K40 が選んだ反転の足)"


def k41(x):
    tfj, k, note = k41_bar(x)
    tail = "(入る向きと逆の名前)" if same_side(k["names"], x["sg"]) == 0 else ""
    return yn(bool(k["names"])), f"{tfj}{hhmm(k)}: {cname(k) if k['names'] else 'どれでもない'}{tail}{note}(ピンバーのひげは実体の2倍以上=前の作りのAIの仮定)"


def k42(x):
    k = _last5(x); sg = x["sg"]; ok = CANDLE.confirm(k, sg); against = k["uw"] if sg > 0 else k["lw"]
    return yn(ok), (f"5分足{hhmm(k)}: 実体{k['body']:.2f}ATR({'陽線' if k['colour'] > 0 else '陰線' if k['colour'] < 0 else '同値'}、入る向き{'と同じ' if k['colour'] == sg else 'でない'}) "
                    f"逆向きのひげ{against:.2f}ATR{'(実体より長い)' if against > k['body'] else ''}{' ATR2倍以上の強い足' if k['colour'] == sg and k['body'] >= 2 else ''}")


def atr_at(x, T):
    d, tf = x["d"], x["tf"]
    return read.atr_i(d, tf, d.n_at(tf, T) - 1 - d.off.get(tf, 0))


def k43_back(x):
    """読みが「戻って返した」の時の数字。深さは場面の足のATR(返した足の時刻の値に固定。後の時刻で変わらないように。AIの仮定)。窓=返した足の始値と前の足の終値の差。
    -> dict(depth, depth_m5atr, returns, gap_pips(場面の足ATR 1倍より大きい時だけ、他は None)) か None。"""
    sg = x["sg"]; e, _ = scene_line(x)
    if e is None or e["state"] != "戻って返した": return None
    i, n5, line = _after_break(x, e); d = x["d"]; o, h, l, c = d.arr["M5"]
    far, near = (h, l) if sg > 0 else (l, h)
    back = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns"), "left")); A = atr_at(x, d.end["M5"][back])
    inside = np.array([sg * (near[j] - line(j)) <= read.Z + EPS for j in range(i + 1, back + 1)], bool)
    away = np.r_[False, inside]; returns = int((~away[:-1] & away[1:]).sum())
    peak = i + int(np.argmax(sg * far[i:back + 1]))
    size = float(sg * (far[peak] - (near[peak:back + 1].min() if sg > 0 else near[peak:back + 1].max())))
    gap = float(abs(o[back] - c[back - 1]))
    t = int(np.searchsorted(d.end["M5"], np.datetime64(e["touch_t"], "ns"), "left")) if e.get("touch_t") else back
    pierce = max(0.0, max(float(sg * (line(j) - near[j])) for j in range(t, back + 1)))
    bounce = float(sg * (c[back] - line(back))) - .25 * A
    out_ = [sg * (c[j] - line(j)) > 0 for j in range(i, back + 1)]
    more = dict(bounce_pips=round(100 * bounce, 1), bounce_atr=bounce / A, pierce_pips=round(100 * pierce, 1), pierce_atr=pierce / A,
                cross=sum(a != b for a, b in zip(out_, out_[1:])))
    return dict(more, depth=size / A, depth_now=size / scene_atr(x), depth_m5atr=size / float(d.X["atr"]["M5"][back]), returns=returns,
                gap_pips=round(100 * gap, 1) if gap > A + EPS else None)


def k43_ideal(b):
    """資料の「理想」(条件ではない)。-> (深さ 0.3〜1.0ATR か, 戻り 1〜2回か)"""
    return .3 - EPS <= b["depth"] <= 1.0 + EPS, 1 <= b["returns"] <= 2


K43_MORE = ("K43_bounce_pips", "K43_bounce_atr", "K43_pierce_pips", "K43_pierce_atr", "K43_depth_in_atr", "K43_ideal_depth_in", "K43_cross_count")


def depth_in_ok(b):
    return .3 - EPS <= b["pierce_atr"] <= 1.0 + EPS


def k43_cols(x):
    b = k43_back(x)
    if b is None: return dict.fromkeys(("K43_ideal_depth", "K43_ideal_count", "K43_ideal") + K43_MORE, "")
    d, n = k43_ideal(b)
    return dict(K43_ideal_depth=yn(d), K43_ideal_count=yn(n), K43_ideal=yn(d and n), K43_bounce_pips=b["bounce_pips"], K43_bounce_atr=round(b["bounce_atr"], 2),
                K43_pierce_pips=b["pierce_pips"], K43_pierce_atr=round(b["pierce_atr"], 2), K43_depth_in_atr=round(b["pierce_atr"], 2),
                K43_ideal_depth_in=yn(depth_in_ok(b)), K43_cross_count=b["cross"])


def k43_old2(x):
    """前の答え: 返した足の色と帯を見ない(線の読みの「戻って返した」のまま)。"""
    e, _ = scene_line(x)
    if e is None: return UNK
    st = e.get("read_state", e["state"])
    return OK if st == "戻って返した" else NG if st == "抜け失敗" else WAIT


def k43_old(x):
    """前の答え: 深さ(今の時刻の ATR)と回数の両方を○の条件にしていた。"""
    a, why = k43(x); b = k43_back(x)
    if b is None: return a
    return yn(.3 - EPS <= b["depth_now"] <= 1.0 + EPS and 1 <= b["returns"] <= 2)


def k43(x):
    sg = x["sg"]; e, kind = scene_line(x)
    if e is None: return UNK, "場面の線が無い"
    st = e["state"]; way = "戻り" if st in ("抜けた後に線へ戻った", "戻って返した") else "抜け"
    head = f"入り方={way}。{kind}: {st}"
    if st == "抜け失敗": return NG, head + "(返さず線の内側へ入った)"
    if st != "戻って返した": return WAIT, head
    b = k43_back(x); good_d, good_n = k43_ideal(b)
    gap = "" if b["gap_pips"] is None else f" 窓 {b['gap_pips']:.1f} pips"
    return OK, head + f"(返した足{e['back_t']}{gap}) 深さ{b['depth']:.2f}ATR(返した時の場面の足のATR。理想の深さ0.3〜1.0={yn(good_d)}) 戻り{b['returns']}回(理想の回数1〜2回={yn(good_n)})。返しの幅(帯の端から){b['bounce_pips']:.1f}pips(ATRの{b['bounce_atr']:.2f}倍)。ひげが線の元の側へ入った深さ{b['pierce_pips']:.1f}pips(ATRの{b['pierce_atr']:.2f}倍、0.3〜1.0={yn(depth_in_ok(b))})。終値が線をまたいだ回数{b['cross']}"


FUNCS2 = dict(K24=k24, K29=k29, K30=k30, K31=k31, K33=k33, K34=k34, K36=k36, K40=k40, K41=k41, K42=k42, K43=k43)


def answer(c, s):
    d = read.prep(c); R = read.read(c, np.datetime64(s["T"].replace(" ", "T"), "ns"))
    x = dict(R=R, d=d, tf=s["tf"], sg=s["sg"])
    return x, {k: f(x) for k, f in {**FUNCS, **FUNCS2}.items()}


def check_line(x):
    """K18・K20 の線の出し方が、読みの線と同じか: 足した条件を全部かけた中の一番急な線 = 場面の線。"""
    w = _window(x)
    if w is None: return None
    e, _, _, lines = w
    ok = [q for q in lines if not q["cross"] and not q["dead"]]
    if not ok: return False
    best = max(ok, key=lambda q: (abs(q["slope"]), q["touches"], q["b"]))
    return (best["a"], best["b"]) == (int(e["ln"][0]), int(e["ln"][2]))


def row(s, x, A):
    o = dict(id=s["id"], time_utc=s["T"], tf=s["tf"], side="買い" if s["sg"] > 0 else "売り")
    o.update({k: A[k][0] for k in ITEMS + ITEMS2}); o.update({f"{k}_why": A[k][1] for k in ITEMS + ITEMS2})
    g = axes(x); o.update(axis_count=sum(v == OK for v in g.values()), axis_wait=sum(v == WAIT for v in g.values()),
                          axis_A=g["A"], axis_B=g["B"], axis_C=g["C"], pattern_break=_pattern_break(x)[0])
    w = x["R"]["wave"]["H4"]; old = x["R"].get("wave_old", {}); deep = w.get("depth", 0) if w.get("ok") else 0
    o.update(wave_vs_flow=x["R"].get("wave_vs_flow", ""), wave_depth_over_618=deep if deep > .618 + EPS else "", wave_depth_over_100=deep if deep > 1 + EPS else "",
             wave_old_changed=int(any(w.get(k) != old.get(k) for k in ("dir", "start_px", "end_px"))))
    pct = lambda v: "" if v is None else round(v, 3)
    wd, wh = x["R"]["wave"]["D"], x["R"]["wave"]["H1"]
    o.update(wave_void_B=pct(void_at(x, w, "H4")), wave_void_A=pct(void_at(x, wave_a(x), "H4")), wave_void_H1=pct(void_at(x, wh, "H1")),
             wave_void_D=pct(void_at(x, wd, "D")), wave_start_edge=int(w.get("edge", 0) or 0), wave_D_start_edge=int(wd.get("edge", 0) or 0))
    o.update(K31_A=k31_a(x)[0], K31_A_why=k31_a(x)[1], K30_A=k30_a(x), K29_A=k29_a(x), A_same_as_B=wave_a(x)["same"])
    b = k43_back(x)
    o.update(K43_depth_m5atr="" if b is None else round(b["depth_m5atr"], 3), K43_gap_pips="" if b is None or b["gap_pips"] is None else b["gap_pips"])
    touch = k24_return(x)[1]; o.update(K24_bars_to_return="" if touch is None else touch - confirm_bar(x))
    o.update(K24_old2=k24(x, prev=True)[0], K40_old2=k40_old2(x), K41_old=k41_old(x))
    o.update(K24_old=k24(x, old=True)[0], K40_old=k40(x, old=True)[0], K43_old=k43_old(x), K43_old2=k43_old2(x), **k43_cols(x))
    o.update(k24_away_cols(x))
    m = k40_mark(x) if A["K40"][0] == OK else None
    o.update(K40_tip_gap_atr="" if m is None else round(m["atr"], 3), K40_is_break_bar=0 if m is None else m["is_break"])
    f = k18_flags(x) if A["K18"][0] != UNK else None
    o.update(K18_steepest="" if f is None else int(f[0]), K18_outermost="" if f is None else int(f[1]))
    o.update(K41_same_side=same_side(k41_bar(x)[1]["names"], x["sg"]))
    R = x["R"]
    o.update({f"shape_broken_{t}": int(R["shape_broken"][t] is not None) for t in read.TFS})
    for tf, head, pre in (("H4", "wave_start", ""), ("D", "wave_D_start", "wave_D_")):
        o.update({f"{head}_{k}_{a}": R["wave_wide"][tf][k].get("start_" + a, "") for k in read.WIDE_LOOK for a in ("px", "t")})
        o[f"{head}_cut"] = read.wave_cut(R, tf)
        o[f"{pre}K31_wide"], o[f"{pre}K31_wide_why"] = k31_wide(x, tf)
    for k, v in k23_lines(x).items(): o[k], o[f"{k}_why"], o[f"{k}_flags"] = v
    n = k27_counts(x)
    o.update(K27_cluster_all="" if n is None else n[0], K27_cluster_not_line="" if n is None else n[1], K27_3_not_line="" if n is None else int(n[1] > 0))
    e, _ = scene_line(x)
    kind = "" if e is None else "型の線" if e["pat"] else "斜めの線"          # この列は型の2本かどうか。呼び名(D36)とは別
    o.update(line_kind=kind, line_since_break_5m=since_break(x, e), line_is_read_line=check_line(x))
    o.update({f"touch1_{t}": int(R["pattern"][t]["name"] not in ("なし", read.NO_NAME) and min(R["pattern"][t]["touch_u_shared"], R["pattern"][t]["touch_d_shared"]) == 1) for t in ("M15", "M5")})
    o.update({f"named_{t}": int(R["pattern"][t]["name"] not in ("なし", read.NO_NAME)) for t in ("M15", "M5")})
    return o


def stamp():
    """items.py と read.py の中身の印。違う控えは使わない。"""
    return hashlib.sha256(Path(__file__).read_bytes() + Path(read.__file__).read_bytes() + STOPS.read_bytes()).hexdigest()


def cached(folder, name="items.pkl"):
    p = Path(folder) / name
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S and S.get("_stamp") != stamp(): print(f"{name}: コードが変わったので作り直す", flush=True); S = {}
    S["_stamp"] = stamp(); return S


def run(folder, budget):
    p = Path(folder) / "items.pkl"
    S = cached(folder)
    start = time.time(); m1, c = test_read.load(folder)
    for s in scenes():
        if s["id"] in S: continue
        x, A = answer(c, s); S[s["id"]] = row(s, x, A)
        if time.time() - start > budget: break
    p.write_bytes(pickle.dumps(S)); print(len(S) - 1, "/", len(scenes()), flush=True)


def why_one(T):
    """1種類かそれに近い答えの理由。数は表から数える。"""
    n = len(T); f4 = T.K23_why.str.extract(r"抜け(\d+)回=(○|×)").dropna()
    rev = int(T.K31_why.str.startswith("逆").sum()); deep = T.K31_why.str.extract(r"^(?!逆)4時間足の波 .*?端の後の一番深い戻り(\d+)%")[0].dropna().astype(int)
    a_ok = int((T.axis_A == OK).sum())
    return dict(K07="読みはどの足にも必ず流れ(上・下・様子見)を出すので、記録の項目は○になる。「全部記録したか」だけを見ている",
                K13="どの時刻もどの足にも確定した山2つ・谷2つがある(2021年からの足があるため)。足りない時だけ分からない",
                K22="どの時刻も、入る向きの側に斜めの線がある",
                K23=f"4つ目(抜け3回未満)が×の場面が{n}中{int((f4[1] == NG).sum())}。読みの抜けの回数は拾う範囲全体で終値が線をまたいだ数で、真ん中{f4[0].astype(int).median():g}回",
                K29=f"根拠A(K31)の○が{n}回で{a_ok}なので、3つそろう事が無い",
                K31=f"{n}回のうち{rev}回は4時間足の波が入る向きと逆。残り{len(deep)}回は端の後の戻りが一番深くて{deep.max() if len(deep) else 0}%で、帯(50%)に届いていない",
                K38="首の型か線の型のどちらかは、ほぼいつも名前が付く",
                K24=f"場面の時刻は抜けた足の時刻そのもの({int((T.line_since_break_5m == 0).sum())}回が抜けてから0本)なので、戻りはまだ起きていない",
                K43="場面の時刻は抜けた直後なので、線まで戻って返す事はまだ起きていない")


def report(folder):
    S = pickle.loads((Path(folder) / "items.pkl").read_bytes())
    if S.get("_stamp") != stamp() or len(S) - 1 != len(scenes()): raise SystemExit("控えが今のコードの物でないか、途中。先に run")
    T = pd.DataFrame([S[s["id"]] for s in scenes()])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。試運転の131の時刻(直す前のプログラムが見つけた場面)。勝ち負けは計算していない。割合を成績や結論に使わない。\n"
    base = ["id", "time_utc", "tf", "side"]
    second = ["axis_count", "axis_wait", "axis_A", "axis_B", "axis_C", "pattern_break", "K31_A", "K31_A_why", "K30_A", "K29_A", "A_same_as_B", "wave_vs_flow", "wave_depth_over_618", "wave_depth_over_100", "wave_old_changed", "wave_void_B", "wave_void_A", "wave_void_H1", "wave_void_D", "wave_start_edge", "wave_D_start_edge", "K43_depth_m5atr", "K43_gap_pips", "K24_bars_to_return", "K24_max_away_pips", "K24_max_away_atr", "K24_bars_away", "K40_tip_gap_atr", "K40_is_break_bar", "K41_same_side", "K24_old2", "K40_old2", "K41_old", "K24_old", "K40_old", "K43_old", "K43_ideal_depth", "K43_ideal_count", "K43_ideal", "K43_old2", *K43_MORE] + [f"{h}_{v}" for h in ("wave_start", "wave_D_start") for v in ("500_px", "500_t", "1000_px", "1000_t", "cut")] + ["K31_wide", "K31_wide_why", "wave_D_K31_wide", "wave_D_K31_wide_why"]
    for names, table, summary, extra in ((ITEMS, "items_131.csv", "summary.csv", ["line_kind", "line_since_break_5m", "line_is_read_line", "touch1_M15", "touch1_M5", "named_M15", "named_M5", "K18_steepest", "K18_outermost"] + [f"shape_broken_{t}" for t in read.TFS] + [f"{k}{v}" for k in K23_EXTRA for v in ("", "_why", "_flags")] + ["K27_cluster_all", "K27_cluster_not_line", "K27_3_not_line"]),
                                         (ITEMS2, "items2_131.csv", "summary2.csv", second)):
        cols = base + names + [f"{k}_why" for k in names] + extra
        out = HERE / "tables" / table; out.write_text(head); T[cols].to_csv(out, mode="a", index=False)
        rows = []
        for k in names:
            n = {a: int((T[k] == a).sum()) for a in ANS}
            top = max(n.values()); kind = "1種類だけ" if top == len(T) else "ほぼ1種類" if top >= len(T) - 1 else ""
            rows.append(dict(item=k, **n, one_kind=kind, reason=why_one(T).get(k, "") if kind else ""))
        out = HERE / "tables" / summary; out.write_text(head); pd.DataFrame(rows).to_csv(out, mode="a", index=False)
        print(pd.DataFrame(rows).drop(columns="reason").to_string(index=False))
    print("根拠の数", T.axis_count.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    if sys.argv[1] == "run": run(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 45.0)
    else: report(sys.argv[2])
