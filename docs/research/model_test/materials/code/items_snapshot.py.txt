"""実験。観測専用 / READY通知不可 / 売買未使用。
2段階目の1組目: 14項目の○×を v7 の読み(read.py)から出す。どれも入るのを止めない。勝ち負けは計算しない。
決まりは ../ITEMS_SPEC.md、資料に無い決め方は ../assumptions.csv。
python -B items.py run DIR [秒]  /  python -B items.py report DIR"""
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
    """場面の線 = 場面の足の型の線のうち入る向きの側。型の線が無い時だけ、読みの斜めの線の一番新しい物。"""
    S = x["R"]["slant"][x["tf"]][side_of(x["sg"])]
    pat = [e for e in S if e["pat"]]
    return (pat[0], "型の線") if pat else (S[0], "斜めの線") if S else (None, "")


def confirmed(d, tf, up, n):
    """n本閉じた時点で確定している山(up)/谷の足(read の山谷)。"""
    return sorted(q for q in read.pivots(d, tf)[0 if up else 1] if q + read.WING[tf] <= n - 1)


def owner_lines(d, tf, up, born, N):
    """K18・K20 用。所有者の決まりだけで引ける線を全部: 窓の一番外の山(谷) s と、20本以上離れた山(谷)、間に2回以上触れる。
    山谷は read の物。幅・触れ方の数字は v6h.line_of_side と同じ。-> (s, [dict(a,b,slope,touches,cross,dead)])"""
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
        if len(touches) < 2: continue
        over = lambda z0, z1: bool((yc[z0:z1] > y[a] + sl * (np.arange(z0, z1) - a) + .001).any())
        cross = over(a, b + 1)
        out.append(dict(a=a, b=b, slope=float(sl), touches=len(touches), cross=cross, dead=not cross and over(b + 1, born)))
    return s, out


# ---------------- 14項目。x = dict(R, d, tf, sg) ----------------
def k07(x):
    R = x["R"]; got = [R["view"].get(t) for t in ("W", "D", "H4", "H1")]
    txt = " ".join(f"{TFJ[t]}{ARROW.get(v, '無し')}" for t, v in zip(("W", "D", "H4", "H1"), got))
    return yn(all(v in ARROW for v in got)), f"4つの足の流れ: {txt}"


def k08(x):
    R, sg = x["R"], x["sg"]; v, s = R["view"], R["shape"]
    txt = f"日足 流れ{ARROW[v['D']]}・形{SHAPE[s['D']]} / 4時間 流れ{ARROW[v['H4']]}・形{SHAPE[s['H4']]} / 入る向き{'買い' if sg > 0 else '売り'}"
    if (v["D"] == 0 or s["D"] == 0) and v["H4"] != 0:
        return yn(v["H4"] == sg), txt + " / 日足が様子見かレンジ→4時間足の流れに従う(M162・M164)"
    return yn(all(v[t] != -sg and s[t] != -sg for t in ("D", "H4"))), txt + " / 日足と4時間足の流れも形も逆でなければ○"


def k13(x):
    d, R = x["d"], x["R"]; T = np.datetime64(R["T"], "ns"); short, parts = [], []
    for t in read.TFS:
        n = d.n_at(t, T); H, L = confirmed(d, t, True, n)[-2:], confirmed(d, t, False, n)[-2:]
        if len(H) < 2 or len(L) < 2: short.append(TFJ[t]); continue
        h, l = d.arr[t][1], d.arr[t][2]
        parts.append(f"{TFJ[t]}={SHAPE[R['shape'][t]]}(山{h[H[0]]:.3f}→{h[H[1]]:.3f} 谷{l[L[0]]:.3f}→{l[L[1]]:.3f})")
    return (UNK if short else OK), " ".join(parts) + (f" / 確定した山谷が2つ無い足: {','.join(short)}" if short else "")


def k14(x):
    sg = x["sg"]; q = x["R"]["pull_low" if sg > 0 else "rally_high"]; nm = "直近の押し安値" if sg > 0 else "直近の戻り高値"
    if not q["found"]: return UNK, f"{nm}が5分足で見つからない"
    return yn(not q["broken"]), f"{nm} {q['px']:.3f}({q['t']} UTC)を終値で{'割った/超えた' if q['broken'] else '割っていない/超えていない'}"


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


def k17(x):
    w = _window(x)
    if w is None: return UNK, "場面の線が無い(読みに入る向きの側の線が無い)"
    e, kind, s, _ = w; a, _, b, _, touches = e["ln"]
    c1, c2, c3 = a == s, b - a >= 20, len(touches) >= 2
    end = "" if c1 else (" 一番外は線の終わり側" if b == s else " 一番外の山谷を使っていない")
    return yn(c1 and c2 and c3), (f"{kind} {e['a_t']}〜{e['b_t']}: (1)始まりが{e['N']}本の一番外={yn(c1)}{end} "
                                  f"(2)両端{b - a}本={yn(c2)} (3)間の触れ{len(touches)}回={yn(c3)}")


def k18(x):
    w = _window(x)
    if w is None: return UNK, "場面の線が無い"
    e, kind, s, lines = w; a, _, b, sl, _ = e["ln"]
    if not lines: return UNK, "所有者の決まりで引ける線が同じ窓に1本も無い(読みの線と合わない)"
    top = max(abs(q["slope"]) for q in lines); steep = abs(sl) >= top - EPS; outer = a == s
    return yn(steep or outer), (f"同じ{e['N']}本の窓で引ける線は{len(lines)}本(場面の線を含む)。一番急={yn(steep)}"
                                f"(場面 {abs(sl) * 100:.2f}pips/本、一番急な候補 {top * 100:.2f}) 一番外から始まる={yn(outer)}")


def k20(x):
    w = _window(x)
    if w is None: return UNK, "場面の線が無いので、数える窓が無い"
    e, _, _, lines = w
    cross = sum(q["cross"] for q in lines); dead = sum(q["dead"] for q in lines); left = len(lines) - cross - dead
    return yn(cross + dead == 0), (f"所有者の決まりだけで{len(lines)}本。足した条件で消えた: 両端の間を終値で割った{cross}本・"
                                   f"2つ目の端の後で割れた{dead}本。残り{left}本(この中で一番急な1本を使う=所有者の決まり)。型の条件で消した斜めの線は0本")


def k22(x):
    R, sg, tf = x["R"], x["sg"], x["tf"]; e, kind = scene_line(x); used = []
    if e is not None: used.append(f"斜め({kind} {e['a_t']}〜{e['b_t']})")
    lv = _level(x)
    if lv: used.append(f"水平 {lv['px']:.3f}")
    nk = R["neck"][tf]["bottoms" if sg > 0 else "tops"]
    if nk["name"] != "なし": used.append(f"首 {nk['neck_px']:.3f}({nk['name']})")
    role = sorted((q for q in R["levels"] if q["role"] == sg), key=lambda q: q["dist_pips"])
    if role: used.append(f"役割が変わった線 {role[0]['px']:.3f}")
    return yn(e is not None), "使える線: " + (" / ".join(used) if used else "無し") + ("" if e is not None else " / 斜めの線が無い")


def _level(x):
    """入る値段(今の終値)のすぐ後ろの一番近い水平の線。"""
    R, sg = x["R"], x["sg"]; now = R["close_px"]
    pool = [q for q in R["levels"] if sg * (now - q["px"]) > 0]
    return min(pool, key=lambda q: (sg * (now - q["px"]), q["tf"], q["bar_t"])) if pool else None


def k23(x):
    q = _level(x)
    if q is None: return UNK, "今の終値の後ろ側に水平の線が無い"
    f = (q["f1_upper"], q["f2_touch3"], q["f3_round"], q["f4_breaks_lt3"])
    dist = 100 * x["sg"] * (x["R"]["close_px"] - q["px"])
    return yn(all(f)), (f"{q['px']:.3f}({TFJ[q['tf']]}足の山谷、{dist:.1f}pips後ろ) 上の足で引ける={yn(f[0])} "
                        f"止め{q['stops']}回={yn(f[1])} キリ番まで{q['round_pips']}pips={yn(f[2])} 抜け{q['breaks']}回={yn(f[3])}")


def k25(x):
    R, tf = x["R"], x["tf"]; name = R["pattern"][tf]["name"]
    if name not in CONVERGE: return NA, f"{TFJ[tf]}足に狭くなる型が無い(読みの型={name})"
    got = {e_side: e for e_side in ("upper", "lower") for e in R["slant"][tf][e_side] if e["pat"]}
    if len(got) < 2: return UNK, f"{name}の線の状態が2本そろわない"
    st = {k: e["state"] for k, e in got.items()}
    broke = [k for k, s in st.items() if s not in ("抜けていない", "抜け失敗")]
    return yn(bool(broke)), f"{name}: 上の線={st['upper']} 下の線={st['lower']} → {'抜けた後' if broke else '型の中'}"


def k27(x):
    d, R, tf, sg = x["d"], x["R"], x["tf"], x["sg"]; e, _ = scene_line(x)
    two, _why = k08(x)
    if e is None: return UNK, f"場面の線が無い。(2)上の足と同じ向き={two}"
    if not e["brk_t"] or e["state"] == "抜けていない": return WAIT, f"まだ抜けていない。(2)上の足と同じ向き={two}"
    brk = np.datetime64(e["brk_t"], "ns"); ref = d.n_at(tf, brk - np.timedelta64(5, "m"))   # 抜けた足より前に閉じた本数=抜けた足を含む足の番号
    # (1) 抜ける前のため
    P = confirmed(d, tf, sg < 0, ref)[-2:]; px = d.arr[tf][2 if sg > 0 else 1]
    if len(P) < 2: one, t1 = UNK, "確定した山谷が2つ無い"
    else:
        one = yn(read.step(px[P[0]], px[P[1]]) == sg)
        t1 = f"{'谷' if sg > 0 else '山'}{px[P[0]]:.3f}→{px[P[1]]:.3f}"
    # (3) 線の向こうに損切りがたまる所: 前の作り(missing_items k27 の印3)= 直近100本の確定した山(売りは谷)が、線の値から0.5ATR以内
    lv = float(v6h.at(e["ln"], ref - 1)); A = float(d.X["atr"][tf][ref - 1 - d.off.get(tf, 0)])
    near = [q for q in confirmed(d, tf, sg > 0, ref) if q >= ref - 100 and abs(d.arr[tf][1 if sg > 0 else 2][q] - lv) <= .5 * A + EPS]
    vals = [f"{d.arr[tf][1 if sg > 0 else 2][q]:.3f}" for q in near[-3:]]
    three = yn(bool(near)); t3 = f"線の値{lv:.3f}の±{.5 * A * 100:.1f}pipsに{'山' if sg > 0 else '谷'}{len(near)}個{' ' + ','.join(vals) if vals else ''}"
    all3 = (one, two, three)
    ans = NG if NG in all3 else UNK if UNK in all3 else OK
    return ans, f"抜けた足{e['brk_t']} (1)ため={one}({t1}) (2)上の足と同じ向き={two} (3)損切りがたまる所={three}({t3})"


def k28(x):
    d, tf, sg = x["d"], x["tf"], x["sg"]; e, kind = scene_line(x)
    if e is None: return UNK, "場面の線が無い"
    st = e["state"]
    ans = OK if st in CLEAR else WAIT if st == "次の足待ち" else NG
    if not e["brk_t"] or st == "抜けていない": return ans, f"{kind}: {st}"
    i = int(np.searchsorted(d.end["M5"], np.datetime64(e["brk_t"], "ns"), "left")); n5 = d.n_at("M5", np.datetime64(x["R"]["T"], "ns"))
    c = d.arr["M5"][3]; line = float(v6h.at(e["ln"], d.n_at(tf, d.end["M5"][i - 1]))); w = sg * (c[i] - line); A = float(d.X["atr"]["M5"][i])
    nxt = f"次の足は{'同じ向き' if sg * (c[i + 1] - c[i]) > EPS else '戻った'}({100 * sg * (c[i + 1] - c[i]):+.1f}pips)" if i + 1 < n5 else "次の足はまだ"
    return ans, f"{kind}: {st}({e['brk_no']}回目)。抜けた足{e['brk_t']}の抜け幅{100 * w:.1f}pips=5分ATRの{w / A:.2f}倍(基準0.3)。{nxt}"


def k38(x):
    R, tf = x["R"], x["tf"]; line = R["pattern"][tf]["name"]
    line_ok = line not in ("なし", read.NO_NAME)
    necks = [f"{n['name']}({n['kind']})" for n in (R["neck"][tf]["tops"], R["neck"][tf]["bottoms"]) if n["name"] != "なし"]
    return yn(line_ok or bool(necks)), f"線の型={line} / 首の型={','.join(necks) if necks else 'なし'}"


FUNCS = dict(K07=k07, K08=k08, K13=k13, K14=k14, K15=k15, K17=k17, K18=k18, K20=k20, K22=k22, K23=k23, K25=k25, K27=k27, K28=k28, K38=k38)


def answer(c, s):
    d = read.prep(c); R = read.read(c, np.datetime64(s["T"].replace(" ", "T"), "ns"))
    x = dict(R=R, d=d, tf=s["tf"], sg=s["sg"])
    return x, {k: f(x) for k, f in FUNCS.items()}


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
    o.update({k: A[k][0] for k in ITEMS}); o.update({f"{k}_why": A[k][1] for k in ITEMS})
    e, kind = scene_line(x); R = x["R"]
    o.update(line_kind=kind, line_is_read_line=check_line(x))
    o.update({f"touch1_{t}": int(R["pattern"][t]["name"] not in ("なし", read.NO_NAME) and min(R["pattern"][t]["touch_u_shared"], R["pattern"][t]["touch_d_shared"]) == 1) for t in ("M15", "M5")})
    o.update({f"named_{t}": int(R["pattern"][t]["name"] not in ("なし", read.NO_NAME)) for t in ("M15", "M5")})
    return o


def run(folder, budget):
    p = Path(folder) / "items.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    start = time.time(); m1, c = test_read.load(folder)
    for s in scenes():
        if s["id"] in S: continue
        x, A = answer(c, s); S[s["id"]] = row(s, x, A)
        if time.time() - start > budget: break
    p.write_bytes(pickle.dumps(S)); print(len(S), "/", len(scenes()), flush=True)


def report(folder):
    S = pickle.loads((Path(folder) / "items.pkl").read_bytes())
    T = pd.DataFrame([S[s["id"]] for s in scenes()])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。試運転の131の時刻(直す前のプログラムが見つけた場面)。勝ち負けは計算していない。割合を成績や結論に使わない。\n"
    out = HERE / "tables/items_131.csv"; out.write_text(head); T.to_csv(out, mode="a", index=False)
    rows = []
    for k in ITEMS:
        n = {a: int((T[k] == a).sum()) for a in ANS}
        top = max(n.values()); kind = "1種類だけ" if top == len(T) else "ほぼ1種類" if top >= len(T) - 1 else ""
        rows.append(dict(item=k, **n, one_kind=kind, reason=ONE.get(k, "") if kind else ""))
    out = HERE / "tables/summary.csv"; out.write_text(head); pd.DataFrame(rows).to_csv(out, mode="a", index=False)
    print(pd.DataFrame(rows).drop(columns="reason").to_string(index=False))


ONE = dict(K07="読みはどの足にも必ず流れ(上・下・様子見)を出すので、記録の項目は必ず○になる。「全部記録したか」だけを見ている",
           K13="131の時刻はどの足にも確定した山2つ・谷2つがある(2021年からの足があるため)。足りない時だけ分からない",
           K22="131の時刻は全部、場面の足の入る向きの側に型の線がある(名前の付かない組を含む)ので、必ず斜めの線がある",
           K23="4つ目(抜け3回未満)が×の場面が131中106。読みの抜けの回数は拾う範囲全体で終値が線をまたいだ数で、真ん中10.5回。全部○の線は出ない",
           K38="首の型か線の型のどちらかは、ほぼいつも名前が付く")


if __name__ == "__main__":
    if sys.argv[1] == "run": run(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 45.0)
    else: report(sys.argv[2])
