"""実験。観測専用 / READY通知不可 / 売買未使用。手順FC2: K53 を丸め・許しなしで付け直す、逆向きの足のひげ=実体の誤差を直す、ダイバージェンスの値段差と穴の記録。
入る時刻より後の足は使わない。勝ち負けは読まない。 python -B step_fc2.py table | cut | other | ties  -> tables/step_fc2_cols.csv.gz"""
import gzip, importlib.util, pickle, re, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fc")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


F = _load("fc2c", "step_fc_cols.py"); BR = _load("fc2br", "step_br_check.py"); D = _load("fc2db", "step_db_tri.py")
np, pd, rd, read, OK, NG = F.np, F.pd, F.rd, F.read, F.OK, F.NG
EPS6 = 1e-6


class Ctx:
    def __init__(self):
        self.X = F.Lines(); m = BR.minutes(); self.B = {tf: BR.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
        self.G = {}
        for p in ("halfyear", "2y_extra"):
            L = BR.read_csv(TAB / f"scene_lines_{p}.csv")
            for r in L[L.after_back_t != ""].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False):
                self.G.setdefault((r.after_back_t, r.side, r.line_id), r)
        self.rep = pd.concat([rd(f"items45_{p}.csv.gz")[["id", "time_utc", "side", "rep_line_id"]] for p in ("halfyear", "2y_extra")]).set_index("id")
        self.e2 = rd("step_bj_e2.csv.gz").set_index("id")
        why = rd("step_ck_reasons.csv.gz"); self.why = why[why["item"] == "K53"].set_index("id").numbers
        self.ba = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
        self.c6 = rd("step_dw6_cols.csv.gz").set_index("id"); self.fc = rd("step_fc_cols.csv.gz").set_index("id")
        self.t5 = rd("step_cx2_trirows5.csv.gz").set_index("id"); self.tc = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")

    def e2_line(self, i, B=None):
        """step_bs_line と同じ式(丸めない)。"""
        B = B or self.B; a_ = self.rep.loc[i]; r = self.G[(a_.time_utc, a_.side, a_.rep_line_id)]
        if r.type != "1": return float(r.line_px)
        x = self.e2.loc[i]; bi = lambda t: int(np.searchsorted(B[r.tf]["end"], np.datetime64(t, "ns"), "left"))
        n5 = BR.n_at(B["M5"], np.datetime64(x.e2_t, "ns")); idx = BR.n_at(B[r.tf], B["M5"]["end"][n5 - 2]); a, b = bi(r.a_t), bi(r.b_t)
        return float(r.a_px) + (float(r.b_px) - float(r.a_px)) / (b - a) * (idx - a)


def k53(C, i, d, B=None):  # K53
    """-> (答え, 線, 要る値段幅, 元の式の種類, 表の線との照らし)。丸めない線・丸めない ATR・許しは誤差の 1e-6 だけ。"""
    x = C.X.main.loc[i]; sg = 1 if x.向き == "買い" else -1; stop = float(x.損切り); a5 = float(d.X["atr"]["M5"][d.n_at("M5", np.datetime64(x.入る時刻_utc[:16], "ns")) - 1])
    if i.endswith("_cf") or x.形 == "c":
        b = i[:-3] if i.endswith("_cf") else i; y = C.X.tri.loc[b]
        if i.endswith("_cf"):
            up = sg > 0; t = C.tc.at[b, "次の足_終わり"]
        else: up = y.c_side == "上"; t = y.c_break_t
        ln = D.line(d, y, "upper" if up else "lower"); j = d.n_at("M5", np.datetime64(t, "ns")) - 1
        line = float(D.at(ln, d.n_at(y.tf, D.CY.read.prev5(d, j))))
        gap = None if i.endswith("_cf") else abs(line - float(y.c_line_px))
        need = .5 * a5; return OK if sg * (line - stop) >= need - EPS6 else NG, line, need, "三角の線", gap
    t = C.why.get(i, ""); m = re.search(r"直近の5分足の山谷 ([\d.]+) の外に", t)
    if m: return OK if sg * (float(m[1]) - stop) > EPS6 else NG, float(m[1]), 0.0, "首の山谷", None
    typ = C.ba.at[i, "rep_type"]
    if typ in ("2", "3"):
        px = float(C.ba.at[i, "k53_right_px"]); return OK if sg * (px - stop) > EPS6 else NG, px, 0.0, "右の肩", None
    line = C.e2_line(i, B); mt = re.search(r"今の線 ([\d.]+) ", t)
    gap = abs(line - float(mt[1] if mt else C.e2.at[i, "e2_line_px"]))
    if typ == "1": need = .5 * a5; return OK if sg * (line - stop) >= need - EPS6 else NG, line, need, "斜めの線", gap
    return OK if sg * (line - stop) > EPS6 else NG, line, 0.0, "水平の線", gap


def against(d, T, sg):
    k = F.I._last5(dict(R=dict(T=str(T)[:19]), d=d, sg=sg)); w = k["uw"] if sg > 0 else k["lw"]
    if k["colour"] not in (sg, 0) and float(f"{k['body']:.2f}") >= 1.0: return "有"
    return "有" if w > k["body"] + EPS6 else "無し"


def gap_kind(d, tf, a, b):
    e = d.end[tf][a:b + 1]; step = np.diff(e).astype("timedelta64[m]").astype(int); one = dict(M5=5, M15=15, H1=60, H4=240)[tf]
    big = step[step > one]
    return "無し" if not len(big) else "週末" if (big >= 24 * 60).any() else "データの穴"


def diver(C, i, d):
    r = C.fc.loc[i]
    if not r.ダイバ_t1: return dict(ダイバ_値段差pips="", ダイバ_値段差ATR="", ダイバ_間の穴="")
    tf = r.場面の足; T = np.datetime64(r.入る時刻_utc[:16], "ns"); n = d.n_at(tf, T); px = d.arr[tf][2 if r.向き == "買い" else 1]
    a, b = (int(np.searchsorted(d.end[tf], np.datetime64(r[k], "ns"), "left")) for k in ("ダイバ_t1", "ダイバ_t2")); assert b < n
    diff = abs(px[b] - px[a]); atr = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
    return dict(ダイバ_値段差pips=round(100 * diff, 1), ダイバ_値段差ATR=round(diff / atr, 2), ダイバ_間の穴=gap_kind(d, tf, a, b))


def row(C, i, d, B=None):
    x = C.X.main.loc[i]; T = np.datetime64(x.入る時刻_utc[:16], "ns"); sg = 1 if x.向き == "買い" else -1
    ans, line, need, kind, gap = k53(C, i, d, B)
    return dict(id=i, K53_前=C.c6.at[i, "K53"], K53=ans, K53_線=round(line, 5), K53_外へpips=round(100 * sg * (line - float(x.損切り)), 3), K53_要るpips=round(100 * need, 3), K53_線の種類=kind,
                K53_表の線との差pips="" if gap is None else round(100 * gap, 3), 逆向きの足_line_前=C.fc.at[i, "逆向きの足_line"], 逆向きの足_line=against(d, T, sg), **diver(C, i, d))


def table():
    p = WORK / "fc2.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; C = Ctx(); t0 = time.time()
    for i in C.X.main.id:
        if i in done: continue
        if time.time() - t0 > 40: break
        done[i] = row(C, i, C.X.d)
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(C.X.main))
    if len(done) < len(C.X.main): return
    T = pd.DataFrame([done[i] for i in C.X.main.id])
    (TAB / "step_fc2_cols.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順FC2。作り方 code/step_fc2.py。勝ち負けは読まない。\n" + T.to_csv(index=False)).encode(), mtime=0))
    d = T[T.K53 != T.K53_前]; print("K53 変わる", len(d), (d.K53_前 + "→" + d.K53).value_counts().to_dict(), C.X.main.loc[d.id].組_合わせ.value_counts().to_dict())
    print(" ".join(f"{r.id}:{r.K53_前}{r.K53}" for r in d.itertuples()))
    q = T[T.逆向きの足_line != T.逆向きの足_line_前]; print("逆向き 変わる", len(q), q.id.tolist())
    g = pd.to_numeric(T.K53_表の線との差pips, errors="coerce"); print("表の線との差 0.051pips 超", int((g > .051).sum()), T.id[g > .051].tolist()[:8])
    print("穴", T.ダイバ_間の穴.value_counts().to_dict())


def cut_test():
    FC = _load("fc2chk", "step_fc_check.py"); p = WORK / "fc2cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; C = Ctx(); t0 = time.time()
    ids = [str(i) for i in np.random.RandomState(302).choice(sorted(C.X.main.id), 30, replace=False)]
    for i in ids:
        if i in done: continue
        if time.time() - t0 > 30: break
        T = np.datetime64(C.X.main.at[i, "入る時刻_utc"][:16], "ns")
        B = {tf: {k: v[:BR.n_at(b, T)] for k, v in b.items()} for tf, b in C.B.items()}
        a = row(C, i, C.X.d); b = row(C, i, FC.cut(C.X.d, T), B)
        done[i] = [k for k in a if str(a[k]) != str(b[k])]
    p.write_bytes(pickle.dumps(done)); bad = {i: k for i, k in done.items() if k}
    print("後の足を消した", len(done), "/", len(ids), "違い", len(bad), list(bad.items())[:4])


def other():
    C = Ctx(); d = C.X.d; T_ = rd("step_fc2_cols.csv.gz").set_index("id"); bad = {}
    o, h, l, c = d.arr["M5"]
    ids = [str(i) for i in np.random.RandomState(304).choice(sorted(T_.index), 200, replace=False)]
    for i in ids:
        r = T_.loc[i]; x = C.X.main.loc[i]; T = np.datetime64(x.入る時刻_utc[:16], "ns"); sg = 1 if x.向き == "買い" else -1; miss = lambda k: bad.setdefault(k, []).append(i)
        j = int(np.searchsorted(d.end["M5"], T, "right")) - 1; a5 = d.X["atr"]["M5"][j]
        O, H, Lw, Cl = (int(round(1000 * float(v[j]))) for v in (o, h, l, c))                        # 0.001 円の整数で比べる
        col = (Cl > O) - (Cl < O); w = H - max(O, Cl) if sg > 0 else min(O, Cl) - Lw
        big = col == -sg and float(f"{abs(Cl - O) / 1000 / a5:.2f}") >= 1
        if ("有" if big or w > abs(Cl - O) else "無し") != r.逆向きの足_line: miss("逆向き")
        # K53: 線を 5 分足の読み(d)の本数で作り直す
        if r.K53_線の種類 in ("斜めの線", "水平の線") and x.形 == "e2":
            a_ = C.rep.loc[i]; g = C.G[(a_.time_utc, a_.side, a_.rep_line_id)]
            if g.type == "1":
                e = d.end[g.tf]; ia, ib = (int(np.searchsorted(e, np.datetime64(t, "ns"), "left")) for t in (g.a_t, g.b_t))
                idx = int(np.searchsorted(e, d.end["M5"][int(np.searchsorted(d.end["M5"], np.datetime64(C.e2.at[i, "e2_t"], "ns"), "right")) - 2], "right"))
                line = float(g.a_px) + (float(g.b_px) - float(g.a_px)) * (idx - ia) / (ib - ia)
            else: line = float(g.line_px)
        else: line = float(r.K53_線)
        need = .5 * a5 if r.K53_線の種類 in ("斜めの線", "三角の線") else 0
        out = sg * (line - float(x.損切り))
        want = OK if (out >= need - 1e-6 if need else out > 1e-6) else NG
        if want != r.K53: miss("K53")
        if r.ダイバ_値段差pips != "":
            f = C.fc.loc[i]; tf = f.場面の足; s = pd.Series(d.arr[tf][2 if sg > 0 else 1], index=pd.DatetimeIndex(d.end[tf]))
            t1, t2 = pd.Timestamp(f.ダイバ_t1), pd.Timestamp(f.ダイバ_t2)
            if abs(round(100 * abs(s[t2] - s[t1]), 1) - float(r.ダイバ_値段差pips)) > .05: miss("値段差")
            st = s[t1:t2].index.to_series().diff().max(); one = pd.Timedelta(minutes=dict(M5=5, M15=15, H1=60, H4=240)[tf])
            want = "無し" if not st > one else "週末" if st >= pd.Timedelta("24h") else "データの穴"
            if want != r.ダイバ_間の穴: miss("穴")
    print("別の書き方", len(ids), "行 違い", {k: (len(v), v[:5]) for k, v in bad.items()} or 0)


def ties():
    """ひげ>実体 の比べが、値段では同じ長さなのに誤差で答えを変える足を探し、その足を読む行を数える(直さない)。"""
    C = Ctx(); d = C.X.d; flip = {}
    for tf in ("M5", "M15"):
        o, h, l, c = d.arr[tf]; off = d.off.get(tf, 0); A = d.X["atr"][tf]
        body = np.abs(c - o); up = h - np.maximum(o, c); dn = np.minimum(o, c) - l; a = np.r_[np.full(off, np.nan), A][:len(c)]
        B_, U, L_ = body / a, up / a, dn / a; col = np.sign(c - o)
        tie = lambda w, wa: (np.round(w * 1000) == np.round(body * 1000)) & (wa > B_)
        conf = np.flatnonzero((B_ >= 1 - 1e-9) & (((col > 0) & tie(up, U)) | ((col < 0) & tie(dn, L_))))                      # K42・K40: confirm が「確かめの足でない」になる
        name = {1: np.flatnonzero(tie(dn, L_) & (L_ >= .5)), -1: np.flatnonzero(tie(up, U) & (U >= .5))}                      # K41: 「長い下(上)ヒゲ」の名前が余分に付く
        flip[tf] = (conf, name, col)
        print(tf, "誤差で変わる足(全期間): 確かめの足の否定", len(conf), "長いひげの名前 下", len(name[1]), "上", len(name[-1]))
    ck = rd("step_ck_items.csv.gz").set_index("id"); out = {"K42_直前の足": [], "K41_直前の足の名前": [], "K40_抜けから入るまでに確かめの足": [], "cf_前の逆向きの足": []}
    for i in C.X.main.id:
        x = C.X.main.loc[i]; T = np.datetime64(x.入る時刻_utc[:16], "ns"); sg = 1 if x.向き == "買い" else -1
        ans = C.t5 if i in C.t5.index else ck
        have = i in ans.index
        for tf in ("M5", "M15"):
            conf, name, col = flip[tf]; j = d.n_at(tf, T) - 1
            hit = j in conf and col[j] == sg
            if tf == "M5" and hit and have and ans.at[i, "K42"] == NG: out["K42_直前の足"].append(i)
            if j in name[sg] and have and ans.at[i, "K41"] == OK and i not in out["K41_直前の足の名前"]: out["K41_直前の足の名前"].append(i)
        try: brk = C.X.scene(i)[2]
        except (KeyError, AssertionError): continue
        for tf in ("M5", "M15"):
            conf, name, col = flip[tf]
            if have and ans.at[i, "K40"] == NG and any(col[j] == sg and brk < d.end[tf][j] <= T for j in conf):
                if i not in out["K40_抜けから入るまでに確かめの足"]: out["K40_抜けから入るまでに確かめの足"].append(i)
    for k, v in out.items(): print(k, len(v), v)


if __name__ == "__main__":
    dict(table=table, cut=cut_test, other=other, ties=ties)[sys.argv[1]]()
