"""実験。観測専用 / READY通知不可 / 売買未使用。手順 FQ:王道を 1 回数えた後に、18 個のヒント(H1〜H9・J1〜J9)を勝ち負けと突き合わせる道具。
決まりは HINT_PLAN.md「当たりの決め方」と HINT_PLAN_2.md の「約束事」。勝ち負けは、このファイルの中では作り物しか作らない。

使い方
  作り物で試す: python3 -B step_fq_hint_join.py --fake a|a2|b|b1|b2|c|c2   (絵は step_fq_pic.py)
  結果の表を付ける: python3 -B step_fq_hint_join.py --result 表.csv [--real --差 .. --混ぜ方 .. --日 .. --区切り ..]
  結果の表の列: id, pips, 損切り幅, 勝ち負け, 先に得(○=損切り幅と同じだけ先に得へ行った / × / 空=どちらもまだ)

計画に書いていなくて、仮に置いた所(本物では --real と一緒に 4 つを手で指定しないと動かない):
  --差     上下 = 3 等分の上の組と下の組の差 / 最良最悪 = 一番良い組と一番悪い組の差(H1 は言葉なので、どちらでも 4 組の一番良い−一番悪い)
  --混ぜ方 日の並び = 日ごとの結果のかたまりを、順番を混ぜて並べ直す / 同じ件数 = 件数が同じ日どうしで入れ替える
  --日     UTC / JST
  --区切り 前の年 = 後の 1 年も、前の 1 年の区切りの値を使う / 取り直し
"""
import argparse
import hashlib
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
MAIN = TAB / "step_dw7_main.csv.gz"
WAYS = (("step_hn_ways.csv.gz", "c013acd1a25eb053957f2d00ead544ee9a184b5b45e6545fa3df8d45d429109e", "H"),
        ("step_hj_ways2.csv.gz", "37a4bd8ac37ff4c241bdea1d03e328065c7bd34f5260419ac958c3b905035cf6", "J"))
COLS = [f"{p}{i}" for p in "HJ" for i in range(1, 10)]
CATEGORY = ("H1",)
SPLIT, START, END = "2023-02-01", "2022-02-11", "2024-02-01"
PERMS, LEVEL, SEED = 1000, 0.95, 20270101
DEFAULT = {"差": "上下", "混ぜ方": "同じ件数", "日": "UTC", "区切り": "前の年"}


def scenes():
    """ヒントの表の指紋を最初に照らし、主の場面に 18 個の値を付けて時刻順に返す。勝ち負けは読まない。"""
    for name, sha, _ in WAYS:
        if hashlib.sha256((TAB / name).read_bytes()).hexdigest() != sha: sys.exit(f"止まる: ヒントの表が固定した時と違う {name}")
    m = pd.read_csv(MAIN, comment="#", dtype=str, keep_default_na=False)
    m = m[(m["組_合わせ"] == "主") & (m["入る時刻_utc"] >= START) & (m["入る時刻_utc"] < END)][["id", "入る時刻_utc", "向き"]]
    n = len(m)
    for name, _, p in WAYS:
        t = pd.read_csv(TAB / name, dtype=str, keep_default_na=False)
        m = m.merge(t[["id", "入る時刻_utc", "向き"] + [f"{p}{i}" for i in range(1, 10)]], on="id", suffixes=("", "_w"), validate="1:1")
        if len(m) != n or (m["入る時刻_utc"].str[:16] != m["入る時刻_utc_w"].str[:16]).any() or (m["向き"] != m["向き_w"]).any():
            sys.exit(f"止まる: {name} の場面が主の表と合わない")
        m = m.drop(columns=["入る時刻_utc_w", "向き_w"])
    return m.sort_values(["入る時刻_utc", "id"]).reset_index(drop=True)


def cuts(v):
    """3 等分の区切り(低い組 <= c1、高い組 > c2)。同じ値は分けない。-> (c1, c2)"""
    u, k = np.unique(v[~np.isnan(v)], return_counts=True)
    if len(u) < 2: return (np.nan, np.nan)
    cum = np.cumsum(k)[:-1] / k.sum()
    i, j = int(np.argmin(np.abs(cum - 1 / 3))), int(np.argmin(np.abs(cum - 2 / 3)))
    return (u[i], u[j])


def groups(m, edges=None):
    """列ごとに組の番号(-1 = 分からない)と組の名前。数の列は 0 低い・1 中・2 高い。"""
    g, names, used = [], [], {}
    for c in COLS:
        if c in CATEGORY:
            cat = ["両方", "ドルだけ", "円だけ", "どちらも逆"]
            bad = set(m[c]) - set(cat) - {"分からない", ""}
            if bad: sys.exit(f"止まる: {c} に知らない言葉 {bad}")
            g.append(np.array([cat.index(x) if x in cat else -1 for x in m[c]])); names.append(cat); continue
        v = pd.to_numeric(m[c].replace({"分からない": ""}), errors="coerce").to_numpy(float)
        c1, c2 = edges[c] if edges else cuts(v); used[c] = (c1, c2)
        g.append(np.where(np.isnan(v), -1, np.where(v <= c1, 0, np.where(v > c2, 2, 1)))); names.append(["低い", "中", "高い"])
    return g, names, used


def indicator(g):
    G = np.zeros((len(g[0]), len(COLS) * 4))
    for a, x in enumerate(g):
        for k in range(4): G[:, a * 4 + k] = x == k
    return G


def stats(num, den, diff):
    """num・den = (回, 列*4)。-> 列ごとの差(回, 列)。大きさ(向きなし)。"""
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (num / den).reshape(len(num), len(COLS), 4)
    out = np.zeros((len(num), len(COLS)))
    for a, c in enumerate(COLS):
        x = r[:, a]
        if diff == "上下" and c not in CATEGORY: d = np.abs(x[:, 2] - x[:, 0])
        else:
            d = np.where(np.isnan(x), -np.inf, x).max(1) - np.where(np.isnan(x), np.inf, x).min(1)
        out[:, a] = np.where(np.isfinite(d), d, 0.0)
    return out


def perm_index(days, how, n_perm=PERMS, seed=SEED):
    """days = 時刻順の日の名前。-> (n_perm, n) の並べ替え。how = 日の並び / 同じ件数 / 1件ずつ(比べる用。計画の決まりではない)。"""
    rng = np.random.default_rng(seed); n = len(days)
    if how == "1件ずつ": return np.array([rng.permutation(n) for _ in range(n_perm)])
    _, first = np.unique(days, return_index=True); starts = np.sort(first)
    blocks = np.split(np.arange(n), starts[1:])
    if how == "日の並び": return np.array([np.concatenate([blocks[i] for i in rng.permutation(len(blocks))]) for _ in range(n_perm)])
    by = {}
    for b in blocks: by.setdefault(len(b), []).append(b)
    out = np.tile(np.arange(n), (n_perm, 1))
    for same in by.values():
        A = np.array(same)
        for k in range(n_perm): out[k, A.ravel()] = A[rng.permutation(len(A))].ravel()
    return out


class Half:
    """片方の年。G は固定で、結果 y(1/0/nan)だけ替えて何度も数える。"""
    def __init__(self, m, g, how, day, n_perm=PERMS):
        t = pd.to_datetime(m["入る時刻_utc"]) + pd.Timedelta(hours=9 if day == "JST" else 0)
        self.days = t.dt.strftime("%Y-%m-%d").to_numpy(); self.G = indicator(g); self.G32 = self.G.astype(np.float32); self._den = None; self.P = perm_index(self.days, how, n_perm) if how else None

    def rates(self, y):
        k = ~np.isnan(y)
        return np.where(k, y, 0) @ self.G, k.astype(float) @ self.G

    def obs(self, y, diff):
        num, den = self.rates(y); return stats(num[None], den[None], diff)[0], num.reshape(len(COLS), 4), den.reshape(len(COLS), 4)

    def line(self, y, diff):
        """でたらめに並べ替えた時の「18 個のうち一番良く見えた差」の 95%。"""
        k = ~np.isnan(y); num = np.where(k, y, 0).astype(np.float32).take(self.P) @ self.G32
        if not k.all(): den = k.astype(np.float32).take(self.P) @ self.G32
        else:
            if self._den is None: self._den = np.ones(self.P.shape, np.float32) @ self.G32     # 全部分かる時は、分母は毎回同じ
            den = self._den
        return float(np.quantile(stats(num.astype(float), den.astype(float), diff).max(1), LEVEL))


def sides(num, den, col, diff):
    """-> (良い側の組, 悪い側の組)。上下の時は上と下の 2 組から。"""
    ks = [0, 2] if (diff == "上下" and col not in CATEGORY) else [k for k in range(4) if den[k] > 0]
    ks = [k for k in ks if den[k] > 0]
    if len(ks) < 2: return None
    r = {k: num[k] / den[k] for k in ks}
    if max(r.values()) == min(r.values()): return ks[0], ks[-1]     # 同じ割合の時も、2 つの別の組を出す
    return max(ks, key=r.get), min(ks, key=r.get)


class Study:
    def __init__(self, rule, how=None, n_perm=PERMS):
        m = scenes(); self.m = m
        a, b = m[m["入る時刻_utc"] < SPLIT], m[m["入る時刻_utc"] >= SPLIT]
        g1, self.names, edges = groups(a)
        g2, _, _ = groups(b, edges if rule["区切り"] == "前の年" else None)
        self.edges, self.first, self.later, self.rule = edges, a.id.to_numpy(), b.id.to_numpy(), rule
        self.A = Half(a, g1, how or rule["混ぜ方"], rule["日"], n_perm); self.B = Half(b, g2, None, rule["日"])

    def run(self, y1, y2, diff=None):
        """前の 1 年で候補を決め、候補だけ後の 1 年で確かめる。-> (線, 行の一覧)。候補でない列の後の年は数えない。"""
        diff = diff or self.rule["差"]
        d, num, den = self.A.obs(y1, diff); line = self.A.line(y1, diff); rows = []
        if y2 is not None: _, num2, den2 = self.B.obs(y2, diff)
        for a, c in enumerate(COLS):
            s = sides(num[a], den[a], c, diff); cand = bool(s) and d[a] > line + 1e-12
            row = {"列": c, "差": d[a], "良い側": s, "num": num[a], "den": den[a], "候補": cand, "後の差": np.nan, "残る": False}
            if cand and y2 is not None and den2[a][s[0]] and den2[a][s[1]]:
                row["後の差"] = num2[a][s[0]] / den2[a][s[0]] - num2[a][s[1]] / den2[a][s[1]]
                row["残る"] = bool(row["後の差"] >= d[a] / 2 - 1e-12 and row["後の差"] > 0)
            rows.append(row)
        return line, rows


# ---------------- 作り物 ----------------
def fake_y(rng, n, boost=None, days=None, rho=0.0, unit="日"):
    """五分の結果。boost = (上げる場面, 何点)。rho > 0 = 同じ日(週)の場面が、その確率でその日の 1 つの結果をまねる。"""
    p = np.full(n, 0.5)
    if boost is not None: p[boost[0]] += boost[1]
    y = (rng.random(n) < p).astype(float)
    if rho:
        key = days if unit == "日" else pd.to_datetime(days).to_period("W").astype(str).to_numpy()
        _, ix = np.unique(key, return_inverse=True); common = (rng.random(ix.max() + 1) < 0.5).astype(float)
        y = np.where(rng.random(n) < rho, common[ix], y)
    return y


def best_group(g_col, col):
    return np.flatnonzero(g_col == (0 if col in CATEGORY else 2))


def fake_a(rows, n, combos):
    for diff, how in combos:
            S = Study(DEFAULT, how); rng = np.random.default_rng(1); hit = two = keep = 0; lines = []; per = np.zeros(len(COLS))
            for _ in range(n):
                line, r = S.run(fake_y(rng, len(S.first)), fake_y(rng, len(S.later)), diff); lines.append(line)
                k = sum(x["候補"] for x in r); hit += k > 0; two += k; keep += any(x["残る"] for x in r); per += [x["候補"] for x in r]
            rows.append({"試し": "a 仕掛け無し", "差の決め方": diff, "混ぜ方": how, "回数": n, "線の平均_点": 100 * np.mean(lines),
                         "線を越える物が出た割合": hit / n, "1回あたりの候補の数": two / n, "後の年まで残る物が出た割合": keep / n,
                         "一番よく線を越えた列": f"{COLS[int(per.argmax())]} {per.max() / n:.3f}"})
            print(rows[-1], flush=True)


def fake_b(rows, deltas, n, diff):
    S = Study(DEFAULT); g1 = [S.A.G[:, a * 4:a * 4 + 4] for a in range(len(COLS))]; g2 = [S.B.G[:, a * 4:a * 4 + 4] for a in range(len(COLS))]
    for delta in deltas:
        for a, c in enumerate(COLS):
            rng = np.random.default_rng([2, delta, a]); k = 0 if c in CATEGORY else 2
            b1, b2 = np.flatnonzero(g1[a][:, k]), np.flatnonzero(g2[a][:, k]); found = kept = 0
            for _ in range(n):
                _, r = S.run(fake_y(rng, len(S.first), (b1, delta / 100)), fake_y(rng, len(S.later), (b2, delta / 100)), diff)
                found += r[a]["候補"]; kept += r[a]["残る"]
            rows.append({"試し": "b 弱い仕掛け", "差の決め方": diff, "混ぜ方": S.rule["混ぜ方"], "回数": n, "仕掛けた列": c, "仕掛け_点": delta,
                         "上げた組の前の年の場面数": len(b1), "前の年で見つかる割合": found / n, "後の年まで残る割合": kept / n})
        x = [r for r in rows if r.get("仕掛け_点") == delta and r["差の決め方"] == diff]
        print(diff, delta, "点: 見つかる 平均", round(float(np.mean([r["前の年で見つかる割合"] for r in x])), 3), "残る", round(float(np.mean([r["後の年まで残る割合"] for r in x])), 3), flush=True)


def fake_c(rows, cases, n=200):
    for unit, rho in cases:
        for how in ("1件ずつ", "日の並び", "同じ件数"):
            S = Study(DEFAULT, how); rng = np.random.default_rng(3); hit = keep = 0; lines = []
            for _ in range(n):
                y1 = fake_y(rng, len(S.first), days=S.A.days, rho=rho, unit=unit); y2 = fake_y(rng, len(S.later), days=S.B.days, rho=rho, unit=unit)
                line, r = S.run(y1, y2, "上下"); lines.append(line); hit += any(x["候補"] for x in r); keep += any(x["残る"] for x in r)
            rows.append({"試し": f"c {unit}でまとまって勝つ(まねる割合 {rho})", "差の決め方": "上下", "混ぜ方": how, "回数": n, "線の平均_点": 100 * np.mean(lines),
                         "線を越える物が出た割合": hit / n, "後の年まで残る物が出た割合": keep / n})
            print(rows[-1], flush=True)


# ---------------- 結果の表を付ける ----------------
def is_real(path, cols):
    p = Path(path).resolve()
    return p.name.upper().startswith("ROYAL") or TAB in p.parents or bool({"理由", "出た値段", "出た時刻"} & set(cols))


def join(path, real, rule):
    if not Path(path).name.upper().startswith("ROYAL") and not Path(path).exists(): sys.exit(f"止まる: 表が無い {path}")
    if not real and (Path(path).resolve().name.upper().startswith("ROYAL") or TAB in Path(path).resolve().parents): sys.exit("止まる: 本物の結果の場所。--real を付けないと読まない")
    head = pd.read_csv(path, nrows=0, comment="#").columns
    if not real and is_real(path, head): sys.exit("止まる: 本物の結果の表に見える。--real を付けないと読まない")
    missing = {"id", "pips", "損切り幅", "勝ち負け", "先に得"} - set(head)
    if missing: sys.exit(f"止まる: 結果の表に列が無い {sorted(missing)}(「先に得」= 損切り幅と同じだけ先に得へ行ったか。利確・損切りの結果からは作れない)")
    if real: sys.exit("止まる: これは前の決め方(FQ)。本物は step_fq2.py")
    if real:
        sys.path.insert(0, str(ROOT / "scripts"))
        import study_gate, conditions_gate, looked_gate  # noqa: E401
        study_gate.require(FOLDER.parent / "oudo1"); conditions_gate.require(FOLDER)
        m = pd.read_csv(MAIN, comment="#", dtype=str)
        looked_gate.require(FOLDER, list(m.id[m["形"].isin(["e2", "c_cf"]) & m["組_合わせ"].isin(["主", "重ね"])]))
        if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
        out = TAB / "step_fq_hints_real.csv"
        if out.exists(): sys.exit(f"止まる: もう 1 回突き合わせてある {out}")
    S = Study(rule)
    t = pd.read_csv(path, dtype=str, keep_default_na=False, comment="#")
    if t.id.duplicated().any(): sys.exit("止まる: 結果の表に同じ id が 2 回ある")
    ids = set(S.m.id); lack = ids - set(t.id)
    if lack: sys.exit(f"止まる: 主の場面の結果が無い {len(lack)} 件 {sorted(lack)[:5]}")
    bad = set(t["先に得"]) - {"○", "×", ""}
    if bad: sys.exit(f"止まる: 先に得 に知らない値 {bad}")
    t = t.set_index("id"); y = t["先に得"].map({"○": 1.0, "×": 0.0, "": np.nan})
    line, r = S.run(y.loc[S.first].to_numpy(float), y.loc[S.later].to_numpy(float))
    rows = []
    for i, x in enumerate(r):
        s = x["良い側"]; row = {"列": x["列"], "まぐれの線_点": round(100 * line, 2), "差_点": round(100 * x["差"], 2), "候補": "○" if x["候補"] else "×"}
        g1 = S.A.G[:, i * 4:i * 4 + 4]
        for label, k in (("良い側", s[0] if s else None), ("悪い側", s[1] if s else None)):
            if k is None: continue
            q = t.loc[S.first[g1[:, k] == 1]]; n = int(x["den"][k])
            row |= {label: S.names[i][k], label + "_回": n, label + "_先に得": round(x["num"][k] / n, 4), label + "_五分との差_点": round(100 * (x["num"][k] / n - 0.5), 2),
                    label + "_勝ち(記録)": int((q["勝ち負け"] == "勝ち").sum()), label + "_pips平均(記録)": round(float(pd.to_numeric(q["pips"], errors="coerce").mean()), 2)}
        if x["候補"]: row |= {"後の年の差_点": round(100 * x["後の差"], 2), "残る": "○" if x["残る"] else "×"}
        rows.append(row)
    o = pd.DataFrame(rows); o["仮の決め方"] = " ".join(f"{k}={v}" for k, v in rule.items())
    if real: o.to_csv(TAB / "step_fq_hints_real.csv", index=False, encoding="utf-8")
    print(o.to_string(index=False)); print("前の年の区切り:", {k: (float(a), float(b)) for k, (a, b) in S.edges.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", choices=["a", "a2", "b", "b1", "b2", "c", "c2"]); ap.add_argument("--result"); ap.add_argument("--real", action="store_true")
    for k, v in (("差", ["上下", "最良最悪"]), ("混ぜ方", ["日の並び", "同じ件数"]), ("日", ["UTC", "JST"]), ("区切り", ["前の年", "取り直し"])):
        ap.add_argument("--" + k, choices=v, dest=k)
    a = ap.parse_args()
    if a.result:
        given = {k: getattr(a, k) for k in DEFAULT}
        if a.real and None in given.values(): sys.exit(f"止まる: 本物は、計画に書いていない {[k for k, v in given.items() if v is None]} を指定してから")
        return join(a.result, a.real, {k: v or DEFAULT[k] for k, v in given.items()})
    if not a.fake: ap.error("--fake か --result")
    rows = []
    if a.fake == "a": fake_a(rows, 200, [(d, h) for d in ("上下", "最良最悪") for h in ("日の並び", "同じ件数")])
    if a.fake == "a2": fake_a(rows, 1000, [("上下", "日の並び")])
    if a.fake == "b": fake_b(rows, [8], 100, "上下")
    if a.fake == "b1": fake_b(rows, [8], 100, "最良最悪")
    if a.fake == "b2": fake_b(rows, [4, 12, 16, 20], 30, "上下")
    if a.fake == "c": fake_c(rows, [("日", 0.3), ("日", 0.6), ("日", 1.0)])
    if a.fake == "c2": fake_c(rows, [("週", 0.3), ("週", 0.6)])
    scratch = Path("/tmp/claude-0/s/297670254253/scratchpad/hn"); pd.DataFrame(rows).to_csv(scratch / f"fq_{a.fake}.csv", index=False)


if __name__ == "__main__":
    main()
