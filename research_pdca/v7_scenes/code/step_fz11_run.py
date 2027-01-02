"""実験。観測専用。FZ11: K20・K23 を今の文(items_text_line・決め 53〜62)だけから 2,892 行全部で作り直して step_tr3_cols と照らす。勝ち負けは読まない。
部品は FZ10 の自分のコード。変えた所: 最後の 20 も入れる / 場面の足は e2=step_bi_table の tf・三角=step_dn4_k27 の足(K22 の列は借りない) /
代表の帯の順は (距離, |下+上-2now| の 0.0001 円の整数, 下の端, 4時間が先)。使い方: k20 / k23 i n / join n"""
import pickle, re, sys
sys.dont_write_bytecode = True
from step_fz10_common import *
import step_fz10_k20 as K20
import step_fz10_k23 as K23

W11 = S / "fz11"
K20.used = K23.used = lambda i: True
K20.W = K23.W = W11
PICK = {}


def role(T, s, E, atf=None):
    zs = K23.zones(T)
    zs.sort(key=lambda z: (round(z["dist"], 9), int(round(abs(z["lo"] + z["hi"] - 2 * z["now"]) * 10000)), z["lo"], 0 if z["tf"] == "H4" else 1))
    for z in zs:
        if not ((z["now"] >= z["lo"] - K23.EPS) if s > 0 else (z["now"] <= z["hi"] + K23.EPS)): continue
        bt = K23.break_time(z, T, s)
        if bt is None or K23.broken(z, bt, T, s): return None
        lo, hi = round(float(z["lo"]), 3), round(float(z["hi"]), 3); a1 = K23.A["H1"][n_at(K23.B["H1"], T) - 1]
        mid = round((lo + hi) / 2, 4); edge = max(lo - E, E - hi, 0)
        f = K23.four(mid, z["tf"], T, atf=atf)
        PICK[T, s, E] = dict(tf=z["tf"], mid=mid, mid_atr=abs(mid - E) / a1, edge_atr=edge / a1)
        return dict(lo=lo, hi=hi, tf=z["tf"], near=bool(edge <= a1 + K23.EPS), dn=sum(f), f=f)
    return None


K23.role = role


def k20():
    orig = K20.rd

    def rd2(n):
        d = orig(n)
        if n == "step_tr_k23k22": d = d.assign(K22_場面の足="")          # 借りない
        return d
    K20.rd = rd2
    K20.main(True)
    X = pd.read_csv(W11 / "k20_1.csv").set_index("id"); t = rd("step_tr3_cols").set_index("id").loc[X.index]; M = rd("step_dw7_main").set_index("id")
    d = X.K20 != t.K20; cnt = []
    for i in X.index:
        m = re.search(r"引ける線 (\d+) 本、消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", t.at[i, "K20_理由"])
        if m and X.K20[i] != "数えない" and (int(X.引ける[i]), int(X.消えた[i]), int(X.そば[i])) != tuple(map(int, m.groups())): cnt.append(i)
    print("K20 行", len(X), "○×の違い", int(d.sum()), list(X.index[d])[:8], "| 本数の違い", len(cnt), cnt[:8], "| 本数を照らせた行", int(t.K20_理由.str.contains("引ける線 ").sum()))


def run(i0, n):
    K23.main(i0, n, "all")
    (W11 / f"pick_{i0}.pkl").write_bytes(pickle.dumps(PICK))


def join(n):
    X = pd.DataFrame(sum((pickle.loads((W11 / f"k23_all_{i}.pkl").read_bytes()) for i in range(n)), [])).set_index("id")
    P = {}
    for i in range(n): P.update(pickle.loads((W11 / f"pick_{i}.pkl").read_bytes()))
    t = rd("step_tr3_cols").set_index("id").loc[X.index]; M = rd("step_dw7_main").set_index("id")
    info = [P.get((np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"), 1 if M.at[i, "向き"] == "買い" else -1, float(M.at[i, "入る値段"]))) if pd.notna(X.at[i, "lo"]) else None for i in X.index]
    X["tf"] = [p["tf"] if p else "" for p in info]
    for k in ("mid", "mid_atr", "edge_atr"): X[k] = [p[k] if p else np.nan for p in info]
    num = lambda c: pd.to_numeric(t[c], errors="coerce")
    diff = lambda a, c, tol: ~(((a.astype(float) - num(c)).abs() <= tol) | (a.astype(float).isna() & num(c).isna()))
    out = {"○×": X.K23 != t.K23_新,
           "帯の下": diff(X.lo, "K23_帯下", 0.0011), "帯の上": diff(X.hi, "K23_帯上", 0.0011), "帯の足": X.tf != t.K23_役割の線の足, "まん中": diff(X.mid, "K23_役割の線_まん中", 0.0006),
           "場面の条件数": diff(X.an, "K23_場面の条件数_新", 0), "役割の条件数": diff(X.dn, "K23_役割の条件数_新", 0),
           "距離ATR_まん中": diff(X.mid_atr, "K23_距離ATR_まん中", 0.0011), "距離ATR_端": diff(X.edge_atr, "K23_距離ATR_端", 0.0011),
           "近い": X.near.astype(bool) != (t.K23_近い_新 == "True")}
    for k, v in out.items(): print(k, int(v.sum()), list(X.index[v])[:6])
    print("K23 行", len(X), "帯がある行", int((X.tf != "").sum()), "表", int((t.K23_帯下 != "").sum()))
    X.to_csv(W11 / "k23.csv")


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "k20": k20()
    elif c == "k23": run(int(sys.argv[2]), int(sys.argv[3]))
    else: join(int(sys.argv[2]))
