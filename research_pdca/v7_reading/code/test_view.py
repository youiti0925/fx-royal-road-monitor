"""実験。観測専用 / READY通知不可 / 売買未使用。様子見の決まりを作り物の足で試す。python -B test_view.py"""
import sys
sys.dont_write_bytecode = True
import read
from read import np


def run(extra):
    """extra = [(終値, 高値, 安値)]。前半は、下げて山を作り、超えて上向きにして 120 が端。-> (最後の足の 読み, 様子見, M166)"""
    path = [110, 108, 106, 104, 102, 100, 102, 104, 106, 108, 110, 109, 108, 107, 106, 105, 106, 107, 108, 109, 111, 113, 115, 117, 120, 118, 117, 116]
    bars = [(p, p, p) for p in path] + extra
    c = np.array([b[0] for b in bars], float); h = np.array([b[1] for b in bars], float); l = np.array([b[2] for b in bars], float)
    o = np.r_[c[0], c[:-1]]
    d = read.D({"H1": (o, h, l, c)}, {}, {})
    s = read.flow_series(d, "H1"); V, deep, pct = read.view_series(d, "H1", s)
    return int(V[-1]), int(deep[-1]), int(s[0][-1])


wick = [(116, 116, 106)]                       # ひげだけ 70%(120→106)
close = [(106, 116, 106)]                      # 終値で 70%
back = [(110, 110, 110)]                       # 戻っても端を更新していない
renew = [(121, 121, 110)]                      # 端を更新
for name, extra, want in (("端の直後", [], (1, 0, 1)), ("ひげだけ70%", wick, (1, 0, 1)), ("終値で70%", close, (0, 1, 1)),
                          ("その後少し戻る", close + back, (0, 1, 1)), ("その後に端を更新", close + back + renew, (1, 0, 1))):
    got = run(extra)
    print(name, got, "OK" if got == want else f"違う(期待 {want})")
    assert got == want
