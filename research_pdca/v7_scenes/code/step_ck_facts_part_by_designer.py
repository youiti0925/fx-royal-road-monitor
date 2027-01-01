"""実験。観測専用 / 売買未使用。step_ck_facts.calc をそのまま、行を時刻の順に n 個に分けて並列で呼ぶだけ(式は変えない)。勝ち負けは読まない。
python -B step_ck_facts_part_by_designer.py part k n [秒] | merge n | left n   途中は scratchpad/ck_facts_part/k_n.pkl"""
import importlib.util, pickle, sys, time
from pathlib import Path
H = Path(__file__).resolve().parent; W = Path("/tmp/claude-0/s/297670254253/scratchpad/ck_facts_part"); W.mkdir(exist_ok=True)
av = sys.argv[1:]; sys.argv = ["x"]
sp = importlib.util.spec_from_file_location("ckfacts", H / "step_ck_facts.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
R = m.rd(m.BASE); tf = m.tf_of(); t0 = time.time()


def fast():
    """calc が読まない物(場面の線・斜め線・型・首・壁・1時間足と15分足の水平線の細かい列)を作らない。4時間足の水平線は値段だけ(read.levels と同じ山谷・同じ窓)。元の版と違わないかは check で照らす。"""
    C = m.C; rd_ = C.read; np = m.np
    def levels(d, T, raw=False):
        t = "H4"; off = d.off.get(t, 0); n = d.n_at(t, T); k = n - off; a = max(0, k - rd_.LEVEL_LOOK[t]); _, h, l, _ = d.arr[t]; A, B = rd_.pivots(d, t)
        return [dict(tf=t, px=float(px[q])) for P, px in ((A, h), (B, l)) for q in sorted(P) if a <= q - off and q - off + rd_.WING[t] <= k - 1]
    rd_.levels = levels; rd_.merge = lambda x: []; rd_.slants = lambda *a: []; rd_.pattern = lambda *a: None; rd_.add_pattern_lines = lambda *a: None
    rd_.necks = lambda *a: []; rd_.walls = lambda *a: []; C.line_of = lambda *a: None; C.h4_void = lambda *a: None


if av[0] in ("fast", "check"):
    fast(); d = m.N1.F.load(m.N1.BI.CACHE); daily = m.N2.M.data()["daily"]
    go = lambda r: m.calc(d, daily, r["入る時刻_utc"][:16], 1 if r["向き"] == "買い" else -1, tf[r["id"][:-3] if r["id"].endswith("_cf") else r["id"]])
    if av[0] == "check":
        old = {}
        for p in W.glob("[0-9]_3.pkl"): old.update(pickle.loads(p.read_bytes()))
        q = m.WORK.parent / "ck_facts_all.pkl"; old.update(pickle.loads(q.read_bytes()) if q.exists() else {})
        bad = []; n = 0
        for r in R.to_dict("records"):
            if r["id"] in old and time.time() - t0 < 100:
                n += 1; g = go(r)
                if g != old[r["id"]]: bad.append((r["id"], {k: (old[r["id"]].get(k), v) for k, v in g.items() if old[r["id"]].get(k) != v}))
        print("元の版がある行", len(old), "照らした", n, "違い", len(bad), bad[:3], f"{time.time() - t0:.0f}秒"); sys.exit()
    k, n = int(av[1]), int(av[2]); p = W / f"f{k}_{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    q = R.iloc[len(R) * k // n:len(R) * (k + 1) // n].to_dict("records")
    for r in q:
        if r["id"] in done: continue
        if time.time() - t0 > (float(av[3]) if len(av) > 3 else 100): break
        done[r["id"]] = go(r)
        if len(done) % 20 == 0: p.write_bytes(pickle.dumps(done)); print(k, len(done), "/", len(q), f"{time.time() - t0:.0f}秒", flush=True)
    p.write_bytes(pickle.dumps(done)); print(k, len(done), "/", len(q), f"{time.time() - t0:.0f}秒"); sys.exit()
R["_o"] = (~(R["組_合わせ"].isin(["主", "重ね"]))).astype(int)   # 数える行を先に
R = R.sort_values(["_o", "入る時刻_utc", "id"], kind="stable").reset_index(drop=True)
if av[0] == "part":
    k, n, lim = int(av[1]), int(av[2]), float(av[3]) if len(av) > 3 else 7000
    p = W / f"{k}_{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    q = [r for o in (0, 1) for r in [x for _, x in (lambda z: [(i, y) for i, y in enumerate(z) if len(z) * k // n <= i < len(z) * (k + 1) // n])(R[R._o == o].to_dict("records"))]]
    d = m.N1.F.load(m.N1.BI.CACHE); daily = m.N2.M.data()["daily"]
    for c, r in enumerate(q):
        if r["id"] in done: continue
        if time.time() - t0 > lim: break
        i = r["id"]; done[i] = m.calc(d, daily, r["入る時刻_utc"][:16], 1 if r["向き"] == "買い" else -1, tf[i[:-3] if i.endswith("_cf") else i])
        if len(done) % 10 == 0: p.write_bytes(pickle.dumps(done)); print(k, len(done), "/", len(q), f"{time.time() - t0:.0f}秒", flush=True)
    p.write_bytes(pickle.dumps(done)); print(k, "終わり", len(done), "/", len(q), flush=True)
else:
    n = int(av[1]); al = {}; slow = {}
    for p in W.glob("[0-9]_3.pkl"): slow.update(pickle.loads(p.read_bytes()))
    for k in range(n):
        p = W / f"f{k}_{n}.pkl"; al.update(pickle.loads(p.read_bytes()) if p.exists() else {})
    print("元の版と照らせる行", len(slow), "違い", sum(slow[i] != al.get(i) for i in slow)); print("ある", len(al), "/", len(R), "数える行の残り", sum(i not in al for i in R.id[R._o == 0]))
    if av[0] == "merge":
        q = m.WORK.parent / "ck_facts_all.pkl"; old = pickle.loads(q.read_bytes()) if q.exists() else {}
        bad = [i for i in old if i in al and old[i] != al[i]]; print("前に出来ていた行", len(old), "違い", len(bad), bad[:5])
        q.write_bytes(pickle.dumps({**old, **al}))
