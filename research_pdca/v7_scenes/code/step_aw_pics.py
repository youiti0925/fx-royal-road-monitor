"""実験。観測専用 / READY通知不可 / 売買未使用。手順AW: 固定の12枚(B001〜B012。直す前のプログラムが見つけた場面)に、手順AVの利確の線の候補5つと、今の利確の線・K57の今の答えを描く。
候補の決め方は手順AV(step_av_table.py)のまま。pips は入る値段から。今の利確・入る値段・K57 は research_pdca/v7_stops/tables/stops_131.csv の値。どれを利確にするかは決めない。勝ち負けは数えない。
入る線を描くので scripts/picture_gate を使い、倍率(損切りと今の利確)を絵の一番上に出す。
python -B step_aw_pics.py DIR B001 ...   (表は毎回12行を書き直す)"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate                                          # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AV = _load("v7stepawv", HERE / "code/step_av_pics.py")
T_, G, np, pd, TAB, plt, JST, jst, STYLE, PANELS = AV.T_, AV.G, AV.np, AV.pd, AV.TAB, AV.plt, AV.JST, AV.jst, AV.STYLE, AV.PANELS
OUT = ROOT / "docs/research/v7_scenes/step_aw"
IDS = [f"B{i:03d}" for i in range(1, 13)]
FROM, TO = "2022-09-01", "2023-03-01"


def scenes():
    X = G.read_tab(ROOT / "research_pdca/v7_stops/tables/stops_131.csv")
    X = X.set_index("id").loc[IDS].reset_index()
    assert ((X.T_utc >= FROM) & (X.T_utc < TO)).all()
    for k in ("entry", "stop", "tp1"): X[k] = X[k].astype(float)
    return X


def row_of(d, q):
    T = np.datetime64(q.T_utc, "ns"); sg = 1 if q.side == "買い" else -1
    new = T_.cols(d, T, sg); assert new == T_.cols(T_.cut(d, T), T, sg)
    out = dict(id=q.id, time_utc=str(T)[:19].replace("T", " "), time_jst=str(T + JST)[:16].replace("T", " "), side=q.side, entry=q.entry, now_px=round(T_.now_price(d, T), 3))
    for k in STYLE:
        px = new[f"{k}_px"]
        out[f"{k}_px"] = px; out[f"{k}_pips_from_entry"] = "" if px == "" else round(100 * sg * (px - q.entry), 1)
    out.update(tp_now_px=q.tp1, tp_now_name=q.tp1_name, tp_now_pips_from_entry=round(100 * sg * (q.tp1 - q.entry), 1), K57=q.K57, K57_confirmed_only=q.K57_confirmed_only, K57_why=q.K57_why)
    return T, sg, new, out


def draw(d, folder, q):
    from PIL import Image
    T, sg, new, R = row_of(d, q)
    C = {k: T_.candidate(d, T, sg, k) for k in STYLE}
    fig = plt.figure(figsize=(20, 28)); H = .182
    for row, (tf, count, ja) in enumerate(PANELS):
        a_ = fig.add_axes([.045, .725 - row * .203, .93, H])
        if tf == "D":
            nD = d.n_at("D", T); o, h, l, c = (v[:nD] for v in d.arr["D"]); e = d.end["D"][:nD]
        else:
            o, h, l, c, e = G.bars(d, tf, T)
        n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
        ys = [float(l[a:n].min()), float(h[a:n].max()), q.entry, q.tp1] + [x["px"] for x in C.values() if x]
        pad = .07 * (max(ys) - min(ys)); a_.set_ylim(min(ys) - pad, max(ys) + pad); a_.set_xlim(-2, w * 1.16)
        for k, (key, (kn, col, ls, lw)) in enumerate(STYLE.items()):
            x = C[key]
            if x is None: continue
            a_.axhline(x["px"], color=col, ls=ls, lw=lw, zorder=4 + k * .1)
            a_.text(w * (.02 + .17 * k), x["px"], f"{key} {R[key + '_pips_from_entry']}pips", color=col, fontsize=12, va="bottom", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            if x["tf"] is None: continue
            t = d.end[x["tf"]][x["q"]]; t0 = d.end[x["tf"]][x["q"] - 1]
            j = [i for i in range(a, n) if t0 < e[i] <= t] if e[a] <= t0 else []
            if tf == x["tf"]: j = [i for i in range(a, n) if e[i] == t]
            if j:
                i = max(j, key=lambda i: h[i]) if sg > 0 else min(j, key=lambda i: l[i])
                a_.plot(i - a, x["px"], marker="v" if sg > 0 else "^", ms=16 - k * 2, mfc="none", mec=col, mew=2, ls="none", zorder=12)
        a_.axhline(q.tp1, color="#e00000", lw=1.2, zorder=6)
        a_.text(w * 1.01, q.tp1, f"今の利確 {R['tp_now_pips_from_entry']}pips\nK57={q.K57}", color="#e00000", fontsize=13, va="bottom" if q.tp1 > q.entry else "top", zorder=13, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="#e00000", lw=1.2))
        a_.axhline(q.entry, color="black", lw=1.0, zorder=6)
        a_.text(w * 1.01, q.entry, f"{picture_gate.entry_label(sg, q.entry, q.stop, q.tp1).split('(')[0]} {q.entry:.3f}", color="black", fontsize=12, va="top" if q.tp1 > q.entry else "bottom", zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.8))
        a_.plot(n - 1 - a, R["now_px"], "o", ms=7, color="black", zorder=10)
        step = max(1, w // 8); a_.set_xticks(range(0, w, step))
        a_.set_xticklabels([str(e[a + i] + JST)[:10] if tf == "D" else jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{ja}足 {w}本(日本時間)", loc="left", fontsize=13)
    head = picture_gate.headline(sg, q.entry, q.stop, q.tp1)
    fig.text(.02, .986, f"{head}", fontsize=19, color="#d00000" if head.startswith("見送り") else "black", weight="bold")
    fig.text(.02, .973, f"{q.id}  手順AW  {q.side}  {R['time_jst']}(日本時間)  直す前のプログラムが見つけた場面。記録だけ。倍率が合格でも「入ってよい」ではない(ほかの項目は見ていない)", fontsize=14, color="#b00")
    fig.text(.02, .960, f"今の利確 {q.tp1:.3f}(表の名前={q.tp1_name})  K57 の今の答え={q.K57}(確定した山谷だけなら {q.K57_confirmed_only})。赤い線=今の利確、黒い線=入る値段、●=今の値段、△▽=候補を作った山谷の足", fontsize=14, color="#00506a")
    fig.text(.02, .948, "\n".join(textwrap.wrap("K57 の訳: " + q.K57_why, 112)), fontsize=12.5, va="top", color="#333333")
    y = .092
    for k, (key, (kn, col, ls, lw)) in enumerate(STYLE.items()):
        x = C[key]
        if x is None: tx = f"{key}  {kn}: 候補なし"
        else:
            tx = f"{key}  {kn}: {x['px']:.3f}  入る値段から {R[key + '_pips_from_entry']}pips"
            if x["tf"]: tx += f"   山谷の足 {str(d.end[x['tf']][x['q']] + JST)[:16].replace('T', ' ')}  {new[key + '_age_bars']}本前  前後{new[key + '_span_bars']}本の中で一番{'高い' if sg > 0 else '低い'}"
            if key == "t_h1_small": tx += f"   もう終値で越えられた={new['t_h1_small_broken']}"
        fig.text(.02, y - k * .013, tx, fontsize=14, color=col)
    p = OUT / f"{q.id}.png"; fig.savefig(folder / f"{q.id}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{q.id}_t.png").convert("RGB").quantize(96).save(p, optimize=True)
    print(q.id, head, "K57", q.K57, {k: R[k + "_pips_from_entry"] for k in STYLE}, p.stat().st_size)


if __name__ == "__main__":
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    X = scenes(); d = T_.load()
    R = pd.DataFrame([row_of(d, q)[3] for q in X.itertuples(index=False)])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AW: 固定の12枚(直す前のプログラムが見つけた場面)の利確の線の候補。pips は入る値段から。勝ち負けは計算していない。K57 は今の利確(tp_now)への答え。\n"
    (TAB / "step_aw_candidates.csv").write_text(head + R.to_csv(index=False))
    for q in X.itertuples(index=False):
        if q.id in sys.argv[2:]: draw(d, folder, q)
