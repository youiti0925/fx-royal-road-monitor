"""実験。観測専用 / READY通知不可 / 売買未使用。手順DE の後半: 1 場面 1 行の結果の表と、似ている相手 20 個をつないだ表、くじ引き。割合・勝率・合計は出さない。表の中身は画面に出さない。
CASEBOOK_PLAN「並列でやる形」。足の読み方と出る側の値段は step_dd_motion(係 BB の道具)を呼ぶ。見る長さは同じ(入ってから 1 分足 1440 本まで)。
BB の表は損切り・利確に届く足を書いていないので、どちらに着いたかはここで 1 分足を読み、BB の表と本数・一番伸びた所が合うかを確かめる。
(a) 得 / 損切り / どちらも無し: 損切り幅と同じ得と損切り、どちらが先(同じ分は損切り)。利確は見ない。
(b) 損切りに着く分より前に伸びた一番大きい所 ÷ 損切り幅。(c) 利確 / 損切り / どちらも無し と、その時刻。
AI が決めた所(仮): 見終わった時刻 = 損切りに着いた分か 1440 本目の終わり((a)(b)(c) が全部決まる時刻)。相手はこれが今の入る時刻より前の物だけ。
相手は同じ入り方の中だけ(線 / 三角・今の形 / 三角・確かめ後)。最後の 20(FINAL32.md)は結果を空にし、相手にも今の場面にもしない。
python3 -B step_de_after.py result / near / draw"""
import gzip
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7deab", HERE / "code/step_de_build.py"); M = _load("v7deam", HERE / "code/step_dd_motion.py")
Q, CS, np, pd, TAB = B.Q, B.CS, B.np, B.pd, B.TAB
RESULT, NEAR, DRAW = TAB / "step_de_result_after.csv.gz", TAB / "step_de_near_after.csv.gz", TAB / "step_de_draw.csv"
KINDS = ("線", "三角・今の形", "三角・確かめ後")
MAXB, SEED_DRAW, N = 1440, 20270133, 20


def final20():
    return set(_load("v7deaf", HERE / "code/step_co_find.py").FINAL)


def levels():
    """id -> (入る値段, 損切り, 利確)"""
    y = Q.read("step_cy_trades.csv.gz"); y = y[y.CY != "落ちた"]
    C = Q.read("step_cx2_tri_confirmed.csv.gz"); C = C[C["確かめ_2倍以上"] == "○"]
    L = {r.id: (r.入る値段, r.損切り, r.利確) for r in y.itertuples()}
    L.update({f"{i}_cf": (a, b, c) for i, a, b, c in zip(C.id, C["確かめ_入る値段"], C["確かめ_損切り"], C["確かめ_利確"])})
    return L


def outcome(m1, t, side, t0, px, sl, tp):
    s = 1 if side == "買い" else -1
    entry, stop, take = s * float(px), s * float(sl), s * float(tp); risk = entry - stop; assert risk > 0 and take > entry
    a = int(np.searchsorted(t, np.datetime64(t0))); q = M.side_frame(m1.iloc[a:a + MAXB], s)
    h, l, T = q.h.values, q.l.values, q.t.values + np.timedelta64(1, "m"); n = len(q); full = n == MAXB
    first = lambda w: int(np.argmax(w)) if w.any() else n
    js, jt, jr = first(l <= stop), first(h >= take), first(h >= entry + risk - 1e-9)
    end = lambda j: str(T[j])[:16].replace("T", " ")
    o = dict(a="", b_倍="", c="", c_終わった時刻="", 見終わった時刻="", 切れ="")
    if jr < js: o["a"] = "得"
    elif js < n: o["a"] = "損切り"
    elif full: o["a"] = "どちらも無し"
    if js < n or full: o.update(b_倍=f"{max(0.0, (h[:js].max() - entry) / risk) if js else 0.0:.3f}", 見終わった時刻=end(min(js, n - 1)))
    else: o["切れ"] = "期間の終わりで切れた"
    if min(js, jt) < n: j = min(js, jt); o.update(c="損切り" if js <= jt else "利確", c_終わった時刻=end(j))
    elif full: o.update(c="どちらも無し", c_終わった時刻=end(n - 1))
    k = min(js, jt, n)                                      # BB の表と比べる所
    return o, k, (max(0.0, (h[:k].max() - entry) / risk) if k else None)


def result():
    Mn, _C = B.targets(); W = B.read_table(); assert list(W.index) == list(Mn.index)
    L, F = levels(), final20(); m1 = M.load_m1(); t = m1.t.values; assert m1.t.max() < pd.Timestamp("2024-02-01")
    bb = pd.concat([pd.read_csv(TAB / f"step_dd_all_after_{k}.csv.gz", usecols=["id", "best_R"]) for k in range(4)])
    cnt, best = bb.groupby("id").size(), bb.groupby("id").best_R.max()
    out, bad, checked = [], 0, 0
    for r in Mn.itertuples(index=False):
        head = dict(id=r.id, 入り方=r.入り方, 最後の20="○" if r.元id in F else "")
        if r.元id in F: out.append({**head, "理由": "最後の 20 なので結果を出さない"}); continue
        o, k, mb = outcome(m1, t, r.side, pd.Timestamp(r.入る時刻_utc), *L[r.id])
        out.append({**head, **o, "理由": o["切れ"]})
        if r.入り方 != "三角・確かめ後":
            checked += 1; bad += int(cnt.get(r.id, 0)) != k or (k > 0 and abs(best[r.id] - max(mb, 0)) > .0061 and not (best[r.id] <= 0 and mb == 0))
    R = pd.DataFrame(out).fillna("")
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DE: 1 場面 1 行の入った後の結果。code/step_de_after.py\n"
    RESULT.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), "結果が空の行", R[R.a.eq("") | R.c.eq("")].理由.value_counts().to_dict(), "| BB の表と比べた", checked, "本数か伸びが合わない", bad)


def read(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


class TriNear(CS.Near):
    """三角だけの相手。骨組みは「度合いの測り方 3」(step_cj_find.Tris の 5 つ同じ重み、0% の基準は前のまま)。ほかは線と同じ。"""

    def __init__(self, W, base, tris, parts):
        W = W.reset_index(drop=True); self.ids = W.id.values.astype(str); self.pos = {v: k for k, v in enumerate(self.ids)}
        self.t = pd.to_datetime(W.入る時刻_utc).values.astype("datetime64[m]"); self.day = self.t.astype("datetime64[D]")
        self.X = {"勢い": W[Q.M5C].replace("", "nan").values.astype(float)}; self.weight = {"勢い": np.ones(Q.N5)}
        self.dir = np.array([list(a + b) for a, b in zip(W.pos_str, W.slope_str)])
        self.words = {"言葉": np.array([(s.split(" → ") if s else [""] * 5) for s in W.words5])}
        self.no_ab = np.ones(len(W), bool); self.has_words = W.words5.values != ""; self.base = base
        num = lambda *c: W[list(c)].values.astype(float)
        piv = [B.json.loads(s) for s in W.tri_pivots]; assert all(len(p) == 5 for p in piv)
        self.T = {"傾き": num("tri_a_u", "tri_a_o"), "縮み": num("tri_b"), "残り": num("tri_c"), "山谷": np.array([[[v["p"], v["q"]] for v in p] for p in piv]), "抜け足": num("tri_e_body", "tri_e_rng")}
        self.tris, self.parts = tris, parts

    def scores(self, i, method):
        if method != "骨組み": return super().scores(i, method)
        j = self.pos[i]
        return np.stack([100 * (1 - self.tris.dist(n, self.T[n], self.T[n][j]) / self.tris.base[n]) for n in self.parts], 1).mean(1)


def finders():
    W = B.read_table().reset_index(drop=True); CO = _load("v7deac", HERE / "code/step_co_find.py")
    base = CS.Near().base                                   # 勢いの 0% の基準は前の表(2483)のまま
    tris = CO.CJF["Tris"](); parts = CO.CJF["PARTS"]
    S = {"線": CS.Near(ways=W[W.入り方 == "線"], pre=W, base=base)}
    for k in KINDS[1:]: S[k] = TriNear(W[W.入り方 == k], base, tris, parts)
    return W, S


def near():
    W, S = finders(); R = read(RESULT).set_index("id")
    ends = pd.to_datetime(R.見終わった時刻[R.見終わった時刻 != ""])          # 最後の 20 と切れた行は入らない
    rows, short = [], {}
    for kind, s in S.items():
        e = pd.to_datetime(ends.reindex(s.ids)).values.astype("datetime64[m]")
        for j, i in enumerate(s.ids):
            if R.at[i, "最後の20"]: continue
            n_all = int(((s.t <= s.t[j] - CS.H24) & ~np.isnat(e) & (e <= s.t[j])).sum())
            rows.append((i, kind, "全部", "", "", "", n_all))
            for m in CS.METHODS + ("新しい",):
                g = s.near(i, m, ends); key = (kind, m)
                c = short.setdefault(key, [0, 0, 0])            # [今の場面の数, 20 に足りない, 比べられない]
                c[0] += 1
                if g is None: c[2] += 1; continue
                c[1] += len(g) < N
                name = "ただ新しい" if m == "新しい" else m
                rows += [(i, kind, name, n + 1, "" if m == "新しい" else f"{v:.2f}", pid, "") for n, (pid, v) in enumerate(g)]
    X = pd.DataFrame(rows, columns=["id", "入り方", "表し方", "順位", "度合い", "相手id", "全部の数"])
    for col, src in (("相手_a", "a"), ("相手_b_倍", "b_倍"), ("相手_c", "c"), ("相手_c_終わった時刻", "c_終わった時刻")):
        X[col] = X.相手id.map(R[src]).fillna("")
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順DE: 似ている相手と結果。相手は同じ入り方の中、入る時刻が今の 24 時間以上前で、見終わった時刻が今の入る時刻以前。"
            "20 個は同じ日 1 つ。表し方=全部 の行は数だけ(中身は同じ決まりで日を絞らない全部。step_de_result_after から作れる)。code/step_de_after.py\n")
    NEAR.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("行", len(X))
    for k, v in short.items(): print(k[0], k[1], "今", v[0], "20個に足りない", v[1], "比べられない", v[2])


def draw():
    """無作為 24 場面の id。主の組(三角は今の形)、FINAL32.md の全部と、先を隠した 48 枚を除く。4 つの表し方のどれも相手が 3 つ以上ある場面から。"""
    W = B.read_table(); y = Q.read("step_cy_trades.csv.gz"); y = y[(y.CY != "落ちた") & (y.数える組 == "主")]
    fin = set(re.findall(r"\b(?:X\d{4}|R\d{4}|BL\d{4})\b", (HERE / "FINAL32.md").read_text()))
    hid = set(pd.read_csv(TAB / "step_dd_blind_key_after.csv", usecols=["id"]).id)
    X = read(NEAR); X = X[X.順位 != ""]; c = X[X.表し方 != "ただ新しい"].groupby(["id", "表し方"]).size()
    enough = c[c >= 3].groupby(level=0).size(); enough = set(enough[enough == 4].index)
    pool = [i for i in y.id if i not in fin and i not in hid]
    t = W.入る時刻_utc; rs = np.random.RandomState(SEED_DRAW); out = []
    for period, late in (("前", False), ("後", True)):
        z = sorted(i for i in pool if i in enough and (t[i] >= "2023-02-01") == late)
        out += [(i, period, W.入り方[i]) for i in rs.choice(z, 12, replace=False)]
        print(period, "引く元", len(z), "相手が足りず外れた", sum((t[i] >= "2023-02-01") == late for i in pool) - len(z))
    out = [out[k] for k in rs.permutation(len(out))]
    DRAW.write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順DE の無作為 24 場面。種 {SEED_DRAW}。code/step_de_after.py draw\n" + pd.DataFrame(out, columns=["id", "期間", "入り方"]).to_csv(index=False))
    print("FINAL32 の番号", len(fin), "隠した番号", len(hid), "引いた", len(out))


if __name__ == "__main__":
    dict(result=result, near=near, draw=draw)[sys.argv[1]]()
