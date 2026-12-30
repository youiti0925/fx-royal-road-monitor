"""実験。観測専用 / READY通知不可 / 売買未使用。様子見の決まりを作り物の足で試す。python -B test_view.py [控えのフォルダ]
フォルダを渡すと、実データの2場面(M450 と B129)の4時間足も試す。"""
import sys
sys.dont_write_bytecode = True
import read
from read import np


def run(extra, back=False):
    """extra = [(終値, 高値, 安値)]。前半は、下げて山を作り、超えて上向きにして 120 が端。-> (最後の足の 読み, 様子見, M166)"""
    path = [110, 108, 106, 104, 102, 100, 102, 104, 106, 108, 110, 109, 108, 107, 106, 105, 106, 107, 108, 109, 111, 113, 115, 117, 120, 118, 117, 116]
    bars = [(p, p, p) for p in path] + extra
    c = np.array([b[0] for b in bars], float); h = np.array([b[1] for b in bars], float); l = np.array([b[2] for b in bars], float)
    o = np.r_[c[0], c[:-1]]
    d = read.D({"H1": (o, h, l, c)}, {}, {})
    s = read.flow_series(d, "H1"); V, deep, pct, bk = read.view_series(d, "H1", s)
    return (int(V[-1]), int(deep[-1]), int(bk[-1]), int(s[0][-1])) if back else (int(V[-1]), int(deep[-1]), int(s[0][-1]))


wick = [(116, 116, 106)]                       # ひげだけ 70%(120→106)
close = [(106, 116, 106)]                      # 終値で 70%
back = [(110, 110, 110)]                       # 戻っても端を更新していない
renew = [(121, 121, 110)]                      # 端を更新
for name, extra, want in (("端の直後", [], (1, 0, 1)), ("ひげだけ70%", wick, (1, 0, 1)), ("終値で70%", close, (0, 1, 1)),
                          ("その後少し戻る", close + back, (0, 1, 1)), ("その後に端を更新", close + back + renew, (1, 0, 1))):
    got = run(extra)
    print(name, got, "OK" if got == want else f"違う(期待 {want})")
    assert got == want


def zig(*pts, step=6):
    """点から点へ、まっすぐの足でつなぐ(点ごとに step 本。山谷は左右5本で確定する)。"""
    out, a = [], pts[0]
    for b in pts[1:]:
        out += [(float(x),) * 3 for x in np.linspace(a, b, step + 1)[1:]]; a = b
    return out


deep = close                                    # 終値 106(70%)。61.8% の値段は 107.64
for name, extra, want in (
        ("終わる(切り上げ+浅い)", deep + zig(106, 114, 109, 117, 112, 113), (1, 1, 1, 1)),
        ("(a)だけ(切り上げだがまだ深い)", deep + zig(106, 107.0, 106.3, 107.3, 106.6, 107.4, 107.0), (0, 1, 0, 1)),
        ("(b)だけ(浅いが山が切り下げ)", deep + zig(106, 116, 109, 114, 111, 113), (0, 1, 0, 1)),
        ("終わった後にもう一度深く", deep + zig(106, 114, 109, 117, 112, 113) + [(106.0,) * 3], (0, 1, 0, 1))):
    got = run(extra, back=True)
    print(name, "(読み, 深い事, 終わった, M166)=", got, "OK" if got == want else f"違う(期待 {want})")
    assert got == want

# 同じ高さ(差が 1pip 以下)。ちょうど 1pip は同じ高さ
for a, b, want in ((140.000, 140.010, 0), (140.010, 140.000, 0), (140.000, 140.009, 0), (140.000, 140.011, 1), (140.011, 140.000, -1), (114.00, 114.01, 0)):
    got = read.step(a, b); print("step", a, b, got, "OK" if got == want else f"違う(期待 {want})"); assert got == want
for name, top, want in (("山の差ちょうど1pip", 114.01, (0, 1, 0, 1)), ("山の差1pip未満", 114.005, (0, 1, 0, 1)), ("山の差1pip超", 114.02, (1, 1, 1, 1))):
    got = run(deep + zig(106, 114, 109, top, 112, 113), back=True)
    print(name, "(読み, 深い事, 終わった, M166)=", got, "OK" if got == want else f"違う(期待 {want})")
    assert got == want

if len(sys.argv) > 1:                                  # 実データ。4時間足の「大きい波と今の波が逆」
    import test_read
    d = read.prep(test_read.load(sys.argv[1])[1])
    T9 = dict(test_read.times())["B117"].replace(" ", "T"); R9 = read.read_data(d, T9)
    print("B117 5分足", R9["view"]["M5"], R9["view_back"]["M5"]); assert (R9["view"]["M5"], R9["view_back"]["M5"]) == (-1, 1)
    cases = (("M450 2022-11-24 15:00(日本時間)", "2022-11-24T06:00", (-1, 0)),
             ("B129", dict(test_read.times())["B129"].replace(" ", "T"), (0, 1)))
    for name, T, want in cases:
        R = read.read_data(d, T); got = (R["view"]["H4"], R["view_conflict"]["H4"])
        i = d.n_at("H4", np.datetime64(T, "ns")) - 1
        print(name, "(view_H4, 逆)=", got, "止めた向き", R["flow_h4_held"], "M166", R["flow"]["H4"], "形", R["shape"]["H4"],
              "M166の波の深い戻り", int(read.view_series(d, "H4", read.flow_series(d, "H4"))[1][i]), "OK" if got == want else f"違う(期待 {want})")
        assert got == want
