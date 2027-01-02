"""実験。観測専用 / READY通知不可 / 売買未使用。手順W: もみ合い(割合かまたぎ)・大きい足(ATR と値幅の割合)・直前の大きい足の列と k36_w を足す(記録だけ。手順V までの列は変えない。止める条件ではない。勝ち負けは計算しない)。
python -B step_w_table.py DIR 何本目 本数 秒 / python -B step_w_table.py DIR join"""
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


VT = _load("v7stepwvt", HERE / "code/step_v_table.py")
UT, P, S, read, np, pd, I, END, CACHE = VT.UT, VT.P, VT.S, VT.read, VT.np, VT.pd, VT.I, VT.END, VT.CACHE
NEW = ["chop_share", "chop_cross", "chop_w", "break_bar_share24", "big_break_w", "bb24_bar_atr", "bb24_bar_share", "bb24_utc", "big_bar24", "k36_w"]
ONCE = "まだ(1 回戻された)"
KINDS = ["○", "抜け直し後 ○", "戻された", "早い", "もみ合い", "大きい足", "遠い", "まだ", ONCE, "まだ(遠い)", "×"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順W の列(記録だけ。手順V までの列は変えない。×にする列は足していない。勝ち負けは計算していない)。数字と決め方は全部 AI の仮の決め方。\n"
        "# chop_share=chop24(above_share24 が0.3〜0.7)。chop_cross=cross_before24 が2回以上。chop_w=どちらかで1。\n"
        "# break_bar_share24=抜けの足の(高値−安値)÷抜けの足より前の24時間ぶん(15分足96・1時間足24・4時間足6本。抜けの足は入れない)の(高値の最大−安値の最小)。1 を超えることがある。\n"
        "# big_break_w=break_bar_range_atr≥5 かつ break_bar_share24≥0.5。\n"
        "# big_bar24=同じ24時間の中に、(高値−安値)がその足の1本前のATRの5倍以上 かつ 24時間の値幅の半分以上の足があれば1。bb24_*=条件に合う中で一番大きい足(無ければ24時間で一番大きい足)の、ATR倍・値幅の割合・閉じた時刻。\n"
        "# k36_w: まず rebreak=1 の「抜け直し後 ○」の条件(手順V と同じ)に当たればそれ、当たらなければ k36_t12。抜け直し後○でない○の行は、戻された → 早い の順で先に見る。\n"
        "#   次に k36_t12 が「まだ」で cross_after≥1・守り0(holds_n=0 で抜け直し後の守りも0)は「まだ(1 回戻された)」(もみ合い・大きい足より先)。\n"
        "#   次に ○・まだ・抜け直し後○ の行: chop_w「もみ合い」→ big_break_w か big_bar24「大きい足」→ 元のまま。ほかの値は k36_t12 のまま。\n")


def pre_bars(d, r, p):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    src, tf, i, px = P.pick(d, T, sg, r, near); assert (src, tf, round(px, 3)) == (p.p_line_src, p.p_tf, round(float(p.p_px), 3)), (r.id, src, tf, px)
    _u, z = P.latest(d, T, tf, i, px); m = P.measure(d, T, sg, tf, px, z)
    _o, h, l, _c = d.arr[tf]; bk, n = m["bk"], m["n"]; a = max(m["a"], bk - P.DAY[tf])
    atr = d.X["atr"][tf]; off = d.off.get(tf, 0)
    rng = float(h[a:bk].max() - l[a:bk].min())
    bars = [(float(h[j] - l[j]) / float(atr[j - 1 - off]), float(h[j] - l[j]) / rng, j) for j in range(a, bk)]
    hit = [x for x in bars if x[0] >= 5 and x[1] >= .5]
    best = max(hit or bars)
    return dict(tf=tf, m=m, rng=rng, brk=float(h[bk] - l[bk]) / rng if bk < n else None, best=best, hit=bool(hit))


def add(d, r, p, v):
    """r=45項目の行、p=手順P、v=手順V の行。"""
    o = {k: "" for k in NEW}; o["k36_w"] = v.k36_v
    if p.p_line_src == "none": return o
    x = pre_bars(d, r, p); at, sh, j = x["best"]
    share = x["brk"]; big = "" if share is None else int(float(v.break_bar_range_atr) >= 5 and share >= .5)
    cs, cc = int(v.chop24), int(int(v.cross_before24) >= 2); chop = cs | cc; bb = int(x["hit"])
    o.update(chop_share=cs, chop_cross=cc, chop_w=chop, break_bar_share24="" if share is None else round(share, 2), big_break_w=big,
             bb24_bar_atr=round(at, 2), bb24_bar_share=round(sh, 2), bb24_utc=str(d.end[x["tf"]][j])[:19], big_bar24=bb)
    rebreak = v.k36_v == "抜け直し後 ○"
    w = "抜け直し後 ○" if rebreak else v.k36_t12
    if w == "○" and int(v.cross_after) >= 1: w = "戻された"
    elif w == "○" and int(v.bars_break_to_hold_last) < 3 and int(v.holds_n) == 1: w = "早い"
    elif w == "まだ" and int(v.cross_after) >= 1 and int(v.holds_n) == 0 and v.rebreak_holds in ("", "0"): w = ONCE
    elif w in ("○", "まだ", "抜け直し後 ○"):
        if chop: w = "もみ合い"
        elif big == 1 or bb: w = "大きい足"
    o["k36_w"] = w
    return o


def sets():
    out = []
    for name, A, Pp, _U in VT.sets():
        p = HERE / f"tables/step_v_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
        V = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert list(V.id) == list(A.id); out.append((name, A, Pp, V))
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
            K[(name, i)] = add(d, *[v[i] for v in S_[name]])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        for name, A, _Pp, V in sets():
            R = V.copy()
            for c in NEW: R[c] = [K[(name, i)][c] for i in range(len(A))]
            head = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD
            text = head + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_w_131.csv").write_text(text)
            else: (HERE / f"tables/step_w_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            n = R.k36_w.value_counts().to_dict(); print(f"== {name} 行 {len(R)}", {k: n.get(k, 0) for k in KINDS})
            f = lambda c: R[c].astype(str) == "1"; q = R.k36_w.isin(["もみ合い"]); g = R.k36_w == "大きい足"
            print("  もみ合いの内訳 割合だけ", int((q & f("chop_share") & ~f("chop_cross")).sum()), "またぎだけ", int((q & ~f("chop_share") & f("chop_cross")).sum()), "両方", int((q & f("chop_share") & f("chop_cross")).sum()))
            print("  大きい足の内訳 抜けの足だけ", int((g & f("big_break_w") & ~f("big_bar24")).sum()), "前の足だけ", int((g & ~f("big_break_w") & f("big_bar24")).sum()), "両方", int((g & f("big_break_w") & f("big_bar24")).sum()))
            print("  まだ(1回戻された)のうち chop_w=1", int(((R.k36_w == ONCE) & f("chop_w")).sum()))
