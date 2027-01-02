"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 2回目(D59): K43 の深さ・回数、K24 の「線で押し返された足」を列にする。
元の K24・K43 は変えない。行は消さない。止める条件は足さない。勝ち負けは計算していない。数字と決め方で資料に無い物は AI の仮。
python -B step_bb2_table.py DIR run k n [秒] / report n / cut k n [秒]"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bb2t", HERE / "code/step_bb_royal_table.py")
T_ = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(T_)
M, S, read, I, np, pd, TAB = T_.M, T_.S, T_.read, T_.I, T_.np, T_.pd, T_.TAB
LO, HI = .3, 1.0                     # 資料の「深さ ATR×0.3〜1.0」
EV = ("k43_depth", "k24")


def atr_tf(d, tf, t):
    return float(read.atr_i(d, tf, d.n_at(tf, t) - 1 - d.off.get(tf, 0)))


def ok(v):
    return I.yn(LO - I.EPS <= v <= HI + I.EPS)


def moment(d, r, t):
    """行の線を、時刻 t で読み直した x と線。t までの足だけで決まる。"""
    sg = 1 if r.side == "買い" else -1
    base, word, line_tf, born, _i0 = T_.fixed_line(d, r, sg)
    T = np.datetime64(t, "ns")
    q = {**base, **read.state_of(d, T, line_tf, base["ln"], sg, born)}
    x = dict(R=dict(T=str(T)[:19]), d=d, tf=line_tf, sg=sg, given=(q, word), flat=None if r.type == "1" else M.CLS[r.type])
    return x, I.scene_line(x)[0]


def reject(x, e):
    """AI の仮: 帯に触れた足(K24 の戻った足)か次の足が、(1)帯側の端が帯に届き (2)帯側にひげがあり (3)終値が帯の外(入る側)で (4)入る向きの色。
    -> (○/×/まだ, どちらの足, ひげ÷実体, 足の番号)"""
    touch = I.k24_return(x)[1]
    if touch is None: return I.WAIT, "", "", None
    sg = x["sg"]; i, n5, line = I._after_break(x, e); w = I.line_band(x); o, h, l, c = x["d"].arr["M5"]
    for j, word in ((touch, "触れた足"), (touch + 1, "次の足")):
        if j >= n5: break
        near = l[j] if sg > 0 else h[j]; body_end = min(o[j], c[j]) if sg > 0 else max(o[j], c[j])
        wick = float(sg * (body_end - near))
        if (sg * (near - line(j)) <= w + I.EPS and wick > I.EPS and sg * (c[j] - line(j)) > w + I.EPS and sg * (c[j] - o[j]) > I.EPS):
            return I.OK, word, round(wick / abs(float(c[j] - o[j])), 2), j
    return I.NG, "", "", None


def columns(d, r, t, scene_tf):
    """1行の新しい列。r=出来事の行(線)、t=行の時刻(返した足)、scene_tf=45項目の表の tf(場面の足)。-> (列, 絵に使う位置)"""
    x, e = moment(d, r, t); sg = x["sg"]
    assert e["state"] == "戻って返した", (r.lk, t, e["state"])
    b = I.k43_back(x); i, n5, line = I._after_break(x, e); o, h, l, c = d.arr["M5"]
    back = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns"), "left")); t_end = d.end["M5"][back]
    far, near = (h, l) if sg > 0 else (l, h)
    peak = i + int(np.argmax(sg * far[i:back + 1]))
    deep = peak + int(np.argmin(sg * near[peak:back + 1]))
    move = float(sg * (far[peak] - near[deep]))                                    # 一番離れた所から戻った幅(今の文の「深さ」と同じ取り方)
    t0 = int(np.searchsorted(d.end["M5"], np.datetime64(e["touch_t"], "ns"), "left"))
    peak2 = i + int(np.argmax(sg * far[i:t0]))                                     # 絵で見て足した取り方: 線に触れる足より前の一番離れた所から
    deep2 = t0 + int(np.argmin(sg * near[t0:back + 1]))
    pre = float(sg * (far[peak2] - near[deep2]))
    pin = t0 + int(np.argmax([sg * (line(j) - near[j]) for j in range(t0, back + 1)]))
    pierce = max(0.0, float(sg * (line(pin) - near[pin])))                          # ひげが線の元の側へ入った深さ(今の文と同じ)
    A = dict(scene=atr_tf(d, scene_tf, t_end), m5=atr_tf(d, "M5", t_end))
    out = dict(k43_move_pips=round(100 * move, 1), k43_movepre_pips=round(100 * pre, 1), k43_peak_is_back_bar=I.yn(peak == back), k43_pierce_pips=round(100 * pierce, 1), atr_scene_tf=scene_tf,
               atr_scene_pips=round(100 * A["scene"], 2), atr_m5_pips=round(100 * A["m5"], 2), atr_text_tf=x["tf"])
    for kind, v in (("move", move), ("movepre", pre), ("pierce", pierce)):
        for den, a in A.items():
            out[f"k43_depth_atr_{kind}_{den}"] = round(v / a, 2); out[f"k43_depth_ok_{kind}_{den}"] = ok(v / a)
    n = b["returns"]
    out.update(k43_returns=n, k43_returns_ok=I.yn(1 <= n <= 2), k43_back_atr=round(b["bounce_pips"] / 100 / A["m5"], 2), k43_cross=b["cross"])
    k24, why24 = I.k24(x); ans, which, ratio, jr = reject(x, e)
    sign = I.rev_bars(x)[0] if k24 == I.OK else None
    tj = I.k24_return(x)[1]
    st = e["state"]
    out.update(k24_touch_t="" if tj is None else str(d.end["M5"][tj])[:16], k24_reject=ans, k24_reject_bar=which, k24_reject_wick_body=ratio,
               k24_sign="" if sign is None else I.cname(sign[3]), k24_sign_tf="" if sign is None else sign[2],
               entry_strategy="retest" if st in ("抜けた後に線へ戻った", "戻って返した") else "breakout")
    geo = dict(peak=peak, deep=deep, peak2=peak2, deep2=deep2, pin=pin, reject=jr, touch=I.k24_return(x)[1], back=back)
    return out, dict(geo=geo, K24=k24, K24_why=why24, K43=I.k43(x)[0], K43_why=I.k43(x)[1], K28=I.k28(x)[0], x=x, e=e)


def load():
    R, ev = T_.load_tables()
    tf = pd.concat([pd.read_csv(TAB / f"items45_{s}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "tf"]) for s, _ in T_.SRC])
    R = R.merge(tf, on="id", how="left", validate="one_to_one")
    return R, {(r.lk, r.side, r.time_utc): r for _, r in ev.iterrows()}


def run(folder, k, n, budget):
    p = Path(folder) / f"bb2_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    R, ev = load(); _, c = S.load(folder); d = read.prep(c); start = time.time(); todo = R.iloc[k::n]
    for r in todo.itertuples():
        if r.id in K: continue
        if time.time() - start > budget: break
        out, more = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)
        # 45項目の表の答えと文が同じか(同じ線を読めている印)
        K[r.id] = (out, int(more["K24_why"] != r.K24_why), int(more["K43_why"] != r.K43_why), int(more["K24"] != r.K24), int(more["K43"] != r.K43))
    p.write_bytes(pickle.dumps(K)); print(f"part{k} {len(K)}/{len(todo)} {time.time() - start:.0f}秒", flush=True)


def report(folder, n):
    K = {}
    for k in range(n): K.update(pickle.loads((Path(folder) / f"bb2_{k}of{n}.pkl").read_bytes()))
    R, _ = load(); assert len(K) == len(R), (len(K), len(R))
    print("45項目の表と違う行: K24の文", sum(v[1] for v in K.values()), "K43の文", sum(v[2] for v in K.values()), "K24", sum(v[3] for v in K.values()), "K43", sum(v[4] for v in K.values()))
    base = R[["id", "src", "time_utc", "side", "lk", "tf", "K24", "K43"]].rename(columns={"lk": "line_key", "tf": "scene_tf"})
    O = pd.concat([base.reset_index(drop=True), pd.DataFrame([K[i][0] for i in R.id])], axis=1)
    O.to_csv(TAB / "step_bb2_rows.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    cols = [c for c in O.columns if c.endswith(tuple("_ok_%s_%s" % (a, b) for a in ("move", "movepre", "pierce") for b in ("scene", "m5")))] + ["k43_returns_ok", "k24_reject", "entry_strategy"]
    C = []
    for col in cols:
        for a, v in O[col].value_counts().items(): C.append(dict(column=col, answer=a, rows=v))
    pd.DataFrame(C).to_csv(TAB / "step_bb2_counts.csv", index=False)
    print(pd.DataFrame(C).to_string(index=False))
    for col in [c for c in O.columns if c.startswith("k43_depth_atr")] + ["k43_returns", "k43_back_atr", "k43_cross"]:
        v = O[col].astype(float); print(col, "四分", v.quantile(.25).round(2), "真ん中", v.median().round(2), v.quantile(.75).round(2), "最大", v.max())
    print("K24 × k24_reject"); print(pd.crosstab(O.K24, O.k24_reject).to_string())
    print("reject_bar", O.k24_reject_bar.value_counts().to_dict()); print("sign", O.k24_sign.value_counts().to_dict())
    print("場面の足", O.scene_tf.value_counts().to_dict(), "文の足", O.atr_text_tf.value_counts().to_dict())
    for kind in ("move", "movepre", "pierce"):
        for den in ("scene", "m5"):
            m = (O[f"k43_depth_ok_{kind}_{den}"] == "○") & (O.k43_returns_ok == "○"); print("深さと回数の両方○", kind, den, int(m.sum()))
    print("一番離れた所が返した足そのもの", int((O.k43_peak_is_back_bar == "○").sum()))
    print("BB の行"); print(O[O.id.isin("X4948 X0109 R0118 X1150 R1618 R0742 X2170 X2732".split())].T.to_string())


def cut(folder, k, n, budget):
    full = pd.read_csv(TAB / "step_bb2_rows.csv.gz", dtype=str, keep_default_na=False)
    R, ev = load(); m1, _ = S.load(folder); start = time.time(); bad = 0; done = 0
    for rid in full.sample(30, random_state=20270102).id.tolist()[k::n]:
        if time.time() - start > budget: break
        r = next(R[R.id == rid].itertuples()); f = full[full.id == rid].iloc[0]; T = pd.Timestamp(r.time_utc)
        c2 = read.v5.C(m1[m1.t < T].reset_index(drop=True), T); d = read.prep(c2)
        got, _ = columns(d, ev[(r.lk, r.side, r.brk_t)], r.time_utc, r.tf)
        diff = [c for c, v in got.items() if str(v) != f[c]]; bad += bool(diff); done += 1
        print("cut", rid, diff or "同じ", flush=True)
    print(f"part{k} {done}行 違う行 {bad}")


if __name__ == "__main__":
    folder, mode = sys.argv[1], sys.argv[2]
    if mode == "run": run(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
    elif mode == "report": report(folder, int(sys.argv[3]))
    else: cut(folder, int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 60.0)
