"""実験。観測専用 / READY通知不可 / 売買未使用。手順EC(3): 作り物の値動きだけで、今の入力の形のまま2つの道具を動かして答えを比べる。
本物の値動きは読まない(設計者の道具の読み込み先は作り物の CSV に差し替える = step_cn_compare.both と同じ)。勝ち負けの合計は出さない。
入力は step_ec_input と同じ8列の作り物の表。道具が受け取れない物(xD の線)は別に渡し、そう数える。
python -B step_ec_synth.py  -> tables/step_ec_synth.csv(違いの数)"""
import importlib.util
import io
import pickle
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("ecC", "step_cn_compare.py"); V2 = _load("ecV2", "step_cn_engine_v2.py"); V1 = C.E
IN = _load("ecIN", "step_ec_input.py")
SEED = 20270127
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad")
KINDS = ("でたらめ", "損切りにちょうど届く", "利確にちょうど届く", "入った足の始値が損切りの外", "始値が飛んで利確の外", "始値が飛んで損切りの外", "同じ足で両方", "利確の外で始まり損切りにも届く", "期間の終わり近く", "入る時刻の分の足が無い")


def use(engine):
    C.E = engine; C.ORIG = dict(exit_xA=engine.exit_xA, touched=engine.touched, last_swing=engine.last_swing, run=engine.run, signal=engine.signal)


def xc_ties(b, F, side, mode, i0, line, atr5):
    """xC だけ: 平均とちょうど同じ値を「正しい側へ戻った」に数える(設計者の読み)。ほかの降り方は元のまま。"""
    if mode != "xC":
        yield from C.ORIG["signal"](b, F, side, mode, i0, line, atr5); return
    c = F["c"]; first = int(np.searchsorted(F["end"], b.t[i0], "right")); ma = lambda j: float(c[j - 19:j + 1].mean())
    armed = first >= 20 and side * (c[first - 1] - ma(first - 1)) >= 0
    for j in range(max(first, 19), len(c)):
        d = side * (c[j] - ma(j))
        if d >= 0: armed = True
        if armed and d < -1e-6: yield j


C.PATCH["H xC の平均とちょうど同じ値(戻ったに数えるか)"] = dict(signal=xc_ties); C.ALL["signal"] = xc_ties


def pick(R, b, kind, used):
    """作り物の場面を1つ決める。-> (side, k0, 時刻, 損切り, 利確) か None。値段は入力の表と同じ向きの決まり(2倍以上)を守る。"""
    side = int(R.choice([1, -1])); o, h, l = (b.exit_px(side, k) for k in "ohl"); adverse, favor = (l, h) if side > 0 else (h, l); ent = b.entry_px(side, "o")
    gap = np.r_[False, np.diff(b.t) > np.timedelta64(1, "m")]
    for _ in range(4000):
        k0 = int(R.randint(300, b.n - 1500))
        if kind == "期間の終わり近く":
            k0 = int(R.randint(b.n - 600, b.n - 5))
        E = float(ent[k0]); ds = round(float(R.uniform(.02, .2)), 3); j = k0 + int(R.randint(1, 200)); t = b.t[k0]
        if j >= b.n: j = b.n - 1
        stop = round(E - side * ds, 3); tp = round(E + side * ds * float(R.uniform(2.05, 5)), 3)
        before = range(k0, j)
        clean = lambda st, g: all(side * (adverse[x] - st) > 1e-9 and side * (favor[x] - g) < -1e-9 for x in before)
        if kind == "損切りにちょうど届く":
            stop = round(float(adverse[j]), 3); ds = side * (E - stop)
            if ds <= .005: continue
            tp = round(E + side * max(ds * 4, .6), 3)
            if not clean(stop, tp): continue
        elif kind == "利確にちょうど届く":
            tp = round(float(favor[j]), 3); g = side * (tp - E)
            if g <= .03: continue
            stop = round(E - side * g / 2.5, 3)
            if not clean(stop, tp): continue
        elif kind == "入った足の始値が損切りの外":
            if side * (E - o[k0]) < .002: continue
            stop = round(float(o[k0]) + side * .001, 3); tp = round(E + side * .3, 3)
        elif kind in ("始値が飛んで利確の外", "始値が飛んで損切りの外"):
            g = np.flatnonzero(gap[k0 + 1:k0 + 1500]) + k0 + 1
            if not len(g): continue
            j = int(g[0]); before = range(k0, j); jump = side * (o[j] - o[j - 1])
            if kind == "始値が飛んで利確の外":
                if jump < .05: continue
                tp = round(float(o[j]) - side * .01, 3); g_ = side * (tp - E)
                if g_ <= .03: continue
                stop = round(E - side * g_ / 2.2, 3)
            else:
                if jump > -.05: continue
                stop = round(float(o[j]) + side * .01, 3); ds = side * (E - stop)
                if ds <= .005: continue
                tp = round(E + side * max(ds * 4, .6), 3)
            if not clean(stop, tp): continue
        elif kind in ("同じ足で両方", "利確の外で始まり損切りにも届く"):
            up = side * (favor[j] - E); down = side * (E - adverse[j])
            if kind == "同じ足で両方":
                if not (up > .06 and down > .02 and up > 2.1 * down): continue
                stop = round(float(adverse[j]) + side * .005, 3); tp = round(float(favor[j]) - side * .005, 3)
            else:
                g_ = side * (o[j] - E)
                if not (g_ > .03 and down > 0 and side * (o[j] - adverse[j]) > .02): continue
                tp = round(float(o[j]) - side * .002, 3); stop = round(float(adverse[j]) + side * .002, 3)
            if not (side * (E - stop) > .002 and side * (tp - E) >= 2 * side * (E - stop) and clean(stop, tp)): continue
        elif kind == "入る時刻の分の足が無い":
            g = np.flatnonzero(gap[300:b.n - 1500]) + 300
            k0 = int(g[R.randint(len(g))]); t = b.t[k0 - 1] + np.timedelta64(1, "m"); E = float(ent[k0]); stop = round(E - side * ds, 3); tp = round(E + side * ds * 3, 3)
        if not IN.gate.check(side, float(ent[k0]), stop, tp)[0] or (kind != "入る時刻の分の足が無い" and (k0, side) in used): continue
        used.add((k0, side)); return side, k0, t, stop, tp
    return None


def main():
    R = np.random.RandomState(SEED); worlds = []; todo = [int(a) for a in sys.argv[1:]]
    for w in range(4):
        df = C.synthetic(SEED + w)
        if w == 3: df["t"] = df.t + (pd.Timestamp("2024-01-08") - pd.Timestamp("2022-03-01"))      # 期間の終わりをまたぐ世界
        worlds.append(df)
    cnt = Counter(); cause = Counter(); run_err = Counter(); by_kind = Counter(); example = {}; made = Counter()
    for w, df in enumerate(worlds):
        if todo and w > max(todo): break
        use(V1); G, b, F = C.both(df); ix = pd.Index(G.t); rows = []; used = set(); lines = {}
        for kind in KINDS:
            if kind == "期間の終わり近く" and w != 3: continue
            for n in range(16):
                got = pick(R, b, kind, used)
                if got is None: continue
                side, k0, t, stop, tp = got; i = f"S{w}{len(rows):04d}"
                rows.append([i, "買い" if side > 0 else "売り", str(t)[:16], f"{b.entry_px(side, 'o')[k0]:.3f}", f"{stop:.3f}", f"{tp:.3f}", "e2", "主"])
                lines[i] = (kind, round(float(b.bo[k0]) - side * float(R.uniform(0, .08)), 3)); made[kind] += 1
        text = pd.DataFrame(rows, columns=IN.COLS).to_csv(index=False); X = pd.read_csv(io.StringIO(text), dtype=str)      # 入力の表の形で読み直す
        if w not in todo: continue
        cnt.clear(); cause.clear(); run_err.clear(); by_kind.clear(); example.clear()
        for r in X.to_dict("records"):
            kind, line_px = lines[r["id"]]; side = 1 if r["向き"] == "買い" else -1; entry, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
            t = np.datetime64(r["入る時刻_utc"], "ns"); line = np.full(len(F["c"]), line_px)
            if t in ix: k0 = ix.get_loc(t)
            else:
                run_err["D: 入る時刻の分の足が無いと KeyError(呼ぶ側で止まる)。V は次の足を黙って使う"] += 1
                continue
            for mode in ("xA", "xB", "xC", "xD"):
                for re_ in ("",) if mode == "xA" else ("", "hold", "same"):
                    use(V1); theirs = C.run_designer(G, side, mode, k0, entry, stop, tp, line, re_)
                    for name, eng in (("V=step_cn_engine_v2", V2), ("直した版=step_cn_engine", V1)):
                        use(eng); cnt[name, "通した"] += 1
                        call = lambda: C.run_mine(b, F, side, mode, k0, entry, stop, tp, line, G.atr, re_)
                        try: mine = call()
                        except Exception as e:
                            run_err[f"{name}: {type(e).__name__}"] += 1; continue
                        if mine == theirs: continue
                        cnt[name, "違い"] += 1; by_kind[name, kind] += 1
                        hit = [k for k, p in C.PATCH.items() if C.patched(p, call) == theirs]
                        key = hit[0] if hit else ("F 2つ以上が重なる" if C.patched(C.ALL, call) == theirs else "G 分からない")
                        cause[name, key] += 1; example.setdefault((name, key), (r["id"], kind, mode, re_, mine, theirs))
        (WORK / f"ec_{w}.pkl").write_bytes(pickle.dumps((made.copy(), cnt.copy(), cause.copy(), run_err.copy(), by_kind.copy(), dict(example))))
        print("世界", w, "済", flush=True)
    use(V1)
    files = sorted(WORK.glob("ec_*.pkl"))
    if len(files) < 4: return
    made, cnt, cause, run_err, by_kind, example = Counter(), Counter(), Counter(), Counter(), Counter(), {}
    for f in files:
        m, c, ca, e, k, ex = pickle.loads(f.read_bytes()); prev = m
        cnt += c; cause += ca; run_err += e; by_kind += k; example.update(ex)
    made = prev                                                                # 作った数は最後の世界の物が全部の合計
    print("作った場面", dict(made)); print("通した/違い", {f"{a}:{b_}": v for (a, b_), v in cnt.items()}); print("動かない", dict(run_err))
    out = [dict(道具=n, 原因=k, 違い=v) for (n, k), v in sorted(cause.items())]
    out += [dict(道具=n, 原因="場面の種類:" + k, 違い=v) for (n, k), v in sorted(by_kind.items())]
    out += [dict(道具="入力", 原因=k, 違い=v) for k, v in run_err.items()]
    pd.DataFrame(out).to_csv(HERE / "tables/step_ec_synth.csv", index=False); print(pd.DataFrame(out).to_string(index=False))
    for k, v in example.items():
        if k[1].startswith(("F", "G")): print("例", k, v)


if __name__ == "__main__":
    main()
