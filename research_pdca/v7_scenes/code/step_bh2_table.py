"""実験。観測専用 / READY通知不可 / 売買未使用。手順BH2: step_bh_table の足から作る列を、決め99(step_gb7 の h4_held)入りで作り直す。
前の表は上書きしない。行・列・足から作らない列は前の表のまま。勝ち負けは読まない。
python -B step_bh2_table.py part DIR i n 秒   -> DIR/p{i}.pkl(途中から続く。off=決め99を外した値、on=入れた値)
python -B step_bh2_table.py merge DIR n      -> 外した値が前の表と全マス同じ時だけ tables/step_bh2_table.csv.gz
python -B step_bh2_table.py check DIR        -> step_dw7_main の全行で、step_ck_items3 の K08_理由 の日足・4時間足の流れと照らす"""
import gzip, hashlib, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time(); HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    s = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def env():
    G = _load("bh2g7", "step_gb7.py"); B = _load("bh2bh", "step_bh_table.py"); B.read.h4_held = G.h4_held
    return G, B, B.F.load(B.CACHE)


def rd(name):
    return G_pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


# K12(決め99 を入れた日足・4時間足の流れ)
def vals(G, B, d, t, side, on):
    G.ON["on99"] = on
    return {k: str(v) for k, v in B.bar_cols(d, G.np.datetime64(t[:16], "ns"), 1 if side == "買い" else -1).items()}


def part(folder, i, n, sec):
    global G_pd
    G, B, d = env(); G_pd = G.pd; old = rd("step_bh_table.csv.gz"); p = Path(folder) / f"p{i}.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}; last = time.time()
    rows = old.iloc[i::n]
    for r in rows.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - T0 > sec: break
        off = vals(G, B, d, r["time_utc"], r["side"], False)
        done[r["id"]] = (off, vals(G, B, d, r["time_utc"], r["side"], True))
        if time.time() - last > 10: p.write_bytes(pickle.dumps(done)); last = time.time()
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(rows))


def merge(folder, n):
    global G_pd
    import pandas as G_pd
    old = rd("step_bh_table.csv.gz"); v = {}
    for i in range(n): v.update(pickle.loads((Path(folder) / f"p{i}.pkl").read_bytes()))
    assert len(v) == len(old) and set(v) == set(old.id), (len(v), len(old))
    cols = [c for c in old.columns if c in next(iter(v.values()))[0]]
    off = [(r["id"], c) for r in old.to_dict("records") for c in cols if v[r["id"]][0][c] != r[c]]
    if off: sys.exit(f"止まる: 決め99を外した値が前の表と違う {len(off)} {off[:5]}")
    new = old.copy()
    for c in cols: new[c] = [v[i][1][c] for i in old.id]
    ch = {c: int((new[c] != old[c]).sum()) for c in cols if (new[c] != old[c]).any()}
    out = TAB / "step_bh2_table.csv.gz"
    if out.exists(): sys.exit(f"止まる: もうある {out}")
    head = ("# 実験。観測専用。作り方 code/step_bh2_table.py。step_bh_table に決め99を入れて足から作る列を作り直した。勝ち負けは無い。\n"
            f"# 元 step_bh_table.csv.gz sha256={hashlib.sha256((TAB / 'step_bh_table.csv.gz').read_bytes()).hexdigest()}\n")
    with gzip.GzipFile(out, "wb", mtime=0) as f: f.write((head + new.to_csv(index=False)).encode("utf-8"))
    print("行", len(new), "列", len(cols), "外した値と前の表の違い 0。決め99で変わった行", int((new[cols] != old[cols]).any(axis=1).sum()), ch)


def check(folder):
    global G_pd
    G, B, d = env(); G_pd = G.pd; BN = _load("bh2bn", "step_bn_common.py")
    new = rd("step_bh2_table.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz"); C = rd("step_ck_items3.csv.gz").set_index("id")
    n_tab = n_live = 0; bad = []; unread = []; p = Path(folder) / "chk.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in M.to_dict("records"):
        i = r["id"]; want = BN.tf_flows(C.at[i, "K08_理由"])
        if i in new.index: got = (new.at[i, "k08_d_flow"], new.at[i, "k08_h4_flow"]); n_tab += 1
        else:
            if i not in done:
                if time.time() - T0 > 55: p.write_bytes(pickle.dumps(done)); sys.exit(f"続き {len(done)}")
                x = vals(G, B, d, r["入る時刻_utc"], r["向き"], True); done[i] = (x["k08_d_flow"], x["k08_h4_flow"])
            got = done[i]; n_live += 1
        if want is None: unread.append((i, r["形"], r["組_合わせ"]))
        elif got != want: bad.append((i, r["形"], r["組_合わせ"], got, want))
    p.write_bytes(pickle.dumps(done))
    b = (TAB / "step_ck_items3.csv.gz").read_bytes()
    print("全", len(M), "表にある", n_tab, "表に無くその場で計算", n_live, "理由が読めない", len(unread), unread[:3], "違い", len(bad), bad[:5],
          "items3", hashlib.sha256(gzip.decompress(b)).hexdigest()[:8])


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(a[2], int(a[3]), int(a[4]), float(a[5]))
    elif a[1] == "merge": merge(a[2], int(a[3]))
    else: check(a[2])
