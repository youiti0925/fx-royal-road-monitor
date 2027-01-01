"""実験。観測専用 / READY通知不可 / 売買未使用。手順DR: K39「波形を形として認識し、前のアプリのやり方を使う」の比べる列。勝ち負けは読まない。行は消さない。○×を止めに使わない。
対象: 数える表の主と重ね(三角の行も)。使うのは入る時刻までに閉じた足だけ。
今の型の点: 首の型(首の行: read.necks の山谷と間の首の点) / 三角の行(step_bl_tri の2本の端と間の触れ) / 線の型(pattern_name がある行: 2本の端と触れ)。型の点は場面の時刻の読み。
骨格: 前のアプリの写し wave2/code/old_port.py の swings(左右3本)→ zigzag(0.8ATR・間3本)。直近12個の打ち切りと未確定の先端は使わない(AI の仮)。
K39_zz_match = 型の点のうち骨格にもある数/全部(同じ山谷の別、±2本、値段 0.25ATR 以内=AI の仮)。K39 = 型の点の4分の3以上が骨格にある○ / 未満× / 型が無い 対象外(AI(設計)の決め)。K39_all = 全部合う○(前の K39)。
K39_big_name = 1つ上の足(M5→M15、M15→H1)の線の型と首の型の名前と向き。
K39_rsi_div / K39_macd_weak: 入る向きの側(売り=山、買い=谷)の最後の2点で、値段は同じか伸びた(0.25ATR まで同じ扱い)のに RSI(14) / MACD(12,26,9)ヒストが弱くなった=○、そうでない=×、2点無い=対象外。
  型がある行は型の点、無い行は場面の足の最後の2つの確定した山谷(入る時刻)。
python -B step_dr_cols.py chunk | table"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dr")
sys.path.insert(0, str(HERE.parent / "wave2/code"))
import old_port  # noqa: E402


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


DN = _load("drdn", "step_dn_cols.py")
read, np, pd, v6h = DN.read, DN.np, DN.pd, DN.v6h
OK, NG, NA = "○", "×", "対象外"
UPPER_TF = DN.UPPER_TF
UP = {"二つの底", "逆三尊", "上昇三角", "下降ウェッジ", "上昇フラッグ"}; DOWN = {"二つの山", "三尊", "下降三角", "上昇ウェッジ", "下降フラッグ"}


def rows():
    T = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, dtype=str, keep_default_na=False,
                    usecols=["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "線の種類", "数える組", "pattern_name"])
    T = T[T["数える組"].isin(["主", "重ね"])].reset_index(drop=True)
    it = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "time_utc", "side", "tf", "rep_line_id"]) for p in ("halfyear", "2y_extra")]).set_index("id")
    bl = pd.read_csv(TAB / "step_bl_tri.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    kinds = pd.read_csv(TAB / "step_bi2_table.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "k38_lines"]).set_index("id").k38_lines
    sl = pd.concat([pd.read_csv(TAB / f"scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False, usecols=["side", "type", "name", "line_id", "a_t", "a_px", "b_t", "b_px", "after_back_t", "after_outcome"]) for p in ("halfyear", "2y_extra")])
    sl = sl[sl.type.isin(["2", "3"]) & (sl.after_outcome == "戻って返した")].drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
    out = []
    for r in T.to_dict("records"):
        i = r["id"]
        if r["形"] == "c":
            b = bl.loc[i]; r.update(tf=b.tf, scene_t=b.c_entry_t, tri=b.to_dict(), src="三角の行")
        else:
            x = it.loc[i]; r.update(tf=x.tf, scene_t=x.time_utc, lines_kind=kinds.get(i, ""))
            r["src"] = "首の型" if "首" in r["線の種類"] else "線の型" if r["pattern_name"] else "型なし"
            if r["src"] == "首の型": r["neck"] = sl.loc[(x.time_utc, x.side, x.rep_line_id)].to_dict()
        assert r["scene_t"][:16] <= r["入る時刻_utc"][:16], i
        out.append(r)
    return out


def idx(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


def neck_points(d, r, T):
    """行の線そのもの(場面の線の表の、首の型の2つの端 a_t・b_t)から点を戻す。"""
    tf = r["tf"]; q = r["neck"]
    sg = 1 if q["name"] in ("三尊の首", "二つの山の首") else -1; assert q["name"] in ("三尊の首", "逆三尊の首", "二つの山の首", "二つの底の首"), q["name"]; _, h, l, _ = d.arr[tf]; hi, lo = (h, l) if sg > 0 else (l, h)
    a, e = idx(d, tf, q["a_t"]), idx(d, tf, q["b_t"]); tops = [a, e]
    assert abs(hi[a] - float(q["a_px"])) < .0015 and abs(hi[e] - float(q["b_px"])) < .0015, r["id"]
    if "三尊" in q["name"]:
        P = [p for p in read.pivots(d, tf)[0 if sg > 0 else 1] if a < p < e]
        tops = [a, max(P, key=lambda p: sg * hi[p]), e]
    K, N = ("H", "L") if sg > 0 else ("L", "H")
    pts = [(p, float(hi[p]), K) for p in tops]
    for u, v in zip(tops, tops[1:]):
        j = u + 1 + int(np.argmin(sg * lo[u + 1:v])); pts.append((j, float(lo[j]), N))
    return sorted(pts), q["name"]


def line_points(d, tf, U, D):
    _, h, l, _ = d.arr[tf]; pts = []
    for ln, px, k in ((U, h, "H"), (D, l, "L")):
        for p in sorted({int(ln[0]), int(ln[2]), *(int(v) for v in ln[4])}): pts.append((p, float(px[p]), k))
    return sorted(pts)


def pattern_points(d, r):
    tf = r["tf"]; T = np.datetime64(r["scene_t"][:16], "ns")
    if r["src"] == "首の型": return neck_points(d, r, T)
    if r["src"] == "三角の行":
        b = r["tri"]; _, h, l, _ = d.arr[tf]; lines = []
        tol = .25 * float(d.X["atr"][tf][d.n_at(tf, T) - 1])
        for tag, up in (("upper", True), ("lower", False)):
            a, e = idx(d, tf, b[f"{tag}_a_t"]), idx(d, tf, b[f"{tag}_b_t"]); pa, pe = float(b[f"{tag}_a_px"]), float(b[f"{tag}_b_px"])
            sl = (pe - pa) / (e - a); touch = []
            for p in v6h.local(d, tf, up):                                   # 間の触れは line_of_side と同じ決まり
                p = int(p)
                if a + 4 <= p <= e - 4 and abs((h if up else l)[p] - (pa + sl * (p - a))) <= tol and (not touch or p - touch[-1] >= 4): touch.append(p)
            lines.append((a, pa, e, sl, touch))
        return line_points(d, tf, *lines), b["name"]
    if r["src"] == "線の型":
        q = read.pattern(d, T, tf)
        L = dict(upper=[], lower=[]) if r["lines_kind"].startswith("型の2本") else read.slants(d, T, tf)
        read.add_pattern_lines(d, T, tf, L, q)
        if not (L["upper"] and L["lower"]): return None, "型の線を作り直せない"
        return line_points(d, tf, L["upper"][0]["ln"], L["lower"][0]["ln"]), r["pattern_name"]
    return None, ""


def skeleton(d, tf, n, first):
    s = max(0, first - 20); _, h, l, c = (v[s:n] for v in d.arr[tf])
    pr = old_port.Prep(SimpleNamespace(h=np.asarray(h, float), l=np.asarray(l, float), c=np.asarray(c, float)))
    atr = float(pr.tr[-14:].mean())
    kept = old_port.zigzag(old_port.swings(pr, 0, n - s), atr)
    return [(s + i, float(p), k) for i, p, k in kept], atr


def indicators(close):
    c = pd.Series(close); diff = c.diff()
    up = diff.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-diff).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = (100 * up / (up + dn)).values
    m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    return rsi, (m - m.ewm(span=9, adjust=False).mean()).values


def weak(d, tf, pts, sg, n, memo):
    """pts = (足, 値段, H/L)。入る向き sg。-> (rsi の答え, macd の答え, 使った2点の時刻)"""
    want = "L" if sg > 0 else "H"; P = sorted(p for p in pts if p[2] == want)[-2:]
    if len(P) < 2: return NA, NA, ""
    key = (tf, n)
    if key not in memo: memo[key] = indicators(d.arr[tf][3][max(0, n - 600):n]), max(0, n - 600)       # 直近600本で計算(指数平均は十分そろう)
    (rsi, hist), base = memo[key]
    (a, pa, _), (b, pb, _) = P
    if a < base: return NA, NA, ""
    tol = .25 * float(d.X["atr"][tf][n - 1])
    same = sg * (pb - pa) <= tol                                              # 売り: 次の山が同じか高い / 買い: 次の谷が同じか安い
    r = same and sg * (rsi[b - base] - rsi[a - base]) > 0
    m = same and sg * (hist[b - base] - hist[a - base]) > 0
    return OK if r else NG, OK if m else NG, f"{str(d.end[tf][a])[:16]} / {str(d.end[tf][b])[:16]}"


def big_name(x, T, utf, sg):
    names = []
    q = read.pattern(x, T, utf)
    if q["name"] not in ("なし", read.NO_NAME): names.append(q["name"])
    for v in read.necks(x, T, utf).values():
        if v["name"] != "なし": names.append(v["name"])
    base = {n.split("(")[0] for n in names}
    u, dn = bool(base & UP), bool(base & DOWN)
    way = "上下両方" if u and dn else "上" if u else "下" if dn else "どちらでも" if "対称三角" in base else "無し"
    side = ("同じ" if (way == "上") == (sg > 0) else "逆") if way in ("上", "下") else way
    return "+".join(names) if names else "型なし", way, side


def one(d, d2, r):
    tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
    x = d2 if tf == "H1" else d; n = d.n_at(tf, T)
    o = dict(id=r["id"], K39_src=r["src"], K39_tf=tf)
    pts, name = pattern_points(x, r)
    if pts:
        zz, atr = skeleton(d, tf, n, min(p[0] for p in pts))
        hit = [any(k == kk and abs(i - j) <= 2 and abs(p - pp) <= .25 * atr + 1e-9 for j, pp, kk in zz) for i, p, k in pts]
        o.update(K39=OK if 4 * sum(hit) >= 3 * len(hit) else NG, K39_all=OK if all(hit) else NG, K39_zz_match=f"{sum(hit)}/{len(hit)}", K39_name=name, K39_points=" ".join(f"{str(d.end[tf][i])[:16]}:{k}:{p:.3f}:{int(m)}" for (i, p, k), m in zip(pts, hit)))
        use = pts
    else:
        o.update(K39=NA, K39_all=NA, K39_zz_match="", K39_name=name, K39_points="")
        H, L = read.pivots(d, tf); _, h, l, _ = d.arr[tf]; w = read.WING[tf]
        use = [(q, float(h[q]), "H") for q in sorted(H) if q + w <= n - 1][-2:] + [(q, float(l[q]), "L") for q in sorted(L) if q + w <= n - 1][-2:]
    o["K39_rsi_div"], o["K39_macd_weak"], o["K39_div_points"] = weak(d, tf, use, sg, n, {})
    utf = UPPER_TF[tf]
    o["K39_big_tf"] = utf
    o["K39_big_name"], o["K39_big_dir"], o["K39_big_side"] = big_name(d2 if utf == "H1" else d, T, utf, sg)
    return o


def chunk():
    t0 = time.time(); p = WORK / "done.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    d, d2 = DN.load(); R = rows()
    for r in R:
        if r["id"] in done: continue
        done[r["id"]] = one(d, d2, r)
        if time.time() - t0 > 42: break
    p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def table():
    done = pickle.loads((WORK / "done.pkl").read_bytes()); R = rows(); assert {r["id"] for r in R} == set(done)
    X = pd.DataFrame([dict({k: r[k] for k in ("id", "形", "数える組", "向き", "入る時刻_utc", "線の種類")}, **done[r["id"]]) for r in R])
    m = X.K39_zz_match.str.split("/", expand=True)                       # 控えが前の決まりでも、点の数から付け直す
    has = X.K39_zz_match != ""; hit, tot = m[0][has].astype(int), m[1][has].astype(int)
    X["K39_all"] = NA; X.loc[has, "K39_all"] = np.where(hit == tot, OK, NG)
    X["K39"] = NA; X.loc[has, "K39"] = np.where(4 * hit >= 3 * tot, OK, NG)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DR。K39 の比べる列(止めに使わない)。入る時刻までの足だけ。勝ち負けは無い。作り方 code/step_dr_cols.py。\n"
    (TAB / "step_dr_cols.csv.gz").write_bytes(__import__("gzip").compress((head + X.to_csv(index=False)).encode(), mtime=0))
    for nm, z in (("全部", X), ("主", X[X["数える組"] == "主"])):
        print(nm, len(z), z.K39_src.value_counts().to_dict())
        for c in ("K39", "K39_all", "K39_rsi_div", "K39_macd_weak", "K39_big_side"): print("  ", c, z[c].value_counts().to_dict())
        a = z[z.K39 != NA]; m = a.K39_zz_match.str.split("/", expand=True).astype(int)
        print("   型の点", int(m[1].sum()), "骨格にもある", int(m[0].sum()), f"({100 * m[0].sum() / m[1].sum():.1f}%)", "型の出どころ別の合った割合", {k: f"{100 * m.loc[g.index, 0].sum() / m.loc[g.index, 1].sum():.0f}%" for k, g in a.groupby("K39_src")})
    print("型を作り直せない(対象外になった型の行)", X[(X.K39 == NA) & (X.K39_src != "型なし")].K39_name.value_counts().to_dict())


if __name__ == "__main__":
    {"chunk": chunk, "table": table}[sys.argv[1]]()
