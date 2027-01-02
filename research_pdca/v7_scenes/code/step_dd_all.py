"""実験。観測専用 / READY通知不可 / 売買未使用。手順DD の全部の場面: 入った後の記録・印の時刻・隠した絵。
記録の作り方は step_dd_motion.motion(その時点までに閉じた足だけ)。勝ち負け・割合・合計は出さない。表の中身は画面に出さない。
出力: tables/step_dd_all_after_{0..3}.csv.gz(1分ごと。min = 入ってからの分)、tables/step_dd_signs_after.csv.gz(1場面1行)、
      tables/step_dd_blind_key_after.csv(絵の対応表)、docs/research/v7_scenes/step_dd/DD_B01.png〜DD_B48.png
印(最初に出た時刻と、その時のもうけ pl_R): s1=miss_since_new_high>=2 / s2=push<prev_push / s3=wall_reject / s4=いま閉じた5分足が逆向きで実体>直近の入る向きの実体
 dip=dip_broken_now / r1=best_R>=1。
python -B step_dd_all.py part K | signs | pics FROM TO | test"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ddm", HERE / "code/step_dd_motion.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
np, pd, TAB, ROOT, PICS = M.np, M.pd, M.TAB, M.ROOT, M.PICS
NPART, SEED_PIC, EACH, SPLIT = 4, 20270102, 24, "2023-02-01"
FINAL20 = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()
GZ = dict(method="gzip", mtime=0, compresslevel=9)


def all_trades():
    T = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, usecols=["id", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "数える組"])
    return T[T["数える組"].isin(["主", "重ね"])].reset_index(drop=True)


def signs(rows, r):
    """rows の先頭から順に見て、最初に出た時刻。過去の行だけで決まる。"""
    num = lambda v: None if v == "" else float(v)
    test = dict(s1=lambda q: q["miss_since_new_high"] >= 2,
                s2=lambda q: q["push_pips"] != "" and q["prev_push_pips"] != "" and q["push_pips"] < q["prev_push_pips"],
                s3=lambda q: q["wall_reject"] == 1,
                s4=lambda q: q["last_body_pips"] != "" and q["in_body_pips"] != "" and num(q["last_body_pips"]) < 0 and -q["last_body_pips"] > q["in_body_pips"],
                dip=lambda q: q["dip_broken_now"] == 1,
                r1=lambda q: q["best_R"] >= 1)
    out = dict(id=r["id"], rows=len(rows))
    for k, f in test.items():
        q = next((q for q in rows if f(q)), None)
        out[k + "_time"] = "" if q is None else q["time_utc"]; out[k + "_pl_R"] = "" if q is None else round(q["pl_R"], 2)
    return out


def part(k):
    m1 = M.load_m1(); T = all_trades().to_dict("records")[k::NPART]; out, sg = [], []
    for r in T:
        rows = M.motion(m1, r)[0]; sg.append(signs(rows, r))
        if not rows: continue
        D = pd.DataFrame(rows)
        D.insert(1, "min", ((pd.to_datetime(D.pop("time_utc")) - pd.Timestamp(r["入る時刻_utc"])).dt.total_seconds() // 60).astype("int32"))
        D["pl_R"] = D.pl_R.round(2); D["best_R"] = D.best_R.round(2)
        out.append(D)
    path = TAB / f"step_dd_all_after_{k}.csv.gz"
    pd.concat(out).to_csv(path, index=False, compression=GZ)
    pd.DataFrame(sg).to_csv(TAB / f"step_dd_signs_after_part{k}.csv.gz", index=False, compression=GZ)
    print("part", k, "場面", len(T), "MB", round(path.stat().st_size / 1e6, 1))


def join_signs():
    ps = [TAB / f"step_dd_signs_after_part{k}.csv.gz" for k in range(NPART)]
    X = pd.concat([pd.read_csv(p, keep_default_na=False, dtype=str) for p in ps])
    order = {i: n for n, i in enumerate(all_trades().id)}
    X = X.sort_values("id", key=lambda s: s.map(order))
    assert len(X) == len(order) and X.id.is_unique
    X.to_csv(TAB / "step_dd_signs_after.csv.gz", index=False, compression=GZ)
    for p in ps: p.unlink()
    print("印の表の行", len(X))


def stop_time(rows):
    """隠す時点 S。4つの印の一番早い時刻。無ければ 1個分に初めて届いた時刻。無ければ None(引き直し)。"""
    sg = signs(rows, dict(id=""))
    t = [sg[k + "_time"] for k in ("s1", "s2", "s3", "s4") if sg[k + "_time"]]
    return min(t) if t else (sg["r1_time"] or None)


def choose(m1):
    T = all_trades(); T = T[(T["数える組"] == "主") & ~T.id.isin(FINAL20)].reset_index(drop=True)
    rng = np.random.RandomState(SEED_PIC); got, redraw = [], 0
    for late in (False, True):
        P = T[(T["入る時刻_utc"] >= SPLIT) == late].to_dict("records"); n = 0
        for i in rng.permutation(len(P)):
            if n == EACH: break
            rows = M.motion(m1, P[i])[0]; S = stop_time(rows)
            if S is None: redraw += 1; continue
            got.append((P[i], next(q for q in rows if q["time_utc"] == S))); n += 1
        assert n == EACH
    return [got[i] for i in rng.permutation(len(got))], redraw


def draw(m1, name, r, q, gate, plt, Image):
    s = 1 if r["向き"] == "買い" else -1
    t0, S = pd.Timestamp(r["入る時刻_utc"]), pd.Timestamp(q["time_utc"]); px, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    a, b = m1.t.searchsorted(t0 - pd.Timedelta(days=12)), m1.t.searchsorted(S)          # S より後に始まる足は読まない
    sf = M.side_frame(m1.iloc[a:b], s)
    f15 = M.bars(sf, "15min"); f15 = f15[f15.end <= t0].tail(60)
    f5 = M.bars(sf, "5min"); f5 = f5[f5.end <= S]
    i0 = int((f5.end <= t0).sum()); f5 = f5.iloc[max(0, i0 - 60):]; n_before = int((f5.end <= t0).sum())
    fig = plt.figure(figsize=(14, 10), dpi=80)
    for ax, f, title in ((fig.add_axes([.06, .56, .90, .32]), f15, "15分足(入る前の60本)"), (fig.add_axes([.06, .06, .90, .44]), f5, "5分足(入る60本前から今まで)")):
        for j, k in enumerate(f.itertuples()):
            o, h, l, c = (s * v for v in (k.o, k.h, k.l, k.c))
            col = "#e0524a" if c >= o else "#3b6fd1"
            ax.plot([j, j], [min(h, l), max(h, l)], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(o, c)), .64, max(abs(c - o), .002), color=col))
        for v, label, col in ((px, gate.entry_label(s, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            ax.axhline(v, color=col, lw=1.1, ls="--"); ax.text(0, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=10)
        ax.set_xlim(-1, len(f) + (7 if f is f5 else 1))
        ticks = sorted({int(j) for j in np.linspace(0, len(f) - 1, 7)})
        ax.set_xticks(ticks); ax.set_xticklabels([str(f.end.iat[j])[5:16] for j in ticks], fontsize=9)
        ax.set_title(title, fontsize=11, loc="left")
    ax.axvline(n_before - .5, color="black", lw=.8)
    now = px + s * q["pl_R"] * s * (px - sl)
    ax.plot([len(f5)], [now], "ko", ms=6); ax.annotate("今", (len(f5), now), xytext=(8, -4), textcoords="offset points", fontsize=11)
    risk = 100 * s * (px - sl)
    fig.text(.01, .965, f"{name} 実験・観測専用・入ってよいではない  {r['向き']}  入った時刻 {str(t0)[:16]}UTC  今 {str(S)[:16]}UTC", fontsize=13)
    fig.text(.01, .93, gate.headline(s, px, sl, tp) + f"  今のもうけ {q['pl_R'] * risk:+.1f}pips = 損切り {q['pl_R']:+.2f} 個分  (足は出る側の値段・閉じた足・UTC)", fontsize=12)
    path = PICS / f"{name}.png"; fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    return path.stat().st_size


def pics(lo, hi):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    g = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(g); g.loader.exec_module(gate)
    m1 = M.load_m1(); got, redraw = choose(m1); PICS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([dict(name=f"DD_B{n:02d}", id=r["id"], period="後" if r["入る時刻_utc"] >= SPLIT else "前", S=q["time_utc"]) for n, (r, q) in enumerate(got, 1)]
                 ).to_csv(TAB / "step_dd_blind_key_after.csv", index=False)
    size = [draw(m1, f"DD_B{n:02d}", *got[n - 1], gate, plt, Image) for n in range(lo, hi + 1)]
    print("描いた", len(size), "枚  一番大きい", max(size) // 1000, "KB  引き直し", redraw)


def test():
    m1 = M.load_m1(); rng = np.random.RandomState(SEED_PIC); T = all_trades(); bad = checked = badsg = 0
    for r in T.iloc[rng.permutation(len(T))[:30]].to_dict("records"):
        full = M.motion(m1, r)[0]
        if len(full) < 3: continue
        for i in sorted(rng.choice(len(full), 3, replace=False)):
            cut = M.motion(m1[m1.t < pd.Timestamp(full[i]["time_utc"])], r)[0]
            checked += 1; bad += cut != full[:i + 1]; badsg += signs(cut, r) != signs(full[:i + 1], r)
            if checked == 60: break
        if checked == 60: break
    print(f"切った回数 {checked}、過去の行が違った回数 {bad}、印が違った回数 {badsg}")
    assert checked == 60 and not bad and not badsg


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "part": part(int(sys.argv[2]))
    elif c == "signs": join_signs()
    elif c == "pics": pics(int(sys.argv[2]), int(sys.argv[3]))
    else: test()
