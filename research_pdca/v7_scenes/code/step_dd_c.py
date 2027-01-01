"""実験。観測専用 / READY通知不可 / 売買未使用。確かめ1(MOMENTUM_EXIT_PLAN.md の最後)の場面と絵。勝ち負け・割合・合計は出さない。
cf  : 三角の「確かめてから」89行(step_cx2_tri_confirmed の 確かめ_2倍以上=○)の入った後を記録 → tables/step_dd_all_after_cf.csv.gz
pick: もうけ pl_R>=0.6 の時に止まる印(s1〜s4)が新しく出た(前の分は出ていない)最初の時点がある場面から、前の年48・後の年48を無作為に。
      場面は e2 の行 + cf の89行(古い三角の c の行は使わない)。見た48場面と FINAL32 の最後の20は除く。
      → tables/step_dd_c_key_after.csv、docs/research/v7_scenes/step_dd/DD_C01.png〜DD_C12.png(隠した時点まで)
python -B step_dd_c.py cf | pick"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("dda", HERE / "code/step_dd_all.py"); M, np, pd = A.M, A.np, A.pd
SEED, EACH, LEVEL = 20270103, 48, 0.6


def cf_trades():
    T = pd.read_csv(M.TAB / "step_cx2_tri_confirmed.csv.gz", comment="#", dtype=str, keep_default_na=False)
    T = T[T["確かめ_2倍以上"] == "○"]
    X = pd.DataFrame({"id": T.id.str.replace("_cf$", "", regex=True) + "_cf"})
    for c in ("向き", "入る時刻", "入る値段", "損切り", "利確"):
        X[c + ("_utc" if c == "入る時刻" else "")] = T["確かめ_" + c].values
    X["向き"] = X["向き"].map({"上": "買い", "下": "売り"})            # この表の向きは 上/下
    sg = X["向き"].map({"買い": 1, "売り": -1}).astype(float)
    assert len(X) == 89 and X.id.is_unique and (sg * (X["入る値段"].astype(float) - X["損切り"].astype(float)) > 0).all()
    return X


def cf():
    m1 = M.load_m1(); out = []; none = 0
    for r in cf_trades().to_dict("records"):
        rows = M.motion(m1, r)[0]
        if not rows: none += 1; continue
        D = pd.DataFrame(rows)
        D.insert(1, "min", ((pd.to_datetime(D.pop("time_utc")) - pd.Timestamp(r["入る時刻_utc"])).dt.total_seconds() // 60).astype("int32"))
        D["pl_R"] = D.pl_R.round(2); D["best_R"] = D.best_R.round(2); out.append(D)
    path = M.TAB / "step_dd_all_after_cf.csv.gz"
    pd.concat(out).to_csv(path, index=False, compression=A.GZ)
    print("cf 場面 89 記録あり", len(out), "記録なし", none, "行", sum(map(len, out)), "KB", path.stat().st_size // 1000)


def events(D):
    """1場面の記録(時刻順)。-> (隠す時点の行番号か None, そこで新しく出た印, 0.6個分に初めて届いた行番号か None, そこで出ている印)"""
    on = dict(s1=(D.miss_since_new_high >= 2), s2=(D.push_pips < D.prev_push_pips), s3=(D.wall_reject == 1),
              s4=((D.last_body_pips < 0) & (-D.last_body_pips > D.in_body_pips)))
    on = {k: v.values.astype(bool) for k, v in on.items()}
    new = {k: v & ~np.r_[False, v[:-1]] for k, v in on.items()}
    far = D.pl_R.values >= LEVEL - 1e-9
    i = np.flatnonzero(far & (new["s1"] | new["s2"] | new["s3"] | new["s4"])); j = np.flatnonzero(far)
    i = int(i[0]) if len(i) else None; j = int(j[0]) if len(j) else None
    return (i, [k for k in new if i is not None and new[k][i]], j, [k for k in on if j is not None and on[k][j]])


def pick():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    gate = _load("picture_gate", M.ROOT / "scripts/picture_gate.py")
    O = pd.read_csv(M.TAB / "step_cy_trades.csv.gz", skiprows=1, usecols=["id", "形"])
    T = A.all_trades(); T = T[T.id.isin(O.id[O["形"] == "e2"])]
    T = pd.concat([T, cf_trades()]).set_index("id")
    seen = pd.read_csv(M.TAB / "step_dd_blind_key_after.csv").id.tolist()
    base = lambda i: i.replace("_cf", "")
    skip = {base(i) for i in seen} | set(A.FINAL20)
    at = A.all_trades().set_index("id")
    used = {(at.at[i, "向き"], at.at[i, "入る時刻_utc"]) for i in set(seen) | set(A.FINAL20) if i in at.index}
    R = pd.concat([pd.read_csv(M.TAB / f"step_dd_all_after_{k}.csv.gz") for k in (0, 1, 2, 3, "cf")])
    G = {i: g for i, g in R.groupby("id", sort=False)}
    rng = np.random.RandomState(SEED); keys = {}
    for late in (False, True):
        cand = []
        for i in sorted(G):
            if i not in T.index or base(i) in skip or (T.at[i, "入る時刻_utc"] >= A.SPLIT) != late: continue
            ev = events(G[i])
            if ev[0] is not None: cand.append((i, ev))
        got = []
        for n in rng.permutation(len(cand)):
            i, ev = cand[n]; u = (T.at[i, "向き"], T.at[i, "入る時刻_utc"])
            if u in used: continue                                   # 同じ向き・同じ入る時刻は1つ
            used.add(u); got.append((i, ev))
            if len(got) == EACH: break
        keys[late] = got
        print("後の年" if late else "前の年", "選んだ", len(got))
    m1 = M.load_m1(); out = []; no = 0
    for late, page0 in ((False, 0), (True, 6)):
        for i, (a_, new, b_, on) in keys[late]:
            no += 1; t0 = pd.Timestamp(T.at[i, "入る時刻_utc"]); g = G[i]
            when = lambda k: str(t0 + pd.Timedelta(minutes=int(g["min"].iat[k])))[:16]
            out.append(dict(no=f"C{no:02d}", id=i, period="後" if late else "前", S=when(a_), signs="+".join(new), S_pl_R=g.pl_R.iat[a_],
                            first06=when(b_), first06_pl_R=g.pl_R.iat[b_], first06_signs="+".join(on)))
    pd.DataFrame(out).to_csv(M.TAB / "step_dd_c_key_after.csv", index=False)
    size = []
    for late, page0 in ((False, 0), (True, 6)):
        K = [k for k in out if k["period"] == ("後" if late else "前")]
        for page in range((len(K) + 7) // 8):
            fig, axes = plt.subplots(2, 4, figsize=(20, 11), dpi=100)
            for ax in axes.flat[len(K[8 * page:8 * page + 8]):]: ax.axis("off")
            for ax, k in zip(axes.flat, K[8 * page:8 * page + 8]):
                r = T.loc[k["id"]]; s = 1 if r["向き"] == "買い" else -1
                t0, S = pd.Timestamp(r["入る時刻_utc"]), pd.Timestamp(k["S"])
                px, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
                a, b = m1.t.searchsorted(t0 - pd.Timedelta(days=4)), m1.t.searchsorted(S)      # S より後に始まる足は読まない
                q = M.side_frame(m1.iloc[a:b], s); now = float(q.c.iat[-1]); risk = s * (px - sl)
                five = M.bars(q, "5min"); five = five[five.end <= S]
                j0 = int((five.end <= t0).sum())
                f = five.iloc[max(0, len(five) - 96, min(len(five) - 24, j0 - 12)):]
                for j, b5 in enumerate(f.itertuples()):
                    o, h, l, c = (s * v for v in (b5.o, b5.h, b5.l, b5.c))
                    col = "#e0524a" if c >= o else "#3b6fd1"
                    ax.plot([j, j], [min(h, l), max(h, l)], color=col, lw=.6)
                    ax.add_patch(plt.Rectangle((j - .32, min(o, c)), .64, max(abs(c - o), .002), color=col))
                for v, label, col, ls in ((px, gate.entry_label(s, px, sl, tp), "black", "--"), (sl, "損切り", "#c62828", "--"), (tp, "利確", "#2e7d32", "--"),
                                          (s * (now + risk), "1個分さらに得", "#ef8c00", ":"), (s * (now - risk), "1個分戻る", "#7b2fbf", ":")):
                    ax.axhline(v, color=col, lw=1, ls=ls)
                    ax.annotate(label, (.01, v), xycoords=("axes fraction", "data"), color=col, fontsize=8, va="bottom")
                ax.axvline(len(f) - .5, color="black", lw=.9)
                ax.plot([len(f)], [s * now], "ko", ms=4)
                ax.set_xlim(-1, len(f) + 6)
                ticks = sorted({int(j) for j in np.linspace(0, len(f) - 1, 4)})
                ax.set_xticks(ticks); ax.set_xticklabels([str(f.end.iat[j])[5:16] for j in ticks], fontsize=8); ax.tick_params(labelsize=8)
                ax.set_title(f"{k['no']} {r['向き']}", fontsize=12)
            n = page0 + page + 1
            fig.suptitle(f"DD_C{n:02d}  実験・観測専用・入ってよいではない  縦線=隠した時点  5分足(出る側の値段・UTC・閉じた足)", fontsize=13)
            fig.tight_layout()
            path = M.PICS / f"DD_C{n:02d}.png"; fig.savefig(path); plt.close(fig)
            Image.open(path).convert("RGB").quantize(64).save(path, optimize=True)
            size.append(path.stat().st_size)
    print("絵", len(size), "枚 一番大きい", max(size) // 1000, "KB")


if __name__ == "__main__":
    {"cf": cf, "pick": pick}[sys.argv[1]]()
