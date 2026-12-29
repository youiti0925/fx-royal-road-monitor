"""実験・点検用。python -B draw.py [場面名...] : 週足(2015年から・直近3年)と日足(直近18か月)の向きの絵。判断の時刻より後は描かない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import warm                                               # noqa: E402
from warm import np, pd, gen, upper                       # noqa: E402
sys.path.insert(0, str(ROOT / "research_pdca/upper_fix/code"))
import draw as ud                                         # noqa: E402  (read only: scene list, candles, labels)
plt = ud.plt
import matplotlib.patheffects as pe                    # noqa: E402

OUT = ROOT / "docs/research/dir_warmup"
TAB = HERE / "tables"
SEED = 20270102
FOOT = "【実験・点検用】結果は描いていません　観測専用 / READY通知不可 / 売買未使用"
W_, H_ = 20, 25


def scenes():
    out = [s for s in ud.scene_list() if s["group"] in ("A", "B")]
    d = pd.read_csv(TAB / "scene_dirs.csv")
    used = {(s["size"], s["k"]) for s in out}
    c = d[(d.W_old != d.W_new)]
    c = c[[(a, b) not in used for a, b in zip(c["size"], c.row)]].reset_index(drop=True)
    for n, i in enumerate(np.sort(np.random.default_rng(SEED).choice(len(c), 6, replace=False)), 1):
        r = c.iloc[i]
        S = pd.read_csv(ud.SCV2 / f"scenes_{r['size']}.csv", dtype=str, keep_default_na=False).iloc[int(r.row)]
        out.append(dict(tag=f"CHG{n}", size=r["size"], k=int(r.row), group="C", T=pd.Timestamp(S.time_utc), sg=1 if S.side == "buy" else -1, price=float(S.price)))
    return out


def base_word(state):
    return "押し安値" if state > 0 else "戻り高値"


def panel(fig, top, h, x, a, name, new, old, old_x, local_numbers):
    """new = warm.describe(x); old = warm.describe(old_x) (bars from 2022-02 only, as upper_fix)."""
    ax = fig.add_axes([.055, 1 - (top + h) / H_, .775, h / H_]); n = len(x)
    ud.candles(ax, x, a, n)
    rg = np.diff(ax.get_ylim())[0]; ylo, yhi = ax.get_ylim(); ax.set_ylim(ylo - rg * .04, yhi + rg * .04)
    z = [q for q in upper.swings(x) if q[1] >= a + 2]
    for num, (kind, j, v) in enumerate(z, 1):
        ax.text(j, v + kind * rg * .012, str(num), ha="center", va="bottom" if kind > 0 else "top", fontsize=14, weight="bold",
                color="#c00000" if kind > 0 else "#007a00", zorder=9,
                path_effects=[pe.withStroke(linewidth=5, foreground="white")])
    lab = [(float(x.c.iloc[-1]), f"最後の終値 {x.c.iloc[-1]:.2f}", "black")]
    lines = []
    if new["base"] is not None:
        j = max(a, new["base_bar"])
        ax.hlines(new["base"], j, n + 2, color="#0044dd", lw=2.6, zorder=4)
        lab.append((new["base"], f"新：{base_word(new['state'])} {new['base']:.2f}", "#0044dd"))
        lines.append(f"青線＝新しい{base_word(new['state'])} {new['base']:.2f}（{new['base_date']} の足）")
    if old["base"] is not None:
        d0 = old_x.t.iloc[old["base_bar"]]
        j = max(a, int(np.searchsorted(x.t.values, d0.to_datetime64())))
        same = new["base"] is not None and abs(old["base"] - new["base"]) < .02
        ax.hlines(old["base"], j, n + 2, color="#e07000", lw=2.6, ls=(0, (4, 3)), zorder=5)
        if not same: lab.append((old["base"], f"前：{base_word(old['state'])} {old['base']:.2f}", "#b85800"))
        lines.append(f"橙の点線＝前の{base_word(old['state'])} {old['base']:.2f}" + ("（新と同じ）" if same else ""))
    else:
        lines.append("前の線＝なし")
    if new["state"] and new["flip_bar"] >= a:
        ax.axvline(new["flip_bar"], color="#7a00cc", lw=2, ls="--", zorder=1)
        lines.append(f"紫の縦線＝最後に向きが変わった足（{new['flip_date']}）")
    elif new["state"]:
        lines.append(f"向きが変わったのは {new['flip_date']}（この枠より前）")
    ud.rlabels(ax, lab)
    ax.set_title(f"{name}　　前（2022年2月からの足）＝{old['word']}　→　新（2015年からの足）＝{new['word']}\n" + "　／　".join(lines[:2]) + ("\n" + "　／　".join(lines[2:]) if lines[2:] else ""),
                 fontsize=19, loc="left")


def sheet(sc, old_f):
    T = sc["T"]; W, D = warm.frames(T); oW, oD = old_f["W"], old_f["D"]
    oW, oD = oW[oW.end <= T].reset_index(drop=True), oD[oD.end <= T].reset_index(drop=True)
    nW, nD, pW, pD = warm.describe(W), warm.describe(D), warm.describe(oW), warm.describe(oD)
    NOW = T + pd.Timedelta("9h")
    fig = plt.figure(figsize=(W_, H_), dpi=80)
    fig.text(.5, 1 - .2 / H_, f"{sc['tag']}　{'買い' if sc['sg'] > 0 else '売り'}の場面　判断 {NOW:%Y-%m-%d %H:%M}（日本時間）　値段 {sc['price']:.3f}", ha="center", va="top", fontsize=27, weight="bold")
    fig.text(.5, 1 - .75 / H_, "週足と日足の向き　赤の数字=確定した山　緑の数字=確定した谷（左右5本。番号は枠の左から）\n向きは、戻り高値・押し安値を終値で超えるまで変わらない（持ち主が確認した決まりのまま）　確定した足だけ（今週・今日の足は入っていない）",
             ha="center", va="top", fontsize=19, linespacing=1.6)
    fig.text(.5, .12 / H_, FOOT, ha="center", va="bottom", fontsize=18, color="#a00000")
    panel(fig, 3.1, 5.6, W, 0, "週足 全部（2015年から）", nW, pW, oW, True)
    a = int((W.end <= T - pd.Timedelta(days=365 * 3)).sum())
    panel(fig, 10.7, 5.6, W, a, "週足 直近3年", nW, pW, oW, True)
    a = int((D.end <= T - pd.Timedelta(days=548)).sum())
    panel(fig, 18.3, 5.6, D, a, "日足 直近18か月", nD, pD, oD, True)
    fig.savefig(OUT / f"{sc['tag']}.png"); plt.close(fig)
    return dict(picture=sc["tag"], size=sc["size"], row=sc["k"], time_utc=str(T), W_old=pW["word"], W_new=nW["word"], W_base=nW["base"], W_flip=nW["flip_date"],
                D_old=pD["word"], D_new=nD["word"], D_base=nD["base"], D_flip=nD["flip_date"])


def main(want):
    m1 = gen.load_m1()
    old_f = upper.frames(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    rows = []
    for sc in scenes():
        if want and sc["tag"] not in want: continue
        rows.append(sheet(sc, old_f)); print(rows[-1], flush=True)
    if not want: pd.DataFrame(rows).to_csv(TAB / "pictures.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:])
