"""実験。観測専用 / READY通知不可 / 売買未使用。手順AF(D51): 項目の表の新しい版。K23 の答えを v6(AI の仮の決め方)にする。前の答えは K23_old に残す。
ほかの44項目は変えない。止める条件は足さない。勝ち負けは計算しない。元のプログラム(items45.py など)と前の表は書き換えない。
python -B step_af_table.py DIR conv 何本目 本数 秒   前の表の行の K23 を v6 で付け直す
python -B step_af_table.py DIR join                    step_af_*.csv(.gz) と step_af_counts.csv を書く
python -B step_af_table.py DIR check 何本目 本数 秒    見本の行を、items45.one() + v6 で最初から作り直す
python -B step_af_table.py DIR verify                  作り直した見本と step_af の表を全部の列で比べる
時刻から作り直す時は one(d, t, side, g) を使う(items45.one の K23 だけ v6 にした物)。"""
import gzip
import importlib.util
import io
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


M = _load("v7stepafm", HERE / "code/items45.py")
AT = _load("v7stepafat", HERE / "code/step_aa_table.py")
S, read, np, pd, I, END, CACHE = M.S, M.read, M.np, M.pd, AT.I, AT.END, AT.CACHE
PERH = {"M15": 4, "H1": 1, "H4": .25}
W6 = {"M15": 24, "H1": 6, "H4": 2}
ADD = ["K23_old", "K23_why_old", "k23_tf", "k23_px", "k23_line_t", "k23_c1", "k23_c2", "k23_c3", "k23_c4", "k23_stops", "k23_breaks", "k23_n_ok", "k23_hours"]
NAMES = ("halfyear", "2y_extra", "131")
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AF(D51): K23 と K23_why を v6 に替えた版(AI の仮の決め方)。前の答えは K23_old・K23_why_old。ほかの項目は前の表のまま。勝ち負けは計算していない。\n"
        "# v6: 止め=短い通り抜け(触れた足から1時間の中に帯の反対側の終値)を外し、今の抜けの前の物を6時間で1つ。抜け=最初の止めから今の抜けの前まで2時間で1つ(止めが無ければ数える範囲の頭から)。\n"
        "# k23_c1〜c4=4条件(上の足で引ける/止め3回以上/キリ番20pips以内/抜け3回未満)。\n"
        "# k23_hours=最初の止めの足が閉じた時刻から今の抜けまでの時間(時計の時間。週末も入る)。止めが無い行は空。記録だけで、止める条件ではない。\n")
HEAD131 = "# この131行は「直す前のプログラムが見つけた時刻」。K23 の線は一番近い山谷(場面の線ではない)。今の抜け=時刻までで最後に入る向きへまたいだ足。\n"


def clus(idx, w):
    start, n = None, 0
    for i in idx:
        if start is None or i - start > w: n += 1; start = i
    return n


def v6(d, T, tf, px, sg, line_t):
    """-> dict(k23_c1..k23_hours, ans, why)。line_t=場面の行の抜けの時刻(131 は None)。"""
    C = AT.count(d, T, tf, px, sg, line_t); cl = d.arr[tf][3]; to = C["to"]; per = PERH[tf]

    def keep(i, s):
        x = cl[i:min(i + max(int(per), 1), to)] - px; return not bool((s * x < -read.Z).any())
    st = [i for i, s in C["touches"] if i < to and keep(i, s)]
    frm = st[0] - 1 if st else C["a"]
    x = cl[frm:to] if to > frm else cl[0:0]; side = np.where(x > px + read.Z, 1, np.where(x < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
    fl = [frm + int(at[k]) for k in range(1, len(s)) if s[k] != s[k - 1]]
    stops, breaks = clus(st, W6[tf]), clus(fl, int(2 * per))
    q = I.score4(d, T, tf, px); f = (q["f"][0], stops >= 3, q["f"][2], breaks < 3)
    end = line_t if line_t is not None else d.end[tf][min(to, len(d.end[tf]) - 1)]
    hours = "" if not st else round(float((end - d.end[tf][st[0]]) / np.timedelta64(1, "h")), 2)
    out = {f"k23_c{n}": AT.yn(v) for n, v in enumerate(f, 1)}
    out.update(k23_tf=tf, k23_px=px, k23_line_t="" if line_t is None else str(line_t)[:16], k23_stops=stops, k23_breaks=breaks, k23_n_ok=sum(f), k23_hours=hours)
    return out, AT.yn(all(f)), I.text4(px, f, stops, breaks)


def why6(old_why, tf, px, text):
    word = "場面の水平の線" if "水平の線" in old_why else "場面の首の線" if "首の線" in old_why else "一番近い山谷"
    return f"{px:.3f}({word}。{I.TFJ[tf]}足で数える。v6) {text}"


def keep_old(data):
    """items45 が使う外の表から、2024-02-01 以後の行を落とす。"""
    lim = pd.Timestamp(END)
    old = lambda s: pd.to_datetime(s, utc=True).dt.tz_localize(None) < lim
    D = data["daily"]
    for k in ("us10", "jp10", "spx"): D[k] = D[k][D[k].index < lim]
    for k in ("fed", "boj"): D[k] = D[k][old(D[k].datetime_utc)]
    D["cur"] = D["cur"][old(D["cur"].usable_from) & old(D["cur"].date)]
    data["events"] = data["events"][old(data["events"].utc)]
    data["r"] = data["r"][data["r"].date_local.astype(str) < END]; data["w"] = data["w"][data["w"].date_local.astype(str) < END]      # 時刻不明の発言の行は日付で残す
    data["e"] = data["e"][old(data["e"].t)]; data["iv"] = data["iv"][old(data["iv"].date)]


def one(d, t, side, g):
    """items45.one() と同じ。K23 だけ v6。"""
    res = M.one(d, t, side, g); sg = 1 if side == "買い" else -1; T = np.datetime64(t, "ns")
    order = M.ranked(d, T, g, sg, M.RANK)
    flat = [r for r in order if r.type == "4"] or [r for r in order if r.type in "23"]
    old, why = res["A"]["K23"]; res.update({k: "" for k in ADD}, K23_old=old, K23_why_old=why)
    if old not in ("○", "×") or not flat: return res
    tf = flat[0].tf if flat[0].tf in read.LEVEL_LOOK else "M15"; px = float(flat[0].line_px)
    same = g[g.type.isin(["4"] if flat[0].type == "4" else ["2", "3"]) & ((g.line_px.astype(float) - px).abs() < 6e-4)]
    cols, ans, text = v6(d, T, tf, px, sg, np.datetime64(min(same.time_utc.astype(str)), "ns"))
    res.update(cols); res["A"]["K23"] = (ans, why6(why, tf, px, text))
    return res


def read_tab(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


def old_table(name):
    """-> (前の項目の表, K23 の線の表 step_ac)"""
    if name == "131":
        A, R = read_tab(HERE.parent / "v7_items/tables/items_131.csv"), read_tab(TAB / "step_ac_131.csv")
        A = A.set_index("id").loc[list(R.id)].reset_index()
    else:
        A, R = read_tab(TAB / f"items45_{name}.csv.gz"), read_tab(TAB / f"step_ac_{name}.csv.gz")
        A = A[A.time_utc < END].reset_index(drop=True)
    assert list(A.id) == list(R.id) and list(A.K23) == list(R.K23) and A.time_utc.max() < END
    return A, R


def out_path(name):
    return TAB / ("step_af_131.csv" if name == "131" else f"step_af_{name}.csv.gz")


def sample():
    """見本: 半年分と追加2年分を交互に、等間隔の順(始めの方だけで終わっても全期間に散る)。"""
    out = []
    Q = {n: M.targets(n) for n in ("halfyear", "2y_extra")}
    for j in range(400):
        for n, q in Q.items():
            i = int(((j * 0.6180339887) % 1) * len(q)); out.append((n, i))
    return list(dict.fromkeys(out))


if __name__ == "__main__":
    folder = Path(sys.argv[1]); cmd = sys.argv[2]; folder.mkdir(parents=True, exist_ok=True)
    if cmd in ("conv", "check"):
        k, n, budget = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); start = time.time()
        p = folder / f"{cmd}{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        if cmd == "conv":
            tabs = {x: old_table(x) for x in NAMES}; rows = {x: list(tabs[x][1].itertuples()) for x in NAMES}
            todo = [(x, i) for x in NAMES for i, tf in enumerate(tabs[x][1].k23_tf) if tf != ""][k::n]
            for x, i in todo:
                if (x, i) in K: continue
                if time.time() - start > budget: break
                r = rows[x][i]
                K[(x, i)] = v6(d, np.datetime64(r.time_utc, "ns"), r.k23_tf, float(r.k23_px), 1 if r.side == "買い" else -1, None if x == "131" else np.datetime64(r.k23_line_t, "ns"))
        else:
            keep_old(M.data()); Q = {x: M.targets(x) for x in ("halfyear", "2y_extra")}; todo = sample()[k::n]
            for x, i in todo:
                if (x, i) in K: continue
                if time.time() - start > budget: break
                K[(x, i)] = one(d, *Q[x][i])
        p.write_bytes(pickle.dumps(K)); print(cmd, k, sum(t in K for t in todo), "/", len(todo), flush=True)
    elif cmd == "join":
        K = {}
        for p in folder.glob("conv*.pkl"): K.update(pickle.loads(p.read_bytes()))
        counts = []
        for name in NAMES:
            A, R = old_table(name); B = A.copy(); B["K23_old"] = A.K23; B["K23_why_old"] = A.K23_why
            for col in ADD[2:]: B[col] = ""
            has = list(R.k23_tf != "")
            for i, on in enumerate(has):
                if not on: continue
                cols, ans, text = K[(name, i)]
                for col, v in cols.items(): B.at[i, col] = str(v)
                B.at[i, "K23"] = ans; B.at[i, "K23_why"] = why6(A.at[i, "K23_why"], cols["k23_tf"], cols["k23_px"], text)
            text = (HEAD131 if name == "131" else "") + HEAD + B.to_csv(index=False)
            if name == "131": out_path(name).write_text(text)
            else: out_path(name).write_bytes(gzip.compress(text.encode(), mtime=0))
            N = read_tab(out_path(name))
            diff = {c: int((A[c] != N[c]).sum()) for c in A.columns if (A[c] != N[c]).any()}
            print(name, "前の列", len(A.columns), "行", len(N), "前の表と違う列と行数", diff)
            q, r = N[R.k23_tf != ""], R[R.k23_tf != ""]
            assert (q.k23_c1 == r.k23_c1).all() and (q.k23_c3 == r.k23_c3).all()
            D = read_tab(TAB / ("step_ad_131.csv" if name == "131" else f"step_ad_{name}.csv.gz")); D = D.set_index("id").loc[list(q.id)]
            bad = {c: int((D[f"k23_ad_w2h_fs_pshort_dkeep_{c[4:].replace('n_ok', 'nok')}"].values != q[c].values).sum()) for c in ("k23_stops", "k23_breaks", "k23_n_ok")}
            print("  手順ADの v6 の列と違う行", bad, "止め無し", int((q.k23_hours == "").sum()))
            row = dict(source=name, rows=len(N), k23_rows=len(q), K23_maru_old=int((N.K23_old == "○").sum()), K23_maru_new=int((N.K23 == "○").sum()),
                       old_maru_to_batsu=int(((N.K23_old == "○") & (N.K23 == "×")).sum()), old_batsu_to_maru=int(((N.K23_old == "×") & (N.K23 == "○")).sum()))
            for n_, o in zip((1, 2, 3, 4), ("k23_c1", "k23_c2_now", "k23_c3", "k23_c4_now")):
                row[f"c{n_}_maru_old"] = int((r[o] == "○").sum()); row[f"c{n_}_maru_new"] = int((q[f"k23_c{n_}"] == "○").sum())
            h = pd.to_numeric(q[q.K23 == "○"].k23_hours, errors="coerce").dropna()
            print("  K23○の行の時間(時間) 最小/真ん中/最大", (h.min(), h.median(), h.max()) if len(h) else "無し")
            counts.append(row)
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_af_counts.csv", index=False); print(C.T.to_string(header=False))
    else:
        keys, rows, n_rows = [], [], {}
        K = {}
        for p in folder.glob("check*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name in ("halfyear", "2y_extra"):
            mine = [(i, v) for (x, i), v in sorted(K.items()) if x == name]
            F = M.flat([v for _, v in mine]); F = read_tab(io.StringIO(F.to_csv(index=False)))
            N = read_tab(out_path(name)).set_index(["time_utc", "side"]).loc[list(zip(F.time_utc, F.side))].reset_index()
            cols = [c for c in N.columns if c in F.columns and c != "id"]
            diff = {c: int((N[c].values != F[c].values).sum()) for c in cols if (N[c].values != F[c].values).any()}
            print(name, "作り直した行", len(F), "比べた列", len(cols), "比べられない列", [c for c in N.columns if c not in F.columns], "違う列と行数", diff)
            print("  その中の K23○", int((F.K23 == "○").sum()), "対象外など", int((~F.K23.isin(["○", "×"])).sum()))
