"""実験・観測専用。手順BI39(決め100): 骨組み(old_port.swings の並び)で山と谷が同じ足の時、陽線は谷→山、陰線は山→谷、寄り引けが同じなら両方数えない。
old_port.py は書き換えず、読み込み後の swings を差し替える。今の表を作る step_fs13.one をそのまま行ごとに呼ぶ。勝ち負けは読まない。
python -B code/step_bi39.py part on|off i n 秒 / write / cut i n 秒     控え: scratchpad/bi39/"""
import gzip, hashlib, importlib.machinery as IM, pickle, re, sys, time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; sys.path.insert(0, str(HERE / "code"))
W = Path("/tmp/claude-0/s/297670254253/scratchpad/bi39"); ARG = sys.argv[1:]; sys.argv = sys.argv[:1]
ON = {"v": bool(ARG) and (ARG[0] == "cut" or (ARG[0] == "part" and ARG[1] == "on"))}
CTX = {"oc": None}
LOG = []                                                   # 1 回の呼び出しごと: (どの部品, 足, 陽, 陰, 同, 鏡で違う)


# K39(この下の関数がこの項目を決める所か部品)
def reorder(out, o, c):
    ties = [0, 0, 0]; res = []; k = 0
    while k < len(out):
        if k + 1 < len(out) and out[k][0] == out[k + 1][0]:
            i = out[k][0]; H, L = out[k], out[k + 1]; assert H[2] == "H" and L[2] == "L"
            if c[i] > o[i]: res += [L, H]; ties[0] += 1
            elif c[i] < o[i]: res += [H, L]; ties[1] += 1
            else: ties[2] += 1
            k += 2
        else:
            res.append(out[k]); k += 1
    return res, ties


def wrap_swings(op):
    if getattr(op, "_bi39", False): return
    orig = op.swings

    def swings(pr, s, e, *a, **kw):
        out = orig(pr, s, e, *a, **kw)
        if CTX["oc"] is None: return out
        o, c = CTX["oc"]; assert s == 0 and len(pr.h) == len(o) == e
        res, ties = reorder(out, o, c); CTX["ties"] = ties
        return res if ON["v"] else out
    op.swings, op._bi39 = swings, True


def mirrored(d, tf):
    o, h, l, c = d.arr[tf][:4]
    return SimpleNamespace(arr={tf: (300 - o, 300 - l, 300 - h, 300 - c)})


def wrap_skel(m, name):
    orig = getattr(m, name); dr_style = name == "skeleton"

    def run(DR, d, tf, n, first, rest):
        wrap_swings(DR.old_port); s = max(0, first - 20)
        CTX["oc"] = (d.arr[tf][0][s:n], d.arr[tf][3][s:n]); CTX["ties"] = [0, 0, 0]
        try:
            got = orig(d, tf, n, first) if dr_style else orig(DR, d, tf, n, first, *rest)
            return got, CTX["ties"]
        finally:
            CTX["oc"] = None

    def f(*a):
        if dr_style: DR, (d, tf, n, first), rest = m, a, ()
        else: DR, d, tf, n, first, *rest = a
        got, ties = run(DR, d, tf, n, first, rest)
        mir, _t = run(DR, mirrored(d, tf), tf, n, first, rest)
        flip = lambda z: sorted((i, round(300 - p, 6), "L" if k == "H" else "H") for i, p, k in z)
        same = flip(got[0]) == sorted((i, round(p, 6), k) for i, p, k in mir[0])
        LOG.append((name, tf, *ties, not same))
        return got
    setattr(m, name, f)


_ex = IM.SourceFileLoader.exec_module


def exec_module(self, m):
    _ex(self, m)
    n = Path(self.path).name
    if n == "step_dr_cols.py": wrap_skel(m, "skeleton")
    if n in ("step_fb2.py", "step_fb5.py"): wrap_skel(m, "skel")


IM.SourceFileLoader.exec_module = exec_module
import step_fs13 as S
G, C, np, pd = S.G, S.C, S.np, S.pd
ITEMS = ("K25", "K33", "K34", "K38", "K39")


def pack(o):
    v = dict(K25=o["k25"]["new"], **{k: o["new"]["new"][k] for k in ITEMS[1:]}, rev=o["rev"][2]["K33_逆向きの型の抜け"])
    v["why"] = dict(K25=o["k25"]["why"], **{k: o["new"]["why"][k] for k in ITEMS[1:]})
    return v


def env():
    c, old, Y, d, d2, X, T3, base = G.context()
    rows = {r["id"]: r for r in c["M"].to_dict("records")}

    def one(dd, dd2, i):
        LOG.clear(); v = pack(S.one(dd, X, rows[i], c, old, Y, T3, dict(base[i], _d2=dd2))); v["log"] = list(LOG); return v
    return rows, d, d2, one


def part(mode, i, n, sec):
    p = W / f"{mode}_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    rows, d, d2, one = env(); R = list(rows)[i::n]; t0 = last = time.time()
    for x in R:
        if x in done: continue
        if time.time() - t0 > sec: break
        done[x] = one(d, d2, x)
        if time.time() - last > 10: p.write_bytes(pickle.dumps(done)); last = time.time()
    p.write_bytes(pickle.dumps(done)); print("part", mode, i, len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def got(mode):
    out = {}
    for p in W.glob(f"{mode}_*.pkl"): out.update(pickle.loads(p.read_bytes()))
    return out


def write():
    T = pd.read_csv(TAB / "step_fs13_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
    new, off = got("on"), got("off"); assert len(new) == len(off) == len(T) == 2892, (len(new), len(off))
    I = T.set_index("id")
    bad = {k: sum(off[x][k] != I.at[x, f"{k}_main"] for x in T.id) for k in ITEMS}
    tail = lambda t: t.partition("。")[2]
    bad["K39理由(型の呼び名より後ろ)"] = sum(tail(off[x]["why"]["K39"]) != tail(I.at[x, "K39_理由"]) for x in T.id)
    # 型の呼び名は表を作る時に付け替えているので、頭(見る型=…)は今の表の文をそのまま使う
    text = lambda x: I.at[x, "K39_理由"] if tail(off[x]["why"]["K39"]) == tail(new[x]["why"]["K39"]) else I.at[x, "K39_理由"].partition("。")[0] + "。" + tail(new[x]["why"]["K39"])
    bad["逆の型"] = sum(off[x]["rev"] != I.at[x, "逆の型_main"] for x in T.id)
    print("切り替えを切った時と step_fs13_cols の違い", bad); assert not any(bad.values())
    Y = T[["id", "形", "組_合わせ"]].copy()
    Y["K39_main"] = [new[x]["K39"] for x in T.id]; Y["K39_理由"] = [text(x) for x in T.id]
    Y["K39_内訳"] = [(m[1] if (m := re.search(r"照らした (\d+/\d+)", new[x]["why"]["K39"])) else "") for x in T.id]
    tie = lambda x: next((l[2:5] for l in reversed(new[x]["log"]) if l[0] == "skel"), None)
    for j, nm in enumerate(("陽線", "陰線", "寄り引け同じ")): Y[f"K39_骨組みの同じ足_{nm}"] = [("" if tie(x) is None else tie(x)[j]) for x in T.id]
    Y["前の_K39_main"] = T["K39_main"].to_numpy(); Y["前の_K39_理由"] = T["K39_理由"].to_numpy()
    out = TAB / "step_bi39_cols.csv.gz"; assert not out.exists()
    head = "# 実験・観測専用 / 売買未使用。手順BI39(決め100)。骨組みで山と谷が同じ足の時: 陽線は谷→山、陰線は山→谷、寄り引けが同じなら数えない。前の値は 前の_ の列。code/step_bi39.py。勝ち負けは無い。\n"
    out.write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    rows = []
    for x, grp in zip(T.id, T.組_合わせ):
        a, b = off[x], new[x]
        for k in (*ITEMS, "rev"):
            wa, wb = (a["why"].get(k, ""), b["why"].get(k, ""))
            if a[k] != b[k] or wa != wb: rows.append(dict(id=x, 組=grp, 項目="逆の型" if k == "rev" else k, 前=a[k], 後=b[k], 理由の数字=wb))
    D = pd.DataFrame(rows, columns=["id", "組", "項目", "前", "後", "理由の数字"]); D.to_csv(TAB / "step_bi39_diff.csv", index=False)
    ch = D[D.前 != D.後]; print("答えが変わる", ch.groupby(["項目", "組", "前", "後"]).size().to_dict()); print("文だけ変わる", D[D.前 == D.後].groupby("項目").size().to_dict())
    for m, v in (("on", new), ("off", off)):
        L = [l for q in v.values() for l in q["log"]]
        print(m, "骨組みの呼び出し", pd.Series([l[0] for l in L]).value_counts().to_dict(), "同じ足があった回", sum(sum(l[2:5]) > 0 for l in L), "裏返して違う", sum(l[5] for l in L), pd.Series([(l[0], l[1]) for l in L if l[5]], dtype=object).value_counts().to_dict())
    held = set(re.findall(r"\b(?:R|X|BL)\d{4}(?:_cf)?\b", next(l for l in (HERE / "FINAL20B.md").read_text().splitlines() if l.startswith("- 20 場面:"))))
    print("変わる行(取ってある 20 は出さない)", [(r.id, r.組, r.項目, r.前, r.後) for r in ch.itertuples() if r.id not in held], "取ってある分", int(ch.id.isin(held).sum()))


def cut(i, n, sec):
    p = W / f"cut_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    D = pd.read_csv(TAB / "step_bi39_diff.csv", dtype=str, keep_default_na=False); new = got("on")
    ids = sorted(set(D[D.前 != D.後].id), key=lambda x: hashlib.sha256(x.encode()).hexdigest())[:20]
    ids += sorted((x for x in new if x not in ids), key=lambda x: hashlib.sha256(x.encode()).hexdigest())[:40 - len(ids)]
    rows, d, d2, one = env(); read = S.read; t0 = time.time()

    def trim(q, t):
        end = {k: q.end[k][:q.n_at(k, t)] for k in q.end}; arr = {k: tuple(v[:len(end[k])] for v in q.arr[k]) for k in q.arr}
        z = read.D(arr, end, q.X["atr"]); z.off = q.off; return z
    for x in ids[i::n]:
        if x in done: continue
        if time.time() - t0 > sec: break
        t = np.datetime64(rows[x]["入る時刻_utc"][:16], "ns"); g = one(trim(d, t), trim(d2, t), x)
        done[x] = [k for k in (*ITEMS, "rev") if g[k] != new[x][k]]
        p.write_bytes(pickle.dumps(done))
    print("後の足を消した", len(done), "/", len(ids[i::n]), "違う行", sum(bool(v) for v in done.values()), sorted({k for v in done.values() for k in v}))


if __name__ == "__main__":
    if ARG[0] == "part": part(ARG[1], int(ARG[2]), int(ARG[3]), float(ARG[4]))
    elif ARG[0] == "write": write()
    else: cut(int(ARG[1]), int(ARG[2]), float(ARG[3]))
