"""実験。観測専用 / 売買未使用。手順TR3 の絵 6 枚(K23 3・K57 2・K20 1)。入る時刻より後の足は描かない。勝ち負けは読まない。python -B step_tr3_pics.py"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate as PG  # noqa: E402
import matplotlib; matplotlib.use("Agg")  # noqa: E702
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402

sp = importlib.util.spec_from_file_location("tr3p", HERE / "code/step_tr3_cols.py"); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
np = T.np
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_tr3"
names = {f.name for f in fm.fontManager.ttflist}
plt.rcParams["font.family"] = next(n for n in ("Noto Sans CJK JP", "IPAexGothic", "IPAGothic", "Noto Sans JP", "WenQuanYi Zen Hei") if n in names)
TF = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足")


def base(num, i, tf, first, title, note):
    r = T.M.loc[i]; Tm, sg = T.TS(r); E, S, P = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
    n = d.n_at(tf, Tm); first = max(0, first); o, h, l, c = (v[first:n] for v in d.arr[tf]); x = np.arange(len(c))
    fig, ax = plt.subplots(figsize=(13, 7))
    col = np.where(c >= o, "#d9534f", "#2b7bb9")
    ax.vlines(x, l, h, color=col, lw=.7); ax.vlines(x, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=col, lw=max(1.0, 520 / max(len(x), 1)))
    for y, lab, cc in ((E, PG.entry_label(sg, E, S, P), "black"), (S, "損切り", "#c0392b"), (P, "利確", "#1e8449")):
        ax.axhline(y, color=cc, ls="--", lw=1.1); ax.text(len(x) + 1, y, f"{lab} {y:.3f}", color=cc, va="center", fontsize=10)
    ax.set_title(f"{PG.headline(sg, E, S, P)}\nTR3_{num:02d}  {i} {r['向き']}  {title}", fontsize=13, loc="left")
    ax.set_xlim(-2, len(x) * 1.16); ax.set_xlabel(f"{TF[tf]}。右端が入る時({str(Tm).replace('T', ' ')} UTC)。{note}", fontsize=10)
    ticks = np.linspace(0, len(x) - 1, 6).astype(int); ax.set_xticks(ticks); ax.set_xticklabels([str(d.end[tf][first + k])[5:16].replace("T", " ") for k in ticks], fontsize=9)
    return fig, ax, first, n


def save(fig, num, tail="", note=""):
    p = OUT / f"TR3_{num:02d}{tail}.png"; assert not p.exists(), p
    fig.tight_layout()
    if note: fig.subplots_adjust(bottom=.13); fig.text(.01, .02, note, fontsize=11)
    fig.savefig(p, dpi=85); plt.close(fig); assert p.stat().st_size < 300_000, p.stat().st_size; print(p.name, p.stat().st_size)


def band_pic(num, i, changed, tail="", extra=""):
    r = T.M.loc[i]; Tm, sg = T.TS(r); b = T.broken_of(E_, d, r.to_dict()); tf = b["tf"]
    n = d.n_at(tf, Tm); bk = int(np.searchsorted(d.end[tf], np.datetime64(b["brk_t"]), "left"))
    fig, ax, first, n = base(num, i, tf, min(bk - 25, n - 90), changed, "灰色の帯=前は「近い線」に数えた役割の帯")
    ax.axhspan(b["lo"], b["hi"], color="#999999", alpha=.3); ax.text(0, b["hi"], f" 役割の帯 {b['lo']:.3f}〜{b['hi']:.3f}", va="bottom", fontsize=10)
    ax.axvline(bk - first, color="#8e44ad", lw=1); ax.text(bk - first, ax.get_ylim()[1], " 役割が変わった抜け", va="top", color="#8e44ad", fontsize=10)
    lo, hi = b["lo"], b["hi"]; _o, _h, _l, c = d.arr["H1"]; n1 = d.n_at("H1", Tm); b1 = int(np.searchsorted(d.end["H1"], np.datetime64(b["brk_t"]), "left"))
    far = lo if sg > 0 else hi
    ks = [k for k in range(b1 + 1, n1) if sg * (c[k] - far) < -.03 - 1e-9]
    if ks:
        k = int(np.searchsorted(d.end[tf], d.end["H1"][ks[-1]], "left")) - first
        if 0 <= k < n - first: ax.annotate(f"割れた: 1時間足の終値 {c[ks[-1]]:.3f} が帯の向こう", (k, c[ks[-1]]), xytext=(k - 25, c[ks[-1]] - sg * .45), arrowprops=dict(arrowstyle="->"), fontsize=11)
    save(fig, num, tail, extra)


def k57_pic(num, i):
    r = T.M.loc[i]; Tm, sg = T.TS(r); tp = float(r["利確"]); x = R.loc[i]; p = float(x["K57_近い線の値段"])
    n = d.n_at("H1", Tm); arr = d.arr["H1"][1 if sg > 0 else 2]
    ks = [k for k in range(5, n - 5) if abs(arr[k] - p) < 5e-4 and all(sg * arr[k] > sg * arr[j] for j in range(k - 5, k)) and all(sg * arr[k] >= sg * arr[j] for j in range(k + 1, k + 6))]
    k = ks[-1]
    fig, ax, first, n = base(num, i, "H1", min(k - 20, n - 120), f"K57 ×→○: 利確の {x['K57_差pips']}pips に 1時間足の{'山' if sg > 0 else '谷'}", f"丸=左右5本の{'山' if sg > 0 else '谷'}。その後、超えられていない")
    ax.hlines(p, k - first, n - first, color="#e67e22", lw=2); ax.plot(k - first, arr[k], "o", mfc="none", mec="#e67e22", ms=14, mew=2)
    ax.annotate(f"1時間足の{'山' if sg > 0 else '谷'} {p:.3f}", (k - first, arr[k]), xytext=(k - first + 4, arr[k] + sg * .25), arrowprops=dict(arrowstyle="->"), fontsize=11)
    save(fig, num)


def k20_pic(num, i):
    import re
    r = T.M.loc[i]; Tm, sg = T.TS(r)
    m = re.match(r"(\w+) (\S+)@([\d.]+)→(\S+)@([\d.]+)", T.F6.at[i, "K20_消えた線"]); tf = m[1]
    a, b = (int(np.searchsorted(d.end[tf], np.datetime64(m[k]), "left")) for k in (2, 4))
    y = d.arr[tf][1 if sg > 0 else 2]; sl = (y[b] - y[a]) / (b - a); born = d.n_at(tf, Tm); tol = .25 * float(d.X["atr"][tf][b])
    hit = [int(k) for k in F_read.pivots(d, tf)[0 if sg > 0 else 1] if a < k < b and abs(y[k] - (y[a] + sl * (k - a))) <= tol]
    assert len(hit) == 2 and hit[1] - hit[0] == 1, hit
    fig, ax, first, n = base(num, i, tf, a - 15, "K20 ×→○: 線の間の触れが隣り合う 2 本だけ → 1 回なので、この線は引かない", "紫の線=前に「消える」と数えた斜めの線")
    xs = np.arange(a, born); ax.plot(xs - first, y[a] + sl * (xs - a), color="#8e44ad", lw=1.4)
    ax.plot([a - first, b - first], [y[a], y[b]], "s", color="#8e44ad", ms=7)
    ax.plot(np.array(hit) - first, y[hit], "o", mfc="none", mec="#e67e22", ms=13, mew=2)
    ax.annotate("隣り合う 2 本の足の山谷(1 回の触れ)", (hit[0] - first, y[hit[0]]), xytext=(hit[0] - first - 30, y[hit[0]] + sg * .2), arrowprops=dict(arrowstyle="->"), fontsize=11)
    save(fig, num)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    K, E_ = T.k23_env(); d = E_.d; R = T.rd(T.OUT.name).set_index("id")
    F_read = T._load("tr3_rd", "step_dq2_k20.py").read
    M = T.M
    if sys.argv[1:] == ["v2"]:
        band_pic(2, "BL0010_cf", "K23 ×→対象外: 近い線は割れた帯だけだった", "_v2", "注: 割れた足は 1時間足 19時の終値 114.929(20時 114.966)。まだ閉じていない 4時間足の中なので、この絵の足には写っていない。")
        sys.exit()
    main57 = sorted(i for i in R.index if R.at[i, "K57"] != R.at[i, "K57_前"] and M.at[i, "組_合わせ"] == "主")
    pick = list(np.random.RandomState(57).choice(main57, 2, replace=False))
    band_pic(1, "X3089", "K23 ○→×: 割れた帯を「近い線」に数えていた(前は 4条件=4)")
    band_pic(2, "BL0010_cf", "K23 ×→対象外: 近い線は割れた帯だけだった")
    band_pic(3, "X6804", "K23 ×→対象外: 近い線は割れた帯だけだった")
    k57_pic(4, str(pick[0])); k57_pic(5, str(pick[1]))
    k20_pic(6, "R0714")
