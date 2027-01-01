"""実験。観測専用 / READY通知不可 / 売買未使用。手順CM: 直した表をまとめて「数える時に使う表」tables/step_cm_trades.csv.gz を作る。
行は減らさない。止める条件は足さない。勝ち負け・合計は計算しない。入った後の列は入れない。K の式は写さず、元の手順の関数を読み込む。
python -B step_cm_merge.py [--time scene|entry] [--out NAME]   (何も付けなければ: CK の表があれば entry、無ければ scene)
python -B step_cm_merge.py facts [行数]   entry の時だけ先に要る。入る時刻の事実を12に分けて3本同時で作る(途中で止めても続きから)
三角・K09・型の抜けの文の材料は tables/step_ct_mat_*.csv.gz(code/step_ct_materials.py)。scratchpad の途中の物は要らない。
scene は前の手順が作った事実の表をそのまま使う(数十秒)。"""
import gzip
import hashlib
import importlib.util
import json
import os
import multiprocessing as mp
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
SCR = Path(os.environ.get("CM_SCR", "/tmp/claude-0/s/297670254253/scratchpad")); CACHE = SCR / "cm"      # 空でも動く(無い控えは作る)

# ---- 入力(ここ1か所)。左から順に、最初にある表を使う。 ----
SPEC = {
    "数える表": ["step_cv_trades.csv.gz", "step_cd_trades.csv.gz"],             # 行・値段・損切り・利確・数える組。左の表が来れば自動でそれ
    "CK_線": ["step_ck_items.csv.gz"],                                          # BQ 入る時刻で付け直した45項目
    "CK_三角": ["step_ck_items_tri.csv.gz", "step_ck_items.csv.gz"],           # BQ は線と三角を1つの表に出す
    "CK_理由": ["step_ck_reasons.csv.gz"],                                          # BQ。列 id,item,answer,numbers(入る時刻で測った数・文)
    "CL_線": ["step_cl_items.csv.gz", "step_cg_items.csv.gz"],                   # BM
    "CL_三角": ["step_cl_items_tri.csv.gz", "step_cg_items_tri.csv.gz"],
    "CC_K24": ["step_cc_k24_fix.csv.gz", "step_cc_k24_rebuild.csv.gz"],          # BI(rebuild は今の値と違い0)
    "勢い": ["step_ca_entry.csv.gz"],                                            # BP(step_cd_final の build() が読む)
    "4点": ["step_cj_points.csv.gz"],
}
FACTS = "step_ct_facts_entry.csv.gz"; NPART, NPROC = 12, int(os.environ.get("CM_NPROC", "3"))                       # 入る時刻の事実は12に分け、同時は3つまで(4つだと3+1の2回になり速くならない)
FROM_CL = ["K23", "K33", "K38"]            # この3つは BM の直しが勝つ(CK は前の決め方の式)
CL_IF_CHANGED = ["K29", "K30"]             # BM の表が BM3 から変えた行だけ BM の答え。他は CK(CK が無い時は BM の表と同じ)
RECOMPUTED = ["K47", "K48", "K49", "K50"]
CL_COLS = ["K38_name", "K38_name_before", "K38_dir", "line_name", "pattern_break", "K38_both2", "pattern_height_atr", "prior_move_atr", "prior_move_dir", "triple_neck", "triple_broke"]


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


CD = _load("cmcd", "step_cd_final.py")
CL = _load("cmcl", "step_cl_build.py")
pd, np, M3, B2, TB, OK, NG, NA = CD.pd, CL.np, CL.M3, CL.B2, CL.TB, "○", "×", "対象外"
ITEMS = CD.ITEMS


def rd(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def pick(key, need=True):
    for f in SPEC[key]:
        if (TAB / f).exists(): return f
    assert not need, (key, SPEC[key]); return None


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


MAT = _load("cmmat", "step_ct_materials.py")


def trades():
    """数える表を読む(SPEC の1か所)。勢いの列は step_ca_entry の今の値に差し替える(表に無い行は数える表の値のまま)。"""
    f = pick("数える表"); R = rd(f); assert R.id.is_unique
    ca = rd(pick("勢い")); ca = ca[ca["主"] == "○"].set_index("id"); hit = R.id.isin(ca.index).values
    for c in CD.CA: R.loc[hit, c] = ca.loc[R.id[hit], c].values
    for c, k in (("線からの離れ_pips", "line_dist_pips"), ("線からの離れ_ATR", "line_dist_atr")): R.loc[hit, c] = ca.loc[R.id[hit], k].values
    return f, R, int((~hit).sum())


def ck_module():
    return _load("cmck", "step_ck_build.py")


def facts_stamp():
    return "".join(sha(HERE / "code" / f)[:4] for f in ("step_bn_items2.py", "step_bi_table.py", "step_by_k09.py", "step_be_table.py"))


def read_facts():
    """tables/ の事実の表と、途中の控え(scratchpad)を合わせて読む。"""
    done = {}
    if (TAB / FACTS).exists():
        t = rd(FACTS)
        for i, key, js in zip(t.id, t.key, t.json): done[i] = (tuple(json.loads(key)), *json.loads(js))
    for part in sorted(CACHE.glob(f"part_{facts_stamp()}_*.pkl")): done.update(pickle.loads(part.read_bytes()))
    return done


def save_facts(done):
    t = pd.DataFrame([dict(id=i, key=json.dumps(v[0], ensure_ascii=False), json=json.dumps(v[1:], ensure_ascii=False, default=MAT.plain)) for i, v in sorted(done.items())])
    head = f"# 実験。観測専用。手順CT。K47〜K50 の材料を入る時刻の足で作った物(step_cm_merge.py facts)。作った時のコードの印 {facts_stamp()}\n"
    (TAB / FACTS).write_bytes(gzip.compress((head + t.to_csv(index=False)).encode(), mtime=0))


def facts_stage(rows, limit=None):
    """線の行ごとの事実を、BQ の step_ck の部品で入る時刻の時点で作る。rows: id -> (T, sg, tf, K31)。"""
    CACHE.mkdir(parents=True, exist_ok=True); (SCR / "be").mkdir(parents=True, exist_ok=True)
    done = read_facts(); todo = [i for i, r in rows.items() if done.get(i, (None,))[0] != r][:limit]
    if not todo: return done
    t0 = time.time(); CK = ck_module(); F = CK.F
    d = F.load(SCR / "be"); F.targets_all(); src = dict(zip(F.both().id, F.both().src))
    yB, yP = CK.BY.load()[:2]; C = dict(yB=yB, yP=yP)
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")

    def one(i):
        T, sg, tf, k31 = rows[i]; side = "買い" if sg > 0 else "売り"
        targets = F.context.targets[src[i]]; scene = (it.at[i, "time_utc"], side); added = (T, side) != scene
        if added: targets[(T, side)] = targets[scene]
        f = CK.N2.facts_of(d, T, sg, tf)
        s = CK.BI.setup(d, dict(src=src[i], time_utc=T, side=side))
        raw = CK.BI.k45_cols(s["x"])["k45_state_verdict"]
        w = CK._k09(C, {i: f["facts"]}, dict(id=i, time_utc=T, side=side, K31=NG if k31 == NA else k31))
        if added: del targets[(T, side)]
        return rows[i], f, raw, w

    def work(k):
        part = CACHE / f"part_{facts_stamp()}_{k}.pkl"; out = pickle.loads(part.read_bytes()) if part.exists() else {}; t1 = time.time()
        for n, i in enumerate(todo[k::NPART]):
            out[i] = one(i)
            if n % 25 == 24: part.write_bytes(pickle.dumps(out)); print("事実", k, n + 1, f"{time.time() - t1:.0f}秒", flush=True)
        part.write_bytes(pickle.dumps(out)); print("終わり", k, f"{time.time() - t1:.0f}秒", flush=True)
    ctx = mp.get_context("fork"); waiting, running, failed = list(range(NPART)), [], []
    while waiting or running:
        while waiting and len(running) < NPROC:
            p = ctx.Process(target=work, args=(waiting.pop(0),)); p.start(); running.append(p)
        time.sleep(1)
        failed += [p.exitcode for p in running if p.exitcode not in (None, 0)]
        running = [p for p in running if p.exitcode is None]
    assert not failed, failed
    done = read_facts(); save_facts(done)
    for part in CACHE.glob(f"part_{facts_stamp()}_*.pkl"): part.unlink()
    print("事実を作った", len(todo), "行", f"{time.time() - t0:.0f}秒", flush=True)
    return done


def ck_reasons():
    """(id, 項目) -> (CK の答え, 数)。表が無ければ空。絵の理由の文は、これがあれば作り直さずにここから取る。"""
    f = pick("CK_理由", False)
    if not f: return {}
    t = rd(f); assert {"id", "item", "answer", "numbers"} <= set(t.columns), (f, list(t.columns))
    assert not t.duplicated(["id", "item"]).any(), f
    return {(i, k): (a, n) for i, k, a, n in zip(t.id, t["item"], t.answer, t.numbers)}


def recompute_all(R, line_ids, FS):
    """線の行の K47〜K50 を BM の recompute_lines で1回で作り直す。表は全 9,585 行を渡す決まりなので、BM の表に数える表の行の
    まとめた答えを差し込む。FS があれば(entry)、事実・K09・K45・K01 を入る時刻の物に差し替える。"""
    o = rd(pick("CL_線")).set_index("id", drop=False)
    for k in ITEMS: o.loc[line_ids, k] = R.loc[line_ids, k].values
    o.loc[line_ids, "pattern_break"] = R.loc[line_ids, "pattern_break"].values
    CL.WK = MAT.load_k09()
    load, read_ = TB.load_facts, M3.read; IN = MAT.load_pb()
    unclear = {i for i, f, b in zip(o.id, o.line_name, o.K38_both2) if b not in ("", OK) and CL.isline(f)}
    text = lambda i, pb: "形がはっきりしないので型の抜けに数えない" if i in unclear else IN[i]["pb_text"]   # BM と同じ。文の「逆の型」を K47_型 が読む
    if FS:
        CL.WK = {**CL.WK, **{i: FS[i][3] for i in line_ids}}
        TB.load_facts = lambda p: {**load(p), **{i: FS[i][1] for i in line_ids if i in load(p)}}

        def read_at(name, p):
            t = read_(name, p)
            for table, col, val in (("step_bi_table.csv.gz", "k45_state_verdict", lambda i: FS[i][2]), ("step_bh_table.csv.gz", "K01_agree", lambda i: R.at[i, "K01"])):
                if name == table:
                    t = t.copy(); hit = [i for i in line_ids if i in t.index]; t.loc[hit, col] = [val(i) for i in hit]
            return t
        M3.read = read_at
    bp_main = B2.bp_main
    def bp_rows():                       # K47_損切りの位置 は、数える表の今の値段・損切り・利確で見る
        bp = bp_main()
        for i in line_ids: bp[i] = {**bp.get(i, {}), **{k: R.at[i, k] for k in ("id", "形", "入る値段", "損切り", "利確", "倍率")}}
        return bp
    CL.B2.bp_main = bp_rows
    out = []
    try:
        for p in CL.PER:
            g = o[o.period == p]; ids = list(g.id)
            why = {i: M3.with_pb(w, pb, text(i, pb)) for i, w, pb in zip(ids, read_("items45_{p}.csv.gz", p).reindex(ids).K33_why, g.pattern_break)}
            out.append(CL.recompute_lines(g.reset_index(drop=True), p, dict(zip(ids, g.pattern_break)), why, dict(zip(ids, g.K33))))
    finally: TB.load_facts, M3.read, CL.B2.bp_main = load, read_, bp_main
    return pd.concat(out).set_index("id")


def main(mode=None, out="step_cm_trades.csv.gz", only_facts=False, limit=None):
    basef, R, no_ca = trades(); ids = list(R.id); R = R.set_index("id", drop=False)
    is_tri = (R["形"] == "c").values; line_ids = [i for i, t in zip(ids, is_tri) if not t]; tri_ids = [i for i, t in zip(ids, is_tri) if t]
    source = {k: [basef] * len(ids) for k in ITEMS}
    pos = {i: n for n, i in enumerate(ids)}

    def put(col, idlist, values, label):
        vals = list(values); R.loc[idlist, col] = vals
        if col in source:
            for i in idlist: source[col][pos[i]] = label

    ck = (pick("CK_線", False), pick("CK_三角", False))
    mode = mode or ("entry" if all(ck) else "scene")
    used = dict(数える表=basef, 勢い=pick("勢い"))
    if no_ca: print("勢いの表に無い行(数える表の値のまま)", no_ca)
    for sec, idl, ckf in (("線", line_ids, ck[0]), ("三角", tri_ids, ck[1])):
        if ckf:
            t = rd(ckf).set_index("id"); miss = [k for k in ITEMS if k not in t.columns]; assert not miss, (ckf, miss)
            for k in ITEMS: put(k, idl, t.loc[idl, k], ckf)
            used[f"CK_{sec}"] = ckf
        clf = pick(f"CL_{sec}"); cl = rd(clf).set_index("id"); used[f"CL_{sec}"] = clf
        b3 = rd("step_bm3_items.csv.gz" if sec == "線" else "step_bm3_items_tri.csv.gz").set_index("id")
        for k in FROM_CL: put(k, idl, cl.loc[idl, k], clf)
        for k in CL_IF_CHANGED:
            ch = [i for i in idl if (cl.at[i, k] != b3.at[i, k]) or not ckf]
            put(k, ch, cl.loc[ch, k], clf)
        for c in CL_COLS:
            if c not in R: R[c] = ""
            if c in cl: R.loc[idl, c] = cl.loc[idl, c].values
    ccf = pick("CC_K24", False)
    if ccf and (ccf.endswith("_fix.csv.gz") or not ck[0]):
        cc = rd(ccf).set_index("id"); col = next(c for c in ("K24_fix", "K24") if c in cc.columns)
        hit = [i for i in line_ids if i in cc.index]; put("K24", hit, cc.loc[hit, col], ccf); used["CC_K24"] = ccf

    # ---- K41: 逆向きの名前だけの確認の足は ×(手順CZ。前の答えは K41_any) ----
    sp = importlib.util.spec_from_file_location("cm_cz", HERE / "code/step_cz_cols.py"); CZ = importlib.util.module_from_spec(sp); sp.loader.exec_module(CZ)
    R["K41_any"] = R["K41"]
    if not only_facts:
        k41, names = CZ.apply_k41(R, mode, ck_reasons() if mode == "entry" else {})
        put("K41", ids, k41, "手順CZ(確認の足の向き)"); R["K41_name"] = names

    # ---- K47〜K50 を1回で作り直す ----
    before = R[RECOMPUTED].copy()
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    rows = {}
    for i in line_ids:
        T = R.at[i, "入る時刻_utc"][:16] if mode == "entry" else it.at[i, "time_utc"]
        rows[i] = (T, 1 if R.at[i, "向き"] == "買い" else -1, it.at[i, "tf"], R.at[i, "K31"])
    if only_facts:
        facts_stage(rows, limit); return
    FS = None
    if mode == "entry":
        FS = read_facts()
        lack = [i for i in line_ids if FS.get(i, (None,))[0] != rows[i]]
        assert not lack, f"入る時刻の事実が無い行 {len(lack)}。先に python -B step_cm_merge.py facts"
    W = recompute_all(R, line_ids, FS)
    for k in RECOMPUTED: put(k, line_ids, W.loc[line_ids, k], f"作り直し({mode})")
    subs = [c for c in W.columns if c.startswith(("K47_", "K49_", "K50_")) and not c.endswith(("_why", "_reason")) and not c.startswith("K47_リスク")]
    for c in subs: R.loc[line_ids, c] = W.loc[line_ids, c].values
    # 三角: BM の recompute_tri を読み込んで使う。他の入力の列は、まとめた表の値に差し替えてから渡す
    IN = MAT.load_pb(); X = MAT.load_tri(); CL.WK = MAT.load_k09()
    o = R.loc[tri_ids].reset_index(drop=True)
    b2t = rd("step_bn_items2.csv.gz").set_index("id")
    why = {i: M3.with_pb(rd_why, R.at[i, "pattern_break"], IN[i]["pb_text"] if IN[i]["pb"] == R.at[i, "pattern_break"] else "形がはっきりしないので型の抜けに数えない") for i, rd_why in zip(tri_ids, rd("step_bn_items.csv.gz").set_index("id").loc[tri_ids, "K33_why"])}
    orig = M3.recompute

    def with_merged(T, facts):
        T = T.copy()
        for k in ("K08", "K15", "K17", "K36", "K42", "K43", "K53"):
            new = R.loc[list(T.id), k].values
            if k == "K36": new = np.where(new == NA, NG, new)
            base = b2t.loc[list(T.id), k].values if k in b2t.columns else T[k].values
            changed = (new != "") & (R.loc[list(T.id), k].values != rd("step_bm3_items_tri.csv.gz").set_index("id").loc[list(T.id), k].values)
            T[k] = np.where(changed, new, base)
        return orig(T, facts)
    CL.M3.recompute = with_merged
    try: Wt = CL.recompute_tri(o, IN, X, dict(zip(tri_ids, R.loc[tri_ids, "pattern_break"])), why, dict(zip(tri_ids, R.loc[tri_ids, "K33"]))).set_index("id")
    finally: CL.M3.recompute = orig
    for k in RECOMPUTED: put(k, tri_ids, Wt.loc[tri_ids, k], f"作り直し(三角)")
    for c in subs:
        if c in Wt: R.loc[tri_ids, c] = Wt.loc[tri_ids, c].values
    R["K48_all8"] = [OK if all(R.at[i, f"K47_{k}"] == OK for k in TB.C.EIGHT) else NG for i in ids]

    # ---- 印 ----
    pj = rd(pick("4点")).set_index("id"); used["4点"] = pick("4点")
    R["4点の有無"] = ["○" if i in pj.index and pj.at[i, "ok"] == OK else "×" for i in ids]
    ba3 = pd.concat([rd(f"step_ba3_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    bl = rd("step_bl_tri.csv.gz").set_index("id")
    bltab = rd("step_bn_items.csv.gz").set_index("id")
    stop_col = next((c for t in (bl, bltab) for c in ("BL_stop_px", "stop_px", "s6_px") if c in t.columns), None)
    seen = []
    new_stop = "損切り_old" in R.columns
    for i, t in zip(ids, is_tri):
        if ck[1 if t else 0] or new_stop: seen.append(R.at[i, "損切り"])   # CK も CV(損切り_old の列がある表)も、その表の行の損切りで付けた
        elif not t: seen.append(ba3.at[i, "s6_px"])
        else: seen.append(next((tb.at[i, stop_col] for tb in (bl, bltab) if stop_col and stop_col in tb.columns), ""))
    R["答えが見た損切り"] = seen
    R["K47_50の時刻"] = [R.at[i, "入る時刻_utc"][:16] if mode == "entry" or t else it.at[i, "time_utc"] for i, t in zip(ids, is_tri)]
    R = R.reset_index(drop=True)
    late = [c for c in R.columns if CD.AFTER.search(c) and not c.startswith("K50_")]   # K50 の問いの名前「足が出た」は入る前の事
    assert list(R.id) == ids and not late, late
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CM。勝ち負けは計算していない。45項目の時刻={mode}。作り方 ../code/step_cm_merge.py\n"
    (TAB / out).write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    S = [dict(kind="入力", name=k, file=f, sha256_16=sha(TAB / f)) for k, f in used.items()]
    S += [dict(kind="コード", name=f, file=f, sha256_16=sha(HERE / "code" / f)) for f in ("step_cd_final.py", "step_cl_build.py", "step_ck_build.py", "step_ct_materials.py", "step_cm_merge.py")]
    for k in ITEMS:
        for lab, n in pd.Series(source[k]).value_counts().items(): S.append(dict(kind="項目の元", name=k, file=lab, sha256_16="", rows=int(n)))
    pd.DataFrame(S).to_csv(TAB / out.replace("trades.csv.gz", "sources.csv"), index=False)
    ch = {k: int((before[k].values != R[k].values).sum()) for k in RECOMPUTED}
    print("時刻", mode, "行", len(R), "列", len(R.columns), "使った表", used)
    print("K47〜K50 作り直しで、作り直す前と違う行", ch)


if __name__ == "__main__":
    a = sys.argv[1:]
    get = lambda k, v: a[a.index(k) + 1] if k in a else v
    if a[:1] == ["facts"]: main("entry", only_facts=True, limit=int(a[1]) if len(a) > 1 else None)
    else: main(get("--time", None), get("--out", "step_cm_trades.csv.gz"))
