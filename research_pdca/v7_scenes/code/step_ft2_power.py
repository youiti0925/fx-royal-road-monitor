"""手順FT2:FT と同じ作り物(勝ち負けは乱数)で、組ごとの○の数の傾き・必要な○の数の選び方・○の割合を測る。本物の勝ち負けは読まない。先に step_ft_power.py load。"""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd

V7 = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ft", V7 / "code" / "step_ft_power.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
D = F.data(); N = len(D["rr"]); items = D["items"]; y1 = D["y1"]; CI = F.count_items(D); OK = F.testable(D)
core = pd.read_csv(V7.parent / "materials" / "CORE.csv", dtype=str, keep_default_na=False)
STEP = dict(zip(core.iloc[:, 0], core.iloc[:, 1])); TEXT = dict(zip(core.iloc[:, 0], core.iloc[:, 3]))
GR = {g: [j for j in CI if STEP[items[j]] == g] for g in sorted({STEP[items[j]] for j in CI}, key=int)}
COUNT = D["O"][:, CI].sum(1).astype(float)
RATIO = COUNT / np.maximum(1, COUNT + D["X"][:, CI].sum(1))
Z = F.sparse.csr_matrix((np.ones(N), (np.arange(N), D["week"])))
REPS = 1000; rows = []


def fit(R, n):
    """傾き、週でまとめた両側 p、両年とも正か"""
    x = n - n.mean(); b = R @ x / (x @ x); res = R - R.mean(1)[:, None] - b[:, None] * x
    se = np.sqrt((((Z.T @ (res * x).T).T) ** 2).sum(1)) / (x @ x)
    pos = np.ones(len(R), bool)
    for m in (y1, ~y1):
        z = n[m] - n[m].mean(); pos &= R[:, m] @ z > 0
    return b, 2 * F.norm.sf(np.abs(b) / np.maximum(se, 1e-12)), pos & (b > 0)


def groups(R):
    """-> (reps×組) 見つかった"""
    got = [fit(R, D["O"][:, js].sum(1).astype(float)) for js in GR.values()]
    p = np.stack([g[1] for g in got], 1); pos = np.stack([g[2] for g in got], 1); m = p.shape[1]
    o = np.argsort(p, 1, kind="stable"); adj = np.maximum.accumulate(np.take_along_axis(p, o, 1) * (m - np.arange(m)), 1)
    h = np.empty_like(p); np.put_along_axis(h, o, adj, 1); return (h < .05) & pos


def add(table, plant, size, method, value, extra=""):
    rows.append(dict(表=table, 仕掛け=plant, 大きさ=size, 決め方=method, 値=round(float(value), 4), 対象=extra))


u = F.latent(D, REPS, 1, F.SEED + 1); sets = F.five_sets(D, REPS); gi = {j: k for k, js in enumerate(GR.values()) for j in js}
member = np.array([[any(j in js for j in s) for js in GR.values()] for s in sets])
now = F.Now(D); NR = 400


def both(plant, size, R, targets, extra=""):
    """targets = (reps×組) 仕掛けのある組"""
    h = groups(R); add("力", plant, size, "組ごとの傾き(仕掛けた組が見つかる)", (h & targets).any(1).mean(), extra)
    add("力", plant, size, "組ごとの傾き(どれかの組)", h.any(1).mean(), extra)
    for name, n in (("全体の○の数", COUNT), ("全体の○の割合", RATIO)):
        _, p, pos = fit(R, n); add("力", plant, size, name, ((p < .05) & pos).mean(), extra)


R0 = F.outcome(D, u, np.zeros(N))
both("無し", 0, R0, np.ones((REPS, len(GR)), bool))
for k, (g, js) in enumerate(GR.items()):
    for d in (.05, .10, .20):
        R = F.outcome(D, u, d * D["O"][:, js].sum(1)); t = np.zeros((REPS, len(GR)), bool); t[:, k] = True
        both("a 組の全項目", d, R, t, f"組{g}({len(js)}項目)")
        a, b = now.judge(R[:NR]); add("力", "a 組の全項目", d, "今の決め方", a[:, js].any(1).mean(), f"組{g}({len(js)}項目)")
ft = pd.read_csv(V7 / "tables" / "step_ft_power.csv").fillna({"項目": ""})
one = [j for j in OK if j in CI]
for d in (.2, .3, .4):
    for j in one:
        t = np.zeros((REPS, len(GR)), bool); t[:, gi[j]] = True; both("b 1項目", d, F.outcome(D, u, d * D["O"][:, j]), t, items[j])
        v = ft[(ft["週のむら"] == 1) & (ft["決め方"] == "今の決め方") & (ft["仕掛け"] == "1項目") & (ft["項目"] == items[j]) & (ft["大きさ"] == d)]["値"].iloc[0]
        add("力", "b 1項目", d, "今の決め方", v, items[j])
idx = np.arange(NR)[:, None]
for d in (.10, .20):
    lift = d * np.stack([D["O"][:, s].sum(1) for s in sets]); R = F.outcome(D, u, lift)
    both("c ばらばら5項目", d, R, member)
    a, b = now.judge(R[:NR]); add("力", "c ばらばら5項目", d, "今の決め方", a[idx, sets[:NR]].any(1).mean())


# ---------- 必要な ○ の数 ----------
def choose_min(r, n):
    for k in range(int(n.max()) + 1):
        m = n >= k
        if m.sum() < 30: return None
        if r[m].mean() > 0: return k


def choose_line(r, n):
    """傾きが正で p<.05 の時だけ、直線が 0 を越える数"""
    x = n - n.mean(); b = r @ x / (x @ x); res = r - r.mean() - b * x; w = D["week"][y1]
    se = np.sqrt((np.bincount(w, res * x) ** 2).sum()) / (x @ x)
    if b <= 0 or 2 * F.norm.sf(b / se) >= .05: return None
    k = max(0, int(np.ceil(n.mean() - r.mean() / b)))
    return k if (n >= k).sum() >= 30 else None


n1, n2 = COUNT[y1], COUNT[~y1]
for base in (0.0, -.10):
    for plant, d in (("無し", 0), ("5項目", .2), ("5項目", .3)):
        lift = d * np.stack([D["O"][:, s].sum(1) for s in sets]) if d else np.zeros((REPS, N))
        shift = base - lift.mean(1, keepdims=True) if base else 0      # base が負の時は、全体の平均をその値にそろえる
        R = F.outcome(D, u, lift + shift)
        for name, fn in (("一番小さい数(平均>0・30回以上)", choose_min), ("傾きの直線が0を越える数", choose_line)):
            ks, v, diff, cnt = [], [], [], []
            for r in R:
                k = fn(r[y1], n1)
                if k is None: continue
                m = n2 >= k
                if not m.any(): continue
                ks.append(k); v.append(r[~y1][m].mean()); diff.append(v[-1] - r[~y1].mean()); cnt.append(m.sum())
            tag = f"全体の平均{base:+.2f}" if base else "全体の土台0"
            def put(what, val): add("必要な数", f"{plant} {tag}", d, f"{name}:{what}", val)
            put("選べた割合", len(ks) / REPS)
            if ks:
                for what, val in (("選んだ数 10%", np.quantile(ks, .1)), ("中央", np.median(ks)), ("90%", np.quantile(ks, .9)), ("後の年の回数 中央", np.median(cnt)),
                                  ("後の年の平均R", np.mean(v)), ("後の年が0より上の割合", np.mean(np.array(v) > 0)), ("後の年の全部との差R", np.mean(diff))): put(what, val)

T = pd.DataFrame(rows); T.to_csv(V7 / "tables" / "step_ft2_power.csv", index=False)

# ---------- 判定できない項目 ----------
out = []
for j, it in enumerate(items):
    if j in OK: continue
    c = {f"{s}{y}": int(D[s2][m, j].sum()) for s, s2 in (("○", "O"), ("×", "X")) for y, m in (("_1年目", y1), ("_2年目", ~y1))}
    short = [s for s in "○×" if min(c[s + "_1年目"], c[s + "_2年目"]) < 30]
    out.append(dict(項目=it, 段階=STEP.get(it, ""), 内容=TEXT.get(it, ""), 足りない側="と".join(short), **c, **{"○でも×でもない": int(N - sum(c.values()))}))
pd.DataFrame(out).to_csv(V7 / "tables" / "step_ft_notest.csv", index=False)

# ---------- 絵 ----------
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "IPAGothic"
fig, ax = plt.subplots(1, 3, figsize=(16, 6), sharey=True)
G = T[T["表"] == "力"]
for a, plant, title in zip(ax, ("a 組の全項目", "b 1項目", "c ばらばら5項目"), ("(a) 1 つの段階の全項目に仕掛けた", "(b) 1 項目だけ", "(c) ばらばらの 5 項目")):
    for m, label, col, mk in (("今の決め方", "今の決め方(項目ごと)", "#d62728", "o"), ("全体の○の数", "全体の○の数の傾き", "#ff7f0e", "D"),
                              ("全体の○の割合", "全体の○の割合の傾き", "#1f77b4", "s"), ("組ごとの傾き(仕掛けた組が見つかる)", "段階ごとの傾き(Holm)", "#2ca02c", "^")):
        z = G[(G["仕掛け"] == plant) & (G["決め方"] == m)].groupby("大きさ")["値"].mean(); a.plot(z.index, 100 * z.values, color=col, marker=mk, label=label, lw=2)
    a.set_title(title); a.set_xlabel("仕掛けの大きさ(1 回の損の何倍ぶん良くなるか)"); a.grid(alpha=.3); a.set_ylim(0, 102); a.set_xticks(sorted(G[G["仕掛け"] == plant]["大きさ"].unique()))
ax[0].set_ylabel("見つかる割合(%)"); ax[0].legend(loc="upper left")
fig.suptitle("作り物の結果(勝ち負けは乱数。本物の勝ち負けは読んでいない)— 週ごとのむらあり・主 1,693 回", fontsize=14); fig.tight_layout()
d = V7.parents[1] / "docs/research/v7_scenes/step_ft"; n = 1; p = d / "FT2_01.png"
while p.exists(): n += 1; p = d / f"FT2_01_v{n}.png"
fig.savefig(p, dpi=100); print(p)

print({g: [items[j] for j in js] for g, js in GR.items()})
print("○の数 線と三角 中央", np.median(COUNT[:]), "割合", np.round(np.quantile(RATIO, [.1, .5, .9]), 2), "相関", round(float(np.corrcoef(COUNT, RATIO)[0, 1]), 3))
print(G.groupby(["仕掛け", "決め方", "大きさ"])["値"].mean().unstack().round(3).to_string())
print(G[(G["仕掛け"] == "a 組の全項目") & (G["大きさ"] == .10) & G["決め方"].str.startswith(("組ごとの傾き(仕", "全体の○の数", "今"))].pivot(index="対象", columns="決め方", values="値").to_string())
q = T[T["表"] == "必要な数"].copy(); q[["選び方", "何"]] = q["決め方"].str.split(":", expand=True)
print(q.pivot_table(index=["選び方", "仕掛け", "大きさ"], columns="何", values="値").round(3).T.to_string())
print(pd.DataFrame(out)[["項目", "足りない側", "○_1年目", "○_2年目", "×_1年目", "×_2年目"]].to_string(index=False))
