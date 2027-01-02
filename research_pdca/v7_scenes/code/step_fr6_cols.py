"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR6: K20・K24・K28 の文の時刻・K41・K43 を、抜けの始まり(step_fr5_brk)から作り直す。線も三角も同じ式。
元の表は変えない。勝ち負けは読まない。入る時刻より後の足は使わない。
決め 7=抜けの始まりは FIX 311(step_fr5_brk)/ 8=帯の幅は線の足の ATR×0.25(水平は 5 分足)か 1 pip の大きい方 / 9=K43 の「線に戻った」と回数は K24 と同じ戻り。
AI の仮(K43): 深さは 今の測り方のまま(抜けてから最初の戻りの前までの一番離れた所 − 戻りから返した足までの一番深い所、場面の足の ATR)。返した足=戻りの後、初めて前の足の端を終値で越えた足(無ければ入る直前の足)。

ほかの係が使う口: last_return(行) -> dict(抜けの始まり, 確かめた足, 戻りの始まり, 戻りの終わり, 戻りの回数, 帯の幅_pips)。行は dict か Series で id が要る。
  表 tables/step_fr6_cols.csv.gz があればそこから読み、無ければその場で数える(足と線だけ読むので 1〜2 分)。時刻は 5 分足が閉じた時刻(UTC)。戻りが無ければ空。
python3 -B step_fr6_cols.py part 秒 / k20 秒 / table / check"""
import csv, gzip, hashlib, importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fr6"); W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F5 = L("fr6_f5", "step_fr5_brk.py")
np, pd, rd, ns = F5.np, F5.pd, F5.rd, F5.ns
OK, NG, WAIT = "○", "×", "まだ"; EPS = 1e-9; TAB = H / "tables/step_fr6_cols.csv.gz"
_E = None


def env():
    global _E
    if _E: return _E
    C = F5.setup(); FD = L("fr6_fd", "step_fd_cols.py"); S = FD.S
    J = object.__new__(S.Judge); J.B = C["BARS"]; b = J.b5 = J.B["M5"]; J.R = {}; J.memo = {}
    J.df = pd.DataFrame(dict(o=b["o"], h=b["h"], l=b["l"], c=b["c"], t=b["end"])); J.atr = S.CD.atr(J.df); assert str(b["end"][-1]) < "2024-02-02"
    br = rd("step_fr5_brk.csv.gz").set_index("id"); bars = FD.Bars(C["d"])
    _E = dict(C=C, FD=FD, J=J, br=br, bars=bars, M=C["M"].set_index("id", drop=False)); return _E


def line_for(E, i, sg):
    """-> J.b5 の足の番号 -> 線の値(5 分足の時刻で合わせる)。"""
    C = E["C"]; d = C["d"]; b = E["J"].b5; r = E["M"].loc[i]
    f = F5.line_of(C, i)[2] if r["形"] == "e2" else F5.tri_line(C, i, sg)[1]
    cache = {}

    def line(j):
        if j not in cache:
            k = int(np.searchsorted(d.end["M5"], b["end"][j])); assert d.end["M5"][k] == b["end"][j]; cache[j] = float(f(k))
        return cache[j]
    return line


def core(E, i):
    """抜けの始まり・帯・確かめた足・K24 の戻り。"""
    J, br, FD = E["J"], E["br"], E["FD"]; r = E["M"].loc[i]; b = J.b5; c, h, l, end = b["c"], b["h"], b["l"], b["end"]; A = b["w"]
    sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); n = int((end <= T).sum()); line = line_for(E, i, sg)
    start_t = br.at[i, "抜けの始まり"]; brk = int(np.searchsorted(end, ns(start_t))); assert str(end[brk])[:16] == start_t and brk < n, (i, start_t)
    w = float(br.at[i, "帯の幅_pips"]) / 100
    # 帯の幅は表で 0.1pips に丸めてあるので、同じ式で出し直す
    atf = br.at[i, "線の足"] if br.at[i, "線の種類"] != "水平" else "M5"; w = F5.band(E["C"], atf, T)
    out = lambda j: sg * (float(c[j]) - line(j)); dec = reach = None
    for j in range(brk, n):
        if out(j) >= 0.3 * float(A[j]) - EPS:  # K28
            reach = j
            if j + 1 < n and sg * (c[j + 1] - c[j]) > EPS: dec = j; break
    # 決め 39: 強く閉じた足 = j(線の外 0.3 本分)。確かめた足 = さらに外で閉じた次の足 j+1。戻りはその次 j+2 から
    ok = dec is not None; strong = dec; dec = dec + 1 if ok else reach if reach is not None else n - 1
    touch = [j for j in range(brk + 1, n) if l[j] <= line(j) + w + EPS and h[j] >= line(j) - w - EPS]
    left = next((j for j in range(brk, n) if out(j) > w + EPS), None)
    q = [] if left is None or not ok else [j for j in touch if j > dec and j > left]
    runs = []
    for j in q:
        if runs and j == runs[-1][1] + 1: runs[-1][1] = j
        else: runs.append([j, j])
    return dict(r=r, sg=sg, T=T, n=n, line=line, brk=brk, w=w, dec=dec, strong=strong, ok=ok, touch=touch, left=left, q=q, runs=runs)


def stamp(E, j): return str(E["J"].b5["end"][j])[:16]


def jt(E, j): return str(E["J"].b5["end"][j] + np.timedelta64(9, "h"))[5:16].replace("T", " ")


def last_return(row, table=True):
    i = row["id"] if hasattr(row, "__getitem__") else row
    if table and TAB.exists():
        x = rd(TAB.name).set_index("id").loc[i]
        return {k: x[k] for k in ("抜けの始まり", "確かめた足", "戻りの始まり", "戻りの終わり", "戻りの回数", "帯の幅_pips")}
    E = env(); p = core(E, i); last = p["runs"][-1] if p["runs"] else None
    return dict(抜けの始まり=stamp(E, p["brk"]), 確かめた足=stamp(E, p["dec"]) if p["ok"] else "", 戻りの始まり=stamp(E, last[0]) if last else "", 戻りの終わり=stamp(E, last[1]) if last else "",
                戻りの回数=str(len(p["runs"])), 帯の幅_pips=f"{100 * p['w']:.1f}")


def k24(E, p):
    J, FD = E["J"], E["FD"]; b = J.b5; c = b["c"]; sg, line, w, n = p["sg"], p["line"], p["w"], p["n"]
    head = f"線 {line(p['brk']):.3f} を {jt(E, p['brk'])} に抜け始め、" + (f"{jt(E, p['dec'])} の足で確かめた(日本時間)。" if p["ok"] else "まだ確かめの足(0.3 本分外で閉じ、次の足も同じ向き)が無い。")
    if not p["runs"]:
        why = "" if not p["ok"] else "帯の外(入る側)で終値が一度も付いていない(離れていない)" if p["left"] is None else f"確かめた足の後で、線の帯(±{100 * w:.1f} pips)へ戻った足が無い"
        return dict(K24=WAIT, K24_理由=head + why + " → まだ", K24_足="", K24_時刻="", K24_cross="", _start="", **{"K24_はらみ足だけで○": ""})
    s = p["runs"][-1][0]; signs = FD.signs_from(J, sg, line, w, s, n, set(p["q"]))
    # 決め 36: はらみ足(入る向きの色)。帯に届き、終値が帯の外(入る側)の足だけ(帯の外で閉じたひげの足と同じ条件)
    o_, h_, l_, c_ = (b[k] for k in "ohlc"); near = l_ if sg > 0 else h_
    har = [(j, "h") for j in range(s, n) if sg * (near[j] - line(j)) <= w + EPS and sg * (c_[j] - line(j)) > w + EPS and J.candle(j)["inside"] and J.candle(j)["colour"] == sg]
    signs = sorted(signs + har, key=lambda x: x[0]); kind = {**FD.KIND, "h": "はらみ足"}
    names = "・".join(kind[k] for j, k in signs if j == signs[0][0]) if signs else ""
    why = head + f"{jt(E, s)} から帯(±{100 * w:.1f} pips)へ戻り、" + (f"{jt(E, signs[0][0])} の{names}で返した → ○" if signs else "入る時刻まで反転の足が無い → ×")
    cross = ""                                                  # step_fd_cols.k24 と同じ意味: 最初の反転の足が、両側のひげが実体より長いピンバーか
    if signs:
        j = signs[0][0]; body = abs(c_[j] - o_[j]); cross = OK if any(k == "p" for q_, k in signs if q_ == j) and min(min(o_[j], c_[j]) - l_[j], h_[j] - max(o_[j], c_[j])) > body + EPS else NG
    return dict(K24_cross=cross, K24=OK if signs else NG, K24_理由=why, K24_足=names, K24_時刻=stamp(E, signs[0][0]) if signs else "", _start=stamp(E, s), **{"K24_はらみ足だけで○": OK if signs and len(har) == len(signs) else ""})


def k40_source():
    p = H / "tables/step_gb2_cols.csv.gz"
    if p.exists():
        x = rd(p.name).set_index("id")
        if "K40_新" in x.columns: x = x.rename(columns={"K40_新": "K40_side", "K40_足の時刻": "足の時刻", "K40_足の分足": "足の分足"})
        if {"K40_side", "足の時刻", "足の分足"} <= set(x.columns): return x, p.name
    return rd("step_fg_k40.csv.gz").set_index("id"), "step_fg_k40.csv.gz"


def scene_tf(E, i):
    """場面の足。三角は三角の足。step_dl2_detail に無い行(後で足した 4 行)は step_bi_table.setup で出す。"""
    if E["M"].at[i, "形"] != "e2": return F5.tri_line(E["C"], i, 1)[0].tf
    if i in E["dl"].index and E["dl"].at[i, "足_場"]: return E["dl"].at[i, "足_場"]
    C = E["C"]; x = C["it"].loc[i]; return F5.BI.setup(C["d"], dict(src=C["src"][i], time_utc=x.time_utc, side=x.side))["tf"]


def k43(E, p):
    J = E["J"]; b = J.b5; c, h, l, end = b["c"], b["h"], b["l"], b["end"]; sg, brk, n = p["sg"], p["brk"], p["n"]; i = p["r"]["id"]; d = E["C"]["d"]
    if not p["runs"]: return dict(K43=WAIT, K43_理由=("確かめの足(0.3 本分外で閉じ、次の足も同じ向き)がまだ無い" if not p["ok"] else "確かめの足の後、線の帯へ戻った足がまだ無い") + "(決まり: 戻っていなければ まだ。線も三角も同じ)→ まだ", K43_回数="0", K43_深さ="")
    far, near = (h, l) if sg > 0 else (l, h); t0 = p["q"][0]
    back = next((j for j in range(t0 + 1, n) if sg * c[j] > sg * far[j - 1] + EPS), n - 1)
    peak = brk + int(np.argmax(sg * far[brk:t0])); deep = t0 + int(np.argmin(sg * near[t0:back + 1])); tf = scene_tf(E, i)
    atr = float(F5.read.atr_i(d, tf, d.n_at(tf, end[back]) - 1 - d.off.get(tf, 0))); depth = round(float(sg * (far[peak] - near[deep])) / atr, 2); k = len(p["runs"])
    ans = OK if 1 <= k <= 2 and 0.3 - EPS <= depth <= 1.0 + EPS else NG
    return dict(K43=ans, K43_理由=f"線の帯へ戻った回数 {k} 回(1〜2 回)・深さ {depth} 本分(場面の足の普段の幅の 0.3〜1.0) → {ans}", K43_回数=str(k), K43_深さ=str(depth))


def k41_cols(E, sg, T_s, i, k24, start):
    g = E["k40"].loc[i]; k = E["bars"].k41(sg, T_s, g["K40_side"], g["足の時刻"], g["足の分足"], k24, start)
    why = f"見た足: {k['K41_source']}({k['K41_見た本数']} 本)。" + (f"{k['K41_bar_t']} の {k['K41_name']} → ○" if k["K41_main"] == OK else "数える形の足が無い → ×")
    return dict(K41=k["K41_main"], K41_理由=why, K41_足の時刻=k["K41_bar_t"], K41_name=k["K41_name"])


GB2_COLS = ["K40_新", "K40_足の時刻", "K40_足の分足"]      # K41 が読む gb2 の列。表まるごとでなく、この列だけの印(code/step_marks.py)


def mark_line():
    return L("fr6_marks", "step_marks.py").write_head(H / "tables", [("step_gb2_cols", GB2_COLS)])


def write(X, head):
    X = X.fillna("")
    blank = {c: int((X[c].astype(str) == "").sum()) for it in ("K20", "K24", "K28", "K41", "K43") for c in (it, it + "_理由")}
    assert not any(blank.values()), ("空の答えか理由がある", {k: v for k, v in blank.items() if v})
    line = mark_line(); TAB.write_bytes(gzip.compress((line + "\n" + head + X.to_csv(index=False)).encode(), mtime=0)); print("答えと理由の空 0", len(X), "行 |", line)


def k41():
    """K41 の列だけを今の step_gb2_cols で出し直す(K20・K24・K28・K43 は表のまま)。"""
    E = env(); E["k40"], E["k40_name"] = k40_source(); assert E["k40_name"] == "step_gb2_cols.csv.gz"
    head = "".join(l for l in gzip.open(TAB, "rt", encoding="utf-8") if l.startswith("#") and not l.startswith("# 使った")); X = rd(TAB.name); br = E["br"]
    v1 = rd("step_fr6_cols_v1.csv.gz").set_index("id"); ch = 0; ans = 0
    for n, x in X.iterrows():
        i = x["id"]; new = k41_cols(E, 1 if x["向き"] == "買い" else -1, x["入る時刻_utc"], i, x["K24"], x["戻りの始まり"])
        ans += new["K41"] != x["K41"]; ch += any(str(new[k]) != x[k] for k in new)
        for k, v in new.items(): X.at[n, k] = v
        why = [w for w in x["変わった決め"].split() if not w.startswith("K41:")]
        if new["K41"] != x["K41_前"]:
            nums = ["7"] + (["36"] if x["K24_はらみ足だけで○"] == OK else []) + (["8"] if br.at[i, "抜けの始まり"] != v1.at[i, "抜けの始まり"] else [])
            why.append("K41:" + "+".join(nums))
        X.at[n, "変わった決め"] = " ".join(why)
    write(X, head); print("K41 の答えが変わった行", ans, "どれかの K41 の列が変わった行", ch)


def one(E, i):
    p = core(E, i); r = p["r"]; T_s = r["入る時刻_utc"][:16]; e2 = r["形"] == "e2"; a = k24(E, p)
    o = dict(id=i, 形=r["形"], 組=r["組_合わせ"], 向き=r["向き"], 入る時刻_utc=T_s, 抜けの始まり=stamp(E, p["brk"]), 帯の幅_pips=f"{100 * p['w']:.1f}",
             確かめ=OK if p["ok"] else NG, 確かめた足=stamp(E, p["dec"]) if p["ok"] else "", 強く閉じた足=stamp(E, p["strong"]) if p["ok"] else "", 戻りの始まり=stamp(E, p["runs"][-1][0]) if p["runs"] else "", 戻りの終わり=stamp(E, p["runs"][-1][1]) if p["runs"] else "", 戻りの回数=str(len(p["runs"])))
    o.update({k: v for k, v in a.items() if k != "_start"})
    o.update(k41_cols(E, p["sg"], T_s, i, a["K24"], a["_start"]))
    o["K28_文"] = f"外へ出た足 {stamp(E, p['brk'])}、決めた足 {stamp(E, p['dec']) if p['ok'] else 'まだ無い'}(UTC)"
    o.update(k43(E, p))
    return o


def load_extra(E):
    E["k40"], E["k40_name"] = k40_source(); E["dl"] = rd("step_dl2_detail.csv.gz").set_index("id")


def part(sec):
    E = env(); load_extra(E); p = W / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in E["M"].index:
        if i in done: continue
        if time.time() - T0 > sec: break
        done[i] = one(E, i)
        if len(done) % 100 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(E["M"]), "K40 の元", E["k40_name"], flush=True)


def k20(sec):
    """K20: 抜けた足を抜けの始まりに替えて引き直す。前の足と線の足の本数が同じ行は答えも同じ。"""
    E = env(); load_extra(E)
    br = rd("step_fr5_brk.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz").set_index("id"); p = W / "k20.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    A = L("fr6_k20", "step_dq2_k20.py"); X = A.C(); TA = None
    for form in ("e2", "c"):
        if form == "c": TA = L("fr6_k20t", "step_dq2_k20_tri.py"); X = TA.C()
        base = X.scene
        if form == "e2":
            new = [i for i in br.index[br.形 == "e2"] if i not in rd("step_dq2_k20.csv.gz").id.values and i not in rd("step_ck_k20_dropped.csv").id.values]
            add = M.loc[new].reset_index()[["id", "入る時刻_utc", "入る値段"]].set_index("id", drop=False); X.main = pd.concat([X.main, add[~add.index.isin(X.main.index)]])
            for i in new:
                try:
                    X.scene = lambda j, t=scene_tf(E, i), u=M.at[i, "向き"] == "買い", s=br.at[i, "抜けの始まり"]: (t, u, ns(s))
                    z = X.cands(i)[0]; lost = [q for q in z if q["why_tf"]]; done["new_" + i] = (NG if any(q["near"] for q in lost) else OK, len(lost), sum(q["near"] for q in lost))
                except Exception as ex: done["new_" + i] = ("分からない", f"{type(ex).__name__}: {str(ex)[:80]}", "")
                finally: X.scene = base
            p.write_bytes(pickle.dumps(done)); print("足した行の K20", {k: v for k, v in done.items() if k.startswith("new_")})
        for i in br.index[(br.形 == "e2") == (form == "e2")]:
            if i in done or (form == "e2" and i not in X.main.index): continue
            if time.time() - T0 > sec: break
            try:
                s = br.at[i, "抜けの始まり"]; r = []
                tf, up, brk = base(i)[:3]
                if X.d.n_at(tf, brk - np.timedelta64(5, "m")) == X.d.n_at(tf, ns(s) - np.timedelta64(5, "m")): done[i] = None; continue
                for new in (False, True):
                    X.scene = base if not new else (lambda j, s=s: (*base(j)[:2], ns(s)))
                    z = X.cands(i)[0]; lost = [q for q in z if q["why_tf"]]; r.append((NG if any(q["near"] for q in lost) else OK, len(lost), sum(q["near"] for q in lost)))
                done[i] = r
            except Exception as ex: done[i] = ("失敗", f"{type(ex).__name__}: {str(ex)[:80]}")
            finally: X.scene = base
            if len(done) % 50 == 0: p.write_bytes(pickle.dumps(done))
        p.write_bytes(pickle.dumps(done))
    bad = {i: v for i, v in done.items() if isinstance(v, tuple)}; ch = [(i, v[0][0], v[1][0]) for i, v in done.items() if isinstance(v, list) and v[0][0] != v[1][0]]
    print("K20 済", len(done), "失敗", len(bad), list(bad.items())[:3], "| 引き直して答えが変わる", len(ch), ch)


def old_answers():
    """前の答え = 今の主の元(step_ck_plan3 の形ごとの表と列)。"""
    plan = [x for x in csv.reader(open(H / "tables/step_ck_plan3.csv", encoding="utf-8")) if len(x) > 4 and x[1] == "答え"]; cache = {}

    def tab(n):
        if n not in cache:
            p = next(H / "tables" / (n + e) for e in (".csv.gz", ".csv") if (H / "tables" / (n + e)).exists()); t = rd(p.name).set_index("id"); q = H / "tables" / f"step_dw6_add4__{n}.csv"
            if q.exists():
                a = rd(q.name); a = a[a.item.isin(["K20", "K24", "K28", "K41", "K43"])].pivot(index="id", columns="item", values="answer") if "item" in a.columns else a.set_index("id")
                t = pd.concat([t[~t.index.isin(a.index)], a]).fillna("")
            cache[n] = t
        return cache[n]
    src = {(x[0], x[2]): (x[3], x[4]) for x in plan}

    def get(i, form, item):
        names, col = src[(item, form)]
        for n in names.split("+"):
            t = tab(n)
            if i in t.index:
                c = col if col in t.columns else item
                if t.at[i, c]: return t.at[i, c]
        return ""
    return get


def table():
    done = pickle.loads((W / "part.pkl").read_bytes()); k = pickle.loads((W / "k20.pkl").read_bytes()); old = old_answers()
    br = rd("step_fr5_brk.csv.gz").set_index("id"); assert len(done) == 2892
    v1 = pd.read_csv(W.parent / "fr5/brk_v1_m5band.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    rows = []
    for i, o in done.items():
        f = o["形"]; why = []; x = k.get(i); new = k.get("new_" + i)
        for it in ("K20", "K24", "K41", "K28", "K43"):
            o[it + "_前"] = old(i, f, it)
        o["K20"] = o["K20_前"]; o["K20_理由"] = "抜けの始まりに替えても線の足の本数が同じ(前の答えのまま)"
        if isinstance(x, list):
            if x[0][0] != x[1][0]: o["K20"] = x[1][0]
            o["K20_理由"] = f"抜けの始まりで数え直し: 消えた線 {x[1][1]} 本のうち入る値段のそば {x[1][2]} 本"
        if new:
            o["K20"] = new[0]; o["K20_理由"] = f"今の表に無い行なので数えた: 消えた線 {new[1]} 本のうち入る値段のそば {new[2]} 本" if new[0] != "分からない" else f"数えられない: {new[1]}"
        if o["K20"] == "数えない": o["K20_理由"] = "主でも K23 数えでも落ちた行。答えは要らない"
        if not o["K20"]: o["K20"] = "分からない"; o["K20_理由"] = "今の表に答えが無く、数え直しもできていない"
        o["K28"] = OK if o["確かめ"] == OK else WAIT          # 理由に合わせる: 確かめの足が無ければ まだ K28
        o["K28_理由"] = o["K28_文"] + ("。確かめの足がある → ○" if o["確かめ"] == OK else "。抜けの始まりから数えると確かめの足(強く閉じた次の足がさらに外)がまだ無い → まだ")
        for it in ("K20", "K24", "K41", "K43", "K28"):
            if o[it] == o[it + "_前"]: continue
            ns_ = ["9"] if it == "K43" else ["7"]
            if it == "K24" and o["K24_はらみ足だけで○"] == OK: ns_.append("36")
            if it != "K43" and br.at[i, "抜けの始まり"] != v1.at[i, "抜けの始まり"]: ns_.append("8")
            if it == "K43" and br.at[i, "抜けの始まり"] != br.at[i, "前の抜けた足"]: ns_.insert(0, "7")
            why.append(f"{it}:{'+'.join(ns_)}")
        o["変わった決め"] = " ".join(why); rows.append(o)
    X = pd.DataFrame(rows).fillna("")
    head = "# 実験・観測専用。勝ち負けは読んでいない。手順FR6。抜けの始まり(step_fr5_brk)から作り直した K20・K24・K28 の文の時刻・K41・K43。_前 = 今の表の答え。元の表は変えていない。\n"
    write(X, head); k41()                  # part.pkl の K41 は古い gb2 の事があるので、必ず今の gb2 で出し直す
    X["g"] = np.where(X.形 == "e2", "線", "三角")
    for it in ("K20", "K24", "K28", "K41", "K43"):
        q = X[X[it] != X[it + "_前"]]
        print(it, "変わる", len(q), "主", int((q.組 == "主").sum()), q.groupby(["g", it + "_前", it]).size().to_dict(), "例", q.id[q.組 == "主"].tolist()[:6])
    ham = X[X["K24_はらみ足だけで○"] == OK]; v0 = rd("step_fr6_cols_v1.csv.gz").set_index("id"); ham2 = ham[v0.K24.reindex(ham.id).values != OK]
    print("はらみ足だけで○", len(ham), "うち前の版(はらみ足なし)で○でない", len(ham2), "主", int((ham2.組 == "主").sum()), ham2.id.tolist())
    print("確かめの足が無い行", int((X.確かめ == NG).sum()), "主", int(((X.確かめ == NG) & (X.組 == "主")).sum()))


def power():
    """大陽線/大陰線: K24 の「パワームーブ」の足が、K41 の大陽線の決まり(実体が普段の幅の 2 倍以上・入る向きの色)でも同じ足か。"""
    E = env(); load_extra(E); X = rd(TAB.name).set_index("id"); rows = X[X.K24_足.str.contains("パワームーブ")]; bad = []
    for i, x in rows.iterrows():
        sg = 1 if x.向き == "買い" else -1; j = int(np.searchsorted(E["C"]["d"].end["M5"], ns(x.K24_時刻)))
        names = E["bars"].shapes("M5", j, sg)[0]
        if not any(n in ("大陽線", "大陰線") for n in names): bad.append((i, names))
    print("パワームーブが最初の足の行", len(rows), "主", int((rows.組 == "主").sum()), "K41 の決まりで大陽線/大陰線でない", len(bad), bad[:6])


def extra():
    """絵と文に要る列を足す。答えの列は変えない。"""
    X = rd(TAB.name); before = X[["id", "K20", "K24", "K28", "K41", "K43"]].copy(); E = env(); load_extra(E); br = E["br"]; b = E["J"].b5
    head = "".join(l for l in gzip.open(TAB, "rt", encoding="utf-8") if l.startswith("#") and not l.startswith("# 使った"))
    A = L("fr6_k20x", "step_dq2_k20.py").C(); TA = L("fr6_k20tx", "step_dq2_k20_tri.py").C(); miss = []
    new = [c for c in ("K28_足の時刻", "K28_足の値段", "K28_読んだ列", "K43_戻って触れた足", "K20_消えた線", "K20_残った線")]
    for c in new: X[c] = ""

    def pts(d, tf, up, z):
        a, q = z["a"], z["b"]; px = d.arr[tf][1 if up else 2]
        return f"{tf} {str(d.end[tf][a])[:16]}@{px[a]:.3f}→{str(d.end[tf][q])[:16]}@{px[q]:.3f}"

    for n, x in X.iterrows():
        i = x["id"]; f = x["形"]; p = core(E, i)
        if p["ok"]: X.at[n, "K28_足の時刻"] = stamp(E, p["dec"]); X.at[n, "K28_足の値段"] = f"{float(b['c'][p['dec']]):.3f}"
        X.at[n, "K28_読んだ列"] = "確かめ の列(抜けの始まりから数えた。足と値段は確かめた足の終値)"
        X.at[n, "K43_戻って触れた足"] = ";".join(f"{stamp(E, s0)}〜{stamp(E, s1)}" for s0, s1 in p["runs"]) or "無し"
        if x["K20"] != NG: continue
        C = A if f == "e2" else TA; base = C.scene
        try:
            if i not in C.main.index:
                if f != "e2": raise KeyError("三角の線の表に無い")
                C.main = pd.concat([C.main, pd.DataFrame([dict(id=i, 入る時刻_utc=x["入る時刻_utc"], 入る値段=E["M"].at[i, "入る値段"])]).set_index("id", drop=False)])
            s = ns(br.at[i, "抜けの始まり"])
            if i in ("R0625", "R2410", "R2444", "X5027"): C.scene = lambda j, t=scene_tf(E, i), u=x["向き"] == "買い", s=s: (t, u, s)
            else: C.scene = lambda j, s=s, base=base: (*base(j)[:2], s)
            z, m = C.cands(i); tf = m["tf"]; up = m["sign"] > 0
            lost = [q for q in z if q["why_tf"] and q["near"]]; keep = [q for q in z if not q["why_tf"] and q["depth_tf"] < .3 and q["after_tf"] < .3]
            X.at[n, "K20_消えた線"] = ";".join(pts(C.d, tf, up, q) + f"(理由 {q['why_tf']})" for q in lost) or "無し"
            X.at[n, "K20_残った線"] = ";".join(pts(C.d, tf, up, q) for q in keep) or "無し"
            if not lost: miss.append((i, f, "消えた線が出ない"))
        except Exception as ex: miss.append((i, f, f"{type(ex).__name__}: {str(ex)[:60]}")); X.at[n, "K20_消えた線"] = X.at[n, "K20_残った線"] = f"出せない: {type(ex).__name__}: {str(ex)[:60]}"
        finally: C.scene = base
    assert (X[before.columns].values == before.values).all()
    write(X, head); print("K20 ×", int((X.K20 == NG).sum()), "うち消えた線を出せない", len(miss), pd.Series([f"{f} {w}" for _, f, w in miss], dtype=str).value_counts().to_dict(), miss[:5])


SAME = "線の足の本数が同じ"


def k20reason(sec):
    """K20 の理由を全部同じ書き方(引ける線・消えた線・そば の本数)にして、答えを本数から出す。引ける線 0 本は 対象外。
    線の足の本数が前と同じ行で答えが変わるなら書かずに止まる。始まりが変わって引き直す行で変われば、行を書き出す。"""
    X = rd(TAB.name); p = W / "k20r.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    E = env(); load_extra(E); br = E["br"]; four = ("R0625", "R2410", "R2444", "X5027")
    k = pickle.loads((W / "k20.pkl").read_bytes()); moved = lambda i: isinstance(k.get(i), list) or i in four
    todo = [(n, x) for n, x in X.iterrows() if x["K20"] != "数えない"]; A = L("fr6_k20r", "step_dq2_k20.py").C(); TA = L("fr6_k20tr", "step_dq2_k20_tri.py").C()
    for n, x in todo:
        i = x["id"]
        if i in done: continue
        if time.time() - T0 > sec: p.write_bytes(pickle.dumps(done)); print("途中", len(done), "/", len(todo), "もう 1 回流す"); return
        C = A if x["形"] == "e2" else TA; base = C.scene
        if i not in C.main.index:
            C.main = pd.concat([C.main, pd.DataFrame([dict(id=i, 入る時刻_utc=x["入る時刻_utc"], 入る値段=E["M"].at[i, "入る値段"])]).set_index("id", drop=False)])
        if moved(i):
            s = ns(br.at[i, "抜けの始まり"])
            if i in four: C.scene = lambda j, t=scene_tf(E, i), u=x["向き"] == "買い", s=s: (t, u, s)
            else: C.scene = lambda j, s=s, base=base: (*base(j)[:2], s)
        try: z, _ = C.cands(i)
        finally: C.scene = base
        lost = [q for q in z if q["why_tf"]]; done[i] = (len(z), len(lost), sum(bool(q["near"]) for q in lost))
        if len(done) % 100 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done))
    old = {}
    for f in ("step_dq2_k20.csv.gz", "step_dq2_k20_tri.csv.gz"): old.update(rd(f).set_index("id")["本数"].to_dict())
    diff_a, diff_n, ch = [], [], []
    for n, x in todo:
        i = x["id"]; q, lost, near = done[i]; ans = "対象外" if not q else NG if near else OK
        if not moved(i):
            if ans != x["K20"]: diff_a.append((i, x["K20"], ans))
            if str(near) != old.get(i, ""): diff_n.append((i, old.get(i, "無し"), near))
        elif ans != x["K20"]: ch.append((i, x["K20"], ans))
    print("数えた", len(todo), "行 | 本数が同じ行で ○× が違う", len(diff_a), diff_a[:6], "そばの本数が前と違う", len(diff_n), diff_n[:6], "| 引き直した行で答えを直す", len(ch), ch[:8])
    assert not diff_a, "○× が変わる。表は書かない"
    for n, x in todo:
        i = x["id"]; q, lost, near = done[i]; ans = "対象外" if not q else NG if near else OK
        X.at[n, "K20"] = ans
        X.at[n, "K20_理由"] = f"数えた結果: 引ける線 {q} 本、消えた線 {lost} 本のうち入る値段のそば {near} 本(" + ("抜けの始まりで引き直した" if moved(i) else "抜けの始まりに替えても線の足の本数は同じ") + ")"
        w = [v for v in x["変わった決め"].split() if not v.startswith("K20:")]
        if ans != x["K20_前"]: w.insert(0, "K20:7")
        X.at[n, "変わった決め"] = " ".join(w)
    head = "".join(l for l in gzip.open(TAB, "rt", encoding="utf-8") if l.startswith("#") and not l.startswith("# 使った"))
    write(X, head)


def blind():
    """20 行で、入る時刻より後の足の値段をでたらめに替えて作り直し、表の答えと同じかを見る。"""
    X = rd(TAB.name).set_index("id"); E = env(); load_extra(E); J = E["J"]; d = E["C"]["d"]
    A = L("fr6_k20b", "step_dq2_k20.py").C(); TA = L("fr6_k20tb", "step_dq2_k20_tri.py").C()
    order = sorted(X.index[X.組 == "主"], key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    rows = [i for f, k in (("e2", 14), ("c", 0), ("c_cf", 6)) for i in [j for j in order if X.at[j, "形"] == f][:k]]
    rows += sorted(X.index[X.形 == "c"], key=lambda i: hashlib.sha256(i.encode()).hexdigest())[:20 - len(rows)]
    for t in ("M5", "M15"): E["bars"].tf(t)

    def poison(T):
        """T より後に閉じた足の始値・高値・安値・終値を、でたらめな値の写しに差し替える。戻す手順を返す。"""
        undo = []

        def bad(a, e):
            n = min(len(a), len(e)); m = np.flatnonzero(np.asarray(e)[:n] > T); v = np.array(a, copy=True); v[m] = 500.0 + np.arange(len(m)) % 7; return v, len(m)
        tot = 0
        for D in {id(x): x for x in (d, A.d, TA.d)}.values():
            for tf in list(D.arr):
                q = D.arr[tf]; e = D.end[tf]
                if isinstance(q, dict): new = {k: bad(a, e) for k, a in q.items()}; tot += sum(n for _, n in new.values()); D.arr[tf] = {k: v for k, (v, _) in new.items()}
                else: new = [bad(a, e) for a in q]; tot += sum(n for _, n in new); D.arr[tf] = type(q)(v for v, _ in new) if isinstance(q, (tuple, list)) else np.array([v for v, _ in new])
                undo.append((D.arr, tf, q))
        for B in {id(x): x for x in [J.b5, A.b, TA.b, *getattr(J, "B", {}).values()]}.values():
            for k in "ohlc":
                if k in B: undo.append((B, k, B[k])); B[k], n = bad(B[k], B["end"]); tot += n
        for t in ("M5", "M15"):
            df = E["bars"].tf(t)[0]
            for k in "ohlc": undo.append((df, k, df[k].values.copy())); v, n = bad(df[k].values, d.end[t]); df[k] = v; tot += n
        return undo, tot

    def answers(i):
        x = X.loc[i]; p = core(E, i); a = k24(E, p); C = A if x.形 == "e2" else TA
        o = dict(K24=a["K24"], 確かめた足=stamp(E, p["dec"]) if p["ok"] else "", 戻りの始まり=stamp(E, p["runs"][-1][0]) if p["runs"] else "",
                 K43=k43(E, p)["K43"], K41=k41_cols(E, p["sg"], x.入る時刻_utc, i, a["K24"], a["_start"])["K41"])
        if x.K20 in (OK, NG):
            base = C.scene; s = ns(E["br"].at[i, "抜けの始まり"]); C.scene = lambda j, s=s, base=base: (*base(j)[:2], s)
            try: z = C.cands(i)[0]
            finally: C.scene = base
            o["K20"] = NG if any(q["why_tf"] and q["near"] for q in z) else OK
        return o
    bad, changed = [], 0
    for i in rows:
        undo, tot = poison(ns(X.at[i, "入る時刻_utc"])); changed += tot > 0
        try: got = answers(i)
        finally:
            for box, k, v in reversed(undo): box[k] = v
        bad += [(i, k, X.at[i, k], v) for k, v in got.items() if X.at[i, k] != v]
    # 差し替えが本当に読まれる事: 入る時刻より 1 時間前から先を替えると、答えのどれかが変わるはず
    hit = 0
    for i in rows:
        undo, _ = poison(ns(X.at[i, "入る時刻_utc"]) - np.timedelta64(60, "m"))
        try: hit += any(X.at[i, k] != v for k, v in answers(i).items())
        except Exception: hit += 1
        finally:
            for box, k, v in reversed(undo): box[k] = v
    print("後の足を替えた行", changed, "/", len(rows), pd.Series([X.at[i, "形"] for i in rows]).value_counts().to_dict(), "違い", len(bad), bad[:8], "| 確かめ: 1 時間前から替えると変わる行", hit)


def check():
    """別の書き方(配列)で K24・K43 の回数と答えを全行出し直す。K41 は step_fd_check.alt_k41。"""
    assert L("fr6_marks", "step_marks.py").check(TAB, H / "tables") == [], "K41 が読む gb2 の列が替わった。python3 -B code/step_fr6_cols.py k41 を流す"
    E = env(); load_extra(E); X = rd(TAB.name).set_index("id"); CK = L("fr6_chk", "step_fd_check.py"); d = E["C"]["d"]; J = E["J"]; b = J.b5
    o_, h, l, c = (b[k] for k in "ohlc"); end = b["end"]; atrs = {t: E["bars"].tf(t)[1] for t in ("M5", "M15")}; bad = {"K24": [], "K41": [], "確かめた足": [], "K43回数": [], "K43": []}
    for i, x in X.iterrows():
        p = core(E, i); sg, brk, n, w = p["sg"], p["brk"], p["n"], p["w"]; ln = np.array([p["line"](j) for j in range(brk, n)])
        cc, hh, ll = c[brk:n], h[brk:n], l[brk:n]; out = sg * (cc - ln); strong = out >= 0.3 * b["w"][brk:n] - EPS
        conf = np.flatnonzero(strong[:-1] & (sg * np.diff(cc) > EPS)); ans = WAIT; runs = 0
        if len(conf):
            left = np.flatnonzero(out > w + EPS)
            if len(left):
                inb = (ll <= ln + w + EPS) & (hh >= ln - w - EPS); inb[:max(int(conf[0]) + 1, int(left[0]), 0) + 1] = False
                idx = np.flatnonzero(inb); runs = 0 if not len(idx) else 1 + int((np.diff(idx) > 1).sum())
                if len(idx):
                    s = int(idx[-1])
                    while s - 1 >= 0 and inb[s - 1]: s -= 1
                    ans = NG
                    for m in range(s, n - brk):
                        j = brk + m; body = abs(c[j] - o_[j]); lo = min(o_[j], c[j]) - l[j]; up = h[j] - max(o_[j], c[j]); wick, other = (lo, up) if sg > 0 else (up, lo); near = l[j] if sg > 0 else h[j]
                        a = sg * (near - ln[m]) <= w + EPS and out[m] > w + EPS and wick > EPS and wick >= 0.5 * body - EPS
                        pin = inb[m] and wick > body + EPS and wick > other + EPS; K = J.candle(j)
                        har = sg * (near - ln[m]) <= w + EPS and out[m] > w + EPS and K["colour"] == sg and h[j] <= max(o_[j - 1], c[j - 1]) + EPS and l[j] >= min(o_[j - 1], c[j - 1]) - EPS
                        if a or pin or har or K["engulf"] == sg or (K["colour"] == sg and K["body"] >= 2 - EPS): ans = OK; break
        if (str(end[brk + int(conf[0]) + 1])[:16] if len(conf) else "") != x.確かめた足: bad["確かめた足"].append(i)
        if ans != x.K24: bad["K24"].append(i)
        if str(runs) != x.戻りの回数: bad["K43回数"].append(i)
        g = E["k40"].loc[i]; start = x.戻りの始まり
        k41 = CK.alt_k41(d, atrs, sg, x.入る時刻_utc, g["K40_side"], g["足の時刻"], g["足の分足"], x.K24, start)
        if k41[0] != x.K41: bad["K41"].append(i)
        if x.K43_深さ:
            t0 = brk + int(idx[0]); far, near = (h, l) if sg > 0 else (l, h); bk = n - 1
            for j in range(t0 + 1, n):
                if (c[j] > far[j - 1] + EPS) if sg > 0 else (c[j] < far[j - 1] - EPS): bk = j; break
            dep = (max(sg * far[brk:t0]) - min(sg * near[t0:bk + 1])); tf = scene_tf(E, i)
            atr = float(F5.read.atr_i(d, tf, d.n_at(tf, end[bk]) - 1 - d.off.get(tf, 0))); r = round(float(dep) / atr, 2)
            if (OK if 1 <= runs <= 2 and 0.3 - EPS <= r <= 1.0 + EPS else NG) != x.K43: bad["K43"].append(i)
    print("別の書き方", len(X), "行の違い", {k: (len(v), v[:5]) for k, v in bad.items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "part": part(float(a[1]))
    elif a[0] == "k20": k20(float(a[1]))
    elif a[0] == "table": table()
    elif a[0] == "k41": k41()
    elif a[0] == "extra": extra()
    elif a[0] == "k20reason": k20reason(float(a[1]))
    elif a[0] == "blind": blind()
    elif a[0] == "power": power()
    else: check()
