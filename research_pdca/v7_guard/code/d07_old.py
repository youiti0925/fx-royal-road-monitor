"""実験。観測専用 / READY通知不可 / 売買未使用。D07 の2段目: 同じ足に前のアプリの波を当てて並べる。
前のアプリ(test_rr)は読むだけ(呼ぶだけ)。python -B d07_old.py 作業フォルダ"""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, "/home/user/youiti0925/test_rr")
import numpy as np, pandas as pd                             # noqa: E402
from src.fx.waveform_encoder import encode_wave_skeleton     # noqa: E402
from src.fx.pattern_shape_review import build_pattern_shape_review  # noqa: E402
from src.fx.patterns import detect_swings                    # noqa: E402
from src.fx.chart_reconstruction import SCALES               # noqa: E402

TFJ = dict(H1="1時間足", M15="15分足", M5="5分足")
OLDJ = dict(double_bottom="二つの底", double_top="二つの山", head_and_shoulders="三尊", inverse_head_and_shoulders="逆三尊",
            bullish_flag="上昇フラッグ", bearish_flag="下降フラッグ", rising_wedge="上昇ウェッジ", falling_wedge="下降ウェッジ",
            ascending_triangle="上昇三角", descending_triangle="下降三角", symmetric_triangle="対称三角")
STJ = dict(forming="形成中", neckline_broken="首を抜けた", retested="抜けて戻った", invalidated="崩れた")


def jst(t):
    return format(pd.Timestamp(t) + pd.Timedelta("9h"), "%m/%d %H:%M")


def old_run(S):
    df = pd.DataFrame(dict(open=S["o"], high=S["h"], low=S["l"], close=S["c"], volume=0), index=pd.DatetimeIndex(S["end"]).tz_localize("UTC"))
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    atr = float(tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().iloc[-1])      # probe_old_app_lines.py と同じ
    sk = {s: encode_wave_skeleton(df.iloc[-n:], scale=s, atr_value=atr) for s, n in SCALES.items() if len(df) >= n}
    best = build_pattern_shape_review(sk).to_dict().get("best_pattern")
    scale = best["scale"] if best else "short"                  # 型が無い時は100本の段で並べる(AI の仮定)
    a = len(df) - SCALES[scale]
    piv = [(a + p.index, p.kind, p.source) for p in sk[scale].pivots]
    return df, atr, sk, best, scale, a, piv


def why_old_only(S, q, kind, src):
    n, k = len(S["c"]), S["wing"]
    if src == "developing": return "前のアプリだけの「まだ確定していない今の端」(developing)。新しい読みは確定を待つ"
    if q + k > n - 1: return f"新しい読みは右に{k}本閉じるまで確定しない"
    a = S["h"] if kind == "H" else -S["l"]
    l, r = a[max(0, q - k):q], a[q + 1:q + k + 1]
    if (len(l) and a[q] <= l.max()) or (len(r) and a[q] < r.max()): return f"新しい読みの左右{k}本の中で一番でない(前のアプリは左右3本)"
    return "分からない(原因を特定できない)"


def why_new_only(S, q, kind, win, hl, atr, piv):
    """win = 前のアプリが見た段の始まり。hl = その段での前のアプリの山谷の候補。"""
    n = len(S["c"]); i = q - win
    if (i, kind) not in hl:
        if q > n - 4: return "前のアプリは右に3本閉じるまで確定しない"
        a = S["h"] if kind == "H" else -S["l"]
        if i < 3: return "段の左端の3本は前のアプリが見ない"
        if a[q] < a[q - 3:q + 4].max(): return "前のアプリの左右3本の中で一番でない"
        return "前のアプリの「出っ張りが0.3×ATR未満」ではじく"
    return "前のアプリの仕上げ(戻りが0.8×ATR未満・3本より近い・同じ側が続く時は端だけ残す)で消える"


def compare(S, fixed=None):
    df, atr, sk, best, scale, win, piv = old_run(S)
    if fixed and scale != fixed:
        scale, win = fixed, len(df) - SCALES[fixed]
        piv = [(win + p.index, p.kind, p.source) for p in sk[fixed].pivots]
    H, L = detect_swings(df.iloc[win:], lookback=3)
    hl = {(s.index, s.kind) for s in H + L}
    first = min(q for q, _, _ in piv) if piv else win
    old = {(q, k): src for q, k, src in piv}
    new = {(q, k) for q, k in S["new"] if q >= first}
    same = sorted(set(old) & new); oo = sorted(set(old) - new); no = sorted(new - set(old))
    why_o = {x: why_old_only(S, x[0], x[1], old[x]) for x in oo}
    why_n = {x: why_new_only(S, x[0], x[1], win, hl, atr, piv) for x in no}
    return dict(df=df, atr=atr, best=best, scale=scale, win=win, first=first, piv=piv, same=same, old_only=oo, new_only=no,
                why_o=why_o, why_n=why_n, counts={s: len(x.pivots) for s, x in sk.items()}, trend=sk[scale].trend_hint)


def new_names(S):
    if S["pattern"] is None: return "1時間足は型を出さない(型は15分・5分だけ)"
    out = [S["pattern"]["name"]]
    for k in ("tops", "bottoms"):
        x = S["neck"][k]
        if x["name"] != "なし": out.append(f"{x['name']}({x['kind']})")
    return " / ".join(out)


def old_name(best):
    if not best: return "型なし(どの段でも似た形が無い)"
    return f"{OLDJ.get(best['kind'], best['kind'])}({STJ.get(best.get('status'), best.get('status'))}、似た度 {best.get('shape_score', 0):.2f}、{best['scale']}段)"


def name_why(S, R):
    first = ("前のアプリは、山谷の点をつないだ折れ線を手本の形と比べて似た度が一番高い名前を付ける"
             "(30・100・300・1000本の4段から1つ)")
    if S["pattern"] is None: return first + "。新しい読みは1時間足では型の名前を付けず、山谷の流れだけを読む"
    return first + "。新しい読みは、斜めの線2本(左右2本の山谷、20本以上離れ間に2回触れる)で三角・くさび・旗、最後の山谷2〜3点(高さの差0.5×ATR以内)で二つの山・三尊を付ける"


def group(why, S):
    out = {}
    for (q, k), w in why.items(): out.setdefault(w, []).append(f"{'山' if k == 'H' else '谷'} {jst(S['end'][q])}")
    return " | ".join(f"{w}: {len(v)}個({'、'.join(v)})" for w, v in sorted(out.items(), key=lambda x: -len(x[1])))


def main(work):
    D = pickle.loads((work / "d07_new.pkl").read_bytes()); rows, keep = [], {}
    for bid, B in D.items():
        for tf, S in B["tf"].items():
            R = compare(S); keep[bid, tf] = R
            span = f"{jst(S['end'][R['first']])}〜{jst(S['end'][-1])}"
            F = compare(S, "short")                       # 参考: 前のアプリの100本の段に固定した時
            total = len([1 for q, _ in S["new"] if q >= R["first"]])
            rows.append(dict(id=bid, side=B["side"], T_jst=jst(B["T"]), tf=TFJ[tf], compared_span=span, old_scale=R["scale"],
                             old_points=len(R["piv"]), new_points_in_span=total, same=len(R["same"]), old_only=len(R["old_only"]), new_only=len(R["new_only"]),
                             old_name=old_name(R["best"]), new_name=new_names(S), old_trend=R["trend"], new_flow={1: "上", -1: "下", 0: "なし"}[S["flow"]],
                             old_only_why=group(R["why_o"], S), new_only_why=group(R["why_n"], S), name_diff_why=name_why(S, R),
                             short_same=len(F["same"]), short_old_only=len(F["old_only"]), short_new_only=len(F["new_only"]),
                             old_points_by_scale=" ".join(f"{s}={n}" for s, n in R["counts"].items())))
    T = pd.DataFrame(rows)
    (HERE / "tables/d07_12.csv").write_text("# 実験。観測専用 / READY通知不可 / 売買未使用。12場面。同じ点=同じ足で同じ山/谷。比べる範囲は前のアプリが残した点の一番古い足から後。どちらが正しいかは決めていない。\n" + T.to_csv(index=False), encoding="utf-8")
    (work / "d07_cmp.pkl").write_bytes(pickle.dumps(keep))
    print(T[["id", "tf", "old_scale", "old_points", "new_points_in_span", "same", "old_only", "new_only", "old_name", "new_name"]].to_string(index=False))
    print(T[["same", "old_only", "new_only", "short_same", "short_old_only", "short_new_only"]].sum().to_dict())
    print(T.old_name.str.split("(").str[0].value_counts().to_dict(), T.old_scale.value_counts().to_dict())
    from collections import Counter
    for key in ("why_o", "why_n"): print(key, Counter(w for R in keep.values() for w in R[key].values()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
