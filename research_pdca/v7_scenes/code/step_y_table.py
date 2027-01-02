"""実験。観測専用 / READY通知不可 / 売買未使用。手順Y: 元から壁・浅い・古い抜け(線の足)・荒い日・大きい足でも守った・最後に居た本数の列と k36_y を足す(記録だけ。手順X までの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_y_table.py DIR 何本目 本数 秒 / python -B step_y_table.py DIR join"""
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


XT = _load("v7stepyxt", HERE / "code/step_x_table.py")
WT, VT, P, S, read, np, pd, I, END, CACHE, ONCE = XT.WT, XT.VT, XT.P, XT.S, XT.read, XT.np, XT.pd, XT.I, XT.END, XT.CACHE, XT.ONCE
NEW = ["pre_side_share", "other_side_x", "holds_after24", "holds_after24_counted", "big_but_held", "bars_break_to_now_linetf", "old_break_y",
       "range24_datr", "wild_day", "run_after_break_pips", "run_after_break_atr", "shallow", "pre_side_run_bars", "chop_y", "k36_y"]
WILD = "(荒い日)"
KINDS = ["○", "抜け直し後 ○", "戻された", "早い", "元から壁", "まだ(浅い)", "古い抜け(○)", "古い抜け(抜け直し後 ○)", "もみ合い", "大きい足", "遠い", "まだ", ONCE, "まだ(遠い)", "×"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順Y の列(記録だけ。手順X までの列は変えない。×にする列は足していない。勝ち負けは計算していない)。数字と決め方は全部 AI の仮の決め方。本数は線の足。\n"
        "# pre_side_share=抜けの足より前の24時間ぶんの終値のうち、抜ける前の側(売りは線の上、買いは線の下)の割合。other_side_x=0.5以上なら1。0なら「元から壁」。\n"
        "# holds_after24=抜けの足から24本より後にある「戻って守った」足の数(retest_held_t で数えなかった守りも入れる)。holds_after24_counted=数えた守りだけ。big_but_held=big_x=1 かつ holds_after24≥2。\n"
        "# bars_break_to_now_linetf=抜けの足が閉じた後、場面の時刻までに閉じた線の足の本数。old_break_y=96より多ければ1(old_break の代わり)。\n"
        "# range24_datr=抜けの足より前の24時間ぶんの(高値の最大−安値の最小)÷日足ATR14(抜けの足が閉じた時までに閉じた日足)。wild_day=2以上なら1。k36_y の後ろに(荒い日)を付ける。\n"
        "# run_after_break_pips=抜けの足から場面までで、抜けた向きに線から一番離れた幅(ひげの先まで)。run_after_break_atr=それ÷場面の足のATR。shallow=0.5未満なら1。\n"
        "# pre_side_run_bars=抜けの足の直前から、終値が抜ける前の側に続けて居た本数(24時間より前も数える)。chop_y=chop_x と同じ。ただし cross_before24=2 で pre_side_run_bars≥32 なら0。\n"
        "# k36_y: 遠い・×は前のまま。抜け直し後○でない○の行は 戻された→早い。守り0回(抜け直し後○は数え直した守り)は まだ系。k36_t12 が まだ/まだ(遠い) の行は まだ系のまま。\n"
        "#   残りの ○・抜け直し後○ の行: 元から壁 → まだ(浅い) → 古い抜け(元の答え) → もみ合い → 大きい足(big_but_held なら次へ) → 抜け直し後○ → ○。\n")


def measure(d, c, r, p):
    x = VT.detail(d, r, p, None); tf, m, px, pre = x["tf"], x["m"], x["px"], x["pre"]; bk, n = m["bk"], m["n"]
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1
    _o, h, l, cl = d.arr[tf]; side = sg * (cl - px)
    k = int((np.asarray(c.ends["D"], "datetime64[ns]") <= d.end[tf][min(bk, n - 1)]).sum()); datr = float(c.X["atr"]["D"][k - 1])
    ext = [sg * (float(h[j] if sg > 0 else l[j]) - px) for j in range(bk, n)]
    atrS = float(d.X["atr"][r.tf][d.n_at(r.tf, T) - 1 - d.off.get(r.tf, 0)])
    run = 0
    for j in range(bk - 1, m["a"] - 1, -1):
        if side[j] >= 0: break
        run += 1
    pips = max(ext, default=0.0) * 100
    return dict(tf=tf, m=m, px=px, pre=pre, x=x,
                pre_side=float((side[pre] < 0).mean()),
                after=sum(j > bk + 24 for j in m["held"]), after_c=sum(j > bk + 24 for j in x["hold_bars"]),
                now=int(((d.end[tf] > d.end[tf][bk]) & (d.end[tf] <= T)).sum()) if bk < n else 0,
                datr=float(h[pre].max() - l[pre].min()) / datr, pips=pips, atr_ratio=pips / 100 / atrS, run=run)


def add(d, c, r, p, w):
    """r=45項目の行、p=手順P、w=手順X の行。"""
    o = {k: "" for k in NEW}; o["k36_y"] = w.k36_x
    if p.p_line_src == "none": return o
    y = measure(d, c, r, p)
    other = int(y["pre_side"] >= .5); held = int(w.big_x == "1" and y["after"] >= 2); old = int(y["now"] > 96); wild = int(y["datr"] >= 2)
    shallow = int(y["atr_ratio"] < .5); chop = 0 if int(w.cross_before24) == 2 and y["run"] >= 32 else int(w.chop_x)
    o.update(pre_side_share=round(y["pre_side"], 2), other_side_x=other, holds_after24=y["after"], holds_after24_counted=y["after_c"], big_but_held=held,
             bars_break_to_now_linetf=y["now"], old_break_y=old, range24_datr=round(y["datr"], 2), wild_day=wild,
             run_after_break_pips=round(y["pips"], 1), run_after_break_atr=round(y["atr_ratio"], 2), shallow=shallow, pre_side_run_bars=y["run"], chop_y=chop)
    rebreak = w.k36_v == "抜け直し後 ○"
    t = w.k36_t12
    v = "抜け直し後 ○" if rebreak else t
    holds = int(w.rebreak_holds) if rebreak else int(w.holds_n)
    once = ONCE if int(w.cross_after) >= 1 and int(w.holds_n) == 0 and w.rebreak_holds in ("", "0") else "まだ"
    if v == "○" and int(w.cross_after) >= 1: v = "戻された"
    elif v == "○" and int(w.bars_break_to_hold_last or 99) < 3 and holds == 1: v = "早い"
    elif v in ("○", "抜け直し後 ○") and holds == 0: v = once
    elif v == "まだ": v = once
    elif v in ("○", "抜け直し後 ○"):
        if not other: v = "元から壁"
        elif shallow: v = "まだ(浅い)"
        elif old: v = f"古い抜け({v})"
        elif chop: v = "もみ合い"
        elif w.big_x == "1" and not held: v = "大きい足"
    o["k36_y"] = v + (WILD if wild else "")
    return o


def sets():
    out = []
    for name, A, Pp, _W in XT.sets():
        p = HERE / f"tables/step_x_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        X = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(X.id) == list(A.id); out.append((name, A, Pp, X))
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
        for name, A, _Pp, X in sets():
            R = X.copy()
            for c in NEW: R[c] = [K[(name, i)][c] for i in range(len(A))]
            head = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD
            text = head + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_y_131.csv").write_text(text)
            else: (HERE / f"tables/step_y_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            base = R.k36_y.str.replace(WILD, "", regex=False); wild = R.k36_y.str.endswith(WILD)
            n = base.value_counts().to_dict(); w = base[wild].value_counts().to_dict(); assert set(n) <= set(KINDS), n
            print(f"== {name} 行 {len(R)}  荒い日 {int(wild.sum())}")
            print("  ", {k: (n.get(k, 0), w.get(k, 0)) for k in KINDS})
            ch = base != R.k36_x
            print("  変わった", int(ch.sum()), (R.k36_x[ch] + " → " + base[ch]).value_counts().to_dict())
            f = lambda col: R[col].astype(str) == "1"
            o = base.isin(["○", "抜け直し後 ○"])
            print("  big_but_held", int(f("big_but_held").sum()), " big_x=1 で数えた守りだけなら", int(((R.big_x == "1") & (pd.to_numeric(R.holds_after24_counted, errors="coerce") >= 2)).sum()), " shallow", int(f("shallow").sum()))
