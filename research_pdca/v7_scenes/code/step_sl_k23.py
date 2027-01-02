"""実験。観測専用 / READY通知不可 / 売買未使用。手順SL(決め 91): 場面の線は 1 つ = 入る根拠になった線。K23 の場面の線だけをその線に替える。
線の値段と足 = step_fr5_brk.line_of と同じ行(items45 の rep_line_id → scene_lines)。抜けの始まり = step_fr5_brk の表(決め 7・77)。
4 条件の数え方・役割の帯・答えの式は step_tr5_k23 の部品のまま(帯は step_tr5_k23 の表の K23_役割の帯_全部 を読む)。c・c_cf の行は今の答えのまま。
K22: 場面の線が水平なのに「三角と同じ組」で距離を見ずに ○ にした e2 の行だけ、距離を見直して列 K22_決め91 に出す。勝ち負けは読まない。入る時刻より後の足は使わない。
帯の幅 Z は決め「線の上下 3 pips」どおり、ちょうど 3.0 pips の終値を帯の中にする(ZW)。
python3 -B step_sl_k23.py part I N 秒 / write"""
import gzip, pickle, sys, time, types
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
W = Path("/tmp/claude-0/s/297670254253/scratchpad/sline/k23z"); W.mkdir(parents=True, exist_ok=True)
OUT = TAB / "step_sl_k23.csv.gz"
OK, NG, NA = "○", "×", "対象外"


def _mod(name, file):
    """部品を読み込む。控えの置き場(scratchpad/tr_k)だけ sline の下に替える。元のファイルは書き換えない。"""
    p = HERE / "code" / file; src = p.read_text(encoding="utf-8").replace("scratchpad/tr_k\"", "scratchpad/sline/k23/trk\"")
    m = types.ModuleType(name); m.__file__ = str(p); sys.modules[name] = m; exec(compile(src, str(p), "exec"), m.__dict__); return m


T5 = _mod("sl_tr5", "step_tr5_k23.py")
T5._load = _mod                  # step_tr5_k23 が読む step_tr_k23k22 の控えも sline の下へ
np, pd, rd = T5.np, T5.pd, T5.rd
M = T5.M


ZW = .03 + 1e-9          # 決めの文「線の上下 3 pips の帯」: ちょうど 3.0 pips は帯の中(小数の誤差で外に数えない)


def set_z():
    """読み込んだ部品の中の帯の幅 Z(.03)を全部 ZW にする。元のファイルは替えない。-> 替えた部品の一覧"""
    import gc
    out = []
    for m in [x for x in gc.get_objects() if isinstance(x, types.ModuleType)]:
        z = m.__dict__.get("Z")
        if type(z) is float and z == .03 and str(m.__dict__.get("__file__", "")).startswith(str(HERE.parent)):
            m.Z = ZW; out.append(f"{m.__name__}:{Path(m.__file__).name}")
    return out


def old():
    return rd("step_tr5_k23.csv.gz").set_index("id", drop=False)


def entry_lines():
    it = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "time_utc", "side", "rep_line_id"]) for p in ("halfyear", "2y_extra")]).set_index("id")
    sl = pd.concat([pd.read_csv(TAB / f"scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False) for p in ("halfyear", "2y_extra")]).drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
    br = rd("step_fr5_brk.csv.gz").set_index("id"); ee = rd("step_ee_line.csv.gz").set_index("id"); out = {}
    for i in M.index:
        if M.at[i, "形"] != "e2": out[i] = dict(kind="三角", tf="", px="", lt=""); continue
        x = it.loc[i]; q = sl.loc[(x.time_utc, x.side, x.rep_line_id)]; typ = str(q["type"])
        kind = {"1": "斜め", "2": "首", "3": "首", "4": "水平"}[typ]
        assert br.at[i, "線の種類"] == kind, ("抜けの表と線の種類が違う", i, kind, br.at[i, "線の種類"])
        if i in ee.index:
            assert ee.at[i, "種類"] == ("斜め" if kind == "斜め" else "水平"), ("線の表と種類が違う", i)
            if kind != "斜め": assert abs(float(ee.at[i, "値段1"]) - float(q.line_px)) < 6e-4, ("線の表と値段が違う", i, ee.at[i, "値段1"], q.line_px)
        lt = br.at[i, "抜けの始まり"][:16]; assert lt <= M.at[i, "入る時刻_utc"][:16], ("抜けが入る時刻より後", i)
        out[i] = dict(kind=kind, tf=q.tf, px=float(q.line_px), lt=lt)
    return out


def bands_of(s):
    out = []
    for z in ([] if not s else s.split(" / ")):
        tf, rng, rest = z.split(" ", 2); lo, hi = rng.split("〜"); out.append((tf, float(lo), float(hi), rest.split(" 条件")[0].removeprefix("抜け")))
    return out


def part(i, n, sec):
    ids = [x for x in M.index if M.at[x, "形"] == "e2"][i::n]; p = W / f"part_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [x for x in ids if x not in done]
    if todo:
        K, E = T5.four_env(); print("Z を替えた部品", sorted(set(set_z()))); d = E.d; assert all(str(d.end[tf].max())[:16] <= "2024-02-01T00:00" for tf in d.end), "2024-02-01 00:00 UTC 以降の足がある"
        L = entry_lines(); O = old(); need22 = k22_need()
        for k, x in enumerate(todo):
            if time.time() - T0 > sec: break
            g = L[x]
            if g["kind"] == "斜め": rec = dict(k23_tf="", k23_px="", k23_line_t="")
            else: rec = dict(k23_tf=g["tf"] if g["tf"] in E.B5.N.read.LEVEL_LOOK else "M15", k23_px=g["px"], k23_line_t=g["lt"])
            E.recs = {x: rec}
            done[x] = dict(four=T5.four_one(E, d, x, bands_of(O.at[x, "K23_役割の帯_全部"])), k22=E.k22(d, M.loc[x].to_dict()) if x in need22 else None)
            if k % 20 == 19: p.write_bytes(pickle.dumps(done))
        p.write_bytes(pickle.dumps(done))
        assert E.B5.read.Z == ZW and E.B5.N.read.Z == ZW and not set_z(), "後から Z=.03 の部品が読み込まれた"
    print("分け", i, "済", sum(x in done for x in ids), "/", len(ids), f"{time.time() - T0:.0f}秒")


def k22_need():
    why = rd("step_ck_reasons.csv.gz"); why = why[why["item"] == "K22"].set_index("id")["numbers"]
    L = entry_lines()
    return {i for i in M.index if M.at[i, "形"] == "e2" and L[i]["kind"] != "斜め" and "三角と同じ組=True" in why.at[i]}


def write():
    done = {}
    for p in sorted(W.glob("part_*.pkl")): done.update(pickle.loads(p.read_bytes()))
    O = old(); L = entry_lines(); C = rd("step_ck_items3.csv.gz").set_index("id"); rows = []; cols = list(O.columns)
    for i in M.index:
        o = O.loc[i].to_dict(); prev = O.loc[i]; o["K23_前"] = prev["K23"]
        if M.at[i, "形"] == "e2":
            g = done[i]["four"]; a, ds = g["a"], g["d"]; flat = ""
            why = T5.reason(i, flat, a, ds)
            if L[i]["kind"] == "斜め": why = why.replace("場面の水平の線は無い", "場面の線は斜めの線なので、場面の水平の線は無い(決め91)")
            o.update(K23=T5.answer("e2", flat, a, ds), K23_理由=why, 場面の線_値段="" if not a else str(a["px"]), 場面の線_足="" if not a else a["tf"])  # K23
            for k in range(4): o[f"場面の線_条件{k + 1}"] = "" if not a else a["bits"][0][k]
            o["場面の線_条件数"] = "" if not a else str(a["bits"][1])
            b = ds[0] if ds else None
            for k in range(4): o[f"役割の帯_条件{k + 1}"] = "" if not b else b["bits"][0][k]
            o.update(役割の帯_条件数="" if not b else str(b["bits"][1]), 役割の帯_距離ATR_端="" if not b else str(b["atr"]), 役割の帯_近い="" if not b else (OK if b["near"] else NG))
            o["K23_役割の帯_全部"] = " / ".join(f"{z['tf']} {z['lo']:.3f}〜{z['hi']:.3f} 抜け{z['brk']} 条件{z['bits'][0]} 近い={OK if z['near'] else NG}" for z in ds)
        o["場面の線の種類"] = L[i]["kind"]
        o["場面の線_前"] = "" if not prev["場面の線_値段"] else f"{prev['場面の線_値段']}({prev['場面の線_足']})"
        k22 = done.get(i, {}).get("k22")
        o["K22_決め91"] = C.at[i, "K22"] if k22 is None else k22["entry_near"]
        o["K22_決め91_理由"] = "" if k22 is None else f"場面の線は{L[i]['kind']}の線(水平)。「三角と同じ組」では ○ にせず、斜めの線まで入る値段から 5分足ATR の {k22['entry_dist']} 本分で決める(2 本以内で○)"
        rows.append(o)
    X = pd.DataFrame(rows)[cols + ["場面の線の種類", "場面の線_前", "K22_決め91", "K22_決め91_理由"]]
    head = "# 実験・観測専用 / 売買未使用。手順SL(決め91: 場面の線 = 入る根拠になった線)。K23_前 = step_tr5_k23 の K23、場面の線_前 = 同じ表の場面の線。c・c_cf は前のまま。勝ち負けは無い。作り方 code/step_sl_k23.py。\n"
    import step_marks as SM
    gb = ["K36_新", "K36_帯の足", "K36_帯の下端", "K36_帯の上端", "K36_○の帯の本数"]
    g4, g5 = (rd(f"{n}.csv.gz").set_index("id")[gb] for n in ("step_gb4_cols", "step_gb5_cols")); assert (g4 == g5.reindex(g4.index)).all().all(), "gb4 と gb5 の K36 の列が違う"
    used = [("step_dw7_main", ["形", "向き", "組_合わせ", "入る時刻_utc", "入る値段"]), ("step_gb4_cols", gb),
            ("step_tr5_k23", ["K23", "K23_理由", "場面の線_値段", "場面の線_足", *(f"場面の線_条件{k}" for k in "1234"), "場面の線_条件数", "K23_役割の帯_全部"]),
            ("step_fr5_brk", ["線の種類", "抜けの始まり"]), ("step_ee_line", ["種類", "値段1"]), ("step_ck_items3", ["K22"]), ("step_ck_reasons", ["item", "numbers"]),
            *((f"items45_{p}", ["time_utc", "side", "rep_line_id"]) for p in ("halfyear", "2y_extra"))]
    OUT.write_bytes(gzip.compress((SM.write_head(TAB, used) + "\n" + head + X.to_csv(index=False)).encode(), mtime=0)); report(X, O, C)


def report(X, O, C):
    X = X.set_index("id", drop=False)
    same = X.index[(X["場面の線_値段"] != "") & (O["場面の線_値段"] != "")]
    same = [i for i in same if abs(float(X.at[i, "場面の線_値段"]) - float(O.at[i, "場面の線_値段"])) < 6e-5]
    none = [i for i in X.index if X.at[i, "場面の線_値段"] == "" and O.at[i, "場面の線_値段"] == ""]
    check = [c for c in O.columns if c.startswith(("場面の線_", "役割の帯_条件")) or c == "K23"]
    for name, ids in (("値段が前と同じ", same), ("前も今も水平の場面の線が無い", none)):
        bad = {c: [i for i in ids if X.at[i, c] != O.at[i, c]] for c in check}
        bad = {c: v for c, v in bad.items() if v}; allb = [i for i in ids if X.at[i, "K23_役割の帯_全部"] != O.at[i, "K23_役割の帯_全部"]]
        print(name, len(ids), "行: 違う列", {c: (len(v), v[:4]) for c, v in bad.items()}, "帯の全部の文が違う", len(allb), allb[:4], "足が違う", sum(X.at[i, "場面の線_足"] != O.at[i, "場面の線_足"] for i in ids))
    assert (X.loc[X.形 != "e2", O.columns.drop("K23_前")] == O.loc[O.形 != "e2", O.columns.drop("K23_前")]).all().all()
    for name, Q in (("全部", X), ("主", X[X.組_合わせ == "主"])):
        ii = Q.index; o = O.loc[ii]
        diffpx = [i for i in ii if (Q.at[i, "場面の線_値段"] or "") != (o.at[i, "場面の線_値段"] or "")]
        ch = Q[Q.K23 != Q.K23_前]
        print(name, len(Q), "線の値段が替わる", len(diffpx), Q.loc[diffpx, "場面の線の種類"].value_counts().to_dict(), "K23", Q.K23_前.value_counts().to_dict(), "→", Q.K23.value_counts().to_dict(), "替わる", len(ch), (ch.K23_前 + "→" + ch.K23).value_counts().to_dict())
        for c in [f"場面の線_条件{k}" for k in "1234"] + ["場面の線_条件数", "役割の帯_条件1", "役割の帯_条件2", "役割の帯_条件3", "役割の帯_条件4", "役割の帯_条件数"]:
            print("   ", c, "替わる", int((Q[c] != o[c]).sum()), end="")
        print()
        print(name, "K23○", sorted(ii[Q.K23 == OK]) if name == "主" else int((Q.K23 == OK).sum()), "前の○", sorted(ii[o.K23 == OK]) if name == "主" else "")
        print(name, "K22 替わる", [(i, C.at[i, "K22"], Q.at[i, "K22_決め91"]) for i in ii if Q.at[i, "K22_決め91"] != C.at[i, "K22"]], "見直した行", [(i, Q.at[i, "K22_決め91"]) for i in ii if Q.at[i, "K22_決め91_理由"]])


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "part": part(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    elif c == "write": write()
