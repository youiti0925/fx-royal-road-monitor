"""実験。観測専用 / READY通知不可 / 売買未使用。手順BD の2回目: step_bd_table に型の高さと横ばいの記録の列を足すだけ。答えの○×は変えない。止めない。勝ち負けは数えない。
数字と決め方は全部 AI の仮。使うのはその時刻より前の足だけ。
python -B step_bd_more.py [行数(時間を測る時)]   -> tables/step_bd_table2.csv.gz"""
import gzip
import importlib.util
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BD = _load("v7stepbdm", HERE / "code/step_bd_table.py")
G, S, read, np, pd, I, END, CACHE, TAB = BD.G, BD.S, BD.read, BD.np, BD.pd, BD.I, BD.END, BD.CACHE, BD.TAB
EPS = 1e-9
BANDS = (("A", "A_lo", "A_hi", "A_to_t"), ("A1", "h1_lo", "h1_hi", "h1_to_t"), ("C", "C_lo", "C_hi", "A_to_t"), ("C1", "C_lo", "C_hi", "h1_to_t"))
NECK = ("pat_name pat_neck pat_far pat_start_t pat_end_t pat_height_pips pat_height_atr15 pat_height_atr1h "
        "line_brk_t line_brk_out_pips line_out_max_pips line_a_t pat_state now_beyond_pips").split()


def bar_i(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


def neck_cols(d, T, sg, tf, n, r):
    """首の型の高さ。一番遠い点=型の最初の点の足から最後の点の足までの高値(山の型)/安値(底の型)。"""
    a, b = bar_i(d, tf, n["a_t"]), bar_i(d, tf, n["b_t"])
    far = float(d.arr[tf][1][a:b + 1].max() if sg < 0 else d.arr[tf][2][a:b + 1].min())
    h = 100 * abs(far - n["neck_px"])
    return dict(pat_name=n["name"], pat_neck=f"{n['neck_px']:.3f}", pat_far=f"{far:.3f}", pat_start_t=n["a_t"], pat_end_t=n["b_t"], pat_height_pips=f"{h:.1f}",
                pat_height_atr15=f"{h / float(r.atr15_pips):.2f}", pat_height_atr1h=f"{h / float(r.atr1h_pips):.2f}")


def pattern_line(d, T, sg, tf):
    """型の抜け(M162)の線。read_data の中の同じ所だけを計算する。"""
    R = dict(slant={tf: read.slants(d, T, tf)}, pattern={tf: read.pattern(d, T, tf)})
    read.add_pattern_lines(d, T, tf, R["slant"][tf], R["pattern"][tf])
    e = I._pattern_break(dict(R=R, d=d, tf=tf, sg=sg))[2]
    return e, R["pattern"][tf]["name"]


def line_cols(d, T, sg, tf, e, name):
    n5 = d.n_at("M5", T); c = d.arr["M5"][3]; i = int(np.searchsorted(d.end["M5"][:n5], np.datetime64(e["brk_t"], "ns"), "left"))
    idx = np.arange(i, n5); m = np.array([d.n_at(tf, read.prev5(d, k)) for k in idx]); out = 100 * sg * (c[idx] - read.v6h.at(e["ln"], m))
    return dict(pat_name=name, line_brk_t=e["brk_t"], line_brk_out_pips=f"{out[0]:.1f}", line_out_max_pips=f"{out.max():.1f}", line_a_t=e["a_t"])


def stay(d, T, lo, hi, end_t):
    """波の端の足より後の1時間足(作りかけも1本)で、帯に触れた(安値<=帯の上 かつ 高値>=帯の下)本数。"""
    _o, h, l, c, e = G.bars(d, "H1", T); n = len(c)
    first_bar = int(np.searchsorted(e, np.datetime64(end_t, "ns"), "left")) + 1     # 端がある足の次の足から
    hit = (l <= hi + EPS) & (h >= lo - EPS); hit[:min(first_bar, n)] = False
    k = np.flatnonzero(hit)
    out = dict(in24=int(hit[max(0, n - 24):].sum()), in72=int(hit[max(0, n - 72):].sum()), all=int(len(k)), bars_since="", hours_since="")
    if len(k):
        j = int(k[0]); out.update(bars_since=n - 1 - j, hours_since=f"{(T - d.end['H1'][j - 1]) / np.timedelta64(1, 'h'):.1f}")   # 時計の時間(週末も入る)。初めて触れた足の始まりから
    return out


def row(d, r):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; tf = r.tf
    o = {k: "" for k in NECK}; o["pat_by"] = ""
    if r.B == "○" or r.K33 == "まだ":
        n = read.necks(d, T, tf)["bottoms" if sg > 0 else "tops"]
        if r.K33 == "○":
            assert n["name"] != "なし" and abs(n["neck_px"] - float(r.B_lo)) < 6e-4, (r.id, n, r.B_lo)
            o.update(neck_cols(d, T, sg, tf, n, r), pat_by="首", pat_state=n["state"], now_beyond_pips=f"{100 * sg * (float(r.now) - n['neck_px']):.1f}")
        elif r.B == "○":
            e, name = pattern_line(d, T, sg, tf)
            assert e is not None and abs(e["now_px"] - float(r.B_lo)) < 6e-4, (r.id, e, r.B_lo)
            o.update(line_cols(d, T, sg, tf, e, name), pat_by="型の線", pat_state=e["state"], now_beyond_pips=f"{100 * sg * (float(r.now) - e['now_px']):.1f}")
        elif n["name"] != "なし" and "neck_px" in n:
            o.update(neck_cols(d, T, sg, tf, n, r), pat_by="首の候補(まだ抜けていない)")
    for key, lo, hi, end in BANDS:
        lo, hi, end = getattr(r, lo), getattr(r, hi), getattr(r, end)
        q = None if "" in (lo, hi, end) else stay(d, T, float(lo), float(hi), end)
        for f in ("in24", "in72", "all", "bars_since", "hours_since"): o[f"{key}_{f}"] = "" if q is None else q[f]
    return o


HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BD 2回目: step_bd_table の列は全部そのまま。足した列は記録だけ(AI の仮の決め方)。答えの○×は変えていない。\n"
        "# pat_by=首(K33○)/型の線(B○でK33が○でない)/首の候補(K33まだ)。pat_height_pips=首から型の一番遠い点(最初の点の足〜最後の点の足の高値か安値)まで。atr15・atr1h=その何倍か。\n"
        "# line_brk_out_pips=型の線を抜けた最初の5分足の終値が線から出た pips。line_out_max_pips=その後今までの終値で一番出た pips。\n"
        "# pat_state=首・型の線の今の状態(抜け失敗=抜けた後に内側へ戻った。K33・Bの○はこれを見ていない)。now_beyond_pips=今の値段が首・線より入る向きに何pips先か(負=内側に戻っている)。\n"
        "# <帯>_in24・in72=直近24本・72本の1時間足のうち、帯に触れた本数(波の端の足より後の足だけ。作りかけも1本)。all=端より後の全部。bars_since=初めて触れた足から今まで何本。hours_since=同じ物を時計の時間で(週末も入る)。\n"
        "# 帯: A=4時間足の波の帯(端はその波)、A1=1時間足の波の帯、C=役割が替わった帯を4時間足の波の端より後で、C1=同じ帯を1時間足の波の端より後で。帯の幅は lo〜hi(±3pips は足さない)。\n")


if __name__ == "__main__":
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    X = G.read_tab(TAB / "step_bd_table.csv.gz"); assert X.time_utc.max() < END
    rows = list(X.itertuples()); start = time.time()
    if len(sys.argv) > 1:
        for r in rows[::len(rows) // int(sys.argv[1])]: row(d, r)
        print(time.time() - start, "秒"); sys.exit()
    out = [row(d, r) for r in rows]
    R = pd.concat([X, pd.DataFrame(out)], axis=1); assert R[X.columns].equals(X) and len(R) == 9585 and R.columns.is_unique
    (TAB / "step_bd_table2.csv.gz").write_bytes(gzip.compress((HEAD + R.to_csv(index=False)).encode(), mtime=0))
    pick = list(np.random.default_rng(11).choice(len(rows), 20, replace=False)) + list(np.random.default_rng(12).choice(np.flatnonzero((X.B == "○") & (X.K33 != "○")), 10, replace=False))
    for i in pick:
        T = np.datetime64(rows[i].time_utc, "ns"); assert row(BD.cut(d, T), rows[i]) == out[i], ("先の足を使っている", rows[i].id)
    print("rows", len(R), "cut", len(pick), "一致", round(time.time() - start), "秒")
