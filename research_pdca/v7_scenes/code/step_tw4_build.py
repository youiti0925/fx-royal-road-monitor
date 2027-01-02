"""実験。観測専用 / 売買未使用。手順TW4(決め 45): 両側の計画の表 tables/step_tw4_plans.csv.gz。勝ち負けは読まない。
tw3 との違い: 線の値を取る番号を「閉じた足の本数 n」(作りかけの足。PREREG_clean の番号の決まり 20)にする。
「計画の時の値段が 2 本の間」は丸める前の線の値で比べ、線ちょうどは間に入れない。注文の値段は 3 桁に丸め、損切り・利確・倍率はその値段から同じ部品で出す。
期限の本数(交わるまでの本数)と、線の傾きは tw3 と同じ。
python3 -B step_tw4_build.py build | cut | other
  build = 表を作る(もうあれば中身の sha256 を比べるだけ) / cut = 40 行を後の足を消して作り直す / other = 線の値を別の書き方で"""
import gzip, hashlib, importlib.util, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = TAB / "step_tw4_plans.csv.gz"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B3 = _load("tw4_b3", "step_tw3_build.py"); MK = _load("tw4_marks", "step_marks.py")
R = B3.R; np, pd, EI, A, read, at = R.np, R.pd, R.EI, R.A, R.read, R.at
OK, NG, NS, ts = R.OK, R.NG, R.NS, R.ts
TIE = 1e-9          # 線ちょうど
USED = [("step_fz5_tri_dump", ["三角の足", "見つけた時刻_utc"]), ("step_bl_tri", ["tf", "name", "found_t", "upper_a_t", "upper_a_px", "upper_b_t", "upper_b_px", "lower_a_t", "lower_a_px", "lower_b_t", "lower_b_px"])]


def one(d, m, q):
    tf, U, D, P, name = R.lines(d, ("bl", q))
    n = d.n_at(tf, P); c = float(d.arr["M5"][3][d.n_at("M5", P) - 1]); u, lo = float(at(U, n)), float(at(D, n))
    o = {"id": q["id"], "元": "三角", "形": name, "線の足": tf, "計画の時刻": ts(P)}
    o["計画の時の値段が2本の間"] = OK if lo + TIE < c < u - TIE else NG
    o["上の線が下の線より上"] = OK if u > lo + TIE else NG
    for p, sg, ln in (("up", 1, U), ("down", -1, D)):
        E = round(float(at(ln, n)), 3)
        e5 = d.end["M5"]; fn = lambda k, ln=ln: float(at(ln, int(np.searchsorted(d.end[tf], e5[k], "left"))))
        s = EI.A3.swing_stop(d, P, sg, fn, 2); st = None if s is None else EI.placed(sg, E, EI.repair(m, d, sg, s[0], P)["新"])
        t = R.R2.targets(d, P, sg, E)["今"]; tp = None if t is None else t[0]
        x = {"線": E, "損切り": "" if st is None else st, "利確": "" if tp is None else tp, "倍率": "", "2倍以上": ""}
        if st is not None and tp is not None:
            rr, ok = EI.ratio(sg, E, st, tp); x.update(倍率=rr, **{"2倍以上": OK if ok else NG})
        o.update({f"{p}_計画_{k}": v for k, v in x.items()})
    o["抜ける前の計画として使える"] = OK if o["計画の時の値段が2本の間"] == OK and o["上の線が下の線より上"] == OK else NG
    o["両側の計画が2倍以上"] = OK if o["up_計画_2倍以上"] == OK and o["down_計画_2倍以上"] == OK else NG
    u1, l1 = float(at(U, n - 1)), float(at(D, n - 1))                   # 期限の本数は今のまま(最後に閉じた足から数える)
    o["交わるまでの本数"] = (u1 - l1) / (D[3] - U[3]) if D[3] - U[3] > 1e-12 else ""
    o = {k: str(v) for k, v in o.items()}
    o["up_線の傾き"], o["down_線の傾き"] = f"{U[3]:.9f}", f"{D[3]:.9f}"
    return o


def table():
    return pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)


def build():
    ids, bl = B3.rows(); m1, d, m = R.data()
    X = pd.DataFrame([one(d, m, bl.loc[i].to_dict()) for i in ids])
    head = MK.write_head(TAB, USED) + "\n# 実験。観測専用 / 売買未使用。手順TW4(決め 45): 三角の両側の計画(FINAL32 の最後の 20 の三角 4 個を除く)。線の値は閉じた足の本数 n の番号。勝ち負けは無い。code/step_tw4_build.py\n"
    new = (head + X.to_csv(index=False)).encode()
    if OUT.exists():
        a, b = (hashlib.sha256(x).hexdigest() for x in (gzip.decompress(OUT.read_bytes()), new))
        print("今の表", a, "\n作り直し", b, "\n同じ" if a == b else "\n違う")
    else: OUT.write_bytes(gzip.compress(new, mtime=0))
    both = lambda c: int((X[c] == OK).sum())
    print("行", len(X), "間の○", both("計画の時の値段が2本の間"), "使える", both("抜ける前の計画として使える"), "2倍 上", both("up_計画_2倍以上"), "下", both("down_計画_2倍以上"), "両側", both("両側の計画が2倍以上"),
          "損切りか利確が空(上/下)", int(((X.up_計画_損切り == "") | (X.up_計画_利確 == "")).sum()), int(((X.down_計画_損切り == "") | (X.down_計画_利確 == "")).sum()))


def cut():
    ids, bl = B3.rows(); m1, d, m = R.data(); X = table().set_index("id", drop=False); bad = []
    pick = sorted(np.random.RandomState(20270145).choice(ids, 40, replace=False)); t0 = time.time()
    for i in pick:
        q = bl.loc[i].to_dict(); P = NS(q["found_t"]); mm = m1[m1.t < P].reset_index(drop=True); dc = read.prep(read.v5.C(mm, P))
        assert all(dc.end[tf][-1] <= P for tf in ("M5", "M15", "H1", "H4", "D", "W"))
        b = one(dc, EI.arrays(mm), q)
        bad += [(i, k, X.at[i, k], v) for k, v in b.items() if X.at[i, k] != v]
    print("後の足を消して", len(pick), "行: 違い", len(bad), bad[:5], round(time.time() - t0), "秒")


def other():
    """線の値・2 本の間・本数・2 倍を、足の表 d を使わず 1 分足から別に出して比べる(損切り・利確の部品は同じ物なので比べない)。"""
    ids, bl = B3.rows(); m1 = A.load()[0]; X = table().set_index("id")
    ix = m1.set_index("t"); bars = {k: ix.resample(f, label="right", closed="left").BidClose.last().dropna() for k, f in (("M5", "5min"), ("M15", "15min"))}
    bad = []
    for i in ids:
        q, r = bl.loc[i], X.loc[i]; P = pd.Timestamp(q["found_t"]); end = bars[q["tf"]].index
        n = int((end <= P).sum()); c = float(bars["M5"][:P].iloc[-1]); v = {}
        for tag in ("upper", "lower"):
            ka, kb = (int(end.get_loc(pd.Timestamp(q[f"{tag}_{e}_t"]))) for e in "ab"); pa, pb = float(q[f"{tag}_a_px"]), float(q[f"{tag}_b_px"])
            slope = (pb - pa) / (kb - ka); v[tag] = (pa + slope * (n - ka), slope)
        (u, su), (lo, sl) = v["upper"], v["lower"]
        got = {"up_計画_線": str(round(u, 3)), "down_計画_線": str(round(lo, 3)), "計画の時の値段が2本の間": OK if lo + TIE < c < u - TIE else NG}
        bad += [(i, k, r[k], g) for k, g in got.items() if r[k] != g]
        x = ((u - su) - (lo - sl)) / (sl - su) if sl - su > 1e-12 else None
        if (x is None) != (r["交わるまでの本数"] == "") or (x is not None and abs(x - float(r["交わるまでの本数"])) > 1e-6): bad.append((i, "本数", r["交わるまでの本数"], x))
        for p, sg in (("up", 1), ("down", -1)):
            E, st, tp = (r[f"{p}_計画_{k}"] for k in ("線", "損切り", "利確"))
            if st and tp:
                E, st, tp = (int(round(float(z) * 1000)) for z in (E, st, tp))
                if (OK if sg * (tp - E) >= 2 * sg * (E - st) else NG) != r[f"{p}_計画_2倍以上"]: bad.append((i, p, "2倍"))
    print("別の書き方", len(ids), "行: 違い", len(bad), bad[:5])


if __name__ == "__main__":
    {"build": build, "cut": cut, "other": other}[sys.argv[1]]()
