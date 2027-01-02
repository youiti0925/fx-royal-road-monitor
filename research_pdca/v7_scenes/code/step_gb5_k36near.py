"""実験。観測専用。K36 が○の行で、代表の帯と半分以上重なる候補の帯が もみ合い の×である行を数える(答えは替えない)。勝ち負けは読まない。
python3 -B code/step_gb5_k36near.py run 秒 / sum"""
import importlib.util, pickle, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s_ = importlib.util.spec_from_file_location("gb5k36", H / "code/step_gb5.py"); G = importlib.util.module_from_spec(s_); s_.loader.exec_module(G)
np, pd = G.np, G.pd
S = G.SP / "bd_gb5/d83"; P = S / "k36near.pkl"


def tool():
    m, _D5, _I, _d = G.env()
    N = m._load("gb5k36ea", "step_ea_k36.py"); m.k36_wrap(N); KA = m.K36All(N)
    # 候補の帯の一覧(got)は、決め63・65・66 を当てた後の本物の one() の戻る所で読み取る(元のファイルから作り直すと当てた分が落ちる)
    code = m.K36All.one.__code__

    def one(A, d, ts, side, px):
        def prof(frame, ev, arg):
            if ev == "return" and frame.f_code is code: A.got = list(frame.f_locals["got"])
        sys.setprofile(prof)
        try: return m.K36All.one(A, d, ts, side, px)
        finally: sys.setprofile(None)
    KA.got = []
    return m, N, KA, one


def run(sec):
    m, N, KA, one = tool(); m1, _c, d = N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    X = G.rd0("step_gb5_cols.csv.gz"); ids = set(X.id[X.K36_新 == "○"]); K = pickle.loads((S.parent / "v2/W/k36_4_both.pkl").read_bytes())

    def fn(r):
        KA.got = []; o = one(KA, d, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"]))
        same = o["K36_turn"] == K[r["id"]]["K36_turn"] and (o["band_lo"], o["band_hi"]) == (K[r["id"]]["band_lo"], K[r["id"]]["band_hi"]) and o["ok"] == K[r["id"]]["ok"]
        return dict(same=same, top=(o["band_tf"], o["band_lo"], o["band_hi"]), got=[(g["tf"], round(g["lo"], 3), round(g["hi"], 3), g["word"], g["why"].rsplit(" → ", 1)[-1] if " → " in g["why"] else g["word"]) for g in KA.got])
    G.S = S; G.cached("k36near.pkl", sec, fn, [r for r in m.main_rows() if r["id"] in ids])


def near(v):
    """代表の帯の幅に対する重なりの割合が 0.5 以上で、もみ合い の×の候補。-> [(割合, 足, 下, 上)]"""
    _tf, lo, hi = v["top"]; out = []
    for tf, a, b, word, ans in v["got"]:
        if word != "×" or ans != "もみ合い": continue
        x = (min(hi, b) - max(lo, a)) / (hi - lo) if hi > lo else float(a <= lo <= b)
        if x >= .5 - 1e-9: out.append((min(x, 1.0), tf, a, b))
    return sorted(out, reverse=True)


def sum_():
    done = pickle.loads(P.read_bytes()); X = G.rd0("step_gb5_cols.csv.gz").set_index("id")
    print("保存の k36 と同じ答えにならない行", sum(not v["same"] for v in done.values()), "/", len(done))
    for nm, ids in (("全部", list(done)), ("主", [i for i in done if X.at[i, "組"] == "主"])):
        hit = {i: near(done[i]) for i in ids}; hit = {i: v for i, v in hit.items() if v}
        best = np.array([v[0][0] for v in hit.values()])
        print(nm, "K36○", len(ids), "もみ合いの帯が半分以上重なる行", len(hit), "重なりの割合 中央", np.round(np.median(best), 2) if len(best) else "-",
              "0.5-0.75 / 0.75-1 未満 / 全部(1.0)", [int(((best >= a) & (best < b)).sum()) for a, b in ((.5, .75), (.75, .999), (.999, 2))])


def cross(d, T, lo, hi, atr1):
    """直近 120 本の 1時間足の終値が、帯±1時間足の値幅の外から外へ行き来した回数(step_as_table の cross_zone と同じ式)。"""
    n = d.n_at("H1", T); x = d.arr["H1"][3][max(0, n - 120):n]
    side = np.where(x > hi + atr1 + 1e-9, 1, np.where(x < lo - atr1 - 1e-9, -1, 0)); side = side[side != 0]
    return int((np.diff(side) != 0).sum())


def raw():
    """もみ合い の順番(先に 抜け無し・止まり不足 で × になる)に関係なく、行き来の回数で数える。"""
    m, _N, _KA, _one = tool(); d = m.G.data(); done = pickle.loads(P.read_bytes()); X = G.rd0("step_gb5_cols.csv.gz").set_index("id")
    rows = {r["id"]: r for r in m.main_rows()}; out = {}
    for i, v in done.items():
        T = m.TS(rows[i]); n = d.n_at("H1", T); atr1 = float(d.X["atr"]["H1"][n - 1 - d.off.get("H1", 0)]); _tf, lo, hi = v["top"]; got = []
        for tf, a, b, word, ans in v["got"]:
            x = (min(hi, b) - max(lo, a)) / (hi - lo) if hi > lo else float(a <= lo <= b)
            if word == "×" and x >= .5 - 1e-9 and cross(d, T, a, b, atr1) >= 4: got.append((min(x, 1.0), cross(d, T, a, b, atr1), tf, a, b, ans))
        out[i] = dict(near=sorted(got, reverse=True), own=cross(d, T, lo, hi, atr1), top=v["top"])
    (S / "k36raw.pkl").write_bytes(pickle.dumps(out))
    for nm, ids in (("全部", list(out)), ("主", [i for i in out if X.at[i, "組"] == "主"])):
        hit = [i for i in ids if out[i]["near"]]; best = np.array([out[i]["near"][0][0] for i in hit])
        print(nm, "K36○", len(ids), "行き来4回以上で×の帯が半分以上重なる行", len(hit), "割合 中央", np.round(np.median(best), 2) if hit else "-",
              "0.5-0.75 / 0.75-1未満 / 1.0", [int(((best >= a) & (best < b)).sum()) for a, b in ((.5, .75), (.75, .999), (.999, 2))],
              "× の理由", pd.Series([out[i]["near"][0][5] for i in hit], dtype=str).value_counts().to_dict(), "| 代表の帯も4回以上", sum(out[i]["own"] >= 4 for i in hit))


def frac(v, d, T):
    """列 K36_もみ合いの帯との重なり: 代表の帯の幅のうち、行き来 4 回以上の × の候補の帯と重なる割合の一番大きい値(0〜1)。代表の帯が無い -> ''。"""
    _tf, lo, hi = v["top"]
    if lo == "": return ""
    atr1 = float(d.X["atr"]["H1"][d.n_at("H1", T) - 1 - d.off.get("H1", 0)]); best = 0.0
    for _t, a, b, word, _ans in v["got"]:
        if word != "×" or cross(d, T, a, b, atr1) < 4: continue
        best = max(best, max(0.0, min((min(hi, b) - max(lo, a)) / (hi - lo), 1.0)) if hi > lo else float(a <= lo <= b))
    return f"{best:.3f}"


def cand(one, KA, d, r):
    KA.got = []; o = one(KA, d, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"]))
    return o, dict(top=(o["band_tf"], o["band_lo"], o["band_hi"]), got=[(g["tf"], round(g["lo"], 3), round(g["hi"], 3), g["word"], g["why"].rsplit(" → ", 1)[-1] if " → " in g["why"] else g["word"]) for g in KA.got])


def all_(sec):
    """全行の列の値。保存の k36(表の K36 を作った物)と代表の帯・答えが同じかも見る。"""
    m, N, KA, one = tool(); m1, _c, d = N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    K = pickle.loads((S.parent / "v2/W/k36_4_both.pkl").read_bytes())

    def fn(r):
        o, v = cand(one, KA, d, r); k = K[r["id"]]
        same = (o["K36_turn"], o["band_lo"], o["band_hi"], o["ok"]) == (k["K36_turn"], k["band_lo"], k["band_hi"], k["ok"])
        return dict(same=same, val=frac(v, d, m.TS(r)))
    G.S = S; G.cached("k36all.pkl", sec, fn, m.main_rows())

if __name__ == "__main__":
    dict(run=run, sum=sum_, raw=raw, all=all_)[sys.argv[1]](*sys.argv[2:])
