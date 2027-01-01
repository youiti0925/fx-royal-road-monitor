"""実験。観測専用 / READY通知不可 / 売買未使用。手順CW: PREREG_ROYAL1 追記8・11 の組分け。
入力は CSV 1 つだけ: id, 終わり_utc, 結果(損切り幅の何倍)。終わりや結果が空の行は「まだ」。本物の結果はこのファイルは作らない・読まない。
python3 -B step_cw_eval.py <入力.csv> / synth(作り物での点検)
文に無くて AI が決めた所(仮): 3 組は年ごとに同じ大きさで分ける(同じ平均は種 20270120 のくじ順)。
「効く」= 2022 と 2023 の両方で、上−下 が 0 より大きく、でたらめ 200 回の上から 5% の値より大きく、ただ新しい 20 個の 上−下 より大きい。
年は入る時刻で分ける(2023-02-01 より前が 2022)。"""
import importlib.util
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("v7cwn", HERE / "code/step_cs_near.py"); PATHS = _load("v7cwp", HERE / "code/step_cw_paths.py")
Q, np, pd = N.Q, N.np, N.pd
SEED, REP, K20 = 20270120, 200, 20
BANDS = (("1〜5番", 0, 5), ("6〜10番", 5, 10), ("11〜20番", 10, 20))
YEARS = ("2022", "2023")


def scene_ids(S):
    """数える表の線の場面で、表し方の表にあるもの。"""
    t = Q.read(PATHS.TRADES)[["id", "形"]]; want = t.id[t.形 == "e2"].tolist(); have = [i for i in want if i in S.pos]
    if len(have) != len(want): print(f"注意: 数える表の線の行 {len(want)} のうち {len(want) - len(have)} 行は表し方の表に無い(作り直すまで数えない)")
    return have


def near_tables():
    return N.Near(ways=Q.read(PATHS.WAYS), pre=Q.read(PATHS.WORDS))


def random20(g, days, n_rep):
    """候補(days = 各候補の日)から、でたらめに 1 つずつ引いて同じ日は飛ばし、20 個。-> [n_rep, 20] の候補の番号。"""
    out = np.empty((n_rep, K20), np.int32); left = np.arange(n_rep); m = 64
    while len(left):
        d = g.integers(0, len(days), (len(left), m)); x = days[d]
        o = np.argsort(x, axis=1, kind="stable"); xs = np.take_along_axis(x, o, 1)
        first = np.ones_like(xs, bool); first[:, 1:] = xs[:, 1:] != xs[:, :-1]
        keep = np.zeros_like(first); np.put_along_axis(keep, o, first, 1)            # その日が初めて出た所
        ok = keep.sum(1) >= K20
        if ok.any():
            kk = keep[ok]; kk &= kk.cumsum(1) <= K20
            out[left[ok]] = d[ok][kk].reshape(-1, K20)
        left = left[~ok]; m *= 2
    return out


def select(S, ids, ends):
    """結果を使わない重い所(終わりの時刻だけで決まる)。表し方ごと: 数える場面・似ている 20 個・でたらめ 200 回の 20 個・ただ新しい 20 個。"""
    pos = np.array([S.pos[i] for i in ids]); e = pd.to_datetime(ends.reindex(S.ids)).values.astype("datetime64[m]")
    sel, cache = {}, {}
    for m in N.METHODS:
        use = S.usable(m); key = use.tobytes()
        scene, top = [], []
        for i in ids:
            g = S.near(i, m, ends)
            if g is None or len(g) < K20: continue
            scene.append(S.pos[i]); top.append([S.pos[j] for j, _ in g])
        scene = np.array(scene, int); top = np.array(top, np.int32).reshape(-1, K20)
        if (key, scene.tobytes()) not in cache:
            g = np.random.default_rng(SEED); rnd = np.empty((REP, len(scene), K20), np.int32); nw = np.empty((len(scene), K20), np.int32)
            order = np.lexsort((S.ids, -S.t.astype(np.int64)))                        # 新しい順
            for r, j in enumerate(scene):
                ok = use & (S.t <= S.t[j] - N.H24) & ~np.isnat(e) & (e <= S.t[j])
                k = np.flatnonzero(ok); rnd[:, r] = k[random20(g, S.day[k].astype(np.int64), REP)]
                z = order[ok[order]]; _u, first = np.unique(S.day[z], return_index=True); nw[r] = z[np.sort(first)][:K20]
            cache[key, scene.tobytes()] = (rnd, nw)
        rnd, nw = cache[key, scene.tobytes()]
        sel[m] = dict(scene=scene, top=top, rnd=rnd, new=nw)
    return sel


def split(score, y, tie):
    """score[..., n] を 3 つの同じ大きさに分けて、(下, 中, 上) の y の平均。"""
    order = np.lexsort((np.broadcast_to(tie, score.shape), score), axis=-1); v = y[order]; n = len(y) // 3
    return v[..., :n].mean(-1), v[..., n:len(y) - n].mean(-1), v[..., len(y) - n:].mean(-1)


def evaluate(S, sel, R):
    """R[S の番号] = 結果(まだ は nan)。"""
    out = {}
    year = np.where(S.t < np.datetime64(Q.CUT), "2022", "2023")
    for m, s in sel.items():
        done = ~np.isnan(R[s["scene"]])
        top = R[s["top"]]; new = R[s["new"]].mean(1); rnd = R[s["rnd"]].mean(2)
        o = {}
        for yr in YEARS:
            w = done & (year[s["scene"]] == yr); n = int(w.sum())
            if n < 3: o[yr] = None; continue
            y = R[s["scene"][w]]; tie = np.random.default_rng(SEED).random(n)
            low, mid, up = split(top[w].mean(1), y, tie)
            rl, _rm, ru = split(rnd[:, w], y, tie); nl, _nm, nu = split(new[w], y, tie)
            band = {}
            for name, a, b in BANDS:
                bl, bm, bu = split(top[w][:, a:b].mean(1), y, tie); band[name] = (float(bl), float(bm), float(bu))
            d, q, dn = float(up - low), float(np.quantile(ru - rl, .95)), float(nu - nl)
            o[yr] = dict(n=n, 下=float(low), 中=float(mid), 上=float(up), 差=d, でたらめ上5=q, でたらめを超えた回=int((ru - rl >= d).sum()), 新しいだけの差=dn, ok=d > 0 and d > q and d > dn, band=band)
        o["効く"] = all(o[y] and o[y]["ok"] for y in YEARS)
        out[m] = o
    return out


def show(out):
    n_ok = sum(o["効く"] for o in out.values())
    for m, o in out.items():
        print(f"■ {m}: {('効く' + ('(1 つだけなので、たまたまかもしれない)' if n_ok == 1 else '')) if o['効く'] else 'まだ言えない'}")
        for yr in YEARS:
            v = o[yr]
            if not v: print(f"  {yr}: 場面が足りない"); continue
            print(f"  {yr}: {v['n']}場面  20個の平均で分けた 下 {v['下']:+.2f} / 中 {v['中']:+.2f} / 上 {v['上']:+.2f}倍  上−下 {v['差']:+.2f}(でたらめの上5% {v['でたらめ上5']:+.2f}、200回中 {v['でたらめを超えた回']} 回が同じ以上、ただ新しい20個 {v['新しいだけの差']:+.2f})")
            print("        似ている順に分けた 下/中/上: " + "  ".join(f"{k} {a:+.2f}/{b:+.2f}/{c:+.2f}" for k, (a, b, c) in v["band"].items()))


def run(path):
    X = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)
    assert list(X.columns) == ["id", "終わり_utc", "結果"] and X.id.is_unique, "入力の列は id, 終わり_utc, 結果"
    S = near_tables(); ids = [i for i in scene_ids(S) if i in set(X.id)]
    X = X.set_index("id"); ends = pd.to_datetime(X["終わり_utc"].replace("", None))
    R = pd.to_numeric(X["結果"].replace("", None)).reindex(S.ids).values.astype(float)
    R[pd.isna(ends.reindex(S.ids)).values] = np.nan
    sel = select(S, ids, ends)
    print(f"場面 {len(ids)}  20 個そろって数える場面 " + " ".join(f"{m}{len(s['scene'])}" for m, s in sel.items()))
    show(evaluate(S, sel, R))


# ---------------- 作り物での点検 ----------------
def signals(S):
    """(イ) の元: その表し方の「形」だけから作る 1 つの数(0〜1 の順位)。"""
    sk = S.sk["位置"]
    raw = {"骨組み": sk[:, 0] + sk[:, 2] - sk[:, 1], "勢い": np.nanmean(S.X["勢い"][:, 12:], 1),
           "向き": (S.dir == "○").sum(1).astype(float), "言葉": np.array([sum((2 if w.startswith("急な") else 1 if w.startswith("ゆるい") else 0) * (1 if "上げ" in w else -1) for w in r) for r in S.words["言葉"]], float)}
    g = np.random.default_rng(3)
    return {m: pd.Series(np.nan_to_num(v) + g.random(len(v)) * 1e-9).rank(pct=True).values for m, v in raw.items()}


def synth(seeds=50):
    T0 = time.time(); S = near_tables(); ids = scene_ids(S)
    g = np.random.default_rng(1)
    t = pd.to_datetime(pd.Series(S.t, index=S.ids))
    ends = (t + pd.to_timedelta(np.minimum(g.exponential(360, len(t)), 60 * 72).astype(int) + 5, unit="min"))[ids]     # 作り物の終わりの時刻
    sel = select(S, ids, ends); mine = np.zeros(len(S.ids), bool); mine[[S.pos[i] for i in ids]] = True
    print(f"作り物。場面 {len(ids)}  数える場面 " + " ".join(f"{m}{len(s['scene'])}" for m, s in sel.items()) + f"  (重い所 {time.time() - T0:.0f}秒)")
    make = lambda p, rs: np.where(mine, np.where(rs.random(len(S.ids)) < p, 2.5, -1.0), np.nan)       # 勝ち +2.5倍、負け -1倍
    # (ア) 全部でたらめ
    year_pass, passed, any_seed = {m: 0 for m in sel}, {m: 0 for m in sel}, 0
    for k in range(seeds):
        o = evaluate(S, sel, make(.3, np.random.default_rng(1000 + k)))
        for m in sel:
            passed[m] += o[m]["効く"]; year_pass[m] += sum(o[m][y]["でたらめを超えた回"] < REP * .05 for y in YEARS)
        any_seed += any(o[m]["効く"] for m in sel)
    print(f"(ア) でたらめの結果 {seeds} 回。「効く」になった回: " + " ".join(f"{m} {passed[m]}" for m in sel) + f" / どれか 1 つでも {any_seed}")
    print(f"    参考: 1 年分だけで でたらめの上5% に入った割合(5% が正しい): " + " ".join(f"{m} {100 * year_pass[m] / (2 * seeds):.0f}%" for m in sel))
    # (イ) 形が似た物ほど同じ結果
    sig = signals(S)
    for label, half in (("強い(勝つ割合 10〜50%)", .2), ("弱い(勝つ割合 22〜38%)", .08)):
        line = []
        for m in sel:
            hit = sum(evaluate(S, {m: sel[m]}, make(.3 + 2 * half * (sig[m] - .5), np.random.default_rng(2000 + k)))[m]["効く"] for k in range(20))
            line.append(f"{m} {hit}/20")
        print(f"(イ) {label}: 「効く」になった回 " + " ".join(line))
    ex = evaluate(S, sel, make(.3 + .4 * (sig["骨組み"] - .5), np.random.default_rng(2000)))
    print("(出る形の見本。作り物: 骨組みで結果を作った 1 回)"); show({"骨組み": ex["骨組み"]})
    print(f"{time.time() - T0:.0f}秒")


if __name__ == "__main__":
    synth() if sys.argv[1] == "synth" else run(sys.argv[1])
