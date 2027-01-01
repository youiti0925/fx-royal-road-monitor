"""実験。観測専用 / READY通知不可 / 売買未使用。手順BT(2): 三角の抜け397回の、勢いの列 j1〜j6(step_bj_table.signs そのまま)と、降りる合図 xB・xC・xD に要る値(SPEC_BJ_D65.md §3)。
名前が after_ で始まる列だけが、入る時刻より後の足を使う。勝ち負けは計算しない(損切り・利確に届いたかは見ない)。
python -B step_bt_tri.py run / cut i n"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7btout", HERE / "code/step_bj_out.py")
O = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(O)
B, A, read, np, pd, MIN = O.B, O.A, O.read, O.np, O.pd, O.MIN
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BT(2)。三角の終値の抜け397回。after_ の列だけが入る時刻より後を使う。"
        "合図は損切り・利確に届いたかを見ずに「最初に成り立った時」。勝ち負けは計算していない。決め方 ../notes/step_bt.md\n")


def read_tab(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def rows():
    E = read_tab("step_bn_events.csv.gz"); E = E[E.src == "三角"]
    T = read_tab("step_bl_tri.csv.gz").set_index("id", drop=False); assert len(E) == 397
    main = set(read_tab("step_bp_main.csv").id)
    return [dict(T.loc[i].to_dict(), main106="○" if i in main else "×") for i in E.id]


def scene(d, y):
    sg = 1 if y["c_side"] == "上" else -1; tf = y["tf"]; end = d.end[tf]; tag = "upper" if sg > 0 else "lower"
    ia, ib = (int(np.searchsorted(end, np.datetime64(y[f"{tag}_{k}_t"], "ns"), "left")) for k in "ab")
    pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib, (pb - pa) / (ib - ia))
    fn = lambda j: float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, j))))
    brk = y["c_break_t"]; jt = int(np.searchsorted(d.end["M5"], np.datetime64(brk, "ns"), "left"))
    return dict(sg=sg, fn=fn, T=np.datetime64(y["c_entry_t"], "ns"), jt=jt), brk


def one(d, m, y):
    s, brk = scene(d, y); sg = s["sg"]; c = O.Ctx(d, m, s); Te = np.datetime64(y["c_entry_t"], "ns")
    ke = int(np.searchsorted(m["t"], Te, "left")); assert m["t"][ke] == Te, y["id"]
    j0 = c.first_bar(ke); n = j0; i = n - 1; E = float(y["c_entry_px"])
    assert abs(float(c.in_o[ke]) - E) < 1.5e-3, (y["id"], c.in_o[ke], E)
    o = dict(id=y["id"], main106=y["main106"], side="買い" if sg > 0 else "売り", line_tf=y["tf"], line_name=y["name"], found_t=y["found_t"], brk_t=brk,
             line_known_then="○" if np.datetime64(y["found_t"], "ns") <= np.datetime64(brk, "ns") else "×", entry_t=y["c_entry_t"], entry_px=E,
             stop_px=y["c_stop_px"], stop_ok=y["c_stop_ok"], t10_px=y["c_t10_px"])
    line = s["fn"](c.end.searchsorted(np.datetime64(brk, "ns"), "left"))
    assert abs(line - float(y["c_line_px"])) < .002, (y["id"], line, y["c_line_px"])
    o.update(line_at_break_px=round(line, 3), entry_from_line_pips=round(100 * sg * (E - line), 1))
    o.update(B.signs(d, m, s, ke, brk))
    sw = c.swing(n); atr = float(c.atr[i])
    o.update(pre_xB_swing_px="" if sw is None else round(sw, 3), pre_new_ext_px=round(float(sg * max(c.hi[min(s["jt"], j0 - 1):j0])), 3),
             pre_sma20_px=round(float(c.sma[i]), 3), pre_xC_armed="○" if c.state(ke)["armed"] else "×", pre_xD_band_pips=round(25 * atr, 2),
             pre_line_px=round(s["fn"](n), 3))
    N = len(c.end); prior = max(c.hi[min(s["jt"], j0 - 1):j0])
    j = next((j for j in range(j0, N) if c.hi[j] > prior + 1e-9), None); o["after_new_ext_t"] = "" if j is None else str(c.end[j])[:16]
    for style in ("xB", "xC", "xD"):
        st = c.state(ke); j = next((j for j in range(j0, N) if c.cond(style, j, st)), None)
        k = None if j is None else int(np.searchsorted(m["t"], c.end[j], "left"))
        ok = k is not None and k < len(m["t"])
        o[f"after_{style}_cond_t"] = "" if j is None else str(c.end[j])[:16]
        o[f"after_{style}_exit_t"] = str(m["t"][k])[:16] if ok else ""
        o[f"after_{style}_exit_px"] = round(float(c.out_o[k]), 3) if ok else ""
    return o


def run():
    m1, _c, d = A.load(); m = B.arrays(m1)
    R = pd.DataFrame([one(d, m, y) for y in rows()])
    for col in ("j1_bars", "j2_min_ago"): R[col] = R[col].astype(str)
    (TAB / "step_bt_tri.csv.gz").write_bytes(gzip.compress((HEAD + R.to_csv(index=False)).encode(), mtime=0))
    out = []
    for col in ["main106", "line_known_then", "stop_ok", "j1", "j2", "j3", "j4", "j4r", "j5", "j5b", "j6", "pre_xC_armed"]:
        for grp, g in (("397", R), ("主106", R[R.main106 == "○"])):
            for v, k in g[col].value_counts().items(): out.append(dict(group=grp, column=col, value=v, rows=int(k)))
    for col in ["after_xB_cond_t", "after_xC_cond_t", "after_xD_cond_t", "after_new_ext_t"]:
        for grp, g in (("397", R), ("主106", R[R.main106 == "○"])):
            out += [dict(group=grp, column=col, value="有り", rows=int((g[col] != "").sum())), dict(group=grp, column=col, value="無し", rows=int((g[col] == "").sum()))]
    pd.DataFrame(out).to_csv(TAB / "step_bt_tri_counts.csv", index=False); print(pd.DataFrame(out).to_string(index=False))


def cut(i, n):
    m1, _c, d = A.load(); m = B.arrays(m1); Y = rows()
    pick = [Y[j] for j in np.sort(np.random.RandomState(20270114).choice(len(Y), 30, replace=False))][i::n]; bad = []

    def at(last, y, open_only):
        m2 = m1[m1.t <= last].reset_index(drop=True).copy()
        if open_only and m2.t.iat[-1] == last:
            for side in ("Bid", "Ask"):
                for k in ("High", "Low", "Close"): m2.loc[m2.index[-1], side + k] = m2[side + "Open"].iat[-1]
        return one(read.prep(read.v5.C(m2, last)), B.arrays(m2), y)
    for y in pick:
        full = one(d, m, y)
        got = at(pd.Timestamp(y["c_entry_t"]), y, True)                       # 入る足は始値だけ
        diff = [k for k in full if not k.startswith("after_") and str(full[k]) != str(got[k])]
        for style in ("xB", "xC", "xD"):                                      # 合図は、降りる足の始値までで同じになる
            t = full[f"after_{style}_exit_t"]
            if not t: continue
            g = at(pd.Timestamp(t), y, True)
            diff += [k for k in (f"after_{style}_cond_t", f"after_{style}_exit_t", f"after_{style}_exit_px") if str(full[k]) != str(g[k])]
        if diff: bad.append((y["id"], diff))
    print("分け", i, "確かめた", len(pick), "違う行", len(bad), bad[:3])


if __name__ == "__main__":
    run() if sys.argv[1] == "run" else cut(int(sys.argv[2]), int(sys.argv[3]))
