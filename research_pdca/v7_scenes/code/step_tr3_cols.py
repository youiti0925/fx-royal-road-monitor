"""実験。観測専用 / 売買未使用。手順TR3: 決め56(K23 割れた帯を先に外す・三角の抜けで入る形も役割の帯)・57(K57 1時間足の山谷)・58(K20 隣り合う2本の山谷は1回の触れ)。
勝ち負けは読まない。入る時刻より後の足は使わない。今の表は変えない。最後の20(FINAL32.md)もほかの行と同じ決まりで計算する(中身は画面に出さない)。
python -B step_tr3_cols.py k23|k57|k20 秒 / write / check k23|k57|k20 秒 / cut 秒     控え: scratchpad/tr3/"""
import gzip, importlib.util, pickle, re, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/tr3")
OUT = TAB / "step_tr3_cols.csv.gz"
OK, NG, NA = "○", "×", "対象外"
T0 = time.time()
import numpy as np, pandas as pd


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def rd(n):
    return pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


def last20():
    line = (HERE / "FINAL32.md").read_text().split("最後の 20")[1].split("\n")[0]
    s = {x.replace("_cf", "") for x in re.findall(r"(?:BL|R|X)\d{4}(?:_cf)?", line)}; assert len(s) == 20; return s


M = rd("step_dw7_main.csv.gz").set_index("id", drop=False); assert len(M) == 2892 and M["入る時刻_utc"].max() < "2024-02-01"
EX = {i for i in M.id if i.replace("_cf", "") in last20()}
TR = rd("step_tr_k23k22.csv.gz").set_index("id"); TK = rd("step_tr_k57.csv.gz").set_index("id"); F6 = rd("step_fr6_cols.csv.gz").set_index("id")


def hidden(i, fn, *a):
    """最後の20の行で止まった時は、id と値を画面に出さない。"""
    try: return fn(*a)
    except Exception as ex:
        if i in EX: raise SystemExit(f"最後の20の1行で止まった: {type(ex).__name__}(id と値は出さない)") from None
        raise


def shown(ids):
    """画面に出す id。最後の20は数だけ。"""
    rest = [i for i in ids if i not in EX]; n = len(ids) - len(rest)
    return rest[:10] + ([f"ほかに最後の20の {n} 行"] if n else [])


def run(name, ids, fn, sec):
    W.mkdir(parents=True, exist_ok=True); p = W / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for k, i in enumerate(ids):
        if i in done: continue
        if time.time() - T0 > sec: break
        done[i] = hidden(i, fn, i)
        if k % 20 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print(name, len(done), "/", len(ids), f"{time.time() - T0:.0f}秒")
    return done


def TS(r):
    return np.datetime64(r["入る時刻_utc"][:16], "ns"), 1 if r["向き"] == "買い" else -1


# ---------------- K23 ----------------
def k23_ids():
    return list(M.id)


def k23_env():
    K = _load("tr3_k", "step_tr_k23k22.py"); E = K.Env(); patch_tie(E.AU.A.P); return K, E


def patch_tie(P):
    """決め61: 帯の並び。今の値段から帯の中心までの距離は 0.0001 円の整数(上端+下端の 2 倍のまま)で比べ、同じなら値段の低い帯が先。"""
    orig = P.read_all

    def f(d, T, sg):
        out = list(orig(d, T, sg)); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
        P.before = out[1]
        out[1] = sorted(out[1], key=lambda s: (s["dist_pips"], abs(round(s["lo"] * 1e4) + round(s["hi"] * 1e4) - 2 * round(now * 1e4)), s["lo"], s["tf"] != "H4"))
        return tuple(out)
    P.read_all = f


def tie_changed(E, d, r):
    """決め61 で今の代表の帯が前と替わるか。"""
    T, sg = TS(r); AT = E.AU.A
    L = AT.read_all(d, T, sg)[1]; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    key = lambda C: (C[0]["tf"], C[0]["lo"], C[0]["hi"]) if C else None
    return key(AT.candidates(AT.P.before, now, sg)) != key(AT.candidates(L, now, sg))


def broken_of(E, d, r, mine=False):
    """役割の帯(今の代表)が割れたか。-> dict(lo, hi, tf, brk_t, broke) か None"""
    T, sg = TS(r); AT = E.AU.A
    _new, _L, rep, _s, _n5 = AT.read_all(d, T, sg)
    if rep is None: return None
    brk = rep["v6"]["brk_t"]
    out = dict(lo=rep["lo"], hi=rep["hi"], tf=rep["tf"], brk_t=None if brk is None else str(brk)[:16], broke=False)
    if brk is None: return out
    if mine:      # 別の書き方: 足を 1 本ずつ見る
        _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); atr = AT.P.Q.atr_h1(d)
        bi = int(np.searchsorted(d.end["H1"], brk, "left")); lo, hi = rep["lo"], rep["hi"]
        s = lambda x: sg * x                       # 買いの向きにそろえる
        top, bot = (hi, lo) if sg > 0 else (-lo, -hi)
        bars = [(s(h[k]), s(l[k])) if sg > 0 else (s(l[k]), s(h[k])) for k in range(n1)]
        cl = [s(c[k]) for k in range(n1)]
        left = next((k for k in range(bi + 1, n1) if bars[k][1] > top + .03 + 1e-9 and cl[k] >= top + atr[k] - 1e-9), None)
        back = None
        if left is not None:
            for k in range(left + 1, n1):
                if bot - .03 - 1e-9 <= bars[k][1] <= top + .03 + 1e-9 and cl[k] > top + 1e-9 and cl[k - 1] >= bot - .03 - 1e-9: back = k
        start = (back if back is not None else bi) + 1
        out["broke"] = (bi + 1 < n1 and any(cl[k] < bot - .03 - 1e-9 for k in range(start, n1))) or s(now) < bot - .03 - 1e-9
    else:
        atr4 = 100 * AT.read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
        v = AT.P.R_.band_v5(d, T, sg, dict(rep, brk_t=brk, stops=2), atr4)
        out["broke"] = v["base"] == "割れた"
    return out


def k23_one(K, E, d, i, mine=False):
    r = M.loc[i].to_dict()
    o = dict(tie=tie_changed(E, d, r))
    if r["形"] != "c" and TR.at[i, "K23_帯下"] == "" and not o["tie"]: return dict(o, band=None)      # 前から役割の帯が無い行
    o["band"] = broken_of(E, d, r, mine)
    if (r["形"] == "c" or o["tie"]) and not mine:
        o["z"] = E.k23(d, r, E.recs[i] if r["形"] == "e2" else dict(k23_tf="", k23_px="", k23_line_t=""))
    return o


def k23_new(i, g):
    """-> 表の K23 の列"""
    K = None; x = TR.loc[i].to_dict(); sh = M.at[i, "形"]; out = {c: v for c, v in x.items() if c.startswith("K23")}
    old = x["K23_新"]; out["K23_前"] = old
    flat = ""
    if sh == "c_cf": flat = NG if "平らな辺の4条件=×" in x["K23_理由"] else ""
    if sh == "c": flat = NG if old == NG else ""
    b = g.get("band") if g else None
    tie = bool(g and g.get("tie")); usez = sh == "c" or tie
    if usez:
        z = g["z"]; has = z["d_n"] != ""
        near, dn, an = bool(z["near_edge"]) if has else False, z["d_n5"], "" if sh == "c" else x["K23_場面の条件数_新"]
        if tie and not has:
            for c in ("K23_役割の線_まん中", "K23_役割の線の足", "K23_帯下", "K23_帯上", "K23_役割の条件数_前", "K23_役割の条件数_新", "K23_距離ATR_まん中", "K23_距離ATR_端"): out[c] = ""
            out["K23_近い_前"] = out["K23_近い_新"] = "False"
        if has: out.update(K23_役割の線_まん中=str(z["d_px"]), K23_役割の線の足=z["d_tf"], K23_帯下=str(z["lo"]), K23_帯上=str(z["hi"]), K23_役割の条件数_前=str(z["d_n"]), K23_役割の条件数_新=str(z["d_n5"]),
                           K23_距離ATR_まん中=str(z["mid_atr"]), K23_距離ATR_端=str(z["edge_atr"]), K23_近い_前=str(z["near"]), K23_近い_新=str(z["near_edge"]))
        has_d = has
    else:
        has_d = x["K23_帯下"] != ""
        near, dn, an = x["K23_近い_新"] == "True", x["K23_役割の条件数_新"], x["K23_場面の条件数_新"]
    broke = bool(has_d and b and b["broke"])
    if has_d:
        assert b and abs(b["lo"] - float(out["K23_帯下"])) < 6e-4 and abs(b["hi"] - float(out["K23_帯上"])) < 6e-4, ("帯が合わない", i, b, out["K23_帯下"], out["K23_帯上"])
    gone = ""
    if broke:
        gone = f"役割の帯 {out['K23_帯下']}〜{out['K23_帯上']}({out['K23_役割の線の足']})は入る時までに割れたので近い線に入れない(決め56)"
        near, dn = False, ""
        for c in ("K23_役割の線_まん中", "K23_役割の線の足", "K23_帯下", "K23_帯上", "K23_役割の条件数_前", "K23_役割の条件数_新", "K23_距離ATR_まん中", "K23_距離ATR_端"): out[c] = ""
        out["K23_近い_前"] = out["K23_近い_新"] = "False"
    if sh == "e2": new = NA if not an and not near else OK if an == "4" or (near and dn == "4") else NG
    else: new = OK if flat == OK or (near and dn == "4") else NG if flat or near else NA
    if not broke and not usez: assert new == old, ("今の答えが作れない", i, old, new)
    out["K23_新"] = new
    why = x["K23_理由"]
    if sh == "c":
        why = "平らな辺の4条件=×" if flat else "抜けた辺は平らでない"
        if has_d and not broke: why += f"。役割が変わった帯 {out['K23_帯下']}〜{out['K23_帯上']}({out['K23_役割の線の足']})の端まで 1時間足ATR の {out['K23_距離ATR_端']} 倍({'1本以内' if near else '遠いので数えない'})、4条件中{dn}(決め56)"
        elif not has_d: why += "。役割が変わった線は無い(決め56)"
    elif tie:
        why = re.split(r"。役割が変わった", why)[0]
        if has_d and not broke: why += f"。役割が変わった帯 {out['K23_帯下']}〜{out['K23_帯上']}({out['K23_役割の線の足']})の端まで 1時間足ATR の {out['K23_距離ATR_端']} 倍({'1本以内' if near else '遠いので数えない'})、4条件中{dn}(決め61: 同じ距離の帯は値段の低い方)"
        elif not has_d: why += "。役割が変わった線は無い(決め61)"
    elif broke:
        why = re.split(r"。役割が変わった帯", why)[0]
    if gone: why += "。" + gone
    out["K23_理由"] = why
    if new != old or broke: out["K23_決め"] = (x["K23_決め"] + "+56").strip("+")
    if tie: out["K23_決め"] = (out["K23_決め"] + "+61").strip("+")
    return out


# ---------------- K57 ----------------
def k57_ids():
    return [i for i in M.id if TK.at[i, "K57"] == NG]


def k57_env():
    K = _load("tr3_57", "step_tr_k57.py")
    # 見る本数は利確の壁の一覧(step_cy_build.walls old_h1=True)と同じ: 1時間足は持っている全部(2022-02-11 より前も使う)
    for V in (K.AV, K.CY.A3.V):
        V.start_of = lambda d_, tf, n, f=V.start_of: 0 if tf == "H1" else f(d_, tf, n)
    return K, K.CY.A.load()[2]


def k57_one(K, d, i, mine=False):
    r = M.loc[i]; T, sg = TS(r); tp = float(r["利確"])
    if not mine:
        P = [p for p, src, gone in K.CY.A3.pivots_alive(d, T, sg) if src == "1時間足の山谷" and not gone]
    else:      # 別の書き方: 1 本ずつ山谷と「越えられた」を見る
        n = d.n_at("H1", T); _o, h, l, c = d.arr["H1"]; x = sg * (h if sg > 0 else l)[:n]; end = d.end["H1"]
        first = K.AV.start_of(d, "H1", n); n5 = d.n_at("M5", T); e5 = d.end["M5"][:n5]; c5 = sg * d.arr["M5"][3][:n5]
        old1 = int(np.searchsorted(end, d.end["M5"][0], "right"))
        P = []
        cand = [j for j in range(max(first, 5), n - 5) if abs(round(float(sg * x[j]), 3) - tp) <= .03 + 1e-9]
        for j in cand:
            if not (all(x[j] > x[k] for k in range(j - 5, j)) and all(x[j] >= x[k] for k in range(j + 1, j + 6))): continue
            after1 = sg * c[j + 1:n]; last = int(np.searchsorted(e5, end[n - 1], "right"))
            if np.any(np.r_[after1, c5[last:]] - x[j] > .01 + 1e-9): continue
            i5 = int(np.searchsorted(e5, end[j], "right")); early = sg * c[j + 1:old1]
            if np.any(np.r_[c5[i5:], early] - x[j] >= .01 - 1e-9): continue
            P.append(float(sg * x[j]))
    near = sorted({(round(100 * abs(round(p, 3) - tp), 1), round(p, 3)) for p in P if abs(round(p, 3) - tp) <= .03 + 1e-9})
    return near


def k57_new(i, near):  # K57
    x = TK.loc[i].to_dict(); out = {c: v for c, v in x.items() if c.startswith("K57")}
    cols = ("K57_近い線の種類", "K57_近い線の値段", "K57_差pips", "K57_線の側", "K57_近い線の全部")
    out["K57_前"] = x["K57"]
    for c in cols: out[c + "_前"] = x[c]
    if x["K57"] != NG or not near: return out
    sg = TS(M.loc[i])[1]; tp = float(M.at[i, "利確"]); dist, p = near[0]
    side = "同じ" if dist <= .06 else "利確が線の手前" if sg * (p - tp) > 0 else "利確が線を越えた先"
    out.update(K57=OK, K57_近い線の種類="1時間足の山谷", K57_近い線の値段=f"{p:.3f}", K57_差pips=str(dist), K57_線の側=side, K57_近い線の全部=" / ".join(f"1時間足の山谷 {q:.3f}" for _, q in near),
               K57_理由=f"利確 {tp:.3f} から {dist}pips に 1時間足の山谷 {p:.3f}({side})。左右5本・持っている全部・越えられていない物(決め57)")
    return out


# ---------------- K20 ----------------
def k20_ids():
    return [i for i in M.id if F6.at[i, "K20"] != "数えない"]


def k20_env():
    F = _load("tr3_f", "step_fr6_cols.py")       # F.env() は約 1 分かかるので、K20 に要る 3 つの表だけ読む
    E = dict(br=rd("step_fr5_brk.csv.gz").set_index("id"), dl=rd("step_dl2_detail.csv.gz").set_index("id"), M=M)
    A = _load("tr3_20", "step_dq2_k20.py").C(); TA = _load("tr3_20t", "step_dq2_k20_tri.py").C()
    patch_int(type(A)); patch_int(type(TA).__mro__[1])
    return F, E, A, TA


def patch_int(cls):
    """決め61: ちょうど 0.001 円の差を小数の誤差で「超えた」にしない(遊び 1e-9。step_dq2_k20 の cands の比べる所だけ替える)。
    差を 0.0001 円に丸めてから比べると 0.00103 円のような本当に超えた物まで「超えない」になる(X6660・X6662・X6663)ので、丸めない。"""
    import inspect, textwrap
    src = textwrap.dedent(inspect.getsource(cls.cands))
    old = "cross = bool((ob > .001).any()); aft = bool((oa > .001).any() or ol > .001)"; assert src.count(old) == 1
    src = src.replace(old, "cross = bool((ob > .001 + 1e-9).any()); aft = bool((oa > .001 + 1e-9).any() or ol > .001 + 1e-9); "
                           "z['k61'] = (cross, aft) != (bool((ob > .001).any()), bool((oa > .001).any() or ol > .001))")
    g = cls.cands.__globals__; ns = {}; exec(src, g, ns); cls.cands = ns["cands"]


def within_n(hit, gap):
    """近い山谷をまとめた数。番号の差が gap 以下なら同じ 1 回(gap=1: 隣り合う 2 本)"""
    return 0 if not len(hit) else 1 + int((np.diff(hit) > gap).sum())


def k20_one(env, i, mine=False):
    F, E, A, TA = env
    x = F6.loc[i]; C = A if x["形"] == "e2" else TA; base = C.scene
    if i not in C.main.index:
        C.main = pd.concat([C.main, pd.DataFrame([dict(id=i, 入る時刻_utc=M.at[i, "入る時刻_utc"], 入る値段=M.at[i, "入る値段"])]).set_index("id", drop=False)])
    s = np.datetime64(E["br"].at[i, "抜けの始まり"][:16], "ns")
    if i in ("R0625", "R2410", "R2444", "X5027"): C.scene = lambda j, t=rd("step_bi_table.csv.gz").set_index("id").at[i, "tf"], u=M.at[i, "向き"] == "買い", s=s: (t, u, s)   # 表に足が無い 4 行(今の答えと本数が合う事を下で確かめる)
    else: C.scene = lambda j, s=s, base=base: (*base(j)[:2], s)
    try: z, m = C.cands(i)
    finally: C.scene = base
    d = C.d; tf, up, born, sign = m["tf"], m["sign"] > 0, m["ref"], m["sign"]
    _o, h, l, _c = d.arr[tf]; y = sign * (h if up else l); tol = .25 * float(d.X["atr"][tf][born - 1])
    if mine:      # 別の書き方: 山谷を自分で取り直し、まとめを 1 本ずつ数える
        piv = [k for k in range(2, born - 2) if all(y[k] >= y[j] for j in (k - 2, k - 1, k + 1, k + 2))]
    else:
        piv = sorted(F_read.pivots(d, tf)[0 if up else 1])
    piv = np.array(piv, int)
    res = {}
    for name, gap in (("今", 0), ("新", 1), ("4本未満", 3)):
        keep = []
        for q in z:
            hit = [k for k in piv[(piv > q["a"]) & (piv < q["b"]) & (piv <= born - 3)] if abs(y[k] - (y[q["a"]] + q["slope"] * (k - q["a"]))) <= tol]
            assert len(hit) == q["within"], ("幅の中の山谷の数が合わない", i, q["a"], q["b"], len(hit), q["within"])
            if mine:
                n, prev = 0, None
                for k in hit:
                    if prev is None or k - prev > gap: n += 1
                    prev = k
            else:
                n = len(hit) if gap == 0 else within_n(np.array(hit), gap)
            if q["touches"] >= 2 or n >= 2: keep.append(q)
        lost = [q for q in keep if q["why_tf"] and q["near"]]; alive = [q for q in keep if not q["why_tf"] and q["depth_tf"] < .3 and q["after_tf"] < .3]
        pts = lambda q: f"{tf} {str(d.end[tf][q['a']])[:16]}@{(d.arr[tf][1 if up else 2])[q['a']]:.3f}→{str(d.end[tf][q['b']])[:16]}@{(d.arr[tf][1 if up else 2])[q['b']]:.3f}"
        res[name] = dict(k61=any(q["k61"] for q in keep), n=len(keep), lost=len([q for q in keep if q["why_tf"]]), near=len(lost), ans=NA if not keep else NG if lost else OK,
                         消=";".join(pts(q) + f"(理由 {q['why_tf']})" for q in lost) or "無し", 残=";".join(pts(q) for q in alive) or "無し")
    return res


def k20_new(i, g):  # K20
    x = F6.loc[i].to_dict(); out = {c: v for c, v in x.items() if c.startswith("K20")}
    out["K20_前"] = x["K20"]
    if g is None: return out
    now, new = g["今"], g["新"]
    m = re.search(r"引ける線 (\d+) 本、消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", x["K20_理由"])
    assert now["ans"] == x["K20"] and m, ("今の表が作れない", i, x["K20"], x["K20_理由"], now)
    was = tuple(map(int, m.groups()))
    if (new["n"], new["lost"], new["near"]) == was: return out
    out["K20"] = new["ans"]
    out["K20_理由"] = (f"数えた結果: 引ける線 {new['n']} 本、消えた線 {new['lost']} 本のうち入る値段のそば {new['near']} 本(隣り合う 2 本の足の山谷は 1 回の触れと数える。決め58。前は {was[0]}・{was[1]}・{was[2]})")
    if new["k61"] and (new["lost"], new["near"]) != was[1:]: out["K20_理由"] += "。終値と線の差がちょうど 0.001 円の時は超えたにしない(決め61)"
    out["K20_消えた線"] = new["消"] if new["ans"] == NG else ""; out["K20_残った線"] = new["残"] if new["ans"] == NG else ""
    return out


F_read = None


def k20_setup():
    global F_read
    env = k20_env(); F_read = _load("tr3_rd", "step_dq2_k20.py").read; return env


def make(kind, sec, mine=False):
    name = ("chk_" if mine else "") + kind
    if kind == "k23":
        ids = k23_ids(); p = W / f"{name}.pkl"
        if p.exists() and len(pickle.loads(p.read_bytes())) == len(ids): return print(name, "済", len(ids))
        K, E = k23_env(); run(name, ids, lambda i: k23_one(K, E, E.d, i, mine), sec)
    elif kind == "k57":
        K, d = k57_env(); run(name, k57_ids(), lambda i: k57_one(K, d, i, mine), sec)
    else:
        env = k20_setup(); run(name, k20_ids(), lambda i: k20_one(env, i, mine), sec)


def get(name):
    return pickle.loads((W / f"{name}.pkl").read_bytes())


def build():
    a, b, c = get("k23"), get("k57"), get("k20")
    assert set(a) >= set(k23_ids()) and set(b) >= set(k57_ids()) and set(c) >= set(k20_ids())
    rows = []
    for i in M.id:
        o = dict(id=i, 形=M.at[i, "形"], 組_合わせ=M.at[i, "組_合わせ"])
        o.update(hidden(i, k23_new, i, a.get(i))); o.update(hidden(i, k57_new, i, b.get(i))); o.update(hidden(i, k20_new, i, c.get(i)))
        rows.append(o)
    return pd.DataFrame(rows).fillna("")


def write():
    X = build()
    head = ("# 実験・観測専用 / 売買未使用。手順TR3。決め56(K23 割れた帯は近い線に入れない・三角の抜けで入る形も役割の帯)・57(K57 1時間足の山谷)・58(K20 隣り合う2本の山谷は1回)。"
            "_前 は K23=step_tr_k23k22 の K23_新、K57=step_tr_k57、K20=step_fr6_cols。最後の20も同じ決まりで計算。作り方 code/step_tr3_cols.py。勝ち負けは無い。\n")
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    for k, new, old in (("K23", "K23_新", "K23_前"), ("K57", "K57", "K57_前"), ("K20", "K20", "K20_前")):
        src = {"K23": TR.K23_新, "K57": TK.K57, "K20": F6.K20}[k].reindex(X.id).values
        ch = X[(X[new] != src) & ~X.id.isin(EX)]       # 数は最後の20を除いて出す
        print(k, "替わる", len(ch), "主", int((ch.組_合わせ == "主").sum()), (ch[old] + "→" + ch[new]).value_counts().to_dict(), "組", ch.組_合わせ.value_counts().to_dict(), "形", ch.形.value_counts().to_dict())


def compare(kind):
    a, b = get(kind), get("chk_" + kind)
    if kind == "k23":
        bad = [i for i in b if (a[i]["band"] or {}).get("broke") != (b[i]["band"] or {}).get("broke")]
    elif kind == "k57":
        bad = [i for i in b if a[i] != b[i]]
    else:
        bad = [i for i in b if a[i]["新"] != b[i]["新"]]
    print("別の書き方", kind, len(b), "行 違う", len(bad), shown(bad))


def cut(sec):
    """40 行と最後の20の行で、入る時刻より後の足を消して作り直す。"""
    X = rd(OUT.name).set_index("id")
    rng = np.random.RandomState(58)
    def pick(ids, changed, n):
        ch = [i for i in ids if changed(i)]; un = [i for i in ids if not changed(i)]
        a = min(len(ch), n // 2 + 1); return list(rng.choice(ch, a, replace=False)) + list(rng.choice(un, n - a, replace=False))
    sets = dict(k23=pick(k23_ids(), lambda i: "56" in X.at[i, "K23_決め"] or "61" in X.at[i, "K23_決め"], 14), k57=pick(k57_ids(), lambda i: X.at[i, "K57"] != NG, 13), k20=pick(k20_ids(), lambda i: X.at[i, "K20"] != X.at[i, "K20_前"] or "決め58" in X.at[i, "K20_理由"] or "決め61" in X.at[i, "K20_理由"], 13))
    for k, ids in (("k23", k23_ids()), ("k57", k57_ids()), ("k20", k20_ids())): sets[k] += [i for i in ids if i in EX and i not in sets[k]]      # 最後の20は全部
    p = W / "cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [(k, i) for k, v in sets.items() for i in v if (k, i) not in done]
    if not todo:
        print("後の足を消した", len(done), "行 違う", shown([k[1] for k, v in done.items() if v])); return
    kind = todo[0][0]; ids = [i for k, i in todo if k == kind]
    if kind == "k57":
        K, d = k57_env()
        for i in ids:
            if time.time() - T0 > sec: break
            T = TS(M.loc[i])[0]; end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}; arr = {t: tuple(v[:len(end[t])] for v in d.arr[t]) for t in d.arr}
            done[kind, i] = k57_one(K, K.read.D(arr, end, d.X["atr"]), i) != k57_one(K, d, i)
    else:
        if kind == "k23": K, E = k23_env(); read = E.AU.read; m1 = E.AU.S.load(E.AU.CACHE)[0]
        else: env = k20_setup(); F, E, A, TA = env; S = _load("tr3_src", "step_au_table.py"); read = S.read; m1 = S.S.load(S.CACHE)[0]
        assert str(m1.t.max()) < "2024-02-01"
        for i in ids:
            if time.time() - T0 > sec: break
            T = pd.Timestamp(M.at[i, "入る時刻_utc"][:16]); d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
            if kind == "k23":
                done[kind, i] = str(k23_one(K, E, E.d, i)) != str(k23_one(K, E, d2, i))
            else:
                full = k20_one(env, i)
                keep = (A.d, A.J, A.b, TA.d, TA.J, TA.b)
                Light = _load("tr3_l", "step_dq2_k20.py").Light; J2 = Light(d2)
                for C in (A, TA): C.d, C.J, C.b = d2, J2, J2.b5
                try: got = k20_one(env, i)
                finally: A.d, A.J, A.b, TA.d, TA.J, TA.b = keep
                done[kind, i] = str(full) != str(got)
            p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("後の足を消した", len(done), "/", sum(map(len, sets.values())), "違う", shown([k[1] for k, v in done.items() if v]))


if __name__ == "__main__":
    a = sys.argv
    if a[1] in ("k23", "k57", "k20"): make(a[1], float(a[2]))
    elif a[1] == "check": make(a[2], float(a[3]), True)
    elif a[1] == "compare": compare(a[2])
    elif a[1] == "write": write()
    elif a[1] == "cut": cut(float(a[2]))
