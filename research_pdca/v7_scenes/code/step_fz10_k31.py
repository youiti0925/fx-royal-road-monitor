"""実験。観測専用。FZ10: K31 を、波の始まりと終わりは表の値を借りて(波の決め方が文に無い)、帯・失効・短い波・届き方を step_k09_k40_rule.md の文で作り直して照らす。勝ち負けは読まない。
「返して近い」= 帯に触れた 15 分足が直近 24 本にあり、入る値段が帯の支える側で帯まで 4時間足の値幅 0.5 本分以内(文の読み)。"""
import sys
sys.dont_write_bytecode = True
from step_fz10_k36 import *

M = rd("step_dw7_main").set_index("id"); t = rd("step_gb3_cols").set_index("id"); m15 = B["M15"]; h4 = B["H4"]; m5 = B["M5"]
res = {}; edge = []
for i, r in M.iterrows():
    if not used(i) or t.at[i, "K31_新"] == "対象外": continue
    T = np.datetime64(r.入る時刻_utc[:16], "ns"); s = 1 if r.向き == "買い" else -1; E = float(r.入る値段)
    a, b = float(t.at[i, "K31_波の始まりの値段"]), float(t.at[i, "K31_波の終わりの値段"])
    ta, tb = (np.datetime64(t.at[i, f"K31_波の{w}の時刻"][:16], "ns") for w in ("始まり", "終わり"))
    size = s * (b - a); lo, hi = sorted((b - s * 0.5 * size, b - s * 0.618 * size))
    if t.at[i, "K31_帯の下端"]: edge.append(max(abs(lo - float(t.at[i, "K31_帯の下端"])), abs(hi - float(t.at[i, "K31_帯の上端"]))))
    n4 = n_at(h4, T); k4 = int(np.searchsorted(h4["end"], tb, "right"))
    after = np.r_[h4["c"][k4:n4], m5["c"][max(n_at(m5, h4["end"][n4 - 1]), n_at(m5, tb)):n_at(m5, T)]]
    void = bool(np.any(s * (b - after) / size > 0.786 + 1e-9))
    short = (tb - ta) < np.timedelta64(4, "h")
    atr4 = AT["H4"][n4 - 1]; n15 = n_at(m15, T)
    touch = np.any((m15["l"][n15 - 24:n15] <= hi + EPS) & (m15["h"][n15 - 24:n15] >= lo - EPS))
    inb = lo - EPS <= E <= hi + EPS
    near = (E - hi if s > 0 else lo - E); back = touch and -EPS <= near <= 0.5 * atr4 + EPS
    res[i] = "○" if not void and not short and (inb or back) else "×"
bad = [i for i, v in res.items() if v != t.at[i, "K31_新"]]
print("行", len(res), "一致", len(res) - len(bad), "違い", len(bad), "主", sum(M.at[i, "組_合わせ"] == "主" for i in bad), "帯の端の最大の差", round(max(edge), 4), "0.0015超", sum(e > 0.0015 for e in edge))
for i in bad[:8]: print(i, "文", res[i], "表", t.at[i, "K31_新"], M.at[i, "向き"], M.at[i, "入る値段"], t.at[i, "K31_帯の下端"], t.at[i, "K31_帯の上端"], t.at[i, "K31_理由"][:80])
