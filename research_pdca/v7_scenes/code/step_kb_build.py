"""実験。観測専用 / READY通知不可 / 売買未使用。手順KB: 追記 41B の入る場面 4 つ(F1 だまし返し・F2 はね返り・F3 抜けた次の足・F4 手前のもみ合い)の場面表。勝ち負けは作らない・数えない。
線は王道と同じ線の表(scene_lines_halfyear・2y_extra)。まとめ = この中の line_order、1 分足の確かめ = step_bj_e2.e2_find、損切り = step_ei.line_stops(s6)、利確 = step_rc2_forms.targets、
2 倍 = step_ei.ratio、重ならない = step_bn_events.holding(形ごと)。
python3 -B step_kb_build.py cand                 形ごとの合図(線の表から)
python3 -B step_kb_build.py price 秒 番目 全部   入る所・損切り・利確(続きから)
python3 -B step_kb_build.py table                重ならない選びをして tables/step_kb_scenes.csv.gz"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; CODE = HERE / "code"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/kb")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


RC = _load("kb_rc2", "step_rc2_forms.py")
EI, F, J, A, np, pd, rd, NS, N = RC.EI, RC.F, RC.J, RC.A, RC.np, RC.pd, RC.rd, RC.NS, RC.EI.N
read = J.read
FORMS = ("F1", "F2", "F3", "F4")
START, END = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
EPS = 1e-9
RANK = {"1": 0, "2": 1, "3": 1, "4": 2, "5": 2}      # items45.RANK と同じ(5 は水平)
TF_UP = dict(H4=0, H1=1, M15=2, M5=3)
MAX_BARS = 48          # F1: 抜けてから内側へ戻るまで待つ 5 分足の本数(主が抜けの後を追う長さ after_break.MAX_BARS)
BOX_N, BOX_ATR = 6, 2.0  # F4: もみ合い 6 本以上(追記 41)。幅 = 5 分足 ATR×2(主の横ばい L6 と同じ数)
TOUCH_N = 6            # F2: 触れてから離れるまでの線の足の本数(読みの touch_events の TOUCH_N)
NOTE = ("# 実験。観測専用 / 売買未使用。手順KB(追記 41B)の入る場面。勝ち負けは無い。作り方 code/step_kb_build.py。"
        " AI の仮: ①まとめ = 同じ合図の時刻・同じ向きで 1 つ。線は 斜め→首→水平、上の足、買いは値段の小さい方・売りは大きい方(items45.ranked の順で値段だけ向きで裏返した。戻りで触れた値段の近さは使わない)。"
        "②F1: 抜けた足の後 48 本までの 5 分足の終値が線の内側(0 より中)へ戻った時が合図。底探しの始まりは抜けた足。"
        "③F2: 線の表の種類 5(水平の線で止まって返した・4 時間足の流れと同じ向きだけ)。触れてから合図まで 5 分足の終値が線の反対側へ 3 pips より出ていない物。"
        "④F4: 抜けた足の前の 5 分足 6 本以上が、終値の幅 5 分 ATR×2 の中で、終値が線の内側 ATR×2 以内。抜けた足の終値がその高値(売りは安値)も越える。"
        "⑤1 分足の確かめは F1・F2 だけ(F3・F4 は抜けた次の足の始まり)。損切りは主と同じ「線の損切り側にある一番新しい 5 分足の山谷」。重ならない選びは形ごと。\n")


def lines():
    L = pd.concat([pd.read_csv(TAB / f"scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False).assign(p=p) for p in ("halfyear", "2y_extra")], ignore_index=True)
    assert set(L.type) <= set("12345")
    return L


def line_fn(d, r):
    """5 分足の番号 j の時の線の値段(step_ba3.line_fn と同じ: 斜めは線の足の本数で延ばす)。"""
    if r["type"] != "1":
        v = float(r["line_px"]); return lambda j: v
    tf = r["tf"]; ia, ib = (int(np.searchsorted(d.end[tf], NS(r[k]), "left")) for k in ("a_t", "b_t"))
    va, slope = float(r["a_px"]), (float(r["b_px"]) - float(r["a_px"])) / (ib - ia)
    return lambda j: va + slope * (d.n_at(tf, read.prev5(d, j)) - ia)


def bar5(d, t):
    e = d.end["M5"]; j = int(np.searchsorted(e, NS(t))); return j if j < len(e) and e[j] == NS(t) else None


def f1_signal(d, r, fn, sg):
    """-> (内側へ戻った 5 分足の番号 か None)"""
    j0 = bar5(d, r["time_utc"]); assert j0 is not None, r["time_utc"]
    c = d.arr["M5"][3]
    for j in range(j0 + 1, min(j0 + MAX_BARS + 1, len(c))):
        if sg * (float(c[j]) - fn(j)) < -EPS: return j
    return None


def f2_signal(d, r, sg):
    """種類 5 の行 -> 触れた 5 分足の番号(終値で抜けていない時)か None。"""
    T = NS(r["time_utc"]); tf = r["tf"]; L = float(r["line_px"])
    n = d.n_at(tf, T); start = d.end[tf][n - 1 - TOUCH_N]
    a = int(np.searchsorted(d.end["M5"], start, "right")); z = d.n_at("M5", T)
    _o, h, l, c = d.arr["M5"]; near = l if sg > 0 else h
    t = next((j for j in range(a, z) if sg * (float(near[j]) - L) <= read.Z + EPS), None)
    if t is None or any(sg * (float(c[j]) - L) < -read.Z - EPS for j in range(t, z)): return None
    return t


def f4_box(d, r, fn, sg):
    """-> (もみ合いの始めの番号, 本数) か None。"""
    j0 = bar5(d, r["time_utc"]); _o, h, l, c = d.arr["M5"]
    atr = float(d.X["atr"]["M5"][j0 - 1 - d.off.get("M5", 0)]); wid = BOX_ATR * atr
    mx, mn, k = -1e18, 1e18, j0 - 1
    while k >= 0:
        gap = sg * (fn(k) - float(c[k]))
        mx, mn = max(mx, float(c[k])), min(mn, float(c[k]))
        if mx - mn > wid + EPS or not (-EPS <= gap <= wid + EPS): break
        k -= 1
    cnt = j0 - 1 - k
    if cnt < BOX_N: return None
    edge = float(h[k + 1:j0].max()) if sg > 0 else float(l[k + 1:j0].min())
    return (k + 1, cnt) if sg * (float(c[j0]) - edge) > EPS else None


def cand():
    """形ごとの合図(まとめる前)-> WORK/cand.pkl"""
    m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    L = lines(); out = {f: [] for f in FORMS}
    for r in L.to_dict("records"):
        sg = 1 if r["side"] == "買い" else -1; T = NS(r["time_utc"])
        base = dict(p=r["p"], scene=r["id"], line_id=r["line_id"])
        if r["type"] == "5":
            t = f2_signal(d, r, sg)
            if t is not None: out["F2"].append(dict(base, sg=sg, sig=r["time_utc"], brk="", touch=str(d.end["M5"][t])[:16], box=""))
            continue
        fn = line_fn(d, r); out["F3"].append(dict(base, sg=sg, sig=r["time_utc"], brk=r["time_utc"], touch="", box=""))
        b = f4_box(d, r, fn, sg)
        if b is not None: out["F4"].append(dict(base, sg=sg, sig=r["time_utc"], brk=r["time_utc"], touch="", box=str(d.end["M5"][b[0]])[:16]))
        j = f1_signal(d, r, fn, sg)
        if j is not None: out["F1"].append(dict(base, sg=-sg, sig=str(d.end["M5"][j])[:16], brk=r["time_utc"], touch=str(d.end["M5"][j])[:16], box=""))
    (WORK / "cand.pkl").write_bytes(pickle.dumps(out))
    print("線の表の行", len(L), "合図(まとめる前)", {k: len(v) for k, v in out.items()})


_IT = []


def line_order(r, sg):
    """斜め→首→水平、上の足、値段は買いなら小さい方・売りなら大きい方(上下を裏返しても同じ線になる)、次に a_t・b_t・種類。"""
    return (RANK[r.type], TF_UP.get(r.tf, 9), sg * float(r.line_px), r.a_t, r.b_t, r.type)


def grouped():
    """同じ合図の時刻・同じ向きを 1 つに。並べ方(line_order)は items45.ranked と同じ順で、値段だけ向きで裏返す。-> {(形, 番号): 合図の行}"""
    R = lines(); key = {(r.p, r.id, r.line_id): r for r in R.assign(p=R.p).itertuples(index=False)}
    C = pickle.loads((WORK / "cand.pkl").read_bytes()); out = {}
    for f in FORMS:
        G = {}
        for x in C[f]: G.setdefault((x["sig"], x["sg"]), []).append(x)
        for n, ((sig, sg), xs) in enumerate(sorted(G.items())):
            rows = [key[(x["p"], x["scene"], x["line_id"])] for x in xs]
            k = min(range(len(rows)), key=lambda i: line_order(rows[i], sg)); x, rep = xs[k], rows[k]
            out[(f, n)] = dict(x, 形=f, 線の数=len(xs), 線=rep._asdict())
    return out


def scene_of(d, f, x):
    """主の関数に渡す場面。"""
    r = x["線"]; sg = x["sg"]; T = NS(x["sig"])
    if f == "F1": jt = bar5(d, x["brk"])                   # 底探しは抜けた足の始まりから
    elif f == "F2": jt = bar5(d, x["touch"])
    else: jt = None
    return dict(id="", T=T, sg=sg, fn=line_fn(d, r), jt=jt, r=SimpleNamespace(time_utc=x["brk"] or x["sig"]))


def price(d, m, mj, E2, f, x):
    """-> dict(入る時刻・値段・損切り・利確・倍率・状態)。入る時刻より前の足と、入る足の始値だけ。"""
    s = scene_of(d, f, x); sg = s["sg"]
    k0 = int(np.searchsorted(mj["t"], s["T"], "left"))
    if k0 >= len(mj["t"]): return dict(状態="足が無い")
    if f in ("F1", "F2"):
        got = E2.e2_find(d, mj, s, k0); st, b = got[0], got[1]
        at = k0 if st == "e0 の前にそろっていた" else b + 1 if st == "入る" else None
        if at is None: return dict(状態="1 分足の合図が来ない")
    else: at = k0
    Te = mj["t"][at]
    if not START <= Te < END: return dict(状態="期間の外")
    E = round(float(mj["ao" if sg > 0 else "bo"][at]), 3)
    z = EI.line_stops(m, d, s, Te)["s6"]
    stop = None if z is None else RC.placed(sg, E, z["新"])
    if stop is None: return dict(状態="損切りが置けない")
    t = RC.targets(d, Te, sg, E)["今"]
    if t is None or not sg * (t[0] - E) > EPS: return dict(状態="利確が無い")
    rr, ok = EI.ratio(sg, E, stop, t[0])
    return dict(状態="○" if ok else "2 倍に足りない", 入る時刻=str(Te)[:16], 値段=E, 損切り=stop, 利確=t[0], 倍率=rr)


def price_run(sec, k, n):
    m1, c, d = A.load(); m = EI.arrays(m1); mj = J.arrays(m1); E2 = _load("kb_e2", "step_bj_e2.py")
    g = WORK / "grouped.pkl"
    G = pickle.loads(g.read_bytes())
    p = WORK / f"price{k}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    keys = sorted(G)[k::n]
    for key in keys:
        if key in done: continue
        if time.time() - t0 > sec: break
        done[key] = price(d, m, mj, E2, key[0], G[key])
    p.write_bytes(pickle.dumps(done)); print("組", k, "済み", len(done), "/", len(keys), f"{time.time() - t0:.0f}秒")


def hold(m, rows):
    """主と同じ holding(形ごと)。rows = [dict(id, sg, t, tf, brk, line_key, px, stop, tp)] -> 入る id の集まり。終わりの時刻は外へ出さない。"""
    U = pd.DataFrame(dict(id=[r["id"] for r in rows], side=["買い" if r["sg"] > 0 else "売り" for r in rows], t=[r["t"] for r in rows], e2_t="", tf_rank=[N.TFRANK[r["tf"]] for r in rows],
                          brk_t=[r["brk"] for r in rows], line_key=[r["line_key"] for r in rows], src="行", e2_status="入る", e2_px=[str(r["px"]) for r in rows], stop=[str(r["stop"]) for r in rows], tp=[str(r["tp"]) for r in rows]))
    H = N.holding(m, U)
    return {i for i, o in zip(U.id, H.opens) if o == "○"}


def table(out_path=None):
    G = pickle.loads((WORK / "grouped.pkl").read_bytes()); P = {}
    for p in WORK.glob("price*.pkl"): P.update(pickle.loads(p.read_bytes()))
    assert set(P) == set(G), (len(P), len(G))
    m1, c, d = A.load(); m = EI.arrays(m1); out = []
    for f in FORMS:
        keys = [k for k in sorted(G) if k[0] == f]
        ok = [k for k in keys if P[k]["状態"] == "○"]
        rows = [dict(id=f"{f}_{k[1]:05d}", sg=G[k]["sg"], t=P[k]["入る時刻"], tf=G[k]["線"]["tf"], brk=G[k]["brk"] or G[k]["sig"], line_key=f"{G[k]['線']['p']}:{G[k]['線']['line_id']}", px=P[k]["値段"], stop=P[k]["損切り"], tp=P[k]["利確"]) for k in ok]
        take = hold(m, rows)
        for k, h in zip(ok, rows):
            if h["id"] not in take: continue
            x, q = G[k], P[k]; r = x["線"]
            out.append(dict(id=h["id"], 形=f, 向き="買い" if x["sg"] > 0 else "売り", 線=r["name"], 線の足=r["tf"], 線の種類=r["type"], 線の表=r["p"], 線の場面=r["id"], 線の番号=r["line_id"], 線の数=x["線の数"],
                            点1_時刻=r["a_t"], 点1_値段=r["a_px"], 点2_時刻=r["b_t"], 点2_値段=r["b_px"], 線の値段=r["line_px"], 合図の時刻_utc=x["sig"], 抜けた時刻_utc=x["brk"], 触れた足_utc=x["touch"], もみ合いの始め_utc=x["box"],
                            入る時刻_utc=q["入る時刻"], 入る値段=q["値段"], 損切り=q["損切り"], 利確=q["利確"], 倍率=q["倍率"]))
        print(f, "合図をまとめた後", len(keys), pd.Series([P[k]["状態"] for k in keys]).value_counts().to_dict(), "持っている間で外した", len(ok) - len(take), "表の行", len(take))
    X = pd.DataFrame(out).sort_values(["形", "入る時刻_utc", "id"])
    (out_path or TAB / "step_kb_scenes.csv.gz").write_bytes(gzip.compress((NOTE + X.to_csv(index=False, lineterminator="\n")).encode(), mtime=0))
    y = np.where(X.入る時刻_utc < "2023-02-01", "前の年", "後の年")
    print(X.groupby(["形", y]).size().to_string())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); a = sys.argv[1:]
    if a == ["cand"]: cand()
    elif a == ["group"]:
        G = grouped(); (WORK / "grouped.pkl").write_bytes(pickle.dumps(G)); print("まとめた後", pd.Series([k[0] for k in G]).value_counts().to_dict())
    elif a[:1] == ["price"] and len(a) == 4: price_run(float(a[1]), int(a[2]), int(a[3]))
    elif a == ["table"]: table()
    else: print(__doc__)
