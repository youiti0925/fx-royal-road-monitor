"""実験。観測専用 / READY通知不可 / 売買未使用。手順AC(D51): K23 の数え方の案 v5・v5b の列を足す。K23 の答えの列は変えない。止める条件は足さない。勝ち負けは計算しない。
python -B step_ac_table.py DIR 何本目 本数 秒 / python -B step_ac_table.py DIR join"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AT = _load("v7stepacat", HERE / "code/step_aa_table.py")
S, read, np, pd, END, CACHE = AT.S, AT.read, AT.np, AT.pd, AT.END, AT.CACHE
W6 = {"M15": 24, "H1": 6, "H4": 2}                                         # 6時間ぶんの本数(AI の仮の決め方)
NEW = ["k23_line_t", "k23_stops_v5", "k23_breaks_v5", "k23_c2_v5", "k23_c4_v5", "k23_n_ok_v5", "k23_stops_v5b", "k23_breaks_v5b", "k23_n_ok_v5b"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AC(D51)の列(記録だけ。K23 の答えの列は変えていない。止める条件は足していない。勝ち負けは計算していない)。数え方は全部 AI の仮の決め方。\n"
        "# まとめる幅=6時間ぶんの足(M15 24本・H1 6本・H4 2本)。固まりは最初の1件から幅以内だけ(鎖にしない)。\n"
        "# stops_v5=今の抜けの前の触れのうち、触れた足から6時間以内(今の抜けの前まで)の帯の外の最後の終値が、来た側にある物。stops_v5b=この通り抜けの決まりを入れない物。\n"
        "# breaks_v5(_v5b)=その形の最初の止めから今の抜けの前までの抜けの固まりの数(止めが無ければ数える範囲の頭から)。\n"
        "# n_ok_v5(_v5b)=c1・止め3回以上・c3・抜け3回未満の○の数(c1 と c3 は今のまま)。\n")


def clus(idx, w):
    out, start, n = [], None, 0
    for i in idx:
        if start is None or i - start > w: n += 1; start = i
        out.append(n)
    return out


def v5(d, T, tf, px, sg, line_t):
    C = AT.count(d, T, tf, px, sg, line_t); cl = d.arr[tf][3]; w = W6[tf]; to = C["to"]
    before = [(i, s) for i, s in C["touches"] if i < to]

    def came_back(i, s):
        x = cl[i:min(i + w + 1, to)] - px; x = x[np.abs(x) > read.Z]
        return bool(len(x)) and np.sign(x[-1]) == s
    out = dict(C=C, w=w)
    for key, st in (("v5", [(i, s) for i, s in before if came_back(i, s)]), ("v5b", before)):
        frm = st[0][0] - 1 if st else C["a"]
        x = cl[frm:to] if to > frm else cl[0:0]; side = np.where(x > px + read.Z, 1, np.where(x < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
        fl = [frm + int(at[k]) for k in range(1, len(s)) if s[k] != s[k - 1]]
        out[key] = dict(stops=[i for i, _ in st], sn=clus([i for i, _ in st], w), flips=fl, bn=clus(fl, w), frm=frm)
    return out


def row(d, tf, px, T, sg, line_t, c1, c3):
    x = v5(d, T, tf, px, sg, line_t)
    o = dict(k23_line_t="" if line_t is None else str(line_t)[:16])
    for key in ("v5", "v5b"):
        s = (x[key]["sn"] or [0])[-1]; b = (x[key]["bn"] or [0])[-1]
        o[f"k23_stops_{key}"] = s; o[f"k23_breaks_{key}"] = b; o[f"k23_n_ok_{key}"] = sum([c1 == "○", s >= 3, c3 == "○", b < 3])
        if key == "v5": o.update(k23_c2_v5=AT.yn(s >= 3), k23_c4_v5=AT.yn(b < 3))
    return o


def sets():
    out = []
    for name, Z, K, T, _m in AT.sets():
        p = HERE / f"tables/step_ab_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        R = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(R.id) == list(Z.id); out.append((name, R, T))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "parts"; parts.mkdir(parents=True, exist_ok=True)
    SS = sets()
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; Kd = pickle.loads(p.read_bytes()) if p.exists() else {}
        rows = {name: list(R.itertuples()) for name, R, _T in SS}; lt = {name: T for name, _R, T in SS}
        todo = [(name, i) for name, R, _T in SS for i, tf in enumerate(R.k23_tf) if tf != ""][k::n]
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in Kd: continue
            if time.time() - start > budget: break
            r = rows[name][i]; t = lt[name][i]
            Kd[(name, i)] = row(d, r.k23_tf, float(r.k23_px), np.datetime64(r.time_utc, "ns"), 1 if r.side == "買い" else -1, None if t is None else np.datetime64(t, "ns"), r.k23_c1, r.k23_c3)
        p.write_bytes(pickle.dumps(Kd)); print("part", k, sum(t in Kd for t in todo), "/", len(todo), flush=True)
    else:
        Kd = {}
        for p in parts.glob("p*.pkl"): Kd.update(pickle.loads(p.read_bytes()))
        counts = []
        for name, R, _T in SS:
            for col in NEW: R[col] = [Kd[(name, i)][col] if tf != "" else "" for i, tf in enumerate(R.k23_tf)]
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。K23 の線は一番近い山谷(場面の線ではない)。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_ac_131.csv").write_text(text)
            else: (HERE / f"tables/step_ac_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            q = R[R.k23_tf != ""]
            for col, label in (("k23_n_ok_now", "今"), ("k23_n_ok_v3", "v3"), ("k23_n_ok_v4", "v4"), ("k23_n_ok_v5", "v5"), ("k23_n_ok_v5b", "v5b")):
                v = q[col].astype(int).value_counts().to_dict(); counts.append(dict(source=name, col=label, **{str(k): v.get(k, 0) for k in range(5)}, rows=len(q)))
            i = lambda c: q[c].astype(int)
            print(name, "止め中央値 v4(c24)/v5b/v5", i("k23_stops_c24").median(), i("k23_stops_v5b").median(), i("k23_stops_v5").median(), "抜け中央値 v4/v5", i("k23_breaks_since").median(), i("k23_breaks_v5").median())
            print("  足ごと 行/条件2○ v4(c24)/v5b/v5", {t: (len(g), int((g.k23_c2_c24 == "○").sum()), int((g.k23_stops_v5b.astype(int) >= 3).sum()), int((g.k23_c2_v5 == "○").sum())) for t, g in q.groupby("k23_tf")},
                  "v5で止め0の行", int((i("k23_stops_v5") == 0).sum()), "条件4○で止め1以下", int(((q.k23_c4_v5 == "○") & (i("k23_stops_v5") <= 1)).sum()), "条件4○", int((q.k23_c4_v5 == "○").sum()))
        C = pd.DataFrame(counts); C.to_csv(HERE / "tables/step_ac_counts.csv", index=False); print(C.to_string(index=False))
