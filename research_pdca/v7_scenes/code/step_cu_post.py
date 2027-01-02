"""実験。観測専用 / READY通知不可 / 売買未使用。手順CU2(後半): 王道を 1 回数えた後に、1 回ずつの記録を作る(所有者 M605・M559・M555)。
数える前には動かない(tables/ROYAL1_RESULT.json と ROYAL1_TRADES.csv.gz が無ければ、何も読まずに止まる)。勝ち負けの判定はやり直さない。
列の決め方は step_cr_record(PREREG_clean 付録 B・PREREG_ROYAL1 追記 9)。1 回ごとに record(pre・post・cand)を 1 度だけ呼ぶ。
入る前の列は tables/step_cu_pre2.csv.gz を使い、record が出した入る前の列と 1 つでも違えば止まる。
step_cu_pre2 の 45 項目の ○×・組・入る値段・損切り・利確・向き・入る時刻は、今の step_ck_items3・step_dw7_main と全行照らし、1 つでも違えば止まる。使った pre2 の指紋は記録の 1 行目の次に書く。
4 つ分け(M555)は cand_ の列が手がかり。最後の分けは AI が絵を見て書く。入る時の 1 分足の反応は pre_react_・pre_switch・pre_body_ratio_・pre_speed_・pre_m の列。

本物: python3 -B step_cu_join2.py all                                   (pre2 を今の表で作り直す。「全部済み」まで繰り返す)
      python3 -B step_cu_post.py --照らし                              (pre2 と今の表を照らすだけ。数える前でも動く)
      python3 -B step_cu_post.py --許し 王道を1回数えた後 --分け i n    (i = 0..n-1)
      python3 -B step_cu_post.py --許し 王道を1回数えた後 --まとめ n    → tables/ROYAL1_RECORD.csv.gz
作り物: python3 -B step_cu_post.py --作り物置き場 DIR                   (DIR はリポジトリの外。1 行目が「# にせの結果」の物だけ読む。id は SYN)"""
import gzip
import hashlib
import importlib.util
import json
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np
import pandas as pd
import step_cr_record as R
import step_rh_fake as RH

WORD = "王道を1回数えた後"
NEED = ("ROYAL1_RESULT.json", "ROYAL1_TRADES.csv.gz")
OUT = "ROYAL1_RECORD.csv.gz"
END = pd.Timestamp("2024-02-01")
EPS = 1e-6
HELD = ("向き", "入る時刻", "出た時刻", "理由", "入る値段", "出た値段", "損切り", "利確")


def stop_if(bad, message):
    if bad: raise SystemExit("記録を作らない: " + message)


def check_bars(r, m):
    """結果の表の 1 行が、1 分足と合うか(出た足より前に届いていない・出た足で届く・出た値段)。勝ち負けは文に出さない。"""
    i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; T = pd.Timestamp(r["入る時刻"]); st, tp = float(r["損切り"]), float(r["利確"])
    p = "Bid" if sg > 0 else "Ask"; w = m.iloc[m.t.searchsorted(T):]
    stop_if(not len(w) or w.t.iat[0] != T, f"{i}: 入る時刻の 1 分足が無い")
    entry = w["AskOpen" if sg > 0 else "BidOpen"].iat[0]; stop_if(abs(entry - float(r["入る値段"])) > 5e-4, f"{i}: 入る値段が始値と違う")
    o = w[p + "Open"].values; bad = w[p + ("Low" if sg > 0 else "High")].values; good = w[p + ("High" if sg > 0 else "Low")].values
    s = sg * (bad - st) <= EPS; g = sg * (good - tp) >= -EPS; hit = np.flatnonzero(s | g)
    if r["理由"] == "まだ":
        stop_if(len(hit) or r["出た時刻"] or r["出た値段"], f"{i}: 表は持ったままだが、足と合わない"); return
    stop_if(r["理由"] not in ("損切り", "利確") or not len(hit), f"{i}: 出る理由が足と合わない")
    k = int(hit[0]); why = "損切り" if s[k] else "利確"
    px = (min(st, o[k]) if sg > 0 else max(st, o[k])) if why == "損切り" else tp
    stop_if(why != r["理由"] or w.t.iat[k] != pd.Timestamp(r["出た時刻"]) or abs(px - float(r["出た値段"])) > 6e-4, f"{i}: 出た足・理由・値段が、1 分足と合わない")


def same(a, b):
    """表から読んだ字 a と、作り直した値 b が同じか。"""
    if str(a) == str(b): return True
    try: return abs(float(a) - float(b)) < 1e-9
    except (ValueError, TypeError): return False


def trade_of(r, ctx, cut):
    """結果の表の 1 行 + ctx -> step_cr_record に渡す trade。"""
    i = r["id"]; T = pd.Timestamp(r["入る時刻"]); done = r["理由"] != "まだ"; X = pd.Timestamp(r["出た時刻"]) if done else None
    line = ctx["line"](cut) if callable(ctx["line"]) else ctx["line"]
    trade = dict(id=i, side=r["向き"], entry_t=T, entry_px=float(r["入る値段"]), stop=float(r["損切り"]), target=float(r["利確"]),
                 exit_t=X, exit_px=float(r["出た値段"]) if done else None, exit_reason=r["理由"] if done else None, line=line,
                 brk_t=ctx["brk_t"], items=ctx["items"], looked_skip=ctx["looked"], spread_pips=ctx["spread"])
    if "period_end" in ctx: trade["period_end"] = ctx["period_end"]       # 本物は値段の期間の終わり(作り物は日付が先なので渡さない)
    return trade


def check_pre2(P, C, M):
    """P = step_cu_pre2、C = step_ck_items3、M = step_dw7_main(どれも字のまま読んだ表。勝ち負けは無い)。1 つでも違えば止まる。"""
    for name, t in (("step_cu_pre2", P), ("step_ck_items3", C), ("step_dw7_main", M)): stop_if(t["id"].duplicated().any(), f"{name} に同じ id が 2 行ある")
    P, C, M = (t.set_index("id") for t in (P, C, M))
    live = M.index[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]
    stop_if(set(P.index) != set(live), f"step_cu_pre2 の場面が、今の主と重ねと違う(足りない {len(set(live) - set(P.index))}・余り {len(set(P.index) - set(live))})")
    stop_if(set(P.index) - set(C.index), "step_cu_pre2 の場面が step_ck_items3 に無い")
    K = [c for c in C.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
    stop_if(sorted("pre_" + k for k in K) != sorted(c for c in P.columns if c.startswith("pre_K")), "step_cu_pre2 の 45 項目の列の並びが、step_ck_items3 と違う")
    C, M, bad = C.loc[P.index], M.loc[P.index], {}
    for k in K: bad["pre_" + k] = P["pre_" + k] != C[k]
    for a, b in (("side", "向き"), ("pre_entry_t", "入る時刻_utc"), ("pre_group", "組_合わせ"), ("pre_entry_form", "形")): bad[a] = P[a] != M[b]
    for a, b in (("pre_entry_px", "入る値段"), ("pre_stop_px", "損切り"), ("pre_target_px", "利確")):
        bad[a] = ~((pd.to_numeric(P[a], errors="coerce") - pd.to_numeric(M[b], errors="coerce")).abs() <= EPS)
    wrong = {c: int(v.sum()) for c, v in bad.items() if v.any()}
    stop_if(wrong, f"step_cu_pre2 が今の表と違う {len(wrong)} 列 {dict(list(wrong.items())[:6])}(step_cu_join2.py all で作り直す)")


def pre2_checked(read):
    """-> (pre2, 指紋)。read = 表を字のまま読む物。"""
    p = TAB / "step_cu_pre2.csv.gz"; h = hashlib.sha256(p.read_bytes()).hexdigest()
    P = read(p); check_pre2(P, read(TAB / "step_ck_items3.csv.gz"), read(TAB / "step_dw7_main.csv.gz"))
    return P.set_index("id", drop=False), h


def real_ctx(r, p, q, v, looked):
    """p = step_cu_pre2 の 1 行、q = step_cu_join2.rows の 1 行、v = 線の値(5分足の始まり→値)。"""
    t = pd.Timestamp(r["入る時刻"]).floor("5min")

    def line(cut):
        starts = pd.DatetimeIndex(cut.t.dt.floor("5min").unique()).union([t])
        return dict(values=pd.Series([v(s) for s in starts], index=starts))
    return dict(line=line, brk_t=pd.Timestamp(p["pre_brk_t"]), items={k: x for k, x in q.items() if k[0] == "K" and k[1:].isdigit()},
                looked=looked, spread=float(p["pre_spread_pips"]), period_end=END)


def one(r, ctx, pre_row, m):
    """r = 結果の表の 1 行。ctx = dict(line=線(R の形), brk_t, items, looked, spread)。pre_row = 入る前の表の 1 行。-> 記録 1 行"""
    i = r["id"]; T = pd.Timestamp(r["入る時刻"]); done = r["理由"] != "まだ"; X = pd.Timestamp(r["出た時刻"]) if done else None
    a = int(m.t.searchsorted(T - pd.Timedelta(days=40)))                       # 入る前の列を作った時と同じ 40 日前から
    z = len(m) if not done else int(m.t.searchsorted(X + max(X - T, pd.Timedelta("240min")) + pd.Timedelta(days=5)))
    cut = m.iloc[a:z]; check_bars(r, cut)
    trade = trade_of(r, ctx, cut)
    got = R.record(trade, cut)
    diff = [k for k, v in got.items() if k.startswith("pre_") and not same(pre_row[k], v)]
    stop_if(diff, f"{i}: 入る前の列が step_cu_pre2 と違う {diff[:6]}")
    out = dict(id=i, side=r["向き"], 組=r.get("組", ""), 三角だけの主=r.get("三角だけの主", ""), **{"結果_" + k: r[k] for k in HELD[1:]})
    out.update({k: v for k, v in pre_row.items() if k.startswith("pre_")})
    out.update({k: v for k, v in got.items() if k.startswith(("post_", "cand_"))})
    out["look_enter"] = "" if ctx["looked"] is None else "no" if ctx["looked"] else "yes"
    return out


def text_of(rows, fake, pre_sha=""):
    mark = RH.MARK + "(作り物)。本物の値動きではない。\n" if fake else "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CU2: 王道を 1 回数えた後の、1 回ずつの記録。code/step_cu_post.py\n"
    if pre_sha: mark += f"# step_cu_pre2.csv.gz sha256 {pre_sha}\n"
    return (mark + pd.DataFrame(rows).to_csv(index=False)).encode()


# ---------------- 作り物 ----------------
def run_fake(d):
    for n in NEED: stop_if(not (d / n).exists(), f"{n} が無い(王道をまだ数えていない)")
    stop_if(json.loads((d / "ROYAL1_RESULT.json").read_text(encoding="utf-8")).get("にせの結果") is not True, "ROYAL1_RESULT.json に「にせの結果」の印が無い")
    T = RH.read(d, "ROYAL1_TRADES.csv.gz"); S = RH.read(d, "fake_scenes.csv").set_index("id"); P = RH.read(d, "fake_pre2.csv.gz").set_index("id", drop=False)
    m = RH.read(d, "fake_m1.csv.gz"); m["t"] = pd.to_datetime(m.t)
    for k in m.columns[1:]: m[k] = m[k].astype(float)
    ids = list(T.id); stop_if(not all(i.startswith("SYN") for i in [*ids, *S.index, *P.index]), "作り物の置き場で読めるのは SYN の場面だけ")
    stop_if(T.id.duplicated().any() or set(ids) - set(S.index) or set(ids) - set(P.index), "場面の表に足りない id がある")
    out = []
    for r in T.to_dict("records"):
        s = S.loc[r["id"]]
        ctx = dict(line=dict(px=float(s.line_px)), brk_t=pd.Timestamp(s.brk_t), items={k: R.NG for k in s.items_ng.split()},
                   looked={"yes": False, "no": True}.get(s.looked), spread=float(s.spread))
        out.append(one(r, ctx, P.loc[r["id"]].to_dict(), m))
    RH.out(d, OUT).write_bytes(gzip.compress(text_of(out, True), mtime=0)); print("作り物の記録", len(out), "回")


# ---------------- 本物 ----------------
def gates():
    """順番:数えた後の 2 つがあるか → study_gate → conditions_gate → looked_gate。-> royal_count(数える場面の選び方)"""
    for n in NEED: stop_if(not (TAB / n).exists(), f"tables/{n} が無い(王道をまだ 1 回数えていない)")
    import study_gate
    study_gate.require(HERE.parent / "oudo1")
    import conditions_gate
    import looked_gate
    sp = importlib.util.spec_from_file_location("cu2rc", HERE / "code/royal_count.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
    conditions_gate.require(HERE); M = C.read(C.MAIN)
    looked_gate.require(HERE, C.scenes(M) + list(M.id[(M["形"] == "c") & (M["2倍以上"] == "○")]) + list(C.PLUS_IDS))
    return C


def real_inputs(C):
    want = json.loads((TAB / NEED[0]).read_text(encoding="utf-8"))["指紋"]
    for n in ("ROYAL1_TRADES.csv.gz", "step_dw7_main.csv.gz", "step_ck_items3.csv.gz"):
        stop_if(want.get(n) != hashlib.sha256((TAB / n).read_bytes()).hexdigest(), f"{n} が、数えた時の指紋と違う")
    T = C.read(TAB / NEED[1]); P, h = pre2_checked(C.read)
    stop_if(T.id.duplicated().any() or set(T.id) != set(P.index), f"結果の表と step_cu_pre2 の場面が違う {len(set(T.id) ^ set(P.index))}")
    return T, P, h


def run_part(i, n):
    C = gates(); T, P, h = real_inputs(C); stop_if((TAB / OUT).exists(), "記録はもうある(上書きしない)")
    import step_cu_join2 as J2
    qs = {q["id"]: q for q in J2.rows()}; part = T.iloc[i::n]
    L = J2.Lines([qs[x] for x in qs]); d = L.A.load()[2]; m = J2.J.minutes()
    look = C.read(C.FOLDER / "LOOKED.csv").set_index("name")["enter"].to_dict(); out = []
    for r in part.to_dict("records"):
        q = qs[r["id"]]; p = P.loc[r["id"]].to_dict()
        ctx = real_ctx(r, p, q, L.value_of(d, q), {"yes": False, "no": True}.get(look.get(r["id"])))
        out.append(one(r, ctx, p, m))
    J2.WORK.mkdir(parents=True, exist_ok=True); (J2.WORK / f"post_{i}_{n}.pkl").write_bytes(pickle.dumps((h, out))); print("分け", i, "回", len(out))


def run_merge(n):
    C = gates(); T, _P, h = real_inputs(C); stop_if((TAB / OUT).exists(), "記録はもうある(上書きしない)")
    import step_cu_join2 as J2
    parts = [pickle.loads((J2.WORK / f"post_{k}_{n}.pkl").read_bytes()) for k in range(n)]
    stop_if(any(x[0] != h for x in parts), "分けが、今と違う step_cu_pre2 で作られている"); got = {r["id"]: r for x in parts for r in x[1]}
    stop_if(set(got) != set(T.id), f"足りない場面 {len(set(T.id) - set(got))}")
    # 途中の分けが、今の結果の表で作った物か
    for r in T.to_dict("records"): stop_if(any(got[r["id"]]["結果_" + k] != r[k] for k in HELD[1:]), f"{r['id']}: 分けが古い結果の表で作られている")
    (TAB / OUT).write_bytes(gzip.compress(text_of([got[i] for i in T.id], False, h), mtime=0)); print("記録", len(T), "回 ->", OUT)


def main(argv):
    d, rest = RH.place(argv)
    if d is not None:
        stop_if(rest, f"知らない引数 {rest}"); return run_fake(d)
    if rest == ["--照らし"]:
        P, h = pre2_checked(lambda p: pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")); print("step_cu_pre2", len(P), "行は今の表と合う。指紋", h); return
    if len(rest) >= 2 and rest[:2] == ["--許し", WORD]:
        if len(rest) == 5 and rest[2] == "--分け": return run_part(int(rest[3]), int(rest[4]))
        if len(rest) == 4 and rest[2] == "--まとめ": return run_merge(int(rest[3]))
    sys.exit(f"止まる: 本物は --許し {WORD} と --分け i n か --まとめ n が要る")


if __name__ == "__main__":
    main(sys.argv[1:])
