"""実験。観測専用 / READY通知不可 / 売買未使用。
3 段階目の A: 新しい読み(v7_reading/code/read.py)で、5 分足が閉じるたびに場面を探す(../PLAN.md)。
止める条件は無い。入る値段・損切り・利確は付けない。勝ち負け・その後の損益は出さない。
時刻 T の行は T までの足だけで決まる。名前が after_ で始まる列だけは後の足で埋まる(線に対する動きの記録)。
python -B scenes.py run DIR 番号(0..4) [秒]   1 日分を読む(途中で止まっても続きから)
python -B scenes.py table DIR [秒]            after_ の列を付けて表を書く
python -B scenes.py cut DIR [秒]              1 日分を、後の足を消したデータで作り直して after_ 以外が同じか
(DIR には v7 の読み込みの控え c.pkl を置く。無ければ作る)"""
import hashlib
import importlib.util
import inspect
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7after", HERE.parent / "v7_items/code/after_break.py")
AB = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(AB)
I, read, np, pd, v6h = AB.I, AB.read, AB.np, AB.pd, AB.v6h

DAYS = ("2022-09-19", "2022-10-25", "2022-11-30", "2023-01-05", "2023-02-10")      # 日本時間(指示)
CUT_DAY, CUT_JST = 1, "2022-10-25 15:00"                                            # 後の足の試験で切る所
TYPES = {1: "斜めの線の抜け", 2: "二つの底・山の首の抜け", 3: "三尊・逆三尊の首の抜け", 4: "水平の線の抜け", 5: "水平の線で止まって返した"}
SIDE = {1: "買い", -1: "売り"}
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。3段階目 A: 新しい読みで探した場面(日本時間の5日)。止める条件は無い。"
        "入る値段・損切り・利確は無い。勝ち負けは計算していない。after_ の列は後の足で埋まる。\n")
TF_ATR_FLAT = "M5"                                  # 水平の線の抜けを追う時の「場面の足」(AI の仮定。M15 の数は report で並べる)
EPS = 1e-9


def key_t(t):
    return str(np.datetime64(t, "m"))


def jst(t):
    return str(np.datetime64(t, "m") + np.timedelta64(9, "h")).replace("T", " ")


def day_bars(d, day):
    """日本時間 day の 0:00 より後、24:00 までに閉じた5分足の番号。"""
    a = np.datetime64(day, "ns") - read.JST; z = a + np.timedelta64(1, "D")
    e = d.end["M5"]
    return range(int(np.searchsorted(e, a, "right")), int(np.searchsorted(e, z, "right")))


def pivot_i(d, tf, bar_t):
    return int(np.searchsorted(d.end[tf], np.datetime64(bar_t, "ns"), "left"))


def line_m(d, tf, n5):
    """read.state_of が今の5分足で使う線の位置(1本前の5分足が閉じた時の足の本数)。"""
    return d.n_at(tf, d.end["M5"][n5 - 2])


# ---------------- 1〜3: 斜めの線・首の線 ----------------
def slant_neck(d, T, n5):
    out, cand = [], []
    Ts = key_t(T); close = float(d.arr["M5"][3][n5 - 1])
    for tf in ("M15", "M5"):
        S = read.slants(d, T, tf); q = read.pattern(d, T, tf); read.add_pattern_lines(d, T, tf, S, q)
        _, h, l, _ = d.arr[tf]
        for side, sg in (("upper", 1), ("lower", -1)):
            for e in S[side]:
                ln = e["ln"]; a, b = int(ln[0]), int(ln[2])
                if e["pat"]: name = "型の線:" + ("型なしの線" if q["name"] == read.NO_NAME else q["name"])
                else: name = "斜めの線(" + ("上の線" if sg > 0 else "下の線") + ")"
                base = dict(sg=sg, tf=tf, name=name, key=("斜め", tf, side, e["a_t"], e["b_t"]), a_t=e["a_t"], a_px=e["a_px"], b_t=e["b_t"], b_px=e["b_px"],
                            ln=(a, float(ln[1]), b, float(ln[3]), [int(k) for k in ln[4]]), born=b + read.WING[tf] + 1, pat=e["pat"])
                if e["brk_t"] == Ts and e["state"] != "抜けていない":
                    out.append(dict(base, type=1, close=close, line_px=float(v6h.at(ln, line_m(d, tf, n5))), no=e["brk_no"]))
                elif e["state"] in ("抜けていない", "抜け失敗"):
                    cand += slant_returns(d, T, n5, tf, -sg, base, e)
        neck = read.necks(d, T, tf)
        for k, sg in (("tops", -1), ("bottoms", 1)):
            x = neck[k]
            if x["name"] == "なし" or x.get("broke") or x.get("brk_t") != Ts or x["state"] == "抜けていない": continue
            a, b = pivot_i(d, tf, x["a_t"]), pivot_i(d, tf, x["b_t"])
            out.append(dict(sg=sg, tf=tf, type=2 if x["name"].startswith("二つ") else 3, name=x["name"] + "の首", key=("首", tf, k, x["a_t"], x["b_t"]),
                            a_t=x["a_t"], a_px=x["a_px"], b_t=x["b_t"], b_px=x["b_px"], ln=(a, float(x["neck_px"]), b, 0.0, []), born=b + read.WING[tf] + 1,
                            pat=0, close=close, line_px=float(x["neck_px"]), no=x["brk_no"]))
    return out, cand


def slant_returns(d, T, n5, tf, sg, base, e):
    """斜めの線で止まって返した: 読みに決まりが無いので候補だけ(本表には入れない)。sg=返す向き。
    A = 水平の線の「止まった」(v5.touch_events: 帯±3pips・6本以内に足ATR×1.0離れる)を、線の値を引いた値段に当てる。
    B = 5分足で、線の手前1pipまで来た後、初めて前の足の端を終値で返す向きに越えた足。"""
    got = []; ln = e["ln"]; born = int(e["born"])
    n = d.n_at(tf, T)
    if d.end[tf][n - 1] == T:
        off = d.off.get(tf, 0); o, h, l, c = (x[off:n] for x in d.arr[tf]); m = len(c); atr = d.X["atr"][tf][:m]
        line = v6h.at(ln, np.arange(off, n)); a = max(0, m - 240)
        y = [x - line for x in (o, h, l, c)]
        for k, s in read.v5.touch_events(*y, atr, 0.0, a, m)[0]:
            if s != sg or k + off < born: continue
            end = next((j for j in range(k, min(m, k + read.v5.TOUCH_N)) if s * y[3][j] >= read.v5.TOUCH_OUT * atr[j] - EPS and s * y[3][j] > read.Z), None)
            if end == m - 1: got.append(dict(base, sg=sg, rule="A", line_px=float(line[-1])))
    o, h, l, c = d.arr["M5"]; z0 = d.n_at("M5", d.end[tf][born - 1]) if born <= n else n5
    idx = np.arange(max(z0, n5 - 60, 2), n5)
    if len(idx) and idx[-1] == n5 - 1:
        line = v6h.at(ln, np.array([line_m(d, tf, i + 1) for i in idx])); near = (l if sg > 0 else h)[idx]; far = h if sg > 0 else l
        touch = (sg * (near - line) <= read.TOUCH + EPS) & (sg * (c[idx] - line) > 0)
        back = sg * (c[idx] - far[idx - 1]) > EPS
        t = np.flatnonzero(touch[:-1])
        if len(t) and back[-1] and sg * (c[n5 - 1] - line[-1]) > 0 and not back[t[-1] + 1:-1].any():
            got.append(dict(base, sg=sg, rule="B", line_px=float(line[-1])))
    return got


# ---------------- 4・5: 水平の線 ----------------
def level_events(d, T, n5):
    out, cand = [], []
    c5 = d.arr["M5"][3]; close = float(c5[n5 - 1])
    for r in read.levels(d, T):
        tf, L = r["tf"], r["px"]; i = pivot_i(d, tf, r["bar_t"]); known = d.n_at("M5", d.end[tf][i + read.WING[tf]]) - 1
        if known >= n5 - 1: continue
        start = -r["from_kind"]                                   # 線が分かった時の側(山の線は下、谷の線は上)
        cc = c5[known:n5]
        base = dict(tf=tf, key=("水平", tf, r["from_kind"], r["bar_t"]), a_t=r["bar_t"], a_px=L, b_t=r["bar_t"], b_px=L, line_px=L, close=close,
                    name=f"水平の線({ {'H4': '4時間足', 'H1': '1時間足', 'M15': '15分足'}[tf]}の{'山' if r['from_kind'] > 0 else '谷'})", pat=0,
                    stops=r["stops"], breaks=r["breaks"], expired=r["expired"], role=r["role"], f1_upper=r["f1_upper"])
        # 抜け: 読みの「抜けの回数」と同じで、5分足の終値が線±3pips の反対側へ移った足
        for band, kind in ((read.Z, "main"), (0.0, "A")):
            s = np.where(cc > L + band + EPS, 1, np.where(cc < L - band - EPS, -1, 0))
            if s[-1] == 0: continue
            seq = np.r_[start, s[s != 0]]
            if seq[-2] == seq[-1]: continue
            no = int(((np.diff(seq) != 0) & (seq[1:] == seq[-1])).sum())
            e = dict(base, sg=int(seq[-1]), type=4, no=no, ln=(0, L, 0, 0.0, []), born=n5 - 1)
            (out if kind == "main" else cand).append(e if kind == "main" else dict(e, rule="抜け=線そのもの"))
        # 止まって返した: 読みの「止まった」(touch_events)が、今閉じた足で終わった物
        n = d.n_at(tf, T)
        if d.end[tf][n - 1] != T: continue
        off = d.off.get(tf, 0); o, h, l, c = (x[off:n] for x in d.arr[tf]); m = len(c); atr = d.X["atr"][tf][:m]
        got = read.v5.touch_events(o, h, l, c, atr, L, max(0, m - read.LEVEL_LOOK[tf]), m)[0]
        ends = []
        for k, s in got:
            end = next(j for j in range(k, m) if s * (c[j] - L) >= read.v5.TOUCH_OUT * atr[j] - EPS and s * (c[j] - L) > read.Z)
            if k > i - off + read.WING[tf]: ends.append((end, s))
        if ends and ends[-1][0] == m - 1:
            s = ends[-1][1]
            out.append(dict(base, sg=s, type=5, no=sum(q == s for _, q in ends), ln=(0, L, 0, 0.0, []), born=n5 - 1))
    return out, cand


def h4_read(d, T):
    """4時間足の流れ3通り(read.read_data と同じ作り)。"""
    at = d.n_at("H4", T) - 1
    held = int(read.h4_held(d)[0][at]); m166 = int(read.flow_series(d, "H4")[0][at])
    view = int(read.view_series(d, "H4", read.h4_held(d))[0][at])
    if read.conflict_h4(d, T, dict(flow_h4_held=held, shape=dict(H4=read.shape(d, T, "H4")))): view = 0
    return dict(view_h4=view, flow_h4_held=held, flow_h4_m166=m166)


def crisis(c, T, sg):
    r = read.v6c.crisis_warm(c, T)
    return dict(K06_fall_pips=round(100 * r["fall"], 1), K06_fall_atr=round(float(r["fall_atr"]), 2), K06_rise_pips=round(100 * r["rise"], 1),
                K06_rise_atr=round(float(r["rise_atr"]), 2), K06_state=r["crisis"], K06_buy_only="×" if sg > 0 and r["crisis"] == "急落" else "○")


def bar(c, d, i):
    """5分足 i が閉じた時の場面。-> (本表の物, 候補の物)"""
    T = d.end["M5"][i]; n5 = i + 1
    a, ca = slant_neck(d, T, n5); b, cb = level_events(d, T, n5)
    got, cand, h4 = a + b, ca + cb, None
    for e in got + cand:
        h4 = h4 or h4_read(d, T)
        e.update(T=str(T)[:16], i5=i, **h4, **crisis(c, T, e["sg"]))
    # 5(止まって返した)は4時間足の流れと同じ向きだけ(PLAN)。流れ=読みの流れ view_h4(AI の仮定)。ほかの向きは候補に残す
    main = [e for e in got if e["type"] != 5 or e["sg"] == e["view_h4"]]
    cand += [dict(e, rule="水平の返し(流れと同じ向きでない)") for e in got if e["type"] == 5 and e["sg"] != e["view_h4"]]
    return main, cand


def stamp(*more):
    """場面を探す部分と read.py の中身の印。違う控えは使わない(表を書く部分を直しても読み直さない)。"""
    src = "".join(inspect.getsource(f) for f in (day_bars, pivot_i, line_m, slant_neck, slant_returns, level_events, h4_read, crisis, bar) + more)
    return hashlib.sha256(src.encode() + Path(read.__file__).read_bytes()).hexdigest()


def keep(path, *more):
    S = pickle.loads(path.read_bytes()) if path.exists() else {}
    return S if S.get("_stamp") == stamp(*more) else dict(_stamp=stamp(*more))


def load(folder):
    return I.test_read.load(folder)


def run(folder, k, budget, c=None, name=None, upto=None):
    p = Path(folder) / (name or f"day{k}.pkl"); S = keep(p); start = time.time()
    if c is None: _, c = load(folder)
    d = read.prep(c); todo = [i for i in day_bars(d, DAYS[k]) if upto is None or d.end["M5"][i] <= upto]
    t0 = time.time(); did = 0
    for i in todo:
        if i in S: continue
        if time.time() - start > budget: break
        S[i] = bar(c, d, i); did += 1
    S["_secs"] = S.get("_secs", 0.0) + time.time() - t0
    p.write_bytes(pickle.dumps(S)); done = sum(isinstance(x, int) for x in S)
    print(f"day{k} {DAYS[k]} {done} / {len(todo)} ({S['_secs']:.0f}秒)", flush=True)
    return S, len(todo) == done


# ---------------- 抜けた後を追う(after_break.py の固定の形) ----------------
class Track(AB.Frozen):
    def __init__(self, c, e, tf):
        AB.HOLD.clear()
        self.c, self.d = c, read.prep(c); d = self.d; self.s = dict(sg=e["sg"], tf=tf); self.i0 = e["i5"]
        ln = e["ln"]
        if e["type"] == 4: born = e["i5"]; tf = self.s["tf"]; self.line_tf = "M5"
        else: born = e["born"]; self.line_tf = tf
        st = read.state_of(d, d.end["M5"][self.i0], self.line_tf, ln, e["sg"], born)
        assert st["brk_t"] == e["T"], (e["T"], e["name"], st)
        self.born = born; self.kind = e["name"]; self.e0 = dict(st, ln=ln, pat=e["pat"])


def follow(c, e, flat_tf=TF_ATR_FLAT):
    """抜けの後、48本まで。決着 = 戻って返した(K43 ○) / 抜け失敗 / 時間切れ(データが尽きた時もここ)。"""
    tf = flat_tf if e["type"] == 4 else e["tf"]
    F = Track(c, e, tf); d, sg = F.d, e["sg"]; brk = e["T"]; confirm = ""; out = None; n = 0
    for n in range(1, AB.MAX_BARS + 1):
        if F.i0 + n >= len(d.end["M5"]): n -= 1; break
        x, q = at_line(F, n)
        cur = q["brk_t"] if q["state"] != "抜けていない" else ""
        if cur and cur != brk: out = "抜け失敗"; break                     # 失敗して次の抜けになった
        if not confirm and I.k28(x)[0] == I.OK: confirm = key_t(d.end["M5"][F.i0 + n])
        if I.k43(x)[0] == I.OK: out = "戻って返した"; break
        if q["state"] == "抜け失敗": out = "抜け失敗"; break
    q = AB.HOLD.get("e", F.e0); AB.HOLD.clear()
    same = q.get("brk_t") == brk                                          # 次の抜けに入れ替わった時の戻りは、この抜けの物でない
    return dict(after_confirm_t=confirm, after_touch_t=q.get("touch_t", "") if same else "", after_back_t=q.get("back_t", "") if same else "",
                after_outcome=out or "時間切れ", after_bars=n)


def at_line(F, n):
    """AB.Frozen.at と同じ。水平の線は線を持つ足(M5)と場面の足が違うので、状態は線を持つ足で読む。"""
    d, s = F.d, F.s; T = d.end["M5"][F.i0 + n]
    q = {**F.e0, **read.state_of(d, T, F.line_tf, F.e0["ln"], s["sg"], F.born)}
    x = dict(R=dict(T=str(T)[:19]), d=d, tf=s["tf"], sg=s["sg"])
    q = I.fix_back(x, q); AB.HOLD.update(e=q, kind=F.kind)
    return x, q


# ---------------- 表 ----------------
AFTER = ("after_confirm_t", "after_touch_t", "after_back_t", "after_outcome", "after_bars")


def rows(S_days, after=None):
    """日ごとの控え -> (場面の表, 物の表)。同じ時刻・同じ向きは場面の表の1行。"""
    E = [e for S in S_days for i in sorted(k for k in S if isinstance(k, int)) for e in S[i][0]]
    E.sort(key=lambda e: (e["T"], -e["sg"], e["type"], e["tf"], str(e["key"])))
    ids = {}
    for e in E: ids.setdefault(e["key"], f"L{len(ids) + 1:03d}")
    items, scenes = [], []
    for e in E:
        a = {} if after is None else after.get((e["T"], e["sg"], e["key"]), dict.fromkeys(AFTER, ""))
        items.append(dict(time_utc=e["T"], time_jst=jst(e["T"]), side=SIDE[e["sg"]], type=e["type"], kind=TYPES[e["type"]], tf=e["tf"], name=e["name"], line_id=ids[e["key"]],
                          a_t=e["a_t"], a_px=round(e["a_px"], 3), b_t=e["b_t"], b_px=round(e["b_px"], 3), close=round(e["close"], 3), line_px=round(e["line_px"], 3), nth=e["no"],
                          stops=e.get("stops", ""), breaks=e.get("breaks", ""), expired=e.get("expired", ""), role=e.get("role", ""),
                          view_h4=e["view_h4"], flow_h4_held=e["flow_h4_held"], flow_h4_m166=e["flow_h4_m166"],
                          **{k: e[k] for k in e if k.startswith("K06")}, **a))
    for (t, side), g in pd.DataFrame(items).groupby(["time_utc", "side"], sort=False) if items else []:
        j = lambda col: " / ".join(str(v) for v in g[col])
        u = lambda col: "+".join(dict.fromkeys(str(v) for v in g[col]))
        first = g.iloc[0]
        o = dict(id=f"S{len(scenes) + 1:03d}", time_utc=t, time_jst=first.time_jst, side=side, types=u("type"), kinds=u("kind"), tf=u("tf"), n_lines=len(g), names=j("name"), line_ids=j("line_id"),
                 line_ends=" / ".join(f"{r.line_id} {r.a_t} {r.a_px:.3f} → {r.b_t} {r.b_px:.3f}" for r in g.itertuples()), close=first.close, line_px=j("line_px"), nth=j("nth"),
                 view_h4=first.view_h4, **{k: first[k] for k in g.columns if k.startswith("K06")})
        o.update({k: j(k) for k in AFTER if k in g.columns})
        scenes.append(o)
    for r in items: r["id"] = next(s["id"] for s in scenes if (s["time_utc"], s["side"]) == (r["time_utc"], r["side"]))
    return pd.DataFrame(scenes), pd.DataFrame(items)


def write(name, T):
    p = HERE / "tables" / name; p.parent.mkdir(exist_ok=True); p.write_text(HEAD); T.to_csv(p, mode="a", index=False)


def table(folder, budget):
    S = [keep(Path(folder) / f"day{k}.pkl") for k in range(len(DAYS))]
    for k, s in enumerate(S): assert sum(isinstance(x, int) for x in s), f"day{k} が未実行"
    _, c = load(folder); p = Path(folder) / "after.pkl"; A = keep(p, Track, follow, at_line); start = time.time()
    E = [e for s in S for i in sorted(k for k in s if isinstance(k, int)) for e in s[i][0] if e["type"] != 5]
    for e in E:
        key = (e["T"], e["sg"], e["key"])
        if key in A: continue
        if time.time() - start > budget: break
        A[key] = follow(c, e)
        if e["type"] == 4: A[("M15",) + key] = follow(c, e, "M15")
    p.write_bytes(pickle.dumps(A))
    done = sum((e["T"], e["sg"], e["key"]) in A for e in E)
    print("after", done, "/", len(E), flush=True)
    if done < len(E): return
    sc, it = rows(S, A)
    write("scenes_5days.csv", sc); write("scene_lines_5days.csv", it[["id"] + [x for x in it.columns if x != "id"]])
    d = read.prep(c)
    cand = [dict(time_utc=e["T"], time_jst=jst(e["T"]), side=SIDE[e["sg"]], rule=e["rule"] if e["rule"] not in ("A", "B") else f"斜めの返し {e['rule']}", tf=e["tf"], name=e["name"],
                 a_t=e["a_t"], b_t=e["b_t"], line_px=round(e["line_px"], 3), view_h4=e["view_h4"], flow_h4_held=e["flow_h4_held"], flow_h4_m166=e["flow_h4_m166"])
            for s in S for i in sorted(k for k in s if isinstance(k, int)) for e in s[i][1]]
    write("candidates_5days.csv", pd.DataFrame(cand))
    report(d, sc, it, pd.DataFrame(cand), S, E, A)


def jst_day(t):
    return str(np.datetime64(str(t).replace(" ", "T"), "m") - np.timedelta64(1, "m"))[:10]       # 24:00 はその日


def report(d, sc, it, cand, S, E, A):
    day = it.time_jst.map(jst_day); sday = sc.time_jst.map(jst_day)
    print("場面の行", len(sc), "線ごと", len(it), "/ 日ごとの行", sday.value_counts().sort_index().to_dict())
    print("5分足の本数", {DAYS[k]: len(day_bars(d, DAYS[k])) for k in range(len(DAYS))})
    print("種類×日(線ごと)"); print(pd.crosstab(it.type, day, margins=True).to_string())
    print("種類×足(線ごと)"); print(pd.crosstab(it.type, it.tf, margins=True).to_string())
    print("行の足の組", sc.tf.value_counts().to_dict()); print("向き", sc.side.value_counts().to_dict())
    print("種類1の名前", it[it.type == 1].name.value_counts().to_dict())
    n5 = {}
    for t in ("view_h4", "flow_h4_held", "flow_h4_m166"):                                        # 5 の向きの決め方ごとの数
        q = [e for s in S for i in (k for k in s if isinstance(k, int)) for e in s[i][0] + s[i][1] if e.get("type") == 5]
        n5[t] = sum(e["sg"] == e[t] for e in q)
    print("水平の返し 全部", len(q), "流れの決め方ごと", n5)
    print("候補(本表に無い)", cand.groupby(["rule"]).size().to_dict() if len(cand) else {})
    if len(cand):
        q = cand[cand.rule.str.startswith("斜め")]
        print("斜めの返し 流れ(view)と同じ向き", q[q.side.map({"買い": 1, "売り": -1}) == q.view_h4].groupby("rule").size().to_dict())
    print("決着(線ごと)", it[it.type != 5].groupby(["type", "after_outcome"]).size().to_dict())
    h = [e for e in E if e["type"] == 4]
    print("水平の抜けの決着 M5/M15", {k: [sum(A[(e['T'], e['sg'], e['key'])]['after_outcome'] == k for e in h), sum(A[('M15', e['T'], e['sg'], e['key'])]['after_outcome'] == k for e in h)] for k in ("戻って返した", "抜け失敗", "時間切れ")})
    print("期限切れの線の抜け・返し", int(pd.to_numeric(it.expired, errors="coerce").fillna(0).sum()), "/", int(it.type.isin((4, 5)).sum()))
    print("K06", sc.K06_state.value_counts().to_dict())
    print("秒", {DAYS[k]: round(S[k]["_secs"]) for k in range(len(DAYS))})


def cut(folder, budget):
    """CUT_DAY を、CUT_JST より後の1分足を消したデータで作り直し、その時刻までの after_ 以外が同じか。"""
    m1, c = load(folder); t = pd.Timestamp(CUT_JST) - pd.Timedelta(hours=9); upto = np.datetime64(t, "ns")
    c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t)
    got, done = run(folder, CUT_DAY, budget, c=c2, name="cut.pkl", upto=upto)
    if not done: return
    full = keep(Path(folder) / f"day{CUT_DAY}.pkl")
    d = read.prep(c); want = [i for i in day_bars(d, DAYS[CUT_DAY]) if d.end["M5"][i] <= upto]
    bad = [(str(d.end["M5"][i])[:16], p) for i in want for p in (0, 1) if repr(sorted(map(flat, full[i][p]))) != repr(sorted(map(flat, got[i][p])))]
    n = sum(len(full[i][0]) for i in want); m = sum(len(full[i][1]) for i in want)
    print(f"後の足の試験: {DAYS[CUT_DAY]} の {CUT_JST}(日本時間)より後を消した。足 {len(want)} 本・場面の線 {n}・候補 {m} を比べて違う足 {len(bad)}", bad[:4], flush=True)


def flat(e):
    """比べる形(after_ は控えに無い。線の番号の元の添字はデータの作り方で変わらない)。"""
    f = lambda v: round(float(v), 6) if isinstance(v, (float, np.floating)) else int(v) if isinstance(v, np.integer) else [f(x) for x in v] if isinstance(v, (list, tuple)) else v
    return repr(sorted((k, f(v)) for k, v in e.items()))


if __name__ == "__main__":
    mode, folder = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 80.0)
    elif mode == "table": table(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
    elif mode == "cut": cut(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
