"""実験。観測専用 / 売買未使用。手順TR5(決め70): K23 の「役割の帯」を K36 が ○ と判定した帯(1時間足・4時間足)そのものにする。
帯は step_gb4.py が使う K36All をそのまま呼んで取る(帯の作り方・抜け・止まり・割れは K23 で持たない)。4 条件・near・場面の線・c / c_cf の扱いは step_tr3_cols と同じ部品。
勝ち負けは読まない。入る時刻より後の足は使わない。
python -B step_tr5_k23.py bands 秒 | four 秒 | write | check 秒 | compare | cut 秒 | pics     控え: scratchpad/tr5/"""
import builtins, gzip, importlib.util, pickle, re, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/tr5")
OUT = TAB / "step_tr5_k23.csv.gz"; PICS = ROOT / "docs/research/v7_scenes/step_tr5"
OK, NG, NA = "○", "×", "対象外"
T0 = time.time()
import numpy as np, pandas as pd
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def rd(n):
    return pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


M = rd("step_dw7_main.csv.gz").set_index("id", drop=False); assert len(M) == 2892 and M["入る時刻_utc"].max() < "2024-02-01"
TR = rd("step_tr_k23k22.csv.gz").set_index("id"); T3 = rd("step_tr3_cols.csv.gz").set_index("id"); GB = rd("step_gb4_cols.csv.gz").set_index("id")
USED = [("step_dw7_main", ["形", "向き", "組_合わせ", "入る時刻_utc", "入る値段"]), ("step_gb4_cols", ["K36_新", "K36_帯の足", "K36_帯の下端", "K36_帯の上端", "K36_○の帯の本数"]),
        ("step_tr3_cols", ["K23_新", "K23_場面の線", "K23_場面の線の足", "K23_場面の条件数_新"]), ("step_tr_k23k22", ["K23_新", "K23_理由"])]


def TS(i):
    r = M.loc[i]; return np.datetime64(r["入る時刻_utc"][:16], "ns"), 1 if r["向き"] == "買い" else -1, float(r["入る値段"])


def run(name, ids, fn, sec, every=20):
    W.mkdir(parents=True, exist_ok=True); p = W / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; k = 0
    for i in ids:
        if i in done: continue
        if time.time() - T0 > sec: break
        done[i] = fn(i); k += 1
        if k % every == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print(name, len(done), "/", len(ids), f"{time.time() - T0:.0f}秒")
    return done


def get(n):
    return pickle.loads((W / f"{n}.pkl").read_bytes())


# ---------------- 役割の帯 = K36 が ○ の帯(step_gb4 の部品) ----------------
def k36_env():
    """step_gb4.load_gb2 で K36All を読み込む。替えるのは、返り値に ○ の帯の全部(足・下・上・抜けた時刻)を足す 1 か所だけ。"""
    G4 = _load("tr5gb4", "step_gb4.py")
    old = 'ok=[(r["tf"], round(r["lo"], 3), round(r["hi"], 3)) for r in oks], n_band='
    new = 'ok_full=[(r["tf"], float(r["lo"]), float(r["hi"]), r["brk_t"]) for r in oks], ' + old

    def comp(src, fn, mode):
        assert src.count(old) == 1; return builtins.compile(src.replace(old, new), fn, mode)
    G4.compile = comp
    m = G4.load_gb2(G4.ROLEF, str(G4.W3 / "x.gz")); N = m._load("tr5ea", "step_ea_k36.py"); calls = m.k36_wrap(N); KA = m.K36All(N)
    return m, N, KA


def bands_one(KA, d, i):
    r = M.loc[i]; k = KA.one(d, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"]))
    return dict(turn=k["K36_turn"], bands=k.get("ok_full", []))


def check_gb(i, b):
    """K36 の表と同じ帯か(違えば止まる)。"""
    g = GB.loc[i]
    assert (b["turn"] == OK) == (g["K36_新"] == OK) == bool(b["bands"]), ("K36 と違う", i, b["turn"], g["K36_新"], len(b["bands"]))
    if b["bands"]:
        tf, lo, hi, _t = b["bands"][0]
        assert (tf, f"{round(lo, 3):.3f}", f"{round(hi, 3):.3f}", str(len(b["bands"]))) == (g["K36_帯の足"], g["K36_帯の下端"], g["K36_帯の上端"], g["K36_○の帯の本数"]), ("代表か本数が K36 と違う", i, b["bands"][:2])


# ---------------- 4 条件(step_tr3_cols と同じ部品) ----------------
def four_env():
    K = _load("tr5tr", "step_tr_k23k22.py"); return K, K.Env()


def line4(E, d, T, tf, px, lt, sg, stf):
    """-> (4 条件の ○× の並び, 数)。条件1 は左右 5 本(決め19)。"""
    B5 = E.B5
    c = B5.count5(d, T, tf, px, lt, sg, stf or tf)[0]; n = int(c["n_1_k05"]); f2, f5 = E.f1(d, T, tf, float(px), 2), E.f1(d, T, tf, float(px), 5)
    c2 = int(c["stops_both1_k05"]) >= 3; c3 = bool(B5.I.score4(d, T, tf, float(px))["f"][2]); c4 = n - f2 - c2 - c3
    assert c4 in (0, 1), ("条件の数が合わない", n, f2, c2, c3)
    bits = (bool(f5), c2, c3, bool(c4)); return "".join(OK if x else NG for x in bits), sum(bits)


def four_one(E, d, i, bands):
    T, sg, price = TS(i); r = M.loc[i]; out = dict(a=None, d=[]); stf = None
    if r["形"] == "e2":
        rec = E.recs[i]
        if rec["k23_tf"]:
            stf = rec["k23_tf"]; px = float(rec["k23_px"])
            out["a"] = dict(px=round(px, 4), tf=stf, bits=line4(E, d, T, stf, px, np.datetime64(rec["k23_line_t"], "ns"), sg, stf))
    A1 = float(E.B5.N.read.atr_i(d, "H1", d.n_at("H1", T) - 1 - d.off.get("H1", 0)))
    for tf, lo0, hi0, brk in bands:
        assert np.datetime64(brk, "ns") <= T
        lo, hi = round(lo0, 3), round(hi0, 3); mid = round((lo + hi) / 2, 4); edge = max(lo - price, price - hi, 0.0)
        out["d"].append(dict(tf=tf, lo=lo, hi=hi, brk=brk, mid=mid, bits=line4(E, d, T, tf, mid, None, sg, stf), atr=round(edge / A1, 3), near=bool(edge <= A1 + 1e-9)))
    return out


def flat_of(i):
    """三角の平らな辺の 4 条件(step_tr3_cols と同じ: 前の表の答えから。平らな辺が ○ の行は無い)。"""
    sh = M.at[i, "形"]
    if sh == "c_cf": return NG if "平らな辺の4条件=×" in TR.at[i, "K23_理由"] else ""
    if sh == "c": return NG if TR.at[i, "K23_新"] == NG else ""
    return ""


def answer(sh, flat, a, bands):  # K23
    near = any(b["near"] for b in bands); full = any(b["near"] and b["bits"][1] == 4 for b in bands)
    if sh == "e2":
        an = None if a is None else a["bits"][1]
        return NA if an is None and not near else OK if an == 4 or full else NG
    return OK if flat == OK or full else NG if flat or near else NA


TFJ = dict(H1="1時間足", H4="4時間足", M15="15分足", M5="5分足")


def reason(i, flat, a, bands):
    sh = M.at[i, "形"]; p = []
    if sh == "e2": p.append(f"場面の線 {a['px']}({TFJ[a['tf']]})は 4 条件中 {a['bits'][1]}" if a else "場面の水平の線は無い")
    else: p.append("平らな辺は 4 条件がそろわない" if flat else "抜けた辺は平らでない")
    if not bands: p.append("役割が変わった帯は無い(K36 と同じ)")
    else:
        t = lambda b: f"{b['lo']:.3f}〜{b['hi']:.3f}({TFJ[b['tf']]})"
        b = bands[0]
        p.append(f"役割が変わった帯 {t(b)}は 4 条件中 {b['bits'][1]}。" + ("近い" if b["near"] else "遠いので数えない") + (f"(○ の帯は {len(bands)} 本)" if len(bands) > 1 else ""))
        other = [x for x in bands[1:] if x["near"] and x["bits"][1] == 4]
        if other and not (b["near"] and b["bits"][1] == 4): p.append(f"別の帯 {t(other[0])}は近くて 4 条件がそろう")
    return "。".join(p) + "。"


def build():
    bands, four = get("bands"), get("four"); rows = []
    for i in M.id:
        check_gb(i, bands[i]); g = four[i]; a, ds = g["a"], g["d"]; assert len(ds) == len(bands[i]["bands"])
        sh = M.at[i, "形"]; flat = flat_of(i); x = T3.loc[i]
        if a:      # 場面の線は step_tr3_cols の値と同じはず
            assert (a["tf"], str(a["bits"][1])) == (x["K23_場面の線の足"], x["K23_場面の条件数_新"]) and abs(a["px"] - float(x["K23_場面の線"])) < 6e-5, ("場面の線が前の表と違う", i, a, x["K23_場面の線"])
        else: assert x["K23_場面の条件数_新"] == "", ("前の表には場面の線がある", i)
        o = dict(id=i, 形=sh, 組_合わせ=M.at[i, "組_合わせ"], K23=answer(sh, flat, a, ds), K23_理由=reason(i, flat, a, ds), K23_前=x["K23_新"])
        o.update(場面の線_値段="" if not a else a["px"], 場面の線_足="" if not a else a["tf"])
        for k in range(4): o[f"場面の線_条件{k + 1}"] = "" if not a else a["bits"][0][k]
        o["場面の線_条件数"] = "" if not a else a["bits"][1]
        b = ds[0] if ds else None
        o.update(役割の帯_下="" if not b else f"{b['lo']:.3f}", 役割の帯_上="" if not b else f"{b['hi']:.3f}", 役割の帯_足="" if not b else b["tf"])
        for k in range(4): o[f"役割の帯_条件{k + 1}"] = "" if not b else b["bits"][0][k]
        o.update(役割の帯_条件数="" if not b else b["bits"][1], 役割の帯_距離ATR_端="" if not b else b["atr"], 役割の帯_近い="" if not b else (OK if b["near"] else NG), 役割の帯_抜けた時刻="" if not b else b["brk"],
                 **{"K23_○の帯の本数": len(ds)})
        o["K23_役割の帯_全部"] = " / ".join(f"{x_['tf']} {x_['lo']:.3f}〜{x_['hi']:.3f} 抜け{x_['brk']} 条件{x_['bits'][0]} 近い={OK if x_['near'] else NG}" for x_ in ds)
        rows.append(o)
    return pd.DataFrame(rows)


def write():
    import step_marks as SM
    X = build()
    head = (SM.write_head(TAB, USED) + " / 実験・観測専用 / 売買未使用。手順TR5(決め70: K23 の役割の帯 = K36 が ○ の帯の全部。代表は K36 の代表)。K23_前=step_tr3_cols の K23_新。勝ち負けは無い。作り方 code/step_tr5_k23.py。\n")
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    ch = X[X.K23 != X.K23_前]
    print("行", len(X), "帯のある行", int((X["K23_○の帯の本数"] > 0).sum()), "K36○", int((GB.K36_新 == OK).sum()), "答え", X.K23.value_counts().to_dict())
    print("替わる", len(ch), (ch.K23_前 + "→" + ch.K23).value_counts().to_dict(), "組", ch.組_合わせ.value_counts().to_dict(), "形", ch.形.value_counts().to_dict())


# ---------------- 別の書き方(別の係の 4 条件 step_kt_blind_line を使う) ----------------
def check(sec):
    Q = _load("tr5bl", "step_kt_blind_line.py")
    p = W / "blB.pkl"; W.mkdir(exist_ok=True)
    if p.exists(): B = pickle.loads(p.read_bytes())
    else:
        B = Q.build(Q.load_m1()); p.write_bytes(pickle.dumps({k: v.__dict__ for k, v in B.items()})); B = None
    if B is None: B = pickle.loads(p.read_bytes())
    out = {}
    for k, v in B.items():
        o = object.__new__(Q.Bars); o.__dict__.update(v); out[k] = o
    four = get("four"); bands = get("bands"); recs = get("recs")

    def one(i):
        T, sg, price = TS(i); a = four[i]["a"]; stf = None; res = dict(a=None, d=[])
        if a:
            stf = a["tf"]; rec = recs[i]
            n, bits = Q.four(out, stf, float(rec["k23_px"]), T, np.datetime64(rec["k23_line_t"], "ns"), stf, c1k=5)
            res["a"] = ("".join(OK if c == "1" else NG for c in bits), n)
        for tf, lo, hi, _brk in bands[i]["bands"]:
            (n, bits), zl, zh = Q.dn_of(out, (lo, hi, tf), T, stf)
            res["d"].append((("".join(OK if c == "1" else NG for c in bits), n), bool(Q.near_band(out, zl, zh, price, T))))
        return res
    ids = [i for i in M.id if four[i]["a"] or bands[i]["bands"]]
    run("chk", ids, one, sec)


def compare():
    four, chk = get("four"), get("chk"); na = nd = 0; bad_a = []; bad_d = []; bad_ans = []
    for i, c in chk.items():
        g = four[i]
        if g["a"]:
            na += 1
            if g["a"]["bits"] != c["a"]: bad_a.append((i, g["a"]["bits"], c["a"]))
        for b, (bits, near) in zip(g["d"], c["d"]):
            nd += 1
            if b["bits"] != bits or b["near"] != near: bad_d.append((i, b["tf"], b["bits"], b["near"], bits, near))
        a = None if c["a"] is None else dict(bits=c["a"]); ds = [dict(bits=bits, near=near) for bits, near in c["d"]]
        if answer(M.at[i, "形"], flat_of(i), a, ds) != answer(M.at[i, "形"], flat_of(i), g["a"], g["d"]): bad_ans.append(i)
    print("別の書き方: 場面の線", na, "違う", len(bad_a), bad_a[:6], "| 帯", nd, "違う", len(bad_d), bad_d[:6], "| 答えが違う行", len(bad_ans), bad_ans[:10])


# ---------------- 入る時刻より後の足を替える試し ----------------
def cut_ids():
    X = rd(OUT.name); rs = np.random.RandomState(70)
    has = list(X.id[X["K23_○の帯の本数"] != "0"]); no = list(X.id[X["K23_○の帯の本数"] == "0"])
    ch = list(X.id[X.K23 != X.K23_前]); a = list(rs.choice(has, 20, replace=False)); b = list(rs.choice([i for i in no if i not in a], 20, replace=False))
    return [str(i) for i in a + b]


def changed_d(read, m1, i):
    """入る時刻以後の分足の値段を +3 円に替えて作り直した足。"""
    Ts = pd.Timestamp(M.at[i, "入る時刻_utc"][:16]); m2 = m1.copy(); after = m2.t >= Ts
    cols = [c for c in m2.columns if re.match(r"(Bid|Ask)(Open|High|Low|Close)$", c)]; assert len(cols) >= 4 and after.any(); m2.loc[after, cols] += 3.0
    return read.prep(read.v5.C(m2, Ts))


def cutbands(sec):
    m, N, KA = k36_env(); m1, _c, d = N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    run("cutb", cut_ids(), lambda i: bands_one(KA, changed_d(m.read, m1, i), i), sec, 1)


def cutfour(sec):
    K, E = four_env(); S = _load("tr5au", "step_au_table.py"); m1 = S.S.load(S.CACHE)[0]; assert str(m1.t.max()) < "2024-02-01"
    cb = get("cutb")
    run("cutf", cut_ids(), lambda i: four_one(E, changed_d(S.read, m1, i), i, cb[i]["bands"]), sec, 1)


def cutcompare():
    b, f, cb, cf = get("bands"), get("four"), get("cutb"), get("cutf"); ids = cut_ids()
    bad = [i for i in ids if str(b[i]) != str(cb[i]) or str(f[i]) != str(cf[i])]
    print("後の足を替えた", len(cf), "/", len(ids), "行(帯がある行", sum(bool(b[i]["bands"]) for i in ids), ")違い", len(bad), bad)


# ---------------- 絵(替わった行から 12 場面。最後の 20 は使わない) ----------------
def last20():
    line = (HERE / "FINAL32.md").read_text().split("最後の 20")[1].split("\n")[0]
    s = {x.replace("_cf", "") for x in re.findall(r"(?:BL|R|X)\d{4}(?:_cf)?", line)}; assert len(s) == 20; return s


def pick():
    X = rd(OUT.name); ban = last20(); ch = X[(X.K23 != X.K23_前) & ~X.id.str.replace("_cf", "").isin(ban)]
    rs = np.random.RandomState(71); got = []
    for a, b, n in ((NG, OK, 2), (OK, NG, 3), (NA, NG, 3), (NG, NA, 4)):
        pool = ch[(ch.K23_前 == a) & (ch.K23 == b)]
        order = list(pool.id[pool.組_合わせ == "主"]); rest = list(pool.id[pool.組_合わせ != "主"]); rs.shuffle(order); rs.shuffle(rest)
        seen = []
        for i in order + rest:      # 同じ帯の場面が並ばないように、入る日が違う物を先に取る
            day = M.at[i, "入る時刻_utc"][:10]
            if day not in [M.at[j, "入る時刻_utc"][:10] for j in seen + got]: seen.append(i)
            if len(seen) == n: break
        seen += [i for i in order + rest if i not in seen][:n - len(seen)]      # 足りない時は同じ日でも取る
        assert len(seen) == n, (a, b, len(seen)); got += seen
    return got


def panel(ax, d, i, X, PG, plt):
    x = X.loc[i]; r = M.loc[i]; T, sg, price = TS(i); old = T3.loc[i]
    stop, tp = float(r["損切り"]), float(r["利確"])
    if x.役割の帯_下: band, tf, col, lab = (float(x.役割の帯_下), float(x.役割の帯_上)), x.役割の帯_足, "#f1c40f", "役割が変わった帯(K36 が ○)"
    elif old.K23_帯下: band, tf, col, lab = (float(old.K23_帯下), float(old.K23_帯上)), old.K23_役割の線の足, "#999999", "前に使っていた帯(K36 は ○ でない)"
    else: band, tf, col, lab = None, x.場面の線_足 or "H1", None, ""
    if tf == "M5": tf = "M15"
    n = d.n_at(tf, T); first = max(0, n - 130); o, h, l, c = (v[first:n] for v in d.arr[tf]); k = np.arange(len(c))
    cc = np.where(c >= o, "#1e8449", "#c0392b")
    ax.vlines(k, l, h, color=cc, lw=.7); ax.vlines(k, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=cc, lw=3)
    if band:
        ax.axhspan(*band, color=col, alpha=.3); ax.text(0, band[1], f"{lab} {band[0]:.3f}〜{band[1]:.3f}", va="bottom", fontsize=9)
    ys = [l.min(), h.max()]
    if x.場面の線_値段:
        v = float(x.場面の線_値段); ax.axhline(v, color="#2471a3", ls="--", lw=1.2); ax.text(0, v, f"場面の線 {v:.3f}", color="#2471a3", va="top", fontsize=9); ys.append(v)
    ax.axhline(price, color="black", lw=.8, ls=":"); ax.text(len(k) + 1, price, f"入る値段\n{price:.3f}", va="center", fontsize=9)
    if band: ys += list(band)
    pad = (max(ys) - min(ys)) * .04; lo_y, hi_y = min(ys) - pad, max(ys) + pad * 9
    for yen in range(int(np.floor(lo_y)), int(np.ceil(hi_y)) + 1):
        if lo_y < yen < hi_y: ax.axhline(yen, color="#7d3c98", lw=.7, alpha=.5); ax.text(len(k) * .55, yen, f"{yen} 円", color="#7d3c98", fontsize=8, va="bottom")
    ax.set_ylim(lo_y, hi_y); ax.set_xlim(-2, len(k) * 1.14)
    names = ("上の足で引ける", "止め3回", "キリ番20pips内", "抜け3回未満")
    line = lambda head, q: f"{head}: " + " ".join(f"{nm}{x[f'{q}_条件{j + 1}']}" for j, nm in enumerate(names)) + f" → {x[f'{q}_条件数']}/4"
    txt = []
    if x.場面の線_値段: txt.append(line("場面の線", "場面の線"))
    if x.役割の帯_下: txt.append(line("役割の帯", "役割の帯") + ("・近い" if x.役割の帯_近い == OK else "・遠い"))
    elif M.at[i, "形"] == "e2": txt.append("役割の帯: 無し(K36 と同じ)")
    else: txt.append("役割の帯: 無し(K36 と同じ)。" + ("平らな辺は4条件がそろわない" if flat_of(i) else "抜けた辺は平らでない"))
    ax.text(.01, .99, "\n".join(txt), transform=ax.transAxes, va="top", fontsize=9, bbox=dict(fc="white", alpha=.85, ec="#bbbbbb"))
    ax.set_title(f"{i} {r['向き']}  K23 {x.K23_前}→{x.K23}\n{PG.headline(sg, price, stop, tp)}", fontsize=11, loc="left")
    jst = lambda t: str(t + np.timedelta64(9, "h"))[5:16].replace("T", " ")
    ticks = np.linspace(0, len(k) - 1, 5).astype(int); ax.set_xticks(ticks); ax.set_xticklabels([jst(d.end[tf][first + q]) for q in ticks], fontsize=8)
    ax.set_xlabel(f"{TFJ[tf]}。右端=入る時 {jst(T)}(日本時間)", fontsize=9)


def pics():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import picture_gate as PG
    plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
    X = rd(OUT.name).set_index("id", drop=False); K, E = four_env(); d = E.d; ids = pick(); PICS.mkdir(parents=True, exist_ok=True)
    for num in (1, 2):
        p = PICS / f"TR5_{num:02d}.png"; assert not p.exists(), p
        fig, axes = plt.subplots(3, 2, figsize=(16, 15))
        for ax, i in zip(axes.ravel(), ids[(num - 1) * 6:num * 6]): panel(ax, d, i, X, PG, plt)
        fig.suptitle(f"TR5_{num:02d} K23 の役割の帯を「K36 が ○ の帯」にして答えが替わった場面(緑=上げ・赤=下げ、時刻は日本時間)", fontsize=13)
        fig.tight_layout(); fig.savefig(p, dpi=80); plt.close(fig); print(p.name, p.stat().st_size, ids[(num - 1) * 6:num * 6])


if __name__ == "__main__":
    a = sys.argv[1:]; sec = float(a[1]) if len(a) > 1 else 45
    if a[0] == "bands":
        p = W / "bands.pkl"
        m, N, KA = k36_env(); d = N.M.A3.A.load()[2]
        run("bands", list(M.id), lambda i: bands_one(KA, d, i), sec)
    elif a[0] == "four":
        K, E = four_env(); W.mkdir(exist_ok=True); (W / "recs.pkl").write_bytes(pickle.dumps(dict(E.recs))); bands = get("bands"); assert len(bands) == len(M)
        run("four", list(M.id), lambda i: four_one(E, E.d, i, bands[i]["bands"]), sec)
    elif a[0] == "write": write()
    elif a[0] == "check": check(sec)
    elif a[0] == "compare": compare()
    elif a[0] == "cutbands": cutbands(sec)
    elif a[0] == "cutfour": cutfour(sec)
    elif a[0] == "cutcompare": cutcompare()
    elif a[0] == "pics": pics()
