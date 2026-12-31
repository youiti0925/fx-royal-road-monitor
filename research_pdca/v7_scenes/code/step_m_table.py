"""実験。観測専用 / READY通知不可 / 売買未使用。手順M: K31・K29 の「今の値段の所」の列と、K23 の数え方の案の列。止める条件は足さない。
python -B step_m_table.py DIR   (DIR は c.pkl の置き場所)。元の表は書き換えない。値段は表の説明文(_why)から読む。"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


L = _load("v7stepl", HERE / "code/step_l_pics.py")
B, S, read, np, pd, I, END = L.B, L.S, L.read, L.np, L.pd, L.I, L.END
TFR = {"4時間足": "H4", "1時間足": "H1", "15分足": "M15"}
NEW = ["now_px", "band_lo", "band_hi", "neck_px", "role_px", "h4_atr_pips", "k31_dist_pips", "k31_now", "neck_dist_pips", "role_dist_pips", "k29_spread_pips", "k29_now",
       "k23_tf", "k23_px", "k23_n_ok", "k23_c4_after", "k23_c2_cluster"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順M の列(記録だけ。止める条件ではない)。勝ち負けは計算していない。\n"
        "# now_px=場面の足(時刻の5分足)の終値。k31_now=元の K31 が○で、帯の中か、その足と直前12本の5分足が帯に触れている。\n"
        "# k29_now=k31_now・K33・K36 が○で、帯・首の線・役割の線がどれも今の値段から 4時間足ATRの0.25倍以内。0.25 は K23 条件1 と同じ幅を借りた AI の仮の数字。\n"
        "# k29_spread_pips=3つの値段(帯は今の値段を帯の中に寄せた点=外なら近い端・首の線・役割の線)の一番高い物と低い物の差。\n"
        "# k23_c4_after=元の表の K23_v2_breaks(線が出来てから抜けた足の前まで。131 は線の山谷の足から場面の抜けの前まで)。k23_c2_cluster=止めの間が16本以内の物を1回にまとめた数(16 は AI の仮の数字)。\n")


def stops_at(d, T, tf, px):
    off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (v[off:n] for v in d.arr[tf]); a = max(0, len(c) - read.LEVEL_LOOK[tf])
    got, _ = read.v5.touch_events(o, h, l, c, d.X["atr"][tf][:n - off], px, a, len(c))
    return [off + i for i, _s in got]


def flips(d, tf, px, a, z):
    """終値が帯(±3pips)の反対側へ移った足と向き。"""
    c = d.arr[tf][3][a:z]; side = np.where(c > px + read.Z, 1, np.where(c < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
    return [(a + int(at[k]), int(s[k])) for k in range(1, len(s)) if s[k] != s[k - 1]]


def clusters(touches, gap=16):
    return sum(1 for k, i in enumerate(touches) if k == 0 or i - touches[k - 1] > gap)


def born_131(d, T, tf, px):
    """131 の K23 の線(一番近い山谷の値段)が出来た足の閉じた時刻。数える範囲の中の、その値段の一番古い山谷(+右の本数)。"""
    off = d.off.get(tf, 0); n = d.n_at(tf, T); a = off + max(0, n - off - read.LEVEL_LOOK[tf]); _, h, l, _ = d.arr[tf]; w = read.WING[tf]
    T_, L_ = read.pivots(d, tf)
    q = [i for P, v in ((T_, h), (L_, l)) for i in P if a <= i and i + w <= n - 1 and abs(v[i] - px) < 5e-4]
    return d.end[tf][min(q) + w] if q else None


def add(d, r, is131, bad):
    T = np.datetime64(r.time_utc, "ns"); n5 = d.n_at("M5", T); _, h5, l5, c5 = d.arr["M5"]; now = float(c5[n5 - 1])
    atr = 100 * float(d.X["atr"]["H4"][d.n_at("H4", T) - 1 - d.off.get("H4", 0)])
    o = {k: "" for k in NEW}; o.update(now_px=round(now, 3), h4_atr_pips=round(atr, 1), k31_now="×", k29_now="×")
    m = re.search(r"帯([\d.]+)〜([\d.]+)", r.K31_why.split(" / 参考")[0])
    band = neck = role = None
    if m:
        lo, hi = band = (float(m[1]), float(m[2])); dist = 100 * max(lo - now, now - hi, 0.0)
        touch = bool(((l5[n5 - 13:n5] <= hi) & (h5[n5 - 13:n5] >= lo)).any())
        o.update(band_lo=lo, band_hi=hi, k31_dist_pips=round(dist, 1), k31_now="○" if r.K31 == "○" and (dist == 0 or touch) else "×")
    if r.K33 == "○":
        neck = float(re.search(r"首([\d.]+)", r.K33_why)[1]); o.update(neck_px=neck, neck_dist_pips=round(100 * abs(neck - now), 1))
    m = re.match(r"([\d.]+)\(\d+pips\):", r.K36_why)
    if m: role = float(m[1]); o.update(role_px=role, role_dist_pips=round(100 * abs(role - now), 1))
    if band and neck and role:
        v = [min(max(now, band[0]), band[1]), neck, role]; o["k29_spread_pips"] = round(100 * (max(v) - min(v)), 1)
        near = max(o["k31_dist_pips"], o["neck_dist_pips"], o["role_dist_pips"]) <= .25 * atr + 1e-9
        o["k29_now"] = "○" if o["k31_now"] == "○" and r.K33 == "○" and r.K36 == "○" and near else "×"
    m = re.match(r"([\d.]+)\([^)]*?(4時間足|1時間足|15分足)(?:で数える|の山谷)", r.K23_why)
    if r.K23 in ("○", "×") and m:
        px, tf = float(m[1]), TFR[m[2]]; st = stops_at(d, T, tf, px)
        said = re.search(r"止め(\d+)回=(.) キリ番まで[\d.]+pips=(.) 抜け(\d+)回=(.)", r.K23_why); f1 = re.search(r"上の足で引ける=(.)", r.K23_why)[1]
        if len(st) != int(said[1]): bad.append((r.id, "止め", len(st), said[1]))
        o.update(k23_tf=tf, k23_px=px, k23_n_ok=[f1, said[2], said[3], said[5]].count("○"), k23_c2_cluster=clusters(st))
        if is131:
            b = born_131(d, T, tf, px)
            if b is None: bad.append((r.id, "山谷が無い", tf, px))
            else: o["k23_c4_after"] = len(flips(d, tf, px, d.n_at(tf, b), d.n_at(tf, T - np.timedelta64(5, "m"))))
        else: o["k23_c4_after"] = int(r.K23_v2_breaks)
    elif r.K23 in ("○", "×"): bad.append((r.id, "K23の文が読めない", r.K23_why[:60]))
    return o


if __name__ == "__main__":
    folder = Path(sys.argv[1]); m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
    V = HERE.parent / "v7_items/tables"
    one = B.read_csv(V / "items_131.csv"); two = B.read_csv(V / "items2_131.csv")
    one = one.merge(two.drop(columns=["time_utc", "tf", "side"]), on="id")
    sets = [("131", one[one.time_utc < END]), ("2y_extra", L.table("2y_extra")), ("halfyear", L.table("halfyear"))]
    for name, T in sets:
        rows = []; bad = []
        for n, r in enumerate(T.itertuples(), 1):
            o = add(d, r, name == "131", bad)
            rows.append(dict(id=r.id, time_utc=r.time_utc, side=r.side, tf=r.tf, K31=r.K31, K29=r.K29, K33=r.K33, K36=r.K36, K23=r.K23, **o))
            if n % 2000 == 0: print(name, n, "/", len(T), flush=True)
        R = pd.DataFrame(rows); out = HERE / f"tables/step_m_items_{name}.csv"
        if name != "131": out = Path(str(out) + ".gz")
        text = HEAD + R.to_csv(index=False)
        if out.suffix == ".gz":
            import gzip
            out.write_bytes(gzip.compress(text.encode(), mtime=0))
        else: out.write_text(text)
        n_ = lambda k: int((R[k] == "○").sum())
        v = lambda k: pd.to_numeric(R[k], errors="coerce")
        print(name, "行", len(R), "| K31○", n_("K31"), "k31_now○", n_("k31_now"), "| K29○", n_("K29"), "k29_now○", n_("k29_now"),
              "| k23_n_ok", v("k23_n_ok").value_counts().sort_index().to_dict(), "| c4_after<3", int((v("k23_c4_after") < 3).sum()), "c2_cluster>=3", int((v("k23_c2_cluster") >= 3).sum()),
              "| 4条件のある行", int(v("k23_n_ok").notna().sum()), "| 合わない", len(bad), bad[:4], flush=True)
        both = (R.K31 == "○") | (R.k31_now == "○")
        print("  K33○かつK36○かつk31_now○", int(((R.K33 == "○") & (R.K36 == "○") & (R.k31_now == "○")).sum()), " K29○でK33×", int(((R.K29 == "○") & (R.K33 != "○")).sum()),
              " K23×で c4_after<3 かつ cluster>=3", int(((R.K23 == "×") & (v("k23_c4_after") < 3) & (v("k23_c2_cluster") >= 3)).sum()),
              " K23○で cluster<3", int(((R.K23 == "○") & (v("k23_c2_cluster") < 3)).sum()), flush=True)
        if name == "halfyear": print(R[R.id.isin(["R1168", "R1610"])][["id", "K23", "k23_n_ok", "k23_c4_after", "k23_c2_cluster"]].to_string(index=False))
        if name == "2y_extra": print(R[R.id.isin(["X3649", "X3651", "X3675", "X0285"])][["id", "k31_dist_pips", "k29_spread_pips", "k31_now", "k29_now", "k23_c2_cluster"]].to_string(index=False))
