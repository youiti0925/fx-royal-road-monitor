"""実験。観測専用 / READY通知不可 / 売買未使用。手順TR: K23・K22 の「近い」と4時間足の山谷の本数の直し。勝ち負けは読まない。入る時刻より後の足は使わない。
決めは ../TWO_RULES_DECISIONS_BY_DESIGNER.csv の 17(役割の線は入る値段から帯の端まで、中なら0。1時間足ATR1本以内)・
18(K22 は入る値段から)・19(K23 の条件1の4時間足の山谷を左右5本)。
今の主の元: K22 は e2=step_ck_items:K22、c と c_cf=step_rh3_tri4。K23 は e2 と c=step_cz_k23(+add):K23_entry、c_cf=step_fb_cols:K23_fb。
python -B step_tr_k23k22.py part I N   (40秒で止まる。残りが0になるまで繰り返す。控えは scratchpad/tr_k/)
python -B step_tr_k23k22.py write      -> tables/step_tr_k23k22.csv.gz
python -B step_tr_k23k22.py cut        (後の足を消して同じになるかを少数の行で確かめる)"""
import gzip
import hashlib
import importlib.machinery
import importlib.util
import io
import marshal
import os
import pickle
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace
import pandas
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/tr_k")
OK, NG, NA = "○", "×", "対象外"


def _cache_code():
    """起動を速くするだけ: 読み込む .py の組み立て結果を scratchpad に置く(元の置き場には何も書かない)。"""
    L = importlib.machinery.SourceFileLoader; orig = L.get_code; box = WORK / "code"; box.mkdir(parents=True, exist_ok=True)

    def get_code(self, name):
        path = Path(self.get_filename(name)); q = box / f"{str(path).replace('/', '_')[-150:]}.{path.stat().st_mtime_ns}"
        if q.exists():
            try: return marshal.loads(q.read_bytes())
            except (EOFError, ValueError): pass
        code = orig(self, name); t = q.with_name(q.name + f".{os.getpid()}"); t.write_bytes(marshal.dumps(code)); t.replace(q); return code
    L.get_code = get_code


_cache_code()


def _cache_csv():
    """起動を速くするだけ: 読み込み中に読む CSV の結果を scratchpad に置く(キー=場所・更新時刻・引数)。"""
    orig = pandas.read_csv; box = WORK / "csv"; box.mkdir(parents=True, exist_ok=True)

    def read_csv(f, *a, **k):
        if not isinstance(f, (str, Path)) or k.get("chunksize") or not Path(f).exists(): return orig(f, *a, **k)
        key = hashlib.md5(repr((str(f), Path(f).stat().st_mtime_ns, a, sorted((n, str(v)) for n, v in k.items()))).encode()).hexdigest(); q = box / key
        if q.exists():
            try: return pickle.loads(q.read_bytes())
            except (EOFError, pickle.UnpicklingError): pass
        v = orig(f, *a, **k); t = box / f"{key}.{os.getpid()}"; t.write_bytes(pickle.dumps(v)); t.replace(q); return v
    pandas.read_csv = read_csv


_cache_csv()


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


J = _load("trk_j", "step_ck_join3.py")
pd = J.pd


def now_main():
    """今の主の答え(つなぎの道具 step_ck_join3 と同じ読み方。表は書かない)。"""
    L = lambda n: J.load(TAB, n).set_index("id")
    M = J.load(TAB, "step_dw7_main"); assert len(M) == 2892 and M["入る時刻_utc"].max() < "2024-02-01"
    cz = pd.concat([J.load(TAB, "step_cz_k23"), J.load(TAB, "step_cz_k23_add")]); assert cz.id.is_unique; cz = cz.set_index("id")
    ck, fb, rh = L("step_ck_items"), L("step_fb_cols"), J.load(TAB, "step_rh3_tri4")
    rh = rh[rh["項目"] == "K22"].set_index("id")
    why = J.load(TAB, "step_ck_reasons"); why = why[why["item"] == "K22"].set_index("id")
    rows = []
    for r in M.to_dict("records"):
        i, sh = r["id"], r["形"]
        r["K22_前"] = ck.at[i, "K22"] if sh == "e2" else rh.at[i, "答え"]
        r["K23_前"] = fb.at[i, "K23_fb"] if sh == "c_cf" else cz.at[i, "K23_entry"]
        r["K22_元の理由"] = why.at[i, "numbers"] if sh == "e2" else rh.at[i, "理由"]
        r["cz"] = cz.loc[i].to_dict() if i in cz.index else {}
        r["fb"] = fb.loc[i].to_dict() if sh == "c_cf" else {}
        rows.append(r)
    return rows


def cached(name, make):
    p = WORK / f"{name}.pkl"
    if p.exists(): return pickle.loads(p.read_bytes())
    v = make(); q = WORK / f"{name}.{id(v)}.tmp"; q.write_bytes(pickle.dumps(v)); q.replace(p); return v


def shape_ok(r):
    """e2 の K22: 場面の線が斜め(種類1)か三角と同じ組なら、距離を見ずに○。-> (そうか, match)"""
    m = re.match(r"斜めの線が5分足ATR×2以内=(.)、場面の線の種類=(\w+)、三角と同じ組=(True|False)", r["K22_元の理由"]); assert m, (r["id"], r["K22_元の理由"])
    return m[2] == "1" or m[3] == "True", m


class Env:
    def __init__(self):
        self.CZ = _load("trk_cz", "step_cz_k23.py"); self.B5, self.AU = self.CZ.mods()
        self.BI2 = _load("trk_bi2", "step_bi2_table.py"); self.recs = cached("recs3", lambda: {i: {k: x[k] for k in ("k23_tf", "k23_px", "k23_line_t")} for i, x in self.CZ.scene_rows(self.B5).items()})   # lines2 が読む3列だけ
        it = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "tf"]) for p in ("halfyear", "2y_extra")])
        self.tf = dict(zip(it.id, it.tf)); self.d = self.B5.B.load(); self.memo = {}

    def f1(self, d, T, tf, px, k):
        """条件1(上の足で引ける)。H4 の線は日足の山谷のまま。H1・M15 の線は4時間足の山谷(直近600本)を左右 k 本。"""
        read, np = self.B5.read, self.B5.np
        if tf == "H4": UP, W = read.upper_swings(d, T, tf)
        else:
            W = .25 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
            n = d.n_at("H4", T); o, h, l, c = (x[max(0, n - 600):n] for x in d.arr["H4"])
            key = (id(d), n, k)
            if key not in self.memo: self.memo[key] = np.array([p for p, _ in read.upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k)])
            UP = self.memo[key]
        return bool((np.abs(UP - px) <= W + 1e-9).any())

    def k23(self, d, r, rec):
        """step_cz_k23.one と同じ呼び方に、帯の端と条件1の左右5本を足した物。"""
        B5, AU = self.B5, self.AU; np, N = B5.np, B5.N
        T_s = r["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); px = float(r["入る値段"]); sg = 1 if r["向き"] == "買い" else -1
        new7 = AU.A.read_all(d, T, sg)[0]; k8 = AU.read_all(d, T, sg)[0]["k36_v8"]
        got = {c: new7[c] for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t")}; got["k36_v8"] = k8
        t = pd.read_csv(io.StringIO(pd.DataFrame([got]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
        mv = SimpleNamespace(**t.to_dict())
        rr = next(pd.DataFrame([dict(rec, time_utc=T_s)]).itertuples(index=False))
        L = N.lines2(d, T, sg, rr, mv); stf = L["a"][0] if "a" in L else None
        o = dict(a_px="", a_tf="", a_n="", a_n5="", d_px="", d_tf="", d_n="", d_n5="", lo="", hi="", mid_atr="", edge_atr="", near=False, near_edge=False)
        for k in ("a", "d"):
            if k not in L: continue
            tf, lv, lt = L[k][:3]
            c = B5.count5(d, T, tf, lv, lt, sg, stf or tf)[0]; n = int(c["n_1_k05"])
            f2, f5 = self.f1(d, T, tf, float(lv), 2), self.f1(d, T, tf, float(lv), 5)
            assert f2 == bool(B5.I.score4(d, T, tf, float(lv))["f"][0]), ("条件1の作り直しが違う", r["id"], k)
            assert tf != "H4" or f2 == f5
            o[f"{k}_px"], o[f"{k}_tf"], o[f"{k}_n"], o[f"{k}_n5"] = round(float(lv), 4), tf, str(n), str(n - f2 + f5)
        if o["d_n"]:
            A1 = float(N.read.atr_i(d, "H1", d.n_at("H1", T) - 1 - d.off.get("H1", 0))); gap = abs(px - float(L["d"][1]))
            lo, hi = float(mv.k36v7_lo), float(mv.k36v7_hi); assert abs((lo + hi) / 2 - float(L["d"][1])) < 1e-3
            edge = max(lo - px, px - hi, 0.0)
            o.update(lo=round(lo, 3), hi=round(hi, 3), mid_atr=round(gap / A1, 3), edge_atr=round(edge / A1, 3), near=bool(gap < A1 - 1e-9), near_edge=bool(edge <= A1 + 1e-9))
        return o

    def k22(self, d, r):  # K22
        np, read = self.B5.np, self.B5.read
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); tf = self.tf[r["id"]]; px = float(r["入る値段"])
        q = read.pattern(d, T, tf); L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
        n = d.n_at(tf, T); n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1]); A = float(d.X["atr"]["M5"][n5 - 1])
        P = [self.BI2.I.v6h.at(e["ln"], n) for e in L["upper"] + L["lower"]]          # step_bi2_table.k22 の斜めの線と同じ式
        out = dict(tf=tf)
        for name, at in (("close", now), ("entry", px)):
            dist = min((abs(p - at) / A for p in P), default=None)
            out[f"{name}_near"] = OK if dist is not None and dist <= 2 + 1e-9 else NG; out[f"{name}_dist"] = "" if dist is None else round(float(dist), 2)
        return out

    def one(self, d, r):
        o = {}
        if r["形"] == "e2": o["k22"] = None if shape_ok(r)[0] else self.k22(d, r); o["k23"] = self.k23(d, r, self.recs[r["id"]])
        elif r["形"] == "c_cf": o["k23"] = self.k23(d, r, dict(k23_tf="", k23_px="", k23_line_t=""))
        return o


def save(p, done):
    t = p.with_suffix(".tmp"); t.write_bytes(pickle.dumps(done)); t.replace(p)          # 途中で止められても壊れない書き方


def part(i, n):
    start = time.time(); p = WORK / f"k_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    rows = cached("rows", now_main)[i::n]; todo = [r for r in rows if r["id"] not in done]
    if todo:
        E = Env(); k = 0
        for r in todo:
            if time.time() - start > 52: break
            done[r["id"]] = E.one(E.d, r); k += 1
            if k % 3 == 0: save(p, done)
        save(p, done)
    print("分け", i, "済", len(done), "残り", len(rows) - len(done), f"{time.time() - start:.0f}秒")


def ans23(sh, x, flat, near, an, dn):
    if sh == "e2": return NA if not an and not near else OK if an == "4" or (near and dn == "4") else NG
    return OK if flat == OK or (near and dn == "4") else NG if flat or near else NA


def write():
    rows = now_main(); done = {}
    for p in sorted(WORK.glob("k_*of*.pkl")): done.update(pickle.loads(p.read_bytes()))
    assert not [r["id"] for r in rows if r["id"] not in done]
    out, bad = [], []
    for r in rows:
        i, sh = r["id"], r["形"]; g = done[i]; o = dict(id=i, 形=sh, 組_合わせ=r["組_合わせ"])
        # ---- K22 ----
        old = r["K22_前"]; no22 = ""
        if sh == "e2":
            z = g["k22"]; ok_shape, m = shape_ok(r)
            if ok_shape:
                again = new = OK; why = "場面の線が斜めか三角の組なので○(距離は見ないので測っていない。変わらない)"
                vals = dict(K22_場面の足="", K22_形で足りる=True, K22_距離_終値から="", K22_距離_入る値段から="")
            else:
                again = z["close_near"]; new = z["entry_near"]
                if z["close_near"] != m[1]: bad.append((i, "K22距離", m[1], z["close_near"]))
                if z["entry_dist"] == "": why = "引ける斜めの線が無いので×"
                else: why = f"一番近い斜めの線まで、入る値段から 5分足ATR の {z['entry_dist']} 倍(2倍以内で○。前は終値から {z['close_dist']} 倍)"
                vals = dict(K22_場面の足=z["tf"], K22_形で足りる=False, K22_距離_終値から=z["close_dist"], K22_距離_入る値段から=z["entry_dist"])
            if again != old: bad.append((i, "K22", old, again))
        else:
            new = old; why = "三角の入る形なので○(距離を見ないので変わらない)。" + r["K22_元の理由"]
            vals = dict(K22_場面の足="", K22_形で足りる=True, K22_距離_終値から="", K22_距離_入る値段から="")
        if new != old: no22 = "18"
        o.update(K22_新=new, K22_前=old, K22_理由=why, **vals, K22_決め=no22)
        # ---- K23 ----
        old = r["K23_前"]; no = []; blank = dict(a_px="", a_tf="", a_n="", a_n5="", d_px="", d_tf="", d_n="", d_n5="", lo="", hi="", mid_atr="", edge_atr="", near="", near_edge="")
        only17 = only19 = old
        if sh == "c":
            # c は抜けた平らな辺の数え(step_cz_k23 は前の K23 を写す)。役割の線は見ていない。条件1を左右5本にすると4時間足の山谷は減るだけなので、○でない答えは○にならない
            assert old in (NA, NG), (i, old)
            new = old; z = blank; why = "三角の平らな辺の数えのまま(役割の線の距離は使っていない。条件1が厳しくなっても " + old + " は変わらない)"
        else:
            z = g["k23"]
            flat = ""
            if sh == "c_cf":
                f = r["fb"]["K23"]; flat = f if f in (OK, NG) else ""; assert flat != OK, (i, "平らな辺が○。条件1を作り直す必要がある")
                table = r["fb"]
                if str(z["d_n"]) != table["K23_役割の線の条件数"] or (z["d_n"] and abs(float(table["K23_役割の線までATR"]) - z["mid_atr"]) > .0011): bad.append((i, "K23役割", table["K23_役割の線の条件数"], z["d_n"], table["K23_役割の線までATR"], z["mid_atr"]))
            else:
                t = r["cz"]
                if (t["a_n"], t["d_n"]) != (z["a_n"], z["d_n"]) or (t["dist_atr"] != "" and abs(float(t["dist_atr"]) - z["mid_atr"]) > .0011) or t["near"] != str(z["near"]): bad.append((i, "K23値", t["a_n"], z["a_n"], t["d_n"], z["d_n"], t["dist_atr"], z["mid_atr"]))
            again = ans23(sh, z, flat, z["near"], z["a_n"], z["d_n"])
            if again != old: bad.append((i, "K23", old, again))
            only17 = ans23(sh, z, flat, z["near_edge"], z["a_n"], z["d_n"])
            only19 = ans23(sh, z, flat, z["near"], z["a_n5"], z["d_n5"])
            new = ans23(sh, z, flat, z["near_edge"], z["a_n5"], z["d_n5"])
            if new != old:
                if only17 != old: no.append("17")
                if only19 != old: no.append("19")
                if not no: no = ["17", "19"]
            p = []
            if sh == "c_cf": p.append(f"平らな辺の4条件={flat}" if flat else "抜けた辺は平らでない")
            elif z["a_n"]: p.append(f"場面の線 {z['a_px']}({z['a_tf']}) 4条件中{z['a_n5']}" + (f"(左右2本では{z['a_n']})" if z["a_n"] != z["a_n5"] else ""))
            else: p.append("場面の水平の線は無い")
            if z["d_n"]: p.append(f"役割が変わった帯 {z['lo']}〜{z['hi']}({z['d_tf']})の端まで 1時間足ATR の {z['edge_atr']} 倍(" + ("1本以内" if z["near_edge"] else "遠いので数えない") + f")、4条件中{z['d_n5']}" + (f"(左右2本では{z['d_n']})" if z["d_n"] != z["d_n5"] else ""))
            else: p.append("役割が変わった線は無い")
            why = "。".join(p)
        o.update(K23_新=new, K23_前=old, K23_理由=why, K23_17だけ=only17, K23_19だけ=only19,
                 **{f"K23_{n}": z[k] for n, k in (("場面の線", "a_px"), ("場面の線の足", "a_tf"), ("場面の条件数_前", "a_n"), ("場面の条件数_新", "a_n5"), ("役割の線_まん中", "d_px"), ("役割の線の足", "d_tf"),
                    ("帯下", "lo"), ("帯上", "hi"), ("役割の条件数_前", "d_n"), ("役割の条件数_新", "d_n5"), ("距離ATR_まん中", "mid_atr"), ("距離ATR_端", "edge_atr"), ("近い_前", "near"), ("近い_新", "near_edge"))},
                 K23_決め="+".join(no))
        out.append(o)
    print("今の主を作り直して違う行", len(bad), bad[:12])
    assert not bad
    X = pd.DataFrame(out)
    head = ("# 実験。観測専用 / 売買未使用。手順TR。K22・K23 の直し(決め 17=役割の線は帯の端まで・1時間足ATR1本以内、18=K22は入る値段から、19=K23条件1の4時間足の山谷を左右5本。TWO_RULES_DECISIONS_BY_DESIGNER.csv)。"
            "前=今の主(違い0で作り直せる事を確かめた)。K23_17だけ・19だけ=その決めだけ当てた答え。勝ち負けは無い。作り方 code/step_tr_k23k22.py。\n")
    (TAB / "step_tr_k23k22.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    for name, z in (("全部", X), ("主", X[X.組_合わせ == "主"])):
        print("==", name, len(z))
        for lab, new in (("K22 決め18", "K22_新"), ("K23 決め17だけ", "K23_17だけ"), ("K23 決め19だけ", "K23_19だけ"), ("K23 17+19", "K23_新")):
            old = lab[:3] + "_前"; c = z[z[old] != z[new]]
            print(lab, "変わる", len(c), (c[old] + "→" + c[new]).value_counts().to_dict(), c.形.value_counts().to_dict())
        for k in ("K22", "K23"): print(k, "前", z[k + "_前"].value_counts().to_dict(), "新", z[k + "_新"].value_counts().to_dict())
    e = X[(X.形 != "c")]
    print("条件数が減る線(行)", int((e.K23_場面の条件数_前 != e.K23_場面の条件数_新).sum()), int((e.K23_役割の条件数_前 != e.K23_役割の条件数_新).sum()), "近い ×→○", int(((e.K23_近い_前 == False) & (e.K23_近い_新 == True)).sum()), "○→×", int(((e.K23_近い_前 == True) & (e.K23_近い_新 == False)).sum()))


def cut():
    """変わった行と変わらない行から数行。1分足を入る時刻より前だけにして作り直す。"""
    t0 = time.time(); E = Env(); rows = {r["id"]: r for r in now_main()}
    X = pd.read_csv(TAB / "step_tr_k23k22.csv.gz", comment="#", dtype=str, keep_default_na=False)
    ids = []
    for q in (X.K22_決め != "", X.K23_決め != "", (X.K23_決め == "") & (X.形 == "e2")):
        z = X[q]; ids += list(z.id.iloc[:: max(1, len(z) // 5)][:5])
    p = WORK / "cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    read = E.AU.read; m1 = E.AU.S.load(E.AU.CACHE)[0]; assert str(m1.t.max()) < "2024-02-01"
    for i in ids:
        if i in done or time.time() - t0 > 45: continue
        r = rows[i]; T = pd.Timestamp(r["入る時刻_utc"][:16]); full = E.one(E.d, r)
        d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T)); got = E.one(d2, r)
        done[i] = str(full) != str(got); p.write_bytes(pickle.dumps(done))
    print("後の足を消す試し", len(done), "/", len(ids), "違う行", [i for i, v in done.items() if v])


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); a = sys.argv
    if a[1] == "part": part(int(a[2]), int(a[3]))
    elif a[1] == "write": write()
    else: cut()
