"""実験。観測専用 / READY通知不可 / 売買未使用。手順SD: PREREG_clean の「±0.25 の答えを横に残す」。今の K38(step_fs13 の流れ)を同じ決まりのまま通し、
線の型の触れの幅(step_ds_cols.loose の tol)だけを替える。入る時刻までの足だけ。勝ち負けは読まない。前の表は変えない。
python -B step_sd_strict.py run 幅 k n 秒(途中から続き) | same(幅0.5が今の列と同じか) | table"""
import collections
import gzip
import inspect
import pickle
import sys
import time
from pathlib import Path
T0 = time.time()
ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]          # step_fs11 は import 時に引数を読む
sys.dont_write_bytecode = True
import step_fs13 as H
G, F, S4, S2, C, np, pd = H.G, H.F, H.S4, H.S2, H.C, H.np, H.pd
import step_fs9_read as NR
DS = S2.DS
WD = Path("/tmp/claude-0/s/297670254253/scratchpad/side6/C")


def set_width(w):
    src = inspect.getsource(DS.loose); a = "tol = .5 * float"; assert src.count(a) == 1
    DS.__dict__["TOL"] = float(w); exec(src.replace(a, "tol = TOL * float"), DS.__dict__)


def load_run(w):
    done = {}
    for q in sorted(WD.glob(f"w{w}_*.pkl")): done.update(pickle.loads(q.read_bytes()))
    return done


def run(w, k, n, budget):
    set_width(w)
    c, old, Y, d, _d2, _X = F.context(); p = WD / f"w{w}_{k}of{n}.pkl"
    mine = pickle.loads(p.read_bytes()) if p.exists() else {}
    last = time.time(); print("setup", f"{last - T0:.0f}秒", flush=True)
    for j, r in enumerate(c["M"].to_dict("records")):
        i = r["id"]
        if j % n != k or i in mine: continue
        if time.time() - T0 > budget: break
        cur = dict({x: Y.at[i, f"{x}_main"] for x in S2.ITEMS}, K34理由=Y.at[i, "K34_理由"])
        oi = H.chosen_now(d, r, c, old[i])                      # fs13 の one() と同じ順
        new, obj, _chk, _c2 = G.answers(d, r, c, oi, cur)
        name = new["name"].split("(")[0] if new["name"] else ""; nn = NR.seen(i, name) if name else ""
        why = new["why"]["K38"]
        if name and nn != name: why = why.replace(name, nn)
        mine[i] = dict(ans=new["new"]["K38"], name=nn, why=why, sig=S2.sig(obj) if obj else "", chosen=oi["chosen"])
        if time.time() - last > 5: p.write_bytes(pickle.dumps(mine)); last = time.time()
    p.write_bytes(pickle.dumps(mine)); print(k, len(mine), f"{time.time() - T0:.0f}秒")


def same():
    done = load_run("0.5"); A = C.tab("step_fs13_cols").set_index("id"); assert len(done) == len(A), (len(done), len(A))
    ans = [i for i in A.index if done[i]["ans"] != A.at[i, "K38_main"]]
    name = [i for i in A.index if done[i]["name"] != A.at[i, "K38_name"]]
    why = [i for i in A.index if not A.at[i, "K38_理由"].startswith(done[i]["why"])]      # 今の列は後ろに決め 53 の文が付く行がある
    print("幅0.5", len(A), "答えの違い", len(ans), ans[:10], "型の名前の違い", len(name), name[:10], "理由の違い", len(why), why[:10])


def short(why):
    return why.split("。", 1)[1] if why.startswith("見る型=") and "。" in why else why


def table():
    a, b = load_run("0.5"), load_run("0.25"); A = C.tab("step_fs13_cols"); M = C.tab("step_dw7_main")
    assert len(b) == len(A) == 2892 and set(b) == set(M.id)
    Z = pd.DataFrame([dict(id=i, K38_strict=b[i]["ans"], 型の名前=b[i]["name"], 理由=short(b[i]["why"])) for i in M.id])
    head = "# 実験。観測専用 / 売買未使用。手順SD(code/step_sd_strict.py)。今の K38(step_fs13)と同じ決まりで、線の型の触れの幅だけ ±0.25ATR にした答え。横に残す列(主は ±0.5)。勝ち負けは無い。\n"
    (C.TAB / "step_sd_strict.csv.gz").write_bytes(gzip.compress((head + Z.to_csv(index=False)).encode(), mtime=0))
    main = M.set_index("id").組_合わせ == "主"; now = A.set_index("id").K38_main; new = Z.set_index("id").K38_strict
    assert all(now[i] == a[i]["ans"] for i in now.index)
    for lab, m in (("主", main), ("全部", pd.Series(True, index=main.index))):
        x, y = now.reindex(m.index)[m], new.reindex(m.index)[m]
        print(lab, len(x), "±0.5", x.value_counts().to_dict(), "±0.25", y.value_counts().to_dict(), "移り", collections.Counter(zip(x, y)))
    up = [i for i in M.id if now[i] != "○" and new[i] == "○"]
    print("0.5で○でなく0.25で○", len(up), "主", sum(main[i] for i in up), up)
    for i in up: print(i, "主" if main[i] else "", "\n   0.5 ", now[i], a[i]["sig"], "|", short(a[i]["why"]), "\n   0.25", new[i], b[i]["sig"], "|", short(b[i]["why"]))
    ch = [i for i in M.id if a[i]["sig"] != b[i]["sig"]]; print("見る型が替わった行", len(ch), "主", sum(main[i] for i in ch))
    dn = [i for i in M.id if now[i] == "○" and new[i] != "○"]
    print("○→×の内 型の名前が同じ", sum(a[i]["sig"] == b[i]["sig"] for i in dn), "替わった", sum(a[i]["sig"] != b[i]["sig"] for i in dn))


if __name__ == "__main__":
    if ARGS[0] == "run": run(ARGS[1], int(ARGS[2]), int(ARGS[3]), int(ARGS[4]))
    elif ARGS[0] == "same": same()
    else: table()
