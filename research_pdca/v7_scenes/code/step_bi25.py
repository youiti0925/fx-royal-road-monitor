"""実験・観測専用。手順BI25(決め92・96): K25 の「2 本の線の間にいたら ×」を、場面の足の自分の 2 本の経路でも収束する型(step_dn_cols の CONV)だけに当てる。
決め92 の消えた同値の山谷も足す。step_fs13.one(今の表を作ったプログラム)をそのまま行ごとに呼ぶ(step_fs13.py は書き換えない)。勝ち負けは読まない。
python -B code/step_bi25.py part on|off i n 秒 / write / cut i n 秒     控え: scratchpad/bi_tie/"""
import gzip, hashlib, pickle, re, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; sys.path.insert(0, str(HERE / "code"))
W = Path("/tmp/claude-0/s/297670254253/scratchpad/bi_tie"); ARG = sys.argv[1:]; sys.argv = sys.argv[:1]
import step_bi_tie_hook as HK
HK.ON["tie"] = bool(ARG) and ARG[0] in ("part", "cut") and (ARG[0] == "cut" or ARG[1] == "on")
MODE = {"96": HK.ON["tie"]}
import step_fs13 as S
G, F, C, np, pd, OK, NG, NA = S.G, S.F, S.C, S.np, S.pd, S.OK, S.NG, S.NA
LAST = {"src": ""}
_fl, _fp, _k25 = F.fix_lines, F.fix_path, S.k25_now


def fix_lines(d, X, i):
    got = _fl(d, X, i); LAST["src"] = got[3]; return got


# K25(この下の関数がこの項目を決める所か部品)
def fix_path(d, X, r, tf, U, D, old):
    v, w = _fp(d, X, r, tf, U, D, old)
    if MODE["96"] and LAST["src"] == "線" and v == NG and "間にいる" in w:
        T, _s = C.when(r); name = C.pattern_lines(d, T, tf)[0]
        if name not in X["CONV"]: return NA, f"2 本の線の間にいるが、収束する形ではない({name})ので見ない(決め96)"
    return v, w


def k25_now(d, d2, X, r):
    LAST["src"] = ""; return _k25(d, d2, X, r)


F.fix_lines, F.fix_path, S.k25_now = fix_lines, fix_path, k25_now


def pack(o):
    return dict(K25=o["k25"]["new"], K25_理由=o["k25"]["why"], **{k: o["new"]["new"][k] for k in ("K33", "K34", "K38", "K39")},
                why={k: o["new"]["why"][k] for k in ("K33", "K34", "K38", "K39")}, rev=o["rev"][2]["K33_逆向きの型の抜け"])


def env():
    c, old, Y, d, d2, X, T3, base = G.context()
    rows = {r["id"]: r for r in c["M"].to_dict("records")}
    one = lambda dd, dd2, i: pack(S.one(dd, X, rows[i], c, old, Y, T3, dict(base[i], _d2=dd2)))
    return rows, d, d2, one


def part(mode, i, n, sec):
    p = W / f"k25{mode}_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    rows, d, d2, one = env(); R = list(rows)[i::n]; t0 = last = time.time()
    for x in R:
        if x in done: continue
        if time.time() - t0 > sec: break
        done[x] = one(d, d2, x)
        if time.time() - last > 10: p.write_bytes(pickle.dumps(done)); last = time.time()
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def got(mode):
    out = {}
    for p in W.glob(f"k25{mode}_*.pkl"): out.update(pickle.loads(p.read_bytes()))
    return out


def write():
    T = pd.read_csv(TAB / "step_fs13_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
    new, off = got("on"), got("off"); assert len(new) == len(off) == len(T) == 2892, (len(new), len(off))
    bad = {c: [x for x in T.id if off[x][k] != T.set_index("id").at[x, c]] for c, k in (("K25_main", "K25"), ("K25_理由", "K25_理由"), ("K33_main", "K33"), ("K34_main", "K34"), ("K38_main", "K38"), ("K39_main", "K39"), ("逆の型_main", "rev"))}
    print("切り替えを切った時と step_fs13_cols の違い", {c: len(v) for c, v in bad.items()}); assert not any(bad.values())
    Y = T[["id", "形", "組_合わせ", "K25_main", "K25_理由", "K25_内訳", "K25_state"]].copy()
    for k, x in enumerate(Y.id):
        if new[x]["K25_理由"] == off[x]["K25_理由"] and new[x]["K25"] == off[x]["K25"]: continue
        why = new[x]["K25_理由"]; m = re.search(r"状態=([^、)]+)", why)
        Y.at[k, "K25_main"], Y.at[k, "K25_理由"], Y.at[k, "K25_内訳"], Y.at[k, "K25_state"] = new[x]["K25"], why, m[1] if m else "", m[1] if m else ""
    for c in ("K25_main", "K25_理由"): Y[f"前の_{c}"] = T[c].to_numpy()
    out = TAB / "step_bi25_cols.csv.gz"; assert not out.exists()
    head = "# 実験・観測専用 / 売買未使用。手順BI25(決め92・96)。step_fs13_cols の K25 の列の作り直し: 2 本の線の間で × は収束する型だけ。消えた同値の山谷も足した。前の値は 前の_ の列。K33 K34 K38 K39 逆の型も同じ回で数え直した(違いは step_bi25_diff.csv)。code/step_bi25.py。勝ち負けは無い。\n"
    out.write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    rows = []
    for x, grp in zip(T.id, T.組_合わせ):
        a, b = off[x], new[x]
        for k in ("K25", "K33", "K34", "K38", "K39", "rev"):
            wa, wb = (a["K25_理由"], b["K25_理由"]) if k == "K25" else (a["why"].get(k, ""), b["why"].get(k, ""))
            if a[k] != b[k] or wa != wb: rows.append(dict(id=x, 組=grp, 項目="逆の型" if k == "rev" else k, 前=a[k], 後=b[k], 理由の数字=wb))
    D = pd.DataFrame(rows, columns=["id", "組", "項目", "前", "後", "理由の数字"]); D.to_csv(TAB / "step_bi25_diff.csv", index=False)
    ch = D[D.前 != D.後]; print("答えが変わる", ch.groupby(["項目", "組", "前", "後"]).size().to_dict()); print("文だけ変わる", D[D.前 == D.後].groupby("項目").size().to_dict())
    held = set(re.findall(r"\b(?:R|X|BL)\d{4}(?:_cf)?\b", next(l for l in (HERE / "FINAL20B.md").read_text().splitlines() if l.startswith("- 20 場面:"))))
    m = ch[(ch.組 == "主")]; print("主で変わる(取ってある 20 は出さない)", [(r.id, r.項目, r.前, r.後) for r in m.itertuples() if r.id.replace("_cf", "") not in {h.replace("_cf", "") for h in held}][:20], "取ってある分", int(m.id.isin(held).sum()))


def cut(i, n, sec):
    p = W / f"k25cut_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    D = pd.read_csv(TAB / "step_bi25_diff.csv", dtype=str, keep_default_na=False); new = got("on")
    ids = sorted(set(D[D.前 != D.後].id), key=lambda x: hashlib.sha256(x.encode()).hexdigest())[:20]
    ids += sorted((x for x in new if x not in ids), key=lambda x: hashlib.sha256(x.encode()).hexdigest())[:40 - len(ids)]
    rows, d, d2, one = env(); read = S.read; t0 = time.time()
    def trim(q, t):
        end = {k: q.end[k][:q.n_at(k, t)] for k in q.end}; arr = {k: tuple(v[:len(end[k])] for v in q.arr[k]) for k in q.arr}
        z = read.D(arr, end, q.X["atr"]); z.off = q.off; return z
    for x in ids[i::n]:
        if x in done: continue
        if time.time() - t0 > sec: break
        t = np.datetime64(rows[x]["入る時刻_utc"][:16], "ns"); got_ = one(trim(d, t), trim(d2, t), x)
        done[x] = [k for k in ("K25", "K25_理由", "K33", "K34", "K38", "K39", "rev") if got_[k] != new[x][k]]
        p.write_bytes(pickle.dumps(done))
    print("後の足を消した", len(done), "/", len(ids[i::n]), "違う行", sum(bool(v) for v in done.values()), sorted({k for v in done.values() for k in v}))


if __name__ == "__main__":
    if ARG[0] == "part": part(ARG[1], int(ARG[2]), int(ARG[3]), float(ARG[4]))
    elif ARG[0] == "write": write()
    else: cut(int(ARG[1]), int(ARG[2]), float(ARG[3]))
