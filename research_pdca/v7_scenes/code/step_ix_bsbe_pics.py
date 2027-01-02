"""実験。観測専用 / 売買未使用。本物の 16 場面(IX_BSBE_02・03 の 8 と、04・05 の 8)に E1〜E8(と E1・E2・E3・E4・E8 の _e0)の入る所を、主の入る所と並べて描く。
足は主の入る時(主が無い場面は場面が分かった時 e0)までしか描かない(直し 2 の 26。F815)。
描いた足より後の案は、主がある場面では時刻だけ。主が無い場面では時刻も書かない(後で起きた・起きなかった事が字で分かるため。値段・損切り・利確・状態は書かない)。
e0 の時点で分かる状態(「もう越えている」、_e0 の対象外、「e0 の前にもうそろっていた」)は書く。
python3 -B step_ix_bsbe_pics.py  -> docs/research/v7_scenes/step_ix/IX_BSBE_02_v4・03_v4・04_v3・05_v3.png(同じ名前があれば止まる)。part / merge の後に。"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


M = _load("ix_bsbe_main", "step_ix_bsbe.py")
sys.modules["__main__"].値段 = M.値段
R = _load("ix_bsbe_real", "step_ix_bsbe_real.py")
G = M.picture_gate
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": ["DejaVu Sans", "IPAGothic"], "axes.unicode_minus": False, "font.size": 9})
OUTS = [M.ROOT / f"docs/research/v7_scenes/step_ix/IX_BSBE_{n}.png" for n in ("02_v4", "03_v4", "04_v3", "05_v3")]
組02_03 = [["R2427", "X3738", "X5692", "X5045"], ["X2127", "R2159", "X0331", "X0985"]]      # 前の版の IX_BSBE_02・03 と同じ場面
JST = np.timedelta64(9, "h")
FORMS = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]
COL = dict(E1="#1f77b4", E2="#9467bd", E3="#8c564b", E4="#e377c2", E5="#ff7f0e", E6="#17becf", E7="#7f7f7f", E8="#bcbd22")
MARK = dict(E1="^", E2="s", E3="D", E4="P", E5="X", E6="o", E7="*", E8="v")
前の場面 = {"R2427", "X3738", "X5692", "X5045", "X2127", "R2159", "X0331", "X0985", "X5227", "X3153", "R2656", "X0355"}   # IX_BSBE_01〜03 に描いた場面
LEG = FORMS + ["E1_e0", "E2_e0", "E3_e0", "E4_e0", "E8_e0"]


def jst(t, f="%m/%d %H:%M"):
    return pd.Timestamp(M.NS(t) + JST).strftime(f)


def main():
    for p in OUTS:
        if p.exists(): raise SystemExit("同じ名前の絵がある: 新しい名前にする " + p.name)
    P = R.load_real(); Q = R.get_Q(P)
    X = pd.read_csv(M.OUT_ALL, comment="#", dtype=str, keep_default_na=False).set_index("id")
    last = set(__import__("re").findall(r"[RX][0-9]{4}|BL[0-9]{4}", (M.FOLDER / "FINAL20B.md").read_text(encoding="utf-8")))
    S45 = pick(X, last)
    assert S45 == [["X1963", "X5680", "R2300", "X0180"], ["X6832", "R1313", "X5754", "X5059"]], ("04・05 の場面が前の版と違う", S45)
    assert not set(sum(S45, [])) & 前の場面
    SCENES = 組02_03 + S45
    assert not set(sum(SCENES, [])) & last, "最後に見る場面は描かない"
    for ids, out in zip(SCENES, OUTS): draw(P, Q, X, ids, out)


NS_ = M.NS


def pick(X, last):
    """主の場面 4 と主に無い場面 4(買い・売り 2 ずつ)。乱数は固定。_e0 で入る案がある場面から、値段を見ずに列の状態だけで選ぶ。"""
    rng = np.random.RandomState(20270103); out = []
    free = X[~X.index.isin(last | 前の場面) & (X["形"] != "c_cf")]
    has = lambda z, f: z[f + "_時刻"] != ""
    for main in (True, False):
        z = free[(free.主の組 == "主") == main]; got = []
        for side, need in (("買い", "E4_e0"), ("売り", "E4_e0"), ("買い", "E2_e0" if main else "E1_e0"), ("売り", "E1_e0")):
            c = z[(z.向き == side) & has(z, need) & ~z.index.isin(got)]
            got.append(str(rng.choice(sorted(c.index))))
        out.append(got)
    return out



def draw(P, Q, X, ids, out):
    fig, axes = plt.subplots(4, 1, figsize=(14, 17), gridspec_kw=dict(hspace=.32))
    m5 = P.B["M5"]
    for ax, i in zip(axes, ids):
        q = Q[i]; r = X.loc[i]; s = q["s"]
        ent = {f: (NS_(r[f + "_時刻"]), float(r[f + "_値段"])) for f in LEG if r[f + "_時刻"] != ""}
        cut = NS_(q["T"]) if q["主"] else NS_(q["e0"])                       # 足はここまで
        shown = {f: v for f, v in ent.items() if v[0] < cut or (v[0] == cut and r[f + "_途中入り"] != "○")}     # 同じ分でも途中で届いた値段は後
        jt = int(np.searchsorted(m5["end"], NS_(q["触"]), "left")) if q["触"] else int(np.searchsorted(m5["end"], NS_(q["e0"]), "left"))
        first = min([t for t, _p in shown.values()] + [NS_(q["e0"]), cut])
        a = max(min(jt, int(np.searchsorted(m5["end"], first, "left"))) - 30, 0)
        jl = int(np.searchsorted(m5["end"], cut, "right"))                   # 切る分が入っている 5 分足
        bars = [tuple(float(m5[k][j]) for k in "ohlc") for j in range(a, jl)]
        k1, k2 = P.k(m5["end"][jl - 1]), P.k(cut)                             # 作りかけの足: 切る分の始値まで
        if k2 >= k1:
            hi = max(list(P.bh[k1:k2]) + [P.bo[k2]]); lo = min(list(P.bl[k1:k2]) + [P.bo[k2]])
            bars.append((float(P.bo[k1]), float(hi), float(lo), float(P.bo[k2])))
        ends = [m5["end"][j] for j in range(a, jl)] + ([cut] if k2 >= k1 else [])
        N = len(bars)
        for x, (o, h, l, c) in enumerate(bars):
            col = "green" if c >= o else "red"
            ax.plot([x, x], [l, h], color=col, lw=.8); ax.add_patch(plt.Rectangle((x - .35, min(o, c)), .7, max(abs(c - o), .002), color=col))
        ax.plot(range(jl - a), [q["線"](P, j) for j in range(a, jl)], color="black", lw=1, ls=":")
        pos = lambda t: int(np.searchsorted(m5["end"], t, "right")) - a
        if q["主"]:
            e, st, tp = q["E"], q["stop"], q["tp"]; head = "主の入る時: "
            ax.plot(pos(NS_(q["T"])), e, marker="*", color="black", ms=15, ls="none", zorder=5)
        else:
            e, st, tp = float(r["E6_値段"]), float(r["E6_損切り"]), float(r["E6_利確"]); head = ("(e0 の前にもうそろっていた)" if r["e2の結果"] == "e0 の前にそろっていた" else "") + "場面が分かった時(e0): "
        px = [p for _t, p in shown.values()]
        lows = [b[2] for b in bars]; highs = [b[1] for b in bars]
        lo, hi = min(lows + px + [st]), max(highs + px + [st]); pad = .06 * (hi - lo)
        y0, y1 = lo - pad, hi + pad
        if not lo - pad < tp < hi + pad:                                      # 利確が枠の外の時は、その側を広げて字が入る線の字に重ならないようにする
            y0, y1 = (y0, y1 + .1 * (hi - lo)) if s > 0 else (y0 - .1 * (hi - lo), y1)
        for v, word, col in ((st, G.IF_WORDS["損切り"], "red"), (tp, G.IF_WORDS["利確"], "green"), (e, G.IF_WORDS["入る"], "black")):
            if y0 < v < y1: ax.axhline(v, color=col, lw=1.1); ax.text(N + .5, v, f"{word} {v:.3f}", color=col, fontsize=8, va="center")
        if not y0 < tp < y1: ax.text(N + .5, y1 - .5 * pad if s > 0 else y0 + .5 * pad, f"{G.IF_WORDS['利確']} {tp:.3f}(枠の外)", color="green", fontsize=8)
        seen = {}
        for f, (t, p) in shown.items():
            x = pos(t); n = seen.get((x, round(p, 3)), 0); seen[(x, round(p, 3))] = n + 1
            ax.plot(x, p, marker=MARK[f[:2]], mfc="none", mec=COL[f[:2]], mew=1.6, ms=8 + 2.5 * n, ls="none", zorder=4)
        handles = []
        for f in LEG:
            if f not in shown:
                t_, st_ = r[f + "_時刻"], r[f + "_状態"]
                if "もう越えている" in st_ or (f.endswith("_e0") and t_ == ""): word = f"{f} {st_}"                  # e0 で分かる事
                elif q["主"] and t_ != "": word = f"{f} {jst(t_)}  [時刻だけ: 描いた足より後]"
                else: word = f"{f} (時刻は書かない)"                                              # 後で起きた・起きなかったを字にしない
            else:
                when = "" if not q["主"] else f"(主より{r[f + '_主より']})" if r[f + "_主より"] != "同じ" else "(主と同じ分)"
                state = "" if r[f + "_状態"] == "入る" else f"  {r[f + '_状態']}"
                word = f"{f} {jst(r[f + '_時刻'])} {float(r[f + '_値段']):.3f} 損切り {float(r[f + '_損切り']):.3f} 利確 {float(r[f + '_利確']):.3f} {when}{state}"
            handles.append(plt.Line2D([], [], marker=MARK[f[:2]] if f in shown else "None", mfc="none", mec=COL[f[:2]], mew=1.6, ls="none", ms=8, label=word))
        ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.12, 1.0), fontsize=7.8, frameon=False)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N + .5)
        ticks = list(range(0, len(ends), max(len(ends) // 8, 1))); ax.set_xticks(ticks); ax.set_xticklabels([jst(ends[k]) for k in ticks], fontsize=7.5)
        ax.set_title(f"{i} {'買い' if s > 0 else '売り'} {q['name']} {jst(q['e0'], '%Y-%m-%d')}(日本時間)\n{head}{G.headline(s, e, st, tp)}", fontsize=9.5, loc="left")
    fig.suptitle(f"{G.NOTICE}。5分足。足は主の入る時(主が無い場面は分かった時)まで。それより遅い案は時刻だけ(主が無い場面は時刻も書かない)。点線=場面の線、黒★=主の入る所、印=E1〜E8 の入る所\n"
                 "E1 大きい足の次 / E2 2回目に触れてから / E3 下げ線を抜けた / E4 山の値段に逆指値 / E5 越えた山に指値 / E6 分かった時 / E7 値段の差が戻ってから / E8 −1σから中へ / _e0 = 分かった時かそれより前の合図で分かった時に入る(判定しない)", fontsize=10, x=.02, ha="left", y=.945)
    fig.savefig(out, dpi=85, bbox_inches="tight")
    from PIL import Image                                             # 色を 64 に落として 300KB 以下にする(この場で新しく作った絵だけ)
    Image.open(out).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(out, optimize=True)
    plt.close(fig)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main()
