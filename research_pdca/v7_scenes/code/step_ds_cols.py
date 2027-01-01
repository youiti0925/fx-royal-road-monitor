"""実験。観測専用 / READY通知不可 / 売買未使用。手順DS: K38 を入る時刻で付け直し、旗の戻り(flag_back)を足し、K39 をそれに合わせる。勝ち負けは読まない。行は消さない。○×を止めに使わない。
対象: 数える表の全行 2799(落ちた行も)と三角の「確かめてから」89 行。使うのは入る時刻までに閉じた足だけ。
K38_entry: 首の型の行(入る時刻の首の型の名前が二つ・三尊など)は手順CKの答えのまま(neck_is_extreme と頭)。
  線の型・三角の行は、型の名前が付き、かつ step_cl_build.both2(2本がそろった後に上にも下にも2点以上)が成り立てば○。三角の行の線は見つけた時刻(入る時刻より前)の物。
  旗は、柱(旗の向きの最初の点へ向かった最後の一本の波。骨格 0.8ATR)を 100% より多く戻していたら×(AI の仮)。flag_back = 最初の点の後の一番深い戻り ÷ 柱(%)。
  (flag_pole_ratio は「柱の値幅 ÷ 旗の左端の幅」で、戻りの深さは測っていない。)
K39 = K38_entry ○ で型の点の4分の3以上が骨格にある○。型の点がある行で K38_entry × は×。型の点が無い行は対象外(手順DS2)。
K38_loose = 比べる列(主は変えない)。触れの幅 ±0.5ATR で、2本の線の端の間の山谷を足して数える。前の決まり(4分の3だけ)は K39_pt34。
python -B step_ds_cols.py chunk | table"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ds")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


DR = _load("dsdr", "step_dr_cols.py"); CL = _load("dscl", "step_cl_build.py"); CG = _load("dscg", "step_cg_facts.py")
read, np, pd, DN = DR.read, DR.np, DR.pd, DR.DN
OK, NG, NA = "○", "×", "対象外"
NECK, isline = CL.M3.NECK, CL.isline


def rd(f, **k):
    return pd.read_csv(TAB / f, dtype=str, keep_default_na=False, **(k or dict(comment="#")))


def rows():
    """-> 2888 行。DR.one がそのまま読める形 + K38 の材料。"""
    T = rd("step_cy_trades.csv.gz", skiprows=1, usecols=["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "線の種類", "数える組", "pattern_name"]).to_dict("records")
    c = rd("step_cx2_tri_confirmed.csv.gz"); cf = rd("step_cx2_trirows.csv.gz").set_index("id"); c = c.set_index("id")
    for i in cf.index:
        x = c.loc[i.replace("_cf", "")]
        T.append(dict(id=i, 形="cf", 向き={"上": "買い", "下": "売り"}[x["確かめ_向き"]], 入る時刻_utc=x["確かめ_入る時刻"], 入る値段=x["確かめ_入る値段"], 損切り=x["確かめ_損切り"], 利確=x["確かめ_利確"],
                      線の種類="三角", 数える組="三角の確かめ", pattern_name=cf.at[i, "pattern_name"]))
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    bl = rd("step_bl_tri.csv.gz").set_index("id")
    kinds = rd("step_bi2_table.csv.gz").set_index("id").k38_lines
    sl = pd.concat([rd(f"scene_lines_{p}.csv") for p in ("halfyear", "2y_extra")])
    sl = sl[sl.type.isin(["2", "3"]) & (sl.after_outcome == "戻って返した")].drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
    old = rd("step_ck_items.csv.gz").set_index("id").K38
    w = rd("step_ck_reasons.csv.gz"); w = w[w["item"] == "K38"].set_index("id").numbers
    for r in T:
        i = r["id"]
        if r["形"] in ("c", "cf"):
            b = bl.loc[i.replace("_cf", "")]; r.update(tf=b.tf, scene_t=min(b.c_entry_t, r["入る時刻_utc"])[:16], tri=b.to_dict(), src="三角の行", K38_old=old[i] if r["形"] == "c" else cf.at[i, "K38"])
        else:
            x = it.loc[i]; r.update(tf=x.tf, scene_t=x.time_utc, lines_kind=kinds.get(i, ""), K38_old=old[i])
            r["src"] = "首の型" if "首" in r["線の種類"] else "線の型" if r["pattern_name"] else "型なし"
            if r["src"] == "首の型": r["neck"] = sl.loc[(x.time_utc, x.side, x.rep_line_id)].to_dict()
            neck_name, line_name = w[i].split("、")
            r.update(bin=neck_name.split("=", 1)[1], name=line_name.split("=", 1)[1].replace("なし", "") if line_name.endswith("=なし") else line_name.split("=", 1)[1])
        assert r["scene_t"][:16] <= r["入る時刻_utc"][:16], i
    assert len(T) == 2888
    return T


def entry_lines(d, r):
    """-> (足の時間, 名前, U, Dn) 。線の行は入る時刻の読み、三角の行は見つけた時の読み(手順CG と同じ2本)。"""
    tf = r["tf"]
    if r["src"] == "三角の行":
        b = r["tri"]; q = read.pattern(d, np.datetime64(b["found_t"], "ns"), tf); U, Dn = q["U"], q["Dn"]
        assert str(d.end[tf][U[0]])[:16] == b["upper_a_t"] and str(d.end[tf][Dn[2]])[:16] == b["lower_b_t"] and b["found_t"] <= r["入る時刻_utc"][:16], r["id"]
        return r["pattern_name"], U, Dn
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); q = read.pattern(d, T, tf)
    L = dict(upper=[], lower=[]) if q["name"] != "なし" else read.slants(d, T, tf)
    read.add_pattern_lines(d, T, tf, L, q)
    if not (L["upper"] and L["lower"]): return r["name"], None, None
    U, Dn = L["upper"][0]["ln"], L["lower"][0]["ln"]
    if "フラッグ" not in r["name"]: assert CL.M3 and DR.DN and flat_of(d, tf, U, Dn) == r["name"], (r["id"], r["name"], flat_of(d, tf, U, Dn))
    return r["name"], U, Dn


def flat_of(d, tf, U, Dn):
    left = max(U[0], Dn[0]); H = read.v6h.at(U, left) - read.v6h.at(Dn, left)
    if not H > 0: return "高さが出ない"
    u, v = (0 if abs(ln[3] * (ln[2] - ln[0])) <= .1 * H + 1e-9 else 1 if ln[3] > 0 else -1 for ln in (U, Dn))
    return {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
            (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(u, v)]


def flag_parts(d, tf, s, name, T):
    """柱 = 旗の最初の点へ向かった最後の一本の波(DR の骨格 0.8ATR で、最初の点より前の一番新しい逆側の点から)。AI の仮。
    -> (柱の始まりの足, 最初の点の足, 一番深い戻りの足, 柱の値幅, 戻りの値幅)"""
    _o, h, l, _c = d.arr[tf]; up = name.startswith("上昇"); n = d.n_at(tf, T)
    top = int(np.searchsorted(d.end[tf], np.datetime64((s["up_t"] if up else s["dn_t"])[0], "ns"), "left"))
    x = h if up else -l; y = l if up else -h
    zz, _atr = DR.skeleton(d, tf, n, top - 150)
    lo = [j for j, _p, k in zz if j < top and k == ("L" if up else "H")][-1]
    deep = top + 1 + int(np.argmin(y[top + 1:n])) if top + 1 < n else top
    return lo, top, deep, float(x[top] - y[lo]), float(max(0.0, x[top] - y[deep]))


def k38(d, r):
    o = dict(K38_entry="", K38_kind="", K38_name="", K38_up_n="", K38_dn_n="", flag_back="", both_t="")
    if r["src"] != "三角の行" and r["bin"].split("(")[0] in NECK:
        o.update(K38_entry=r["K38_old"], K38_kind="首の型", K38_name=r["bin"]); return o
    name = r["pattern_name"] if r["src"] == "三角の行" else r["name"]
    o.update(K38_kind="三角の行" if r["src"] == "三角の行" else "線の型" if name else "型なし", K38_name=name)
    if not (name and isline(name)): o["K38_entry"] = NG; return o
    name, U, Dn = entry_lines(d, r)
    if U is None: o.update(K38_entry=NG, both_t="線を作り直せない"); return o
    s = CG.shape_of(d, r["tf"], U, Dn, name); ok, u, w, start = CL.both2(s)
    o.update(K38_up_n=u, K38_dn_n=w, both_t=start)
    if "フラッグ" in name:
        _a, _t, _e, pole, back = flag_parts(d, r["tf"], s, name, np.datetime64(r["入る時刻_utc"][:16], "ns"))
        pct = 100 * back / pole if pole > 0 else 999.0
        o["flag_back"] = f"{pct:.0f}"; ok = ok and pct <= 100 + 1e-9
    o["K38_entry"] = OK if ok else NG
    return o


def loose(d, r):
    """手順DS2 の比べる列。2本の線の端の間で、触れの幅を ±0.5ATR にして足の山谷(左右2本)を足して数える(使った点・足した点どうしは4本以上あける)。
    -> None(線の型・三角で型の名前がある行でない) / dict(ok, used, extra, up_n, dn_n, start, U, Dn, name, shape)"""
    name = r["pattern_name"] if r["src"] == "三角の行" else r.get("name", "")
    if (r["src"] != "三角の行" and r["bin"].split("(")[0] in NECK) or not (name and isline(name)): return None
    name, U, Dn = entry_lines(d, r)
    if U is None: return None
    tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); s = CG.shape_of(d, tf, U, Dn, name)
    ref = np.datetime64(r["tri"]["found_t"], "ns") if r["src"] == "三角の行" else T
    tol = .5 * float(d.X["atr"][tf][d.n_at(tf, ref) - 1])
    used, extra = [], []
    for ln, key, up in ((U, "up_t", True), (Dn, "dn_t", False)):
        u = [int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left")) for t in s[key]]; px = d.arr[tf][1 if up else 2]; add = []
        for i in read.v6h.local(d, tf, up):
            i = int(i)
            if ln[0] + 4 <= i <= ln[2] - 4 and abs(px[i] - read.v6h.at(ln, i)) <= tol and all(abs(i - j) >= 4 for j in u + add): add.append(i)
        used.append(u); extra.append(add)
    start = max(used[0][0], used[1][0]); up_n, dn_n = (sum(j >= start for j in u + a) for u, a in zip(used, extra))
    ok = up_n >= 2 and dn_n >= 2
    if ok and "フラッグ" in name:
        _a, _t, _e, pole, back = flag_parts(d, tf, s, name, T); ok = pole > 0 and back <= pole + 1e-9
    return dict(ok=ok, used=used, extra=extra, up_n=up_n, dn_n=dn_n, start=start, U=U, Dn=Dn, name=name, shape=s)


def chunk():
    t0 = time.time(); p = WORK / "done.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    dr = pickle.loads((DR.WORK / "done.pkl").read_bytes()) if (DR.WORK / "done.pkl").exists() else {}
    d, d2 = DN.load(); R = rows()
    for r in R:
        if r["id"] in done: continue
        k39 = dr[r["id"]] if r["数える組"] in ("主", "重ね") and r["id"] in dr else DR.one(d, d2, r)
        done[r["id"]] = dict(k38(d, r), K39_src=r["src"], K39_zz_match=k39["K39_zz_match"])
        if time.time() - t0 > 42: break
    p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def answers(o):
    """K39(新) と K39_pt34(前の決まり)。型の点が無い行は対象外(手順DS2)。"""
    if o["K39_zz_match"]:
        hit, tot = map(int, o["K39_zz_match"].split("/")); old = OK if 4 * hit >= 3 * tot else NG
    else: old = NA
    return (NG if old != NA and o["K38_entry"] != OK else old), old


def table():
    done = pickle.loads((WORK / "done.pkl").read_bytes()); R = rows(); assert {r["id"] for r in R} == set(done)
    out = []
    for r in R:
        o = done[r["id"]]; new, old = answers(o)
        out.append(dict({k: r[k] for k in ("id", "形", "数える組", "向き", "入る時刻_utc", "線の種類")}, K38_old=r["K38_old"], **{k: v for k, v in o.items() if k != "K39_zz_match"}, K39=new, K39_pt34=old, K39_zz_match=o["K39_zz_match"]))
    d, _d2 = DN.load()
    for r, x in zip(R, out):
        o = done[r["id"]]; q = loose(d, r)
        if q: x.update(K38_loose=OK if q["ok"] else NG, K38_loose_up_n=q["up_n"], K38_loose_dn_n=q["dn_n"]); assert q["ok"] or o["K38_entry"] == NG, r["id"]
        else: x.update(K38_loose=NG if o["K38_kind"] in ("線の型", "三角の行") else "", K38_loose_up_n="", K38_loose_dn_n="")
    X = pd.DataFrame(out).rename(columns=dict(both_t="K38_both_t"))
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DS。K38 を入る時刻で付け直した列と K39(止めに使わない)。入る時刻までの足だけ。勝ち負けは無い。作り方 code/step_ds_cols.py。\n"
    (TAB / "step_ds_cols.csv.gz").write_bytes(__import__("gzip").compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print(len(X), "K38_entry", X.K38_entry.value_counts().to_dict(), "前", X.K38_old.value_counts().to_dict())
    for k, g in X.groupby("K38_kind"):
        print(k, len(g), "○→×", int(((g.K38_old == OK) & (g.K38_entry == NG)).sum()), "×→○", int(((g.K38_old != OK) & (g.K38_entry == OK)).sum()), "○", int((g.K38_old == OK).sum()), "→", int((g.K38_entry == OK).sum()))
    ch = X[X.K38_old != X.K38_entry]; print("違う行の 形", ch["形"].value_counts().to_dict(), "数える組", ch["数える組"].value_counts().to_dict())
    f = X[X.flag_back != ""]; print("旗", len(f), "100%超", int((f.flag_back.astype(int) > 100).sum()), f[["id", "flag_back", "K38_old", "K38_entry", "K38_up_n", "K38_dn_n", "数える組"]].to_string(index=False))
    print("線を作り直せない", int((X.K38_both_t == "線を作り直せない").sum()))
    print("K39", X.K39.value_counts().to_dict(), "前", X.K39_pt34.value_counts().to_dict())
    print("K39○→×", int(((X.K39_pt34 == OK) & (X.K39 == NG)).sum()))
    z = X[(X.K38_entry == NG) & (X.K38_loose == OK)]
    print("K38_loose ×→○", z.K38_kind.value_counts().to_dict(), "形", z["形"].value_counts().to_dict(), "数える組", z["数える組"].value_counts().to_dict())
    print("BL0023", X[X.id.str.startswith("BL0023")][["id", "K38_entry", "K38_up_n", "K38_dn_n", "K38_loose", "K38_loose_up_n", "K38_loose_dn_n"]].to_string(index=False))


if __name__ == "__main__":
    {"chunk": chunk, "table": table}[sys.argv[1]]()
