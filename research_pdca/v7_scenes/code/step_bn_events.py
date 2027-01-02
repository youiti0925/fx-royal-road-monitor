"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN(D17・D65): 三角の名前を絵に合わせる列 name_b と、同じ抜けのまとめ(9,585行+三角の終値の抜け397)。
行は消さない。止める条件は足さない。勝ち負けは計算しない・書き出さない(「持っている間 ○×」はその時刻までの足で分かる事だけ)。
python -B step_bn_events.py names / build / cut"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T = _load("v7bnbl", HERE / "code/step_bl_table.py")
A, A3, M, read, np, pd, TAB, gate, S = T.A, T.A3, T.M, T.read, T.np, T.pd, T.TAB, T.gate, T.S
BB = _load("v7bnbb", HERE / "code/step_bb_royal_table.py")
BAND = .25                                   # 線の帯(5分足ATRの倍数)。名前の「平ら」は線の足のATR。AIの仮
WINDOWS = (15, 30, 60)                       # 同じ出来事にまとめる分。主は30。AIの仮
TFRANK = dict(W=0, D=1, H4=2, H1=3, M15=4, M5=5)
EPS = 1e-9


def read_tab(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def write(df, name, head):
    (TAB / name).write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。" + head + " 勝ち負けは計算していない。決め方 ../notes/step_bn.md\n" + df.to_csv(index=False)).encode(), mtime=0))


# ---------------- 1. name_b ----------------
def name_b(d, r):
    """線の2点の値段の差が、その足(見つけた時)の ATR×0.25 以内なら平ら。-> 列"""
    atr = float(d.X["atr"][r.tf][d.n_at(r.tf, np.datetime64(r.found_t, "ns")) - 1 - d.off.get(r.tf, 0)])
    diff = {k: float(getattr(r, f"{k}_b_px")) - float(getattr(r, f"{k}_a_px")) for k in ("upper", "lower")}
    u, l = (0 if abs(v) <= BAND * atr + EPS else 1 if v > 0 else -1 for v in (diff["upper"], diff["lower"]))
    name = {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇くさび", (-1, -1): "下降くさび",
            (0, 0): "両方平ら(三角でない)", (0, -1): "上が平ら・下が下がる(広がる)", (1, 0): "上が上がる・下が平ら(広がる)", (1, -1): "広がる"}[(u, l)]
    w = {1: "上がる", -1: "下がる", 0: "平ら"}
    return dict(id=r.id, tf=r.tf, name=r.name_, name_b=name, upper_dir=w[u], lower_dir=w[l], upper_diff_pips=round(100 * diff["upper"], 1),
                lower_diff_pips=round(100 * diff["lower"], 1), flat_limit_pips=round(100 * BAND * atr, 2), c_break_key_first=r.c_break_key_first)


def names(d):
    R = read_tab("step_bl_tri.csv.gz").rename(columns={"name": "name_"})
    N = pd.DataFrame([name_b(d, r) for r in R.itertuples(index=False)])
    write(N, "step_bn_names.csv.gz", "手順BN: 三角1つ1行。name=今の名前、name_b=線の2点の差で付け直した名前。")
    C = N.groupby(["name", "name_b"]).size().reset_index(name="rows"); C.to_csv(TAB / "step_bn_names_counts.csv", index=False); print(C.to_string(index=False))
    u = N[N.id == N.c_break_key_first]
    print("446:", N.name_b.value_counts().to_dict()); print("抜け397:", u.name_b.value_counts().to_dict()); print("変わった", int((N["name"] != N.name_b).sum()))


# ---------------- 2. まとめ ----------------
def units(d):
    """9,585行(代表の線)と、三角の終値の抜け(まとめて397)を同じ形の1行に。"""
    got = []
    e2 = read_tab("step_bj_e2.csv.gz").set_index("id"); t10 = read_tab("step_ba5_t10.csv.gz").set_index("id")
    for name in A.NAMES:
        X, G = A3.A.source(name); B3 = A3._tables("step_ba3", name)
        for x in X.itertuples(index=False):
            r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
            y = e2.loc[x.id]; b = B3[x.id]
            flat = r.type != "1"
            got.append(dict(id=x.id, src="行", side=x.side, t=x.time_utc, brk_t=r.time_utc, line_tf=r.tf, line_type=r.type, line_name=r.name,
                            a_t=r.a_t, b_t=r.b_t, flat=flat, line_px=float(r.line_px), e2_status=y.e2_status, e2_t=y.e2_t, e2_px=y.e2_px,
                            stop=b["s6_px"] if b["s6_ok"] == "置ける" else "", tp=t10.t10_px[x.id]))
    R = read_tab("step_bl_tri.csv.gz")
    for x in R[(R.id == R.c_break_key_first) & (R.c_status == "抜けた")].itertuples(index=False):
        k = "upper" if x.c_side == "上" else "lower"
        got.append(dict(id=x.id, src="三角", side="買い" if x.c_side == "上" else "売り", t=x.c_entry_t, brk_t=x.c_break_t, line_tf=x.tf, line_type="1", line_name=x.name,
                        a_t=getattr(x, f"{k}_a_t"), b_t=getattr(x, f"{k}_b_t"), flat=False, line_px=float(x.c_line_px), e2_status="(三角の抜けは戻りを待たないので e2 が無い)",
                        e2_t="", e2_px="", stop=x.c_stop_px if x.c_stop_ok == "置ける" else "", tp=x.c_t10_px, e_close_px=x.c_entry_px))
    U = pd.DataFrame(got).fillna("")
    U["tf_rank"] = U.line_tf.map(TFRANK); assert U.tf_rank.notna().all(), U.line_tf.unique()
    return U.sort_values(["t", "tf_rank", "brk_t", "id"], kind="stable").reset_index(drop=True)


def atr5(d, t):
    return float(d.X["atr"]["M5"][d.n_at("M5", np.datetime64(t, "ns")) - 1])


def same_line_counts(d, U):
    """この一覧の中で、同じ線の何回目の抜けか(違う抜けた時刻だけ数える)。斜め=同じ足・向き・2点。水平・首=同じ向きで値段が帯(5分ATR×0.25)の中(組の最初の値段と比べる)。
    時刻順に足すので、その行の時刻より後に一覧へ入る行(後で戻って返す抜け)は数えない。"""
    order = U.sort_values(["t", "tf_rank", "brk_t", "id"], kind="stable")
    slant, flat = {}, {"買い": [], "売り": []}; out = {}
    for r in order.itertuples():
        t = np.datetime64(r.brk_t, "ns")
        if r.flat:
            band = BAND * atr5(d, r.brk_t)
            hit = [g for g in flat[r.side] if abs(r.line_px - g["px"]) <= band + EPS]
            g = min(hit, key=lambda g: abs(r.line_px - g["px"])) if hit else None
            if g is None: g = dict(px=r.line_px, ts=set(), key=f"F{len(flat[r.side]) + 1:05d}{'b' if r.side == '買い' else 's'}"); flat[r.side].append(g)
        else:
            k = (r.line_tf, r.side, r.a_t, r.b_t)
            g = slant.setdefault(k, dict(ts=set(), key=f"S{len(slant) + 1:05d}"))
        g["ts"].add(t)
        upto = sorted(q for q in g["ts"] if q <= t)
        out[r.Index] = dict(line_key=g["key"], nth_same_line=len(upto), nth_same_line_24h=sum(t - q <= np.timedelta64(24, "h") for q in upto),
                            min_from_prev_break="" if len(upto) < 2 else int((t - upto[-2]) / np.timedelta64(1, "m")))
    return pd.DataFrame.from_dict(out, orient="index").sort_index()


def tri_nth(d, U):
    """5分足の終値の出入りから数える回数(step_bb_royal の nth_k28・nth_close)。行は bb_royal の表の値、三角の抜けは同じ関数を三角の線で。"""
    B = read_tab("step_bb_royal_rows.csv.gz").set_index("id")
    merged = T.merged(); order = sorted(merged.items(), key=lambda kv: (d.end[kv[0][0]][kv[1]["n_found"] - 1], kv[0]))
    old = BB.fixed_line; out = []
    for r in U.itertuples(index=False):
        if r.src == "行": out.append((B.nth_k28[r.id], B.nth_close[r.id])); continue
        g = order[int(r.id[2:]) - 1][1]; ln = g["U"] if r.side == "買い" else g["Dn"]; tf = g["tf"]
        born = ln[2] + read.WING[tf] + 1; i = d.n_at("M5", np.datetime64(r.brk_t, "ns")) - 1
        BB.fixed_line = lambda d_, r_, sg_: (dict(ln=ln), None, tf, born, None)
        h = BB.line_history(d, type("R", (), dict(side=r.side, type="1"))(), i)
        q = BB.nth_of(h, i, i); out.append((str(q["nth_k28"]), str(q["nth_close"])))
    BB.fixed_line = old
    return pd.DataFrame(out, columns=["nth_k28", "nth_close"])


def events(d, U, minutes):
    """時刻順。同じ向きで、組の最初の行から minutes 分以内・線の値段の差が帯の中なら同じ出来事。"""
    open_ = {"買い": [], "売り": []}; ev = []; n = 0; w = np.timedelta64(minutes, "m")
    for r in U.itertuples(index=False):
        t = np.datetime64(r.t, "ns"); band = BAND * atr5(d, r.t)
        open_[r.side] = [g for g in open_[r.side] if t - g[0] <= w]
        hit = [g for g in open_[r.side] if abs(r.line_px - g[1]) <= band + EPS]
        if hit: ev.append(min(hit, key=lambda g: abs(r.line_px - g[1]))[2])
        else: n += 1; open_[r.side].append((t, r.line_px, f"E{minutes}_{n:05d}")); ev.append(open_[r.side][-1][2])
    return ev


def main_rows(U, col):
    """主の1行: 線の足が大きい → 先に抜けた → 先に入る時刻 → id(入る前に分かる事だけ)。"""
    o = U.sort_values([col, "tf_rank", "brk_t", "t", "id"], kind="stable").drop_duplicates(col)
    return U.id.isin(set(o.id))


def exit_time(m, sg, ke, stop, tp):
    """損切りか利確に初めて届いた1分足が閉じる時刻。届かなければ None。理由は返さない(勝ち負けを書き出さないため)。"""
    worst, best = (m["bl"], m["bh"]) if sg > 0 else (m["ah"], m["al"])
    a = ke
    while a < len(worst):
        b = min(a + 5000, len(worst))
        hit = np.flatnonzero((sg * (worst[a:b] - stop) <= EPS) | (sg * (best[a:b] - tp) >= -EPS))
        if len(hit): return m["t"][a + int(hit[0])] + np.timedelta64(1, "m")
        a = b
    return None


def holding(m, U, tri_too=False):
    """主な組 s6×t10×e2。時刻順に、持っていない(同じ向き)時で倍率2倍以上の時だけ入る。各行の入る時刻に前の分があるか。
    tri_too: 三角の抜けも(終値の形・s6・t10で)持つ側に入れる別の列(AIの仮)。-> 列"""
    times = np.where(U.e2_t != "", U.e2_t, U.t)
    order = np.lexsort((U.id.values, U.brk_t.values, U.tf_rank.values, times))
    pos = []; out = [None] * len(U); R = U.to_dict("records")
    for i in order:
        r = R[i]; t = np.datetime64(str(times[i]), "ns"); sg = 1 if r["side"] == "買い" else -1
        pos = [p for p in pos if p["out"] is None or p["out"] > t]          # t までに閉じた足で損切り・利確に届いた分は持っていない
        same = [p for p in pos if p["sg"] == sg]
        o = dict(entry_t=str(t)[:16], held_same_side="○" if same else "×", held_any_side="○" if pos else "×",
                 held_same_line="○" if any(p["line"] == r["line_key"] for p in pos) else "×",
                 held_from_id=min(same, key=lambda p: p["t"])["id"] if same else "", opens="×")
        enters = r["e2_status"] in ("入る", "e0 の前にそろっていた") or (tri_too and r["src"] == "三角")
        px = r["e2_px"] if r["src"] == "行" else r.get("e_close_px", "")
        if enters and not same and r["stop"] != "" and r["tp"] != "":
            E, st, tp = float(px), float(r["stop"]), float(r["tp"])
            if sg * (E - st) > EPS and sg * (tp - E) > EPS and gate.check(sg, E, st, tp)[0]:
                ke = int(np.searchsorted(m["t"], t, "left"))
                pos.append(dict(sg=sg, t=t, id=r["id"], line=r["line_key"], out=exit_time(m, sg, ke, st, tp))); o["opens"] = "○"
        out[i] = o
    return pd.DataFrame(out)


def build(d, m1):
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float),
             ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    U = units(d)
    U = pd.concat([U, same_line_counts(d, U), tri_nth(d, U)], axis=1)
    for w in WINDOWS:
        U[f"event_id_{w}"] = events(d, U, w)
    U["event_id"] = U.event_id_30
    U["event_n"] = U.groupby("event_id").id.transform("size")
    U["event_main"] = np.where(main_rows(U, "event_id"), "○", "×")
    first = U.groupby("event_id").t.transform("min")
    U["event_min_after_first"] = ((pd.to_datetime(U.t) - pd.to_datetime(first)).dt.total_seconds() // 60).astype(int)
    H = holding(m, U); H3 = holding(m, U, tri_too=True)
    U = pd.concat([U, H], axis=1)
    for k in ("held_same_side", "held_any_side", "held_same_line"): U[f"{k}_with_tri"] = H3[k]
    cols = ["id", "src", "side", "t", "brk_t", "line_tf", "line_type", "line_name", "a_t", "b_t", "line_px", "line_key", "nth_same_line", "nth_same_line_24h", "min_from_prev_break",
            "nth_k28", "nth_close", "event_id", "event_id_15", "event_id_30", "event_id_60", "event_n", "event_main", "event_min_after_first", "e2_status", "entry_t",
            "held_same_side", "held_any_side", "held_same_line", "held_from_id", "held_same_side_with_tri", "held_any_side_with_tri", "held_same_line_with_tri"]
    return U[cols].sort_values(["t", "id"], kind="stable")


def counts(d, m1, U):
    day = m1.t.dt.floor("D"); five = pd.Series(d.end["M5"]).dt.floor("D").value_counts()
    days = five[(five >= 100) & (five.index >= "2022-02-11") & (five.index <= "2024-01-31")]
    n = len(days); out = []
    def add(k, v): out.append(dict(what=k, value=v, per_day=round(v / n, 2) if isinstance(v, (int, np.integer)) else ""))
    add("日(5分足100本以上)", n); add("行+三角の抜け(まとめる前)", len(U)); add("行", int((U.src == "行").sum())); add("三角の抜け", int((U.src == "三角").sum()))
    for w in WINDOWS:
        g = U.groupby(f"event_id_{w}"); add(f"まとめた後 {w}分", int(g.ngroups)); add(f"2行以上の組 {w}分", int((g.size() > 1).sum()))
        add(f"三角と行が混ざる組 {w}分", int((g.src.nunique() > 1).sum()))
    for s in ("行", "三角"):
        q = U[U.src == s]
        for col in ("nth_same_line", "nth_same_line_24h", "nth_k28"):
            v = q[col].astype(int)
            for lab, k in (("1回目", int((v == 1).sum())), ("2回目", int((v == 2).sum())), ("3回目以上", int((v >= 3).sum()))): add(f"{s} {col} {lab}", k)
    for col in ("held_same_side", "held_any_side", "held_same_line", "held_same_side_with_tri"):
        for s in ("行", "三角"): add(f"{s} {col}=○", int(((U[col] == "○") & (U.src == s)).sum()))
    add("主の行が組の最初より後", int(((U.event_main == "○") & (U.event_min_after_first > 0)).sum()))
    return pd.DataFrame(out)


if __name__ == "__main__":
    mode = sys.argv[1]; m1, c, d = A.load()
    if mode == "names": names(d)
    elif mode == "build":
        U = build(d, m1); write(U, "step_bn_events.csv.gz", "手順BN: 9,585行と三角の終値の抜けを時刻順に並べ、同じ線の回数・出来事の組・前の分を持っている間か。")
        C = counts(d, m1, U); C.to_csv(TAB / "step_bn_events_counts.csv", index=False); print(C.to_string(index=False))
    else:
        # 30行: その行の入る時刻より後の1分足を消した時に、持っている間・組・回数が同じか
        UNITS = units(d); U = build(d, m1).set_index("id"); bad = []
        ids = U.sort_values(["entry_t"]).index[[int((j + .5) * len(U) / 30) for j in range(30)]]
        for i in ids:
            last = pd.Timestamp(max(U.entry_t[i], U.t[i]))
            m2 = m1[m1.t <= last].reset_index(drop=True).copy()
            for s_ in ("Bid", "Ask"):
                for k_ in ("High", "Low", "Close"): m2.loc[m2.index[-1], s_ + k_] = m2[s_ + "Open"].iat[-1]
            d2 = read.prep(read.v5.C(m2, last))
            m = dict(t=m2.t.values.astype("datetime64[ns]"), bl=m2.BidLow.values.astype(float), bh=m2.BidHigh.values.astype(float),
                     ah=m2.AskHigh.values.astype(float), al=m2.AskLow.values.astype(float))
            W = UNITS[UNITS.id.map(lambda k: U.entry_t[k] <= U.entry_t[i] or k == i)].copy()
            q = pd.concat([W.reset_index(drop=True), same_line_counts(d2, W.reset_index(drop=True))], axis=1)
            H = holding(m, q); j = list(q.id).index(i)
            diff = [(k, U[k][i], H[k].iat[j]) for k in ("held_same_side", "held_any_side", "held_same_line") if U[k][i] != H[k].iat[j]]
            if str(q.nth_same_line.iat[j]) != str(U.nth_same_line[i]): diff.append(("nth", U.nth_same_line[i], q.nth_same_line.iat[j]))
            if diff: bad.append((i, diff))
        print("後の足を消して作り直し 30 違う行", len(bad), bad[:6])
