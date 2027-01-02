"""実験。観測専用 / READY通知不可 / 売買未使用。手順FP4:K24 の足 1 本を、本物の K40 の部品(gb5 の作り = step_gb5_83 の型 no75・決め83 あり)に通し、
合うか・どの条件で外れたか(数字つき)を tables/step_fp4_k40part.csv.gz に書く。帯・線と条件は K40 の表を作った時の呼び出しをそのまま受け取る。
受け取った呼び出しの答えが今の表の K40 の足と違えば止まる。控えは自分の scratch だけに書く(gb5 の控えは写して読むだけ)。勝ち負けは読まない。
python3 -B code/step_fp4_k40part.py(1〜3 分)"""
import contextlib, gzip, importlib.util, io, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; OUT = TAB / "step_fp4_k40part.csv.gz"


def L(n, f):
    s = importlib.util.spec_from_file_location("fp4p_" + n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SW, MK, B = L("sw", "step_ck_swap.py"), L("mk", "step_marks.py"), L("b", "step_gb5_83.py")
G, np, pd, EPS = B.G, B.np, B.pd, B.EPS
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")


def capture():
    """-> (m, {id: (足の候補, 帯・線, 答え)})。後ろから 2 番目の kind36=True の呼び出し = K40_新 を作った呼び出し(step_gb2.out の e37)。"""
    old = G.SP / "bd_gb5/d83"; S = G.SP / "bq_fp4/k40"; (S / "W").mkdir(parents=True, exist_ok=True)
    G.S = S; G.W = S / "W"
    for f in old.glob("W/*.pkl"): shutil.copy(f, G.W / f.name)
    for f in ("view.pkl", "cols13_no75_on.csv.gz"): shutil.copy(old / f, S / f)
    m = G.module("no75", "16"); inner = m.k40_eval; got = {}

    def k40_eval(d, r, bars_, zones, I, kind36=True):
        add = [(v - m.Z_, v + m.Z_, "4時間足の線" if tf == "H4" else "日足の山谷", v) for v, tf, _n in sorted(set(B.once_lines(m, d, m.TS(r), m.SG(r))))]      # 決め83
        res = inner(d, r, bars_, zones + add, I, kind36=kind36)
        if kind36: got.setdefault(r["id"], []).append((d, r, bars_, zones + add, res))
        return res
    m.k40_eval = k40_eval
    x = pd.read_csv(S / "cols13_no75_on.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    m.EXTRA = lambda Y: Y.assign(K09_日足帯123=x.loc[Y.id, "K09_新"].values, K40_日足帯123=x.loc[Y.id, "K40_新"].values)
    with contextlib.redirect_stdout(io.StringIO()): m.out()
    # kind36=True の呼び出しは順に ret(True)・ret37(True)=K40_新 を作った物・free36(戻りの範囲を使わない比べる列)
    return m, {i: v[-2] for i, v in got.items() if len(v) == 3}


def judge(m, d, r, k, zones):
    """K24 の足 k(5 分足)を K40 の条件に順に当てる。-> (合う○×, 外れた条件, 数字の文)"""
    sg, T = m.SG(r), m.TS(r); close = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); y = G.G4.exact_bar(k, d, "5分足")
    o_, h, l, c = (float(d.arr["M5"][q][int(np.searchsorted(d.end["M5"], np.datetime64(y["time"], "ns"), "left"))]) for q in range(4))
    if not m.is_rev36(y, sg):
        wick, other = (y["lw"], y["uw"]) if sg > 0 else (y["uw"], y["lw"])
        return "×", "足の形", f"K40 の反転の形に当てはまらない(入る側のひげ {wick:.2f}・反対 {other:.2f}・実体 {y['body']:.2f}、普段の値幅の本数)"
    if not zones: return "×", "帯が無い", "根拠の帯・線が 1 つも無い"
    touch = [z for z in zones if y["l"] <= z[1] + EPS and y["h"] >= z[0] - EPS]
    if not touch:
        gap = lambda z: max(z[0] - y["h"], y["l"] - z[1])
        z = min(zones, key=gap); above = y["l"] > z[1]
        what = f" {z[3]:.3f} の前後 3 pips({z[0]:.3f}〜{z[1]:.3f})" if z[3] is not None else f"帯 {z[0]:.3f}〜{z[1]:.3f}"
        return "×", "帯に届かない", (f"{'安値 ' + format(l, '.3f') if above else '高値 ' + format(h, '.3f')} は一番近い{z[2]}{what if z[3] is not None else '(' + what + ')'}に届いていない"
                                     f"({100 * gap(z):.1f} pips {'上' if above else '下'})")
    edge = lambda z: z[3] if z[3] is not None else z[0] if sg > 0 else z[1]
    ok = [z for z in touch if sg * (close - edge(z)) >= -EPS and sg * (c - edge(z)) >= -EPS]
    if ok: return "○", "", f"K24 の足も K40 の条件に合う({ok[0][2]} {ok[0][0]:.3f}〜{ok[0][1]:.3f} に触れ、終値も入る側)"
    z = min(touch, key=lambda z: -sg * (c - edge(z)))
    bad = [f"{n} {v:.3f} は境 {edge(z):.3f} の向こう側({100 * -sg * (v - edge(z)):.1f} pips)" for n, v in (("足の終値", c), ("入る前の最後の終値", close)) if sg * (v - edge(z)) < -EPS]
    return "×", "終値が反対側", f"{z[2]}({z[0]:.3f}〜{z[1]:.3f})に触れたが、" + "、".join(bad)


def main():
    W, Gt, F = rd(SW.WK), rd(SW.GB), rd(SW.FR)
    ids = [i for i in W.index if W.at[i, "K24"] == "○" and Gt.at[i, "K40_新"] == "○" and W.at[i, "K24_時刻"][:16] != Gt.at[i, "K40_足の時刻"][:16]]
    m, got = capture()
    miss = [i for i in ids if i not in got or got[i][4]["t"] != Gt.at[i, "K40_足の時刻"][:16]]
    if miss: raise SystemExit(f"K40 の部品の答えが今の表と違う {len(miss)} 行 {miss[:10]}(表は書かない)")
    out = []
    for i in ids:
        d, r, bars_, zones, _res = got[i]; t = W.at[i, "K24_時刻"][:16]
        k = [k for e, tf, k in bars_ if tf == "5分足" and str(e)[:16] == t]
        if len(k) != 1: raise SystemExit(f"{i}: K24 の足が K40 の見る足に {len(k)} 本({t})")
        a, why, text = judge(m, d, r, k[0], zones)
        # 照らし: 本物の K40 の部品にこの 1 本だけを通した答えと同じか
        real = m.k40_eval(d, r, [(e, tf, k_) for e, tf, k_ in bars_ if tf == "5分足" and str(e)[:16] == t], [z for z in zones], None)
        if (real["ans"] == "○") != (a == "○"): raise SystemExit(f"{i}: 部品の答え {real['ans']} と条件の順の答え {a} が違う")
        out.append(dict(id=i, K24_時刻=t, K40_に合う=a, 外れた条件=why, 文=text))
    X = pd.DataFrame(out)
    head = MK.write_head(TAB, [(SW.WK, ["K24", "K24_時刻"]), (SW.GB, ["K40_新", "K40_足の時刻"]), (SW.FR, ["戻りの始まり"])])
    OUT.write_bytes(gzip.compress((head + "\n# 実験・観測専用。勝ち負けは読んでいない。作り方 code/step_fp4_k40part.py\n" + X.to_csv(index=False)).encode(), mtime=0))
    print(len(X), "行", X.K40_に合う.value_counts().to_dict(), X.外れた条件.value_counts().to_dict())
    for i in ("X0975", "R1669"):
        if i in X.id.values: print(i, X.set_index("id").at[i, "K40_に合う"], X.set_index("id").at[i, "文"])


if __name__ == "__main__":
    main()
