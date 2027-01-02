"""手順FT:数える前に、決め方がどの大きさの効きを見つけられるかを作り物で測る。本物の勝ち負けは読まない。
使う本物:場面の id・入る時刻・入る値段・損切り・利確と、45 項目の今の ○×(step_ck_plan3 の元の列。無い行は step_ck_items)。
勝ち負けは乱数:勝つ割合 = 損切り幅 ÷(損切り幅 + 利確幅)。勝ち R = 利確幅÷損切り幅、負け R = −1。仕掛けは ○ の行の勝つ割合を (1+d) 倍(平均が d R 良くなる)。
週ごとのむら(AI の仮定):正規の隠れ値のうち 10% を週で共通にする。
使い方:python -B step_ft_power.py load / sim now|k|pool|count 0|1 / fig / check。損切りの絵の門 picture_gate は場面の絵ではないので呼ばない(割合の線だけ)。"""
import ast, sys, pickle, types
from pathlib import Path
import numpy as np, pandas as pd
from scipy import sparse
from scipy.stats import norm

V7 = Path(__file__).resolve().parents[1]; T = V7 / "tables"
SC = Path("/tmp/claude-0/s/297670254253/scratchpad/ft"); OUT = T / "step_ft_power.csv"
SIZES = [0, .10, .15, .20, .30, .40]; KS = [3, 5, 8]; RHO = .10
REPS = 400; REPS_K = 120; PERM = 300; BOOT = 200; SEED = 20270101
STOP4 = ["K03", "K05", "K06", "K08"]; RECORD = ["K59"]
MID = np.datetime64("2023-02-01")


def rd(n):
    p = T / (n + ".csv.gz"); p = p if p.exists() else T / (n + ".csv")
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).set_index("id")


def load():
    P = pd.read_csv(T / "step_ck_plan3.csv", comment="#", dtype=str, keep_default_na=False)
    use = ["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "組_合わせ"]
    M = pd.read_csv(T / "step_dw7_main.csv.gz", dtype=str, keep_default_na=False, comment="#", usecols=use).set_index("id")
    M = M[(M["組_合わせ"] == "主") & (M["入る時刻_utc"] < "2024-02-01")].sort_values("入る時刻_utc", kind="stable")
    old = rd("step_ck_items"); items = sorted(set(P["項目"][P["項目"].str.fullmatch(r"K\d\d")]))
    X = pd.DataFrame("", index=M.index, columns=items)
    for it in items:
        for r in P[(P["項目"] == it) & P["種類"].isin(["答え", "二段"])].to_dict("records"):
            ids = M.index[M["形"] == r["形"]]
            for n in r["元の表"].split("+"):
                n = "step_dw7_main" if n == "@土台" else n
                if not ((T / (n + ".csv.gz")).exists() or (T / (n + ".csv")).exists()): continue
                t = rd(n)
                if r["列"] not in t: continue
                k = ids.intersection(t.index); k = k[t.loc[k, r["列"]] != ""]; X.loc[k, it] = t.loc[k, r["列"]]
        miss = X.index[X[it] == ""]
        if len(miss) and it in old:
            k = miss.intersection(old.index); X.loc[k, it] = old.loc[k, it]
    e, s, g = (M[c].astype(float).values for c in ("入る値段", "損切り", "利確"))
    t = pd.to_datetime(M["入る時刻_utc"].str[:19]).values
    D = dict(items=items, O=(X.values == "○"), X=(X.values == "×"), rr=np.abs(g - e) / np.abs(e - s), t=t,
             day=np.unique(t.astype("datetime64[D]"), return_inverse=True)[1],
             week=np.unique((t.astype("datetime64[D]").astype(int) + 3) // 7, return_inverse=True)[1], y1=t < MID)
    pickle.dump(D, open(SC / "data.pkl", "wb"))
    y1 = D["y1"]; ok = testable(D)
    print("行", len(M), "1年目", int(y1.sum()), "2年目", int((~y1).sum()), "項目", len(items), "○×が両年30以上", len(ok), "週", D["week"].max() + 1)
    print("利確÷損切り 中央", round(float(np.median(D["rr"])), 2), "90%", round(float(np.quantile(D["rr"], .9)), 1), "最大", round(float(D["rr"].max()), 1))
    print("○の数の項目", len(count_items(D)), [items[j] for j in count_items(D)])


def data(): return pickle.load(open(SC / "data.pkl", "rb"))


def testable(D):
    return [j for j in range(len(D["items"])) if all((D[m][D["y1"] == v, j]).sum() >= 30 for m in "OX" for v in (True, False))]


def count_items(D):
    """止める条件・記録だけ・全部○(○でない行が無いか、×が1つも無い)を除く。"""
    return [j for j, it in enumerate(D["items"]) if it not in STOP4 + RECORD and D["X"][:, j].any() and D["O"][:, j].any()]


def latent(D, reps, week, seed):
    g = np.random.default_rng(seed); N = len(D["rr"]); e = g.standard_normal((reps, N))
    if week: e = np.sqrt(RHO) * g.standard_normal((reps, D["week"].max() + 1))[:, D["week"]] + np.sqrt(1 - RHO) * e
    return norm.cdf(e)                      # 一様。u < 勝つ割合 で勝ち


def outcome(D, u, lift):
    p = np.clip((1 + lift) / (1 + D["rr"]), 0, 1)
    return np.where(u < p, D["rr"], -1.0)


# ---------- 今の決め方(日を単位に選び直す p は、日でまとめた標準誤差の正規近似に置き換える。check で照らす) ----------
class Now:
    def __init__(s, D):
        s.D = D; N, K = D["O"].shape; Dn = D["day"].max() + 1
        Z = sparse.csr_matrix((np.ones(N), (np.arange(N), D["day"])), shape=(N, Dn)); s.parts = []
        for j in range(K):
            one = []
            for m in "OX":
                w = D[m][:, j].astype(float); A = sparse.diags(w) @ Z; one.append((w, A.T.tocsr(), np.asarray(A.sum(0)).ravel()))
            s.parts.append(one)
        s.n30 = np.zeros(K, bool); s.n30[testable(D)] = True

    def judge(s, R):
        """-> (reps×項目) 効いた(○の方が良い), 効いた(×の方が良い)"""
        D = s.D; reps = len(R); K = len(s.parts); p = np.ones((reps, K)); d = np.zeros((reps, K)); yd = np.zeros((2, reps, K)); have = np.zeros(K, bool)
        ys = [D["y1"], ~D["y1"]]
        for j, ((wo, Ao, no), (wx, Ax, nx)) in enumerate(s.parts):
            NO, NX = no.sum(), nx.sum()
            if not NO or not NX: continue
            have[j] = True; So = (Ao @ R.T).T; Sx = (Ax @ R.T).T; mo = So.sum(1) / NO; mx = Sx.sum(1) / NX; d[:, j] = mo - mx
            infl = (So - mo[:, None] * no) / NO - (Sx - mx[:, None] * nx) / NX
            se = np.sqrt((infl ** 2).sum(1)); p[:, j] = 2 * norm.sf(np.abs(d[:, j]) / np.maximum(se, 1e-12))
            for y, mask in enumerate(ys):
                a, b = wo * mask, wx * mask
                if a.sum() and b.sum(): yd[y, :, j] = R @ a / a.sum() - R @ b / b.sum()
        cols = np.where(have)[0]; q = p[:, cols]; m = len(cols); o = np.argsort(q, 1, kind="stable")
        adj = np.minimum(1, np.maximum.accumulate(np.take_along_axis(q, o, 1) * (m - np.arange(m)), 1))
        h = np.empty_like(q); np.put_along_axis(h, o, adj, 1); H = np.ones((reps, K)); H[:, cols] = h
        s.last_p, s.last_h = p, H
        won = (H < .05) & (yd[0] * yd[1] > 0) & s.n30[None, :]
        return won & (d > 0), won & (d < 0)


# ---------- (ア) 前の年で上から k 個 → 後の年だけで確かめる ----------
class Top:
    def __init__(s, D):
        s.D = D; s.ok = testable(D); y1 = D["y1"]; s.part = []
        for mask in (y1, ~y1):
            O = (D["O"][mask][:, s.ok]).astype(float); Xx = (D["X"][mask][:, s.ok]).astype(float)
            no, nx = O.sum(0), Xx.sum(0); W = O / no - Xx / nx; s.part.append((mask, W / np.sqrt(1 / no + 1 / nx)))
        g = np.random.default_rng(SEED + 7); w2 = D["week"][~y1]; blocks = [np.where(w2 == w)[0] for w in np.unique(w2)]
        s.perm = np.array([np.concatenate([blocks[i] for i in g.permutation(len(blocks))]) for _ in range(PERM)])

    def run(s, R):
        """-> {k: (reps×項目) 確かめで残った}"""
        out = {k: np.zeros((len(R), len(s.D["items"])), bool) for k in KS}
        (m1, W1), (m2, W2) = s.part
        for i, r in enumerate(R):
            a, b = r[m1], r[m2]; z1 = a @ W1 / a.std(); z2 = b @ W2 / b.std(); order = np.argsort(-z1, kind="stable")
            Zp = b[s.perm] @ W2[:, order[:max(KS)]] / b.std()
            for k in KS:
                crit = np.quantile(Zp[:, :k].max(1), .95)
                for c in order[:k]:
                    if z2[c] > crit: out[k][i, s.ok[c]] = True
        return out


# ---------- (イ) 2年まとめて、差と週をまとめた作り直しの90%の幅 ----------
class Pool:
    def __init__(s, D):
        s.D = D; g = np.random.default_rng(SEED + 11); nw = D["week"].max() + 1
        s.W = g.multinomial(nw, np.full(nw, 1 / nw), size=BOOT).astype(float)
        Z = np.zeros((len(D["rr"]), nw)); Z[np.arange(len(D["rr"])), D["week"]] = 1; s.Z = Z; s.ok = testable(D)
        s.n = [[(D[m][:, j].astype(float) @ Z) for m in "OX"] for j in range(Z.shape[0] and len(D["items"]))]

    def run(s, R, cols):
        """-> (reps×cols) 差, 幅の下, 幅の上"""
        D = s.D; res = np.zeros((3, len(R), len(cols)))
        for c, j in enumerate(cols):
            sums, tot = [], []
            for a, m in enumerate("OX"):
                S = (R * D[m][:, j]) @ s.Z; n = s.n[j][a]; sums.append(S @ s.W.T / (s.W @ n)); tot.append(S.sum(1) / n.sum())
            d = sums[0] - sums[1]; res[0, :, c] = tot[0] - tot[1]; res[1:, :, c] = np.quantile(d, [.05, .95], axis=1)
        return res


# ---------- ○の数の傾き ----------
def slope(D, R):
    """1回の平均R を ○の数 で見る傾き。-> (傾き, 週でまとめた両側p, 1年目, 2年目)"""
    n = D["O"][:, count_items(D)].sum(1).astype(float); x = n - n.mean(); b = R @ x / (x @ x)
    res = R - R.mean(1)[:, None] - b[:, None] * x
    Z = sparse.csr_matrix((np.ones(len(n)), (np.arange(len(n)), D["week"])))
    sc = (Z.T @ (res * x).T).T; se = np.sqrt((sc ** 2).sum(1)) / (x @ x)
    yy = []
    for mask in (D["y1"], ~D["y1"]):
        z = n[mask] - n[mask].mean(); yy.append(R[:, mask] @ z / (z @ z))
    return b, 2 * norm.sf(np.abs(b) / se), yy[0], yy[1]


def slope_hit(D, R):
    b, p, a, c = slope(D, R); return (p < .05) & (b > 0) & (a > 0) & (c > 0)


def five_sets(D, reps):
    g = np.random.default_rng(SEED + 5); pool = [j for j in count_items(D) if j in testable(D)]
    return np.array([g.choice(pool, 5, replace=False) for _ in range(reps)])


def sim(method, week):
    D = data(); ok = testable(D); rows = []; K = len(D["items"])
    reps = {"now": REPS, "k": REPS_K, "pool": 100, "count": 1000}[method]
    u = latent(D, reps, week, SEED + week); sets = five_sets(D, reps)
    obj = {"now": Now, "k": Top, "pool": Pool, "count": lambda d: None}[method](D)

    def add(plant, item, size, name, value): rows.append(dict(決め方=name, 週のむら=week, 仕掛け=plant, 項目=item, 大きさ=size, 値=round(float(value), 4), 回=reps))

    def five(size):
        lift = np.zeros((reps, len(D["rr"])))
        for i in range(reps): lift[i] = size * D["O"][:, sets[i]].sum(1)
        return outcome(D, u, lift)

    idx = np.arange(reps)[:, None]
    if method == "count":
        for d in SIZES:
            for j in ok: add("1項目", D["items"][j], d, "○の数の傾き", slope_hit(D, outcome(D, u, d * D["O"][:, j])).mean())
            add("5項目", "", d, "○の数の傾き", slope_hit(D, five(d)).mean())
        b, p, a, c = slope(D, outcome(D, u, np.zeros(len(D["rr"]))))
        add("無し", "", 0, "傾きの90%の幅の半分(R/○1つ)", np.quantile(np.abs(b), .90))
        pickle.dump(rows, open(SC / f"{method}{week}.pkl", "wb")); return
    # 仕掛け無し
    R0 = outcome(D, u, np.zeros(len(D["rr"])))
    if method == "now":
        a, b = obj.judge(R0); add("無し", "", 0, "今の決め方:1つでも効いた(どちら向きでも)", (a | b).any(1).mean())
        add("無し", "", 0, "今の決め方:1つでも○が良い", a.any(1).mean())
    elif method == "k":
        for k, h in obj.run(R0).items(): add("無し", "", 0, f"ア k={k}:1つでも残る", h.any(1).mean())
    else:
        res = obj.run(R0, ok); add("無し", "", 0, "イ:幅が0より上の項目の数(平均)", (res[1] > 0).sum(1).mean()); add("無し", "", 0, "イ:1つでも幅が0より上", (res[1] > 0).any(1).mean())
        for c, j in enumerate(ok): add("無し", D["items"][j], 0, "イ:90%の幅の半分(R)", np.median(res[2, :, c] - res[1, :, c]) / 2)
    for d in SIZES[1:]:
        if method == "pool":
            for j in ok:
                res = obj.run(outcome(D, u, d * D["O"][:, j]), [j]); add("1項目", D["items"][j], d, "イ(参考:幅が0より上)", (res[1, :, 0] > 0).mean())
        else:
            for j in ok:
                R = outcome(D, u, d * D["O"][:, j])
                if method == "now": add("1項目", D["items"][j], d, "今の決め方", obj.judge(R)[0][:, j].mean())
                else:
                    for k, h in obj.run(R).items(): add("1項目", D["items"][j], d, f"ア k={k}", h[:, j].mean())
        R = five(d)
        if method == "now":
            h = obj.judge(R)[0][idx, sets]; add("5項目", "", d, "今の決め方", h.any(1).mean()); add("5項目", "", d, "今の決め方:5つ中いくつ", h.sum(1).mean())
        elif method == "k":
            for k, hh in obj.run(R).items():
                h = hh[idx, sets]; add("5項目", "", d, f"ア k={k}", h.any(1).mean()); add("5項目", "", d, f"ア k={k}:5つ中いくつ", h.sum(1).mean())
        else:
            lo = np.array([obj.run(R[i:i + 1], list(sets[i]))[1, 0] for i in range(reps)]); add("5項目", "", d, "イ(参考:幅が0より上)", (lo > 0).any(1).mean())
        print(method, week, d, "済", flush=True)
    pickle.dump(rows, open(SC / f"{method}{week}.pkl", "wb"))


def check(n=12):
    """正規近似の今の決め方を、本物の step_ed_report.item_compare(日の選び直し1万回)と照らす。作り物の勝ち負けで。"""
    # step_ed_report は読み込むだけで study_gate が止める(本物の成績用の門)。作り物にしか使わないので、比べる関数の定義だけを取り出して実行する。
    D = data(); tree = ast.parse((V7 / "code" / "step_ed_report.py").read_text(encoding="utf-8"))
    names = {"item_compare", "holm", "basic"}; consts = {"VALUES", "START", "YEARS", "MIN_N", "BOOT", "SEED_BOOT", "DRAWS", "SEED_RAND"}
    body = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names) or (isinstance(n, ast.Assign) and {x.id for t in n.targets for x in ast.walk(t) if isinstance(x, ast.Name)} & consts)]
    ns = dict(np=np, pd=pd); exec(compile(ast.Module(body=body, type_ignores=[]), "step_ed_report", "exec"), ns); S = types.SimpleNamespace(**ns)
    now = Now(D); j0 = D["items"].index("K01"); u = latent(D, n, 1, SEED + 99); R = outcome(D, u, .4 * D["O"][:, j0]); a, b = now.judge(R); cols = D["items"]
    lab = np.where(D["O"], "○", np.where(D["X"], "×", "分からない"))
    pa = []; pb = []; agree = [0, 0]; adj = []
    for i in range(n):
        q = pd.DataFrame(lab, columns=cols); q["R"] = R[i]; q["t_in"] = pd.to_datetime(D["t"]); q["done"] = True; q["pips"] = R[i]
        res = S.item_compare(q, cols)["項目"]; real = {c for c in cols if res[c]["判断"] != "まだ分からない"}; mine = {cols[j] for j in np.where(a[i] | b[i])[0]}
        pr = now.last_p[i]; ph = now.last_h[i]
        for j, c in enumerate(cols):
            if res[c]["p"] is not None: pa.append(res[c]["p"]); pb.append(pr[j])
        adj.append((res["K01"]["Holm"], ph[j0])); agree[0] += "K01" in real; agree[1] += "K01" in mine
        print("試し", i, "本物", sorted(real), "近似", sorted(mine), "違い", sorted(real ^ mine), flush=True)
    d = np.array(pb) - np.array(pa); print("p の差 中央", round(float(np.median(np.abs(d))), 4), "最大", round(float(np.abs(d).max()), 4), "偏り", round(float(d.mean()), 4))
    print("K01 が効いた:本物", agree[0], "近似", agree[1], "/", n); print("K01 の Holm(本物, 近似)", [(round(a, 3), round(float(b), 3)) for a, b in adj])


def fig():
    rows = [r for f in sorted(SC.glob("*[01].pkl")) for r in pickle.load(open(f, "rb"))]
    X = pd.DataFrame(rows); X.to_csv(OUT, index=False)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAGothic"
    F, ax = plt.subplots(1, 2, figsize=(15, 6.6), sharey=True)
    lines = [("今の決め方", "今の決め方(Holm)", "#d62728", "o", "-"), ("ア k=3", "ア 上から3個→後の年", "#1f77b4", "s", "-"), ("ア k=5", "ア 上から5個→後の年", "#2ca02c", "^", "-"),
             ("ア k=8", "ア 上から8個→後の年", "#9467bd", "v", "-"), ("イ(参考:幅が0より上)", "イ 参考:90%の幅が0より上", "#7f7f7f", "x", ":"), ("○の数の傾き", "○の数の傾き", "#ff7f0e", "D", "-")]
    for a, plant, title in ((ax[0], "1項目", "1 つの項目だけに仕掛けた(項目の平均)"), (ax[1], "5項目", "5 項目に同じ大きさずつ仕掛けた(1 つでも見つかる)")):
        for key, label, col, mk, ls in lines:
            z = X[(X["決め方"] == key) & (X["仕掛け"] == plant) & (X["週のむら"] == 1)].groupby("大きさ")["値"].mean()
            if plant == "1項目" and key != "○の数の傾き": z.loc[0] = np.nan
            z = z.sort_index(); a.plot(z.index, 100 * z.values, marker=mk, color=col, ls=ls, label=label, lw=2)
        a.set_title(title, fontsize=13); a.set_xlabel("仕掛けの大きさ(○の回の平均が、損切り幅の何倍ぶん良くなるか)"); a.grid(alpha=.3); a.set_ylim(0, 102); a.set_xticks(SIZES)
    ax[0].set_ylabel("見つかる割合(%)"); ax[0].legend(fontsize=11, loc="upper left")
    F.suptitle("作り物の結果(勝ち負けは乱数。本物の勝ち負けは読んでいない)— 週ごとのむらあり・線と三角の主 1,693 回", fontsize=14)
    F.tight_layout(); d = V7.parents[1] / "docs/research/v7_scenes/step_ft"; n = 1; p = d / "FT_01.png"
    while p.exists(): n += 1; p = d / f"FT_01_v{n}.png"
    F.savefig(p, dpi=100); print(p)
    # 要約
    g = X[X["仕掛け"].isin(["1項目", "5項目"])].groupby(["週のむら", "仕掛け", "決め方", "大きさ"])["値"].mean().unstack()
    print(g.round(3).to_string()); print(X[(X["仕掛け"] == "無し") & (X["項目"] == "")][["決め方", "週のむら", "値"]].to_string(index=False))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sim": sim(sys.argv[2], int(sys.argv[3]))
    else: {"load": load, "check": check, "fig": fig}[cmd]()
