"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2b: K25(2本の線の型)に三角の決まりを当て直す。FOMC 会見の時刻で K02・K03 を付け直す。
行は消さない。前の列は変えない(K25_pair = 前の答え)。勝ち負けは計算しない。入った後の値段は読まない。
python -B step_cx2b.py k25 / news / merge"""
import importlib.util
import pickle
import sys
import time
from collections import namedtuple
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/req45/cx2b")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
NA, OK, NG = "対象外", "○", "×"


def k25():
    M = _load("cx2bm3", "step_bm3_inputs.py"); d = _load("cx2bk", "step_bk4_keypoints.py").A.load()[2]
    read = M.read; v6h = read.v6h; at = v6h.at
    X = rd("step_cy_trades.csv.gz"); names = rd("step_bm3_items.csv.gz").set_index("id").pattern_name
    kinds = rd("step_bi2_table.csv.gz").set_index("id").k38_lines
    it = pd.concat([rd("items45_halfyear.csv.gz"), rd("items45_2y_extra.csv.gz")]).set_index("id")
    bl = rd("step_bl_tri.csv.gz").set_index("id")
    tri = rd("step_bm2_derived.csv.gz").set_index("id").tri_ids
    own = rd("step_bn3_own.csv.gz").set_index("id").K25_own
    p = WORK / "k25.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    t0 = time.time()
    for _, x in X.iterrows():
        i = x.id
        if x.K25 == NA or i in done: continue
        Te = np.datetime64(x["入る時刻_utc"][:16], "ns"); sg = 1 if x["向き"] == "買い" else -1
        hit = [] if x["形"] == "c" else tri.get(i, "").split()
        if x["形"] == "c" or hit:                            # 三角の行・三角の線を使った行: 三角の表の2本
            if hit: assert own[hit[0]] == x.K25, (i, hit, own[hit[0]], x.K25)
            q = bl.loc[hit[0] if hit else i]; tf = q.tf; end = d.end[tf]
            def line(tag):
                ia, ib = (int(np.searchsorted(end, np.datetime64(q[f"{tag}_{e}_t"], "ns"))) for e in "ab")
                a, b = float(q[f"{tag}_a_px"]), float(q[f"{tag}_b_px"]); return (ia, a, ib, (b - a) / (ib - ia))
            U, D = line("upper"), line("lower"); src = "三角の線" if hit else "三角の行"; T = None; kind = ""
        else:
            T = np.datetime64(it.at[i, "time_utc"], "ns"); tf = it.at[i, "tf"]; kind = kinds[i]; name = names[i]
            pq = read.pattern(d, T, tf)
            L = dict(upper=[], lower=[]) if kind.startswith("型の2本") else read.slants(d, T, tf)
            read.add_pattern_lines(d, T, tf, L, pq)
            assert L["upper"] and L["lower"], (i, kind, name, pq["name"], x.K25, str(T), tf)
            u, l = L["upper"][0], L["lower"][0]
            if "フラッグ" not in name: assert M.flat_of(d, tf, u["ln"], l["ln"]) == name, (i, name)
            again = M.breaks(name, sg, u if sg > 0 else l, l if sg > 0 else u)[0]
            assert again == x.K25, (i, again, x.K25)          # 前の答えを作り直せる
            U, D = u["ln"], l["ln"]; src = "型なしの組" if kind.startswith("型なし") else "型の2本"
        width = lambda n: float(at(U, n) - at(D, n))
        ne = d.n_at(tf, Te); why = []; shape = ""
        if src == "型なしの組":
            n = d.n_at(tf, T); left = max(U[0], D[0]); shape = v6h.classify(d, tf, U, D, n)[0]
            if width(n) <= 0: why.append("場面の時刻でもう交わっている")
            elif shape == "なし":
                w0 = width(left)
                why.append("重なりが10本未満" if n - left < 10 else "左端で上下が逆" if w0 <= 0 else "幅が左端の75%より広い" if width(n) > .75 * w0 + v6h.EPS else "傾きの組が三角でもくさびでもない")
            tu, td = read.shared(U, left), read.shared(D, left)
            if min(tu, td) < 1: why.append(f"左端から後の触れが片方に無い(上{tu} 下{td})")
        if width(ne) <= 0: why.append("入る時刻には2本が交わった後")
        done[i] = dict(id=i, K25_pair=x.K25, K25_fix=NA if why else x.K25, K25_src=src, K25_why_na="・".join(why), K25_shape=shape, K25_tf=tf,
                       K25_upper_at_entry=round(float(at(U, ne)), 3), K25_lower_at_entry=round(float(at(D, ne)), 3))
        if time.time() - t0 > 55: break
    WORK.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    print("K25", len(done), "/", int((X.K25 != NA).sum()), f"{time.time() - t0:.0f}秒")
    return len(done) >= int((X.K25 != NA).sum())


def news():
    N1 = _load("cx2bn1", "step_bn_items.py"); G = N1.BG.G
    new = N1.news(); r = new[0]; X = rd("step_cy_trades.csv.gz"); r2 = r.copy()
    for t in rd("step_cx2a_fomc_times.csv").itertuples():
        m = r2.title.astype(str).str.contains("FOMC press conference") & (r2.date_local == t.date_local) & r2.start.isna()
        assert m.sum() == 1, t.date_local
        utc = lambda hm: pd.Timestamp(f"{t.date_local} {hm}").tz_localize(t.tz).tz_convert("UTC").tz_localize(None)
        r2.loc[m, "start"], r2.loc[m, "stop"], r2.loc[m, "time_local"] = utc(t.time_local), utc(t.time_end_local), t.time_local
    new2 = (r2, *new[1:])
    conf = r2[(r2.org == "FED") & (r2.kind == "press_conference") & r2.title.astype(str).str.contains("FOMC") & r2.start.notna()]
    conf = conf[(conf.date_local >= "2022-02-01") & (conf.date_local <= "2024-01-31")]
    print("FOMC 会見(時刻あり)", len(conf), "日付の重なり", int(conf.date_local.duplicated().sum()), list(conf.date_local))
    H = pd.Timedelta("60min"); out = []
    for _, x in X.iterrows():
        T = pd.Timestamp(x["入る時刻_utc"][:16]); q = N1.k02_k05(x["入る時刻_utc"][:16], x["向き"], float(x["入る値段"]), new2)["K02_2y"]
        fix = q if x.K02 == "分からない" else x.K02              # 変わるのは時刻を入れた分だけ
        hit = [c for c in conf.itertuples() if c.start - H <= T <= c.stop + H]
        hit0 = [c for c in conf.itertuples() if c.start - H <= T <= c.start + H]
        out.append(dict(id=x.id, K02_old=x.K02, K02_fix=fix, K03_old=x.K03, K03_fix=NG if hit else x.K03, K03_fix_start60=NG if hit0 else x.K03,
                        K03_conf="" if not hit else f"{hit[0].date_local} FOMC 会見({str(hit[0].start)[11:16]}〜{str(hit[0].stop)[11:16]} UTC)の60分前から60分後"))
    WORK.mkdir(parents=True, exist_ok=True); pd.DataFrame(out).to_csv(WORK / "news.csv", index=False)
    O = pd.DataFrame(out)
    for c in ("K02", "K03"):
        m = O[O[f"{c}_old"] != O[f"{c}_fix"]]; print(c, "変わる行", len(m), m.groupby([f"{c}_old", f"{c}_fix"]).size().to_dict())
    print("K03 を始まりの前後60分だけにした場合に変わる行", int((O.K03_old != O.K03_fix_start60).sum()))
    b = O[O.id == "BL0309"]; print(b.to_dict("records"))
    x = X[X.id == "BL0309"].iloc[0]; T = pd.Timestamp(x["入る時刻_utc"][:16])
    for tag, rr in (("前", r), ("後", r2)):
        a = G.d05(T, rr, new[2]); print("BL0309", tag, x["入る時刻_utc"], a["k02"], a["k02_why"][:200], "/ 60分内:", a["remarks_60m"])


def merge():
    X = rd("step_cy_trades.csv.gz"); K = pickle.loads((WORK / "k25.pkl").read_bytes()); N = rd_w()
    K = pd.DataFrame(list(K.values()))
    out = X[["id", "K25"]].rename(columns={"K25": "K25_pair"}).merge(K.drop(columns="K25_pair"), on="id", how="left").merge(N, on="id", validate="one_to_one")
    out["K25_fix"] = out.K25_fix.fillna(out.K25_pair)
    assert len(out) == len(X) and (out[out.K25_pair == NA].K25_fix == NA).all()
    out = out.fillna("")
    import gzip
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2b。元の表 step_cy_trades は変えていない。K25_pair=前の答え / K25_fix=三角の決まりを当てた後。K02_fix・K03_fix=FOMC 会見の時刻を入れた後。勝ち負けは計算していない。\n"
    (TAB / "step_cx2b_cols.csv.gz").write_bytes(gzip.compress((head + out.to_csv(index=False)).encode(), mtime=0))
    m = out[out.K25_pair != out.K25_fix]
    print("行", len(out), "K25 変わる行", len(m), m.groupby(["K25_src", "K25_pair"]).size().to_dict())
    print("K25_fix", out.K25_fix.value_counts().to_dict())
    j = out[out.K25_src != ""]; print(pd.crosstab([j.K25_src, j.K25_pair], j.K25_fix).to_string())
    print("理由", m.K25_why_na.value_counts().to_dict())
    print(out[out.id.isin(["X2100", "X5240", "X4415", "X5335"])][["id", "K25_pair", "K25_fix", "K25_why_na", "K25_shape", "K25_upper_at_entry", "K25_lower_at_entry"]].to_string(index=False))


def rd_w():
    return pd.read_csv(WORK / "news.csv", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    if sys.argv[1] == "k25":
        sys.exit(0 if k25() else 3)
    dict(news=news, merge=merge)[sys.argv[1]]()
