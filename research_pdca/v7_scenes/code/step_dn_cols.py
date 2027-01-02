"""実験。観測専用 / READY通知不可 / 売買未使用。手順DN: 数える表の線の行(形=e2。三角以外)に K25_line と K09_mid を足す。勝ち負け・到達は読まない。
どちらも「入る時刻」までに閉じた足だけ。K25・K09 の元の列は変えない。行は消さない。

K25_line(CORE K25: 収束する2本の線の間では入らない):
  主の足(items45 の tf = M15/M5)と1つ上の足(M15→H1、M5→M15)で read.pattern の型が三角・くさび(左端より幅75%以下に縮む)の時、
  入る時刻の足の番号での上下の線の値段と、入る値段を比べる。間=× / 外で入る向きへ=○ / 外で逆へ=× 。2本が交わった後(幅0以下)と型なしは「収束なし」(○)。
  2つの足の両方にある時は 間 > 逆へ抜けた > 同じ向きへ抜けた の順で1つ。
  AI の仮: 抜けは入る値段の位置で決める(終値の抜けは read.state_of の時刻を別の列に)。型の名前が付かない2本は収束に数えない。
  H1 の線は ATR の添字を足の番号にそろえて読む(元の配列は H1 だけ ATR が短くずれる)。
K09_mid(1時間足でも戻りの帯か1時間足の線に届いたか): step_by_k09 の answer(K09_fix_wide の集合から日足・日足の帯を外した物)をそのまま使い、
  線 = read.levels の H1 の線、帯 = 確定した H1 の波の .382〜.618、近さ = 0.25×H1 ATR。窓は戻りの先から入る時刻までの5分足。
python -B step_dn_cols.py chunk | table | pics"""
import importlib.util
import inspect
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dn")
CONV = ("上昇三角", "下降三角", "対称三角", "上昇ウェッジ", "下降ウェッジ")
UPPER_TF = dict(M5="M15", M15="H1")
OK, NG = "○", "×"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AU = _load("dnau", "step_au_table.py"); Y = _load("dnby", "step_by_k09.py")
read, np, pd = AU.read, AU.np, AU.pd
v6h = read.v6h


def h1_levels():
    """read.levels の足の並びを H1 だけにした物(H1 の線は他の足に左右されない。速くするだけ)。"""
    src = inspect.getsource(read.levels); a = 'for tf in ("H4", "H1", "M15"):'; assert a in src
    ns = dict(read.__dict__); exec(src.replace(a, 'for tf in ("H1",):'), ns); return ns["levels"]


H1LEVELS = h1_levels()


def load():
    m1, c = AU.S.load(AU.CACHE); assert str(m1.t.max()) < AU.END
    d = read.prep(c)
    atr = dict(d.X["atr"])
    for tf in ("H4", "H1"): atr[tf] = np.r_[np.full(d.off.get(tf, 0), np.nan), atr[tf]]      # 足の番号にそろえた ATR
    d2 = read.D(d.arr, d.end, atr); d2.off = {"H4": 0, "H1": 0}
    return d, d2


def rows():
    T = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, dtype=str, keep_default_na=False,
                    usecols=["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "線の種類", "数える組", "K09", "K25"])
    T = T[(T["形"] == "e2") & (T["線の種類"] != "三角")].reset_index(drop=True)
    it = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", usecols=["id", "tf"]) for p in ("halfyear", "2y_extra")]).set_index("id").tf
    T["tf"] = T.id.map(it); assert T.tf.isin(list(UPPER_TF)).all(), T.tf.unique()
    return T


def k25_tf(d, d2, T, tf, sg, price):
    x = d2 if tf == "H1" else d
    q = read.pattern(x, T, tf)
    if q["name"] not in CONV: return dict(state="収束なし", name=q["name"], up="", dn="", brk="")
    n = x.n_at(tf, T); U, D = q["U"], q["Dn"]; u, l = float(v6h.at(U, n)), float(v6h.at(D, n))
    if not u - l > 0: return dict(state="収束なし", name=q["name"] + "(2本が交わった後)", up=round(u, 3), dn=round(l, 3), brk="")
    side = 1 if price > u else -1 if price < l else 0
    brk = ""
    if side:
        st = read.state_of(x, T, tf, U if side > 0 else D, side, int((U if side > 0 else D)[2]) + read.WING[tf] + 1)
        if st["state"] not in ("抜けていない", "抜け失敗"): brk = st["brk_t"]
    state = "間" if not side else "同じ向きへ抜けた" if side == sg else "逆へ抜けた"
    return dict(state=state, name=q["name"], up=round(u, 3), dn=round(l, 3), brk=brk)


def k09_mid(d, d2, B, T, sg):
    n5 = d.n_at("M5", T); close = float(d.arr["M5"][3][n5 - 1])
    q = read.pull(d, T, sg); ext = ext_t = None
    if q["found"]:                                                            # checks.base_point と同じ
        ext, ext_t = q["px"], q["t"]
        if q["broken"]:
            end = d.end["M5"]; j = int(np.searchsorted(end[:n5], np.datetime64(q["t"], "ns"), "left"))
            px = d.arr["M5"][2 if sg > 0 else 1][j:n5]; k = j + int(np.argmin(px) if sg > 0 else np.argmax(px))
            ext, ext_t = float(d.arr["M5"][2 if sg > 0 else 1][k]), str(end[k])[:16]
    nh = d.n_at("H1", T); atr = float(d2.X["atr"]["H1"][nh - 1])
    lines = sorted({round(float(v["px"]), 3) for v in H1LEVELS(d, T, raw=True) if v["tf"] == "H1"})
    m5 = B["M5"]; a = n5
    if ext is not None: a = min(int(np.searchsorted(m5["end"], np.datetime64(ext_t, "ns"), "left")), n5 - 1)
    # H1 の波の帯(step_by_k09.context の4時間足の帯と同じ式)
    b = B["H1"]; n = Y.R.n_at(b, T); H, L = HP; end, start = (H, L) if sg > 0 else (L, H); end = end[end + Y.C.WING["H1"] <= n - 1]; z = None
    if len(end):
        e = int(end[-1]); s = start[start < e]
        if len(s):
            pe = b["h"][e] if sg > 0 else b["l"][e]; ps = b["l"][s[-1]] if sg > 0 else b["h"][s[-1]]
            z = sorted(pe - (pe - ps) * k for k in Y.C.LEG)
    c = dict(sg=sg, f=dict(extreme=ext, h4_lines=lines, close=close), winx=(m5, a, n5), tol_mine=Y.C.TOL * atr, d_mine=[], zone=z)
    v, got = Y.answer(c, {"a", "b", "f"})
    name, px, ago = Y.best(got, ext)
    ren = lambda s: s.replace("4時間足の線", "1時間足の線").replace("(H4の波)", "(1時間足の波)")
    return dict(K09_mid=v, K09_mid_name=ren(name), K09_mid_px=px, K09_mid_bars_ago_M5=ago,
                K09_mid_got="、".join(ren(g[0]) + ("" if g[1] is None else f" {g[1]:.3f}") for g in got),
                K09_mid_zone="" if z is None else f"{z[0]:.3f}〜{z[1]:.3f}", K09_mid_extreme="" if ext is None else round(float(ext), 3))


def one(d, d2, B, r):
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; price = float(r["入る値段"])
    o = dict(id=r["id"])
    got = {}
    for key, tf in (("main", r["tf"]), ("upper", UPPER_TF[r["tf"]])):
        g = k25_tf(d, d2, T, tf, sg, price); got[key] = g
        o.update({f"K25_{key}_tf": tf, f"K25_{key}_state": g["state"], f"K25_{key}_name": g["name"], f"K25_{key}_upper": g["up"], f"K25_{key}_lower": g["dn"], f"K25_{key}_brk_t": g["brk"]})
    order = ("間", "逆へ抜けた", "同じ向きへ抜けた", "収束なし")
    key = min(got, key=lambda k: (order.index(got[k]["state"]), k != "main")); st = got[key]["state"]
    o.update(K25_line=NG if st in ("間", "逆へ抜けた") else OK, K25_line_state=st, K25_line_from="" if st == "収束なし" else o[f"K25_{key}_tf"])
    o.update(k09_mid(d, d2, B, T, sg))
    return o


def prepare():
    global HP
    d, d2 = load()
    B = {tf: dict(end=d.end[tf], **dict(zip("ohlc", d.arr[tf]))) for tf in ("M5", "H1")}      # 1分足を読み直さず、同じ足を使う
    HP = Y.C.pivots(B["H1"], Y.C.WING["H1"])
    return d, d2, B


def chunk():
    t0 = time.time(); p = WORK / "done.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    d, d2, B = prepare()
    for r in rows().to_dict("records"):
        if r["id"] in done: continue
        done[r["id"]] = one(d, d2, B, r)
        if time.time() - t0 > 45: break
    p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(rows()), f"{time.time() - t0:.0f}秒")


def table():
    done = pickle.loads((WORK / "done.pkl").read_bytes()); T = rows(); assert set(T.id) == set(done)
    X = T[["id", "形", "数える組", "向き", "入る時刻_utc", "K25", "K09"]].rename(columns={"K25": "K25_cy", "K09": "K09_cy"})
    X = X.merge(pd.DataFrame([done[i] for i in T.id]), on="id", validate="one_to_one")
    F = pd.read_csv(TAB / "step_cx2b_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)[["id", "K25_fix"]]
    K = pd.read_csv(TAB / "step_ck_items.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "K09"]).rename(columns={"K09": "K09_ck"})
    X = X.merge(F, on="id", how="left").merge(K, on="id", how="left")
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DN。K25_line・K09_mid は入る時刻までの足だけ。勝ち負けは無い。作り方 code/step_dn_cols.py。\n"
    (TAB / "step_dn_cols.csv.gz").write_bytes(__import__("gzip").compress((head + X.to_csv(index=False)).encode(), mtime=0))
    for nm, z in (("全部", X), ("主", X[X["数える組"] == "主"])):
        print(nm, len(z), "| state", z.K25_line_state.value_counts().to_dict(), "| 今の K25 が対象外", int((z.K25_fix == "対象外").sum()))
        a = z[z.K25_fix.isin([OK, NG])]
        print("  今の答えがある", len(a), "| うち収束あり", int((a.K25_line_state != "収束なし").sum()), "そのうち違う", int(((a.K25_line_state != "収束なし") & (a.K25_line != a.K25_fix)).sum()),
              "| 収束なし", int((a.K25_line_state == "収束なし").sum()), "そのうち今は×", int(((a.K25_line_state == "収束なし") & (a.K25_fix == NG)).sum()))
        print("  K09_mid", z.K09_mid.value_counts().to_dict(), "| K09(今の表)×K09_mid", (z.K09_ck + "/" + z.K09_mid).value_counts().to_dict())
    side = X[X.K25_line_state.isin(["同じ向きへ抜けた", "逆へ抜けた"])]
    nobrk = sum(getattr(r, f"K25_{'main' if r.K25_line_from == r.K25_main_tf else 'upper'}_brk_t") == "" for r in side.itertuples())
    print("外にいる行", len(side), "うち終値の抜けが無い", nobrk, "| 収束を拾った足", X.K25_line_from[X.K25_line_from != ""].value_counts().to_dict())
    print("型の名前(収束あり)", pd.concat([X.K25_main_name[X.K25_main_state != "収束なし"], X.K25_upper_name[X.K25_upper_state != "収束なし"]]).value_counts().to_dict())


if __name__ == "__main__":
    {"chunk": chunk, "table": table}[sys.argv[1]]()
