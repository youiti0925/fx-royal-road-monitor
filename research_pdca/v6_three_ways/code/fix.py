"""実験。観測専用 / READY通知不可 / 売買未使用。
半分の項目の○×の付け方を直す(所有者 M525・M530)。入る・入らないは変えない。v6 の過去の版は書き換えない。勝ち負けは計算しない。
python -B fix.py collect DIR [budget]  /  apply DIR"""
import sys, time, pickle, hashlib
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import three                                                 # noqa: E402
from three import v6o, v6, v6i, v6h, v4, np, pd              # noqa: E402

LOOK = 500                                                    # 押し安値を探す5分足の本数(AI の仮定)
CAP = []
_judge = v6i.judge


def judge(c, x):
    g = _judge(c, x); CAP.append(g); return g


v6i.judge = judge


def k17(c, x):
    """抜けた型の線そのもの。期間 = 線を作った窓(n-N..n)。-> (○/×, 理由, 値)"""
    ptf, ln, n, det = x["ptf"], x["ln"], x["n"], x["det"]; up = ln is det["U"] or ln == det["U"]
    N = next((N for N in v6h.WINDOWS if n >= N and (v6h.line_of_side(c, ptf, True, n, N, True), v6h.line_of_side(c, ptf, False, n, N, True)) == (det["U"], det["D"])), None)
    if N is None: N = next(N for N in v6h.WINDOWS if n >= N and v6h.line_of_side(c, ptf, up, n, N, True) == ln)
    px = c.arr[ptf][1 if up else 2]; win = px[n - N:n]
    ext = float(win.max() if up else win.min()); a, b, touches = int(ln[0]), int(ln[2]), list(ln[4])
    why = []
    if abs(float(px[a]) - ext) > 1e-9:
        why.append("端が期間の一番安い/高い所でない(後ろの端が一番)" if abs(float(px[b]) - ext) <= 1e-9 else "端が期間の一番安い/高い所でない(どちらの端も違う)")
    if b - a < 20: why.append("端の2点が20本未満")
    if len(touches) < 2: why.append("間の触れが2回未満")
    return ("×" if why else "○"), "・".join(why), dict(N=N, a=a, b=b, touches=touches, up=up, ext=ext)


def pull(c, sg, k):
    """5分足の直近の押し安値(戻り高値)= 前の山を超えた一番新しい山の、直前の押し。-> (○/×/無し, 値, 足)"""
    lo, hi, cl, _ = v6i.mir(c.d, sg); W = v6i.v6g.WING
    T, _b = v6i.v6g.swings(c, sg)
    T = T[(T + W <= k) & (T >= k - LOOK)]
    for i in range(len(T) - 1, 0, -1):
        p, t = int(T[i - 1]), int(T[i])
        if hi[t] > hi[p] + 1e-9:
            j = p + int(np.argmin(lo[p:t + 1])); level = float(lo[j])
            return ("×" if (cl[t + 1:k + 1] < level - 1e-9).any() else "○"), round(float(sg * level), 3), j
    return "無し", None, None


def rows():
    D = pd.read_csv(HERE / "tables/breaks.csv", comment="#")
    return D.to_dict("records")


def the_break(c, q):
    x = next(x for x in v6i.breaks(c, int(q["k0"]), int(q["k0"]) + 1, v6i.PTF[q["size"]]) if x["sg"] == q["sg"] and x["ln"][0] == q["line_a"])
    x["size"] = q["size"]
    return x


def collect(folder, budget=30.0):
    m1, c = v6.load_all()
    a, end = v6h.period(c); endm = c.d.minute(c.d.end["M5"][end - 1])
    p = Path(folder) / "cap.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    start = time.time(); R = rows()
    for q in R:
        if q["id"] in S: continue
        x = the_break(c, q); rec = {}
        k17v, why, info = k17(c, x); rec["k17"] = (k17v, why, info)
        CAP.clear()
        r, _ = three.one_break(c, x, end, endm)
        caps = iter(CAP)                                      # 判定した順 = e1, e2, e3
        for w in ("e1", "e2", "e3"):
            e = r[w]
            assert bool(e["why"]) == (not pd.isna(q.get(f"{w}_why")) and bool(q.get(f"{w}_why"))), (q["id"], w)
            if e["why"]: continue
            assert abs(e["entry"] - q[f"{w}_entry"]) < 1e-6 and abs(e["stop"] - q[f"{w}_stop"]) < 1e-6 and abs(e["tp1"] - q[f"{w}_tp1"]) < 1e-6, (q["id"], w)
            judged = not e["ans_why"] or e["ans_why"] == "判定が出ない"
            g = next(caps) if judged else None
            k = int(np.searchsorted(c.d.end["M5"], c.d.t[e["km"]], "right")) - 1
            d = dict(k=k, pull=pull(c, x["sg"], k))
            if g is not None:
                v = g["v"]; k45 = v["k45"]
                d.update(no_wave=int(g["row"]["no_wave"]), k47=dict(v["k47"]), five=dict(v["k49"]["axes"]), six=dict(v["k50"]),
                         k45_value=k45.get("value"), k45_state=k45.get("state"), k45_osc=k45.get("osc"), k45_ma=k45.get("ma"), k45_n={a_: k45.get(a_) for a_ in ("n",)},
                         k01=v["k01"].get("value"), k01_ch=v["k01"].get("ch"), k01_text=g["row"].get("k01_text"))
            rec[w] = d
        S[q["id"]] = rec
        p.write_bytes(pickle.dumps(S))
        if time.time() - start > budget: break
    print("collect", len(S), "/", len(R), flush=True)


U, O, X = "？", "○", "×"
ITEMS12 = "K02 K05 K14 K17 K28 K39 K47 K48 K49 K50 K52 K59".split()
NOTYET = "まだ分からない"


def why_unknown(d, name):
    if name in ("指標", "オシレーター", "平均線/BB(q4)"):
        st = d["k45_state"]
        return "幅が狭い(スクイーズ)ので読まない決まり" if st == "スクイーズ" else "状態がトレンドでもレンジでもなく読み方が無い" if st == "不明" else "平均線とMACDが割れている"
    if name == "金利": return "金利・中銀・通貨の強さ・リスクの4つが同数で割れた(VIXは未収集)"
    return "その足に向きの流れが無い"


def apply(folder):
    S = pickle.loads((Path(folder) / "cap.pkl").read_bytes())
    D = pd.read_csv(HERE / "tables/breaks.csv", comment="#")
    N = D.copy()
    for i, q in D.iterrows():
        r = S[q["id"]]; k17v, k17why, _ = r["k17"]
        for w in ("e1", "e2", "e3"):
            if w not in r: continue
            d = r[w]
            N.loc[i, f"{w}_ans_K17"] = k17v; N.loc[i, f"{w}_K17_why"] = k17why
            N.loc[i, f"{w}_ans_K28"] = NOTYET if w == "e1" else O
            N.loc[i, f"{w}_ans_K52"] = O
            N.loc[i, f"{w}_K14_level"] = d["pull"][1]
            if "k47" not in d: continue
            if d["no_wave"]:
                N.loc[i, f"{w}_ans_K14"] = d["pull"][0]
                N.loc[i, f"{w}_K14_why"] = "波が無いので5分足の直近の押し安値・戻り高値で判定"
            else:
                N.loc[i, f"{w}_K14_why"] = "波がある(今までの判定のまま)"
            eight, five, six = d["k47"], d["five"], d["six"]
            against, unknown = sum(v == X for v in eight.values()), sum(v == U for v in eight.values())
            n5 = sum(v == O for v in five.values())
            six_q = [six[a] for a in ("q1", "q2", "q3", "q5", "q6")]
            N.loc[i, f"{w}_ans_K48"] = O if against + unknown <= 1 else X           # 迷うなら入らない
            N.loc[i, f"{w}_ans_K49"] = O if n5 >= 3 else X                          # 味方の軸だけを数える
            N.loc[i, f"{w}_ans_K50"] = O if all(v == O for v in six_q) else X       # 全部 yes でなければ待つ
            for a, v in eight.items(): N.loc[i, f"{w}_eight_{a}"] = v
            N.loc[i, f"{w}_unknown_why"] = " / ".join(f"{a}: {why_unknown(d, a)}" for a, v in eight.items() if v == U)
            N.loc[i, f"{w}_five_n"] = n5; N.loc[i, f"{w}_against"] = against; N.loc[i, f"{w}_unknown"] = unknown
    tally = __import__("tally_c").tally
    cnt, nth = {}, []
    for _, q in D.iterrows():                                   # 時刻順。同じ大きさ・向き・抜けた線の2つの端
        k17_ = S[q["id"]]["k17"][2]; key = (q["size"], q["sg"], k17_["a"], k17_["b"])
        cnt[key] = cnt.get(key, 0) + 1; nth.append(cnt[key])
    for T_ in (D, N):
        if "line_nth" in T_: del T_["line_nth"]
        T_.insert(T_.columns.get_loc("other_a") + 1, "line_nth", nth)
    tally.save(HERE / "tables/breaks.csv", D.to_dict("records"))
    ba = []
    for i in range(12):
        for w in ("e1", "e2", "e3"):
            if not pd.isna(D.at[i, f"{w}_why"]): continue
            r_ = dict(id=D.at[i, "id"], way=w)
            for k in ITEMS12: r_[f"{k}_前"], r_[f"{k}_後"] = D.at[i, f"{w}_ans_{k}"], N.at[i, f"{w}_ans_{k}"]
            ba.append(r_)
    tally.save(HERE / "tables/fix_before_after_12.csv", ba)
    print("同じ線の回数", pd.Series(nth).value_counts().sort_index().to_dict())
    tally.save(HERE / "tables/breaks_fixed.csv", N.to_dict("records"))
    # K52: 入る時に決めた値だけを固定した表と指紋。後の計算はこの表の値だけを使う
    plan = [dict(id=q["id"], way=w, entry_time_utc=q[f"{w}_time_utc"], entry=q[f"{w}_entry"], stop=q[f"{w}_stop"], tp1=q[f"{w}_tp1"])
            for _, q in D.iterrows() for w in ("e1", "e2", "e3") if pd.isna(q[f"{w}_why"]) or not q[f"{w}_why"]]
    tally.save(HERE / "tables/plan.csv", plan)
    (HERE / "tables/plan.sha256").write_text(hashlib.sha256((HERE / "tables/plan.csv").read_bytes()).hexdigest() + "  plan.csv\n")
    # K59: 勝ち負けの後に書く欄(CORE の質問。今は空)
    cols = "result wins_what_was_aligned losses_what_was_missing should_not_have_entered_when stop_position_bad entry_position_bad against_higher_tf against_fundamentals no_line_or_reason".split()
    tally.save(HERE / "tables/review.csv", [dict(id=p_["id"], way=p_["way"], **{a: "" for a in cols}) for p_ in plan])
    out = []
    for k in ITEMS12:
        for w in ("e1", "e2", "e3"):
            has = D[f"{w}_why"].isna()
            for how, T in (("前", D), ("後", N)):
                v = T.loc[has, f"{w}_ans_{k}"].fillna(U).value_counts()
                out.append(dict(item=k, way=w, when=how, 丸=int(v.get(O, 0)), ばつ=int(v.get(X, 0)), 不明=int(v.get(U, 0)), まだ分からない=int(v.get(NOTYET, 0)), 無し=int(v.get("無し", 0))))
    tally.save(HERE / "tables/fix_counts.csv", out)
    F = pd.DataFrame(out); F["t"] = F.apply(lambda r: f"{r['丸']}/{r['ばつ']}/{r['不明']}" + (f"/まだ{r['まだ分からない']}" if r["まだ分からない"] else ""), axis=1)
    print(F.pivot(index=["item", "way"], columns="when", values="t").to_string())
    k17c = pd.Series([r["k17"][1] or "合う" for r in S.values()]).value_counts(); print(k17c.to_dict())
    print("K17 合わない(大/小)", pd.Series([D.set_index("id").loc[a, "size"] for a, r in S.items() if r["k17"][0] == X]).value_counts().to_dict())


def checks(folder):
    """確かめる絵: 番号の小さい順に、まだ出ていない(項目, ○/×)が増える回を6回。"""
    N = pd.read_csv(HERE / "tables/breaks_fixed.csv", comment="#")
    N = N[N.id <= "B012"]                                    # 固定の12枚の中から(設計役の指示)
    seen, pick, can = set(), [], []
    for _, q in N.iterrows():
        w = "e2" if pd.isna(q["e2_why"]) else "e1"
        if pd.isna(q.get(f"{w}_five_n")): continue             # 判定を作れない回
        can.append((q["id"], w))
        new = {(k, q.get(f"{w}_ans_{k}")) for k in "K14 K17 K48 K49 K50".split()} - seen
        if new and len(pick) < 6: pick.append((q["id"], w)); seen |= new
    pick += [a for a in can if a not in pick][:6 - len(pick)]
    pick.sort()
    return pick


def draw(folder):
    from PIL import Image
    import draw_m as dm
    import importlib.util                                     # v6/code にも draw.py があるので、この場所の draw.py を名指しで読む
    sp = importlib.util.spec_from_file_location("draw3", HERE / "code/draw.py"); dr = importlib.util.module_from_spec(sp); sp.loader.exec_module(dr)
    plt, candles = dm.plt, dm.dk.di.candles
    S = pickle.loads((Path(folder) / "cap.pkl").read_bytes())
    N = pd.read_csv(HERE / "tables/breaks_fixed.csv", comment="#").set_index("id")
    m1, c = v6.load_all(); d = c.d; E5 = d.end["M5"]; names = []
    for bid, w in checks(folder):
        q = N.loc[bid]; x = the_break(c, q.to_dict()); sg = int(q["sg"]); ptf = x["ptf"]; det = x["det"]; ln = x["ln"]
        r = S[bid]; dd = r[w]; k = dd["k"]; k0 = int(q["k0"]); info = r["k17"][2]
        fig = plt.figure(figsize=(16, 12))
        fig.text(.02, .972, f"{bid}  {'大' if q['size'] == 'BIG' else '小'}・{q['side']}  {q['break_time_jst']}  入り方{w[1]}の時点で判定   実験。観測専用 / READY通知不可 / 売買未使用", fontsize=19)
        fig.text(.02, .948, "項目の付け方の確かめ用。判定の時点より後の足は描かない。AI の確認待ち・所有者は未確認。", fontsize=13)
        # K17: 型の線
        ax = fig.add_axes([.05, .55, .56, .36]); n = x["n"]; a, b, Nw = info["a"], info["b"], info["N"]
        j0 = max(0, n - Nw - 3); o, h, l, cl = (c.arr[ptf][i][j0:n] for i in range(4)); candles(ax, o, h, l, cl)
        px = c.arr[ptf][1 if info["up"] else 2]
        ax.plot([a - j0, n - j0], [v6h.at(ln, a), v6h.at(ln, n)], color=dr.PUR, lw=2.6)
        for i in (a, b): ax.plot(i - j0, float(px[i]), "o", ms=15, mfc="none", mec=dr.BLUE, mew=2.6)
        for i in info["touches"]: ax.plot(i - j0, float(px[i]), "s", ms=10, mfc="none", mec=dr.BLUE, mew=2)
        ax.axhline(info["ext"], color="#e65100", ls="--", lw=1.6); ax.axvline(n - Nw - j0, color="#808080", ls=":", lw=1.4)
        ax.text(n - Nw - j0 + 1, info["ext"], f"期間({Nw}本)の一番{'高い' if info['up'] else '安い'}所 {info['ext']:.3f}", color="#e65100", fontsize=13, va="top" if info["up"] else "bottom")
        ax.set_title(f"K17 {r['k17'][0]}  {'5' if ptf == 'M5' else '15'}分足の抜けた線(○=端の2点 {b - a}本離れ、□=間の触れ {len(info['touches'])}回)" + (f"\n{r['k17'][1]}" if r["k17"][1] else ""), fontsize=14, loc="left")
        ax.set_xlim(-2, len(o) + 3)
        # K14 / K28: 5分足
        ax = fig.add_axes([.05, .07, .56, .38]); lv, j = dd["pull"][1], dd["pull"][2]
        z = k + 1; s0 = max(0, min(k0 - 90, (j if j is not None else k0) - 8), k - 500); o, h, l, cl = (a_[s0:z] for a_ in (d.o, d.h, d.l, d.c)); candles(ax, o, h, l, cl)
        pts = [(i - s0, v6h.at(ln, c.n_at(ptf, E5[i - 1]))) for i in range(max(s0, k0 - 90), z + 2) if c.n_at(ptf, E5[i - 1]) >= ln[0]]
        ax.plot(*zip(*pts), color=dr.PUR, lw=2)
        br = k0 if w == "e1" else int(x_b[bid])
        ax.axvspan(br - s0 - .5, br - s0 + .5, color="#ff9800", alpha=.4)
        need = v6h.at(ln, c.n_at(ptf, E5[br - 1])) + sg * .3 * float(d.a[br])
        ax.plot([br - s0 - 6, br - s0 + 2], [need, need], color="#e65100", lw=2)
        ax.text(br - s0 - 7, need, "線+0.3ATR", color="#e65100", fontsize=12, ha="right", va="center")
        if w != "e1": ax.axvspan(br - s0 + .5, br - s0 + 1.5, color=dr.BLUE, alpha=.25)
        if j is not None:
            ax.axhline(lv, color=dr.RED, ls="-.", lw=1.6)
            if j >= s0: ax.plot(j - s0, lv, "o", ms=16, mfc="none", mec=dr.RED, mew=2.6)
            ax.text(1, lv, f"直近の{'押し安値' if sg > 0 else '戻り高値'} {lv}", color=dr.RED, fontsize=13, va="top" if sg > 0 else "bottom")
        k28 = q[f"{w}_ans_K28"]
        ax.set_title(f"K14 {q[f'{w}_ans_K14']}({q[f'{w}_K14_why']})\nK28 {k28}(橙=抜けの足{'' if w == 'e1' else '、青=次の足'})", fontsize=14, loc="left")
        t = list(range(0, len(o), max(1, len(o) // 8))); ax.set_xticks(t); ax.set_xticklabels([format(pd.Timestamp(E5[s0 + i]) + v6.JST, "%m/%d %H:%M") for i in t], fontsize=11)
        ax.set_xlim(-2, len(o) + 3)
        # K47-K50
        y = [.90]
        def line(text, col="black", fs=15, step=.028):
            fig.text(.64, y[0], text, color=col, fontsize=fs); y[0] -= step
        col = lambda v: dr.GRN if v == O else dr.RED if v == X else "#808080"
        line("K47 8項目(味方=○ 反対=× 不明=？)", fs=16)
        for name, v in dd["k47"].items():
            line(f"  {v} {name}" + (f"  … {why_unknown(dd, name)}" if v == U else ""), col(v), 13 if v == U else 15)
        line(f"K47 {q[f'{w}_ans_K47']}(？が1つでもあれば？のまま)", fs=14)
        line(f"K48 {q[f'{w}_ans_K48']}  反対{int(q[f'{w}_against'])}+不明{int(q[f'{w}_unknown'])}(合わせて1以下なら○)", col(q[f"{w}_ans_K48"]))
        line(f"K49 {q[f'{w}_ans_K49']}  味方の軸 {int(q[f'{w}_five_n'])}/5(3以上で○)", col(q[f"{w}_ans_K49"]))
        line("  " + " ".join(f"{a}{v}" for a, v in dd["five"].items()), fs=12)
        line(f"K50 {q[f'{w}_ans_K50']}  6問(④は記録だけ)全部yesで○", col(q[f"{w}_ans_K50"]))
        line("  " + " ".join(f"{a[1]}:{v}" for a, v in dd["six"].items()), fs=14)
        line(f"指標の状態: {dd['k45_state']}", fs=13)
        out = dr.OUT / f"check_{bid}.png"; fig.savefig(out, dpi=75); plt.close(fig)
        dr.fixed(Image.open(out).convert("RGB"), out, 150_000); names.append(out); print(bid, w, out.stat().st_size, flush=True)
    for i in range(2):
        ims = [Image.open(p).convert("RGB") for p in names[i * 3:i * 3 + 3]]
        page = Image.new("RGB", (ims[0].width, sum(m.height for m in ims) + 12), "black"); yy = 0
        for m in ims: page.paste(m, (0, yy)); yy += m.height + 6
        out = dr.OUT / f"check_contact_{i + 1:02d}.png"; print(out.name, dr.fixed(page, out, 400_000))


if __name__ == "__main__":
    if sys.argv[1] == "collect": collect(sys.argv[2], *map(float, sys.argv[3:4]))
    elif sys.argv[1] == "apply": apply(sys.argv[2])
    elif sys.argv[1] == "draw":
        P = pickle.loads((Path(sys.argv[2]) / "cap.pkl").read_bytes())
        x_b = {}
        S_ = pickle.loads((Path(sys.argv[2]) / "b.pkl").read_bytes()); x_b.update(S_)
        draw(sys.argv[2])
