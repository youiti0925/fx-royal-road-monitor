"""実験。観測専用 / 売買未使用。手順IZ の材料: 2,415 場面の e0・e1 の入る所・損切り・利確(追記 35)。勝ち負けは作らない。
決まりは主と同じ(step_rc2_forms と同じ関数: 損切り = step_ei.line_stops の s6、利確 = step_rc2_forms.targets、2 倍 = step_ei.ratio)。入る時刻より前の足だけ。
python3 -B step_iz_e0e1.py build 秒 [番目 全部]   1 行ずつ作る(続きから)
python3 -B step_iz_e0e1.py cut 秒 [番目 全部]     入る時刻より後の足を全部消して作り直し、同じか
python3 -B step_iz_e0e1.py group                  e0 の組(重ね・落ちた)を、ある時刻より後の足を消して作り直し、同じか
python3 -B step_iz_e0e1.py table                  tables/step_iz_e0e1.csv.gz と step_iz_e0_out.csv.gz(外れた e0 の場面)。主の 1,693 は step_rc2_forms と照らす"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/hn2/e0e1")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


RC = _load("ize_rc2", "step_rc2_forms.py")
EI, F, J, A, np, pd, rd, NS = RC.EI, RC.F, RC.J, RC.A, RC.np, RC.pd, RC.rd, RC.NS
MAIN_BOTH, E0_ONLY, MAIN_ONLY = "主と e0 の主の組の両方", "e0 の主の組だけ(主は入らない)", "主だけ(後の足が要る主の選びで入った)"


def scenes():
    """2,415 場面(step_ix_bsbe_all の id)。-> DataFrame"""
    X = pd.read_csv(TAB / "step_ix_bsbe_all.csv.gz", dtype=str, keep_default_na=False, comment="#")
    assert len(X) == 2415 and not X.id.duplicated().any()
    return X[["id", "形", "向き", "主の組", "場面の時刻_e0"]]


def value(d, m, s, T, E):
    """-> (状態, 損切り, 利確)。T までの足だけ。"""
    z = EI.line_stops(m, d, s, T)["s6"]
    st = None if z is None else RC.placed(s["sg"], E, z["新"])
    if st is None: return "置けない", None, None
    t = RC.targets(d, T, s["sg"], E)["今"]
    if t is None or not s["sg"] * (t[0] - E) > 1e-9: return "利確が無い", st, None
    return ("入る" if EI.ratio(s["sg"], E, st, t[0])[1] else "見送り(2倍に足りない)"), st, t[0]


def todo(part):
    k, n = part
    return [(r.id, f, r.形) for r in scenes().itertuples() for f in ("e0", "e1")][k::n]


def done_of(name):
    out = {}
    for p in WORK.glob(name + "*.pkl"): out.update(pickle.loads(p.read_bytes()))
    return out


def build(sec, part):
    m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"; m = EI.arrays(m1); S = F.scenes(); E_ = F.entries()
    p = WORK / f"build{part[0]}.pkl"; done = done_of("build"); mine = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i, f, form in todo(part):
        if (i, f) in done: continue
        if time.time() - t0 > sec: break
        if form != "e2": mine[(i, f)] = dict(状態="三角には無い"); continue
        if i not in E_[f]: mine[(i, f)] = dict(状態="合図が来ない"); continue
        x, G, B3, _B2 = S[i]; s = J.scene(d, x, G, B3[i]); T, E = NS(E_[f][i][0]), float(E_[f][i][1])
        assert T >= s["T"], (i, f, "場面の時刻より前")
        status, st, tp = value(d, m, s, T, E)
        mine[(i, f)] = dict(状態=status, 入る時刻_utc=str(T)[:16], 入る値段=E, 損切り=st, 利確=tp)
    p.write_bytes(pickle.dumps(mine)); done = done_of("build"); print("作った", len(done), "/", 2 * 2415, f"{time.time() - t0:.0f}秒")


def cut(sec, part):
    """入る足の始値より後を全部消す(5 分足・1 時間足…は閉じた物だけ、1 分足は入る足の始値だけ残す)。入る時刻・値段・損切り・利確・状態を作り直す。"""
    B = done_of("build"); m1, c, d = A.load(); m = EI.arrays(m1); mj = J.arrays(m1); S = F.scenes()
    V = _load("ize_cv", "step_cv_build.py")
    p = WORK / f"cut{part[0]}.pkl"; done = done_of("cut"); mine = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i, f, form in todo(part):
        if (i, f) in done: continue
        if time.time() - t0 > sec: break
        w = B[(i, f)]
        if "入る時刻_utc" not in w: continue
        T = NS(w["入る時刻_utc"]); dc = V.cut_d(d, T); assert all(dc.end[k][-1] <= T for k in dc.end)
        x, G, B3, _B2 = S[i]; s = J.scene(dc, x, G, B3[i])
        k_ = int(np.searchsorted(m["t"], T, "left")); ms = {k: v[:k_] for k, v in m.items()}
        ke = int(np.searchsorted(mj["t"], T, "left")); mc = {k: v[:ke + 1].copy() for k, v in mj.items()}
        for k in mc:
            if k not in ("t", "bo", "ao"): mc[k][ke] = np.nan
        k0 = int(np.searchsorted(mc["t"], s["T"], "left"))
        if f == "e0": at = k0
        else:
            status, b = J.e1_find(dc, mc, s, k0); at = None if status != "入る" else b + 1
        bad = []
        if at != ke: bad.append("入る時刻")
        else:
            E = float(mc["ao" if s["sg"] > 0 else "bo"][ke])
            if abs(E - w["入る値段"]) > 5e-4: bad.append("入る値段")
        again = value(dc, ms, s, T, w["入る値段"])
        if again[0] != w["状態"]: bad.append("状態")
        for n, a, b_ in (("損切り", again[1], w["損切り"]), ("利確", again[2], w["利確"])):
            if (a is None) != (b_ is None) or (a is not None and abs(a - b_) > 5e-4): bad.append(n)
        mine[(i, f)] = bad
    p.write_bytes(pickle.dumps(mine)); done = done_of("cut"); need = sum("入る時刻_utc" in w for w in B.values())
    print("後の足を消して作り直し", len(done), "/", need, "違う行", sum(bool(v) for v in done.values()), [(k, v) for k, v in done.items() if v][:5], f"{time.time() - t0:.0f}秒")


def e0_rows():
    X = pd.read_csv(TAB / "step_ef2_e0.csv.gz", dtype=str, keep_default_na=False, comment="#"); assert not X.id.duplicated().any(); return X


def group():
    """e0 の組(主・重ね・落ちた)の決まり(step_ef.build と同じ holding)を、切った足で作り直す。切る所より前に入る行が同じなら、先の足は要らない。"""
    X = e0_rows(); N = F.N; ev = rd("step_bn_events.csv.gz").set_index("id"); m1 = A.load()[0]; m = EI.arrays(m1)
    q = X[X["2倍以上"] == "○"]
    U = pd.DataFrame(dict(id=q.id.values, side=q["向き"].values, t=q["入る時刻_utc"].values, e2_t="", tf_rank=[N.TFRANK[ev.line_tf[i]] for i in q.id], brk_t=[ev.brk_t[i] for i in q.id],
                          line_key=[ev.line_key[i] for i in q.id], src="行", e2_status="入る", e2_px=q["入る値段"].values, stop=q["損切り"].values, tp=q["利確"].values))

    def groups(mm, UU):
        H = N.holding(mm, UU); return {i: "主" if h == "×" else "重ね" for i, h in zip(UU.id, H.held_same_side)}
    full = groups(m, U); table = dict(zip(X.id, X["組_合わせ"]))
    assert all(table[i] == g for i, g in full.items()) and set(table[i] for i in X.id if i not in full) <= {"落ちた(数えない)"}, "e0 の組の作り直しが表と違う"
    bad = n = 0
    for cut_t in ("2022-05-01", "2022-08-01", "2022-11-01", "2023-02-01", "2023-05-01", "2023-08-01", "2023-11-01"):
        part = U[U.t.str[:16] < cut_t].reset_index(drop=True); keep = m["t"] < NS(cut_t)
        got = groups({k: v[keep] for k, v in m.items()}, part)
        bad += sum(got[i] != full[i] for i in got); n += len(got)
    print("e0 の組: 表と同じ", len(full), "行。後の足を消して作り直し 7 回", n, "行、違い", bad)


def table():
    B = done_of("build"); C = done_of("cut"); sc = scenes(); assert len(B) == 2 * len(sc)
    need = {k for k, w in B.items() if "入る時刻_utc" in w}; assert need <= set(C), f"cut が済んでいない {len(need - set(C))}"
    assert not any(C[k] for k in need), "後の足を消すと違う行がある"
    e0 = e0_rows().set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id")
    rows = []
    for r in sc.itertuples():
        g = e0.at[r.id, "組_合わせ"] if r.id in e0.index else "表に無い"
        why = (MAIN_BOTH if g == "主" else MAIN_ONLY) if r.主の組 == "主" else E0_ONLY
        assert r.主の組 == "主" or g == "主", (r.id, "e0 の組が主でないのに主にも無い")
        for f in ("e0", "e1"):
            w = B[(r.id, f)]
            rows.append(dict(id=r.id, 形=f, 向き=r.向き, 状態=w["状態"], 合図の状態="三角" if r.形 != "e2" else pre.at[r.id, f"{f}_status"], 入る時刻_utc=w.get("入る時刻_utc", ""), 入る値段=w.get("入る値段"), 損切り=w.get("損切り"), 利確=w.get("利確"),
                             場面の時刻_e0=r.場面の時刻_e0, e0の組=g, 入れた訳=why, 後の足が要る訳で入った="○" if why == MAIN_ONLY else "×"))
    X = pd.DataFrame(rows)
    # 主の 1,693 は step_rc2_forms(主と同じ決まりの表)と同じか
    R = RC.forms_table(); bad = []; n = 0
    R = R[R.形.isin(["e0", "e1"])].set_index(["id", "形"])
    for r in X[X.id.isin(set(R.index.get_level_values(0)))].itertuples():
        a = R.loc[(r.id, r.形)]; n += 1
        full = r.状態 in ("入る", "見送り(2倍に足りない)")
        if full != (a.作れない理由 == ""): bad.append((r.id, r.形, r.状態, a.作れない理由)); continue
        if full and (r.入る時刻_utc != a.入る時刻_utc or max(abs(float(x) - float(y)) for x, y in ((r.入る値段, a.入る値段), (r.損切り, a.損切り), (r.利確, a.利確))) > 5e-4 or (r.状態 == "入る") != (a["2倍以上"] == "○")):
            bad.append((r.id, r.形, "値が違う"))
    print("主の 1,693 × 2 を step_rc2_forms と照らした", n, "行、違い", len(bad), bad[:5])
    assert n == 2 * 1693 and not bad
    head = "# 実験。観測専用 / 売買未使用。手順IZ の材料: 2,415 場面の e0・e1 の入る所・損切り・利確(主と同じ決まり。入る時刻より前の足だけ)。勝ち負けは無い。作り方 code/step_iz_e0e1.py。\n"
    (TAB / "step_iz_e0e1.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False, lineterminator="\n")).encode(), mtime=0))
    # e0 の合図があったのに 2,415 に無い場面(訳は e0 の時刻までに分かる物だけのはず)
    have = set(sc.id); out = []
    for i, w in pre[pre.e0_status == "入る"].iterrows():
        if i in have: continue
        g = e0.at[i, "組_合わせ"] if i in e0.index else "表に無い(損切りが置けないか利確が無い)"
        assert g != "主", i
        out.append(dict(id=i, e0_t=w.e0_t, 外れた訳=g, e0の時点で分かる="○"))
    O = pd.DataFrame(out)
    (TAB / "step_iz_e0_out.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。e0 の合図があったのに 2,415 に無い場面と訳。作り方 code/step_iz_e0e1.py。\n" + O.to_csv(index=False, lineterminator="\n")).encode(), mtime=0))
    for f in ("e0", "e1"): print(f, X[X.形 == f].状態.value_counts().to_dict())
    print("入れた訳(場面)", X[X.形 == "e0"].入れた訳.value_counts().to_dict(), "主だけの中の e0 の組", X[(X.形 == "e0") & (X.入れた訳 == MAIN_ONLY)].e0の組.value_counts().to_dict())
    print("外れた e0 の場面", len(O), O.外れた訳.value_counts().to_dict())
    print("場面の時刻より前の e0", int((pre.loc[list(have & set(pre.index))].pipe(lambda p: (p.e0_t != "") & (p.e0_t.str[:16] < p.time_utc.str[:16]))).sum()))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); a = sys.argv[1:]
    if a[:1] in (["build"], ["cut"]) and len(a) in (2, 4): {"build": build, "cut": cut}[a[0]](float(a[1]), (int(a[2]), int(a[3])) if len(a) == 4 else (0, 1))
    elif a == ["group"]: group()
    elif a == ["table"]: table()
    else: print(__doc__)
