"""実験。観測専用 / READY通知不可 / 売買未使用。「戻って返した」の時刻に45項目の○×を付ける(記録だけ。行は消さない・止めない)。
勝ち負け・入る値段・損切り・利確は作らない。項目の決まりは v7_items のまま。線ごとの項目には、行の線(斜め・首・水平)を外から渡す。
python -B items45.py run DIR 5days [秒]  /  python -B items45.py report DIR 5days   (DIR は scenes.py と同じ)"""
import importlib.util
import io
import pickle
import subprocess
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7build", HERE / "code/build.py")
S, read, np, pd = B.S, B.read, B.np, B.pd
C = _load("v7checks_ro", RP / "v7_checks/code/checks.py")
I = C.I                                                      # v7_items の items.py(checks が読み込んだ物と同じ)
ST = _load("v7stops_ro", RP / "v7_stops/code/stops.py")
G = _load("v7guard_ro", RP / "v7_guard/code/d05_06.py")
OK, NG, WAIT, UNK, NA, CANNOT = "○", "×", "まだ", "分からない", "対象外", "付けられない"
NAMES = dict(pd.read_csv(HERE / "items45.csv").values)
OWNER = "K08 K03 K05 K06 K56 K30".split()
ORDER = OWNER + [k for k in NAMES if k not in OWNER]
NEED_LINE = "K17 K18 K20 K22 K24 K27 K28 K40 K41 K43".split()
FIXED = dict(K10=(WAIT, "入る値段が無い(壁までの幅は入る値段から測る)"), K52=(WAIT, "入る値段・損切り・利確が無い"), K53=(WAIT, "損切りが無い"),
             K54=(WAIT, "損切りが無い"), K56=(WAIT, "入る値段・損切り・利確が無い"), K57=(WAIT, "利確が無い"), K59=(WAIT, "結果を見ていない"),
             K39=(CANNOT, "前のアプリと並べるコード(d07)は決まった12場面の比べで、時刻ごとの答えを出す関数が無い"),
             K44=(CANNOT, "今のコード(k44_rule)は131の場面の作り方の道だけを調べる。新しい場面の作り方の道は調べない"))
_DATA = {}


def data():
    if not _DATA:
        r, w, e, iv, _b = G.load()
        _DATA.update(daily=C.load_daily(), events=ST.events(), r=r, w=w, e=e, iv=iv)
    return _DATA


def targets(suffix):
    """「戻って返した」の行を、同じ時刻・同じ向きで1行に。"""
    L = B.read_csv(HERE / f"tables/scene_lines_{suffix}.csv"); q = L[L.after_outcome == "戻って返した"]
    return [(t, side, g) for (t, side), g in q.groupby(["after_back_t", "side"], sort=True)]


def slant_entry(R, g, sg):
    """行の線のうち、読みの斜めの線(今の時刻)にある物。-> (行, その線) か (None, None)"""
    for r in g:
        if r.type != "1": continue
        for e in R["slant"].get(r.tf, {}).get(I.side_of(sg), []):
            if (e["a_t"], e["b_t"]) == (r.a_t, r.b_t): return r, e
    return None, None


CLS = {"1": "斜め", "2": "首", "3": "首", "4": "水平"}
RANK = {"1": 0, "2": 1, "3": 1, "4": 2}


def row_line(d, T, r, sg):
    """行の線1本 -> (線, 呼び名, 場面の足)。作り方は抜けを追う scenes.Track と同じ(水平は5分足で抜けた足から、場面の足は5分)。"""
    L = float(r.line_px); T0 = np.datetime64(r.time_utc, "ns")
    if r.type == "4":
        i0 = d.n_at("M5", T0) - 1
        return I.given_line(d, T, "M5", (0, L, 0, 0.0, []), sg, i0, a_t=r.a_t, b_t=r.a_t), "水平の線", S.TF_ATR_FLAT
    a, b = S.pivot_i(d, r.tf, r.a_t), S.pivot_i(d, r.tf, r.b_t); born = b + read.WING[r.tf] + 1
    if r.type in "23":
        return I.given_line(d, T, r.tf, (a, L, b, 0.0, []), sg, born, a_t=r.a_t, b_t=r.b_t), "首の線", r.tf
    lines = read.slants(d, T0, r.tf); read.add_pattern_lines(d, T0, r.tf, lines, read.pattern(d, T0, r.tf))       # 抜けた時刻の読みの線
    e0 = next(e for e in lines[I.side_of(sg)] if (e["a_t"], e["b_t"]) == (r.a_t, r.b_t)); ln = e0["ln"]
    ln = (a, float(ln[1]), b, float(ln[3]), [int(k) for k in ln[4]])
    e = I.given_line(d, T, r.tf, ln, sg, born, pat=e0["pat"], N=e0["N"], a_t=e0["a_t"], b_t=e0["b_t"]); e["born"] = e0["born"]     # 引けた足は読みのまま(K17・K18・K20)
    return e, "型の線" if e0["pat"] else "斜めの線", r.tf


BANDS = dict(v2="±3pips(場面探しと同じ)", v3="±0.25×15分足ATR")
EXTRA = [f"{k}_{v}" for k in ("K24", "K40") for v in BANDS] + ["K23_v2", "K23_breaks", "K23_v2_breaks", "K43_back_bars", "K43_run_pips", "K43_wrong_side_closes", "K43_left_pips", "K43_left_bars"]


def variants(d, T, xl, sg):
    """K24・K40 の帯の別の案(記録だけ。今の答えは変えない)。-> {列: (値, 理由)}"""
    atr15 = float(d.X["atr"]["M15"][d.n_at("M15", T) - 1 - d.off.get("M15", 0)])
    width = dict(v2=read.Z, v3=.25 * atr15)
    out = {}
    for v, w in width.items():
        for k, f in (("K24", I.k24), ("K40", I.k40)):
            a, why = f(dict(xl, band=w)); why = why.replace("(±0.25ATR)", f"(±{100 * w:.1f}pips)"); out[f"{k}_{v}"] = (a, f"帯の半分の幅 {100 * w:.1f}pips。{why}")
    return out


def after_cols(d, xl, t):
    """K43 の記録(答えは変えない)。抜けた足から返した足まで。"""
    e = I.scene_line(xl)[0]; sg = xl["sg"]; i, _n5, line = I._after_break(xl, e)
    back = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns"), "left")); _, h, l, c = d.arr["M5"]; far = h if sg > 0 else l
    touch = int(np.searchsorted(d.end["M5"], np.datetime64(e["touch_t"], "ns"), "left"))          # 読みの「戻り」(ひげが線の1pip以内)の足
    return dict(K43_left_pips=(round(100 * max(float(sg * (c[j] - line(j))) for j in range(i + 1, touch)), 1), "抜けた足の次から戻りで触れた足の前まで、終値が線から抜けた向きに一番離れた幅"),
                K43_left_bars=(touch - i, "抜けた足から戻りで線に触れた足までの本数"),
                K43_back_bars=(back - i, "抜けた5分足から返した足までの本数"),
                K43_run_pips=(round(100 * max(float(sg * (far[j] - line(j))) for j in range(i, back + 1)), 1), "その間にひげが線から抜けた向きに進んだ最大"),
                K43_wrong_side_closes=(sum(bool(sg * (c[j] - line(j)) < 0) for j in range(i + 1, back)), "抜けた足の次から返した足の前まで、終値が線の反対側の本数"))


def k23_v2(d, T, x23, r):
    """抜けの回数を「線が出来てから、抜けた足の前に閉じた足まで」で数えた案。ほかの3条件は今と同じ。"""
    if x23["k23_line"] is None: return {k: (NA, "斜めの線だけ") for k in ("K23_v2", "K23_breaks", "K23_v2_breaks")}
    tf, px, _w = x23["k23_line"]; q = I.score4(d, T, tf, px); w = read.WING[r.tf]
    if r.type == "4": born = S.pivot_i(d, r.tf, r.a_t) + w
    else: born = S.pivot_i(d, r.tf, r.b_t) + w
    start = d.end[r.tf][born]                                                  # 線が分かった足が閉じた時刻
    z = d.n_at(tf, np.datetime64(r.time_utc, "ns") - np.timedelta64(5, "m")); a = d.n_at(tf, start)
    c = d.arr[tf][3][a:z]; side = np.where(c > px + read.Z, 1, np.where(c < px - read.Z, -1, 0)); side = side[side != 0]
    breaks = int((np.diff(side) != 0).sum()); f = q["f"][:3] + (breaks < 3,)
    why = f"{px:.3f}({TFJ(tf)}で数える。線が出来てから抜けた足の前まで{max(z - a, 0)}本) " + I.text4(px, f, q["stops"], breaks)
    return dict(K23_v2=(I.yn(all(f)), why), K23_breaks=(q["breaks"], "今の数え方"), K23_v2_breaks=(breaks, "v2の数え方"))


def TFJ(tf):
    return I.TFJ[tf] + "足"


TF_UP = dict(H4=0, H1=1, M15=2, M5=3)


def touch_gap(d, T, r, sg):
    """戻りで触れた足の値段(買いは安値・売りは高値)と、その足の時の線の値との差。触れた足(T 以前)までしか使わない。"""
    e, _word, line_tf = row_line(d, T, r, sg)
    if not e.get("touch_t"): return float("inf")
    xl = dict(R=dict(T=str(T)[:19]), d=d, tf=line_tf, sg=sg); _i, _n5, line = I._after_break(xl, e)
    j = int(np.searchsorted(d.end["M5"], np.datetime64(e["touch_t"], "ns"), "left")); _, h, l, _c = d.arr["M5"]
    return round(abs(float((l if sg > 0 else h)[j]) - line(j)), 6)


def ranked(d, T, g, sg, rank):
    """行の線の並び: 種類の順(rank)→戻りで触れた足の値段に近い→上の足→値段の小さい方(line_id の番号は使わない。AI の仮定)。"""
    gap = {r.line_id: touch_gap(d, T, r, sg) for r in g.itertuples()} if len(g) > 1 else {}
    return sorted(g.itertuples(index=False), key=lambda r: (rank[r.type], gap.get(r.line_id, 0.0), TF_UP.get(r.tf, 9), float(r.line_px), r.a_t, r.b_t, r.type))


def one(d, t, side, g):
    D = data(); T = np.datetime64(t, "ns"); sg = 1 if side == "買い" else -1; R = read.read_data(d, T)
    order = ranked(d, T, g, sg, RANK)
    now_row, now_e = slant_entry(R, order, sg)                         # 場面の足 tf の決め方は前のまま(線を渡さない項目を変えない)
    base_row = now_row if now_e is not None else ranked(d, T, g, sg, {"2": 0, "3": 0, "4": 1, "1": 2})[0]
    tf = base_row.tf if base_row.tf in ("M15", "M5") else "M15"
    x = dict(R=R, d=d, tf=tf, sg=sg)
    rep = order[0]                                     # 渡す線: 斜め、首、水平の順(同じなら ranked)
    e, word, line_tf = row_line(d, T, rep, sg)
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else CLS[rep.type])
    flat = [r for r in order if r.type == "4"] or [r for r in order if r.type in "23"]
    k23 = None if not flat else (flat[0].tf if flat[0].tf in read.LEVEL_LOOK else "M15", float(flat[0].line_px), f"場面の{CLS[flat[0].type]}の線")
    X = variants(d, T, xl, sg)
    X.update(after_cols(d, xl, t))
    X.update(k23_v2(d, T, dict(k23_line=k23), flat[0] if flat else None))
    extra = dict(K23=dict(x, k23_line=k23), K25=dict(x, given=(e, word) if rep.type == "1" else (None, "")))
    A = {}
    for k, f in {**I.FUNCS, **I.FUNCS2}.items():
        A[k] = f(xl if k in NEED_LINE else extra.get(k, x))
    facts = C.facts(d, str(t).replace("T", " "), sg, tf, D["daily"])
    other = {}
    for k in ("K08", "K15", "K17", "K31", "K31_A", "K33", "K36", "K40", "K42", "K43"):
        a, why = I.k31_a(x) if k == "K31_A" else A[k]
        other[k], other[f"{k}_why"] = a, why
    other["pattern_break"] = I._pattern_break(x)[0]
    o = C.assemble(facts, other)
    for k in ("K01", "K09", "K45", "K47", "K48", "K49", "K50"):
        A[k] = (o[k], o[f"{k}_why"] + (" 〔渡せていない項目: K53〕" if k in ("K47", "K48", "K49", "K50") else ""))
    A["K03"] = ST.k03(dict(R=R, events=D["events"]))
    p = pd.Timestamp(T); got = G.d05(p, D["r"], D["e"]); A["K02"] = (got["k02"], got["k02_why"])
    got = G.d06(p, side, float(R["close_px"]), D["w"], D["iv"]); A["K05"] = (got["k05"], got["k05_why"])
    s = g.K06_state.iat[0]; blocked = (s == "急落" and sg > 0) or (s == "急騰" and sg < 0)
    A["K06"] = (NG if blocked else OK, f"表の値 K06_state={s}(抜けの時刻の物)。急落の買い・急騰の売りが×")
    A.update(FIXED)
    got = I.scene_line(xl)[0]
    return dict(time_utc=t, time_jst=str(np.datetime64(t, "m") + np.timedelta64(9, "h")).replace("T", " "), side=side, tf=tf,
                rep_line_id=rep.line_id, rep_type=rep.type, line_ids=" ".join(sorted(set(g.line_id))), line_kinds="+".join(sorted(set(g.type))),
                scene_ids=" ".join(sorted(set(g.id))), line_passed=CLS[rep.type], line_tf=line_tf, line_state=got["state"],
                line_brk_same=S.I.yn(got["brk_t"] == rep.time_utc[:16]), line_back_same=S.I.yn(got["back_t"] == t[:16]),
                rep_line_px=rep.line_px, X={k: X[k] for k in EXTRA}, A={k: A[k] for k in ORDER}, K06_buy_only=g.K06_buy_only.iat[0])


def flat(rows):
    out = []
    for n, r in enumerate(rows, 1):
        o = dict(id=f"R{n:04d}", **{k: v for k, v in r.items() if k not in ("A", "X", "K06_buy_only")})
        for k in OWNER:
            o[k] = r["A"][k][0]
            if k == "K06": o["K06_buy_only"] = r["K06_buy_only"]
        o.update({k: r["A"][k][0] for k in ORDER if k not in OWNER}); o.update({k: r["X"][k][0] for k in EXTRA})
        o.update({f"{k}_why": r["A"][k][1] for k in ORDER}); o.update({f"{k}_why": r["X"][k][1] for k in EXTRA if not k.startswith("K43")})
        out.append(o)
    return pd.DataFrame(out)


HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。「戻って返した」の時刻の45項目(記録だけ。止める条件は無い)。勝ち負けは計算していない。"
        "入る値段・損切り・利確は無い。付けられない=今のコードでは新しい場面に付けられない。\n")


def keep(folder, suffix):
    p = Path(folder) / f"items45_{suffix}.pkl"
    return p, pickle.loads(p.read_bytes()) if p.exists() else {}


def run(folder, suffix, budget):
    p, K = keep(folder, suffix); Q = targets(suffix); start = time.time()
    _, c = S.load(folder); d = read.prep(c)
    for t, side, g in Q:
        if (t, side) in K: continue
        if time.time() - start > budget: break
        K[(t, side)] = one(d, t, side, g)
    p.write_bytes(pickle.dumps(K)); print(len(K), "/", len(Q), flush=True)


def report(folder, suffix):
    _, K = keep(folder, suffix); Q = targets(suffix)
    if len(K) != len(Q): raise SystemExit("途中。先に run")
    T = flat([K[(t, side)] for t, side, _ in Q])
    for name, table in ((f"items45_{suffix}.csv", T),):
        out = HERE / "tables" / name; out.write_text(HEAD); table.to_csv(out, mode="a", index=False)
    rows = []
    for k in ORDER + ["K06_buy_only"]:
        n = {a: int((T[k] == a).sum()) for a in (OK, NG, WAIT, UNK, NA, CANNOT)}
        got = T[k][T[k] != CANNOT]
        mark = "置いただけ(材料が無い)" if k in FIXED else "全部同じ" if len(got) and got.nunique() == 1 else ""
        rows.append(dict(item=k, name=NAMES.get(k, "K06 の買いだけ止める案"), **n, mark=mark))
    out = HERE / "tables" / f"items45_{suffix}_summary.csv"; out.write_text(HEAD); pd.DataFrame(rows).to_csv(out, mode="a", index=False)
    print(pd.DataFrame(rows).drop(columns="name").to_string(index=False))
    print("行", len(T), "渡した線", T.line_passed.value_counts().to_dict(), "状態", T.line_state.value_counts().to_dict(),
          "抜けた足が行と同じ", int((T.line_brk_same == "○").sum()), "返した足が行と同じ", int((T.line_back_same == "○").sum()))
    if subprocess.run(["git", "-C", str(RP), "cat-file", "-e", f"HEAD:research_pdca/v7_scenes/tables/items45_{suffix}.csv"], capture_output=True).returncode == 0:   # 前の表がある時だけ比べる
        old = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", str(RP), "show", f"HEAD:research_pdca/v7_scenes/tables/items45_{suffix}.csv"], text=True)), comment="#", dtype=str, keep_default_na=False)
        print("前の表から答えが変わった行の数", {k: int((old[k] != T[k]).sum()) for k in ORDER if (old[k] != T[k]).any()})
        print("足した列のほか、前の表と違う列", [k for k in old.columns if k in T and (old[k] != T[k].astype(str)).any()])
    for k in ["K24", "K24_v2", "K24_v3", "K40", "K40_v2", "K40_v3", "K23", "K23_v2"]:
        print(k, {a: int((T[k] == a).sum()) for a in (OK, NG, WAIT, UNK, NA) if (T[k] == a).any()})
    for k in ["K23_breaks", "K23_v2_breaks", "K43_back_bars", "K43_run_pips", "K43_wrong_side_closes"]:
        v = pd.to_numeric(T[k], errors="coerce").dropna(); print(k, "数", len(v), "最小/真ん中/最大", v.min(), v.median(), v.max())
    for k, cuts in (("K43_left_pips", ((-1e9, 5, "5未満"), (5, 10, "5〜10"), (10, 1e9, "10以上"))), ("K43_left_bars", ((1, 3, "1〜2"), (3, 6, "3〜5"), (6, 1e9, "6以上")))):
        v = pd.to_numeric(T[k]); print(k, {n: int(((v >= lo) & (v < hi)).sum()) for lo, hi, n in cuts}, "最小/真ん中/最大", v.min(), v.median(), v.max())
    for k in []:
        w = T[T[k].isin([NG, NA, WAIT, UNK])]
        if len(w): print(k, {a: int((w[k] == a).sum()) for a in (NG, WAIT, UNK, NA) if (w[k] == a).any()}, w[f"{k}_why"].str.replace(r"[0-9][0-9.:T+-]*", "#", regex=True).str[:60].value_counts().head(3).to_dict())


if __name__ == "__main__":
    cmd, folder, suffix = sys.argv[1:4]
    if cmd == "run": run(folder, suffix, float(sys.argv[4]) if len(sys.argv) > 4 else 50.0)
    else: report(folder, suffix)
