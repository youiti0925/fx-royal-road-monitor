"""実験。観測専用 / READY通知不可 / 売買未使用。手順AA(D51): K23 の止めと抜けの数え方の案を列で並べる。K23 の答えは変えない。止める条件は足さない。勝ち負けは計算しない。
python -B step_aa_table.py DIR 何本目 本数 秒 / python -B step_aa_table.py DIR join"""
import gzip
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


ZT = _load("v7stepaazt", HERE / "code/step_z_table.py")
S, read, np, pd, END, CACHE = ZT.S, ZT.read, ZT.np, ZT.pd, ZT.END, ZT.CACHE
I = _load("v7stepaaitems", HERE.parent / "v7_items/code/items.py")
TFR = {"4時間足": "H4", "1時間足": "H1", "15分足": "M15"}
NEW = ["k23_tf", "k23_px", "k23_stops_now", "k23_stops_c24", "k23_stops_c96", "k23_breaks_now", "k23_breaks_since", "k23_breaks_since_c24", "k23_since_from", "k23_since_to", "k23_break_found",
       "k23_c1", "k23_c2_now", "k23_c2_c24", "k23_c2_c96", "k23_c3", "k23_c4_now", "k23_c4_since", "k23_c4_since_c24", "k23_n_ok_now", "k23_n_ok_v3"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AA(D51)の列(記録だけ。K23 の答えの列は変えていない。止める条件は足していない。勝ち負けは計算していない)。数え方は全部 AI の仮の決め方。\n"
        "# 本数は K23 が数える線の足。now=今の数え方(直近 M15 960本・H1 240本・H4 60本の全部)。\n"
        "# stops_c24/c96=前の触れから24本/96本以内の触れは同じ1回(つながる限りまとめる)。\n"
        "# breaks_since=最初の止め(触れた足の1本前の終値)から今の抜けの前まで。止めが無い行は範囲の頭から(since_from=窓の頭)。_c24=前のまたぎから24本以内のまたぎは同じ1回。\n"
        "# 今の抜けの前: halfyear・2y_extra は、その線の場面の行の時刻(抜けた5分足)の5分前までに閉じた足。131 は線が無いので、時刻までで最後に入る向きへまたいだ足の前(break_found=0 はまたぎ無しで時刻の5分前まで)。\n"
        "# c1〜c4=4条件の○×。n_ok_now=c1,c2_now,c3,c4_now の○の数。n_ok_v3=c1,c2_c24,c3,c4_since_c24。\n")
yn = lambda b: "○" if b else "×"


def merge(idx, gap):
    """時刻順の足の番号 -> 各番号の固まりの番号(1から)。"""
    out = []
    for k, i in enumerate(idx):
        out.append(1 if k == 0 else out[-1] + (i - idx[k - 1] > gap))
    return out


def count(d, T, tf, px, sg, line_t):
    """line_t=線の場面の行の時刻(抜け)。None=131。足の番号は d.arr[tf] の番号。"""
    off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (v[off:n] for v in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; a = max(0, len(c) - read.LEVEL_LOOK[tf])
    got, _ = read.v5.touch_events(o, h, l, c, atr, px, a, len(c))
    touches = [(off + i, s) for i, s in got]

    def flips(lo, hi):
        x = d.arr[tf][3][lo:hi]; side = np.where(x > px + read.Z, 1, np.where(x < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
        return [(lo + int(at[k]), int(s[k])) for k in range(1, len(s)) if s[k] != s[k - 1]]
    now = flips(off + a, n)
    zb = d.n_at(tf, T - np.timedelta64(5, "m")) if line_t is None else d.n_at(tf, line_t - np.timedelta64(5, "m"))
    found = 1
    if line_t is None:
        into = [i for i, s in flips(off + a, n) if s == sg]
        found = int(bool(into)); zb = into[-1] if into else zb
    frm = touches[0][0] - 1 if touches else off + a
    since = flips(frm, zb) if zb > frm else []
    return dict(a=off + a, n=n, touches=touches, now=now, since=since, frm=frm, to=zb, found=found, from_stop=bool(touches))


def row(d, r, K, line_t, sg):
    """r=行(time_utc)、K=(tf, px, K23_why)。"""
    tf, px, why = K; T = np.datetime64(r.time_utc, "ns"); x = count(d, T, tf, px, sg, line_t); q = I.score4(d, T, tf, px)
    said = re.search(r"止め(\d+)回=. .*?抜け(\d+)回=.", why)
    assert (q["stops"], q["breaks"]) == (len(x["touches"]), len(x["now"])) == (int(said[1]), int(said[2])), (r.id, why, q["stops"], q["breaks"])
    f1, f3 = (re.search(p, why)[1] == "○" for p in (r"上の足で引ける=(.)", r"キリ番まで[\d.]+pips=(.)"))
    assert (f1, f3) == (q["f"][0], q["f"][2]), (r.id, why)
    st = [i for i, _ in x["touches"]]; fl = [i for i, _ in x["since"]]
    g = lambda idx, gap: merge(idx, gap)[-1] if idx else 0
    s0, s24, s96 = len(st), g(st, 24), g(st, 96); b0, bs, bs24 = len(x["now"]), len(fl), g(fl, 24)
    stamp = lambda i: str(d.end[tf][min(i, len(d.end[tf]) - 1)])[:16]
    return dict(k23_tf=tf, k23_px=px, k23_stops_now=s0, k23_stops_c24=s24, k23_stops_c96=s96, k23_breaks_now=b0, k23_breaks_since=bs, k23_breaks_since_c24=bs24,
                k23_since_from=stamp(x["frm"]) if x["from_stop"] else "窓の頭", k23_since_to=stamp(x["to"] - 1), k23_break_found=x["found"],
                k23_c1=yn(f1), k23_c2_now=yn(s0 >= 3), k23_c2_c24=yn(s24 >= 3), k23_c2_c96=yn(s96 >= 3), k23_c3=yn(f3), k23_c4_now=yn(b0 < 3), k23_c4_since=yn(bs < 3), k23_c4_since_c24=yn(bs24 < 3),
                k23_n_ok_now=sum([f1, s0 >= 3, f3, b0 < 3]), k23_n_ok_v3=sum([f1, s24 >= 3, f3, bs24 < 3]))


def sets():
    """-> (名前, 手順Zの表, K23の行 [(tf, px, why) か None], 線の時刻, 線の候補の数)"""
    out = []
    for name in ("halfyear", "2y_extra", "131"):
        p = HERE / f"tables/step_z_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        Z = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert Z.time_utc.max() < END
        if name == "131":
            A = pd.read_csv(HERE.parent / "v7_items/tables/items_131.csv", comment="#", dtype=str, keep_default_na=False)
        else:
            A = pd.read_csv(HERE / f"tables/items45_{name}.csv.gz", comment="#", dtype=str, keep_default_na=False); A = A[A.time_utc < END]
            L = pd.read_csv(HERE / f"tables/scene_lines_{name}.csv", comment="#", dtype=str, keep_default_na=False); L = L[(L.time_utc < END) & (L.after_outcome == "戻って返した")]
            G = {k: v for k, v in L.groupby(["after_back_t", "side"])}
        A = A.set_index("id").loc[list(Z.id)].reset_index()
        K, T, many = [], [], 0
        for r in A.itertuples():
            m = re.match(r"([\d.]+)\([^)]*?(4時間足|1時間足|15分足)(?:で数える|の山谷)", r.K23_why)
            if r.K23 not in ("○", "×") or not m: K.append(None); T.append(None); continue
            K.append((TFR[m[2]], float(m[1]), r.K23_why))
            if name == "131": T.append(None); continue
            g = G[(r.time_utc, r.side)]
            g = g[g.type.isin(["4"] if "水平の線" in r.K23_why else ["2", "3"]) & ((g.line_px.astype(float) - float(m[1])).abs() < 6e-4)]
            assert len(g), (r.id, r.K23_why); many += g.time_utc.nunique() > 1
            T.append(min(g.time_utc))                                   # 同じ値段の線が複数なら一番早い抜け(AI の仮の決め方)
        Z["K23"] = list(A.K23); Z["K23_why"] = list(A.K23_why)
        out.append((name, Z, K, T, many))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "parts"; parts.mkdir(parents=True, exist_ok=True)
    SS = sets()
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; Kd = pickle.loads(p.read_bytes()) if p.exists() else {}
        rows = {name: list(Z.itertuples()) for name, Z, *_ in SS}
        todo = [(name, i) for name, Z, K, *_ in SS for i in range(len(Z)) if K[i] is not None][k::n]
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        by = {name: (K, T) for name, _Z, K, T, _m in SS}
        for name, i in todo:
            if (name, i) in Kd: continue
            if time.time() - start > budget: break
            r = rows[name][i]; K, T = by[name]
            Kd[(name, i)] = row(d, r, K[i], None if T[i] is None else np.datetime64(T[i], "ns"), 1 if r.side == "買い" else -1)
        p.write_bytes(pickle.dumps(Kd)); print("part", k, sum(t in Kd for t in todo), "/", len(todo), flush=True)
    else:
        Kd = {}
        for p in parts.glob("p*.pkl"): Kd.update(pickle.loads(p.read_bytes()))
        cnt = []
        for name, Z, K, _T, many in SS:
            R = Z.copy()
            for col in NEW: R[col] = [Kd[(name, i)][col] if K[i] is not None else "" for i in range(len(Z))]
            head = ("# この131行は「直す前のプログラムが見つけた時刻」。K23 の線は一番近い山谷(場面の線ではない)。\n" if name == "131" else "") + HEAD
            text = head + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_aa_131.csv").write_text(text)
            else: (HERE / f"tables/step_aa_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            q = R[R.k23_tf != ""]
            print(f"== {name} 全{len(R)}行 K23対象{len(q)}行 足{q.k23_tf.value_counts().to_dict()} 同じ値段の線が複数の時刻{many}行 抜け見つからず{int((q.k23_break_found.astype(int) == 0).sum())} 止め無し{int((q.k23_since_from == '窓の頭').sum())}")
            for col in ("k23_n_ok_now", "k23_n_ok_v3"):
                v = q[col].astype(int).value_counts().to_dict(); cnt.append(dict(source=name, col=col, **{str(k): v.get(k, 0) for k in range(5)}, rows=len(q)))
            for col in ("k23_stops_now", "k23_stops_c24", "k23_stops_c96", "k23_breaks_now", "k23_breaks_since", "k23_breaks_since_c24"):
                v = q[col].astype(int); cnt.append(dict(source=name, col=col, median=float(v.median()), rows=len(q)))
            print("  条件2 ○ now/c24/c96", [int((q[c] == "○").sum()) for c in ("k23_c2_now", "k23_c2_c24", "k23_c2_c96")], " 条件4 ○ now/since/since_c24", [int((q[c] == "○").sum()) for c in ("k23_c4_now", "k23_c4_since", "k23_c4_since_c24")])
        C = pd.DataFrame(cnt); C.to_csv(HERE / "tables/step_aa_counts.csv", index=False); print(C.to_string(index=False))
