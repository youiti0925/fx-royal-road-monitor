"""実験・観測専用。手順BI57(決め92): 消えた同値の山谷(共通の部品 pivots_tie_by_designer)を足して K57 を今の表のプログラム(step_tr_k57.row → step_tr3_cols)で測り直す。勝ち負けは読まない。
利確から 3 pips 以内に足された山谷の値段がある行だけを測る(ほかの行は一覧に入る線が増えないので変わらない)。
python -B code/step_bi57.py [all]"""
import gzip, importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; sys.path.insert(0, str(HERE / "code"))
import step_bi_tie_hook as HK
import numpy as np, pandas as pd


def L(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


G = L("bi57_tr3", "step_tr3_cols.py"); TR = L("bi57_tr", "step_tr_k57.py")
M, prev = TR.F.inputs(); M = M.set_index("id", drop=False); d = TR.CY.A.load()[2]
K, d3 = G.k57_env()
assert max(str(e[-1])[:10] for e in d.end.values()) <= "2024-02-01" >= max(str(e[-1])[:10] for e in d3.end.values())
OLD = G.rd("step_tr3_cols.csv.gz").set_index("id")
COLS = [c for c in OLD.columns if c.startswith("K57")]
TK0 = G.TK.copy()
# 足される山谷(値段と確定の時刻)
HK.ON["tie"] = False
add = []
for tf in ("H1", "H4", "D", "W"):
    read = TR.read; old = read.pivots.orig(d, tf); new = HK.TIE().pivots(d, tf, read)
    for s, col in ((0, 1), (1, 2)):
        add += [(tf, s, d.end[tf][j + read.WING[tf]], float(d.arr[tf][col][j])) for j in sorted(new[s] - old[s])]
print("足される山谷", {tf: (sum(a[0] == tf and a[1] == 0 for a in add), sum(a[0] == tf and a[1] == 1 for a in add)) for tf in ("H1", "H4", "D", "W")})


def cand(i):
    r = M.loc[i]; T, sg = G.TS(G.M.loc[i]); tp = float(r["利確"])
    return any(s == (0 if sg > 0 else 1) and t <= T and abs(round(p, 3) - tp) <= .03 + 1e-9 for _tf, s, t, p in add)


# K57(この下の関数がこの項目を決める所か部品)
def measure(i, tie):
    """-> K57 の列(step_tr3_cols の形)。"""
    HK.ON["tie"] = tie; d.memo.clear(); d3.memo.clear()
    r = M.loc[i].to_dict(); v = TR.row(d, r, prev[i]); now, new = v["今"], v["新"]
    nums = [str(n) for n in (6, 20) if any(not TR.same(v[str(n)][c], now[c]) for c in TR.COLS)]
    if not nums and any(not TR.same(new[c], now[c]) for c in TR.COLS): nums = ["6", "20"]
    why = new["K57_理由"]
    if nums and v["外した"]: why += "。抜かれていて数えない線: " + "・".join(f"{s} {p:.3f}(決め{t})" for t, s, p in v["外した"])
    o = dict(K57=new["K57_main"], K57_理由=why); o.update({c: new[c] for c in TR.COLS[2:]})
    G.TK = TK0.copy()
    for c, x in o.items(): G.TK.at[i, c] = str(x)
    near = G.k57_one(K, d3, i) if str(o["K57"]) == G.NG else None
    out = G.k57_new(i, near)
    G.TK = TK0; HK.ON["tie"] = False
    return {c: str(out[c]) for c in COLS}


ids = [i for i in M.id if cand(i)]
print("全", len(M), "測る行", len(ids))
full = OLD.loc[:, COLS].copy(); diffs = []; bad = []
def same(c, a, b): return TR.same(a, b) if "全部" in c or c.startswith("K57_理由") else a == b
for i in ids:
    base, new = measure(i, False), measure(i, True)
    nb = [c for c in COLS if not same(c, base[c], OLD.at[i, c])]
    if nb: bad.append((i, nb))
    ch = [c for c in COLS if not same(c, new[c], base[c])]
    if ch:
        for c in ch: full.at[i, c] = new[c]
        diffs.append((i, ch))
print("今の表を作り直せない行", len(bad), bad[:5])
print("列が変わる行", len(diffs), "答えが変わる行", [(i, M.at[i, "組_合わせ"], OLD.at[i, "K57"], full.at[i, "K57"]) for i, _ in diffs if full.at[i, "K57"] != OLD.at[i, "K57"]])
assert not bad
out = full.reset_index()[["id", *COLS]]
head = "# 実験・観測専用 / 売買未使用。手順BI57(決め92)。step_tr3_cols の K57 の列に、消えた同値の山谷(1時間足13・4時間足2)を足して測り直した版。変わらない行は step_tr3_cols と同じ。code/step_bi57.py。勝ち負けは無い。\n"
p = TAB / "step_bi57_cols.csv.gz"; assert not p.exists()
p.write_bytes(gzip.compress((head + out.to_csv(index=False)).encode(), mtime=0))
rows = [dict(id=i, 組=M.at[i, "組_合わせ"], 項目="K57", 列=c, 前=OLD.at[i, c], 後=full.at[i, c], 理由の数字=full.at[i, "K57_理由"]) for i, ch in diffs for c in ch]
pd.DataFrame(rows, columns=["id", "組", "項目", "列", "前", "後", "理由の数字"]).to_csv(TAB / "step_bi57_diff.csv", index=False)
print("書いた", len(out), "行", len(rows), "マス")
