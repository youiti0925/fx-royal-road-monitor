"""実験。観測専用 / READY通知不可 / 売買未使用。手順 KA2(PREREG_ROYAL1.md 追記41 の 41A と直し)。入った後の 15 列と、その後どちらへ先に進むかを結ぶ。
  列 = A の 9 個(P1 の A1 A2 A4 A5 A6、P2 の A1 A2 A4 A6)+ C の 6 個(P1・P2 の C1 C2 C3)。場面は主だけ。
  点 = (先に得 − 五分の見込み)。P1 の列は P1 の点、P2 の列は P2 の点。時点なし・分からないは、その列の組からだけ除く。
  前の年で、着いた時刻が後の年(2023-02-01 以後)になる行は使わない(追記38 と同じ外し方)。A1 は「両方」対「それ以外」、ほかは前の年の 3 等分の値。
  判定の中身は step_fq2.two_stage をそのまま(前の年の大きさの上位 2 つ、後の年は同じ向きだけ、週ごとの向きの入れ替え 1,000 回)。
  割合 = その列だけの片側のまぐれの割合。5 倍して 5% 以下「残る」、そのままで 5% 以下「弱い」、ほか「まだ分からない」(追記41)。
使い方
  python3 -B step_ka_judge.py --試し          手で答えを出した例(作り物だけ)
  python3 -B step_ka_judge.py --まぐれ [回]   本物の列 + 作り物の結果で、間違って合格する割合
本物は、この場からは動かない。oudo1/ の包みが real() を 1 回呼ぶ -> tables/step_ka_judge.csv"""
import hashlib
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import step_fq_hint_join as f

TAB, ROOT, FOLDER = f.TAB, f.ROOT, f.FOLDER
A = {"P1": ["A1", "A2", "A4", "A5", "A6"], "P2": ["A1", "A2", "A4", "A6"]}
C = ["C1", "C2", "C3"]
COLS = [f"{p}_{c}" for p in A for c in A[p]] + [f"{p}_{c}" for p in A for c in C]
IX = {p: np.array([i for i, c in enumerate(COLS) if c.startswith(p)]) for p in A}
assert len(COLS) == 15
f.COLS, f.CATEGORY = COLS, ("P1_A1", "P2_A1")          # two_stage の列をこの 15 個にする
import step_fq2 as q

PINS = {"step_ha_after.csv.gz": "aedcbab45e17552daa78dd27675f48fed0f4cfd1b14e1d70d3ba83a8a390f104",
        "step_hb_after3.csv.gz": "aeb3cc092d62f23bcdeba9456ca211fa738305622d934c50d90ae1300ef3987d",
        "step_ka_first.csv.gz": "9ac51757b2b75b41c9dcbdefb843d4ee503f3b4680eb49e81411d01249db8b3d"}
OUT = TAB / "step_ka_judge.csv"


def pinned(name, path=None):
    p = Path(path) if path else TAB / name
    if hashlib.sha256(p.read_bytes()).hexdigest() != PINS[name]: sys.exit(f"止まる: 表が固定した時と違う {name}")
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def scenes():
    """主の場面 × 15 列(時刻順)。勝ち負けは読まない。"""
    m = pd.read_csv(f.MAIN, comment="#", dtype=str, keep_default_na=False)
    m = m[(m["組_合わせ"] == "主") & (m["入る時刻_utc"] >= f.START) & (m["入る時刻_utc"] < f.END)][["id", "入る時刻_utc", "向き"]]
    m = m.sort_values(["入る時刻_utc", "id"]).reset_index(drop=True)
    for name, cols in (("step_ha_after.csv.gz", A), ("step_hb_after3.csv.gz", {"P1": C, "P2": C})):
        t = pinned(name)
        for p, cs in cols.items():
            x = t[t["時点の種類"] == p].set_index("id")
            if x.index.duplicated().any() or set(m.id) - set(x.index): sys.exit(f"止まる: {name} の場面が主の表と合わない")
            x = x.loc[m.id]
            if (x["向き"].to_numpy() != m["向き"].to_numpy()).any(): sys.exit(f"止まる: {name} の向きが主の表と違う")
            for c in cs: m[f"{p}_{c}"] = x[c].to_numpy()
    return m


def resid(t, ids, split=None):
    """t = (id, 時点の種類) ごとの 先に得・見込み・着いた時刻。-> (n, 2) の 点(P1, P2)。split があれば、着いた時刻がそれ以後の行は分からないにする。"""
    out = np.full((len(ids), 2), np.nan)
    for j, p in enumerate(A):
        x = t[t["時点の種類"] == p].set_index("id").loc[list(ids)]
        bad = set(x["先に得"]) - {"○", "×", "分からない", "時点なし"}
        if bad: sys.exit(f"止まる: 先に得 に知らない値 {bad}")
        r = x["先に得"].map({"○": 1.0, "×": 0.0}).to_numpy(float) - pd.to_numeric(x["見込み"], errors="coerce").to_numpy(float)
        if split: r = np.where((x["着いた時刻"].to_numpy() != "") & (x["着いた時刻"].to_numpy() >= split), np.nan, r)
        out[:, j] = r
    return out


class Both:
    """時点ごとの列に、その時点の点を当てる。two_stage から見れば q.Year と同じ。"""
    def __init__(self, Y): self.Y = Y
    def stat(self, r, T=None, B=None):
        diff, sd, null = np.zeros(len(COLS)), np.zeros(len(COLS)), np.zeros((q.NULLS, len(COLS)))
        for j, p in enumerate(A):
            ix = IX[p]; d, n, s = self.Y.stat(r[:, j], self.Y.T[:, ix], self.Y.B[:, ix])
            diff[ix], null[:, ix], sd[ix] = d, n, s
        return diff, null, sd


def study(m):
    a = (m["入る時刻_utc"] < f.SPLIT).to_numpy(); ma, mb = m[a], m[~a]
    g1, _, edges = f.groups(ma); g2, _, _ = f.groups(mb, edges)
    return Both(q.Year(ma, g1, "符号")), Both(q.Year(mb, g2, "符号")), a


def verdict(p):
    return "残る" if 5 * p <= 0.05 + 1e-12 else ("弱い" if p <= 0.05 + 1e-12 else "まだ分からない")


def judge(Y1, Y2, r1, r2):
    """-> 行の一覧(順に 15 行)。残した 2 つだけ後の年の値を持つ。"""
    ok, z1, order, (v, lines, d1, d2) = q.two_stage(Y1, Y2, r1, r2, [q.K])
    _, null, sd = Y2.stat(r2); N = np.where(z1 >= 0, 1.0, -1.0) * null / sd
    sel = order[:q.K]; rows = []
    for rank, a in enumerate(order, 1):
        row = {"順": rank, "列": COLS[a], "前の年の差_点": round(100 * d1[a], 2), "前の年の値": round(float(z1[a]), 2), "残した": "○" if rank <= q.K else "×"}
        if rank <= q.K:
            p = float((N[:, a] >= v[a] - 1e-12).mean())
            row |= {"後の年の差_点": round(100 * d2[a], 2), "後の年の値(向きそろえ)": round(float(v[a]), 2), "まぐれの割合_片側": p,
                    "まぐれの割合_2列の良い方": float((N[:, sel].max(1) >= v[a] - 1e-12).mean()), "線(2列の95%)": round(lines[q.K], 2),
                    "線を越えた": "○" if int(a) in ok[q.K] else "×", "判定(追記41)": verdict(p)}
        rows.append(row)
    return rows


def real():
    """本物。oudo1/ の包みから 1 回だけ。門 → 表の指紋 → 結ぶ。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate, conditions_gate  # noqa: E401
    study_gate.require(FOLDER.parent / "oudo1"); conditions_gate.require(FOLDER)
    if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
    if OUT.exists(): sys.exit(f"止まる: もう 1 回やってある {OUT}")
    m = scenes(); t = pinned("step_ka_first.csv.gz"); Y1, Y2, a = study(m)
    o = pd.DataFrame(judge(Y1, Y2, resid(t, m.id[a], f.SPLIT), resid(t, m.id[~a])))
    o.to_csv(OUT, index=False, encoding="utf-8"); print(o.to_string(index=False))


def fake_resid(rng, e, have, boost=None, ix=None, rho=0.0):
    """e = 五分の見込み(n,)。have = (n, 2) 時点がある。rho > 0 = 同じ週の行が、その割合で同じ乱数を使う。boost = (列の時点 j, 行, 足す)"""
    n = len(e); u = rng.random((n, 2))
    if rho:
        common = rng.random((ix.max() + 1, 2))[ix]; u = np.where(rng.random((n, 1)) < rho, common, u)
    p = np.repeat(e[:, None], 2, 1)
    if boost: p[boost[1], boost[0]] += boost[2]
    return np.where(have, (u < p).astype(float) - e[:, None], np.nan)


def fake_setup():
    """本物の列と、作り物用の見込み(入る前の値段の差から。結果の表は開かない)。"""
    m = scenes(); Y1, Y2, a = study(m)
    main = pd.read_csv(f.MAIN, comment="#", dtype=str).set_index("id").loc[m.id]
    d = (100 * (main["入る値段"].astype(float) - main["損切り"].astype(float)).abs()).to_numpy() / 2
    h = pd.read_csv(TAB / "step_hn_ways.csv.gz", dtype=str, keep_default_na=False).set_index("id").loc[m.id]
    s = pd.to_numeric(h["H3_差pips"], errors="coerce").to_numpy(float); s = np.where(np.isnan(s), np.nanmedian(s), s)
    e = np.clip((d - s) / (2 * d), 0, .5)
    t = pinned("step_ha_after.csv.gz")
    have = np.array([(t[t["時点の種類"] == p].set_index("id").loc[m.id]["時点なし"] == "").to_numpy() for p in A]).T
    return Y1, Y2, a, e, have


def chance(n=200):
    Y1, Y2, a, e, have = fake_setup()
    for name, rho in (("まとまり無し", 0.0), ("同じ週でまとまる 0.6", 0.6)):
        rng = np.random.default_rng([41, int(rho * 10)]); line = keep = weak = 0
        for _ in range(n):
            rows = judge(Y1, Y2, fake_resid(rng, e[a], have[a], ix=Y1.Y.cl, rho=rho), fake_resid(rng, e[~a], have[~a], ix=Y2.Y.cl, rho=rho))[:q.K]
            line += any(r["線を越えた"] == "○" for r in rows); keep += any(r["判定(追記41)"] == "残る" for r in rows); weak += any(r["判定(追記41)"] != "まだ分からない" for r in rows)
        print(name, n, "回:線を越える", line / n, "/ 残る", keep / n, "/ 弱い以上", weak / n, flush=True)


def test():
    ng = 0
    def check(name, ok):
        nonlocal ng; ng += not ok; print("合" if ok else "違", name)
    t = pd.DataFrame([("a", "P1", "○", "0.4", "2023-01-31T10:00"), ("a", "P2", "×", "0.45", "2023-01-31T11:00"), ("b", "P1", "分からない", "0.4", ""),
                      ("b", "P2", "時点なし", "", ""), ("c", "P1", "○", "0.5", "2023-02-02T00:00"), ("c", "P2", "×", "0.3", "2023-01-20T00:00")],
                     columns=["id", "時点の種類", "先に得", "見込み", "着いた時刻"])
    r = resid(t, ["a", "b", "c"])
    check("1 ○ は 1 − 見込み", abs(r[0, 0] - .6) < 1e-9)
    check("2 × は 0 − 見込み", abs(r[0, 1] + .45) < 1e-9)
    check("3 分からない・時点なしは除く", np.isnan(r[1]).all())
    r = resid(t, ["c"], "2023-02-01")
    check("4 前の年で、着くのが後の年の行は除く(同じ場面の別の時点は残る)", np.isnan(r[0, 0]) and abs(r[0, 1] + .3) < 1e-9)
    check("5 割合 0.01 は残る、0.012 は弱い", verdict(.01) == "残る" and verdict(.012) == "弱い")
    check("6 割合 0.05 は弱い、0.051 はまだ分からない", verdict(.05) == "弱い" and verdict(.051) == "まだ分からない")
    check("7 列は 15。P2 の A5 は無い", len(COLS) == 15 and "P2_A5" not in COLS and list(IX["P1"]) == [0, 1, 2, 3, 4, 9, 10, 11] and list(IX["P2"]) == [5, 6, 7, 8, 12, 13, 14])
    # 作り物の列:P2_C1 が大きいほど P2 の点が高い。P1 の点は全部 0.5 で差が出ない
    n = 600; rng = np.random.default_rng(0)
    m = pd.DataFrame({"id": [f"x{i}" for i in range(n)], "入る時刻_utc": [str(x)[:16] for x in pd.date_range("2022-03-01", "2024-01-20", periods=n)]})
    for c in COLS: m[c] = rng.random(n).round(6).astype(str)
    m["P1_A1"] = m["P2_A1"] = np.where(rng.random(n) < .5, "両方", "円だけ")
    v = m["P2_C1"].astype(float).to_numpy(); m.loc[0, "P1_A2"] = "分からない"; m.loc[1, "P1_A2"] = ""
    Y1, Y2, a = study(m)
    k = COLS.index("P1_A1")
    check("8 A1 は「両方」対「それ以外」", (Y1.Y.T[:, k] == (m.P1_A1[a] == "両方")).all() and (Y1.Y.B[:, k] == (m.P1_A1[a] != "両方")).all())
    k = COLS.index("P1_A2")
    check("9 分からない・空は、その列からだけ除く", Y1.Y.T[0, k] + Y1.Y.B[0, k] + Y1.Y.T[1, k] + Y1.Y.B[1, k] == 0)
    y = np.where(rng.random(n) < .15 + .7 * v, .5, -.5); r = np.stack([rng.choice([-.5, .5], n), y], 1)
    rows = judge(Y1, Y2, r[a], r[~a])
    check("10 仕掛けた列(P2_C1)が 1 番で「残る」", rows[0]["列"] == "P2_C1" and rows[0]["判定(追記41)"] == "残る" and rows[0]["前の年の差_点"] > 0)
    r2 = r.copy(); r2[~a, 1] = -r2[~a, 1]
    rows = judge(Y1, Y2, r[a], r2[~a])
    check("11 後の年で逆向きなら残らない", rows[0]["列"] == "P2_C1" and rows[0]["判定(追記41)"] == "まだ分からない" and rows[0]["後の年の値(向きそろえ)"] < 0)
    r3 = r.copy(); r3[:, 0] = np.where(rng.random(n) < .5, .5, -.5)
    d1 = judge(Y1, Y2, r[a], r[~a]); d3 = judge(Y1, Y2, r3[a], r3[~a])
    get = lambda o: {x["列"]: x["前の年の値"] for x in o}
    check("12 P1 の点を替えても P2 の列は変わらない", all(get(d1)[COLS[i]] == get(d3)[COLS[i]] for i in IX["P2"]))
    sys.exit(f"違い {ng}" if ng else 0)


def main():
    if sys.argv[1:] == ["--試し"]: return test()
    if sys.argv[1:2] == ["--まぐれ"]: return chance(int(sys.argv[2]) if len(sys.argv) > 2 else 200)
    sys.exit("止まる: --試し か --まぐれ。本物はこの場からは動かない")


if __name__ == "__main__":
    main()
