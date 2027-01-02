"""実験。観測専用 / 売買未使用。手順EJ(決め 46): 戻りが浅い(j5)を、修正の記録 188 の決まりで全行作り直す -> tables/step_ej_j5c.csv.gz。勝ち負けは読まない。
決まり: 高値は抜けた足まで。戻しは高値の後だけ(高値の足の中は 1 分足で順番を見る)。戻し÷上げ が 0.5 より小さい時だけ ○(0.001 円の整数で比べる)。
抜けの時刻は今の主の表の「今の抜けの始まり」(step_fr5_brk の抜けの始まり、無い行は step_fo_cols の K27_抜けた足)。どちらにも無い行は前の抜けの時刻(列 抜けの元 に書く)。
列: 前の答え = 前の e2_j5 / 整数版 = step_ej_j5 / j5b_fix_今 = step_bw_fix の印 / 新しい答え = この決まり。戻し・上げの単位は 0.001 円。
python3 -B step_ej_j5c.py build | cut | other"""
import gzip, hashlib, importlib.util, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = TAB / "step_ej_j5c.csv.gz"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = _load("j5c_e2", "step_bj_e2.py"); MK = _load("j5c_marks", "step_marks.py")
B, A, np, pd = E.B, E.A, E.np, E.pd
UNK, OK, NG = "分からない", "○", "×"
M5 = np.timedelta64(5, "m")
USED = [("step_bj_e2", ["e2_status", "e2_t", "e2_j5"]), ("step_fr5_brk", ["抜けの始まり"]), ("step_fo_cols", ["K27_抜けた足"]), ("step_bw_fix", ["j5b_fix_mark"]), ("step_ej_j5", ["新しい答え"])]
I = lambda v: np.rint(np.asarray(v) * 1000).astype(np.int64)


def rd(n):
    return pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)


def inputs():
    """-> (行の表 id・e2_t・sg・抜け・抜けの元・前の抜け, 全行の順)"""
    T = E.read_out(); T = T[T.e2_status.isin(E.ENTER)].set_index("id")
    fo = dict(zip(*(rd("step_fo_cols")[c] for c in ("id", "K27_抜けた足")))); fr = dict(zip(*(rd("step_fr5_brk")[c] for c in ("id", "抜けの始まり"))))
    rows = {}
    for name in A.NAMES:
        X, _G, _ba, BA2, _BA3 = B.rows_of(name)
        for x in X.itertuples(index=False):
            if x.id not in T.index: continue
            G = _G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable")
            r = next(G.itertuples(index=False))
            old = BA2[x.id]["break_t"] if np.datetime64(r.time_utc, "ns") <= np.datetime64(r.after_touch_t, "ns") else ""
            brk, src = (fr[x.id], "fr5") if fr.get(x.id) else (fo[x.id], "fo_K27") if fo.get(x.id) else (old, "前の抜け")
            rows[x.id] = dict(id=x.id, Te=T.at[x.id, "e2_t"], sg=1 if x.side == "買い" else -1, brk=brk, src=src, old=old)
    assert set(rows) == set(T.index), (len(rows), len(T))
    return [rows[i] for i in T.index], T


def judge(d, m, q):
    """-> (新しい答え, 戻し, 上げ)"""
    end5 = d.end["M5"]; Te = np.datetime64(q["Te"], "ns"); sg = q["sg"]; bad = (UNK, "", "")
    if not q["brk"]: return bad
    brk = np.datetime64(q["brk"][:16], "ns"); n = int(np.searchsorted(end5, Te, "right")); ib = int(np.searchsorted(end5, brk, "left"))
    if not (ib < n and end5[ib] == brk): return bad
    _o, H, L, _c = d.arr["M5"]; lo = I(L if sg > 0 else H) * sg; hi = I(H if sg > 0 else L) * sg
    p = next((p for p in range(min(ib - 1, n - 3), max(ib - 2000, 2), -1) if lo[p] < lo[p - 1] and lo[p] < lo[p - 2] and lo[p] <= lo[p + 1] and lo[p] <= lo[p + 2]), None)
    if p is None: return bad
    a = p + int(np.argmax(hi[p:ib + 1])); rise = int(hi[a] - lo[p])
    if rise <= 0: return bad
    i0, i1 = np.searchsorted(m["t"], [end5[a] - M5, end5[a]])
    mh, ml, mc = (I(m["bh"][i0:i1]), I(m["bl"][i0:i1]), I(m["bc"][i0:i1])) if sg > 0 else (-I(m["bl"][i0:i1]), -I(m["bh"][i0:i1]), -I(m["bc"][i0:i1]))
    k = int(np.argmax(mh)); assert mh[k] == hi[a], ("1分足と5分足の高値が合わない", q["id"])
    after = min(int(mc[k]), *(int(v) for v in ml[k + 1:]), *(int(v) for v in lo[a + 1:n]), 10 ** 12)
    back = max(int(hi[a]) - after, 0)
    return (OK if 2 * back < rise else NG), back, rise


def table():
    return pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)


def data():
    m1, _c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    return m1, d, B.arrays(m1)


def build():
    Q, T = inputs(); m1, d, m = data()
    cur = rd("step_ej_j5").set_index("id")["新しい答え"]; bw = rd("step_bw_fix").set_index("id"); ev = rd("step_bn_events").set_index("id")["brk_t"]
    rows = []
    for q in Q:
        new, back, rise = judge(d, m, q); i = q["id"]
        rows.append({"id": i, "前の答え": T.at[i, "e2_j5"], "整数版": cur[i], "j5b_fix_今": bw.j5b_fix_mark[i] if i in bw.index else "", "新しい答え": new, "戻し": back, "上げ": rise,
                     "抜けの時刻": q["brk"][:16], "抜けの元": q["src"]})
    X = pd.DataFrame(rows)
    head = MK.write_head(TAB, USED) + "\n# 実験。観測専用 / 売買未使用。手順EJ(決め 46): 高値は抜けた足まで・戻しは高値の後だけ・0.5 より小さい時だけ ○。勝ち負けは無い。code/step_ej_j5c.py\n"
    new_bytes = (head + X.to_csv(index=False)).encode()
    if OUT.exists():
        a, b = (hashlib.sha256(x).hexdigest() for x in (gzip.decompress(OUT.read_bytes()), new_bytes))
        print("今の表", a, "\n作り直し", b, "\n同じ" if a == b else "\n違う")
    else: OUT.write_bytes(gzip.compress(new_bytes, mtime=0))
    D = rd("step_dw7_main"); main = set(D.id[(D["形"] == "e2") & (D["組_合わせ"] == "主")]); Z = X[X.id.isin(main)]
    print("行", len(X), "抜けの元", X.抜けの元.value_counts().to_dict(), "\n主", len(Z), "抜けの元", Z.抜けの元.value_counts().to_dict(), "答え", Z.新しい答え.value_counts().to_dict(),
          "前の e2_j5 と違う", int((Z.前の答え != Z.新しい答え).sum()))
    # 今の j5b_fix がある行との違いと理由(前の抜けの時刻 = step_bn_events の brk_t で同じ式をもう一度)
    why = {}; ex = {}
    byq = {q["id"]: q for q in Q}
    for r in X[X["j5b_fix_今"].isin([OK, NG])].itertuples(index=False):
        if r.新しい答え == r.j5b_fix_今: continue
        q = byq[r.id]; then = str(ev.get(r.id, ""))[:16]; old_ans = judge(d, m, dict(q, brk=then))
        if then != q["brk"][:16] and old_ans[0] == r.j5b_fix_今: k = "抜けの時刻が替わった(前の時刻なら同じ)"
        elif then != q["brk"][:16]: k = "抜けの時刻が替わり、前の時刻でも違う"
        elif old_ans[1] != "" and 2 * old_ans[1] == old_ans[2]: k = "ちょうど半分"
        else: k = "抜けの時刻は同じで違う(未確認)"
        why[k] = why.get(k, 0) + 1; ex.setdefault(k, []).append(r.id)
    has = X["j5b_fix_今"].isin([OK, NG])
    print("j5b_fix がある行", int(has.sum()), "(主", int((has & X.id.isin(main)).sum()), ") 違い", sum(why.values()), "主で", sum(i in main for v in ex.values() for i in v), why, {k: v[:3] for k, v in ex.items()})


def cut():
    Q, _T = inputs(); m1, d, m = data(); X = table().set_index("id"); A_, read = A, None; bad = []
    C = _load("j5c_rc4", "step_rc4_both.py"); read = C.read
    main = rd("step_dw7_main"); main = set(main.id[(main["形"] == "e2") & (main["組_合わせ"] == "主")])
    pool = [q for q in Q if q["id"] in main]; t0 = time.time()
    for k in sorted(np.random.RandomState(20270146).choice(len(pool), 40, replace=False)):
        q = pool[k]; Te = pd.Timestamp(q["Te"]); mm = m1[m1.t < Te].reset_index(drop=True); dc = read.prep(read.v5.C(mm, np.datetime64(Te, "ns")))
        got = [str(v) for v in judge(dc, B.arrays(mm), q)]; r = X.loc[q["id"]]
        if got != [r["新しい答え"], r["戻し"], r["上げ"]]: bad.append((q["id"], got, r["新しい答え"]))
    print("入る時刻より後の足を消して 40 行(主): 違い", len(bad), bad[:5], round(time.time() - t0), "秒")


def other():
    """5 分足も 1 分足から pandas で作り直し、戻しは高値の分より後の 1 分足を順に全部見る書き方。"""
    X = table().set_index("id"); Q, _T = inputs(); m1 = A.load()[0]
    t = m1.t.values.astype("datetime64[ns]"); bh, bl, bc = (I(m1[c].values) for c in ("BidHigh", "BidLow", "BidClose"))
    g = m1.set_index("t").resample("5min", label="right", closed="left").agg({"BidHigh": "max", "BidLow": "min"}).dropna()
    e = g.index.values.astype("datetime64[ns]"); GH, GL = I(g.BidHigh.values), I(g.BidLow.values); bad = []
    for q in Q:
        want = (UNK, "", "")
        if q["brk"]:
            sg = q["sg"]; Te = np.datetime64(q["Te"], "ns"); brk = np.datetime64(q["brk"][:16], "ns")
            hi, lo = (GH, GL) if sg > 0 else (-GL, -GH); last = int(np.searchsorted(e, Te, "right")) - 1; ib = int(np.searchsorted(e, brk, "left"))
            if ib <= last and e[ib] == brk:
                p = next((k for k in range(min(ib - 1, last - 2), max(ib - 2000, 2), -1) if lo[k] < min(lo[k - 1], lo[k - 2]) and lo[k] <= min(lo[k + 1], lo[k + 2])), None)
                if p is not None:
                    top = max(range(p, ib + 1), key=lambda k: (hi[k], -k))
                    if hi[top] > lo[p]:
                        s0, s1, s2 = np.searchsorted(t, [e[top] - M5, e[top], e[last]])
                        a, b, c = (bh, bl, bc) if sg > 0 else (-bl, -bh, -bc)
                        k = s0 + int(np.argmax(a[s0:s1])); rest = b[k + 1:s2]
                        back = max(int(a[k]) - min(int(c[k]), int(rest.min()) if len(rest) else int(c[k])), 0); up = int(a[k] - lo[p])
                        want = (OK if back * 2 < up else NG, back, up)
        r = X.loc[q["id"]]
        if [str(v) for v in want] != [r["新しい答え"], r["戻し"], r["上げ"]]: bad.append((q["id"], want, (r["新しい答え"], r["戻し"], r["上げ"])))
    print("別の書き方", len(Q), "行: 違い", len(bad), bad[:5])


if __name__ == "__main__":
    {"build": build, "cut": cut, "other": other}[sys.argv[1]]()
