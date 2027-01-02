"""実験。観測専用 / READY通知不可 / 売買未使用。手順Z: K36 の名前の列を直す(記録だけ。手順Y までの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_z_table.py DIR 何本目 本数 秒 / python -B step_z_table.py DIR join"""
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


YT = _load("v7stepzyt", HERE / "code/step_y_table.py")
S, read, np, pd, END, CACHE, WILD = YT.S, YT.read, YT.np, YT.pd, YT.END, YT.CACHE, YT.WILD
SHALLOW_ATR = 2.0      # AI の仮の決め方(手順Z で新しく置いた。Y15=1.69・Y24=1.77 を見た後に置いた)
BEYOND, DIP = 32, 4    # コードにある数字(pre_side_run_bars の 32、大きい足の「4 本以内」)
PUSH = "抜けた後の押し"
NEW = ["shallow_z", "beyond_run_bars", "dip_bars", "push_z", "cross_n_z", "cross_depth_med_pips", "cross_depth_med_atr", "range24_net_ratio", "wild_day_z",
       "big_but_held_counted", "big_but_held_all", "k36_z", "k36_z_counted"]
KINDS = YT.KINDS[:YT.KINDS.index("もみ合い") + 1] + [PUSH] + YT.KINDS[YT.KINDS.index("もみ合い") + 1:]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順Z の列(記録だけ。手順Y までの列は変えない。×にする列は足していない。勝ち負けは計算していない)。数字と決め方は全部 AI の仮の決め方。本数は線の足。\n"
        "# shallow_z=run_after_break_atr<2.0(新しく置いた数字)。○・抜け直し後○ の行で1なら k36_z は「まだ(浅い)」。\n"
        "# またぎ=終値が帯の外で反対側へ移ること。beyond_run_bars=抜けの前の最後の戻りより前に、抜けた側に居た本数。dip_bars=その戻りから抜けの足までの本数(戻りが無ければ両方空)。\n"
        "# push_z=beyond_run_bars≥32 かつ dip_bars≤4(32 と 4 は今のコードにある数字)。k36_y が「もみ合い」で1なら「抜けた後の押し」。\n"
        "# cross_n_z=抜けの足の24時間ぶん前から場面の足までのまたぎの数(抜けも入る)。cross_depth_med_*=またぐたびに、次にまたぐ(か場面)まで線から一番離れた幅(ひげの先)の中央値。pips と 場面の足ATR の倍。\n"
        "# range24_net_ratio=抜けの前24時間の |終わりの終値−始めの始値|÷値幅。wild_day_z=wild_day=1 かつ 0.5未満。k36_z の(荒い日)は wild_day_z。\n"
        "# big_but_held_counted=big_x=1 かつ holds_after24_counted≥2。big_but_held_all=手順Y の big_but_held(数えなかった守りも入れる)。k36_z は all、k36_z_counted は counted を使う。\n")


def add(d, c, r, p, yr):
    """r=45項目の行、p=手順P、yr=手順Y の行。"""
    o = {k: "" for k in NEW}; o["k36_z"] = o["k36_z_counted"] = yr.k36_y
    if p.p_line_src == "none": return o
    y = YT.measure(d, c, r, p); tf, m, px, pre = y["tf"], y["m"], y["px"], y["pre"]; bk, n = m["bk"], m["n"]
    op, h, l, cl = d.arr[tf]; sg = 1 if r.side == "買い" else -1; side = sg * (cl - px); Z = read.Z
    cr, prev, first = [], 0, None
    for j in range(m["a"], n):
        s = 1 if side[j] > Z else -1 if side[j] < -Z else 0
        if s and first is None: first = (j, s)
        if s and prev and s != prev: cr.append((j, s))
        prev = s or prev
    before = [x for x in cr if x[0] < bk]
    beyond = dip = ""
    if before and before[-1][1] == -1:
        j = before[-1][0]; k = before[-2][0] if len(before) > 1 else first[0]
        beyond, dip = j - k, bk - j
    push = int(beyond != "" and beyond >= BEYOND and dip <= DIP)
    start = bk - YT.P.DAY[tf]; win = [x for x in cr if x[0] >= start]
    T = np.datetime64(r.time_utc, "ns"); atrS = float(d.X["atr"][r.tf][d.n_at(r.tf, T) - 1 - d.off.get(r.tf, 0)])
    depth = []
    for i, (j, s) in enumerate(win):
        e = win[i + 1][0] if i + 1 < len(win) else n
        brk = s * sg                                                       # s は抜けた向きが+。価格の上側が+になる向き
        depth.append(max(0.0, float(h[j:e].max()) - px if brk > 0 else px - float(l[j:e].min())) * 100)
    med = float(np.median(depth)) if depth else None
    rg = float(h[pre].max() - l[pre].min()); net = abs(float(cl[pre][-1] - op[pre][0])) / rg
    wild = int(yr.wild_day == "1" and net < .5)
    sh = int(y["atr_ratio"] < SHALLOW_ATR)
    held_all = int(yr.big_but_held == "1"); held_c = int(yr.big_x == "1" and y["after_c"] >= 2)
    base = yr.k36_y.replace(WILD, "")

    def name(counted):
        v = base
        if counted and v in ("○", "抜け直し後 ○") and yr.big_x == "1" and not held_c: v = "大きい足"
        if v == "もみ合い" and push: v = PUSH
        if v in ("○", "抜け直し後 ○") and sh: v = "まだ(浅い)"
        return v + (WILD if wild else "")
    o.update(shallow_z=sh, beyond_run_bars=beyond, dip_bars=dip, push_z=push, cross_n_z=len(win),
             cross_depth_med_pips="" if med is None else round(med, 1), cross_depth_med_atr="" if med is None else round(med / 100 / atrS, 2),
             range24_net_ratio=round(net, 2), wild_day_z=wild, big_but_held_counted=held_c, big_but_held_all=held_all, k36_z=name(False), k36_z_counted=name(True))
    return o


def sets():
    out = []
    for name, A, Pp, _X in YT.sets():
        p = HERE / f"tables/step_y_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        Y = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(Y.id) == list(A.id); out.append((name, A, Pp, Y))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "parts"; parts.mkdir(parents=True, exist_ok=True)
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        S_ = {name: [list(x.itertuples()) for x in v] for name, *v in sets()}
        todo = [(name, i) for name, v in S_.items() for i in range(len(v[0]))][k::n]
        if all(t in K for t in todo): print("part", k, "終わり済み"); raise SystemExit
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in K: continue
            if time.time() - start > budget: break
            K[(name, i)] = add(d, c, *[v[i] for v in S_[name]])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        counts = {k: {"名前": k} for k in KINDS}; changed = []
        strip = lambda s: s.str.replace(WILD, "", regex=False)
        for name, A, _Pp, Y in sets():
            R = Y.copy()
            for c in NEW: R[c] = [K[(name, i)][c] for i in range(len(A))]
            head = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD
            text = head + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_z_131.csv").write_text(text)
            else: (HERE / f"tables/step_z_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            for col, label in (("k36_y", "Y"), ("k36_z", "Z"), ("k36_z_counted", "Zc")):
                v = strip(R[col]).value_counts().to_dict(); assert set(v) <= set(KINDS), v
                for k in KINDS: counts[k][f"{name}_{label}"] = v.get(k, 0)
            ch = R[(R.k36_y != R.k36_z) | (R.k36_y != R.k36_z_counted)]
            for x in ch.itertuples():
                what = "名前" if x.k36_y.replace(WILD, "") != x.k36_z.replace(WILD, "") else "荒い日の印だけ" if x.k36_y != x.k36_z else "数えた守りの列だけ"
                changed.append(dict(source=name, id=x.id, time_utc=x.time_utc, side=x.side, k36_y=x.k36_y, k36_z=x.k36_z, k36_z_counted=x.k36_z_counted, what=what))
            print(f"== {name} 行 {len(R)}  荒い日 Y {int(R.k36_y.str.endswith(WILD).sum())} → Z {int(R.k36_z.str.endswith(WILD).sum())}")
            for col in ("k36_z", "k36_z_counted"):
                a, b = strip(R.k36_y), strip(R[col]); q = a != b; print("  ", col, "名前が変わった", int(q.sum()), (a[q] + " → " + b[q]).value_counts().to_dict())
            o = strip(R.k36_z).isin(["○", "抜け直し後 ○"]); print("   ○のうち push_z=1", int((o & (R.push_z.astype(str) == "1")).sum()))
        C = pd.DataFrame(list(counts.values())); C.to_csv(HERE / "tables/step_z_counts.csv", index=False)
        pd.DataFrame(changed).to_csv(HERE / "tables/step_z_changed.csv", index=False)
        print(C[C.drop(columns="名前").sum(axis=1) > 0].to_string(index=False))
