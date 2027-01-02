"""実験。観測専用 / READY通知不可 / 売買未使用。手順AG(D50): K31・K29 の「今の値段の所にあるか」の記録の列。K31・K29 の答えの列は変えない。止める条件は足さない。勝ち負けは数えない。
python -B step_ag_table.py DIR run 何本目 本数 秒   (型の線が根拠Bになる行だけ read_data を読み直す)
python -B step_ag_table.py DIR join"""
import gzip
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AF = _load("v7stepagaf", HERE / "code/step_af_table.py")
S, read, np, pd, I, END, CACHE = AF.S, AF.read, AF.np, AF.pd, AF.I, AF.END, AF.CACHE
NAMES = ("halfyear", "2y_extra", "131")
MULT = (("05", .5), ("1", 1.0), ("2", 2.0))
WAVE = re.compile(r"4時間足の波 ([\d.]+)\((\S+?)\)(?:\(始点は探した範囲の端\))?→([\d.]+)\((\S+?)\)[上下](?:\(入る向きと逆\))? 帯([\d.]+)〜([\d.]+) 端の後の一番深い戻り(-?\d+)%")
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AG(D50)の記録の列。K31・K29 の答えの列は前のまま。勝ち負けは計算していない。下の決め方は全部 AI の仮の決め方。\n"
        "# 帯と波=K31 が使う4時間足の波(K31_why の値段。小数3桁)。今の足=場面の足(tf 列の M15 か M5)の、時刻の時点の足(15分足は作りかけなら時刻まで)。終値=時刻の5分足の終値。\n"
        "# k31_base=波の向きが入る向きで、失効していない。k31_a〜d は場所だけ(向き・失効は見ない)。a=終値が帯の中。b=今の足の高値〜安値が帯に触れる。\n"
        "# c=直近3本のどれかが帯に触れ、今の足が入る向きの線(買いは陽線)で、終値が帯の上の端より上(売りは陰線で下の端より下)。d05/d1/d2=k31_dist が 場面の足の ATR(14)の 0.5/1/2 倍以内。d1_h4=4時間足の ATR の1倍以内。\n"
        "# k31_last_touch_bars=波の端より後で、最後に帯に触れた場面の足から今まで何本(0=今の足)。k31_dist=終値から帯の近い端まで pips(中は0)。\n"
        "# k29: A=帯の近い端(中なら終値)、B=首(K33 が○)か抜けた型の線、C=役割が変わった線(K29 の今のコードと同じ取り方。A だけは波の向きを問わない)。far=3つのうち一番遠い pips。near05/1/2=3つとも場面の足の ATR の 0.5/1/2 倍以内。near1_h4=4時間足の ATR の1倍以内。\n")
COLS = ("k31_lo k31_hi k31_leg_from_t k31_leg_from_px k31_leg_to_t k31_leg_to_px k31_base k31_dist k31_bar_tf k31_atr_pips k31_h4_atr_pips k31_last_touch_bars k31_last_touch_t k31_last_touch_kind "
        "k31_a k31_b k31_c k31_d05 k31_d1 k31_d2 k31_d1_h4 k29_pxA k29_pxB k29_pxC k29_dA k29_dB k29_dC k29_far k29_near05 k29_near1 k29_near2 k29_near1_h4 k29_reason").split()
yn = AF.AT.yn


def read_tab(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


def source(name):
    """-> 行の表(step_af の並び。131 は K31・K29 などを items2_131 から)。"""
    A = read_tab(AF.out_path(name)); assert A.time_utc.max() < END
    if name == "131":
        B = read_tab(HERE.parent / "v7_items/tables/items2_131.csv").set_index("id").loc[list(A.id)]
        for k in ("K29", "K31", "K33", "K36"):
            A[k], A[f"{k}_why"] = list(B[k]), list(B[f"{k}_why"])
    return A


def needs_read(r):
    return r.K33 != "○" and "型の抜け(M162)=○" in r.K33_why


def bars(d, tf, T):
    """時刻 T の時点で画面に見える足。-> o, h, l, c, 足が閉じた時刻(作りかけは T までの最後の5分足の時刻)"""
    n = d.n_at(tf, T); o, h, l, c = (v[:n] for v in d.arr[tf]); e = d.end[tf][:n]; n5 = d.n_at("M5", T); j = d.n_at("M5", e[-1])
    if tf != "M5" and n5 > j:
        o5, h5, l5, c5 = (v[j:n5] for v in d.arr["M5"])
        o, h, l, c = np.append(o, o5[0]), np.append(h, h5.max()), np.append(l, l5.min()), np.append(c, c5[-1]); e = np.append(e, d.end["M5"][n5 - 1])
    return o, h, l, c, e


def atr_pips(d, tf, T):
    return 100 * float(d.X["atr"][tf][d.n_at(tf, T) - 1 - d.off.get(tf, 0)])


def row(d, r, x=None):
    """x=型の線の行だけ (B の線の値段, A, B, C) を read_data から出した物。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; tf = r.tf
    out = {k: "" for k in COLS}; why = []
    o, h, l, c, e = bars(d, tf, T); now = float(c[-1]); assert abs(now - float(d.arr["M5"][3][d.n_at("M5", T) - 1])) < 1e-9
    atr, h4 = atr_pips(d, tf, T), atr_pips(d, "H4", T)
    out.update(k31_bar_tf=tf, k31_atr_pips=round(atr, 1), k31_h4_atr_pips=round(h4, 1))
    main = r.K31_why.split(" / 参考")[0]; m = WAVE.search(main); pA = dA = None
    if m:
        lo, hi = float(m[5]), float(m[6]); end_t = np.datetime64(m[4], "ns")
        base = not ("(入る向きと逆)" in main or "→ 失効" in main)
        if r.K31 == "○": assert base and int(m[7]) >= 50, (r.id, main)
        dist = 100 * max(lo - now, now - hi, 0.0); touch = (l <= hi + 1e-9) & (h >= lo - 1e-9)
        k = np.flatnonzero(touch & (e > end_t))
        if len(k):
            i = int(k[-1]); out.update(k31_last_touch_bars=len(c) - 1 - i, k31_last_touch_t=str(e[i])[:16], k31_last_touch_kind="陽線" if c[i] > o[i] else "陰線" if c[i] < o[i] else "同値")
        back = bool(touch[-3:].any() and sg * (now - o[-1]) > 0 and (now > hi if sg > 0 else now < lo))
        out.update(k31_lo=lo, k31_hi=hi, k31_leg_from_t=m[2], k31_leg_from_px=float(m[1]), k31_leg_to_t=m[4], k31_leg_to_px=float(m[3]), k31_base=yn(base), k31_dist=round(dist, 1),
                   k31_a=yn(dist <= 1e-9), k31_b=yn(bool(touch[-1])), k31_c=yn(back), **{f"k31_d{s}": yn(dist <= v * atr + 1e-9) for s, v in MULT}, k31_d1_h4=yn(dist <= h4 + 1e-9))
        pA, dA = round(min(max(now, lo), hi), 3), dist
    else: why.append("A: 4時間足の波が読めないので帯が無い")
    pB = pC = None
    if r.K33 == "○": pB = float(re.search(r"首([\d.]+)", r.K33_why)[1])
    elif needs_read(r): pB = x["B"]
    if pB is None: why.append("B: 抜けた首も型の線も無い")
    mc = re.match(r"([\d.]+)\(\d+pips\):", r.K36_why)
    if mc: pC = float(mc[1])
    else: why.append("C: 役割が変わった線が無い")
    if x is not None:                                                      # 読み直した行で、文から取った値段を確かめる
        assert (x["C"] is None) == (pC is None) and (pC is None or abs(x["C"] - pC) < 6e-4), (r.id, x["C"], pC)
        assert x["A"] is None or (m and abs(x["A"][0] - lo) < 6e-4 and abs(x["A"][1] - hi) < 6e-4), (r.id, x["A"], main)
    ds = [dA, None if pB is None else 100 * abs(pB - now), None if pC is None else 100 * abs(pC - now)]
    for n_, p, v in zip("ABC", (pA, pB, pC), ds):
        if p is not None: out[f"k29_px{n_}"], out[f"k29_d{n_}"] = round(p, 3), round(v, 1)
    full = all(v is not None for v in ds); far = max(ds) if full else None
    if full: out["k29_far"] = round(far, 1)
    out.update({f"k29_near{s}": yn(full and far <= v * atr + 1e-9) for s, v in MULT}, k29_near1_h4=yn(full and far <= h4 + 1e-9), k29_reason=" / ".join(why))
    return out


def read_prices(d, r):
    T = np.datetime64(r.time_utc, "ns"); x = dict(R=read.read_data(d, T), d=d, tf=r.tf, sg=1 if r.side == "買い" else -1)
    A, B, C = I._axis_prices(x); return dict(A=A, B=B, C=C)


if __name__ == "__main__":
    folder = Path(sys.argv[1]); cmd = sys.argv[2]; folder.mkdir(parents=True, exist_ok=True)
    SRC = {n: source(n) for n in NAMES}
    if cmd == "run":
        k, n, budget = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); start = time.time()
        p = folder / f"r{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        rows = {x: list(SRC[x].itertuples()) for x in NAMES}
        todo = [(x, i) for x in NAMES for i, r in enumerate(rows[x]) if needs_read(r)][k::n]
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for x, i in todo:
            if (x, i) in K: continue
            if time.time() - start > budget: break
            K[(x, i)] = read_prices(d, rows[x][i])
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        K = {}
        for p in folder.glob("r*.pkl"): K.update(pickle.loads(p.read_bytes()))
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        counts = []
        for name in NAMES:
            A = SRC[name]; got = [row(d, r, K[(name, i)] if needs_read(r) else None) for i, r in enumerate(A.itertuples())]
            R = pd.concat([A[["id", "time_utc", "side", "tf", "K31", "K29"]].reset_index(drop=True), pd.DataFrame(got, columns=COLS)], axis=1)
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
            if name == "131": (TAB / "step_ag_131.csv").write_text(text)
            else: (TAB / f"step_ag_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            n_ = lambda q: int(q.sum()); b = R.k31_base == "○"
            o = dict(source=name, rows=len(R), band_rows=n_(R.k31_lo != ""), K31_now=n_(R.K31 == "○"), K29_now=n_(R.K29 == "○"))
            for col in ("k31_a", "k31_b", "k31_c", "k31_d05", "k31_d1", "k31_d2", "k31_d1_h4"):
                o[f"{col}_place"] = n_(R[col] == "○"); o[f"{col}_with_base"] = n_((R[col] == "○") & b); o[f"{col}_and_K31"] = n_((R[col] == "○") & (R.K31 == "○"))
            for col in ("k29_near05", "k29_near1", "k29_near2", "k29_near1_h4"):
                o[col] = n_(R[col] == "○"); o[f"{col}_and_K29"] = n_((R[col] == "○") & (R.K29 == "○"))
            o["k29_three_prices"] = n_(R.k29_far != "")
            lost = R[(R.K31 == "○") & (R.k31_b == "×")].k31_dist.astype(float)
            o.update(K31_maru_b_batsu=len(lost), lost_dist_median=round(float(lost.median()), 1) if len(lost) else "", lost_dist_max=round(float(lost.max()), 1) if len(lost) else "")
            counts.append(o)
            print(name, "read_data で読み直して文と照らした行", sum(1 for i, r in enumerate(A.itertuples()) if needs_read(r)))
            print("  K29○の行:", R[R.K29 == "○"][["id", "k31_dist", "k29_dB", "k29_dC", "k29_far", "k31_h4_atr_pips"]].to_dict("records")[:5])
            print("  K31○の行で 直近の触れが無い", n_((R.K31 == "○") & (R.k31_last_touch_bars == "")), " k31_dist>=200", n_((R.K31 == "○") & (pd.to_numeric(R.k31_dist, errors="coerce") >= 200)))
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_ag_counts.csv", index=False); print(C.T.to_string(header=False))
