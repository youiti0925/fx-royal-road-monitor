"""実験。観測専用 / READY通知不可 / 売買未使用。手順SD: 似ている度合いの分け(PREREG_ROYAL1 追記8・11・16・18・31、PREREG_clean 付録A)。入るのを止めない(記録と比べるだけ)。

python3 -B step_sd_similar.py run     数えた後だけ。数えた結果が無ければ最初に止まる -> tables/step_sd_similar.csv と画面
python3 -B step_sd_similar.py test    手で数えた例
python3 -B step_sd_similar.py check   似ている相手の一覧が決まりを守るか・ただ新しい20個を作り直して一覧と同じか(勝ち負けは無い)
python3 -B step_sd_similar.py synth random|form|time   作り物の勝ち負け(乱数 / 形が似ると同じ結果 / 形と関係なく時期で決まる)

出す物(2 つの年を別々に。年は入る時刻で 2023-02-01 より前が 2022):
 (1) 表し方 4 つ: 20 個の平均の R で 3 つの組に分けた 下・中・上。でたらめ 200 回(種 20270120)の上 5% と、ただ新しい 20 個より、上−下 が大きいか。
 (2) 同じ分けを、似ている順 1〜5・6〜10・11〜20 番で。
 (3) 骨組み・勢いの % を 50 未満・50〜60・60〜70・70 以上に分け、今の場面と相手が「同じ結果(両方勝ち・両方負け)」だった割合・組の数・場面の数・差。
     横の「ただ新しい」は、その帯に相手がいる同じ今の場面だけを、帯の組の数と同じ重みで数える(追記 32)。前の「その年の全部の場面」の数も残す。帯ごとに「当てになる」とは書かない。
20 個に足りない場面・比べられない場面・終わっていない今の場面は数えない。
文に無くて AI が決めた所(仮): 境の値(50・60・70)ちょうどは上の帯。もうけ 0 の組は「同じ結果」に数えない。割合は組(今の場面×相手)の数で割る。
3 つの組の点(平均)は小数 9 桁に丸めてから分け、同じ点は種 20270120 のくじ順。上 5% = でたらめの差の 95% の値より大きい(step_cw_eval と同じ)。"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/side6/FIXE/sd")
TRADES, RESULT, OUT = TAB / "ROYAL1_TRADES.csv.gz", TAB / "ROYAL1_RESULT.json", TAB / "step_sd_similar.csv"
SIM, ENDS = TAB / "step_eb3_similar.csv.gz", TAB / "step_eb3_ends.csv.gz"
PINS = {}                                    # 一番下で入れる: 一覧の指紋(一覧が後で変わったら止まる)
METHODS = (("骨組み", "骨組み"), ("勢い", "勢い"), ("向き", "足ごとの向き"), ("言葉", "言葉"))
PCT_METHODS = ("骨組み", "勢い")
NOT_TRUSTED, BY_CHANCE = "似ている度合いは当てにならない", "2つの年とも、ただ新しい方より高い(帯 1 つが偶然にそうなる事は 4 回に 1 回ほどある)"
PCT = (("50未満", -1e9, 50), ("50〜60", 50, 60), ("60〜70", 60, 70), ("70以上", 70, 1e9))
RANKS = (("1〜5番", 0, 5), ("6〜10番", 5, 10), ("11〜20番", 10, 20))
YEARS, CUT = ("2022", "2023"), np.datetime64("2023-02-01T00:00")
SEED, REP, K = 20270120, 200, 20
H24 = np.timedelta64(24, "h")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stop_if(bad, message):
    if bad: raise SystemExit("出さない: " + message)


# ---------------- 一覧 ----------------
def load_lists():
    """勝ち負けは読まない。-> 場面(主の線)・時刻・終わった時刻・表し方ごとの (今の番号, 相手の番号[n,20], %[n,20])。"""
    for p, h in PINS.items(): stop_if(sha(p) != h, f"{p.name} が、このプログラムを作った後に変わっている")
    M = read(TAB / "step_dw7_main.csv.gz"); M = M[(M["形"] == "e2") & (M["組_合わせ"] == "主")]
    ids = M.id.values.astype(str); pos = {v: k for k, v in enumerate(ids)}
    S = read(SIM); stop_if(set(S.今のid) != set(ids), "似ている相手の一覧の場面が、今の主の線と違う")
    E = read(ENDS).set_index("id").終わった時刻; stop_if(set(E.index) != set(ids), "終わった時刻の表の場面が、今の主の線と違う")
    D = dict(ids=ids, pos=pos, M=M.set_index("id"), t=pd.to_datetime(M.入る時刻_utc).values.astype("datetime64[m]"),
             end=pd.to_datetime(E.reindex(ids).replace("", None)).values.astype("datetime64[m]"), top={}, usable={})
    D["day"] = D["t"].astype("datetime64[D]").astype(np.int64)
    for key, name in METHODS + (("新しい", "ただ新しい"),):
        g = S[S.表し方 == name]
        use = np.ones(len(ids), bool); use[[pos[i] for i in g.今のid[g.足りない == "比べられない"]]] = False; D["usable"][key] = use
        g = g[(g.足りない == "") & (g.相手の数.astype(int) == K)]
        g = g.assign(a=g.今のid.map(pos), n=g.順番.astype(int)).sort_values(["a", "n"])
        stop_if(len(g) % K or (g.n.values.reshape(-1, K) != np.arange(1, K + 1)).any(), f"{name}: 順番が 1〜20 でない")
        scene = g.a.values.reshape(-1, K)[:, 0]; top = g.相手のid.map(pos).values.reshape(-1, K).astype(int)
        pct = None if key == "新しい" else g.似ている度合い.astype(float).values.reshape(-1, K)
        D["top"][key] = (scene, top, pct)
    return D


def pool(D, use, j, end=None):
    end = D["end"] if end is None else end
    return use & (D["t"] <= D["t"][j] - H24) & ~np.isnat(end) & (end <= D["t"][j])


def newest(D, use, j):
    """ただ新しい: 使える相手を新しい順に、日ごとに 1 つ、20 日。同じ時刻は id の順。"""
    k = np.flatnonzero(pool(D, use, j)); k = k[np.lexsort((D["ids"][k], -D["t"][k].astype(np.int64)))]
    _u, first = np.unique(D["day"][k], return_index=True)
    return k[np.sort(first)][:K]


def check():
    D = load_lists()
    for key, (scene, top, _p) in D["top"].items():
        bad = sum((~pool(D, D["usable"][key], j)[row]).sum() for j, row in zip(scene, top))
        dup = sum(len(set(D["day"][row])) != K for row in top)
        print(f"{key}: 数える場面 {len(scene)}  決まりを破る相手 {int(bad)}  同じ日が 2 つある場面 {dup}")
        stop_if(bad or dup, "一覧が決まりを守っていない")
    scene, top, _p = D["top"]["新しい"]
    dif = sum(list(newest(D, D["usable"]["新しい"], j)) != list(row) for j, row in zip(scene, top))
    print(f"ただ新しい20個を作り直して、一覧と違う場面 {dif} / {len(scene)}")
    stop_if(dif, "ただ新しい 20 個が、作り直した物と違う")


# ---------------- 数える ----------------
def random_sets(D, key, cw):
    """でたらめ: 使える相手から 20 日分を 200 回。終わった時刻だけで決まる(結果を使わない)。"""
    scene = D["top"][key][0]; g = np.random.default_rng(SEED); out = np.empty((REP, len(scene), K), np.int32)
    for r, j in enumerate(scene):
        k = np.flatnonzero(pool(D, D["usable"][key], j)); out[:, r] = k[cw.random20(g, D["day"][k], REP)]
    return out


def year_of(t): return np.where(t < CUT, YEARS[0], YEARS[1])


def same_share(R, scene, partner, mask):
    """R = 場面ごとの結果(nan = まだ)。scene[n]・partner[n,20]・mask[n,20](数える組)。-> (組の数, 同じ結果の割合か None)"""
    a = np.sign(R[scene])[:, None]; b = np.sign(R[partner])
    m = mask & ~np.isnan(a) & ~np.isnan(b); n = int(m.sum())
    return n, (float(((a == b) & (a != 0))[m].mean()) if n else None)


def same_weighted(R, scene, partner, weight):
    """weight[n] = 場面ごとの重み。場面ごとに「同じ結果だった相手の割合」を出して、重みで平均する。重み 0 の場面は数えない。-> 割合か None"""
    a = np.sign(R[scene])[:, None]; b = np.sign(R[partner]); m = ~np.isnan(a) & ~np.isnan(b)
    use = weight > 0; stop_if((use & (m.sum(1) == 0)).any(), "帯に相手がいる場面なのに、ただ新しい相手がいない")
    if not use.any(): return None
    share = ((a == b) & (a != 0) & m).sum(1)[use] / m.sum(1)[use]
    return float((share * weight[use]).sum() / weight[use].sum())


def pct_table(D, R):
    yr = year_of(D["t"]); out = []
    ns, np_, _x = D["top"]["新しい"]
    for key, name in METHODS:
        if key not in PCT_METHODS: continue
        scene, top, pct = D["top"][key]
        new_rows = {j: row for j, row in zip(ns, np_)}; nt = np.array([new_rows[j] for j in scene])      # 同じ今の場面で並べる
        for band, lo, hi in PCT:
            row = dict(表し方=name, 帯=band); higher = []
            for y in YEARS:
                w = yr[scene] == y; mask = (pct[w] >= lo) & (pct[w] < hi)
                n, s = same_share(R, scene[w], top[w], mask)
                weight = (mask & ~np.isnan(R[scene[w]])[:, None] & ~np.isnan(R[top[w]])).sum(1)
                new = same_weighted(R, scene[w], nt[w], weight)
                na, all_ = same_share(R, scene[w], nt[w], np.ones(nt[w].shape, bool))
                row.update({f"{y}_組の数": n, f"{y}_場面の数": int((weight > 0).sum()), f"{y}_同じ割合": s, f"{y}_ただ新しいの割合": new, f"{y}_差": None if s is None or new is None else s - new,
                            f"{y}_ただ新しい全部の場面の組の数": na, f"{y}_ただ新しい全部の場面の割合": all_})
                higher.append(s is not None and new is not None and s > new + 1e-12)
            row["注"] = BY_CHANCE if all(higher) else NOT_TRUSTED if all(row[f"{y}_組の数"] for y in YEARS) else NOT_TRUSTED + "(組が無い年がある)"
            out.append(row)
    return out


def groups(D, R, rnd, cw):
    yr = year_of(D["t"]); out = {}; r9 = lambda v: np.round(v, 9)      # 末尾の誤差で同じ点の並びが決まらないように
    ns, np_, _x = D["top"]["新しい"]; new_rows = {j: row for j, row in zip(ns, np_)}
    for key, name in METHODS:
        scene, top, _p = D["top"][key]; nt = np.array([new_rows[j] for j in scene])
        o = {}
        for y in YEARS:
            w = ~np.isnan(R[scene]) & (yr[scene] == y); n = int(w.sum())
            if n < 3: o[y] = None; continue
            val = R[scene[w]]; tie = np.random.default_rng(SEED).random(n)
            # 相手は、今の場面の入る時刻より前に終わった物だけなので、必ず結果がある
            tr = R[top[w]]; rr = R[rnd[key][:, w]]; nr = R[nt[w]]
            stop_if(np.isnan(tr).any() or np.isnan(rr).any() or np.isnan(nr).any(), "終わっているはずの相手に結果が無い(一覧と数えた表が合わない)")
            low, mid, up = cw.split(r9(tr.mean(1)), val, tie); rl, _m, ru = cw.split(r9(rr.mean(2)), val, tie); nl, _m2, nu = cw.split(r9(nr.mean(1)), val, tie)
            d, q, dn = float(up - low), float(np.quantile(ru - rl, .95)), float(nu - nl)
            ranks = {b: tuple(float(v) for v in cw.split(r9(tr[:, a:z].mean(1)), val, tie)) for b, a, z in RANKS}
            o[y] = dict(場面=n, 下=float(low), 中=float(mid), 上=float(up), 差=d, でたらめ上5=q, でたらめが同じ以上=int((ru - rl >= d).sum()), ただ新しいの差=dn, ok=bool(d > 0 and d > q and d > dn), 順位=ranks)
        o["効く"] = all(o[y] and o[y]["ok"] for y in YEARS)
        out[name] = o
    return out


def show(g, p):
    n_ok = sum(o["効く"] for o in g.values())
    for name, o in g.items():
        print(f"■ {name}: {('効く' + ('(1つだけなので、たまたまかもしれない)' if n_ok == 1 else '')) if o['効く'] else 'まだ言えない'}")
        for y in YEARS:
            v = o[y]
            if not v: print(f"  {y}: 場面が足りない"); continue
            print(f"  {y}: {v['場面']}場面 下{v['下']:+.2f} 中{v['中']:+.2f} 上{v['上']:+.2f} 上−下{v['差']:+.2f}(でたらめ上5% {v['でたらめ上5']:+.2f}・200回中{v['でたらめが同じ以上']}回が同じ以上、ただ新しい {v['ただ新しいの差']:+.2f})")
            print("        順位 下/中/上: " + "  ".join(f"{k} {a:+.2f}/{b:+.2f}/{c:+.2f}" for k, (a, b, c) in v["順位"].items()))
    f = lambda v: "-" if v is None else f"{100 * v:.1f}%"
    d = lambda v: "-" if v is None else f"{100 * v:+.1f}"
    print("■ % の帯: 今の場面と相手が同じ結果だった割合(ただ新しい = 同じ今の場面・帯の組の数と同じ重み)")
    for r in p:
        print(f"  {r['表し方']} {r['帯']}: " + " / ".join(f"{y} {f(r[y + '_同じ割合'])}(ただ新しい {f(r[y + '_ただ新しいの割合'])}、差 {d(r[y + '_差'])}、組{r[y + '_組の数']}・場面{r[y + '_場面の数']}。全部の場面の ただ新しい {f(r[y + '_ただ新しい全部の場面の割合'])})" for y in YEARS) + f" -> {r['注']}")


def flat(g, p):
    rows = [dict(表="帯", **r) for r in p]
    for name, o in g.items():
        for y in YEARS:
            v = o[y]
            if v: rows.append(dict({k: x for k, x in v.items() if k != "順位"}, 表="3つの組", 表し方=name, 年=y, 効く=o["効く"], **{f"{k}_{n}": x for k, t in v["順位"].items() for n, x in zip(("下", "中", "上"), t)}))
    return pd.DataFrame(rows)


# ---------------- 本物 ----------------
def results_R(D, T):
    """数えた 1 回 1 行の表 -> 場面の順の R(損切り幅の何倍。まだ = nan)と、出た足が閉じた時刻。"""
    stop_if(T.id.duplicated().any(), "数えた表に同じ回が 2 行ある")
    q = T.set_index("id"); stop_if(set(D["ids"]) - set(q.index), "主の線で、数えた表に無い場面がある"); q = q.loc[D["ids"]]
    stop_if((q.組 != "主").any(), "主の線なのに、数えた表で主でない回がある")
    sg = np.where(q.向き == "買い", 1.0, -1.0); inn, st, out = (pd.to_numeric(q[c].replace("", None)).values.astype(float) for c in ("入る値段", "損切り", "出た値段"))
    R = sg * (out - inn) / (sg * (inn - st))
    end = (pd.to_datetime(q.出た時刻.replace("", None)) + pd.Timedelta("1min")).values.astype("datetime64[m]")
    stop_if((np.isnan(R) != np.isnat(end)).any(), "出た値段と出た時刻の片方だけが空の回がある")
    return R, end


def stale(D, end):
    """終わった時刻の表(一覧を作った時の物)と数えた表が違う場面のうち、相手に使える・使えないが入れ替わる物の id。"""
    same = (D["end"] == end) | (np.isnat(D["end"]) & np.isnat(end)); bad = []
    for k in np.flatnonzero(~same):
        later = D["t"] >= D["t"][k] + H24
        a = later & (D["end"][k] <= D["t"]); b = later & (end[k] <= D["t"])          # NaT との比べは False
        if (a != b).any(): bad.append(str(D["ids"][k]))
    return [str(x) for x in D["ids"][~same]], bad


def gates():
    """royal_count と同じ門。「もう数えてある」の止めだけは、数えた後に出す道具なので入れない。1 つでも通らなければ止まる。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate; study_gate.require(HERE.parent / "oudo1")
    import conditions_gate; conditions_gate.require(HERE)
    import table_gate; import looked_gate
    RC = _load("sd_rc", "royal_count.py"); table_gate.require(HERE, RC.TABLE, RC.must()); M = RC.read(RC.MAIN); RC.same_rows(RC.read(RC.TABLE), M)
    looked_gate.require(HERE, RC.scenes(M) + list(M.id[(M["形"] == "c") & (M["2倍以上"] == "○")]) + list(RC.PLUS_IDS))
    RC.sealed(M, RC.scenes(M))
    f = json.loads(RESULT.read_text(encoding="utf-8"))["指紋"]
    stop_if(sha(TRADES) != f["ROYAL1_TRADES.csv.gz"] or sha(RC.MAIN) != f["step_dw7_main.csv.gz"], "1 回ずつの結果か場面の表が、数えた時と違う")


def run():
    stop_if(not (TRADES.exists() and RESULT.exists()), "数えた結果(ROYAL1_TRADES.csv.gz・ROYAL1_RESULT.json)がまだ無い")
    gates(); stop_if(OUT.exists(), f"もう出してある {OUT.name}")
    D = load_lists(); R, end = results_R(D, read(TRADES))
    differ, bad = stale(D, end); print(f"終わった時刻が一覧の時と違う場面 {len(differ)} {differ[:5]}")
    stop_if(bad, f"相手に使える・使えないが変わる場面がある。一覧(step_eb3)を作り直す {bad[:5]}")
    D["end"] = end; cw = _load("sd_cw", "step_cw_eval.py")
    rnd = {key: random_sets(D, key, cw) for key, _n in METHODS}
    g, p = groups(D, R, rnd, cw), pct_table(D, R); show(g, p)
    OUT.write_text("# 実験。観測専用。手順SD。作り方 code/step_sd_similar.py\n" + flat(g, p).to_csv(index=False), encoding="utf-8")
    print("出した所", OUT)


# ---------------- 作り物 ----------------
def synth(kind, seeds=20):
    """本物の勝ち負けは読まない。勝ち +2.5 倍、負け -1 倍の作り物。"""
    D = load_lists(); cw = _load("sd_cw", "step_cw_eval.py"); n = len(D["ids"])
    make = lambda p, s: np.where(np.random.default_rng(s).random(n) < p, 2.5, -1.0)
    rnd = {key: random_sets(D, key, cw) for key, _n in METHODS}
    names = [nm for k, nm in METHODS]
    if kind == "form":                      # 形の数が上の 3 割は 9 割勝ち、ほかは 5 分勝ち
        EB = _load("sd_eb2", "step_eb2.py"); EB.WORK = WORK; WORK.mkdir(parents=True, exist_ok=True)
        _cs, S = EB.finder(); order = [S.pos[i] for i in D["ids"]]; sig = cw.signals(S)
        for key in PCT_METHODS:
            s = sig[key][order]; tot = {}; eff = 0
            for k in range(seeds):
                R = make(np.where(s > .7, .9, .05), 2000 + k); p = pct_table(D, R)
                for r in p:
                    if r["表し方"] == key: tot[r["帯"]] = tot.get(r["帯"], 0) + r["注"].startswith("2つ")
                g = groups(D, R, rnd, cw); eff += g[key]["効く"]
                if k == 0: print(f"--- 作り物: {key}の形で勝ち負けを決めた 1 回"); show(g, p)
            print(f"=== {key}で決めた作り物 {seeds} 回: {key}が「効く」 {eff}、帯が「2つの年とも高い」 {tot}")
        return
    hit = {}; eff = {m: 0 for m in names}; anyeff = 0; diff = {}
    for k in range(seeds):
        if kind == "random":
            R = make(.3, 1000 + k)
        else:                               # 4 週ごとに勝つ割合が 5% か 80%(形は関係ない)
            block = (D["day"] // 28 - (D["day"] // 28).min()).astype(int)
            R = make(np.where(np.random.default_rng(500 + k).random(block.max() + 1) < .4, .8, .05)[block], 3000 + k)
        g, p = groups(D, R, rnd, cw), pct_table(D, R)
        for m in names: eff[m] += g[m]["効く"]
        anyeff += any(g[m]["効く"] for m in names)
        for r in p:
            key = (r["表し方"], r["帯"]); hit[key] = hit.get(key, 0) + r["注"].startswith("2つ")
            for y in YEARS:
                if r[y + "_組の数"]: diff.setdefault(key, []).append(r[y + "_差"])
        if k == 0: print(f"--- 作り物({kind})の 1 回"); show(g, p)
    print(f"=== 作り物 {kind} {seeds} 回: 「効く」になった回 {eff}、どれか1つでも {anyeff}")
    print("帯が「2つの年とも、ただ新しい方より高い」になった回 / 割合の差(帯−ただ新しい)の平均・最小・最大(ポイント)")
    for key, h in hit.items():
        v = 100 * np.array(diff.get(key, [np.nan])); print(f"  {key}: {h}/{seeds}  {v.mean():+.1f} {v.min():+.1f} {v.max():+.1f}")


# ---------------- 手で数えた例 ----------------
def test():
    nan = np.nan
    R = np.array([2.5, -1, nan, 2.5, -1, 0.0, 2.5])
    scene = np.array([0, 1, 2]); partner = np.array([[3, 4, 5, 6], [3, 4, 5, 6], [3, 4, 5, 6]]); pct = np.array([[49.99, 50, 60, 70]] * 3)
    every = np.ones((3, 4), bool)
    # 今0(勝ち): 相手 勝・負・0・勝 → 同じ 2/4。今1(負け): 同じ 1/4。今2 はまだ → 数えない。
    assert same_share(R, scene, partner, every) == (8, 3 / 8)
    got = [same_share(R, scene, partner, (pct >= lo) & (pct < hi)) for _b, lo, hi in PCT]
    assert got == [(2, .5), (2, .5), (2, 0.0), (2, .5)], got          # 50・60・70 ちょうどは上の帯。0 は同じに数えない
    assert same_share(R, scene, partner, np.zeros((3, 4), bool)) == (0, None)
    # 数えた表の読み方
    t = np.array(["2022-03-01T10:00", "2022-03-03T10:00", "2022-03-05T10:00"], "datetime64[m]")
    D = dict(ids=np.array(["a", "b", "c"]), t=t, end=np.array(["2022-03-01T12:00", "2022-03-03T12:00", "NaT"], "datetime64[m]"))
    T = pd.DataFrame(dict(id=["a", "b", "c"], 組="主", 向き=["買い", "売り", "買い"], 入る値段=["100.00", "100.00", "100.00"], 損切り=["99.90", "100.10", "99.90"],
                          出た値段=["100.25", "100.10", ""], 出た時刻=["2022-03-01T11:59", "2022-03-03T11:59", ""]))
    r, end = results_R(D, T)
    assert np.allclose(r[:2], [2.5, -1]) and np.isnan(r[2]) and stale(D, end) == ([], [])
    end2 = end.copy(); end2[0] += np.timedelta64(30, "m"); assert stale(D, end2) == (["a"], [])          # 次の場面より前なので変わらない
    end2[0] = np.datetime64("2022-03-04T00:00"); assert stale(D, end2) == (["a"], ["a"])                  # b の相手に使えなくなる
    test_pool(); test_pct(); test_groups()
    print("手で数えた例: 合う")


def test_pool():
    """相手に使える物と、ただ新しい順。"""
    T = lambda *v: np.array(v, "datetime64[m]")
    # 0 = 今。1 = ちょうど 24 時間前。2 = 23 時間 59 分前(だめ)。3・4 = 同じ日(新しい 4 を取る)。5 = 今より後に終わった。6 = 終わっていない。7 = もっと古い日
    D = dict(ids=np.array([f"p{k}" for k in range(8)]),
             t=T("2022-03-10T12:00", "2022-03-09T12:00", "2022-03-09T12:01", "2022-03-07T08:00", "2022-03-07T09:00", "2022-03-04T00:00", "2022-03-03T00:00", "2022-03-01T00:00"),
             end=T("NaT", "2022-03-09T13:00", "2022-03-09T13:00", "2022-03-07T10:00", "2022-03-10T12:00", "2022-03-10T12:01", "NaT", "2022-03-02T00:00"))
    D["day"] = D["t"].astype("datetime64[D]").astype(np.int64); use = np.ones(8, bool)
    assert np.flatnonzero(pool(D, use, 0)).tolist() == [1, 3, 4, 7]
    assert newest(D, use, 0).tolist() == [1, 4, 7]


def test_pct():
    """帯の表(相手は 4 個)。場面 0〜5、6 = 勝ち・7 = 負け・8 = もうけ 0 の相手。場面 3 は 2023-01-15(2022 の年)でもうけ 0。"""
    W, L, Z = 6, 7, 8
    R = np.array([2.5, -1, 2.5, 0, 2.5, -1, 2.5, -1, 0.0])
    t = np.array(["2022-03-01", "2022-04-01", "2022-05-01", "2023-01-15", "2023-03-01", "2023-04-01", "2022-02-11", "2022-02-12", "2022-02-13"], "datetime64[m]")
    scene = np.arange(6)
    top = np.array([[W, W, W, L], [W, L, L, L], [L, L, L, L], [Z, Z, Z, W], [W, W, L, L], [L, L, L, W]])
    pct = np.array([[55, 55, 55, 65], [55, 80, 80, 80], [10, 10, 10, 10], [50, 60, 70, 49.99], [55, 55, 55, 55], [55, 55, 55, 55.]])
    new = np.array([[W, L, L, L], [L, L, L, W], [L, L, L, L], [W, W, W, W], [W, L, L, L], [W, W, L, L]])
    D = dict(t=t, top={"骨組み": (scene, top, pct), "勢い": (scene, top, pct), "新しい": (scene, new, None)})
    p = {(r["表し方"], r["帯"]): r for r in pct_table(D, R)}
    def is_(r, y, n, m, s, new_, all_):
        got = [r[f"{y}_{k}"] for k in ("組の数", "場面の数", "同じ割合", "ただ新しいの割合", "ただ新しい全部の場面の割合")]
        assert got[:2] == [n, m] and all((a is None and b is None) or abs(a - b) < 1e-9 for a, b in zip(got[2:], (s, new_, all_))), (r["帯"], y, got)
        assert s is None or abs(r[f"{y}_差"] - (s - new_)) < 1e-9
    r = p["骨組み", "50〜60"]      # 2022: 場面0の3組(全部同じ)+場面1の1組(違う)+場面3の1組(0 は同じに数えない)
    is_(r, "2022", 5, 3, 3 / 5, (3 * .25 + 1 * .75 + 1 * 0) / 5, (.25 + .75 + 0 + 0) / 4)
    is_(r, "2023", 8, 2, 5 / 8, (4 * .25 + 4 * .5) / 8, 3 / 8)
    assert r["注"] == BY_CHANCE
    r = p["骨組み", "70以上"]
    is_(r, "2022", 4, 2, 3 / 4, (3 * .75 + 1 * 0) / 4, .25); is_(r, "2023", 0, 0, None, None, 3 / 8)
    assert r["注"] == NOT_TRUSTED + "(組が無い年がある)" and p["勢い", "60〜70"]["2022_組の数"] == 2 and p["勢い", "50未満"]["2022_組の数"] == 5
    flip = R.copy(); flip[[4, 5]] = flip[[5, 4]]      # 2023 の今の勝ち負けを入れ替えると、2023 は ただ新しいより高くない
    assert {(x["表し方"], x["帯"]): x["注"] for x in pct_table(D, flip)}["骨組み", "50〜60"] == NOT_TRUSTED
    assert all("当てになる" not in x["注"] for x in p.values())


def test_groups():
    """3 つの組。年ごとに 3 場面(2022 の 1 つは 2023-01-15)。相手は 20 個とも同じ番号(平均 = その結果)。"""
    cw = _load("sd_cw_t", "step_cw_eval.py")
    lo, mid, hi = 6, 7, 8
    R = np.array([-1, 0, 2.0, -1, 0, 2.0, -1, 0.5, 2.5])
    t = np.array(["2022-03-01", "2022-04-01", "2023-01-15", "2023-03-01", "2023-04-01", "2023-05-01", "2022-02-11", "2022-02-12", "2022-02-13"], "datetime64[m]")
    scene = np.arange(6)
    rows = lambda *v: np.repeat(np.array(v * 2)[:, None], K, 1)
    same, rev = rows(lo, mid, hi), rows(hi, mid, lo)
    def run_(new, rnd):
        D = dict(t=t, top={key: (scene, new if key == "新しい" else same, None) for key, _n in METHODS + (("新しい", ""),)})
        return groups(D, R, {key: np.repeat(rnd[None], 5, 0) for key, _n in METHODS}, cw)["骨組み"]
    g = run_(rev, rev)
    for y in YEARS:
        v = g[y]; assert (v["場面"], v["下"], v["中"], v["上"], v["差"], v["でたらめ上5"], v["ただ新しいの差"], v["ok"]) == (3, -1, 0, 2, 3, -3, -3, True), (y, v)
        assert v["順位"]["1〜5番"] == (-1, 0, 2)
    assert g["効く"]
    assert not run_(same, rev)["効く"]      # ただ新しい 20 個でも同じだけ分かれる → 効くと言わない
    assert not run_(rev, same)["効く"]      # でたらめでも同じだけ分かれる → 効くと言わない
    # 小数の末尾の違いしか無い点は、同じ点(くじ順)にする
    R2 = R.copy(); R2[[6, 7, 8]] = 0.1 + 0.2, 0.3, 0.3; R3 = R2.copy(); R3[6] = 0.3
    assert (0.1 + 0.2) != 0.3
    def low_up(r):
        D = dict(t=t, top={key: (scene, same, None) for key, _n in METHODS + (("新しい", ""),)})
        return [(v["下"], v["上"]) for v in (groups(D, r, {key: same[None] for key, _n in METHODS}, cw)["骨組み"][y] for y in YEARS)]
    assert low_up(R2) == low_up(R3)


PINS.update({SIM: "9f1d99f99cf7f46267c6c5471891f05b350792cb62225222a1eb7fde06ec92b1", ENDS: "49a77592f47c8b8f766e86b9e8a70c5788cd14a04363db75881943433021f452"})

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["synth"] and a[1:2] and a[1] in ("random", "form", "time"): synth(a[1], *map(int, a[2:3]))
    elif a in (["run"], ["test"], ["check"]): dict(run=run, test=test, check=check)[a[0]]()
    else: raise SystemExit(__doc__)
