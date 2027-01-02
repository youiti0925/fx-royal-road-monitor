"""実験。観測専用 / READY通知不可 / 売買未使用。手順 FQ2:18 個のヒントを 2 段(前の年=ふるい、後の年=本番の確かめ)で勝ち負けと突き合わせる道具。
決め方は設計者の FQ2(勝ち負けを開く前に作り直した物)。このファイルが作る勝ち負けは作り物だけ。
  物差し = (先に得 − 五分の見込み)の 上の組の平均 − 下の組の平均 ÷ その列の差のばらつき。見込み = (損切り幅 − 差) ÷ (2 × 損切り幅)
  前の年:大きさ(向きなし)の上から K 個を残す。後の年:K 個を同じ向きだけで見て、混ぜ直し 1,000 回の「K 個の一番良い値」の 95% を越えた物が合格。
  H1 は「両方」対「それ以外」。区切りは前の年の値。日付は UTC。まとめる単位は週。分からない行はその列からだけ除く。
使い方
  python3 -B step_fq2.py --cal 方法 条件番号..   まぐれの確かめ(方法 = 符号 / 並び)
  python3 -B step_fq2.py --power 方法           仕掛けて合格する割合
  python3 -B step_fq2.py --old 点               前の決め方(FQ)の同じ仕掛け
  python3 -B step_fq2.py --result 表.csv [--real]  表の列: id, 先に得(○/×/分からない), 差_pips, 損切り幅
"""
import argparse
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import step_fq_hint_join as f

COLS, TAB, ROOT, FOLDER = f.COLS, f.TAB, f.ROOT, f.FOLDER
K, METHOD = 2, "符号"          # 作り物で選んだ値(結果の値段は使っていない)
NULLS, LEVEL, SEED = 1000, 0.95, 20270102
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/hn")


class Year:
    def __init__(self, m, g, method):
        self.ids = m.id.to_numpy()
        week = pd.to_datetime(m["入る時刻_utc"]).dt.strftime("%G-%V").to_numpy()
        _, first, self.cl = np.unique(week, return_index=True, return_inverse=True); self.starts = np.sort(first)
        self.day = np.unique(m["入る時刻_utc"].str[:10].to_numpy(), return_inverse=True)[1]
        self.week, self.method, self.n = week, method, len(m)
        T, B = [], []
        for c, x in zip(COLS, g):
            if c in f.CATEGORY: T.append(x == 0); B.append(x > 0)
            else: T.append(x == 2); B.append(x == 0)
        self.T, self.B = np.array(T, float).T, np.array(B, float).T
        if method == "符号": self.F = np.random.default_rng(SEED).integers(0, 2, (NULLS, len(self.starts))) * 2.0 - 1
        else: self.P = f.perm_index(week, "日の並び", NULLS, SEED)

    def stat(self, r, T=None, B=None):
        """r = 先に得 − 見込み(分からない = nan)。-> (差 18 個, 混ぜ直した差 (1000, 18), ばらつき 18 個)"""
        T, B = self.T if T is None else T, self.B if B is None else B
        k = ~np.isnan(r); rz = np.where(k, r, 0.0); T, B = T * k[:, None], B * k[:, None]
        nt, nb = T.sum(0), B.sum(0); ok = (nt > 0) & (nb > 0)
        x = np.where(ok, T / np.maximum(nt, 1) - B / np.maximum(nb, 1), 0.0); diff = rz @ x
        if self.method == "符号":
            both = T + B; c = (rz @ both) / np.maximum(both.sum(0), 1)
            U = np.add.reduceat(x * (rz[:, None] - c), self.starts, axis=0); null = self.F @ U
            sd = np.sqrt((U ** 2).sum(0))
        else:
            R = rz.take(self.P); KP = k.astype(float).take(self.P)
            null = np.where(ok, (R @ T) / np.maximum(KP @ T, 1) - (R @ B) / np.maximum(KP @ B, 1), 0.0); sd = null.std(0)
        return diff, null, np.where(sd > 1e-12, sd, np.inf)


def two_stage(Y1, Y2, r1, r2, ks, X1=(None, None), X2=(None, None)):
    """-> {K: {合格した列の番号}}, 前の年の値, 順, 後の年の (向きをそろえた値, 線)"""
    d1, _, s1 = Y1.stat(r1, *X1); z1 = d1 / s1; order = np.argsort(-np.abs(z1), kind="stable")
    d2, null, s2 = Y2.stat(r2, *X2); sign = np.where(z1 >= 0, 1.0, -1.0); v = sign * d2 / s2; N = sign * null / s2
    out, lines = {}, {}
    for k in ks:
        sel = order[:k]; lines[k] = float(np.quantile(N[:, sel].max(1), LEVEL))
        out[k] = {int(a) for a in sel if v[a] > lines[k] + 1e-12}
    return out, z1, order, (v, lines, d1, d2)


class Study:
    def __init__(self, method=METHOD):
        m = f.scenes()
        main = pd.read_csv(f.MAIN, comment="#", dtype=str).set_index("id").loc[m.id]
        w = (100 * (main["入る値段"].astype(float) - main["損切り"].astype(float)).abs()).to_numpy()
        h = pd.read_csv(TAB / "step_hn_ways.csv.gz", dtype=str, keep_default_na=False).set_index("id").loc[m.id]
        s = pd.to_numeric(h["H3_差pips"], errors="coerce").to_numpy(float); s = np.where(np.isnan(s), np.nanmedian(s), s)   # 作り物用。入る前の差
        self.e = np.clip((w - s) / (2 * w), 0, 0.5); self.w, self.s = w, s
        a = (m["入る時刻_utc"] < f.SPLIT).to_numpy(); ma, mb = m[a], m[~a]
        g1, _, edges = f.groups(ma); g2, _, _ = f.groups(mb, edges)
        self.Y1, self.Y2 = Year(ma, g1, method), Year(mb, g2, method)
        self.e1, self.e2, self.edges = self.e[a], self.e[~a], edges


def fake(rng, Y, e, boost=None, unit=None, rho=0.0):
    """-> 先に得(1/0)。1 行の勝つ見込み = 五分の見込み(+仕掛け)。まとまり:同じ日(週)の場面が rho の割合で同じ乱数を使う。"""
    p = e.copy()
    if boost is not None: p[boost[0]] += boost[1]
    u = rng.random(Y.n)
    if unit:
        ix = Y.day if unit == "日" else Y.cl; common = rng.random(ix.max() + 1)[ix]; u = np.where(rng.random(Y.n) < rho, common, u)
    return (u < p).astype(float)


def constant_columns(rng, Y, unit):
    ix = Y.day if unit == "日" else Y.cl; V = rng.random((ix.max() + 1, len(COLS)))[ix]
    lo, hi = np.quantile(V, [1 / 3, 2 / 3], axis=0)
    return (V > hi).astype(float), (V <= lo).astype(float)


CASES = [("本物の18列・まとまり無し", None, 0.0, None), ("本物の18列・日でまとまる0.6", "日", 0.6, None), ("本物の18列・週でまとまる0.6", "週", 0.6, None),
         ("日で同じ値の18列・日でまとまる1.0", "日", 1.0, "日"), ("週で同じ値の18列・週でまとまる0.6", "週", 0.6, "週"), ("週で同じ値の18列・週でまとまる1.0", "週", 1.0, "週")]


def cal(method, which, n=400):
    S = Study(method); ks = range(1, 7); rows = []
    for c in which:
        name, unit, rho, const = CASES[c]; rng = np.random.default_rng([5, c]); hit = {k: 0 for k in ks}
        for _ in range(n):
            X1 = constant_columns(rng, S.Y1, const) if const else (None, None); X2 = constant_columns(rng, S.Y2, const) if const else (None, None)
            out, *_ = two_stage(S.Y1, S.Y2, fake(rng, S.Y1, S.e1, None, unit, rho) - S.e1, fake(rng, S.Y2, S.e2, None, unit, rho) - S.e2, ks, X1, X2)
            for k in ks: hit[k] += bool(out[k])
        for k in ks: rows.append({"試し": "まぐれ", "方法": method, "条件": name, "k": k, "回数": n, "合格が1つでも出た割合": hit[k] / n})
        print(method, name, [round(hit[k] / n, 3) for k in ks], flush=True)
    pd.DataFrame(rows).to_csv(SCRATCH / f"fq2_cal_{method}_{''.join(map(str, which))}.csv", index=False)


def power(method, deltas=(6, 8, 10, 12, 16), n=200):
    S = Study(method); ks = range(1, 7); rows = []
    for delta in deltas:
        for a, c in enumerate(COLS):
            rng = np.random.default_rng([6, delta, a]); b1, b2 = np.flatnonzero(S.Y1.T[:, a]), np.flatnonzero(S.Y2.T[:, a]); hit = {k: 0 for k in ks}
            for _ in range(n):
                out, *_ = two_stage(S.Y1, S.Y2, fake(rng, S.Y1, S.e1, (b1, delta / 100)) - S.e1, fake(rng, S.Y2, S.e2, (b2, delta / 100)) - S.e2, ks)
                for k in ks: hit[k] += a in out[k]
            rows += [{"試し": "仕掛け", "方法": method, "仕掛けた列": c, "仕掛け_点": delta, "k": k, "回数": n, "最後に合格した割合": hit[k] / n} for k in ks]
        x = pd.DataFrame([r for r in rows if r["仕掛け_点"] == delta]).groupby("k")["最後に合格した割合"].mean()
        print(method, delta, "点 k=1..6:", [round(float(v), 3) for v in x], flush=True)
    pd.DataFrame(rows).to_csv(SCRATCH / f"fq2_power_{method}.csv", index=False)


def old(delta, n=60):
    """前の決め方(FQ):生の割合の差、18 個の一番良い差の 95%、後の年は半分残る。仕掛けは同じ。"""
    S = Study(); F = f.Study(f.DEFAULT); rows = []
    for a, c in enumerate(COLS):
        rng = np.random.default_rng([6, delta, a]); b1, b2 = np.flatnonzero(S.Y1.T[:, a]), np.flatnonzero(S.Y2.T[:, a]); hit = 0
        for _ in range(n):
            _, r = F.run(fake(rng, S.Y1, S.e1, (b1, delta / 100)), fake(rng, S.Y2, S.e2, (b2, delta / 100))); hit += r[a]["残る"]
        rows.append({"試し": "仕掛け", "方法": "前の決め方FQ", "仕掛けた列": c, "仕掛け_点": delta, "回数": n, "最後に合格した割合": hit / n})
    print("前の決め方", delta, "点", round(float(np.mean([r["最後に合格した割合"] for r in rows])), 3))
    pd.DataFrame(rows).to_csv(SCRATCH / f"fq2_old_{delta}.csv", index=False)


def join(path, real):
    p = Path(path).resolve()
    if not real and (p.name.upper().startswith("ROYAL") or TAB in p.parents): sys.exit("止まる: 本物の結果の場所。--real を付けないと読まない")
    head = pd.read_csv(path, nrows=0, comment="#").columns
    if not real and f.is_real(path, head): sys.exit("止まる: 本物の結果の表に見える。--real を付けないと読まない")
    missing = {"id", "先に得", "差_pips", "損切り幅"} - set(head)
    if missing: sys.exit(f"止まる: 表に列が無い {sorted(missing)}(step_fq_first.py が作る)")
    if real:
        sys.path.insert(0, str(ROOT / "scripts"))
        import study_gate, conditions_gate, looked_gate  # noqa: E401
        study_gate.require(FOLDER.parent / "oudo1"); conditions_gate.require(FOLDER)
        m = pd.read_csv(f.MAIN, comment="#", dtype=str)
        looked_gate.require(FOLDER, list(m.id[m["形"].isin(["e2", "c_cf"]) & m["組_合わせ"].isin(["主", "重ね"])]))
        if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
        out_path = TAB / "step_fq2_hints_real.csv"
        if out_path.exists(): sys.exit(f"止まる: もう 1 回突き合わせてある {out_path}")
    S = Study(); t = pd.read_csv(path, dtype=str, keep_default_na=False, comment="#")
    if t.id.duplicated().any(): sys.exit("止まる: 同じ id が 2 回ある")
    ids = list(S.Y1.ids) + list(S.Y2.ids); lack = set(ids) - set(t.id)
    if lack: sys.exit(f"止まる: 主の場面の行が無い {len(lack)} 件")
    if set(t["先に得"]) - {"○", "×", "分からない", ""}: sys.exit("止まる: 先に得 に知らない値")
    t = t.set_index("id")

    def resid(ids):
        q = t.loc[ids]; y = q["先に得"].map({"○": 1.0, "×": 0.0}).to_numpy(float)
        w, s = (pd.to_numeric(q[c], errors="coerce").to_numpy(float) for c in ("損切り幅", "差_pips"))
        return y - np.clip((w - s) / (2 * w), 0, 0.5)
    out, z1, order, (v, lines, d1, d2) = two_stage(S.Y1, S.Y2, resid(S.Y1.ids), resid(S.Y2.ids), [K])
    rows = []
    for rank, a in enumerate(order, 1):
        row = {"順": rank, "列": COLS[a], "前の年の差_点": round(100 * d1[a], 2), "前の年の値": round(float(z1[a]), 2), "残した": "○" if rank <= K else "×"}
        if rank <= K: row |= {"後の年の差_点": round(100 * d2[a], 2), "後の年の値(向きそろえ)": round(float(v[a]), 2), "線": round(lines[K], 2), "合格": "○" if int(a) in out[K] else "×"}
        rows.append(row)
    o = pd.DataFrame(rows); o.insert(0, "組", "主(1,693)")
    if real: o.to_csv(TAB / "step_fq2_hints_real.csv", index=False, encoding="utf-8")
    print(o.to_string(index=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cal", nargs="+"); ap.add_argument("--power", choices=["符号", "並び"]); ap.add_argument("--old", type=int); ap.add_argument("--result"); ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    if a.result: return join(a.result, a.real)
    if a.cal: return cal(a.cal[0], [int(x) for x in a.cal[1:]])
    if a.power: return power(a.power)
    if a.old is not None: return old(a.old)
    ap.error("何をするか指定する")


if __name__ == "__main__":
    main()
