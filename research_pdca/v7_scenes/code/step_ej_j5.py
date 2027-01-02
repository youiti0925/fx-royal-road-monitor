"""実験。観測専用 / 売買未使用。手順EJ: j5 を 0.001 円の整数で比べ直した表 tables/step_ej_j5.csv.gz を作る。勝ち負けは読まない。
python3 -B step_ej_j5.py 秒(終了コード 3 なら続きがある。繰り返す)
表がもうあれば書き換えず、ほどいた中身の sha256 が同じかだけを出す。"""
import gzip, hashlib, importlib.util, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/tw3_j5"); WORK.mkdir(parents=True, exist_ok=True)          # 途中の控え
sp = importlib.util.spec_from_file_location("j5_e2", HERE / "code/step_bj_e2.py"); E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)
B, A, np, pd = E.B, E.A, E.np, E.pd
out = HERE / "tables/step_ej_j5.csv.gz"
T = E.read_out(); T = T[T.e2_status.isin(E.ENTER)].set_index("id"); t0 = time.time()
m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"; m = B.arrays(m1); end5 = d.end["M5"]
I = lambda v: np.rint(np.asarray(v) * 1000).astype(np.int64)
assert all(np.abs(d.arr["M5"][k] * 1000 - I(d.arr["M5"][k])).max() < 1e-5 for k in (1, 2)), "0.001 円の刻みでない足がある"
import pickle
P = WORK / "j5.pkl"; done = pickle.loads(P.read_bytes()) if P.exists() else {}; bad = []; SEC = float(sys.argv[1])
for name in A.NAMES:
    X, G, _ba, BA2, BA3 = B.rows_of(name); print("表", name, len(X), round(time.time() - t0), flush=True)
    for x in X.itertuples(index=False):
        if x.id not in T.index or x.id in done: continue
        if time.time() - t0 > SEC: P.write_bytes(pickle.dumps(done)); print("済み", len(done), "/", len(T), "違い", len(bad)); assert not bad, bad[:5]; raise SystemExit(3)
        r = T.loc[x.id]; s = B.scene(d, x, G, BA3[x.id])
        brk = BA2[x.id]["break_t"] if np.datetime64(s["r"].time_utc, "ns") <= np.datetime64(s["r"].after_touch_t, "ns") else ""
        ke = int(np.searchsorted(m["t"], np.datetime64(r.e2_t, "ns"), "left")); assert str(m["t"][ke])[:16] == r.e2_t[:16], x.id
        got = B.signs(d, m, s, ke, brk)          # 元の式の作り直し(表と同じか確かめる)
        if got["j5"] != r.e2_j5 or (r.e2_j5_ratio != "" and abs(float(r.e2_j5_ratio) - float(got["j5_ratio"])) > 5e-3): bad.append((x.id, got["j5"], got["j5_ratio"], r.e2_j5, r.e2_j5_ratio))
        new, back, rise = r.e2_j5, "", ""
        if got["j5"] in ("○", "×"):
            sg = s["sg"]; Te = m["t"][ke]; n = int(np.searchsorted(end5, Te, "right")); _o, H, L, _c = d.arr["M5"]
            ib = int(np.searchsorted(end5, np.datetime64(brk, "ns"), "left"))
            lo = I(L if sg > 0 else H) * sg; hi = I(H if sg > 0 else L) * sg
            p = next(p for p in range(min(ib - 1, n - 3), max(ib - 2000, 2), -1) if lo[p] < lo[p - 1] and lo[p] < lo[p - 2] and lo[p] <= lo[p + 1] and lo[p] <= lo[p + 2])
            a = p + int(np.argmax(hi[p:max(min(s["jt"], n - 1), ib) + 1])); rise = int(hi[a] - lo[p]); back = int(hi[a] - lo[a:n].min())
            assert rise > 0; new = "○" if 2 * back < rise else "×"
        done[x.id] = dict(id=x.id, 前の答え=r.e2_j5, 新しい答え=new, 戻し=back, 上げ=rise)
assert not bad, (len(bad), bad[:5])
P.write_bytes(pickle.dumps(done)); assert set(done) == set(T.index), (len(done), len(T))
R = pd.DataFrame(list(done.values())).set_index("id").loc[T.index].reset_index()
head = "# 実験。観測専用 / 売買未使用。e2_j5 を 0.001 円の整数で比べ直した答え(○ は 戻し×2 < 上げ。ちょうど半分は ×)。戻し・上げの単位は 0.001 円。分からないの行は空。勝ち負けは無い。\n"
new_bytes = (head + R.to_csv(index=False)).encode()
if out.exists():
    a, b = (hashlib.sha256(x).hexdigest() for x in (gzip.decompress(out.read_bytes()), new_bytes))
    print("今の表", a, "\n作り直し", b, "\n同じ" if a == b else "\n違う")
    if a != b: raise SystemExit(1)
else: out.write_bytes(gzip.compress(new_bytes, mtime=0))
Y = HERE / "tables/step_dw7_main.csv.gz"; D = pd.read_csv(Y, comment="#", dtype=str, keep_default_na=False, usecols=["id", "形", "組_合わせ"])
main = set(D.id[(D["形"] == "e2") & (D["組_合わせ"] == "主")]); ch = R[R["前の答え"] != R["新しい答え"]]; mc = ch[ch.id.isin(main)]
print("行", len(R), "替わった", len(ch), "主の線", len(main), "表に無い", len(main - set(R.id)), "主で替わった", len(mc), mc[["前の答え", "新しい答え"]].value_counts().to_dict(), "主で戻し=半分", int(sum(2 * int(a) == int(b) for a, b in zip(R.戻し[R.id.isin(main) & (R.戻し != "")], R.上げ[R.id.isin(main) & (R.戻し != "")]))), round(time.time() - t0), "秒")
