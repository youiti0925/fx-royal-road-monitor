"""実験。観測専用 / READY通知不可 / 売買未使用。手順FW: K36_turn の理由の文。答えは変えない(step_dv_k36turn.turned をそのまま呼び、中の値を読むだけ)。勝ち負けは読まない。入る時刻より後の足は使わない。
python -B step_fw_k36why.py part i n 秒 / table / pics"""
import importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fw"); W.mkdir(parents=True, exist_ok=True)
sp = importlib.util.spec_from_file_location("fw_turn", H / "code/step_dv_k36turn.py"); N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
K, np, pd, EPS = N.K, N.np, N.pd, N.EPS
AU = K.AU; Z = AU.Z; read = AU.read; rd = N.M.rd
OK, NG, MADA = "○", "×", "まだ"
CAP = {}
_orig = AU.read_all


def _read_all(d, T, sg):
    r = _orig(d, T, sg); CAP["L"] = r[1]; return r


AU.read_all = _read_all


def jst(t):
    return "" if t in (None, "") else str(np.datetime64(t, "m") + np.timedelta64(9, "h")).replace("T", " ")[5:]


def one(d, ts, side):
    T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; o, V = N.turned(d, T, sg); rp = o["rp"]; e1 = d.end["H1"]; L = CAP["L"]
    up, dn = ("上", "下") if sg > 0 else ("下", "上")
    n1 = d.n_at("H1", T); c1 = d.arr["H1"][3]; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    x = dict(turn=K.table_word(o["kept"]), v8=o["v8"], kept=o["kept"], brk="", rev="", brk2="", stops="", cross="", watr="", lo=None, hi=None, tf="", bars=[], gone="", kr="", back="")

    def out(kind, text):
        x.update(kind=kind, why=text); return x

    if rp is None:
        if not L: return out("帯が無い", "今の値段の近くに帯が1本も無い(4時間足の普段の幅より近い帯が無い)。")
        return out("帯はあるが抜けた側にいない", f"近くの帯は{len(L)}本あるが、今の値段がどの帯の{dn}側(抜ける前の側)にある。帯の{up}へ出ていない。")
    v = rp["v6"]; lo, hi = rp["lo"], rp["hi"]; g = o["again"]
    band = f"帯{lo:.3f}〜{hi:.3f}({dict(H1='1時間足', H4='4時間足')[rp['tf']]})"
    stops = len(g["stops"]) if g is not None else v["stops"]
    x.update(lo=lo, hi=hi, tf=rp["tf"], brk="" if v["brk_t"] is None else str(v["brk_t"])[:16], stops=stops, cross=v["cross_zone"], watr=v["watr"],
             bars=[str(e1[z["at"]])[:16] for z in V if z["ok"]], gone="" if v["gone"] is None else str(e1[v["gone"]])[:16], kr="" if v["kr"] is None else str(e1[v["kr"]])[:16])
    brk = jst(x["brk"])
    if o["rev"] is not None:                                         # 反対向きの抜けがあった
        x["rev"] = str(o["rev"][1])[:16]
        head = f"{band}を{brk}に{up}へ抜けたが、{jst(x['rev'])}に{dn}へ抜け返された。"
        if g is None: return out("抜け返されてそのまま", head + f"その後、{up}へもう一度は抜けていない。")
        x["brk2"] = str(g["t"])[:16]; head += f"{jst(x['brk2'])}に{up}へもう一度抜けた。"
        if x["turn"] != NG: return out("抜け返された後にもう一度そろった", head + f"抜け返された後の止め{stops}回、戻って止まった → {x['turn']}。")
        if len(g["stops"]) < 2: return out("抜け返された後の止めが2回に足りない", head + f"ただし抜け返された後の帯の止めは{stops}回(2回に足りない)。")
        if g["base"] != "○": return out("抜け返された後はまだそろわない", head + f"止めは{stops}回あるが、もう一度抜けた後の形がまだそろわない(中の判定は「{g['base']}」)。")
        return out("抜け返された後もそろったが元の答えが○でない", head + f"止めは{stops}回あるが、元の答えは「{o['v8']}」。")
    if x["turn"] == OK: return out("○", f"{band}で{stops}回止めた後、{brk}に{up}へ抜け、{jst(x['kr'])}に戻って止まった。")
    if v["brk_t"] is None: return out("抜けが無い", f"{band}を{up}へはっきり抜けた足がまだ無い(止め{stops}回)。")
    if stops < 2: return out("止めが2回に足りない", f"{band}を{brk}に{up}へ抜けたが、抜ける前に帯で止めて返した回が{stops}回(2回に足りない)。")
    head = f"{band}で{stops}回止めた後、{brk}に{up}へ抜けた。"
    if v["ans"] == "もみ合い": return out("もみ合い", head + f"ただし直近120本の1時間足の終値が帯の周りを{v['cross_zone']}回行き来している(4回以上はもみ合い)。")
    if v["ans"] == "広い": return out("帯が広い", head + f"ただし帯の幅が4時間足の普段の幅の{v['watr']}倍(広すぎる)。")
    if v["base"] == "割れた":
        if (now > hi + Z + EPS) if sg < 0 else (now < lo - Z - EPS): return out("今の値段が帯の向こうへ戻った", head + f"ただし今の値段{now:.3f}は帯の{dn}側まで戻っている。")
        start = v["kr"] + 1 if v["kr"] is not None else int(np.searchsorted(e1, v["brk_t"], "left")) + 1
        w = np.flatnonzero((c1[start:n1] > hi + Z + EPS) if sg < 0 else (c1[start:n1] < lo - Z - EPS))
        x["back"] = str(e1[start + int(w[0])])[:16] if len(w) else ""
        return out("抜けた後に終値で戻された", head + f"ただし{jst(x['back'])}の1時間足の終値で帯の{dn}側へ戻された。")
    if v["ans"] == MADA:
        if v["gone"] is None: return out("まだ: 抜けた後に帯から離れていない", head + "抜けた後、帯からはっきり離れた足がまだ無い。")
        return out("まだ: 戻って止まった足が無い", head + f"{jst(x['gone'])}に帯から離れた。帯に戻って止まった足はまだ無い。")
    if o["v8"] == AU.FAR: return out("戻って止まったが今は帯から遠い", head + f"{jst(x['kr'])}に戻って止まったが、今の値段は帯から1時間足の普段の幅より遠い。")
    raise AssertionError(("分けられない", ts, side, o["v8"], o["kept"], v["ans"], v["base"]))


def part(i, n, sec):
    M = rd("step_dw7_main.csv.gz"); m1, _c, d = N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    p = W / f"part_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; R = M.to_dict("records")[i::n]
    for k, r in enumerate(R):
        if r["id"] in done: continue
        if time.time() - T0 > sec: break
        done[r["id"]] = one(d, r["入る時刻_utc"], r["向き"])
        if k % 20 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(R), round(time.time() - T0), "秒")


def got():
    S = {}
    for p in W.glob("part_*.pkl"): S.update(pickle.loads(p.read_bytes()))
    return S


def table():
    import gzip
    S = got(); M = rd("step_dw7_main.csv.gz"); assert len(S) >= len(M)
    X = pd.DataFrame([dict(id=i, K36_turn=S[i]["turn"], 理由=S[i]["why"], 理由の種類=S[i]["kind"], 抜けた時刻=S[i]["brk"], 抜け返された時刻=S[i]["rev"] or S[i]["back"], 止めの回数=S[i]["stops"]) for i in M.id])
    e = rd("step_ea_k36.csv.gz").set_index("id"); q = X.set_index("id")
    print("行", len(X), "| ea と答えが違う", int((q.K36_turn.reindex(e.index) != e.K36_turn).sum()), "/", len(e))
    t5 = rd("step_cx2_trirows5.csv.gz").set_index("id"); print("つなぐ表が三角で使う trirows5:K36 と違う", int((q.K36_turn.reindex(t5.index) != t5.K36).sum()), "/", len(t5), list(t5.index[q.K36_turn.reindex(t5.index) != t5.K36])[:8])
    print("ea に無い行", [(i, q.at[i, "K36_turn"], q.at[i, "理由の種類"]) for i in q.index.difference(e.index)])
    # 文と数の食い違い
    bad = []
    for i in M.id:
        s = S[i]; k = s["kind"]; st = s["stops"]
        want = {OK: ("○", "抜け返された後にもう一度そろった"), MADA: ("まだ: 抜けた後に帯から離れていない", "まだ: 戻って止まった足が無い", "抜け返された後にもう一度そろった")}
        if s["turn"] in want and k not in want[s["turn"]]: bad.append((i, "○/まだの種類", k))
        if s["turn"] == NG and (k == "○" or k.startswith("まだ")): bad.append((i, "×の種類", k))
        if "2回に足りない" in k and not st < 2: bad.append((i, "足りないのに2回以上", st))
        if k in ("もみ合い", "帯が広い", "今の値段が帯の向こうへ戻った", "抜けた後に終値で戻された", "戻って止まったが今は帯から遠い", "○") or k.startswith("まだ"):
            if not (st >= 2 and s["brk"]): bad.append((i, "抜けか止めが足りないのに別の理由", k))
        if k == "もみ合い" and not s["cross"] >= 4: bad.append((i, "もみ合いの数", s["cross"]))
        if k == "抜けが無い" and s["brk"]: bad.append((i, "抜けがある", s["brk"]))
        if k.startswith("抜け返された") and not s["rev"]: bad.append((i, "抜け返しの時刻が無い", k))
        if s["lo"] is not None and k != "抜けた後に終値で戻された" and st != len(s["bars"]) and not k.startswith("抜け返された"): bad.append((i, "止めの回数と印の数", (st, len(s["bars"]))))
        if k == "抜けた後に終値で戻された" and not s["back"]: bad.append((i, "戻した足が無い", k))
    print("理由の文と数が食い違う行", len(bad), bad[:8])
    m = M.set_index("id")["組_合わせ"]
    for g in ("主",):
        Y = X[X.id.map(m) == g]; print(g, len(Y), Y.K36_turn.value_counts().to_dict())
        for (a, k), n in Y.groupby(["K36_turn", "理由の種類"]).size().items(): print("  ", a, k, n)
    head = "# 実験。観測専用 / 売買未使用。手順FW。K36_turn の理由(答えは変えていない)。時刻は UTC(文の中は日本時間)。抜け返された時刻 = 反対向きの抜け、または終値で戻された足。作り方 code/step_fw_k36why.py。勝ち負けは無い。\n"
    (TAB / "step_fw_k36why.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


def pics():
    import hashlib, matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    for f in font_manager.findSystemFonts():
        if "ipag" in f.lower(): font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
    for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False
    sp = importlib.util.spec_from_file_location("fw_fh", H / "code/step_fh_sheets.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
    ban = F.hidden(); S = got(); M = rd("step_dw7_main.csv.gz").set_index("id"); m1, _c, d = N.M.A3.A.load(); o_, h, l, c = d.arr["H1"]; e1 = d.end["H1"]
    free = sorted((i for i in M.index[M["組_合わせ"] == "主"] if i not in ban), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    pick = lambda kind: next(i for i in free if S[i]["kind"] == kind)
    assert "X5453" not in ban
    pages = dict(FW_01=["X5453"] + [pick(k) for k in ("止めが2回に足りない", "抜けが無い", "抜けた後に終値で戻された", "抜け返されてそのまま") if k != S["X5453"]["kind"]][:3],
                 FW_02=[i for i in free if S[i]["turn"] == OK][:2] + [pick("まだ: 抜けた後に帯から離れていない"), pick("まだ: 戻って止まった足が無い")])
    out = H.parents[1] / "docs/research/v7_scenes/step_fw"; out.mkdir(parents=True, exist_ok=True)
    for name, ids in pages.items():
        fig, axes = plt.subplots(2, 2, figsize=(19, 12), dpi=90)
        for ax, i in zip(axes.flat, ids):
            s = S[i]; r = M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; T = np.datetime64(r["入る時刻_utc"], "ns"); n = d.n_at("H1", T)
            ix = lambda t: int(np.searchsorted(e1, np.datetime64(t, "ns"), "left"))
            marks = [ix(t) for t in (s["bars"] + [s["brk"], s["rev"], s["brk2"], s["back"]]) if t]
            a = max(0, min([n - 100] + [k - 6 for k in marks if k > n - 420])); x = np.arange(n - a)
            col = np.where(c[a:n] >= o_[a:n], "#d62728", "#1f77b4"); ax.vlines(x, l[a:n], h[a:n], color=col, lw=.8)
            ax.vlines(x, np.minimum(o_[a:n], c[a:n]), np.maximum(o_[a:n], c[a:n]) + 1e-3, color=col, lw=max(1.0, 400 / (n - a + 5)))
            if s["lo"] is not None: ax.axhspan(s["lo"], s["hi"], color="#ffd8a8", zorder=0); [ax.axhline(v, color="#ff7f0e", lw=1) for v in (s["lo"], s["hi"])]
            rng = h[a:n].max() - l[a:n].min(); off = rng * .045
            def mark(t, shape, color, y_side, label, ms=10):
                k = ix(t)
                if k < a: return
                kk = min(k, n - 1); y = h[kk] + off * y_side if y_side > 0 else l[kk] + off * y_side
                ax.plot([min(k, n) - a], [y], shape, color=color, ms=ms, ls="none", zorder=5)
                ax.annotate(label, (min(k, n) - a, y), xytext=(0, 9 if y_side > 0 else -17), textcoords="offset points", ha="center", fontsize=9, color=color)
            old = 0
            for q, t in enumerate(s["bars"], 1):
                if ix(t) < a: old += 1; continue
                mark(t, "o", "#008b8b", -sg, f"止{q}", 7)
            if s["brk"]: mark(s["brk"], "^" if sg > 0 else "v", "#7b2cbf", sg * 1.2, "抜け", 11)
            if s["kr"] and (s["turn"] == OK or s["kind"].startswith("戻って")): mark(s["kr"], "s", "#8c564b", -sg * 2.4, "戻って止まり", 8)
            if s["rev"]: mark(s["rev"], "X", "#000000", -sg * 2.4, "抜け返し", 11)
            if s["brk2"]: mark(s["brk2"], "^" if sg > 0 else "v", "#7b2cbf", sg * 2.4, "再抜け", 11)
            if s["back"]: mark(s["back"], "X", "#000000", -sg * 2.4, "戻した足", 11)
            ax.margins(y=.12); tk = [0, (n - a) // 3, 2 * (n - a) // 3, n - a - 1]
            ax.set_xticks(tk); ax.set_xticklabels([jst(e1[a + k])[:11] for k in tk], fontsize=9); ax.set_xlim(-2, n - a + 2)
            text = "\n".join(F.wrap(s["why"], 112))
            ax.set_title(f"{i} {r['向き']} 入る {jst(T)}  K36 {s['turn']}  【{s['kind']}】" + (f"  (絵より前の止め {old} 回)" if old else "") + "\n" + text, loc="left", fontsize=10.5)
        fig.suptitle("実験・観測専用・入ってよいではない  K36 の理由(1時間足・入る時刻までに閉じた足・日本時間)  橙の帯 / 緑の丸=止めて返した回 / 紫=抜けた足 / 茶=戻って止まった足 / 黒×=抜け返した・戻した足", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .97)); p = out / f"{name}.png"; k = 2
        while p.exists(): p = out / f"{name}_v{k}.png"; k += 1
        fig.canvas.draw(); Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()).quantize(64, dither=Image.Dither.NONE).save(p, optimize=True); plt.close(fig)
        print(p.name, p.stat().st_size, [(i, S[i]["kind"]) for i in ids])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "part": part(int(a[1]), int(a[2]), float(a[3]))
    elif a[0] == "table": table()
    elif a[0] == "pics": pics()
