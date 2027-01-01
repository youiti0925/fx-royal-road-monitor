"""実験。観測専用 / READY通知不可 / 売買未使用。手順AV: 利確の線の候補を目で確かめる絵(記録だけ。売買の線は描いていない。損切りの線は無い)。
場面と番号は手順AR〜AU の見本と同じ(AV01 = AR01 と同じ行)。
python -B step_av_pics.py DIR AV01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AO = _load("v7stepavpo", HERE / "code/step_ao_pics.py")
T_ = _load("v7stepavpt", HERE / "code/step_av_table.py")
G, read, np, pd, TAB, plt, JST, jst = AO.G, AO.read, AO.np, AO.pd, AO.TAB, AO.plt, AO.JST, AO.jst
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_av"
STYLE = dict(t_h1_small=("1時間足の小さい山谷(今の決まり)", "#888888", "-", 3.4), t_h1_alive=("1時間足・まだ越えられていない", "#1546d0", "--", 2.0),
             t_h4=("4時間足・まだ越えられていない", "#c000c0", "-.", 2.0), t_d1=("日足・まだ越えられていない", "#e07000", "-", 1.8), t_round=("キリのいい値段(50pips刻み)", "#00803c", ":", 2.4))
PANELS = (("D", 200, "日"), ("H4", 200, "4時間"), ("H1", 240, "1時間"), ("M15", 96, "15分"))


def draw(d, folder, name, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1
    new = T_.cols(d, T, sg); assert all(str(new[f"{k}_px"]) == str(getattr(m, f"{k}_px")) or abs(float(new[f"{k}_px"]) - float(getattr(m, f"{k}_px"))) < 1e-6 for k in STYLE)
    C = {k: T_.candidate(d, T, sg, k) for k in STYLE}; now = T_.now_price(d, T)
    fig = plt.figure(figsize=(20, 28)); H = .19
    for row, (tf, count, ja) in enumerate(PANELS):
        a_ = fig.add_axes([.045, .745 - row * .212, .93, H])
        if tf == "D":
            nD = d.n_at("D", T); o, h, l, c = (v[:nD] for v in d.arr["D"]); e = d.end["D"][:nD]
        else:
            o, h, l, c, e = G.bars(d, tf, T)
        n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
        ys = [float(l[a:n].min()), float(h[a:n].max()), now] + [x["px"] for x in C.values() if x]
        pad = .07 * (max(ys) - min(ys)); a_.set_ylim(min(ys) - pad, max(ys) + pad); a_.set_xlim(-2, w * 1.09)
        notes = []
        for k, (kn, col, ls, lw) in enumerate(STYLE.values()):
            key = list(STYLE)[k]; x = C[key]
            if x is None: notes.append(f"{kn}: 候補なし"); continue
            a_.axhline(x["px"], color=col, ls=ls, lw=lw, zorder=4 + k * .1)
            a_.text(w * (.02 + .19 * k), x["px"], f"{key} {new[key + '_pips']}pips", color=col, fontsize=12, va="bottom", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            if x["tf"] is None: continue
            t = d.end[x["tf"]][x["q"]]                                          # 山谷の足の上に印(その足の時間帯の中で一番外の足)
            t0 = d.end[x["tf"]][x["q"] - 1]
            j = [i for i in range(a, n) if t0 < e[i] <= t] if e[a] <= t0 else []
            if tf == x["tf"]: j = [i for i in range(a, n) if e[i] == t]
            if j:
                i = max(j, key=lambda i: h[i]) if sg > 0 else min(j, key=lambda i: l[i])
                a_.plot(i - a, x["px"], marker="v" if sg > 0 else "^", ms=16 - k * 2, mfc="none", mec=col, mew=2, ls="none", zorder=12)
        a_.plot(n - 1 - a, now, "o", ms=8, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
        a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, zorder=13, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        step = max(1, w // 8); a_.set_xticks(range(0, w, step))
        a_.set_xticklabels([str(e[a + i] + JST)[:10] if tf == "D" else jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{ja}足 {w}本(日本時間)", loc="left", fontsize=13)
    fig.text(.02, .984, f"{name}(= AR{name[2:]} と同じ場面)  手順AV   {m.src} {m.id} {m.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   記録だけ。売買の線は描いていない(損切りも無い)", fontsize=16, color="#b00")
    fig.text(.02, .969, f"利確の線の候補({'買いなので今より上の山' if sg > 0 else '売りなので今より下の谷'})。今の値段 {now:.3f}。△▽=その線を作った山谷の足(絵の中にある時)", fontsize=15, color="#00506a")
    y = .096
    for k, (key, (kn, col, ls, lw)) in enumerate(STYLE.items()):
        x = C[key]
        if x is None: tx = f"{key}  {kn}: 候補なし"
        else:
            tx = f"{key}  {kn}: {x['px']:.3f}  今から {new[key + '_pips']}pips"
            if x["tf"]:
                tx += f"   山谷の足 {str(d.end[x['tf']][x['q']] + JST)[:16].replace('T', ' ')}(足の終わり)  {new[key + '_age_bars']}本前  前後{new[key + '_span_bars']}本の中で一番{'高い' if sg > 0 else '低い'}"
            if key == "t_h1_small": tx += f"   もう終値で越えられた={new['t_h1_small_broken']}"
        fig.text(.02, y - k * .013, tx, fontsize=14, color=col)
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True)
    print(name, m.id, {k: new[k + "_pips"] for k in STYLE}, new["t_h1_small_broken"], p.stat().st_size)


if __name__ == "__main__":
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    R = pd.concat([G.read_tab(TAB / f"step_av_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    K = G.read_tab(TAB / "step_ar_key.csv"); d = T_.load()
    for name in sys.argv[2:]:
        k = K.iloc[int(name[2:]) - 1]; q = R[(R.id == k.id) & (R.src == k.source)]; assert len(q) == 1
        draw(d, folder, name, next(q.itertuples(index=False)))
