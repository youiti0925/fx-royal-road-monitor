"""実験。観測専用 / READY通知不可 / 売買未使用。手順BX: K09・K13・K47〜K50 を別に作り直す(決まりは notes/step_bx.md 0節)。
K09・K13 は1分足から(足と山谷は step_br_check の自分の作り)。K47〜K50 は今の表の項目の答えを部品にして組み立てる。勝ち負けは計算しない。
python -B step_bx_check.py build / compare"""
import gzip
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7br_bx", HERE / "code/step_br_check.py")
R = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(R)
np, pd, read_csv = R.np, R.pd, R.read_csv
OK, NG, UNK = "○", "×", "分からない"
AG, DIS = "合う", "合わない"
WING = dict(D=5, H4=5, H1=5, M15=2)
TOL, LEG, SPAN = .25, (.382, .618), 24
EIGHT = ["上位足", "ダウ", "サポレジ", "型", "ローソク足", "指標", "ファンダ", "リスク位置"]
UP = {"二つの底", "逆三尊", "上昇三角", "下降ウェッジ", "上昇フラッグ"}; DOWN = {"二つの山", "三尊", "下降三角", "上昇ウェッジ", "下降フラッグ"}


def pivots(b, k):
    """確定した山・谷の番号(左右 k 本)。"""
    out = []
    for x in (b["h"], -b["l"]):
        s = pd.Series(x); left = s.rolling(k).max().shift(1).values; right = s[::-1].rolling(k).max().shift(1).values[::-1]
        out.append(np.flatnonzero((x > left) & (x >= right)))
    return out


def dow_series(b, k):
    """各足が閉じた時点の (向き 1/-1/0, 山2つ, 谷2つ)。上げは押し安値を終値で割るまで続く。"""
    H, L = pivots(b, k); h, l, c = b["h"], b["l"], b["c"]; n = len(c)
    new = {}
    for i in H: new.setdefault(int(i) + k, []).append((1, int(i)))
    for i in L: new.setdefault(int(i) + k, []).append((-1, int(i)))
    hs, ls, state, hold, out = [], [], 0, None, []
    for j in range(n):
        if j in new:
            for kind, i in new[j]: (hs if kind > 0 else ls).append(float(h[i] if kind > 0 else l[i]))
            if len(hs) > 1 and len(ls) > 1:
                if hs[-1] > hs[-2] and ls[-1] > ls[-2]: state, hold = 1, ls[-1]
                elif hs[-1] < hs[-2] and ls[-1] < ls[-2]: state, hold = -1, hs[-1]
        if state and state * (c[j] - hold) < 0: state = 0
        out.append((state, tuple(hs[-2:]), tuple(ls[-2:])))
    return out


def k09(B, P, T, sg, tf_atr="H1"):
    """-> (届いた物の名前の並び)。"""
    m5, m15, a = B["M5"], B["M15"], B[tf_atr]
    close = m5["c"][R.n_at(m5, T) - 1]; n15 = R.n_at(m15, T)
    ext = m15["l"][n15 - SPAN:n15].min() if sg > 0 else m15["h"][n15 - SPAN:n15].max()
    tol = TOL * a["atr"][R.n_at(a, T) - 1]; got = []
    for tf, name, look in (("H4", "4時間足の線", 200), ("D", "日足の線", 250)):
        b = B[tf]; n = R.n_at(b, T); H, L = P[tf]
        lv = np.concatenate([b["h"][H[(H >= n - look) & (H + WING[tf] <= n - 1)]], b["l"][L[(L >= n - look) & (L + WING[tf] <= n - 1)]]])
        hit = lv[(np.abs(ext - lv) <= tol) & (sg * (close - lv) >= 0)]
        if len(hit): got.append(f"{name}{hit[np.argmin(np.abs(hit - ext))]:.3f}")
    b = B["H4"]; n = R.n_at(b, T); H, L = P["H4"]
    end, start = (H, L) if sg > 0 else (L, H)
    end = end[end + WING["H4"] <= n - 1]
    if len(end):
        e = int(end[-1]); s = start[start < e]
        if len(s):
            pe = b["h"][e] if sg > 0 else b["l"][e]; ps = b["l"][s[-1]] if sg > 0 else b["h"][s[-1]]
            z = sorted(pe - (pe - ps) * f for f in LEG); far = z[0] if sg > 0 else z[1]
            if z[0] - tol <= ext <= z[1] + tol and sg * (close - far) >= 0: got.append(f"戻りの帯{z[0]:.3f}〜{z[1]:.3f}")
    return got


def other_line(B, P, T, px):
    """場面の線の値段の帯(±0.25×1時間足ATR)に、1時間足以上の別の山谷があるか。"""
    tol = TOL * B["H1"]["atr"][R.n_at(B["H1"], T) - 1]
    for tf, look in (("H1", 200), ("H4", 200), ("D", 250)):
        b = B[tf]; n = R.n_at(b, T); H, L = P[tf]
        lv = np.concatenate([b["h"][H[(H >= n - look) & (H + WING[tf] <= n - 1)]], b["l"][L[(L >= n - look) & (L + WING[tf] <= n - 1)]]])
        if (np.abs(lv - px) <= tol).any(): return True
    return False


def two(sg, a, b):
    if -sg in (a, b): return DIS
    return AG if sg in (a, b) else UNK


def build():
    m = R.minutes(); B = {tf: R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
    P = {tf: pivots(B[tf], WING[tf]) for tf in WING}; S = {tf: dow_series(B[tf], WING[tf]) for tf in WING}
    X = read_csv(TAB / "step_bm_items.csv.gz")
    bh = read_csv(TAB / "step_bh_table.csv.gz")[["id", "k01_agree_n", "k01_against_n"]]
    dv = read_csv(TAB / "step_bm_derived.csv.gz")[["id", "s6_px", "t10_px"]]
    ba = pd.concat([read_csv(TAB / f"step_ba_{p}.csv.gz")[["id", "entry", "line_now"]] for p in ("halfyear", "2y_extra")])
    sma = {}
    for tf in ("M5", "M15"):
        s = pd.Series(B[tf]["c"]).rolling(20).mean().values; sma[tf] = s
    Y = X.merge(bh, on="id", validate="one_to_one").merge(dv, on="id", validate="one_to_one").merge(ba, on="id", validate="one_to_one")
    assert len(Y) == 9585 and Y.time_utc.max() < "2024-02-01"
    word = {1: "上げ", -1: "下げ", 0: "レンジ"}; rows = []
    for r in Y.to_dict("records"):
        T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
        st = {tf: S[tf][R.n_at(B[tf], T) - 1] for tf in WING}
        o = dict(id=r["id"], time_utc=r["time_utc"], side=r["side"], tf=r["tf"])
        for tf in WING:
            v, hs, ls = st[tf]
            o[f"bx_dow_{tf}"] = word[v] if len(hs) == 2 and len(ls) == 2 else UNK
            o[f"bx_dow_{tf}_swings"] = "山" + ">".join(f"{x:.3f}" for x in hs) + " 谷" + ">".join(f"{x:.3f}" for x in ls)
        o["bx_K13"] = OK if all(o[f"bx_dow_{tf}"] != UNK for tf in WING) else UNK
        got = k09(B, P, T, sg); o["bx_K09"] = OK if got else NG; o["bx_K09_reached"] = " / ".join(got)
        o["bx_K09_tolH4"] = OK if k09(B, P, T, sg, "H4") else NG
        # 8項目
        e = {}
        e["上位足"] = two(sg, st["D"][0], st["H4"][0]); e["ダウ"] = two(sg, st["H4"][0], st["H1"][0])
        e["サポレジ"] = AG if got or r["K36"] == OK else UNK
        nm = r["K38"] and r["K38_raw"]; base = nm.split("(")[0]; d = 1 if base in UP else -1 if base in DOWN else 0
        if "(" in nm and ("割った" in nm or "超えた" in nm): e["型"] = DIS if d == sg else UNK          # 入る向きの型の抜け失敗
        else: e["型"] = AG if d == sg else DIS if d == -sg else UNK
        e["ローソク足"] = AG if OK in (r["K40"], r["K42"]) else UNK
        e["指標"] = {OK: AG, NG: DIS}.get(r["K45"], UNK)
        ag, ng = int(r["k01_agree_n"]), int(r["k01_against_n"]); e["ファンダ"] = AG if ag > ng else DIS if ng > ag else UNK
        rr = None
        if r["s6_px"] and r["t10_px"]:
            E, s6, t = float(r["entry"]), float(r["s6_px"]), float(r["t10_px"])
            if sg * (E - s6) > 1e-6: rr = sg * (t - E) / (sg * (E - s6))
        e["リスク位置"] = AG if r["K53"] == OK and rr is not None and rr >= 2 - 1e-9 else DIS
        o.update({f"bx_8_{k}": v for k, v in e.items()}); o["bx_rr"] = "" if rr is None else round(rr, 2)
        o["bx_K47"] = OK if all(e.values()) else NG
        dis = [k for k in EIGHT if e[k] == DIS]; o["bx_K48"] = NG if dis else OK; o["bx_K48_against"] = len(dis)
        # 5軸
        n = R.n_at(B[r["tf"]], T) - 1; s = sma[r["tf"]]; c = B[r["tf"]]["c"]
        ma = sg * (c[n] - s[n]) > 0 and sg * (s[n] - s[n - 1]) > 0
        four = (e["ダウ"] == AG) + bool(ma) + (r["K45"] == OK) + (e["ローソク足"] == AG)
        l2 = bool(r["line_now"]) and other_line(B, P, T, float(r["line_now"]))
        o.update(bx_axis_dow=int(e["ダウ"] == AG), bx_axis_ma=int(ma), bx_axis_osc=int(r["K45"] == OK), bx_axis_candle=int(e["ローソク足"] == AG), bx_axis_line2=int(l2))
        for name, line in (("L1", 1), ("L2", int(l2)), ("L3", 0)):
            o[f"bx_K49_{name}_n"] = int(four) + line; o[f"bx_K49_{name}"] = OK if four + line >= 3 else NG
        # 6問
        q = {1: st["H4"][0] != 0, 2: r["K43"] == OK, 3: st["H4"][0] == st["M15"][0] == sg, 5: e["ローソク足"] == AG or r["K36"] == OK, 6: r["K53"] == OK}
        o.update({f"bx_q{k}": OK if v else NG for k, v in q.items()}); o["bx_K50"] = OK if all(q.values()) else NG
        rows.append(o)
    Z = pd.DataFrame(rows)
    (TAB / "step_bx_check.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BX の作り直し。決まりは ../notes/step_bx.md。\n" + Z.to_csv(index=False)).encode(), mtime=0))
    print("行", len(Z))


def compare():
    Z = read_csv(TAB / "step_bx_check.csv.gz"); X = read_csv(TAB / "step_bm_items.csv.gz"); M = Z.merge(X.drop(columns=["time_utc", "side", "tf"]), on="id", validate="one_to_one")
    for k in ("K09", "K13", "K47", "K48", "K49", "K50"):
        mine = M["bx_K49_L1" if k == "K49" else f"bx_{k}"]
        print(k, "今", X[k].value_counts().to_dict(), "| 作り直し", mine.value_counts().to_dict(), "| 違う", int((mine != M[k]).sum()), pd.crosstab(M[k], mine).to_dict("index"))
    print("K09 幅を4時間足ATRにした作り直し", M.bx_K09_tolH4.value_counts().to_dict(), "違う", int((M.bx_K09_tolH4 != M.K09).sum()))
    raw = M.K13_raw.str.split("|", expand=True); names = ["W", "D", "H4", "H1", "M15", "M5"]
    for tf in WING:
        cur = raw[names.index(tf)]; print("K13", tf, "同じ", int((cur == M[f"bx_dow_{tf}"]).sum()), pd.crosstab(cur, M[f"bx_dow_{tf}"]).to_dict("index"))
    # 8項目
    cur8 = dict(zip(EIGHT, ["上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置"]))
    tr = {OK: AG, NG: DIS, UNK: UNK, "まだ": UNK}
    for k, c in cur8.items():
        cur = M[f"K47_{c}"].map(tr); print("8項目", k, "違う", int((cur != M[f"bx_8_{k}"]).sum()), pd.crosstab(cur, M[f"bx_8_{k}"]).to_dict("index"))
    # K48 が○の形
    o = M[M.K48 == OK]; ag = sum((o[f"K47_{c}"] == OK).astype(int) for c in cur8.values())
    print("今の K48=○", len(o), "合うの数", ag.value_counts().sort_index().to_dict())
    print(" ○の行で分からないの項目", {c: int((o[f"K47_{c}"] == UNK).sum()) for c in cur8.values()})
    f = o["bx_8_ファンダ"] == DIS; p = o["bx_8_型"] == DIS
    print(" ○の行で K01 の4項目が逆多数", int(f.sum()), "/ K38 の型が逆向き(か抜け失敗)", int(p.sum()), "/ どちらか", int((f | p).sum()),
          "/ K01 が×(逆多数と同数)", int((o.K01 == NG).sum()), "/ 自分の日足4時間で逆", int((o["bx_8_上位足"] == DIS).sum()), "/ 4時間1時間で逆", int((o["bx_8_ダウ"] == DIS).sum()), "/ 利確2倍未満", int((o["bx_8_リスク位置"] == DIS).sum()))
    # K49
    ax = M["K49_ダウ"].eq(OK).astype(int) + M["K49_平均線"].eq(OK) + M["K49_オシレーター"].eq(OK) + M["K49_値動き"].eq(OK)
    print("今の K49 線の軸", M["K49_線"].value_counts().to_dict(), "| 今の他の4軸の○の数", ax.value_counts().sort_index().to_dict())
    for name in ("L1", "L2", "L3"): print(" 作り直し", name, Z[f"bx_K49_{name}"].value_counts().to_dict(), "軸の数", Z[f"bx_K49_{name}_n"].value_counts().sort_index().to_dict())
    print(" 別の線が同じ帯", int((Z.bx_axis_line2 == "1").sum()))
    # K50
    qc = [c for c in X.columns if c.startswith("K50_") and not c.endswith("_reason") and c[4] in "12356"]
    print("今の K50 問ごと", {c[4]: M[c].value_counts().to_dict() for c in qc})
    bad = pd.DataFrame({c[4]: M[c] != OK for c in qc}); one = bad.sum(axis=1) == 1
    print(" その問だけで止まる行", {k: int((bad[k] & one).sum()) for k in bad}, "×が1つでもある行の内訳(問の×の数)", {c[4]: int((M[c] == NG).sum()) for c in qc})
    print("作り直し K50 問ごと×", {k: int((Z[f"bx_q{k}"] == NG).sum()) for k in (1, 2, 3, 5, 6)})


if __name__ == "__main__":
    dict(build=build, compare=compare)[sys.argv[1]]()
