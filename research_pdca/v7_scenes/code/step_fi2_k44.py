"""実験。観測専用 / READY通知不可 / 売買未使用。手順FI2(K44): step_do_k44 の後で値が変わった行と増えた4行を、指標を止めて今の決まり(step_dw7_main)で作り直す。
入る足・値段 = step_do_k44 と同じ作り。損切り = step_ei の s6r(line_stops / repair)。利確 = step_dw4_target3 の3回の決まり + step_fe の昔の週足の壁(304)。勝ち負けは読まない。
python -B step_fi2_k44.py [秒]  (終わるまで繰り返す) -> tables/step_fi2_k44.csv.gz"""
import gzip, importlib.util, inspect, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fi2")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


K = _load("fi2k", "step_do_k44.py"); EI = _load("fi2ei", "step_ei.py"); K10 = _load("fi2w", "step_dw6_k10.py")
np, pd, rd, NS = K.np, K.pd, K.rd, K.NS
COLS = ("入る時刻_utc", "入る値段", "損切り", "利確")


SIDE = {"上": "買い", "下": "売り"}                  # 三角の表は抜けた向きを 上・下 で書いている


def old_rows():
    """step_do_k44 / k44b が作った値 -> {今の表の id: dict}"""
    o = {}
    for r in pd.concat([rd("step_do_k44.csv.gz"), rd("step_do_k44b.csv.gz")]).to_dict("records"):
        if r["kind"] in ("線", "線の残り"): o[r["id"]] = r
        elif r["kind"] in ("三角446確かめ", "三角確かめ後"): o[str(r["id"]) + "_cf"] = r
    return o


def differs(a, b):
    out = []
    for c in COLS:
        try: same = str(a[c])[:16] == str(b[c])[:16] if c == "入る時刻_utc" else abs(float(a[c]) - float(b[c])) < 1e-6
        except (ValueError, TypeError): same = False
        if not same: out.append(c)
    if "向き" in a and SIDE.get(a["向き"], a["向き"]) != b["向き"]: out.append("向き")
    return out


def main(sec):  # K44
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#")
    M = M[M.組_合わせ.isin(["主", "重ね"])].set_index("id", drop=False); assert len(M) == 2575 and M.index.is_unique
    old = old_rows(); todo_all = [i for i in M.id if i not in old or differs(old[i], M.loc[i])]
    WORK.mkdir(parents=True, exist_ok=True); p = WORK / "k44.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else dict(rows={}, hits=[], got=[])
    todo = [i for i in todo_all if i not in done["rows"]]
    if todo:
        V, E2, CY, CX, BE = K.V, K.E2, K.CY, K.CX, K.BE
        m1, c, d = V.A.load(); assert str(m1.t.max()) < "2024-02-01"
        d = BE.stripped(d); del c
        fake = lambda *a, **kw: (m1, None, d)
        for mod in K.modules():
            A = getattr(mod, "A", None)
            if A is not None and hasattr(A, "load"): A.load = fake
        got = K.block(); assert got
        m = E2.B.arrays(m1); ml = CX.L.arrays(m1); mm = EI.arrays(m1)
        tabs = {n: E2.B.rows_of(n) for n in V.A.NAMES}
        idx = {n: {x.id: x for x in v[0].itertuples(index=False)} for n, v in tabs.items()}
        Y = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
        q_ = {}; real = CX.L.trade

        def keep(*a):
            q_["q"] = real(*a); return q_["q"]
        CX.L.trade = keep
        t0 = time.time()
        for i in todo:
            if time.time() - t0 > sec: break
            r = M.loc[i]; sg = 1 if r.向き == "買い" else -1; kind = ""
            try:
                if r.形 == "e2":
                    name = next(n for n in V.A.NAMES if i in idx[n]); X, G, _b, B2, B3 = tabs[name]; x = idx[name][i]
                    o = E2.one(d, m, x, G, B2[i], B3[i]); assert o["e2_status"] in V.ENTER, o["e2_status"]
                    Te = NS(o["e2_t"]); E = float(o["e2_px"]); side = x.side; assert (1 if side == "買い" else -1) == sg
                    st = EI.line_stops(mm, d, EI.J.scene(d, x, G, B3[i]), Te)["s6"]
                else:
                    assert r.形 == "c_cf"; q_.clear(); o, _h = CX.confirmed(d, ml, Y.loc[i[:-3]])
                    Te = NS(o["確かめ_入る時刻"]); E = float(o["確かめ_入る値段"]); side = o["確かめ_向き"]
                    pp = int(np.searchsorted(d.end["M5"], np.datetime64(q_["q"]["stop_swing_t"], "ns"), "left"))
                    st = EI.repair(mm, d, sg, pp, Te)
                stop = None if st is None else EI.placed(sg, E, st["新"])
                tp, tpk = EI.F.targets(d, Te, sg, E)["今"]
                W = [float(w) for w, _q in K10.old_weeks(CY, d, Te, sg, E) if sg * (w - E) > 5e-4 and sg * (tp - w) > 5e-4]
                if W: tp, tpk = min(W, key=lambda w: sg * w), "週足の山谷"
                new = dict(向き=side, 入る時刻_utc=str(Te)[:16], 入る値段=E, 損切り=np.nan if stop is None else stop, 利確=round(float(tp), 3), 利確の種類=tpk,
                           損切りを移した_pips=st["越えた"] if st else "", 昔の週足の壁を使った="○" if W else "")
                done["rows"][i] = new; p.write_bytes(pickle.dumps(done))
            except K.Indicator as e:
                tb = e.__traceback__; where = []
                while tb: co = tb.tb_frame.f_code; where.append(f"{Path(co.co_filename).name}:{co.co_name}:{tb.tb_lineno}"); tb = tb.tb_next
                done["rows"][i] = dict(指標で止まった=" < ".join(where[::-1][:4]))
        late = K.block()
        done["got"] = sorted(set(done["got"]) | set(got) | set(late)); done["hits"] += K.HITS
        p.write_bytes(pickle.dumps(done))
    left = [i for i in todo_all if i not in done["rows"]]
    print("作り直す行", len(todo_all), "済み", len(todo_all) - len(left), "指標の呼び出し", len(done["hits"]), sorted(set(done["hits"])))
    if left: return
    R = []
    for i in M.id:
        r = M.loc[i]
        if i in done["rows"]:
            new = done["rows"][i]; how = "今回の作り直し(FI2)"
        else:
            new = old[i]; how = "step_do_k44" + ("b" if new["kind"] in ("線の残り", "三角446確かめ") else "")
        bad = ["指標で止まった"] if "指標で止まった" in new else differs(new, r)
        R.append(dict(id=i, 形=r.形, 作り方=how, 今の表と違う列="・".join(bad) or "無し", 向き=SIDE.get(new.get("向き", ""), new.get("向き", "")), **{c: new.get(c, "") for c in COLS}, 備考=new.get("指標で止まった", "")))
    R = pd.DataFrame(R)
    head = "# 実験。観測専用 / 売買未使用。手順FI2(K44): 指標(平均線・RSI・MACD・ボリンジャー)を呼んだら止まる形で作った入る足・値段・損切り・利確と、step_dw7_main の違い。勝ち負けは無い。作り方 code/step_fi2_k44.py。\n"
    (TAB / "step_fi2_k44.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), R.作り方.value_counts().to_dict(), "違う行", int((R.今の表と違う列 != "無し").sum()), R.今の表と違う列.value_counts().to_dict())
    for x in R[R.今の表と違う列 != "無し"].head(15).itertuples(): print(x.id, x.今の表と違う列, x.入る値段, x.損切り, x.利確, M.at[x.id, "入る値段"], M.at[x.id, "損切り"], M.at[x.id, "利確"], x.備考)
    print("昔の週足の壁を使った行", [i for i, v in done["rows"].items() if v.get("昔の週足の壁を使った")])


def group():
    """今の表の 主/重ね を、指標を止めて当て直す(step_fe2.main と同じ組み立て)。2倍以上は値段から計算し直す。"""
    m1 = EI.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    assert K.block(); before = len(K.HITS)
    rd2 = lambda f: rd(f)
    C = rd2("step_dw7_main.csv.gz"); D5 = rd2("step_dw5_main.csv.gz"); old3 = dict(zip(D5.id, D5.組_三角だけ))
    ev = rd("step_bn_events.csv.gz").set_index("id"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id")
    X = C.copy(); X["前の三角だけ"] = [old3.get(i, EI.CMP) for i in X.id]
    X["ok"] = [EI.ratio(1 if r.向き == "買い" else -1, float(r.入る値段), float(r.損切り), float(r.利確))[1] for r in C.itertuples()]
    a, b = EI.regroup(X, EI.arrays(m1), ev, conf, bl)
    print("行", len(C), "違う行 組_合わせ", int((np.array(a) != C.組_合わせ.values).sum()), "組_三角だけ", int((np.array(b) != C.組_三角だけ.values).sum()), "2倍以上", int((np.where(X.ok, "○", "×") != C["2倍以上"].values).sum()), "指標の呼び出し", len(K.HITS) - before)


if __name__ == "__main__":
    if sys.argv[1:] == ["group"]:
        group(); sys.exit()
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 35)
