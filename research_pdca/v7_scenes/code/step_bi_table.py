"""実験。観測専用 / READY通知不可 / 売買未使用。手順BI: req45 の抜け(K13 K14 K20 K22 K25 K30 K31 K38 K40 K42 K45 K53)を列にする。
行は消さない・止める条件は足さない・前の列は変えない・勝ち負けは計算しない。その行の時刻までに閉じた足だけ。
python -B step_bi_table.py part DIR i n  -> DIR/p{i}.pkl
python -B step_bi_table.py merge DIR n   -> tables/step_bi_table.csv.gz と step_bi_counts.csv
python -B step_bi_table.py cut DIR i n   -> 30行の i 番目の分け: 時刻より後の1分足を消して作り直し、同じか
python -B step_bi_table.py src           -> 写した値(入る値段・利確 t7・線の抜けた時刻)が場面の時刻より前か"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("v7biF", HERE / "code/step_bf_check.py")
S, read, np, pd, M, I, C = F.S, F.read, F.np, F.pd, F.M, F.I, F.C
BH = _load("v7bibh", HERE / "code/step_bh_table.py")
MI = _load("v7bimissing", HERE.parent / "missing_items/code/items.py")
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"          # 1分足の控え(読むだけ)
OK, NG, NA, UNK = "○", "×", "対象外", "決まらない"
EPS = 1e-9
TF6 = (("w", "W"), ("d", "D"), ("h4", "H4"), ("h1", "H1"), ("m15", "M15"), ("m5", "M5"))
PIP = 0.01
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BI。右の列は記録で、止める条件ではない。勝ち負けは計算していない。\n"
        "# 列の意味と AI の仮は notes/step_bi.md。\n")
PAT_DIR = {"二つの底": 1, "逆三尊": 1, "上昇フラッグ": 1, "下降ウェッジ": 1, "上昇三角": 1,
           "二つの山": -1, "三尊": -1, "下降フラッグ": -1, "上昇ウェッジ": -1, "下降三角": -1}     # AIの仮(教科書の向き)。対称三角は向き無し


def yn(b):
    return OK if b else NG


def setup(d, r):
    """items45.one と同じ作りで x(場面の足)と xl(行の線)を作る。項目の関数はまとめて呼ばない。"""
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1; R = read.read_data(d, T)
    g = F.context.targets[r["src"]][(r["time_utc"], r["side"])]
    order = M.ranked(d, T, g, sg, M.RANK)
    now_row, now_e = M.slant_entry(R, order, sg)
    base_row = now_row if now_e is not None else M.ranked(d, T, g, sg, {"2": 0, "3": 0, "4": 1, "1": 2})[0]
    tf = base_row.tf if base_row.tf in ("M15", "M5") else "M15"
    x = dict(R=R, d=d, tf=tf, sg=sg); rep = order[0]
    e, word, line_tf = M.row_line(d, T, rep, sg)
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    return dict(T=T, sg=sg, R=R, tf=tf, x=x, xl=xl, rep=rep, line_tf=line_tf, e=e)


# ---------------- K13・K14 ----------------
def swings(d, T, tf):
    n = d.n_at(tf, T); H, L = read.pivots(d, tf)
    return sorted(q for q in H if q + read.WING[tf] <= n - 1)[-2:], sorted(q for q in L if q + read.WING[tf] <= n - 1)[-2:]


def k13(d, T, tf):  # K13
    H, L = swings(d, T, tf)
    if len(H) < 2 or len(L) < 2: return UNK, ""
    s, broke = read.shape_info(d, T, tf); h, l = d.arr[tf][1], d.arr[tf][2]
    word = "上げ" if s > 0 else "下げ" if s < 0 else UNK if broke else "レンジ"
    return word, f"山{h[H[0]]:.3f}>{h[H[1]]:.3f} 谷{l[L[0]]:.3f}>{l[L[1]]:.3f}"


def pull_tf(d, T, tf, sg):
    """押し安値(sg=+1)/戻り高値(-1): 前の山を超えた一番新しい山と、その前の山の間の一番安い所。read.pull と同じ考え(1分足で山の足の中は見ない=AIの仮)。
    -> (値段, 終値で割ったか) か None"""
    n = d.n_at(tf, T); o, h, l, c = d.arr[tf]
    hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(q for q in read.pivots(d, tf)[0 if sg > 0 else 1] if q + read.WING[tf] <= n - 1 and q >= n - 500)
    got = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + EPS: got = (P[-1], n - 1)
    else:
        for i in range(len(P) - 1, 0, -1):
            p, t = P[i - 1], P[i]
            if hi[t] > hi[p] + EPS and t - p >= 2: got = (p, t); break
    if got is None or got[1] - got[0] < 2: return None
    p, t = got; v = float(lo[p + 1:t].min())
    return sg * v, bool((cl[t + 1:n] < v - EPS).any())


# ---------------- K20 ----------------
def k20_all(d, T, tf, sg, born):
    """どの種類の場面でも: 抜けた足の手前(born。AIの仮。抜けた足そのものは「割れた」に数えない)から3つの窓で、所有者の決まりだけの線と、足した条件で消える数。消さない場合に今の値段に一番近い線。"""
    up = sg > 0; got = {}
    for N in I.v6h.WINDOWS:
        for q in I.owner_lines(d, tf, up, born, N, pairs=True)[1]: got.setdefault((q["a"], q["b"]), q)
    P = list(got.values())
    ok = [q for q in P if q["touches"] >= 2]; spacing = [q for q in P if q["touches"] < 2 and q["within"] >= 2]
    cross = [q for q in ok if q["cross"]]; dead = [q for q in ok if q["dead"]]
    total = len(ok) + len(spacing); lost = len(spacing) + len(cross) + len(dead)
    keep = ""
    if total:
        o, h, l, c = d.arr[tf]; px = h if up else l; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
        val = lambda q: float(px[q["a"]]) + (1 if up else -1) * q["slope"] * (born - q["a"])
        q = min(ok + spacing, key=lambda q: abs(val(q) - now))
        keep = f"{str(d.end[tf][q['a']])[:16]}~{str(d.end[tf][q['b']])[:16]} 今{val(q):.3f}"
    return dict(k20_lines_owner=total, k20_lost_spacing=len(spacing), k20_lost_cross=len(cross), k20_lost_dead=len(dead),
                k20_left=total - lost, k20_no_loss=NA if not total else yn(not lost), k20_keep_line=keep)


# ---------------- K22 ----------------
def k22_all(x):
    R, sg, tf = x["R"], x["sg"], x["tf"]; now = R["close_px"]; near = I.atr_h4(x)
    lv = [q for q in R.get("levels_raw", R["levels"]) if abs(100 * (now - q["px"])) <= near + EPS]
    sl = R["slant"][tf]["upper"] + R["slant"][tf]["lower"]
    nk = [n for n in (R["neck"][tf]["tops"], R["neck"][tf]["bottoms"]) if n["name"] != "なし"]
    found = dict(horizontal=bool(lv), slant=bool(sl), neck=bool(nk),
                 support=any(q["px"] < now for q in lv) or bool(R["slant"][tf]["lower"]),
                 resistance=any(q["px"] > now for q in lv) or bool(R["slant"][tf]["upper"]))
    o = {f"k22_{k}": yn(v) for k, v in found.items()}
    o["k22_found_n"] = sum(found.values())
    return o


# ---------------- K25 ----------------
def k25_all(x):
    R, sg, tf, d = x["R"], x["sg"], x["tf"], x["d"]
    name = R["pattern"][tf]["name"]; out = lambda e: e["state"] not in ("抜けていない", "抜け失敗")
    o = dict(k25a_pattern=name, k25a_state="型なし", k25a_dir=NA)
    got = {s: e for s in ("upper", "lower") for e in R["slant"][tf][s] if e["pat"]}
    if (name in I.CONVERGE or "フラッグ" in name) and len(got) == 2:
        u, l = out(got["upper"]), out(got["lower"])
        o["k25a_state"] = "両方抜け" if u and l else "上に抜け" if u else "下に抜け" if l else "型の中"
        o["k25a_dir"] = yn(out(got["upper" if sg > 0 else "lower"]))
    # b: 名前の型に関係なく、上の線と下の線が1本ずつあり、幅が狭くなっている(左端の75%以下)組の内側か
    U, D = R["slant"][tf]["upper"], R["slant"][tf]["lower"]
    o["k25b_outside"] = NA
    if U and D:
        a, b = U[0]["ln"], D[0]["ln"]; n = d.n_at(tf, np.datetime64(R["T"], "ns")); left = max(a[0], b[0])
        w0 = I.v6h.at(a, left) - I.v6h.at(b, left); wn = I.v6h.at(a, n) - I.v6h.at(b, n)
        if w0 > 0 and wn <= .75 * w0 + EPS:
            inside = wn > 0 and I.v6h.at(b, n) <= R["close_px"] <= I.v6h.at(a, n)
            o["k25b_outside"] = yn(not inside)
    return o


# ---------------- K31・K30 ----------------
def k31_split(x, w, head):
    o = {f"{head}_depth": "", f"{head}_state": ""}
    keys = ("reach50", "in_zone", "past618", "past786")
    if w["dir"] == 0 or not w["ok"]: o[f"{head}_state"] = "波なし"
    elif w["dir"] != x["sg"]: o[f"{head}_state"] = "向きが逆"
    elif I.void_at(x, w, "H4") is not None: o[f"{head}_state"] = "失効(終値で78.6%超)"
    else: o[f"{head}_state"] = "向き合う"
    if w["dir"] != 0 and w["ok"]: o[f"{head}_depth"] = f"{w['depth']:.3f}"
    if o[f"{head}_state"] != "向き合う":
        o.update({f"{head}_{k}": NA for k in keys}); return o
    p = w["depth"]
    o.update({f"{head}_reach50": yn(p >= .5 - EPS), f"{head}_in_zone": yn(.5 - EPS <= p <= .618 + EPS),
              f"{head}_past618": yn(p > .618 + EPS), f"{head}_past786": yn(p > .786 + EPS)})
    return o


def k30_counts(x):
    o = {}
    for head, g in (("k30B", I.axes(x)), ("k30A", dict(I.axes(x), A=I.k31_a(x)[0]))):
        n = sum(v == OK for v in g.values())
        o[f"{head}_n"] = n; o[f"{head}_small_lot"] = "小ロット(2軸)" if n == 2 else ""; o[f"{head}_main"] = yn(n == 3)
    return o


# ---------------- K38 ----------------
def k38_cols(x):
    R, tf = x["R"], x["tf"]; pat = R["pattern"][tf]["name"]; neck = I._neck(x)["name"]; other = I._neck(x, True)["name"]
    name = neck if neck != "なし" else pat if pat in PAT_DIR or pat == "対称三角" else other if other != "なし" else "なし"
    base = name.split("(")[0]; pd_ = PAT_DIR.get(base, 0)
    o = dict(k38_name=name, k38_pattern_dir={1: "上", -1: "下", 0: "向き無し"}[pd_])
    for k, t in (("h4", "H4"), ("h1", "H1")):
        v = R["view"][t]
        o[f"k38_with_flow_{k}"] = NA if not pd_ else UNK if not v else yn(pd_ == v)
    return o


# ---------------- K40 ----------------
def k40_upper(x, xl):
    """帯を上の足の根拠だけにした K40。反転の足の探し方は元の K40(行の線 xl)と同じ。"""
    R, sg, d = x["R"], x["sg"], x["d"]; T = np.datetime64(R["T"], "ns"); w = R["wave"]["H4"]
    fib = [(w["band_lo_px"], w["band_hi_px"])] if w["ok"] and w["dir"] == sg else []
    q = I._role(xl)[0]
    a = fib + ([] if q is None else [(q["px"] - read.Z, q["px"] + read.Z)])
    lines = [float(v["px"]) for v in R["levels_raw"] if v["tf"] == "H4"] + [float(v) for v in read.upper_swings(d, T, "H4")[0]]
    b = fib + [(p - read.Z, p + read.Z) for p in lines]
    bars = I.rev_bars(xl)
    o = {}
    for key, Z in (("k40_up_a", a), ("k40_up_b", b)):
        o[key] = UNK if not Z else yn(any(k["l"] <= hi + EPS and k["h"] >= lo - EPS for *_q, k in bars for lo, hi in Z))
    return o


# ---------------- K42 ----------------
def k42_since(xl, brk):
    d, sg = xl["d"], xl["sg"]; T = np.datetime64(xl["R"]["T"], "ns"); n5 = d.n_at("M5", T)
    i0 = d.n_at("M5", np.datetime64(brk, "ns")) - 1; assert 0 <= i0 < n5
    bars = I._m5(xl, i0, n5)
    o = {}
    for head, B in (("k42_from_break", bars), ("k42_after_break", bars[1:])):
        got = [k for k in B if MI.confirm(k, sg)]
        o[f"{head}_1atr"] = yn(bool(got)); o[f"{head}_2atr"] = yn(any(k["body"] >= 2 for k in got))
    o["k42_max_body_atr"] = round(max([k["body"] for k in bars if k["colour"] == sg], default=0.0), 2)
    return o


# ---------------- K45 ----------------
def k45_cols(x):
    bars = C.bars(x["d"], x["tf"], np.datetime64(x["R"]["T"], "ns")); sg = x["sg"]
    o = dict(k45_wait="", k45_macd_zero=UNK, k45_macd_cross=UNK, k45_macd_hist=UNK, k45_state_verdict=UNK)
    if len(bars) < 140: return o
    ms = MI.market_state(bars); m = MI.macd_votes(MI.indicators(bars), sg)
    o.update(k45_macd_zero=yn(m["ゼロ線の側"]), k45_macd_cross=yn(m["クロスの側"]), k45_macd_hist=yn(m["ヒストグラム変化"]))
    if ms["state"] == "スクイーズ": o["k45_wait"] = "待ち(スクイーズ)"; o["k45_state_verdict"] = "待ち"
    else:
        v = MI.k45(bars, sg)
        o["k45_state_verdict"] = {"yes": OK, "no": NG}.get(v["value"], UNK)
    return o


# ---------------- K53 ----------------
def stops(x, xl, rep, line_px, E, t7_pips):
    """損切りの3つの形。値段の損切り(fib786・右肩)と、終値で抜けたら切る線(水平)。幅と、利確 t7 との倍率。"""
    R, sg, d = x["R"], x["sg"], x["d"]; T = np.datetime64(R["T"], "ns"); w = R["wave"]["H4"]; o = {}

    def put(head, px, why=""):
        if px is None: o.update({f"{head}_px": "", f"{head}_pips": "", f"{head}_rr_t7": "", f"{head}_2x": NA, f"{head}_note": why}); return
        risk = round(100 * sg * (E - px), 1)
        if not risk > 0: o.update({f"{head}_px": round(px, 3), f"{head}_pips": risk, f"{head}_rr_t7": "", f"{head}_2x": NA, f"{head}_note": "入る値段の損切り側に無い"}); return
        rr = t7_pips / risk
        o.update({f"{head}_px": round(px, 3), f"{head}_pips": risk, f"{head}_rr_t7": round(rr, 2), f"{head}_2x": yn(rr >= 2 - EPS), f"{head}_note": why})
    # 3通りの波。s786=流れ全部B(4時間足。前の列のまま) / s786A=4時間足の最後の一区切りA / s786S=場面の足(s["tf"])の流れ
    for head, wv, name in (("s786", w, "4時間足の流れ全部B"), ("s786A", I.wave_a(x), "4時間足の最後の一区切りA"), ("s786S", R["wave"][x["tf"]], f"場面の足{x['tf']}の流れ")):
        if wv["ok"] and wv["dir"] == sg:
            size = sg * (wv["end_px"] - wv["start_px"]); put(head, wv["end_px"] - sg * .786 * size - sg * PIP, f"{name} {wv['start_px']:.3f}→{wv['end_px']:.3f}")
        else: put(head, None, f"{name}が無いか向きが逆")
    n = I._neck(x)
    if n["name"].split("(")[0] in ("三尊", "逆三尊"): put("sshoulder", n["b_px"] - sg * PIP)
    else: put("sshoulder", None, "三尊・逆三尊でない")
    if rep.type == "4":
        a5 = float(d.X["atr"]["M5"][d.n_at("M5", T) - 1])
        put("cline", line_px, "5分足の終値がこの線を越えたら切る(値段の注文は置かない)")
        put("cline03", line_px - sg * .3 * a5, "線から5分足ATRの0.3倍以上、終値で抜けたら切る")
    else:
        put("cline", None, "場面の線が水平でない"); put("cline03", None, "場面の線が水平でない")
    return o


# ---------------- K27 ----------------
def k27_cols(d, s, brk):
    """抜けた足を含まない、それより前に閉じた足だけ(向きは抜けた足が閉じた時刻まで)。N=10・20 は AI の仮。"""
    xl, e, tf, sg, rep = s["xl"], s["e"], s["line_tf"], s["sg"], s["rep"]
    brk = np.datetime64(brk, "ns"); ref = d.n_at(tf, brk - np.timedelta64(5, "m")); h, l = d.arr[tf][1], d.arr[tf][2]
    o = dict(k27_line_tf=tf, k27_brk=str(brk)[:16])
    for N in (10, 20):
        a = float(h[ref - N:ref].max() - l[ref - N:ref].min()); b = float(h[ref - 2 * N:ref - N].max() - l[ref - 2 * N:ref - N].min())
        o[f"k27_squeeze_ratio_{N}"] = round(a / b, 3); o[f"k27_squeeze_{N}"] = yn(a / b < 1)
    _lv, _A, near, other = I.k27_cluster(xl, e, ref)
    if rep.type == "4":                                    # 水平の線は触れた点の番号を持たないので、線を作った山谷(a_t の足の中)を除く
        k = S.pivot_i(d, rep.tf, rep.a_t); end = d.end[rep.tf][k]; start = d.end[rep.tf][k - 1]
        other = [q for q in near if not (start < d.end[tf][q] <= end)]
    o.update(k27_stops_all_n=len(near), k27_stops_other_n=len(other), k27_stops_other=yn(bool(other)))
    o["k27_dir_brk"] = BH.bar_cols(d, brk, sg)["K08_strict_fs"]
    return o


def k27_sum(o):
    """3つのうち何個そろったか。向きは抜けた時の K08_strict_fs(主)と、BH の列そのまま(行の時刻)の2通り。"""
    for N in (10, 20):
        for head, col in (("", "k27_dir_brk"), ("_bhrow", "k27_dir_bhrow")):
            n = sum(v == OK for v in (o[f"k27_squeeze_{N}"], o["k27_stops_other"], o[col]))
            o[f"k27{head}_n{N}"] = n; o[f"K27_strict{head}_{N}"] = yn(n == 3)


def row(d, r):
    s = setup(d, r); T, sg, x, xl, rep = s["T"], s["sg"], s["x"], s["xl"], s["rep"]
    o = dict(id=r["id"], time_utc=r["time_utc"], side=r["side"], tf=s["tf"], rep_type=rep.type)
    for k, tf in TF6: o[f"k13_{k}"], o[f"k13_{k}_swings"] = k13(d, T, tf)
    for k, tf in (("m5", "M5"), ("scene", s["tf"]), ("h4", "H4"), ("d", "D")):
        got = pull_tf(d, T, tf, sg)
        o[f"k14_{k}_px"] = "" if got is None else round(got[0], 3)
        o[f"k14_{k}_held"] = UNK if got is None else yn(not got[1])                   # ○=実体で崩れていない
    o.update(k20_all(d, T, s["tf"], sg, d.n_at(s["tf"], np.datetime64(rep.time_utc, "ns") - np.timedelta64(5, "m")))); o.update(k22_all(x)); o.update(k25_all(x))
    o.update(k31_split(x, x["R"]["wave"]["H4"], "k31B")); o.update(k31_split(x, I.wave_a(x), "k31A"))
    o.update(k30_counts(x)); o.update(k38_cols(x)); o.update(k40_upper(x, xl)); o.update(k42_since(xl, rep.time_utc)); o.update(k45_cols(x))
    o.update(stops(x, xl, rep, float(rep.line_px), float(r["entry"]), float(r["t7_pips"])))
    o.update(k27_cols(d, s, rep.time_utc)); o["K27_orig"] = r["K27"]; o["k27_dir_bhrow"] = r["K08_strict_fs"]; k27_sum(o)
    return o


def base():
    A = F.both(); F.targets_all()
    rd = lambda p, cols: pd.concat([pd.read_csv(TAB / f"{p}_{s}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=cols) for s in ("halfyear", "2y_extra")], ignore_index=True)
    A = A.merge(rd("step_ba", ["id", "entry", "entry_bar_utc"]), on="id", how="left", validate="one_to_one")
    A = A.merge(rd("step_ba3", ["id", "t7_pips", "entry_from_line_pips"]), on="id", how="left", validate="one_to_one")
    bh = pd.read_csv(TAB / "step_bh_table.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "K08_strict_fs"])
    return A.merge(bh, on="id", how="left", validate="one_to_one")


def part(folder, i, n):
    d = F.load(CACHE); A = base(); rows = [row(d, r) for r in A.to_dict("records")[i::n]]
    (Path(folder) / f"p{i}.pkl").write_bytes(pickle.dumps(rows)); print("part", i, len(rows))


def merge(folder, n):
    rows = [x for i in range(n) for x in pickle.loads((Path(folder) / f"p{i}.pkl").read_bytes())]
    order = {v: k for k, v in enumerate(F.both().id)}; rows.sort(key=lambda x: order[x["id"]])
    T = pd.DataFrame(rows); assert len(T) == 9585 and T.id.is_unique
    (TAB / "step_bi_table.csv.gz").write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode("utf-8"), mtime=0))
    skip = ("_swings", "_px", "_pips", "_rr_t7", "_depth", "keep_line", "max_body_atr", "_ratio_10", "_ratio_20", "k27_brk", "_note")
    cols = [c for c in T.columns[5:] if not c.endswith(skip)]
    out = [dict(column=c, value=v if v != "" else "(空)", rows=int(k)) for c in cols for v, k in T[c].astype(str).value_counts().sort_index().items()]
    pd.DataFrame(out).to_csv(TAB / "step_bi_counts.csv", index=False)
    for c in cols: print(c, T[c].astype(str).value_counts().to_dict())


def cut(folder, i, n):
    m1, c = S.load(CACHE); d = read.prep(c); assert str(m1.t.max()) < "2024-02-01"
    A = base(); pick = A.iloc[np.sort(np.random.RandomState(20270107).choice(len(A), 30, replace=False))]
    bad = []
    for r in pick.to_dict("records")[i::n]:
        T = pd.Timestamp(r["time_utc"]); full = row(d, r)
        m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T); got = row(read.prep(c2), r)
        diff = {k: (full[k], got[k]) for k in full if str(full[k]) != str(got[k])}
        if diff: bad.append((r["id"], diff))
    print("分け", i, "確かめた", len(pick.iloc[i::n]), "行。違う行", len(bad), bad[:3])


def src():
    A = base(); T = pd.to_datetime(A.time_utc)
    e = pd.to_datetime(A.entry_bar_utc) + pd.Timedelta("1min")
    F.targets_all()
    late = []
    for r in A.itertuples():
        g = F.context.targets[r.src][(r.time_utc, r.side)]
        if (pd.to_datetime(g.time_utc) > pd.Timestamp(r.time_utc)).any(): late.append(r.id)
    print("入る値段の足が閉じた時刻>場面の時刻:", int((e > T).sum()), "/ 線の抜けた時刻>場面の時刻:", len(late),
          "/ 行の時刻の範囲", A.time_utc.min(), A.time_utc.max())


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(a[2], int(a[3]), int(a[4]))
    elif a[1] == "merge": merge(a[2], int(a[3]))
    elif a[1] == "cut": cut(a[2], int(a[3]), int(a[4]))
    else: src()
