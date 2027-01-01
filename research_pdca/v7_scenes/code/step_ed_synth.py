"""実験。観測専用 / READY通知不可 / 売買未使用。手順ED(1): 直した版(step_ed_engine)と設計者の道具を、手順EC と同じ作り物 4,560 回で比べる。
本物の値動きは読まない。1回1分以内: python -B step_ed_synth.py 0 1 のように世界を分ける。4つそろうと違いの数を出す。"""
import importlib.util
import io
import pickle
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


S = _load("edS", "step_ec_synth.py"); E = _load("edE", "step_ed_engine.py")
np, pd, C = S.np, S.pd, S.C


def norm(g):
    return ("まだ", "", "") if g["why"] == E.OPEN else (int(g["i_out"]), f"{g['px_out']:.3f}", g["why"])


def main():
    R = np.random.RandomState(S.SEED); todo = [int(a) for a in sys.argv[1:]]
    for w in range(max(todo) + 1):
        df = C.synthetic(S.SEED + w)
        if w == 3: df["t"] = df.t + (pd.Timestamp("2024-01-08") - pd.Timestamp("2022-03-01"))
        S.use(S.V1); G, b0, F0 = C.both(df); ix = pd.Index(G.t); rows = []; used = set(); lines = {}
        for kind in S.KINDS:                                                     # 手順EC と同じ順で場面を作る
            if kind == "期間の終わり近く" and w != 3: continue
            for _ in range(16):
                got = S.pick(R, b0, kind, used)
                if got is None: continue
                side, k0, t, stop, tp = got; i = f"S{w}{len(rows):04d}"
                rows.append([i, "買い" if side > 0 else "売り", str(t)[:16], f"{b0.entry_px(side, 'o')[k0]:.3f}", f"{stop:.3f}", f"{tp:.3f}", "e2", "主"])
                lines[i] = (kind, round(float(b0.bo[k0]) - side * float(R.uniform(0, .08)), 3))
        if w not in todo: continue
        b = E.Bars(df); F = E.five(b); assert b.n == len(G.t) and np.allclose(F["atr"], G.atr)
        X = pd.read_csv(io.StringIO(pd.DataFrame(rows, columns=S.IN.COLS).to_csv(index=False)), dtype=str)
        cnt = Counter(); examples = {}
        for r in X.to_dict("records"):
            kind, px = lines[r["id"]]; side = 1 if r["向き"] == "買い" else -1; entry, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
            t = np.datetime64(r["入る時刻_utc"], "ns"); line = np.full(len(F["c"]), px)
            if t not in ix:
                try: b.entry_index(t); cnt["無い足で止まらない"] += 1
                except ValueError: cnt["無い足で止まった"] += 1
                continue
            k0 = b.entry_index(t)
            for mode in ("xA", "xB", "xC", "xD"):
                for re_ in ("",) if mode == "xA" else ("", "hold", "same"):
                    theirs = C.run_designer(G, side, mode, k0, entry, stop, tp, line, re_)
                    legs = E.trade(b, F, side, mode, k0, entry, stop, tp, line, re_ or None)
                    mine = [norm(legs[0])]
                    if len(legs) == 2:
                        x = legs[1]; mine += [(int(x["i_in"]), f"{x['px_in']:.3f}", f"{x['stop']:.3f}"), norm(x)]
                    cnt["通した"] += 1
                    if mine == theirs: continue
                    cnt["違い"] += 1
                    # 原因: 形で降りた足の始値が利確の外 → 値段だけが違う(私=利確の値段/設計者の道具=始値)
                    same_but_target = len(mine) == len(theirs) and all(a == z or (a[0] == z[0] and a[2] == z[2] and a[2] in E.SHAPE and abs(float(a[1]) - tp) < 5e-4 and side * (float(z[1]) - tp) > 0) for a, z in zip(mine, theirs))
                    key = "原因:形で降りた足の始値が利確の外(値段が利確か始値か)" if same_but_target else "原因:分からない"
                    cnt[key] += 1; examples.setdefault(key, (r["id"], kind, mode, re_, tp, mine, theirs))
        (WORK / f"ed_{w}.pkl").write_bytes(pickle.dumps((cnt, examples))); print("世界", w, "済", flush=True)
    files = sorted(WORK.glob("ed_*.pkl"))
    if len(files) < 4: return
    cnt, ex = Counter(), {}
    for f in files:
        c, e = pickle.loads(f.read_bytes()); cnt += c; ex.update(e)
    print(dict(cnt))
    for k, v in ex.items(): print(k, "例", v)
    pd.DataFrame([dict(項目=k, 数=v) for k, v in cnt.items()]).to_csv(HERE / "tables/step_ed_synth.csv", index=False)


if __name__ == "__main__":
    main()
