"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW5: 新しい利確(1円の節目は24時間に5分足の終値で3回以上越えた時だけ外す)で
1つにまとめた表と、利確を読む列の作り直し。勝ち負けは読まない。
python -B step_dw5.py main | dc [秒] [土台の表] | cols [土台の表 出す道]
土台の表(step_dw6_main など)を渡すと: 損切りが dw5 と違う行は K53・K54・K47 の位置・K56・K52_fix を作り直し、K10 は step_dw6_k10 の値にする。元の表は書き換えない。"""
import importlib.util, io, gzip, pickle, re, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from picture_gate import check
OK, NG, UNK = "○", "×", "分からない"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dw5")
DROP, CMP = "落ちた(数えない)", "比べる"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def put(X, name, head):
    (TAB / name).write_bytes(gzip.compress(("# 実験。観測専用。" + head + " 作り方 code/step_dw5.py。勝ち負けは読まない。\n" + X.to_csv(index=False)).encode(), mtime=0))


def main_table():
    A = rd("step_dw4_target3.csv.gz")
    X = A[["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り"]].copy()
    for new, old in (("利確", "利確_3回"), ("利確の種類", "種類_3回"), ("倍率", "倍率_3回"), ("2倍以上", "2倍以上_3回"), ("組_合わせ", "組_合わせ_3回"), ("組_三角だけ", "組_三角だけ_3回"),
                     ("利確_K23数え", "利確_K23数え"), ("倍率_K23数え", "倍率_K23数え"), ("組_合わせ_K23数え", "組_合わせ_K23数え"), ("組_三角だけ_K23数え", "組_三角だけ_K23数え")): X[new] = A[old]
    gone = (A["組_合わせ_今"] == DROP)                # DW4 の表は、前から落ちた線の行(139)と比べる三角が空欄
    for c in ("組_合わせ", "組_三角だけ", "組_合わせ_K23数え", "組_三角だけ_K23数え"):
        X.loc[(X[c] == "") & gone, c] = DROP; X[c] = X[c].replace("", CMP)
    assert X.id.is_unique and len(X) == 2888 and not (X == "").any().any(), (X == "").sum()
    put(X, "step_dw5_main.csv.gz", "手順DW5: 場面・利確・組の表(これ1つで読む)。")
    for c in ("組_合わせ", "組_三角だけ", "組_合わせ_K23数え", "組_三角だけ_K23数え"): print(c, X[c].value_counts().to_dict())


BASE = "step_dw5_main.csv.gz"


def dc_path(base):
    return WORK / ("dc.pkl" if base == BASE else f"dc_{Path(base).name.split('.')[0]}.pkl")


def changed(base):
    """dw5 と損切り・利確・利確の種類が違う id。"""
    A, B = rd(BASE).set_index("id"), rd(base).set_index("id")
    assert set(A.index) <= set(B.index), "前の表の行が消えた"          # 増えた行は cols の add_new
    B = B.loc[A.index]
    return {i for i in A.index if any(A.at[i, c] != B.at[i, c] for c in ("利確の種類",)) or any(abs(float(A.at[i, c]) - float(B.at[i, c])) > 1e-6 for c in ("損切り", "利確"))}


def mark_time(m1t, px, T, sg, stop):
    """移した損切りの目印(値段 = 損切りの 1 pip 内側)を付けた、入る時刻までに閉じた一番新しい 1 分足(Bid)の終わり。無ければ None。追記 17 の D69。"""
    n = int(np.searchsorted(m1t, T - np.timedelta64(1, "m"), "right"))
    k = np.flatnonzero(np.abs(px[sg][:n] - (stop + sg * .01)) < 5e-4)
    return None if not len(k) else str(m1t[k[-1]] + np.timedelta64(1, "m"))[:16]


def dc(sec, base=BASE):
    sp = importlib.util.spec_from_file_location("dw5dc", HERE / "code/step_dc_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
    M = rd(base).set_index("id"); p = dc_path(base); done = pickle.loads(p.read_bytes()) if p.exists() else {}
    R = C.rows(); m1, _c, d = C.A.load(); t0 = time.time(); redo = set()
    if base != BASE:                                   # 違う行だけ作り直す。ほかは dw5 の控えをそのまま
        redo = changed(base); m1t = m1.t.values.astype("datetime64[ns]"); px = {1: m1.BidLow.values, -1: m1.BidHigh.values}
        if not done: done = {i: v for i, v in pickle.loads(dc_path(BASE).read_bytes()).items() if i not in redo}
    for q in R:
        if q["id"] in done: continue
        if time.time() - t0 > sec: break
        q.update(tp=float(M.at[q["id"], "利確"]), kind=M.at[q["id"], "利確の種類"])
        o = C.one(d, q)
        if q["id"] in redo and abs(float(M.at[q["id"], "損切り"]) - q["stop"]) > 1e-6:      # K52: 目印は閉じた 1 分足の端なので、その足が閉じた時に決まる
            T = np.datetime64(q["T"], "ns"); t = mark_time(m1t, px, T, q["sg"], float(M.at[q["id"], "損切り"])); assert t, (q["id"], "損切りの目印の足が無い")
            tp_t = o["利確の壁が確定した時刻"]; ok = tp_t != "" and np.datetime64(tp_t, "ns") <= T
            o.update(損切りの山谷が確定した時刻=t, K52_fix=OK if ok else NG, K52_理由="目印は入る時刻までに閉じた 1 分足の端。利確の壁の時刻は" + ("入る時刻まで" if ok else "後か、出ない"))
        done[q["id"]] = o
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(R))


def two(M, i, stop, tp):
    sg = 1 if M.at[i, "向き"] == "買い" else -1
    return check(sg, float(M.at[i, "入る値段"]), float(stop), float(tp))[0]


def k53_new(text, rtype, right_px, sg, stop):
    """損切りが変わった行の K53。線の値段・ATR は入る時の値(理由の文)をそのまま使う。作り方は step_bn_items2.money / step_ck_build と同じ式。"""
    m = re.search(r"直近の5分足の山谷 ([\d.]+) の外に", text)
    if m: return OK if sg * (float(m[1]) - stop) > 1e-9 else NG
    m = re.search(r"今の線 ([\d.]+) .*ATR×0\.5=([\d.]+)pips", text)
    if not m: return None
    line, a5 = float(m[1]), float(m[2]) / 50; o = sg * (line - stop)
    k = o >= .5 * a5 - 6e-4 if rtype == "1" else (o > 1e-6 if rtype == "4" else sg * (float(right_px) - stop) > 1e-6)
    return OK if k else NG


def entry_data():
    sp = importlib.util.spec_from_file_location("dw5db", HERE / "code/step_db_tri.py"); D = importlib.util.module_from_spec(sp); sp.loader.exec_module(D)
    return D, D.A.load()[2]


def atr5(d, t):
    return float(d.X["atr"]["M5"][d.n_at("M5", np.datetime64(t, "ns")) - 1])


def cf_k53(D, d, M, i, stop):
    """確かめ後の三角の K53。step_db_tri の抜け(step_bl_table.trade)と同じ式: 抜けを確かめた線の値段が損切りより 5分ATR×0.5 以上内側。"""
    b = rd("step_cx2_trirows.csv.gz").set_index("id").at[i, "元のid"]; y = rd("step_bl_tri.csv.gz").set_index("id", drop=False).loc[b]
    sg = 1 if M.at[i, "向き"] == "買い" else -1; ln = D.line(d, y, "upper" if sg > 0 else "lower")
    j = d.n_at("M5", D.NS(rd("step_cx2_tri_confirmed.csv.gz").set_index("id").at[b, "次の足_終わり"])) - 1
    lp = float(D.at(ln, d.n_at(y["tf"], D.CY.read.prev5(d, j))))
    return OK if sg * (lp - stop) >= .5 * atr5(d, M.at[i, "入る時刻_utc"]) - 5e-4 else NG


def add_new(ids, M, ck, W, S0, ba, d):
    """dw5 に無かった行(前は損切りが置けなかった)。ck に行が無いので、損切りを読む項目と K52・K57 をここで付ける。"""
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); bb = rd("step_bb_royal_rows.csv.gz").set_index("id")
    for i in ids:
        sg = 1 if M.at[i, "向き"] == "買い" else -1; stop = float(M.at[i, "損切り"])
        assert M.at[i, "形"] == "e2" and ba.at[i, "rep_type"] == "1", i
        o = sg * (float(e2.at[i, "e2_line_px"]) - stop); a5 = atr5(d, M.at[i, "入る時刻_utc"])
        row = {c: "" for c in ck.columns}
        row.update(K28=bb.at[i, "K28"], K52=OK, K53=OK if o >= .5 * a5 - 6e-4 else NG, K54=OK, K56=OK if two(M, i, stop, M.at[i, "利確"]) else NG,
                   K57=OK if any(k != "1時間足の小さい山谷" for k in M.at[i, "利確の種類"].split("・")) else NG)
        ck.loc[i] = pd.Series(row); W.loc[i, "利確_今"] = M.at[i, "利確"]; S0[i] = M.at[i, "損切り"]
        print("増えた行", i, "線", e2.at[i, "e2_line_px"], "損切り", stop, "内側", round(100 * o, 2), "要る", round(50 * a5, 2))


def cols(base=BASE, out="step_dw5_cols.csv.gz"):
    M = rd(base).set_index("id"); S0 = rd(BASE).set_index("id").損切り; W = rd("step_dw4_target3.csv.gz").set_index("id")
    if base != BASE:
        assert out != "step_dw5_cols.csv.gz"
        why53 = rd("step_ck_reasons.csv.gz"); why53 = why53[why53["item"] == "K53"].set_index("id").numbers
        ba = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
        k10 = rd("step_dw6_k10.csv.gz").set_index("id").K10; W = rd("step_dw4_target3.csv.gz").set_index("id")
    ck = rd("step_ck_items.csv.gz").set_index("id"); cf = rd("step_cx2_trirows.csv.gz").set_index("id")
    d3 = rd("step_dc3_cols.csv.gz").set_index("id"); DC = rd("step_dc_cols.csv.gz").set_index("id")
    new = pickle.loads(dc_path(base).read_bytes()); assert set(new) == set(DC.index), (len(new), len(DC))
    eight = [c for c in d3.columns if c.startswith("K47_")]; other = [c for c in eight if c != "K47_損切りの位置"]; assert len(eight) == 8
    verdict = lambda v: NG if NG in v else UNK if UNK in v else OK
    assert all(verdict([d3.at[i, c] for c in eight]) == d3.at[i, "K48_fix"] for i in d3.index)
    rows = []; note = dict(K56式と前が違う=0, K48式と前が違う=0)
    added = [i for i in M.index if i not in S0.index]; D = d = None
    if base != BASE:
        tri = rd("step_bl_tri.csv.gz").set_index("id")
        D, d = entry_data(); S0 = S0.copy(); add_new(added, M, ck, W, S0, ba, d)
    for i in M.index:
        iscf = i in cf.index; src = cf if iscf else ck; stop, tp0, tp1 = M.at[i, "損切り"], W.at[i, "利確_今"], M.at[i, "利確"]
        g = lambda k: src.at[i, k]
        moved = abs(float(stop) - float(S0[i])) > 1e-6; st0 = S0[i]
        k53_0 = g("K53"); k53 = k53_0
        if moved:
            if iscf:
                assert cf_k53(D, d, M, i, float(st0)) == k53_0, (i, "前の K53 が式と違う")
                k53 = cf_k53(D, d, M, i, float(stop))
            elif M.at[i, "形"] == "c":                                      # 三角の抜け: 抜けの線(c_line_px)が損切りより 5分ATR×0.5 以上内側
                f = lambda st: OK if (1 if M.at[i, "向き"] == "買い" else -1) * (float(tri.at[i, "c_line_px"]) - float(st)) >= .5 * atr5(d, M.at[i, "入る時刻_utc"]) - 5e-4 else NG
                assert f(st0) == k53_0, (i, "前の K53 が式と違う"); k53 = f(stop)
            else: k53 = k53_new(why53[i], ba.at[i, "rep_type"], ba.at[i, "k53_right_px"], 1 if M.at[i, "向き"] == "買い" else -1, float(stop))
            assert k53, (i, "K53 を作り直せない")
        o = dict(id=i, 形=M.at[i, "形"], 組_合わせ=M.at[i, "組_合わせ"], 利確_前=tp0, 利確=tp1, 利確が変わった=OK if abs(float(tp0) - float(tp1)) > 1e-6 else NG)
        t0, t1 = two(M, i, st0, tp0), two(M, i, stop, tp1)
        o.update(K56_前=g("K56"), K56=OK if t1 else NG); note["K56式と前が違う"] += g("K56") != (OK if t0 else NG)
        pos_ = lambda k, t: UNK if k not in (OK, NG) else OK if k == OK and t else NG
        def why(t, tp, k53=k53, stop=stop):                                   # step_bm2_build.risk と同じ文の形(前の文は付け直し)
            rk, gn, rr = check(1 if M.at[i, "向き"] == "買い" else -1, float(M.at[i, "入る値段"]), float(stop), float(tp))[1:]
            text = f"入る {M.at[i, '入る値段']} 損切り {stop} 利確 {tp} = {round(float(rr), 2)}倍"
            return f"損切りが置けない: {text}" if k53 not in (OK, NG) else f"損切りの置き方={k53}、2倍以上={OK if t else NG}({text})"
        o.update({"K47_損切りの位置_前": pos_(k53_0, t0), "K47_損切りの位置": pos_(k53, t1), "K47_損切りの位置_理由_前": why(t0, tp0, k53_0, st0), "K47_損切りの位置_理由": why(t1, tp1)})
        o.update(K10_前=g("K10"), K10=g("K10") if base == BASE else k10[i], K53_前=k53_0, K53=k53, K54_前=g("K54"), K54=g("K54") if not moved else OK)     # K10・K53・K54 は利確を読まない
        o.update(参考_K47_前=g("K47"), 参考_K47=g("K47"))
        old48 = g("K48") if iscf else ck.at[i, "K48"]
        if old48 not in (OK, NG, UNK): v48 = old48          # まだ作っていない(落ちた行)
        elif pos_(k53, t1) == NG: v48 = NG
        elif iscf: v48 = old48 if pos_(k53_0, t0) == pos_(k53, t1) else pos_(k53, t1)
        else:
            v = verdict([d3.at[i, c] for c in other] + [pos_(k53, t1)])
            if pos_(k53_0, t0) == pos_(k53, t1): note["K48式と前が違う"] += v != old48; v48 = old48      # 損切りの位置が同じ行は今の答えのまま
            else: v48 = v
        o.update(参考_K48_前=old48, 参考_K48=v48)
        kind1 = M.at[i, "利確の種類"]; by_line = OK if any(k != "1時間足の小さい山谷" for k in kind1.split("・")) else NG
        o.update(K52_前=g("K52"), K52=g("K52"), K57_前=g("K57"), K57=g("K57") if iscf else by_line, K57_線の行の式=by_line)   # 三角(cf)の K52・K57 は決め打ちの ○
        n = new.get(i)
        for c in ("利確の壁の種類", "K23_上で引ける", "K23_止め3回以上", "K23_キリ番", "K23_抜け3回未満", "K23_何個", "止めの回数", "利確と値幅測定", "K52_fix", "利確の壁が確定した時刻", "壁の時刻が出ない種類"):
            o["DC_" + c + "_前"] = DC.at[i, c] if i in DC.index else "無し"; o["DC_" + c] = str(n[c]) if n else "無し"
        if i in added:
            for c in o:
                if c.endswith("_前") or c.endswith("_前") or c == "K47_損切りの位置_理由_前": o[c] = "無し"
        rows.append(o)
    X = pd.DataFrame(rows)
    put(X, out, "手順DW5: 利確を読む列を新しい利確で全行付け直し(前の答えは _前)。K47・K48 は参考(主は BQ で作り直す)。K10・K53・K54 は利確を読まないので同じ値。")
    print(note)
    ch = X["利確が変わった"] == OK; print("行", len(X), "利確が変わった", int(ch.sum()))
    for c in [c[:-2] for c in X.columns if c.endswith("_前") and c != "利確_前" and "理由" not in c]:
        d = X[c + "_前"] != X[c]
        print(c, "違う", int(d.sum()), "うち利確が同じ行", int((d & ~ch).sum()), (X[c + "_前"][d] + "→" + X[c][d]).value_counts().head(5).to_dict())
    print("K57 落ちた以外", int(((X.K57_前 != X.K57) & (X.K57_前 != "まだ作っていない")).sum()))
    print("cf の K57 を線の行の式にすると×", int(((X.id.isin(cf.index)) & (X["K57_線の行の式"] == NG)).sum()))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    a = sys.argv[2:]
    {"main": main_table, "cols": lambda: cols(*a), "dc": lambda: dc(float(a[0]) if a else 45, *a[1:2])}[sys.argv[1]]()
