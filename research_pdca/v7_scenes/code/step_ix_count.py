"""実験。観測専用 / 売買未使用。IDEA_PLAN の決まり 5「良いはずの側に入った列の数」と、直し 1 の 8(順位の相関 0.8 以上の組)。勝ち負けは読まない・出さない。
数え方:
 ・列 = IDEA_SPEC の T・F・L・M の 49 個。良いはずの側が「決めない」の 7 個(T1・T2・F4・L14・M2・M11・M15)と、
   直し 1 の 8 の 5 個(M4・M5・M13・M9・M19)は数に入れない。残り 37 個(1 列ずつの比べには 49 個とも残る)。
 ・○× の列は ○、有・無の列は 無 が良い側。対象外・分からない・空は数えない(良い数にも、数えた列の数にも入れない)。
 ・数の列は前の年(入る時刻 2022-02-11〜2023-01-31)の値のまん中で 2 つに分ける。大 = まん中より上、小 = まん中より下。
   まん中と同じ値をどちらに入れるかは、前の年で良い側の割合が半分に近くなる方(同じなら入れない)。【AI の仮】
 ・表は使う時に読むだけ(別の係が直している途中の T・F・L の表があるので、読んだ時の中身の指紋を表の先頭に書く)。
python3 -B step_ix_count.py test / build / corr"""
import gzip
import hashlib
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

TAB = Path(__file__).resolve().parents[1] / "tables"
OUT, OUTC = TAB / "step_ix_count.csv.gz", TAB / "step_ix_count_corr.csv.gz"
FILES = {"T": "step_ix_tf.csv.gz", "F": "step_ix_tf.csv.gz", "L": "step_ix_l.csv.gz", "M1": "step_ix_m1.csv.gz", "M2": "step_ix_m2.csv.gz"}
M2_COLS = {"M9", "M10", "M16", "M17", "M18", "M19", "M20", "M21", "M22"}
ALL = [f"T{i}" for i in range(1, 10)] + [f"F{i}" for i in range(1, 5)] + [f"L{i}" for i in range(1, 15)] + [f"M{i}" for i in range(1, 23)]
UNDECIDED = ("T1", "T2", "F4", "L14", "M2", "M11", "M15")
DOUBLE = ("M4", "M5", "M13", "M9", "M19")
GOOD = dict(T3="○", T4="小", T5="無", T6="無", T7="大", T8="小", T9="小", F1="○", F2="○", F3="○",
            L1="大", L2="大", L3="大", L4="小", L5="○", L6="大", L7="小", L8="大", L9="大", L10="無", L11="無", L12="無", L13="大",
            M1="大", M3="○", M6="○", M7="○", M8="○", M10="大", M12="小", M14="小", M16="○", M17="大", M18="○", M20="○", M21="○", M22="○")
NOVAL = ("", "分からない", "対象外")
PREV = ("2022-02-11", "2023-02-01")          # 前の年(始まりを含み、終わりは含まない)
BIN = {"○": 1, "×": 0, "有": 1, "無": 0}


def rd(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def fingerprint(name):
    return hashlib.sha256((TAB / name).read_bytes()).hexdigest()[:12]


def load():
    """-> (主の行の id・向き・入る時刻, 49 列の文字の表)。id の集まりと向き・入る時刻が主と合わなければ止まる。"""
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"][["id", "向き", "入る時刻_utc"]].set_index("id")
    assert len(M) == 1693
    got = {}
    for c in ALL:
        f = FILES["M2" if c in M2_COLS else "M1"] if c[0] == "M" else FILES[c[0]]
        if f not in got:
            d = rd(f).set_index("id")
            assert sorted(d.index) == sorted(M.index), f
            d = d.loc[M.index]
            for k in ("向き", "入る時刻_utc"): assert (d[k] == M[k]).all(), (f, k)
            got[f] = d
        got.setdefault("X", {})[c] = got[f][c]
    return M, pd.DataFrame(got["X"], index=M.index)


def split(values, prev, side):
    """数の列を良い側 1・そうでない 0 にする。values = 全部の行の数(NaN は数えない)、prev = 前の年の行か。-> (1/0/NaN, まん中, 同じ値を良い側に入れたか)"""
    p = values[prev & values.notna()]
    mid = float(p.median())
    strict = (p > mid) if side == "大" else (p < mid)
    loose = (p >= mid) if side == "大" else (p <= mid)
    inc = abs(loose.mean() - .5) < abs(strict.mean() - .5) - 1e-12
    hit = {("大", False): values > mid, ("大", True): values >= mid, ("小", False): values < mid, ("小", True): values <= mid}[(side, bool(inc))]
    return hit.astype(float).where(values.notna()), mid, bool(inc)


def good_table(X, when, cols=None):
    """X = 列の文字の表、when = 入る時刻(文字)。-> (1/0/NaN の表, 数の列の分け目)"""
    cols = cols or [c for c in ALL if c not in UNDECIDED and c not in DOUBLE]
    prev = (when >= PREV[0]) & (when < PREV[1])
    G, cut = {}, {}
    for c in cols:
        s, side = X[c], GOOD[c]
        if side in ("○", "無"):
            ok = ("○", "×") if side == "○" else ("有", "無")
            bad = set(s.unique()) - set(ok) - set(NOVAL)
            if bad: raise ValueError(f"{c}: 知らない値 {sorted(bad)[:5]}")
            G[c] = (s == side).astype(float).where(s.isin(ok))
        else:
            v = pd.to_numeric(s.where(~s.isin(NOVAL)), errors="raise")
            G[c], mid, inc = split(v, prev, side)
            cut[c] = (side, mid, inc)
    return pd.DataFrame(G, index=X.index), cut


def 良い数():
    """主の 1,693 場面ごとの「良いはずの側に入った数」。-> (表[id, 向き, 入る時刻_utc, 良い数, 数えた列の数, 37 列の 1/0/空], 分け目)"""
    M, X = load()
    G, cut = good_table(X, M["入る時刻_utc"])
    R = M.copy()
    R["良い数"] = G.sum(axis=1).astype(int); R["数えた列の数"] = G.notna().sum(axis=1)
    for c in G: R[c] = G[c].map({1.0: "1", 0.0: "0"}).fillna("")
    return R.reset_index(), cut


def with_prev2(X, path, keys):
    """<列>_前2(直し 2 の前)はそのまま写す。今の表と違う列は、その答えを <列>_前3 に残す(直し 3。_前3 がもう有る列はそのまま写す)。行は keys でつなぐ。無かった行の前の値は空。"""
    if not path.exists(): return X
    old = rd(path.name)
    main = [c for c in X.columns if c not in keys and not c.endswith(("_前2", "_前3"))]
    new = X.astype(str).set_index(keys); old = old.set_index(keys)
    for c in main:
        if c + "_前2" in old.columns: X[c + "_前2"] = old[c + "_前2"].reindex(new.index).fillna("").values
        if c + "_前3" in old.columns: X[c + "_前3"] = old[c + "_前3"].reindex(new.index).fillna("").values
        elif c in old.columns:
            was = old[c].reindex(new.index).fillna("")
            x, y = pd.to_numeric(was, errors="coerce"), pd.to_numeric(new[c], errors="coerce")
            if not ((was == new[c]) | ((x - y).abs() < 1e-9)).all(): X[c + "_前3"] = was.values
    return X


def build():
    R, cut = 良い数()
    names = sorted(set(FILES.values()))
    head = ("# 実験。観測専用 / 売買未使用。良いはずの側に入った列の数(37 列)。勝ち負けは無い。作り方 code/step_ix_count.py。 "
            "読んだ表と指紋: " + " ".join(f"{n}={fingerprint(n)}" for n in names) + " 。 数の列の分け目(前の年のまん中): "
            + " ".join(f"{c}={side}{'=' if inc else ''}{mid:g}" for c, (side, mid, inc) in cut.items()) + "\n")
    base = list(R.columns)
    W = with_prev2(R.copy(), OUT, ["id", "向き", "入る時刻_utc"])
    OUT.write_bytes(gzip.compress((head + W.to_csv(index=False)).encode(), mtime=0))
    for c in base:
        if c + "_前3" in W: print("直し3の前と違う", c, int((W[c].astype(str) != W[c + "_前3"].astype(str)).sum()), "行")
    prev = (R["入る時刻_utc"] >= PREV[0]) & (R["入る時刻_utc"] < PREV[1])
    print("指紋", {n: fingerprint(n) for n in names})
    print("行", len(R), "前の年", int(prev.sum()), "後の年", int((~prev).sum()))
    for c in R.columns[5:]:
        v = pd.to_numeric(R[c], errors="coerce")
        print(c, GOOD[c], ("分け目 " + ("以上/以下 " if cut[c][2] else "より上/下 ") + f"{cut[c][1]:g}") if c in cut else "",
              "良い側の割合 前", round(float(v[prev].mean()), 3), "後", round(float(v[~prev].mean()), 3), "数えない", int(v.isna().sum()))
    for k in ("良い数", "数えた列の数"):
        print(k, "前", R.loc[prev, k].describe()[["min", "50%", "max"]].to_dict(), "後", R.loc[~prev, k].describe()[["min", "50%", "max"]].to_dict())


def others(idx, when):
    """ヒントの 3 表と 45 項目の表の列を数にする。"""
    O = {}
    for f, cols in (("step_hn_ways.csv.gz", [f"H{k}" for k in range(1, 10)]), ("step_hj_ways2.csv.gz", [f"J{k}" for k in range(1, 10)]),
                    ("step_hb_ways3.csv.gz", [f"B{k}" for k in range(1, 7)]), ("step_ck_items3.csv.gz", None)):
        d = rd(f).drop_duplicates("id").set_index("id")
        if cols is None: cols = [c for c in d.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
        d = d.reindex(idx)
        if "入る時刻_utc" in d: assert (d["入る時刻_utc"].isna() | (d["入る時刻_utc"] == when)).all(), f
        for c in cols:
            s = d[c].fillna("")
            if c == "H1": s = s.replace({"両方": "1", "ドルだけ": "0", "円だけ": "0", "どちらも逆": "0"})
            O[("45項目 " if f.startswith("step_ck") else "ヒント ") + c] = pd.to_numeric(s.replace(BIN), errors="coerce")
        print(f, "id が合う行", int(d.notna().any(axis=1).sum()), "列", len(cols))
    return pd.DataFrame(O, index=idx)


def pairs(A, mine, least=30, line=.8):
    """順位の相関の大きさが line 以上の組(どちらかが mine の列)。両方に値がある行が least 以上の組だけ。"""
    C = A.corr(method="spearman", min_periods=least)
    out, seen = [], set()
    for a in mine:
        if a not in C: continue
        for b, v in C[a].items():
            if b == a or not np.isfinite(v) or abs(v) < line - 1e-12 or frozenset((a, b)) in seen: continue
            seen.add(frozenset((a, b)))
            out.append((a, b, round(float(v), 3), int((A[a].notna() & A[b].notna()).sum())))
    return sorted(out, key=lambda r: -abs(r[2]))


def corr():
    M, X = load()
    T = pd.DataFrame({c: pd.to_numeric(X[c].replace(BIN), errors="coerce") for c in ALL}, index=X.index)
    mine = [c for c in ALL if T[c].notna().sum() >= 30 and T[c].nunique() > 1]
    O = others(M.index, M["入る時刻_utc"])
    A = pd.concat([T[mine], O.loc[:, O.nunique() > 1]], axis=1)
    P = pairs(A, mine)
    print("数にできない列(順に並べられない・値が1つ・行が30未満)", [c for c in ALL if c not in mine])
    print("照らした列", len(mine), "相手のヒントと45項目の列", A.shape[1] - len(mine))
    for r in P: print(" ", *r)
    names = sorted(set(FILES.values()))
    head = ("# 実験。観測専用 / 売買未使用。順位の相関の大きさが 0.8 以上の組(両方に値がある行 30 以上)。勝ち負けは無い。作り方 code/step_ix_count.py corr。 "
            "読んだ表と指紋: " + " ".join(f"{n}={fingerprint(n)}" for n in names) + "\n")
    W = with_prev2(pd.DataFrame(P, columns=["列", "相手", "順位の相関", "両方ある行"]), OUTC, ["列", "相手"])
    if OUTC.exists():
        was = {(a, b) for a, b in rd(OUTC.name)[["列", "相手"]].values}; now = {(a, b) for a, b, *_ in P}
        print("組の出入り: 無くなった", sorted(was - now), "増えた", sorted(now - was))
        assert not was - now, "無くなった組がある。前の答えを残す行を作ってから書く"
    OUTC.write_bytes(gzip.compress((head + W.to_csv(index=False)).encode(), mtime=0))


def test():
    """作り物の表だけで、数え方の端を手の答えと比べる。本物の表は読まない。"""
    when = pd.Series(["2022-03-01T00:00"] * 4 + ["2023-03-01T00:00"] * 2)
    X = pd.DataFrame(dict(
        M3=["○", "×", "分からない", "○", "×", "○"],            # ○ が良い
        T5=["無", "有", "無", "", "無", "有"],                  # 無 が良い
        M1=["0", "1", "2", "2", "2", "1"],                      # 大。前の年 0,1,2,2 のまん中 1.5 → より上
        T4=["0", "0", "0", "1", "0", "2"],                      # 小。まん中 0。「より下」は空になるので、まん中も入れる
        L6=["1", "2", "3", "", "9", "0"]))                      # 大。前の年 1,2,3 のまん中 2。より上 1/3、以上 2/3 は同じ遠さ → 入れない
    G, cut = good_table(X, when, ["M3", "T5", "M1", "T4", "L6"])
    nan = np.nan
    want = dict(M3=[1, 0, nan, 1, 0, 1], T5=[1, 0, 1, nan, 1, 0], M1=[0, 0, 1, 1, 1, 0], T4=[1, 1, 1, 0, 1, 0], L6=[0, 0, 1, nan, 1, 0])
    bad = [(c, G[c].tolist()) for c in want if not np.allclose(G[c].values, want[c], equal_nan=True)]
    if cut["T4"] != ("小", 0.0, True) or cut["L6"] != ("大", 2.0, False): bad.append(("分け目", cut))
    left = [c for c in ALL if c not in UNDECIDED and c not in DOUBLE]
    if len(ALL) != 49 or len(left) != 37 or sorted(left) != sorted(GOOD): bad.append(("列の数", len(ALL), len(left), sorted(set(left) ^ set(GOOD))))
    A = pd.DataFrame(dict(a=range(40), b=range(40, 0, -1), c=[i % 7 for i in range(40)]))
    if [r[:3] for r in pairs(A, ["a"])] != [("a", "b", -1.0)]: bad.append(("相関", pairs(A, ["a"])))
    # 向きの鏡: 列は入る向きにそろえた値なので、良い数は向きの欄を使わない(good_table に向きを渡していない)
    print("数え方の端(作り物) 違い", len(bad), bad)
    return len(bad)


if __name__ == "__main__":
    {"test": test, "build": build, "corr": corr}[sys.argv[1]]()
