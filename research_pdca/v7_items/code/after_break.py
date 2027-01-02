"""実験。観測専用 / READY通知不可 / 売買未使用。D42: 抜けた足の後の時刻で、同じプログラム(read→items)を走らせる試験用の表。
入る場面の一覧ではない。勝ち負けは見ない。その時刻より後の足は使わない。
python -B after_break.py run DIR 0|1 [秒]   (2つに分けて走らせる。途中で止まっても続きから)
python -B after_break.py report DIR        表と回数
python -B after_break.py cut DIR [秒]      表の12行を、後の足を消したデータで作り直して同じか"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7items", HERE / "code/items.py")
I = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(I)
read, np, pd, v6h = I.read, I.np, I.pd, I.v6h
AFTER = (0, 1, 3, 6, 12, 24)                    # 0 は比べる元(抜けた足の時刻)
KEYS = ("K14", "K24", "K28", "K29", "K40", "K43")
OUT = HERE / "tables/after_break.csv"


def later(d, T, n):
    """T に閉じた5分足から n 本後の5分足が閉じる時刻。"""
    i = d.n_at("M5", np.datetime64(T.replace(" ", "T"), "ns")) - 1
    return str(d.end["M5"][i + n])[:19]


def one(c, s, n, T):
    d = read.prep(c); R = read.read(c, np.datetime64(T, "ns")); x = dict(R=R, d=d, tf=s["tf"], sg=s["sg"])
    A = {k: {**I.FUNCS, **I.FUNCS2}[k](x) for k in KEYS}
    e, kind = I.scene_line(x)
    o = dict(id=s["id"], after=n, time_utc=T, tf=s["tf"], side="買い" if s["sg"] > 0 else "売り", close=round(R["close_px"], 3))
    o.update(line_kind=kind, line_brk_t="" if e is None else e["brk_t"], line_state="" if e is None else e["state"],
             line_pts="" if e is None else f"{int(e['ln'][0])}-{int(e['ln'][2])}",
             gap_pips="" if e is None else round(100 * s["sg"] * (R["close_px"] - float(v6h.at(e["ln"], d.n_at(s["tf"], np.datetime64(T, "ns"))))), 1))
    for k in KEYS: o[k], o[f"{k}_why"] = A[k]
    o.update(I.k24_away_cols(x)); o.update(old_cols(x))
    return o


def old_cols(x):
    """前の答え(K24・K40・K43)と、K43 の理想の印。"""
    return dict(K24_old2=I.k24(x, prev=True)[0], K40_old2=I.k40_old2(x), K24_old=I.k24(x, old=True)[0], K40_old=I.k40(x, old=True)[0], K43_old=I.k43_old(x), K43_old2=I.k43_old2(x), **I.k43_cols(x))


def keep(folder, part):
    p = Path(folder) / f"after_{part}.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S.get("_stamp") != stamp(): S = {"_stamp": stamp()}
    return p, S


def stamp():
    return I.stamp() + str(Path(__file__).stat().st_size)


def run(folder, part, budget):
    p, S = keep(folder, part); start = time.time(); m1, c = I.test_read.load(folder); d = read.prep(c)
    todo = I.scenes()[part::2]
    for s in todo:
        for n in AFTER:
            if (s["id"], n) in S or time.time() - start > budget: continue
            S[(s["id"], n)] = one(c, s, n, later(d, s["T"], n))
    p.write_bytes(pickle.dumps(S)); print("part", part, len(S) - 1, "/", len(todo) * len(AFTER), flush=True)


def table(folder):
    S = {**keep(folder, 0)[1], **keep(folder, 1)[1]}
    rows = [S[(s["id"], n)] for s in I.scenes() for n in AFTER]
    T = pd.DataFrame(rows)
    base = {r["id"]: (r["line_pts"], r["line_brk_t"]) for r in rows if r["after"] == 0}
    T.insert(T.columns.get_loc("line_pts") + 1, "same_line_as_break", [int((r["line_pts"], r["line_brk_t"]) == base[r["id"]]) for r in rows])
    return T


def report(folder):
    T = table(folder)
    OUT.write_text("# 実験。観測専用 / READY通知不可 / 売買未使用。試験用の表(入る場面の一覧ではない)。131の時刻(直す前のプログラムの場面)の抜けた足の after 本後(5分足)。勝ち負けは計算していない。\n")
    T.to_csv(OUT, mode="a", index=False)
    for k in KEYS:
        print(k); print(pd.crosstab(T.after, T[k]).to_string())
    print("同じ線のまま", T.groupby("after").same_line_as_break.sum().to_dict())


def cut(folder, budget):
    p = Path(folder) / "after_cut.pkl"; S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S.get("_stamp") != stamp(): S = {"_stamp": stamp()}
    T = table(folder); rows = T[T.after > 0].iloc[::(len(T[T.after > 0]) // 12)].head(12)
    start = time.time(); m1, c = I.test_read.load(folder); scenes = {s["id"]: s for s in I.scenes()}
    for r in rows.to_dict("records"):
        key = (r["id"], r["after"])
        if key in S or time.time() - start > budget: continue
        t = pd.Timestamp(r["time_utc"]); c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t)
        got = one(c2, scenes[r["id"]], r["after"], r["time_utc"])
        S[key] = [k for k in got if str(got[k]) != str(r[k])]
    p.write_bytes(pickle.dumps(S)); bad = {k: v for k, v in S.items() if k != "_stamp" and v}
    print("後の足の試験(表の行)", len(S) - 1, "/", len(rows), "違う行", len(bad), list(bad.items())[:4])


# ---------------- D46: 抜けた時刻の場面の線を固定して、決着まで同じ線で読む(試しの表だけ) ----------------
MAX_BARS = 48
GAP = np.timedelta64(15, "m")                   # これより長い足の間 = 週末・データの穴(AI の仮定)
FROZEN = HERE / "tables/after_break_frozen.csv"
TIMES = HERE / "tables/after_break_frozen_times.csv"
HOLD = {}
_scene_line = I.scene_line
I.scene_line = lambda x: (HOLD["e"], HOLD["kind"]) if HOLD else _scene_line(x)


class Frozen:
    """場面の時刻 T の線(両端の足と値段)を固定する。状態だけを、各時刻までの足で read.state_of で読み直す。"""
    def __init__(self, c, s):
        HOLD.clear()
        self.c, self.s, self.d = c, s, read.prep(c); d = self.d
        T = np.datetime64(s["T"].replace(" ", "T"), "ns"); self.i0 = d.n_at("M5", T) - 1
        x = dict(R=read.read(c, T), d=d, tf=s["tf"], sg=s["sg"]); e, kind = _scene_line(x)
        self.e0, self.kind = e, kind
        if e is None: return
        self.born = int(e["ln"][2]) + read.WING[s["tf"]] + 1
        st = read.state_of(d, T, s["tf"], e["ln"], s["sg"], self.born)
        assert (st["state"], st["brk_t"]) == (e["state"], e["brk_t"]), (s["id"], st, e)

    def at(self, n, full=False):
        """抜けた足の時刻から n 本後。-> x(HOLD に固定した線を入れる)。full は K14・K40 用に読み全体。"""
        d, s = self.d, self.s; T = d.end["M5"][self.i0 + n]
        e = {**self.e0, **read.state_of(d, T, s["tf"], self.e0["ln"], s["sg"], self.born)}
        R = read.read(self.c, T) if full else dict(T=str(T)[:19])
        e = I.fix_back(dict(R=R, d=d, tf=s["tf"], sg=s["sg"]), e)          # 返した足は items の決まりで探し直す
        HOLD.update(e=e, kind=self.kind)
        return dict(R=R, d=d, tf=s["tf"], sg=s["sg"]), e

    def m5(self, t):
        return int(np.searchsorted(self.d.end["M5"], np.datetime64(t, "ns"), "left"))


FK = ("K14", "K24", "K28", "K40", "K42", "K43")


def answers(x):
    return {k: {**I.FUNCS, **I.FUNCS2}[k](x) for k in FK}


def frozen_one(c, s):
    """-> (1場面1行, AFTER の時刻の行のリスト)"""
    F = Frozen(c, s); d, sg = F.d, s["sg"]
    base = dict(id=s["id"], T_utc=s["T"], tf=s["tf"], side="買い" if sg > 0 else "売り")
    if F.e0 is None: return dict(base, outcome="線が無い"), []
    e0 = F.e0; brk = e0["brk_t"] if e0["state"] != "抜けていない" else ""
    out = confirm = decide = back = None; replaced = 0
    for n in range(1, MAX_BARS + 1):
        if F.i0 + n >= len(d.end["M5"]): break
        x, e = F.at(n)
        cur = e["brk_t"] if e["state"] != "抜けていない" else ""
        if not brk: brk = cur
        k28, k43 = I.k28(x)[0], I.k43(x)[0]
        if brk and cur and cur != brk: replaced = 1; out = "b"; decide = n; break      # 前の抜けは失敗して、次の抜けになった
        if confirm is None and k28 == I.OK: confirm = n
        if back is None and e["state"] == "戻って返した": back = (n, e["back_t"], k43, I.k43(x)[1])   # 線の読みが初めて「返した」になった所(K43 が×でも記録)
        if k43 == I.OK: out = "a"; decide = n; break
        if e["state"] == "抜け失敗": out = "b"; decide = n; break
    if out is None: out = "c"; decide = n
    x, e = F.at(decide, full=True); A = answers(x); A_dec_t = str(d.end["M5"][F.i0 + decide])[:19]
    ab = dict(a="戻って返した", b="抜け失敗", c="時間切れ")[out]
    o = dict(base, outcome=out, outcome_name=ab, decide_t=A_dec_t, bars_after_T=decide, brk_t=brk, line_kind=F.kind,
             line_a_t=str(d.end[s["tf"]][int(e0["ln"][0])])[:16], line_b_t=str(d.end[s["tf"]][int(e0["ln"][2])])[:16],
             line_a_px=round(float(v6h.at(e0["ln"], int(e0["ln"][0]))), 3), line_b_px=round(float(v6h.at(e0["ln"], int(e0["ln"][2]))), 3),
             state_at_T=e0["state"], state=e["state"], touch_t=e["touch_t"], back_t=e["back_t"], new_break_replaced=replaced)
    o.update(bars_from_break="", bars_from_confirm="" if confirm is None else decide - confirm, away_pips="", away_atr="", ret_depth_atr="", ret_count="", gap_crossed="", by_gap=0)
    if brk:
        ib, idec = F.m5(brk), F.i0 + decide; o["bars_from_break"] = idec - ib
        eb = dict(e, brk_t=brk); HOLD["e"] = eb
        i, n5, line = I._after_break(x, eb); cl = d.arr["M5"][3]; A5 = I.scene_atr(x)
        far = max(float(sg * (cl[j] - line(j))) for j in range(ib, idec + 1))
        o.update(away_pips=round(100 * far, 1), away_atr=round(far / A5, 2), gap_crossed=int(bool((np.diff(d.end["M5"][ib:idec + 1]) > GAP).any())))
        # 戻りの深さと回数は k43_back と同じ式(返していない時は、決着の足まで)
        HOLD["e"] = dict(eb, state="戻って返した", back_t=e["back_t"] if out == "a" else str(d.end["M5"][idec])[:16])
        if idec > ib:
            b = I.k43_back(x); o.update(ret_depth_atr=round(b["depth"], 2), ret_count=b["returns"])
        if out == "a":
            j = F.m5(e["back_t"]); o["by_gap"] = int(abs(float(d.arr["M5"][0][j] - cl[j - 1])) >= A5 - I.EPS)
        HOLD["e"] = e
    ct = ""
    if confirm is not None: ct = str(d.end["M5"][F.i0 + confirm])[:19]
    o.update(confirm_t=ct, confirm_bars=confirm if confirm is not None else "")
    o.update(returned_t="" if back is None else back[1], returned_bars="" if back is None else back[0],
             returned_K43="" if back is None else back[2], returned_K43_why="" if back is None else back[3])
    for k in FK: o[k], o[f"{k}_why"] = A[k]
    o.update(I.k24_away_cols(x)); o.update(old_cols(x))
    rows = []
    for n in AFTER[1:]:
        if F.i0 + n >= len(d.end["M5"]): break
        x, e = F.at(n, full=True); A = answers(x)
        r = dict(base, after=n, time_utc=str(d.end["M5"][F.i0 + n])[:19], line_brk_t=e["brk_t"], line_state=e["state"])
        for k in FK: r[k], r[f"{k}_why"] = A[k]
        r.update(I.k24_away_cols(x)); r.update(old_cols(x)); rows.append(r)
    HOLD.clear()
    return o, rows


def run_frozen(folder, part, budget):
    p, S = keep(folder, f"f{part}"); start = time.time(); m1, c = I.test_read.load(folder)
    todo = I.scenes()[part::2]
    for s in todo:
        if s["id"] in S or time.time() - start > budget: continue
        S[s["id"]] = frozen_one(c, s)
    p.write_bytes(pickle.dumps(S)); print("part", part, len(S) - 1, "/", len(todo), flush=True)


def frozen_tables(folder):
    S = {**keep(folder, "f0")[1], **keep(folder, "f1")[1]}
    return pd.DataFrame([S[s["id"]][0] for s in I.scenes()]), pd.DataFrame([r for s in I.scenes() for r in S[s["id"]][1]])


def dist(T):
    q = T[T.K24 == I.OK]; a = pd.to_numeric(q.K24_max_away_atr); b = pd.to_numeric(q.K24_bars_away)
    return (f"K24○ {len(q)}行: 離れ0.3未満 {int((a < .3).sum())}・0.3〜1.0 {int(((a >= .3) & (a < 1)).sum())}・1.0以上 {int((a >= 1).sum())} / "
            f"本数1 {int((b == 1).sum())}・2〜3 {int(((b >= 2) & (b <= 3)).sum())}・4以上 {int((b >= 4).sum())}")


def report_frozen(folder):
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。試験用の表(入る場面の一覧ではない)。131の時刻(直す前のプログラムの場面)の線を固定して読んだ。勝ち負けは計算していない。\n"
    T, U = frozen_tables(folder)
    for path, t in ((FROZEN, T), (TIMES, U)): path.write_text(head); t.to_csv(path, mode="a", index=False)
    print("決着", T.outcome.value_counts().to_dict())
    a = T[T.outcome == "a"]; print("(a) 抜けから", a.bars_from_break.median(), a.bars_from_break.min(), a.bars_from_break.max())
    ok = T[T.confirm_t != ""]; print("K28○", len(ok), "その後(b)", int((ok.outcome == "b").sum()), "(a)", int((ok.outcome == "a").sum()), "(c)", int((ok.outcome == "c").sum()))
    print("gap_crossed", T.gap_crossed.replace("", 0).astype(int).groupby(T.outcome).sum().to_dict(), "by_gap", int(T.by_gap.sum()), "入れ替わり", int(T.new_break_replaced.sum()))
    old = pd.read_csv(OUT, comment="#", keep_default_na=False); old = old[old.after > 0]
    m = old.merge(U, on=["id", "after"], suffixes=("_old", "_new"), how="inner")
    for k in ("K14", "K24", "K28", "K40", "K43"):
        print("違う", k, int((m[f"{k}_old"] != m[f"{k}_new"]).sum()), "/", len(m))
    print("どれか違う行", int(np.logical_or.reduce([m[f"{k}_old"] != m[f"{k}_new"] for k in ("K14", "K24", "K28", "K40", "K43")]).sum()), "/", len(m))
    print("入れ替わる表", dist(old)); print("固定(決着の時刻)", dist(T)); print("固定(1,3,6,12,24本後)", dist(U))
    for k in ("K24", "K28", "K43"): print(k); print(pd.crosstab(U.after, U[k]).to_string())


def cut_frozen(folder, budget):
    p = Path(folder) / "after_cutf.pkl"; S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S.get("_stamp") != stamp(): S = {"_stamp": stamp()}
    T, _ = frozen_tables(folder); rows = T[T.outcome != "線が無い"].iloc[::len(T) // 12].head(12)
    start = time.time(); m1, c = I.test_read.load(folder); scenes = {s["id"]: s for s in I.scenes()}; d = read.prep(c)
    for r in rows.to_dict("records"):
        if r["id"] in S or time.time() - start > budget: continue
        t = pd.Timestamp(r["decide_t"]); c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t)
        got = one_decision(c2, scenes[r["id"]], int(r["bars_after_T"]))
        S[r["id"]] = [k for k in got if str(got[k]) != str(r[k])]
    p.write_bytes(pickle.dumps(S)); bad = {k: v for k, v in S.items() if k != "_stamp" and v}
    print("後の足の試験(固定の表)", len(S) - 1, "/", len(rows), "違う行", len(bad), list(bad.items())[:4])


def one_decision(c2, s, n):
    """決着の足より後を消したデータで、同じ行を作り直す(足が n 本後までしか無いので、そこで打ち切る)。"""
    got = frozen_one(c2, s)[0]
    assert got["bars_after_T"] <= n
    return got


if __name__ == "__main__":
    mode, folder = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 80.0)
    elif mode == "cut": cut(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
    elif mode == "frozen": run_frozen(folder, int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 80.0)
    elif mode == "report_frozen": report_frozen(folder)
    elif mode == "cut_frozen": cut_frozen(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
    else: report(folder)
