"""実験。観測専用 / 売買未使用。IDEA_SPEC の L1〜L14(線・節目の列)を主の 1,693 場面に足す。勝ち負けは読まない・計算しない。
python3 -B step_ix_l.py build              -> ../tables/step_ix_l.csv.gz(直した列の前の答えは <列>_前 に残す)
python3 -B step_ix_l.py cut 始め 数        (入る時刻以後に始まる1分足を消して作り直し、違いを数える。60場面)
python3 -B step_ix_l.py mirror 始め 数     (値段を上下に逆にし向きも逆にして作り直し、違いを数える。軸は5円の整数倍。A の組の番号で分ける)
python3 -B step_ix_l.py test [1〜7]         (手の答え step_ix_l_check・鏡・後の足を消す、の全部。1 分に収める時は test 1 〜 test 7 に分ける:1=手 2〜4=鏡(軸の組 4・2・2) 5〜7=後の足 20 場面ずつ)
穴と市場の休みは step_ix_base.py の決め(HOLES・穴にかかる)だけを使う。"""
import gzip
import io
import itertools
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ix2/ix1721")
OUT = TAB / "step_ix_l.csv.gz"
sys.path.insert(0, str(HERE / "code"))
import step_ix_base as IX                               # noqa: E402  穴の決めはここだけ
END = pd.Timestamp("2024-02-01")
PIP, EPS = .01, 1e-9
MIN5 = np.timedelta64(5, "m"); NS = lambda s: np.datetime64(s, "ns")
# step_ix_base の決めを「a+1分 < 使う窓の終わり かつ b > 窓の始まり」の組にした物(step_ix_bsbe が L.HOLES を読む)
HOLES = [(np.datetime64(x + pd.Timedelta("1min"), "ns"), np.datetime64(y, "ns")) for x, y in IX.HOLES]
COLS = [f"L{i}" for i in range(1, 15)]


def rd(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


# ---------------- 1分足と足 ----------------
def load_m1():
    p = WORK / "m1.npz"
    if not p.exists():
        parts = []
        for y in (2022, 2023, 2024):
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"], chunksize=50000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); k = (t < END).values
                x = ch.loc[k, ["BidOpen", "BidHigh", "BidLow", "BidClose"]].copy(); x["t"] = t[k].values; parts.append(x)
                if not k.all(): break
        m = pd.concat(parts).sort_values("t").drop_duplicates("t")
        assert m.t.max() < END
        WORK.mkdir(parents=True, exist_ok=True)
        np.savez(p, t=m.t.values.astype("datetime64[ns]"), o=m.BidOpen.values, h=m.BidHigh.values, l=m.BidLow.values, c=m.BidClose.values)
    z = np.load(p)
    return pd.DataFrame(dict(t=z["t"], o=z["o"], h=z["h"], l=z["l"], c=z["c"]))


def day_key(t):
    """取引の日(22:00 UTC 区切り)。土曜は金曜、日曜は月曜へ。t は DatetimeIndex。"""
    d = (t + pd.Timedelta("2h")).normalize()
    w = d.dayofweek
    return d + pd.to_timedelta(np.where(w == 6, 1, np.where(w == 5, -1, 0)), unit="D")


def pack(g, end, start):
    b = {k: g[k].values.astype(float) for k in "ohlc"}; b["end"] = np.asarray(end, "datetime64[ns]"); b["start"] = np.asarray(start, "datetime64[ns]")
    pc = np.r_[b["c"][0], b["c"][:-1]]
    b["atr"] = pd.Series(np.maximum(b["h"], pc) - np.minimum(b["l"], pc)).ewm(alpha=1 / 14, adjust=False).mean().values
    return b


def agg(m, key):
    return m.groupby(key).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))


def build_bars(m):
    t = pd.DatetimeIndex(m.t.values); B = {}
    for tf, mins in (("M5", 5), ("M15", 15), ("H1", 60)):
        dur = pd.Timedelta(minutes=mins); g = agg(m, t.floor(dur)); B[tf] = pack(g, g.index + dur, g.index)
    # 4時間足は own.bars と同じ(ニューヨーク時間+7時間を4時間で区切る。金曜17時NY以後に始まる足は捨てる)
    ny = t.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    g = agg(m, ny.floor("4h"))
    utc = lambda x: (x - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    st, en = utc(pd.DatetimeIndex(g.index)), utc(pd.DatetimeIndex(g.index) + pd.Timedelta("4h"))
    s_ny = st.tz_localize("UTC").tz_convert("America/New_York")
    keep = ~np.asarray((s_ny.dayofweek == 4) & (s_ny.hour >= 17))
    B["H4"] = pack(g[keep], en[keep], st[keep])
    # 日足・週足(1時間足から。v4 の daily_weekly と同じ区切り)
    h1 = B["H1"]; start = pd.DatetimeIndex(h1["end"]) - pd.Timedelta("1h")
    x = pd.DataFrame({k: h1[k] for k in "ohlc"}); day = day_key(start)
    g = agg(x, day); B["D"] = pack(g, g.index + pd.Timedelta("22h"), g.index - pd.to_timedelta(np.where(g.index.dayofweek == 0, 48, 2), unit="h")); B["D"]["key"] = g.index.values.astype("datetime64[ns]")
    mon = day - pd.to_timedelta(day.dayofweek, unit="D")
    g = agg(x, mon); B["W"] = pack(g, g.index + pd.Timedelta("4D22h"), g.index - pd.Timedelta("2D")); B["W"]["key"] = g.index.values.astype("datetime64[ns]")
    B["m1"] = (m.t.values.astype("datetime64[ns]"), m.o.values)
    B["m1hl"] = (m.h.values, m.l.values)
    return B


def nclosed(b, T):
    return int(np.searchsorted(b["end"], T, "right"))


def pivots(b, k, n):
    """左右 k 本の山・谷(同じ値は両方)。j+k が n 本の中で閉じている物。-> (山の番号, 谷の番号)"""
    def side(a):
        s = pd.Series(a[:n]); mx = s.rolling(2 * k + 1, center=True).max().values
        return np.flatnonzero(a[:n] >= mx)
    return side(b["h"]), side(-b["l"])


def holed(a, z):
    """a = 使う一番古い足の始まり、z = 使う一番新しい足の閉じた時刻(step_ix_base.穴にかかる)。"""
    return IX.穴にかかる(a, z)


def merge_same(P, px, 反対):
    """同じ値段のとなり合う山(谷)は 1 つ(直し 1 の 7・直し 2 の 18)。M16(step_ix_m2.merge_same)と同じ決め: 前に残した物と同じ値で、
    その 2 つの間(両端の足は含めない)に反対側の山谷が無ければ落とす(古い方を残す)。反対 = 反対側の山谷の足の番号。"""
    out = []
    for k in (int(x) for x in P):
        if out and abs(px[k] - px[out[-1]]) <= EPS and not any(out[-1] < j < k for j in 反対): continue
        out.append(k)
    return out


# ---------------- L8: 同じ 5 分足の中の先後(直し 3 の 33) ----------------
def order_in_bar(B, j):
    """5分足 j の高値と安値のどちらが先に付いたか(1分足で、その値が初めて付いた分を比べる)。-> "h" / "l" / ""(同じ 1 分で分からない)"""
    t = B["m1"][0]; h, l = B["m1hl"]; e = B["M5"]["end"][j]
    i0, i1 = int(np.searchsorted(t, e - MIN5, "left")), int(np.searchsorted(t, e, "left"))
    x, y = int(np.argmax(h[i0:i1])), int(np.argmin(l[i0:i1]))
    return "h" if x < y else "l" if y < x else ""


def merge_seq(seq, val):
    """merge_same と同じ決めを、時間の順に並べた [(足の番号, 側)] に当てる(同じ足の中の先後も「間」に数える)。val = {側: 値の並び}。"""
    out, last = [], {}
    for n, (j, k) in enumerate(seq):
        if k in last:
            m = last[k]
            if abs(val[k][j] - val[k][seq[m][0]]) <= EPS and not any(u != k for _, u in seq[m + 1:n]): continue
        last[k] = n; out.append((j, k))
    return out


def count_stages(B, bb, tt, val, 買い):
    """戻りの段の数。bb = 先に来るべき側(買いは谷)の足の番号、tt = 反対側。-> (段の数, [(a の足, b の足)], 同じ 1 分で先後が分からない足)
    同じ足に両方ある時は 1 分足の先後で並べる。分からない足は両方の順で数え、少ない方(どちらの順でも数えられる段だけ。分からない組は数えない)。"""
    order = {j: order_in_bar(B, j) for j in set(bb) & set(tt)}
    unk = sorted(j for j, v in order.items() if not v)
    a_value = "l" if 買い else "h"
    best = None
    for ch in itertools.product((True, False), repeat=len(unk)):
        a_first = {j: v == a_value for j, v in order.items() if v}; a_first.update(zip(unk, ch))
        seq = sorted([(j, "a") for j in bb] + [(j, "b") for j in tt], key=lambda e: (e[0], 0 if (e[1] == "a") == a_first.get(e[0], True) else 1))
        have, pts = None, []
        for j, k in merge_seq(seq, val):
            if k == "a": have = j
            elif have is not None: pts.append((have, j)); have = None
        rank = (len(pts), sum(x == y and x in unk for x, y in pts))
        if best is None or rank < best[0]: best = (rank, pts)
    return best[0][0], best[1], unk


# ---------------- 場面の材料(前の表) ----------------
def materials():
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"][["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"]].reset_index(drop=True)
    assert len(M) == 1693
    fr = rd("step_fr7_cols.csv.gz").set_index("id"); e2 = rd("step_bj_e2.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id"); tc = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
    
    I = pd.concat([rd(f"items45_{p}.csv.gz").assign(p=p) for p in ("halfyear", "2y_extra")]).set_index("id")
    S = pd.concat([pd.read_csv(TAB / (f"scene_lines_{p}.csv.gz" if (TAB / f"scene_lines_{p}.csv.gz").exists() else f"scene_lines_{p}.csv"), comment="#", dtype=str, keep_default_na=False).assign(p=p) for p in ("halfyear", "2y_extra")])
    S = S.sort_values(["after_touch_t", "time_utc"], kind="stable"); G = {k: v for k, v in S.groupby(["p", "line_id", "side"])}
    d65 = rd("step_d65_lines.csv.gz").set_index("id")
    out = []
    for r in M.to_dict("records"):
        i = r["id"]; x = fr.loc[i]
        assert x["入る時刻_utc"] == r["入る時刻_utc"]
        q = dict(r, brk=x["抜けの始まり"], conf=x["確かめた足"], ret=x["戻りの始まり"])
        if r["形"] == "c_cf":
            b = bl.loc[i.split("_")[0]]; side = tc.at[i.split("_")[0], "確かめ_向き"]; k = "upper" if side == "上" else "lower"
            assert (side == "上") == (r["向き"] == "買い")
            q.update(kind="三角", name="三角の線", stf=b.tf, ltf=b.tf, a_t=b[f"{k}_a_t"], a_px=float(b[f"{k}_a_px"]), b_t=b[f"{k}_b_t"], b_px=float(b[f"{k}_b_px"]),
                     upper=k == "upper", line_now=None, e2_bot="", e2_top="")
        else:
            it = I.loc[i]; g = G[(it.p, it.rep_line_id, r["向き"])]; s = g[g.id.isin(it.scene_ids.replace("/", " ").split())].iloc[0]
            assert i not in d65.index or d65.at[i, "線の種類"] == s["name"], (i, s["name"])
            kind = {"1": "斜め", "2": "首", "3": "首", "4": "水平", "5": "水平"}[s["type"]]
            assert e2.at[i, "e2_t"] == r["入る時刻_utc"]
            q.update(kind=kind, name=s["name"], stf=it.tf, ltf=s.tf, a_t=s.a_t, a_px=float(s.a_px), b_t=s.b_t, b_px=float(s.b_px), line_px=float(s.line_px),
                     upper=r["向き"] == "買い", line_now=float(e2.at[i, "e2_line_px"]), e2_bot=e2.at[i, "e2_bottom_px"], e2_top=e2.at[i, "e2_peak_px"])
        out.append(q)
    return out


def line_fns(B, q):
    """-> (場面の線の足の番号 k での値段, 5分足の番号 j での値段, 線の始まりの足の番号, 傾き/本)"""
    b = B[q["ltf"]]; ia = int(np.searchsorted(b["end"], NS(q["a_t"]), "left"))
    if q["kind"] in ("斜め", "三角"):
        ib = int(np.searchsorted(b["end"], NS(q["b_t"]), "left")); sl = (q["b_px"] - q["a_px"]) / (ib - ia); v = q["a_px"]
    else:
        sl = 0.0; v = q["line_px"]
    at_k = lambda k: v + sl * (k - ia)
    at_j = lambda j: at_k(int(np.searchsorted(b["end"], B["M5"]["end"][j], "left")))
    return at_k, at_j, ia, sl


def prev_of(B, tf, key):
    """key(取引の日、週なら月曜)より前に閉じた最後の足。-> (高値, 安値, 穴にかかるか) か None"""
    b = B[tf]; n = int(np.searchsorted(b["key"], key, "left"))
    if tf == "D":
        p = pd.Timestamp(key) - pd.Timedelta(days=3 if pd.Timestamp(key).dayofweek == 0 else 1)   # 暦の上の前の平日
        a, z = p - pd.Timedelta(hours=48 if p.dayofweek == 0 else 2), p + pd.Timedelta("22h")   # 月曜は土曜 0 時から
    else:
        p = pd.Timestamp(key) - pd.Timedelta(days=7)
        a, z = p - pd.Timedelta("2D"), p + pd.Timedelta("4D22h")                                  # 週は土曜 0 時から
    if n == 0: return None
    return float(b["h"][n - 1]), float(b["l"][n - 1]), holed(NS(a), NS(z))


def keys(t, 入る時=False):
    """t が属する取引の日と週。足の閉じた時刻はその足の日(1 分戻す)。入る時刻は、ちょうど 22:00 なら新しい日が始まったと見る(直し 2 の 19)。"""
    d = day_key(pd.DatetimeIndex([pd.Timestamp(t) - pd.Timedelta("0min" if 入る時 else "1min")]))[0]
    return NS(d), NS(d - pd.Timedelta(days=d.dayofweek)), d


# ---------------- 1 場面 ----------------
def one(B, q):
    o = dict(id=q["id"], 形=q["形"], 向き=q["向き"], 入る時刻_utc=q["入る時刻_utc"])
    sg = 1 if q["向き"] == "買い" else -1; T = NS(q["入る時刻_utc"])
    E, S, TP = float(q["入る値段"]), float(q["損切り"]), float(q["利確"])
    m5 = B["M5"]; e5 = m5["end"]; n5 = nclosed(m5, T)
    brk = int(np.searchsorted(e5, NS(q["brk"]), "left")); conf = int(np.searchsorted(e5, NS(q["conf"]), "left"))
    assert e5[brk] == NS(q["brk"]) and brk <= conf < n5, (q["id"], brk, conf, n5)
    brk_start = e5[brk] - MIN5
    at_k, at_j, ia, sl = line_fns(B, q)
    lt = B[q["ltf"]]; st = B[q["stf"]]
    line_now = at_j(n5 - 1) if q["line_now"] is None else q["line_now"]
    o["線の種類"] = q["name"]; o["場面の足"] = q["stf"]; o["線の足"] = q["ltf"]; o["線の値段_入る時"] = round(line_now, 3)
    o["線_計算し直し_差pips"] = round(100 * (at_j(n5 - 1) - line_now), 2)

    def put(k, v, why="", **mat):
        o[k] = v; o[k + "_理由"] = why
        for a, b in mat.items(): o[f"{k}_{a}"] = b

    # L1
    hit = {}; bars = {}; tol = {}
    for tf in ("H1", "H4", "D"):
        b = B[tf]; n = nclosed(b, T); H, L = pivots(b, 5, n); lo = n - 250; bars[tf] = min(n, 250)
        px = np.r_[b["h"][H[(H >= max(lo, 5))]], b["l"][L[(L >= max(lo, 5))]]]
        tol[tf] = .25 * float(b["atr"][n - 1])
        near = px[np.abs(px - line_now) <= tol[tf] + EPS]
        hit[tf] = "" if not len(near) else f"{near[np.argmin(np.abs(near - line_now))]:.3f}"
    put("L1", sum(v != "" for v in hit.values()), "", **{f"{t}の山谷": hit[t] for t in hit}, **{f"{t}の足の本数": bars[t] for t in bars}, **{f"{t}の幅pips": round(100 * tol[t], 1) for t in tol})

    # L2
    atr_s = float(st["atr"][nclosed(st, T) - 1])
    atr_b = float(st["atr"][nclosed(st, brk_start) - 1])
    if q["kind"] != "首":
        put("L2", "", "対象外: 首の線の場面でない", 首1="", 首2="", 端の傾き="")
    else:
        ja, jb = (int(np.searchsorted(lt["end"], NS(q[x]), "left")) for x in ("a_t", "b_t"))
        hi, low = (lt["h"], lt["l"]) if q["name"].startswith(("三尊", "二つの山")) else (-lt["l"], -lt["h"])   # 山の形はそのまま、底の形は上下を返す
        flip = 1 if q["name"].startswith(("三尊", "二つの山")) else -1
        atr_l = float(lt["atr"][nclosed(lt, brk_start) - 1])
        ends = round(sg * (q["b_px"] - q["a_px"]) / (jb - ja) / atr_l, 4)
        if holed(lt["start"][ja], T):
            put("L2", "", "分からない: データの穴をまたぐ", 首1="", 首2="", 端の傾き="")
        elif "尊" not in q["name"]:
            put("L2", "", "対象外: 二つの山・底は首の点が1つ", 首1="", 首2="", 端の傾き=ends)
        else:
            head = ja + 1 + int(np.argmax(hi[ja + 1:jb]))
            i1 = ja + 1 + int(np.argmin(low[ja + 1:head])); i2 = head + 1 + int(np.argmin(low[head + 1:jb]))
            p1, p2 = flip * low[i1], flip * low[i2]
            put("L2", round(sg * (p2 - p1) / (i2 - i1) / atr_l, 4), "", 首1=f"{p1:.3f}", 首2=f"{p2:.3f}", 端の傾き=ends)

    # L3
    nb = nclosed(lt, brk_start)                                      # 抜け始めの5分足が始まる前に閉じた線の足の本数
    if q["kind"] not in ("斜め", "三角"):
        put("L3", "", "対象外: 斜めの線の場面でない", まとめ="", 最後の触れから本数="", 触れた時刻="")
    elif holed(lt["start"][ia], T):
        put("L3", "", "分からない: データの穴をまたぐ", まとめ="", 最後の触れから本数="", 触れた時刻="")
    else:
        n = nclosed(lt, T); H, L = pivots(lt, 2, n); P = H if q["upper"] else L; px = lt["h"] if q["upper"] else lt["l"]
        tl = .1 * float(lt["atr"][nb - 1])
        ib = int(np.searchsorted(lt["end"], NS(q["b_t"]), "left"))
        cand = sorted({int(k) for k in P if ia <= k < nb and abs(px[k] - at_k(k)) <= tl + EPS} | {ia, ib})
        got = []
        for k in cand:
            if got and k - got[-1] < 4: got[-1] = k if k == ib else got[-1]; continue   # 4本未満は同じ触れ(AI の読み)
            got.append(k)
        # 主 = まとめない数(直し 1 の 6)。近い物(4 本未満)をまとめた数は L3_まとめ
        put("L3", len(cand), "", まとめ=len(got), 最後の触れから本数=nb - cand[-1], 触れた時刻=" ".join(str(lt["end"][k])[5:16] for k in cand))

    # L4
    if holed(lt["start"][ia], T):
        put("L4", "", "分からない: データの穴をまたぐ", 全部の本数="", 切った本数="")
    elif nb - ia < 1:
        put("L4", "", "対象外: 線の始まりから抜けるまでに足が無い", 全部の本数=0, 切った本数="")
    else:
        k = np.arange(ia, nb); v = np.array([at_k(int(j)) for j in k])
        cut = (np.minimum(lt["o"][k], lt["c"][k]) < v - EPS) & (np.maximum(lt["o"][k], lt["c"][k]) > v + EPS)
        put("L4", round(float(cut.mean()), 4), "", 全部の本数=len(k), 切った本数=int(cut.sum()))

    # L5
    dk, wk, _ = keys(e5[brk])
    pd_, pw_ = prev_of(B, "D", dk), prev_of(B, "W", wk)
    h1 = B["H1"]; n1 = nclosed(h1, brk_start); H, L = pivots(h1, 5, n1); H, L = H[H >= 5], L[L >= 5]
    lv = {}
    if pd_: lv.update(前日高=pd_[0], 前日安=pd_[1])
    if pw_: lv.update(前週高=pw_[0], 前週安=pw_[1])
    if len(H): lv["1時間の山"] = float(h1["h"][H[-1]])
    if len(L): lv["1時間の谷"] = float(h1["l"][L[-1]])
    c = m5["c"]
    crossed = [k for k, x in lv.items() if any(sg * (c[j] - x) > EPS and sg * (c[j - 1] - x) <= EPS for j in range(brk, conf + 1))]
    text = " ".join(f"{k}{v:.3f}" for k, v in lv.items())
    if not pd_ or not pw_ or pd_[2] or pw_[2] or holed(brk_start, e5[conf]):
        put("L5", "分からない", "前の日・前の週が無いか、データの穴にかかる", 節目=text, 越えた=" ".join(crossed), 順の側だけ="")
    else:
        put("L5", "○" if crossed else "×", "", 節目=text, 越えた=" ".join(crossed), 順の側だけ="○" if any(k.endswith(("高", "の山") if sg > 0 else ("安", "の谷")) for k in crossed) else "×")

    # L6
    n6 = nclosed(st, brk_start); cl = st["c"][:n6]; wid = 2 * float(st["atr"][n6 - 1]); mx = mn = cl[-1]; cnt = 0
    for j in range(n6 - 1, -1, -1):
        mx, mn = max(mx, cl[j]), min(mn, cl[j])
        if mx - mn > wid + EPS: break
        cnt += 1
    if holed(st["start"][n6 - cnt - 1 if n6 > cnt else 0], T): put("L6", "", "分からない: データの穴をまたぐ", 幅pips=round(100 * wid, 1))
    else: put("L6", cnt, "", 幅pips=round(100 * wid, 1))

    # L7・L8
    if not q["ret"]:
        for k in ("L7", "L8"): put(k, "", "対象外: 抜けた後、入るまでに線の帯へ戻っていない")
        o.update(L7_進んだ時刻="", L7_進んだ値段="", L7_戻った時刻="", L7_行きpips_本="", L7_戻りpips_本="", L8_点="")
    else:
        tch = int(np.searchsorted(e5, NS(q["ret"]), "left")); assert e5[tch] == NS(q["ret"]) and brk < tch < n5
        far = m5["h"] if sg > 0 else m5["l"]
        seg = sg * far[brk:tch]; p = brk + int(len(seg) - 1 - np.argmax(seg[::-1])); ext = float(far[p])
        adv, back = sg * (ext - at_j(brk)), sg * (ext - at_j(tch))
        o.update(L7_進んだ時刻=str(e5[p])[:16], L7_進んだ値段=f"{ext:.3f}", L7_戻った時刻=str(e5[tch])[:16])
        if holed(brk_start, T):
            put("L7", "", "分からない: データの穴をまたぐ"); o.update(L7_行きpips_本="", L7_戻りpips_本="")
        elif adv <= EPS or back <= EPS:
            put("L7", "", "分からない: 進んだ所が線の向こうに出ていない"); o.update(L7_行きpips_本="", L7_戻りpips_本="")
        else:
            va, vb = adv / (p - brk + 1), back / (tch - p)
            put("L7", round(float(vb / va), 4), ""); o.update(L7_行きpips_本=round(100 * va, 2), L7_戻りpips_本=round(100 * vb, 2))
        H, L = pivots(m5, 2, n5)
        top, bot = (H, L) if sg > 0 else (L, H)                       # 戻りの途中: まず戻り方向の先(買いは谷)、次に反対(山)
        vb_, vt_ = (m5["l"], m5["h"]) if sg > 0 else (m5["h"], m5["l"])
        bb, tt = [j for j in bot if p < j < tch], [j for j in top if p < j < tch]
        pairs, got, unk = count_stages(B, bb, tt, {"a": vb_, "b": vt_}, sg > 0)
        why = f"同じ1分に山と谷がある足 {' '.join(str(e5[j])[11:16] for j in unk)}(UTC)は先後が分からない。どちらの順でも数えられる段だけを数えた" if unk else ""
        if holed(brk_start, T): put("L8", "", "分からない: データの穴をまたぐ"); o["L8_点"] = ""
        else: put("L8", pairs, why); o["L8_点"] = " ".join(f"{str(e5[x])[11:16]}/{str(e5[y])[11:16]}" for x, y in got)

    # L9〜L12(入る日より前の日・週)
    dk, wk, day = keys(q["入る時刻_utc"], 入る時=True)
    pd_, pw_ = prev_of(B, "D", dk), prev_of(B, "W", wk)
    def place(x):
        h, l = x[0], x[1]; lead, far_ = (h, l) if sg > 0 else (l, h)
        if sg * (E - lead) > EPS: return 2
        return 1 if sg * (E - (h + l) / 2) > EPS and sg * (E - far_) >= -EPS else 0
    wk9 = place(pw_) if pw_ and not pw_[2] else ""
    if pd_ and not pd_[2]: put("L9", place(pd_), "", 前日高=f"{pd_[0]:.3f}", 前日安=f"{pd_[1]:.3f}", 前の週=wk9)
    else: put("L9", "", "分からない: 前の日が無いか穴にかかる", 前日高="", 前日安="", 前の週=wk9)
    ok = pd_ and pw_ and not pd_[2] and not pw_[2]
    lv = dict(前日高=pd_[0], 前日安=pd_[1], 前週高=pw_[0], 前週安=pw_[1]) if ok else {}
    if ok:
        names = ("前日高", "前週高") if sg > 0 else ("前日安", "前週安")
        btw = [f"{k}{lv[k]:.3f}" for k in names if sg * (lv[k] - E) > EPS and sg * (TP - lv[k]) > EPS]
        put("L10", "有" if btw else "無", "", 間の線=" ".join(btw), 前週高=f"{pw_[0]:.3f}", 前週安=f"{pw_[1]:.3f}")
        lo, hi = sorted((S, S - sg * 5 * PIP))
        near = [f"{k}{v:.3f}" for k, v in lv.items() if lo - EPS <= v <= hi + EPS]
        h = np.ceil((lo - EPS) * 2) / 2
        if h <= hi + EPS: near.append(f"50銭{h:.3f}")
        put("L11", "有" if near else "無", "", 近い物=" ".join(near))
    else:
        put("L10", "分からない", "前の日・前の週が無いか、データの穴にかかる", 間の線="", 前週高="", 前週安="")
        put("L11", "分からない", "前の日・前の週が無いか、データの穴にかかる", 近い物="")
    lo, hi = sorted((E, TP)); big = [x for x in range(100, 200, 5) if lo + EPS < x < hi - EPS]
    put("L12", "有" if big else "無", "", 大台=" ".join(str(x) for x in big))

    # L13: 週と月曜の始まりは「土曜 0 時(UTC)より後の最初の足」(直し 1 の 6。夏時間の日曜 21:00 の開きを落とさない)。ほかの日は前の日の 22:00 から
    mt, mo = B["m1"]
    wstart = NS(pd.Timestamp(wk) - pd.Timedelta("2D")); dstart = wstart if day.dayofweek == 0 else NS(day - pd.Timedelta("2h"))
    i1, i2 = int(np.searchsorted(mt, dstart, "left")), int(np.searchsorted(mt, wstart, "left"))
    if i1 >= len(mt) or i2 >= len(mt) or mt[i1] >= T or mt[i2] >= T:
        put("L13", "", "分からない: その日の足がまだ無い", 日の始値="", 週の始値="")
    elif holed(dstart, mt[i1]) or holed(wstart, mt[i2]):
        put("L13", "", "分からない: 始値がデータの穴にかかる", 日の始値="", 週の始値="")
    else:
        do, wo = float(mo[i1]), float(mo[i2])
        put("L13", int(sg * (E - do) > EPS) + int(sg * (E - wo) > EPS), "", 日の始値=f"{do:.3f}", 週の始値=f"{wo:.3f}")

    # L14
    n1 = nclosed(h1, T); a1 = float(h1["atr"][n1 - 1]); height = ""
    if q["e2_bot"] and q["e2_top"]: height = round(abs(float(q["e2_top"]) - float(q["e2_bot"])) / a1, 4)
    if holed(T - np.timedelta64(14, "h"), T): put("L14", "", "分からない: データの穴をまたぐ", 損切り幅pips="", ATR1h_pips="", 型の高さ比="")
    else: put("L14", round(abs(E - S) / a1, 4), "", 損切り幅pips=round(100 * abs(E - S), 1), ATR1h_pips=round(100 * a1, 1), 型の高さ比=height)
    return o


HEAD = ("# 実験。観測専用 / 売買未使用。L1〜L14(IDEA_SPEC の線・節目の列)。主の 1,693 場面。勝ち負けは無い。作り方 code/step_ix_l.py。"
        " 使った表と列: step_dw7_main(id,形,向き,入る時刻_utc,入る値段,損切り,利確,組_合わせ) step_fr7_cols(抜けの始まり,確かめた足,戻りの始まり)"
        " step_bj_e2(e2_line_px,e2_bottom_px,e2_peak_px) step_bl_tri(tf,upper/lower_a_t,a_px,b_t,b_px) step_cx2_tri_confirmed(確かめ_向き) items45_halfyear・2y_extra(tf,rep_line_id,time_utc)"
        " scene_lines_halfyear・2y_extra(type,name,tf,a_t,a_px,b_t,b_px,line_px) step_d65_lines(線の種類 = 照らすだけ)。値段は data/ohlc/fxcm_m1/USDJPY_m1_2022〜2024(2024-02-01 より前だけ)。"
        " L10・L11・L12 は 有・無(良いはずの側は 無)。L3=触れた数(まとめない)、L3_まとめ=4本未満を 1 つにした数。L7 の起点は線の値段。L8 は間に反対側の山谷が無い同じ値段の山谷だけを 1 つにする(直し 2 の 18)。L9〜L13 は、入る時刻がちょうど 22:00 なら新しい日が始まったと見る(直し 2 の 19)。"
        "L9 は前の日だけ(前の週は L9_前の週)。L13 の週と月曜の始まりは土曜 0 時(UTC)より後の最初の足。穴は step_ix_base.HOLES の 1 つだけ(市場の休みは分からないにしない)。L8 は、同じ 5 分足に山と谷がある時は 1 分足の先後で並べ、同じ 1 分で分からない組は数えない(直し 3 の 33。1 分足の先後は初めてその値が付いた分で比べる=AI の仮)。"
        "<列>_前 = 直し 1 の前の答え、<列>_前2 = 直し 2 の前の答え、<列>_前3 = 直し 3 の前の答え。\n")


def frame(rows):
    X = pd.DataFrame(rows)
    front = ["id", "形", "向き", "入る時刻_utc", "線の種類", "場面の足", "線の足", "線の値段_入る時", "線_計算し直し_差pips"]
    rest = []
    for k in COLS:
        rest += [k, k + "_理由"] + [c for c in X.columns if c.startswith(k + "_") and c != k + "_理由"]
    return X[front + rest]


def text(X):
    return X.to_csv(index=False, lineterminator="\n")


MAIN = COLS


def with_prev(X):
    """<列>_前(直し 1 の前)と <列>_前2(直し 2 の前)はそのまま写す。今の表と違う列は、その答えを <列>_前3 に残す(直し 3。_前3 がもう有る列はそのまま写す)。"""
    if not OUT.exists(): return X
    old = pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False).set_index("id")
    new = pd.read_csv(io.StringIO(text(X)), dtype=str, keep_default_na=False).set_index("id")
    assert list(old.index) == list(new.index)
    for k in MAIN:
        v3 = old[k + "_前3"] if k + "_前3" in old.columns else old[k] if not same_col(old[k], new[k]) else None
        if v3 is not None: X.insert(list(X.columns).index(k) + 1, k + "_前3", v3.values)
        for s in ("_前2", "_前"):
            if k + s in old.columns: X.insert(list(X.columns).index(k) + 1, k + s, old[k + s].values)
    return X


def same_col(a, b):
    x, y = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce")
    return bool(((a == b) | ((x - y).abs() < 1e-9)).all())


# ---------------- 鏡の試し ----------------
SWAP = {"三尊の首": "逆三尊の首", "二つの山の首": "二つの底の首"}
SWAP.update({v: k for k, v in list(SWAP.items())})


def axis(q):
    return 5 * round(float(q["入る値段"]) / 5)


def mirror_m1(m, A):
    r = lambda v: np.round(2 * A - v, 6)
    return pd.DataFrame(dict(t=m.t.values, o=r(m.o.values), h=r(m.l.values), l=r(m.h.values), c=r(m.c.values)))


def mirror_q(q, A):
    r = lambda p: p if p in (None, "") else f"{2 * A - float(p):.6f}" if isinstance(p, str) else round(2 * A - p, 6)
    y = dict(q, 向き={"買い": "売り", "売り": "買い"}[q["向き"]], 入る値段=r(q["入る値段"]), 損切り=r(q["損切り"]), 利確=r(q["利確"]),
             a_px=r(q["a_px"]), b_px=r(q["b_px"]), line_now=r(q["line_now"]), upper=not q["upper"], name=SWAP.get(q["name"], q["name"]),
             e2_bot=r(q["e2_top"]), e2_top=r(q["e2_bot"]))
    if "line_px" in q: y["line_px"] = r(q["line_px"])
    return y


def mirror_check(Q, m, start=0, count=99):
    full = build_bars(m); groups = sorted({axis(q) for q in Q}); n = 0; bad = {}
    keys_ = MAIN + ["L3_まとめ", "L9_前の週"]
    for A in groups[start:start + count]:
        Bm = build_bars(mirror_m1(m, A))
        for q in (q for q in Q if axis(q) == A):
            x, y = one(full, q), one(Bm, mirror_q(q, A)); n += 1
            for k in keys_:
                a, b = str(x[k]), str(y[k])
                if a != b and not (k in ("L2", "L4", "L7", "L14") and a and b and abs(float(a) - float(b)) < 2e-4): bad.setdefault(k, []).append((q["id"], a, b))
    print("鏡: 軸", groups[start:start + count], "(全部の軸", len(groups), "つ) 場面", n, "列", len(keys_), "違い", {k: len(v) for k, v in bad.items()} or 0)
    for k, v in bad.items(): print(" ", k, v[:3])
    return sum(map(len, bad.values()))


def cut_check(Q, m, a=0, n=60):
    pick = np.random.default_rng(20270102).permutation(len(Q))[:60][a:a + n]
    full = build_bars(m); bad = 0; cells = 0
    for i in pick:
        q = Q[i]; cut = build_bars(m[m.t.values < NS(q["入る時刻_utc"])])
        x, y = one(full, q), one(cut, q)
        d = [k for k in x if str(x[k]) != str(y.get(k))]
        cells += len(x)
        if d: bad += 1; print(q["id"], {k: (x[k], y.get(k)) for k in d})
    print("後の足を消す: 場面", len(pick), "調べた欄", cells, "違う場面", bad)
    return bad


if __name__ == "__main__":
    cmd = sys.argv[1]
    part = sys.argv[2] if cmd == "test" and len(sys.argv) > 2 else None
    bad = 0
    if cmd == "test" and part in (None, "1"):
        import step_ix_l_check
        bad += step_ix_l_check.main()
    Q = materials(); m = load_m1()
    if cmd == "build":
        B = build_bars(m)
        X = with_prev(frame([one(B, q) for q in Q]))
        OUT.write_bytes(gzip.compress((HEAD + text(X)).encode(), mtime=0))
        print(len(X), "行")
    elif cmd == "mirror": mirror_check(Q, m, *map(int, sys.argv[2:4]))
    elif cmd == "cut": cut_check(Q, m, *map(int, sys.argv[2:4]))
    elif cmd == "test":
        if part is None: bad += mirror_check(Q, m) + cut_check(Q, m)
        elif part in ("2", "3", "4"): bad += mirror_check(Q, m, *{"2": (0, 4), "3": (4, 2), "4": (6, 2)}[part])
        elif part in ("5", "6", "7"): bad += cut_check(Q, m, 20 * (int(part) - 5), 20)
        print("test の違い", bad); sys.exit(1 if bad else 0)
