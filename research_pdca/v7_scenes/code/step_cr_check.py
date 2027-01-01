"""実験。手順CR の点検(作り物の値動きだけ)。python -B step_cr_check.py(約数秒)"""
import csv
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import pandas as pd
import step_cr_record as R
import step_cr_synth as S
import step_cr_table as TB
import review_gate

O, X, U, N, Z = "○", "×", "分からない", "対象外", "出ていない"
# 道の形から先に決めた答え。cand は (タイミング, 入値+1R, xB, xC, xD, 両方, 価値, 分からない)
C = list(R.CANDS)
def _c(t, t1, b, c, d, both, val, unk):
    return [t, t1, b, c, d, both, val, unk]
LOSS = _c(X, X, X, X, X, X, X, O)
UB = _c(X, X, O, O, O, X, X, X)
WANT = dict(
    win=dict(post_exit_reason="利確", post_result="勝ち", cand=[N] * 8),
    quick=dict(post_exit_reason="損切り", post_result="負け", post_reached_1R=X, cand=LOSS),
    up_back=dict(post_exit_reason="損切り", post_result="負け", post_reached_1R=O, cand=UB),
    then_target=dict(post_exit_reason="損切り", post_result="負け", post_after_reached_target=O, cand=_c(O, O, X, X, X, X, X, X)),
    gap=dict(post_exit_reason="損切り", post_result="負け", post_pips=-10.0, cand=LOSS),
    hole_post=dict(post_exit_reason="利確", post_result="勝ち", post_missing_min_hold=5, post_up_pips=U, post_xB_min=U, cand=[N] * 8),
    hole_pre=dict(post_result="勝ち", pre_missing_min_30=3, pre_m2=U, pre_m3=U, pre_react_min_since_touch=U, pre_gap_mark=O, cand=[N] * 8),
    open=dict(post_exit_reason="まだ", post_result="まだ", post_pips=N, cand=[U] * 8),
    sell_up_back=dict(post_exit_reason="損切り", post_result="負け", cand=UB),
    both=dict(post_exit_reason="損切り", post_result="負け", post_after_reached_target=O, cand=_c(O, O, O, O, O, O, X, X)),
    no_value=dict(post_result="負け", cand_items_ng="K56", cand=_c(X, X, X, X, X, X, O, X)),
    back_entry=dict(post_result="負け", post_after_reached_target=X, cand=LOSS),
    deep_then_target=dict(post_result="負け", post_after_reached_target=O, cand=LOSS),
    short_extend=dict(post_result="負け", post_reached_1R=X, cand=LOSS),
)


def extra():
    """欠け5%と、差の「広がった」。-> 違いの数"""
    t, m = S.case("win"); bad = 0
    r = R.record(t, m[m.t != t["entry_t"] - pd.Timedelta("20min")])
    if not (r["pre_gap_mark"] == O and r["pre_missing_min_30"] == 1 and r["pre_react_min_since_touch"] != U and r["pre_m1"] != U): bad += 1; print("欠け1分(30分の3%)は使うはず")
    day = m[m.t < pd.Timestamp("2030-03-05")]
    old = [day.assign(t=day.t - pd.Timedelta(days=k)) for k in range(40, 0, -1)]
    old = [x for x in old if x.t.iat[0].weekday() < 5]
    hist = pd.concat([*old, m], ignore_index=True)
    for sp, want in ((0.8, X), (1.6, X), (1.7, O)):
        r = R.record(dict(t, spread_pips=sp), hist)
        if (r["pre_spread_usual_days"], r["pre_spread_usual_pips"], r["pre_spread_wide"]) != (20, 0.8, want): bad += 1; print("差の広がり", sp, r["pre_spread_usual_pips"], r["pre_spread_wide"])
    if R.record(t, m)["pre_spread_wide"] != U: bad += 1; print("20営業日が無ければ分からないはず")
    return bad


def flip(t, m, k=300.0):
    """買いと売りの鏡(差の無い値段で)。"""
    n = m.copy()
    for a, b in (("Open", "Open"), ("High", "Low"), ("Low", "High"), ("Close", "Close")):
        n["Bid" + a] = k - m["Ask" + b]; n["Ask" + a] = k - m["Bid" + b]
    u = dict(t, side="売り" if t["side"] == "買い" else "買い", line=dict(px=k - t["line"]["px"]))
    for c in ("entry_px", "stop", "target", "exit_px"): u[c] = None if t[c] is None else round(k - t[c], 3)
    return u, n


def same(a, b):
    return [k for k in a if k != "side" and not (a[k] == b[k] or (isinstance(a[k], float) and abs(a[k] - b[k]) < .051))]


def main():
    assert set(WANT) == set(S.AFTER) and len(set(S.IDS.values())) == len(WANT) == 14
    bad = 0
    for name, want in WANT.items():
        t, m = S.case(name); r = R.record(t, m)
        got = dict(r, cand=[r[c] for c in C])
        for k, v in want.items():
            if got[k] != v: bad += 1; print("答えと違う", name, k, "欲しい", v, "出た", got[k])
    e = extra(); print("作り物14個:違い", bad, "/ 欠けと差の確かめ:違い", e); bad += e
    diff = 0
    for name in WANT:
        t, m = S.case(name, spread=0.0); a = R.record(t, m); b = R.record(*flip(t, m)); d = same(a, b)
        if d: diff += 1; print("鏡で違う", name, d, [(a[k], b[k]) for k in d])
    print("買いと売りの鏡:違う回", diff, "/ 14")
    cut = 0
    for name in WANT:
        t, m = S.case(name); T = t["entry_t"]; full = R.record(t, m)
        k = m[m.t < T].copy(); e = m[m.t == T].copy()                    # 入る足は始値だけ残す
        for p in ("Bid", "Ask"):
            for c in ("High", "Low", "Close"): e[p + c] = e[p + "Open"]
        u = dict(t, exit_t=None, exit_px=None, exit_reason=None); r = R.record(u, pd.concat([k, e], ignore_index=True))
        d = [c for c in full if c.startswith("pre_") and full[c] != r[c]]
        if d: cut += 1; print("後を消すと違う", name, d)
    print("後の足を消して pre_:違う回", cut, "/ 14")
    with tempfile.TemporaryDirectory() as f:
        _, r = TB.make(f, "cr", ["S01", "S02"])
        empty = len(review_gate.check(f, "cr"))
        rows = list(csv.DictReader(open(r, encoding="utf-8")))
        with open(r, "w", encoding="utf-8", newline="") as o:
            w = csv.DictWriter(o, rows[0]); w.writeheader(); w.writerows([{k: v or "書いた" for k, v in x.items()} for x in rows])
        filled = len(review_gate.check(f, "cr"))
    print("振り返りの表:空で止まる件数", empty, "/ 書くと", filled)
    ok = not (bad or diff or cut or filled) and empty == 2 * len(review_gate.COLS)
    print("合格" if ok else "不合格"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
