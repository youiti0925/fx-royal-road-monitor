"""手順FA2 の足し分: 増えた 4 行の step_fa_cols の列と K09_main を、tables/step_fa2_add4.csv.gz に書く(step_fa_cols・step_fa2_cols は変えない)。
元の答え(K01・K06・K09・K17・K18・K25・K31)は、線の場面と同じ計算(step_ck_build.run_line、step_cx2b.k25、step_dn_cols.one)を step_dw6_add4 が
その 34 行に当てた控え(scratchpad/add4/full)から読む。同じ呼び方を答えのある 30 行に当てて今の表と全列比べる。勝ち負けは読まない。python -B step_fa2_add4.py"""
import gzip
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/add4/full")
NEW = ["R0625", "R2410", "R2444", "X5027"]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F2 = _load("add4_fa2", "step_fa2_cols.py"); A = F2.A
np, pd, read, S = A.np, A.pd, A.read, A.S
OK, NG, NA = "○", "×", "対象外"
FA_COLS = ["K06_new", "K06_why", "K17_new", "K18_new", "K17_18_why", "K25_new", "K25_from", "K25_state", "K25_why", "K31_old", "K01_new", "K01_why"]
OUT_COLS = FA_COLS + ["K09_main", "K09_main_届いた物", "K09_main_届いた値段", "K09_main_理由"]


def main():
    ck = pickle.loads((SCR / "ck.pkl").read_bytes()); k25 = pickle.loads((SCR / "k25.pkl").read_bytes())
    dl2 = {k[1]: v for p in (SCR / "dl2").glob("c_*.pkl") for k, v in pickle.loads(p.read_bytes()).items() if k[0] == "line"}
    M = A.rd("step_dw6_main.csv.gz").set_index("id")
    tf = pd.concat([A.rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    ids = sorted(ck); assert len(ids) == 34 and set(NEW) <= set(ids)
    m1, c = S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c); H1, H4, _m = A.IN3.load()
    out = []
    for i in ids:
        q = M.loc[i]; a, wy = ck[i]["A"], ck[i]["WY"]
        cx, dn = k25[i]["cx"], k25[i]["dn"]
        r = dict(id=i, 形="e2", side=q["向き"], T=q["入る時刻_utc"], px=float(q["入る値段"]), tf=tf[i], name_b="")
        for k in ("K01", "K06", "K14", "K17", "K18", "K31", "K09"): r[k] = str(a[k])
        r["K01_why"] = wy["K01"]
        fix, line, st = cx["K25_fix"], dn["K25_line"], dn["K25_line_state"]
        if fix and fix != NA: r.update(K25=fix, K25_from="K25_fix", K25_state=st)
        else: r.update(K25=line, K25_from="K25_line" if line else "", K25_state=st)
        r["K25_brk"] = [dn[f"K25_{k}_brk_t"] for k in ("main", "upper") if dn[f"K25_{k}_state"] == "同じ向きへ抜けた"]
        o = A.one(d, H1, H4, r)
        r.update(K31_new=o["K31_new"], K31_why=o["K31_why"], K09_why=wy["K09"], K14_px_why=None, 形="e2")
        f = F2.one(d, r, None)
        # 届いた物と理由(step_fa2_why_names と同じ決まり。名前の材料は step_dl2_build の控え)
        g = dl2[i]
        names = g["K09_届いた物"].split("|") if g.get("K09_届いた物") else []; px = g.get("K09_値段", "").split("|") if names else []
        got = [(n, p) for key in ("4時間足の線", "日足の線") for n, p in zip(names, px) if n == key]
        band = g.get("K31C_帯", "") if any(n.startswith("戻りの帯") for n in names) else ""
        if f["K31_main"] == OK: band = f"{float(o['K31_帯下']):.3f}〜{float(o['K31_帯上']):.3f}"
        if band or any(n.startswith("戻りの帯") for n in names): got.append(("4時間足の戻りの帯", band))
        z = re.search(r"帯([\d.]+)〜([\d.]+)", g.get("K09_日足の帯の中身", ""))
        if "日足の戻りの帯" in names: got.append(("日足の戻りの帯", f"{z[1]}〜{z[2]}" if z else ""))
        text = prices = why = ""
        if f["K09_main"] == OK:
            old = f["K09_main_届いた物"]
            if old:
                have = dict(got); got = [(x.split(" ")[0], x.split(" ")[1] if " " in x else have.get(x, "")) for x in old.split("、")]; text = old
            else: text = "、".join(n if "帯" in n else f"{n} {v}" for n, v in got)
            prices = "、".join(v or "値段なし" for _n, v in got); why = "届いた物: " + "、".join(f"{n}({v or '値段なし'})" for n, v in got)
        elif f["K09_main"] == NG: why = "4時間足・日足の線にも戻りの帯にも届いていない"
        out.append({"id": i, **{k: o[k] for k in FA_COLS}, "K09_main": f["K09_main"], "K09_main_届いた物": text, "K09_main_届いた値段": prices, "K09_main_理由": why,
                    "_k31": f["K31_main"]})
    X = pd.DataFrame(out).astype(str)
    # 確かめ: 30 行
    fa = A.rd("step_fa_cols.csv.gz").set_index("id"); fa2 = A.rd("step_fa2_cols.csv.gz").set_index("id")
    check = [i for i in X.id if i not in NEW]; assert len(check) == 30
    Y = X.set_index("id"); bad = {}
    for k in OUT_COLS + ["_k31"]:
        now = fa[k] if k in FA_COLS else fa2["K31_main" if k == "_k31" else k]
        diff = [i for i in check if Y.at[i, k] != now[i]]
        if diff: bad[k] = (len(diff), diff[:3], [(Y.at[i, k][:60], now[i][:60]) for i in diff[:2]])
    print("30行と今の表の違い", bad or 0, "比べた列", len(OUT_COLS) + 1)
    print("4行の K31_main は今の表と同じ", all(Y.at[i, "_k31"] == fa2.at[i, "K31_main"] for i in NEW))
    if bad: return
    N = X[X.id.isin(NEW)].drop(columns="_k31"); assert len(N) == 4
    head = "# 実験。観測専用 / 売買未使用。手順FA2。増えた 4 行の列。列: id," + ",".join(OUT_COLS) + "(K06_new〜K01_why は step_fa_cols の列、K09_* は step_fa2_cols の列)。作り方 code/step_fa2_add4.py。勝ち負けは無い。\n"
    (TAB / "step_fa2_add4.csv.gz").write_bytes(gzip.compress((head + N.to_csv(index=False)).encode(), mtime=0))
    print(N.drop(columns=["K01_why"]).to_string(index=False))


main()
