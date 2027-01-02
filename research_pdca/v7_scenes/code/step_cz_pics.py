"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の絵(K23 の答えが変わった行 / K24 の「まだ」の行)。入る時刻より後の足は描かない。
python -B step_cz_pics.py k23 ID... | k24 ID..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; REPO = HERE.parents[1]; OUT = REPO / "docs/research/v7_scenes/step_cz"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("czp_c", HERE / "code/step_cx3_pics.py"); np, pd, MG, read = C.np, C.pd, C.MG, C.read
G = _load("czp_g", REPO / "scripts/picture_gate.py"); K = _load("czp_k", HERE / "code/step_cz_k23.py")
import matplotlib.pyplot as plt  # noqa: E402  字の設定は C が読み込んだ描き方の物

TFN = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足", W="週足")


def candles(ax, d, tf, a, n):
    o, h, l, c = (x[a:n] for x in d.arr[tf]); x = np.arange(n - a); up = c >= o; col = np.where(up, "#c0392b", "#1a5fb4")
    ax.vlines(x, l, h, color=col, lw=.8); ax.bar(x, np.maximum(np.abs(c - o), .002), bottom=np.minimum(o, c), color=col, width=.65)
    at = np.linspace(0, n - a - 1, 6).astype(int); ax.set_xticks(at); ax.set_xticklabels([str(d.end[tf][a + i])[5:16].replace("T", " ") for i in at], fontsize=8)
    ax.set_xlim(-1, n - a + 1); ax.grid(alpha=.2)


def price(ax, px, color, text, ls="-", lw=1.4):
    ax.axhline(px, color=color, ls=ls, lw=lw, label=f"{text} {px:.3f}")


def frame(i, rows, why):
    e = MG.rd("step_cm_trades.csv.gz").set_index("id").loc[i]; sg = 1 if e["向き"] == "買い" else -1
    E, S, Tp = float(e["入る値段"]), float(e["損切り"]), float(e["利確"]); T = np.datetime64(e["入る時刻_utc"][:16], "ns")
    fig, axes = plt.subplots(rows, 1, figsize=(15, 4.1 * rows + 1.8 if rows > 1 else 7.5))
    fig.suptitle(f"実験・観測専用・入ってよいではない  {i} {e['向き']}  入る時刻 {str(T)[:16].replace('T', ' ')}(UTC)。右端=入る前に閉じた足\n{G.headline(sg, E, S, Tp)}\n{why}", fontsize=12, y=.995)
    trade = [(E, "#000", G.entry_label(sg, E, S, Tp)), (S, "#d32f2f", "損切り"), (Tp, "#2e7d32", "利確")]
    return fig, axes, e, sg, T, trade


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / name
    for ax in fig.axes:
        if ax.get_visible(): ax.legend(loc="center left", bbox_to_anchor=(1.005, .5), fontsize=9)
    h = fig.get_size_inches()[1]; fig.subplots_adjust(left=.05, right=.83, top=1 - 1.25 / h, bottom=.35 / h, hspace=.28)
    for dpi in (100, 85, 70, 60):
        fig.savefig(p, dpi=dpi)
        if p.stat().st_size <= 300_000: break
    plt.close(fig); print(p, p.stat().st_size)


def k23(ids):
    B5, AU = K.mods(); d = B5.B.load(); recs = K.scene_rows(B5); X = pd.read_csv(HERE / "tables/step_cz_k23.csv.gz", dtype=str, keep_default_na=False).set_index("id")
    for i in ids:
        x = X.loc[i]
        fig, axes, e, sg, T, trade = frame(i, 3, f"K23(止まった回数ほか4条件): 前 {x.K23} → 入る時刻・値段でそろえると {x.K23_entry}。\n4条件のうち: 場面の水平の線 {x.a_n + '個' if x.a_n else '線が無い'}、役割が変わった線 {x.d_n + '個' if x.d_n else '線が無い'}"
                                        f"(入る値段から1時間足ATR {x.dist_atr} 本。1本より近い時だけ数に入れる)")
        seen = {}; orig = B5.T4.merge_sep

        def keep(d_, tf, px, stops, stf, m):
            g = orig(d_, tf, px, stops, stf, m); seen[(tf, round(float(px), 4))] = g; return g
        B5.T4.merge_sep = keep
        try: o = K.one(B5, AU, d, recs[i], str(T)[:16], float(e["入る値段"]), sg)
        finally: B5.T4.merge_sep = orig
        assert o["K23_entry"] == x.K23_entry
        tfs = {}
        # 線の足(a と d)を1段ずつ。同じ足なら2段目はその下の足
        new7 = AU.A.read_all(d, T, sg)[0]
        rec = recs[i]
        if o["a_n"]: tfs["a"] = (rec["k23_tf"], o["a_px"], "場面の水平の線", "#ef6c00")
        if o["d_n"]: tfs["d"] = (new7["k36v7_tf"], o["d_px"], "役割が変わった線", "#6a1b9a")
        panels = [(k, v) for k, v in tfs.items()] + [("m5", ("M5", None, "", ""))]
        for ax, (k, (tf, lv, nm, col)) in zip(axes, panels):
            n = d.n_at(tf, T); g = seen.get((tf, round(lv, 4)), []) if lv else []
            first = min([c["first"] for q in g for c in q], default=n - 100)
            a = max(0, min(first - 10, n - 100)) if lv else n - 100; a = max(a, n - 400)
            candles(ax, d, tf, a, n)
            for j, q in enumerate(g):
                f = q[0]["first"]
                if f >= a: ax.axvspan(f - a - .5, q[-1]["last"] - a + .5, color=col, alpha=.18); ax.text(f - a, .97, str(j + 1), transform=ax.get_xaxis_transform(), fontsize=13, color=col, va="top")
            off = sum(q[0]["first"] < a for q in g)
            for tk, (tf2, lv2, nm2, col2) in tfs.items():
                y0, y1 = ax.get_ylim()
                if k != "m5" and tk != k: continue
                price(ax, lv2, col2, nm2, "--")
            for px_, col_, t_ in trade: price(ax, px_, col_, t_, ":" if col_ != "#000" else "-", 1.2)
            ax.set_title(f"{TFN[tf]}" + (f": {nm} {lv:.3f} で止まった所 {len(g)} 回(番号と色の帯)" + (f"。うち {off} 回は左の外" if off else "") if lv else ": 入る直前"), fontsize=11, loc="left")
        for ax in axes[len(panels):]: ax.set_visible(False)
        save(fig, f"K23_{i}.png")


def k24(ids):
    Z = _load("czp_z24", HERE / "code/step_cz_k24.py"); K24 = Z.K; fix = Z.patched(True, True)
    B = K24.bars(K24.V.minutes()); R = {r["id"]: r for r in K24.inputs()}; b = B["M5"]
    X = pd.read_csv(HERE / "tables/step_cz_k24.csv.gz", dtype=str, keep_default_na=False).set_index("id")
    for i in ids:
        x = X.loc[i]; y = R[i]["ev"]; assert y["type"] in ("2", "3", "4"), "水平の線の行だけ描く"
        o = fix(B, dict(R[i], time=x.time_used)); assert o["K24"] == x.K24_fix
        lv = float(y["line_px"]); w = float(o["band_pips"]) / 100 if o["band_pips"] != "" else .01
        why = {"○": "帯に戻ってひげで返された足がある", "×": "帯に戻ったが、ひげで返された足が無い", "まだ": x.wait_cause}[x.K24_fix]
        fig, ax, e, sg, T, trade = frame(i, 1, f"K24(線の帯へ戻ってひげで返された足): 前 {x.K24_old} → 直した後 {x.K24_fix}\n帯=0.25ATR と 1pip の広い方(ここは±{100 * w:.2f} pips)。{why}")
        n = int(np.searchsorted(b["end"], T, "right")); s0 = int(np.searchsorted(b["end"], np.datetime64(o["brk_t"][:16], "ns"), "left")); a = max(0, s0 - 12)
        O, H, L, Cl = (b[k][a:n] for k in ("o", "h", "l", "c")); xs = np.arange(n - a); col = np.where(Cl >= O, "#c0392b", "#1a5fb4")
        ax.vlines(xs, L, H, color=col, lw=.9); ax.bar(xs, np.maximum(np.abs(Cl - O), .002), bottom=np.minimum(O, Cl), color=col, width=.65)
        at = np.unique(np.linspace(0, n - a - 1, 6).astype(int)); ax.set_xticks(at); ax.set_xticklabels([str(b["end"][a + j])[5:16].replace("T", " ") for j in at], fontsize=8); ax.set_xlim(-1, n - a + 1); ax.grid(alpha=.2)
        ax.axhspan(lv - w, lv + w, color="#fbc02d", alpha=.3, label="線の帯"); price(ax, lv, "#ef6c00", "抜けた線", "--")
        for px_, col_, t_ in trade: price(ax, px_, col_, t_, ":" if col_ != "#000" else "-", 1.2)
        lo, hi = min(L.min(), lv - w, E_ := float(e["入る値段"])), max(H.max(), lv + w, E_); span = hi - lo
        ax.set_ylim(lo - .08 * span, hi + .45 * span)      # 足が読める幅にする。画面の外の利確などは凡例の値段で読む
        marks = {}
        for t_, text in ((o["brk_t"], "抜けた足"), (o["touch_t"], "帯へ戻った足"), (o["first_t"], "ひげで返された足"), (o["back_t"], "返した足")):
            if t_: marks.setdefault(int(np.searchsorted(b["end"], np.datetime64(t_[:16], "ns"), "left")) - a, []).append(text)
        for k, (j, texts) in enumerate(sorted(marks.items())):
            ax.axvline(j, color="#555", lw=.8, alpha=.5)
            ax.text(j, .97 - .055 * k, "・".join(texts), transform=ax.get_xaxis_transform(), fontsize=10, va="top", ha="right" if j > (n - a) * .7 else "left", bbox=dict(fc="white", ec="none", alpha=.8, pad=.5))
        ax.set_title("5分足(抜ける少し前から入る直前まで)", fontsize=11, loc="left"); save(fig, f"K24_{i}.png")


def k24s(ids):
    S = _load("czp_s24", HERE / "code/step_cz_k24s.py"); J = S.Judge(); b = J.b5
    F = pd.read_csv(HERE / "tables/step_cz_k24.csv.gz", dtype=str, keep_default_na=False).set_index("id")
    for i in ids:
        x = F.loc[i]; o = J.one(i, x.time_used); sg_ = 1 if J.R[i]["ev"]["side"] == "買い" else -1
        brk, n, w, line, signs, touch = (o[k] for k in ("_brk", "_n", "_w", "_line", "_signs", "_touch"))
        kinds = o["sign_kinds_all"] or "反転の足が無い"
        fig, ax, e, sg, T, trade = frame(i, 1, f"K24: ひげの決まりだけ {x.K24_fix} → 反転の足(ひげ・包み足・パワームーブ)で {o['K24_sign']}。最初の足 {o['sign_t'][5:].replace('T', ' ') or '無し'} {o['sign_kind']}\n"
                                          f"帯=±{100 * w:.2f} pips。帯に届いた後に出た型: {kinds}")
        # 抜ける少し前から。帯に届いた後が長い行は全部入れる
        a = max(0, brk - 10); O, H, L, Cl = (b[k][a:n] for k in ("o", "h", "l", "c")); xs = np.arange(n - a); col = np.where(Cl >= O, "#c0392b", "#1a5fb4")
        ax.vlines(xs, L, H, color=col, lw=.9); ax.bar(xs, np.maximum(np.abs(Cl - O), .002), bottom=np.minimum(O, Cl), color=col, width=.65)
        E = float(e["入る値段"]); Sp = float(e["損切り"]); Tp = float(e["利確"])
        ln = np.array([line(j) for j in range(a, n)])
        lo = min(L.min(), ln.min() - w, E, Sp); hi = max(H.max(), ln.max() + w, E, Sp); span = hi - lo
        ax.set_ylim(lo - .16 * span, hi + .16 * span); ax.set_xlim(-1, n - a + 1)
        ax.fill_between(xs, ln - w, ln + w, color="#fbc02d", alpha=.3, label="線の帯"); ax.plot(xs, ln, color="#ef6c00", ls="--", lw=1.4, label=f"抜けた線 {ln[-1]:.3f}")
        for px_, col_, t_ in trade:
            price(ax, px_, col_, t_, ":" if col_ != "#000" else "-", 1.2)
        y0, y1 = ax.get_ylim()
        if not y0 <= Tp <= y1:
            up = Tp > y1; ax.annotate(f"利確 {Tp:.3f}(枠の{'上' if up else '下'})", xy=(.015, .995 if up else .005), xytext=(.015, .93 if up else .07), xycoords="axes fraction",
                                      textcoords="axes fraction", fontsize=10, color="#2e7d32", va="center", arrowprops=dict(arrowstyle="->", color="#2e7d32"))
        # 反転の足には丸(足の外側=買いは安値の下、売りは高値の上)。字は足に重ねず凡例で読む
        style = dict(a=("#000000", "○=ひげで返された足", 13), b=("#8e24aa", "○=包み足", 19), c=("#00897b", "○=パワームーブ", 25)); used = set()
        for j, kind in signs:
            col_, name, size = style[kind]; tip = b["l"][j] - .06 * span if sg > 0 else b["h"][j] + .06 * span
            ax.plot(j - a, tip, "o", ms=size * .8, mfc="none", mec=col_, mew=1.5, label=None if kind in used else name); used.add(kind)
        if touch is not None: ax.axvline(touch - a, color="#f9a825", lw=1, alpha=.8, label=f"帯に届いた最初の足 {str(b['end'][touch])[5:16].replace('T', ' ')}")
        ax.axvline(brk - a, color="#777", lw=1, alpha=.8, label=f"抜けた足 {str(b['end'][brk])[5:16].replace('T', ' ')}")
        at = np.unique(np.linspace(0, n - a - 1, 8).astype(int)); ax.set_xticks(at); ax.set_xticklabels([str(b["end"][a + j])[5:16].replace("T", " ") for j in at], fontsize=8); ax.grid(alpha=.2)
        ax.set_title("5分足(抜ける少し前から入る直前まで)", fontsize=11, loc="left"); save(fig, f"K24S_{i}.png")


def k24t(ids):
    Tm = _load("czp_t24", HERE / "code/step_cz_k24t.py"); J = Tm.S.Judge(); b = J.b5
    F = pd.read_csv(HERE / "tables/step_cz_k24.csv.gz", dtype=str, keep_default_na=False).set_index("id")
    for i in ids:
        x = F.loc[i]; t2 = Tm.one(J, i, x.time_used); o = t2["_o"]; signs = t2["_signs"]; sg_ = 1 if J.R[i]["ev"]["side"] == "買い" else -1
        brk, n, w, line, touch = (o[k] for k in ("_brk", "_n", "_w", "_line", "_touch"))
        names = dict(a="帯の外で閉じたひげ", p="ピンバー", b="包み足", c="パワームーブ"); kinds = "・".join(dict.fromkeys(names[k] for _j, k in signs)) or "反転の足が無い"
        fig, ax, e, sg, T, trade = frame(i, 1, f"K24: 前の決め(K24_sign) {o['K24_sign']} → 入る直前の戻りだけで {t2['K24_sign2']}。最初の足 {t2['sign2_t'][5:].replace('T', ' ') or '無し'} {t2['sign2_kind']}\n"
                                          f"帯=±{100 * w:.2f} pips。入る直前の戻りで出た型: {kinds}")
        # 抜ける少し前から。帯に届いた後が長い行は全部入れる
        a = max(0, brk - 10); O, H, L, Cl = (b[k][a:n] for k in ("o", "h", "l", "c")); xs = np.arange(n - a); col = np.where(Cl >= O, "#c0392b", "#1a5fb4")
        ax.vlines(xs, L, H, color=col, lw=.9); ax.bar(xs, np.maximum(np.abs(Cl - O), .002), bottom=np.minimum(O, Cl), color=col, width=.65)
        E = float(e["入る値段"]); Sp = float(e["損切り"]); Tp = float(e["利確"])
        ln = np.array([line(j) for j in range(a, n)])
        lo = min(L.min(), ln.min() - w, E, Sp); hi = max(H.max(), ln.max() + w, E, Sp); span = hi - lo
        ax.set_ylim(lo - .16 * span, hi + .16 * span); ax.set_xlim(-1, n - a + 1)
        ax.fill_between(xs, ln - w, ln + w, color="#fbc02d", alpha=.3, label="線の帯"); ax.plot(xs, ln, color="#ef6c00", ls="--", lw=1.4, label=f"抜けた線 {ln[-1]:.3f}")
        for px_, col_, t_ in trade:
            price(ax, px_, col_, t_, ":" if col_ != "#000" else "-", 1.2)
        y0, y1 = ax.get_ylim()
        if not y0 <= Tp <= y1:
            up = Tp > y1; ax.annotate(f"利確 {Tp:.3f}(枠の{'上' if up else '下'})", xy=(.015, .995 if up else .005), xytext=(.015, .93 if up else .07), xycoords="axes fraction",
                                      textcoords="axes fraction", fontsize=10, color="#2e7d32", va="center", arrowprops=dict(arrowstyle="->", color="#2e7d32"))
        # 反転の足には丸(足の外側=買いは安値の下、売りは高値の上)。字は足に重ねず凡例で読む
        style = dict(a=("#000000", "○=帯の外で閉じたひげ", 13), p=("#d81b60", "○=ピンバー", 17), b=("#8e24aa", "○=包み足", 21), c=("#00897b", "○=パワームーブ", 25)); used = set()
        for j, kind in signs:
            col_, name, size = style[kind]; tip = b["l"][j] - .06 * span if sg > 0 else b["h"][j] + .06 * span
            ax.plot(j - a, tip, "o", ms=size * .8, mfc="none", mec=col_, mew=1.5, label=None if kind in used else name); used.add(kind)
        if t2["_start"] is not None: ax.axvspan(t2["_start"] - a - .5, t2["_end"] - a + .5, color="#90a4ae", alpha=.18, label="入る直前の戻り")
        ax.axvline(brk - a, color="#777", lw=1, alpha=.8, label=f"抜けた足 {str(b['end'][brk])[5:16].replace('T', ' ')}")
        at = np.unique(np.linspace(0, n - a - 1, 8).astype(int)); ax.set_xticks(at); ax.set_xticklabels([str(b["end"][a + j])[5:16].replace("T", " ") for j in at], fontsize=8); ax.grid(alpha=.2)
        ax.set_title("5分足(抜ける少し前から入る直前まで)", fontsize=11, loc="left"); save(fig, f"K24T_{i}.png")


if __name__ == "__main__":
    {"k23": k23, "k24": k24, "k24s": k24s, "k24t": k24t}[sys.argv[1]](sys.argv[2:])
