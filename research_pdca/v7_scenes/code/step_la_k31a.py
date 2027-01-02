"""実験。観測専用 / READY通知不可 / 売買未使用。手順LA: 記録の列(M167・M168「A は別に記録する」)。勝ち負けは読まない・比べに使わない。
A = 4時間足の最後の一区切り(決め方は v7_items/code/items.py の wave_a のまま)。端は全部の波(今の K31 の部品 step_gb2.wave_of)と同じ。
向き: 4時間足の保つ向き(決め72)。K08 の 4時間足の向きが入る向きと逆なら対象外。今の K31 の答えは読み替えない。
帯: 50〜61.8% と 38.2〜61.8% の 2 つ。答え ○ = 入る値段が帯の中。終値で 78.6% より深く戻した波は ×(失効)。入る時刻より後の足は使わない。
python3 -B code/step_la_k31a.py part 秒 | out | check | pics"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB, ROOT = HERE / "tables", HERE.parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/la")
OUT = TAB / "step_la_k31a.csv.gz"
PICS = ROOT / "docs/research/v7_scenes/step_la"
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順LA。記録の列(M167・M168 の A = 4時間足の最後の一区切り)。勝ち負けの比べには使わない。今の K31(主の答え)は変えていない。\n"
COLS = ["id", "一区切りの始まり", "始まりの時刻", "先", "先の時刻", "帯50_下", "帯50_上", "帯38_下", "帯38_上", "今の深さ", "答え50", "答え38",
        "全部の波と同じ", "全部の波の始まり", "理由"]
OK, NG, NA = "○", "×", "対象外"


def load(n, f):
    s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


def env():
    GB = load("la_gb2", HERE / "code/step_gb2.py"); BH = load("la_bh", HERE / "code/step_bh_table.py")
    I = load("la_items", HERE.parent / "v7_items/code/items.py")
    d = GB.G.data()
    import pandas as pd
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False,
                    usecols=["id", "形", "向き", "組_合わせ", "入る時刻_utc", "入る値段"])
    return GB, BH, I, d, M


def waves(GB, BH, I, d, r):
    import numpy as np
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
    w = GB.wave_of(d, "H4", T)[0]
    view = BH.bar_cols(d, T, sg)["k08_h4_flow"]
    x = dict(d=d, R=dict(T=str(T), wave={"H4": w}))
    a = I.wave_a(x) if w["dir"] != 0 and w.get("ok") else None
    return T, sg, w, view, x, a


def one(GB, BH, I, d, r):
    T, sg, w, view, x, a = waves(GB, BH, I, d, r); px = float(r["入る値段"])
    o = dict.fromkeys(COLS, ""); o.update(id=r["id"], 答え50=NA, 答え38=NA)
    if a is None: o["理由"] = "4時間足の波が読めない"; return o
    if w["dir"] != sg: o["理由"] = "4時間足の波の向きが入る向きと逆"; return o
    if {"上": 1, "下": -1}.get(view, 0) == -sg: o["理由"] = "4時間足の保つ向きが入る向きと逆(決め72)"; return o
    st, s, F = w["dir"], a["start_px"], a["end_px"]; size = st * (F - s)
    b50 = sorted([F - st * .5 * size, F - st * .618 * size]); b38 = sorted([F - st * .382 * size, F - st * .618 * size])
    depth = st * (F - px) / size; void = I.void_at(x, a, "H4")
    o.update(一区切りの始まり=f"{s:.3f}", 始まりの時刻=a["start_t"], 先=f"{F:.3f}", 先の時刻=a["end_t"], 帯50_下=f"{b50[0]:.3f}", 帯50_上=f"{b50[1]:.3f}",
             帯38_下=f"{b38[0]:.3f}", 帯38_上=f"{b38[1]:.3f}", 今の深さ=f"{depth:.3f}", 全部の波と同じ=OK if a["same"] else NG,
             全部の波の始まり=f"{w['start_px']:.3f}")
    head = "最後の一区切りは全部の波と同じ。" if a["same"] else ""
    for key, band in (("答え50", b50), ("答え38", b38)):
        lo, hi = round(band[0], 3), round(band[1], 3)
        o[key] = OK if void is None and lo - 1e-9 <= px <= hi + 1e-9 else NG
    if void is not None: why = f"波の後に終値で {100 * void:.0f}% まで戻したので失効"
    else: why = (f"入る値段 {px:.3f} は {s:.3f}→{F:.3f} の {100 * depth:.0f}% 戻った所。50〜61.8% の帯{'の中' if o['答え50'] == OK else 'の外'}、"
                 f"38.2〜61.8% の帯{'の中' if o['答え38'] == OK else 'の外'}")
    o["理由"] = head + why
    return o


def part(budget):
    t0 = time.time(); GB, BH, I, d, M = env(); W.mkdir(parents=True, exist_ok=True); p = W / "part.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in M.to_dict("records"):
        if time.time() - t0 > budget: break
        if r["id"] not in done: done[r["id"]] = one(GB, BH, I, d, r)
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(M))


def out():
    import gzip, io, pandas as pd
    done = pickle.loads((W / "part.pkl").read_bytes())
    ids = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, usecols=["id"]).id
    assert len(ids) == len(done) == 2892
    if OUT.exists(): raise SystemExit("もうある(上書きしない)")
    b = io.StringIO(); b.write(HEAD); pd.DataFrame([done[i] for i in ids])[COLS].to_csv(b, index=False)
    OUT.write_bytes(gzip.compress(b.getvalue().encode(), mtime=0)); print("書いた", OUT)


def check():
    """別の書き方: 山谷・始まり・帯・深さ・失効を足の配列から作り直す。端と全部の波の始まりは表を作った部品の物を使う。"""
    import numpy as np, pandas as pd
    t0 = time.time(); GB, BH, I, d, M = env()
    T_ = pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False).set_index("id")
    have = T_[T_.先 != ""]; ids = list(have.sample(200, random_state=7).index); M = M.set_index("id")
    _, h, l, c = d.arr["H4"]; end = d.end["H4"]; diff, n_done = [], 0
    for i in ids:
        if time.time() - t0 > 50: break
        r, o = M.loc[i], have.loc[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); st = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"])
        w = GB.wave_of(d, "H4", T)[0]; F = float(w["end_px"]); n = int((end <= T).sum())
        je = int((end < np.datetime64(w["end_t"], "ns")).sum()); j0 = int((end < np.datetime64(w["start_t"], "ns")).sum())
        v = l if st > 0 else -h
        piv = [j for j in range(5, min(je, n - 5)) if v[j] < v[j - 5:j].min() and v[j] <= v[j + 1:j + 6].min()]
        s, s_t = float(w["start_px"]), w["start_t"]
        if piv and piv[-1] > j0:
            q = float((l if st > 0 else h)[piv[-1]])
            if st * (F - q) > 0: s, s_t = q, str(end[piv[-1]])[:16]
        size = st * (F - s); after = c[je:n]
        void = len(after) and (st * (F - (after.min() if st > 0 else after.max()))) / size > .786 + 1e-6
        mine = dict(一区切りの始まり=f"{s:.3f}", 始まりの時刻=s_t, 今の深さ=f"{st * (F - px) / size:.3f}")
        for key, col, a in (("50", "答え50", .5), ("38", "答え38", .382)):
            lo, hi = sorted([F - st * a * size, F - st * .618 * size])
            mine[f"帯{key}_下"], mine[f"帯{key}_上"] = f"{lo:.3f}", f"{hi:.3f}"
            mine[col] = OK if not void and round(lo, 3) - 1e-9 <= px <= round(hi, 3) + 1e-9 else NG
        diff += [(i, k, o[k], v_) for k, v_ in mine.items() if o[k] != v_]; n_done += 1
    # 決め72 で止めた行を、今の K31(step_gb5_cols)の理由と突き合わせる
    G = pd.read_csv(TAB / "step_gb5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "K31_理由"]).set_index("id")
    gate = G.K31_理由.str.contains("K08 の 4時間足の向きが逆")
    print("作り直し", n_done, "行 違い", len(diff), diff[:6])
    print("今の K31 が決め72 で対象外の行", int(gate.sum()), "そのうち A が対象外でない行", int((T_.loc[gate[gate].index, "答え50"] != NA).sum()))


def counts():
    import pandas as pd
    T = pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, usecols=["id", "組_合わせ"])
    T = T.merge(M, on="id")
    for name, x in (("全部", T), ("主", T[T.組_合わせ == "主"])):
        print(name, len(x), "50:", x.答え50.value_counts().to_dict(), "38:", x.答え38.value_counts().to_dict(), "同じ:", int((x.全部の波と同じ == OK).sum()))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["part"]: part(float(a[1]))
    elif a == ["out"]: out()
    elif a == ["check"]: check()
    elif a == ["counts"]: counts()
    else: print(__doc__)
