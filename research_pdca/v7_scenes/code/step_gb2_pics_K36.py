"""実験・観測専用 / READY通知不可 / 売買未使用。手順GB2 で K36 の ○× が替わった主の行を、人の目で確かめる絵にする。勝ち負けは読まない。
描く足は入る時刻より前だけ(作りかけの足は1分足から作り、薄い色)。帯・止まった所・抜け・支えは step_fw_k36why.one / step_dv_k36turn.turned を
前(4時間足60本)と新(600本。step_gb2.k36_wrap)で呼び直し、表と合わなければ止まる。
場面: 替わり方ごとに id 順に並べ、random.Random(20270114).sample で 4 個。指定の 20 番号(_cf も)は選ばない。
nice python -B step_gb2_pics_K36.py calc | draw 下書きのフォルダ | draw docs(上書きしない) | check"""
import importlib.util
import io
import pickle
import random
import sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402,F401  損切り・利確の見出しの決まり(2 倍に足りない場面は「見送り」)


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


# 絵の字・足・右の文の部品は手順TR の K23 と同じ(書体・色・大きさ)
T3 = _load("gbp_tr", "step_tr_pics_K23.py")
np, pd, PG, plt, Rectangle, Image = T3.np, T3.pd, T3.PG, T3.plt, T3.Rectangle, T3.Image
rd, jst, candles, xticks, side_labels, text, BAN = T3.rd, T3.jst, T3.candles, T3.xticks, T3.side_labels, T3.text, T3.BAN
SEED = 20270114
W = Path("/tmp/claude-0/s/297670254253/scratchpad/gb2pic_K36"); CACHE = W / "calc.pkl"
TFJ = {"H1": "1時間足", "H4": "4時間足"}
OK, NG = "○", "×"


def pick(write=True):
    X = rd("step_gb2_cols.csv.gz"); X = X[(X.K36_新 != X.K36_前) & (X["組"] == "主")]
    got, log = {}, []
    for old, new in ((OK, NG), (NG, OK)):
        all_ = sorted(X[(X.K36_前 == old) & (X.K36_新 == new)].id); ids = [i for i in all_ if i.replace("_cf", "") not in BAN]
        got[(old, new)] = random.Random(SEED).sample(ids, min(4, len(ids)))
        log += [dict(替わり方=f"{old}→{new}", 順=j + 1, id=i, 替わった主の行=len(all_), 番号の除外後=len(ids), 種=SEED, 選び方="id順に並べて random.Random(種).sample") for j, i in enumerate(got[(old, new)])]
    if write: pd.DataFrame(log).to_csv(TAB / "step_gb2_pic_scenes_K36.csv", index=False)
    return got


def data():
    FW = _load("gbp_fw", "step_fw_k36why.py")
    m1, _c, d = FW.N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    return FW, m1, d


def one(FW, d, ts, side):
    T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1
    x = FW.one(d, ts, side); o, V = FW.N.turned(d, T, sg); g = o["again"]; rp = o["rp"]; e1 = d.end["H1"]
    out = dict(turn=x["turn"], why=x["why"], kind=x["kind"], lo=x["lo"], hi=x["hi"], tf=x["tf"], stops=[], brk="", kr="", again=g is not None)
    if rp is None: return out
    v = rp["v6"]
    brk = g["t"] if g is not None else v["brk_t"]; kr = g["kr"] if g is not None else v["kr"]
    at = [z["at"] for z in V if z["ok"]]
    if g is not None: assert at == list(g["stops"]), ("止まった足が合わない", at, g["stops"])
    out.update(stops=[str(e1[j])[:16] for j in at], brk="" if brk is None else str(brk)[:16], kr="" if kr is None else str(e1[kr])[:16], by=v.get("by", ""))
    return out


def calc():
    FW, _m1, d = data(); got = pick(); B = rd("step_dw7_main.csv.gz").set_index("id"); X = rd("step_gb2_cols.csv.gz").set_index("id")
    old_t = rd("step_fw_k36why.csv.gz").set_index("id")
    ids = [i for v in got.values() for i in v]; R = {}
    for i in ids: R[i] = dict(old=one(FW, d, B.at[i, "入る時刻_utc"][:16], B.at[i, "向き"]))
    G2 = _load("gbp_gb2", "step_gb2.py"); calls = G2.k36_wrap(SimpleNamespace(K=FW.K, N=FW.N))
    for i in ids:
        n = R[i]["new"] = one(FW, d, B.at[i, "入る時刻_utc"][:16], B.at[i, "向き"]); o = R[i]["old"]; r = X.loc[i]
        print(i, "前", o["turn"], o["tf"], o["lo"], o["hi"], o["stops"], o["brk"], o["kr"], "|", o["why"])
        print(i, "新", n["turn"], n["tf"], n["lo"], n["hi"], n["stops"], n["brk"], n["kr"], "|", n["why"], flush=True)
        assert o["turn"] == r.K36_前 == old_t.at[i, "K36_turn"] and n["turn"] == r.K36_新, ("表と答えが違う", i, o["turn"], n["turn"], r.K36_前, r.K36_新)
        assert (n["lo"] is None and r.K36_帯の下端 == "") or (f"{n['lo']:.3f}" == r.K36_帯の下端 and f"{n['hi']:.3f}" == r.K36_帯の上端 and n["tf"] == r.K36_帯の足), ("表と帯が違う", i)
        if n["turn"] == OK: assert n["brk"] == r.K36_抜けた時刻, ("抜けた時刻が違う", i, n["brk"], r.K36_抜けた時刻)
    assert calls[0] > 0
    W.mkdir(parents=True, exist_ok=True); CACHE.write_bytes(pickle.dumps(R))


def bars(d, mt, m1, tf, T, count):
    n = d.n_at(tf, T); end = np.asarray(d.end[tf], "datetime64[ns]"); a = max(0, n - count)
    arr = [np.array(x[a:n], float) for x in d.arr[tf]]; e = end[a:n]; assert e[-1] <= T
    i0 = int(np.searchsorted(mt, end[n - 1], "left")); i1 = int(np.searchsorted(mt, T, "left")); part = i1 > i0
    if part:
        z = m1.iloc[i0:i1]
        arr = [np.append(x, v)[-count:] for x, v in zip(arr, (float(z.BidOpen.iloc[0]), float(z.BidHigh.max()), float(z.BidLow.min()), float(z.BidClose.iloc[-1])))]
        e = np.append(e, T)[-count:]
    return (*arr, e, part)


def atr1(d, T):
    return float(T3.N.read.atr_i(d, "H1", d.n_at("H1", T) - 1 - d.off.get("H1", 0)))


def scene(d, i, r, m):
    T_s = m["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); sg = 1 if m["向き"] == "買い" else -1; E = float(m["入る値段"])
    up = r["new"]["turn"] == OK
    main = r["new"] if up else r["old"]          # 絵の主役の帯: ×→○ は新しい帯、○→× は前に ○ と数えていた帯
    oth = r["old"] if up else r["new"]
    tf = main["tf"]; end = np.asarray(d.end[tf], "datetime64[ns]"); n = d.n_at(tf, T)
    times = [np.datetime64(t, "ns") for t in main["stops"] + [main["brk"], main["kr"]] if t]
    need = n - int(np.searchsorted(end, min(times), "left")) + 8
    count = min(700, max(120, need))
    return dict(id=i, m=m, T=T, sg=sg, E=E, up=up, main=main, oth=oth, tf=tf, count=count,
                edge=max(main["lo"] - E, E - main["hi"], 0.0), A1=atr1(d, T))


C_MAIN, C_OTH = "#6a1b9a", "#e67e22"


def wrap(s, w):
    """T3.wrap と同じ折り返し。日付・時刻は途中で切らない。"""
    out = []
    for part in s.split("\n"):
        line, used = "", 0.0
        for t in T3.re.findall(r"\d+(?:[-:.]\d+)*(?:本分|本|pips|回|個|倍)?|[A-Za-z]+|.", part):
            wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
            if used + wd > w and line and t not in "。、)」→": out.append(line); line, used = "", 0.0
            line += t; used += wd
        out.append(line)
    return "\n".join(out)


T3.wrap = wrap


def idx(e, t):
    return int(np.searchsorted(e, np.datetime64(t, "ns"), "left"))


def same_band(a, b):
    return a["lo"] is not None and b["lo"] is not None and abs(a["lo"] - b["lo"]) < 5e-4 and abs(a["hi"] - b["hi"]) < 5e-4


def panel(d, mt, m1, ax, S, whole=False):
    """whole=False は帯の足 120 本。True は止まった回が全部入る本数(120 本に入らない場面だけ下に足す)。"""
    m, T, sg, E, M, O, tf = S["m"], S["T"], S["sg"], S["E"], S["main"], S["oth"], S["tf"]
    o, h, l, c, e, part = bars(d, mt, m1, tf, T, S["count"] if whole else 120); n = len(c)
    candles(ax, o, h, l, c, part)
    lo, hi = M["lo"], M["hi"]
    show_o = (not S["up"]) and O["lo"] is not None and not same_band(M, O)
    vals = [float(l.min()), float(h.max()), E, lo, hi] + ([O["lo"], O["hi"]] if show_o else [])
    y0, y1 = min(vals), max(vals); pad = .05 * (y1 - y0); y0 -= 2.5 * pad; y1 += 4.5 * pad
    ax.set_xlim(-1, n + 3.5); ax.set_ylim(y0, y1)
    ax.axhspan(lo, hi, color=C_MAIN, alpha=.18, lw=0)
    for v in (lo, hi): ax.axhline(v, color=C_MAIN, lw=.9)
    ax.axhline(E, color="black", lw=.9, ls="--")
    name = "役割が変わった帯" if S["up"] else "前に○と数えた帯"
    labels = [(E, f"{PG.entry_label(sg, E, float(m['損切り']), float(m['利確']))} {E:.3f}", "black"),
              ((lo + hi) / 2, f"{name}\n{lo:.3f}〜{hi:.3f}", C_MAIN)]
    if show_o:
        ax.axhspan(O["lo"], O["hi"], color=C_OTH, alpha=.13, lw=0)
        for v in (O["lo"], O["hi"]): ax.axhline(v, color=C_OTH, lw=1.0, ls="-.")
        labels.append(((O["lo"] + O["hi"]) / 2, f"今の数え方が見る帯\n{O['lo']:.3f}〜{O['hi']:.3f}", "#a04000"))
    if S["edge"] > 0:
        edge = hi if E > hi else lo
        ax.plot([n + 1.4, n + 1.4], [E, edge], color="#b71c1c", lw=1.4, marker="_", ms=9, mew=1.4)
        labels.append(((E + edge) / 2 + 1e-6, f"帯の端まで {100 * S['edge']:.1f}pips", "#b71c1c"))
    else:
        labels.append((E - 1e-6, "入る値段は帯の中(端まで 0pips)", "#b71c1c"))
    # 止まった所(1時間足の先)を丸
    _o1, h1, l1, _c1 = d.arr["H1"]; e1 = np.asarray(d.end["H1"], "datetime64[ns]"); left = 0
    off = .022 * (y1 - y0); prev, tier = -99, 0
    for k, t in enumerate(M["stops"], 1):
        p = idx(e, t)
        if np.datetime64(t, "ns") <= e[0] - np.timedelta64(1 if tf == "H1" else 4, "h"): left += 1; continue
        j = idx(e1, t); v = float(h1[j] if sg > 0 else l1[j])
        ax.plot([p], [v], "o", ms=9, mfc="none", mec="#1b5e20", mew=1.6, zorder=6)
        tier = tier + 1 if p - prev < n / 45 else 0; prev = p; up_ = 7 + 9 * tier
        ax.annotate(str(k), (p, v), xytext=(0, up_ if sg > 0 else -up_), textcoords="offset points", ha="center", va="bottom" if sg > 0 else "top", fontsize=7.5, color="#1b5e20")
    assert not (whole and left), ("止まった所が絵の外", S["id"], left)
    if left: ax.text(.01, .975, ("丸 1" if left == 1 else f"丸 1〜{left}") + " は絵の左より前(下の長い絵に描いた)", transform=ax.transAxes, va="top", fontsize=7.5, color="#1b5e20", bbox=dict(fc="white", ec="#1b5e20", lw=.5, pad=1.5))
    # 力強く抜けた足・反対側から支えた足
    pb, pk = idx(e, M["brk"]), idx(e, M["kr"])
    lowest = lambda p: float(l[p] if sg > 0 else h[p])
    for p, shape, col, lab, depth in ((pb, "^" if sg > 0 else "v", "#b71c1c", "抜け", 1.2), (pk, "s", "#5d4037", "戻って支え" if sg > 0 else "戻って抵抗", 4.2 if abs(pk - pb) < max(6, n // 25) else 1.2)):
        if np.datetime64(M["brk" if lab == "抜け" else "kr"], "ns") <= e[0] - np.timedelta64(1 if tf == "H1" else 4, "h"): continue
        y = lowest(p) - sg * off * depth
        ax.plot([p], [y], shape, ms=8, color=col, zorder=6)
        if not whole: ax.annotate(lab, (p, y), xytext=(0, -6 if sg > 0 else 6), textcoords="offset points", ha="center", va="top" if sg > 0 else "bottom", fontsize=7.5, color=col)
    xticks(ax, e, max(1, n // 8))
    side_labels(ax, labels)
    if whole:
        ax.set_title(f"上と同じ帯の長い絵({TFJ[tf]} {n}本)。丸の番号は右の時刻と同じ。", fontsize=8, loc="left"); return
    gate = PG.headline(sg, E, float(m["損切り"]), float(m["利確"]))
    ax.set_title(f"{S['id']}  {m['向き']}  入る {jst(T)}(日本時間)  {TFJ[tf]}120本   {gate}" + ("   右端の薄い足=作りかけ" if part else ""), fontsize=9, loc="left")


def when(t):
    return jst(np.datetime64(t, "ns"))


def words(S):
    M, O, up, sg = S["main"], S["oth"], S["up"], S["sg"]
    old, new = ("×", "○") if up else ("○", "×")
    now_side = "支え" if sg > 0 else "抵抗"; was = "抵抗" if sg > 0 else "支え"
    body = [(f"答え {old} → {new}", 15, "#b71c1c")]
    head = "今の数え方(4時間足の山谷を600本見る)で○の帯" if up else "前の数え方(4時間足の山谷は60本)で○と数えた帯"
    body.append((f"{head}\n{TFJ[M['tf']]}の帯 {M['lo']:.3f}〜{M['hi']:.3f}(幅 {100 * (M['hi'] - M['lo']):.1f}pips)", 9, C_MAIN))
    body.append((f"止まった所(丸) {len(M['stops'])}回(2回以上が要る)\n" + "\n".join(f"  {k}. {when(t)}" for k, t in enumerate(M["stops"], 1))
                 + f"\n力強く抜けた {when(M['brk'])}" + ("(抜け返された後のやり直し)" if M["again"] else "")
                 + f"\n戻って{now_side}になった足 {when(M['kr'])}\n前は{was} → 今は{now_side}", 8.5, "#263238"))
    e = 100 * S["edge"]
    body.append((f"入る値段は帯の端まで {e:.1f}pips" + ("(帯の中)" if e == 0 else f" = 1時間足の普段の値幅({100 * S['A1']:.1f}pips)の {S['edge'] / S['A1']:.2f}本分"), 8.5, "black"))
    if up:
        body.append(("前が×だった理由: " + O["why"], 9, "#4a148c"))
    else:
        if O["lo"] is None: extra = "今の数え方では、調べる帯がこの帯ではなくなった。"
        elif same_band(M, O): extra = "帯は同じ。"
        else:
            over = O["lo"] <= M["hi"] and O["hi"] >= M["lo"]
            extra = (f"4時間足を600本見ると、調べる帯が{'前の帯と重なる' if over else '別の'}帯(橙)に替わる。前の帯そのものは数えない。")
        body.append(("外れた理由: " + extra, 9, "#4a148c"))
        body.append(("橙の帯の判定: " + O["why"], 9, "#a04000"))
    return body


def save_png(fig):
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
    while len(data) > 300000 and q >= 32:
        t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
    sc = .92
    while len(data) > 300000:
        im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS); t = io.BytesIO(); im.quantize(48).save(t, "PNG", optimize=True); data = t.getvalue(); sc -= .05
    return data


def sheet(scenes, head, panel_fn, words_fn, unit=4.4):
    hs = [unit * (1.65 if S.get("count", 0) > 120 else 1) for S in scenes]; H = sum(hs) + 1.2
    fig = plt.figure(figsize=(15, H), dpi=88)
    g = fig.add_gridspec(len(scenes), 3, height_ratios=hs, width_ratios=[2.0, .4, 1], left=.045, right=.985, top=1 - 1.0 / H, bottom=.4 / H, hspace=.28, wspace=.02)
    for k, S in enumerate(scenes):
        if S.get("count", 0) > 120:
            sub = g[k, 0].subgridspec(2, 1, height_ratios=[1.6, 1], hspace=.24)
            panel_fn(fig.add_subplot(sub[0]), S); panel_fn(fig.add_subplot(sub[1]), S, True)
        else: panel_fn(fig.add_subplot(g[k, 0]), S)
        text(fig.add_subplot(g[k, 2]), words_fn(S))
    fig.text(.045, 1 - .22 / H, head, fontsize=12, va="top")
    return save_png(fig)


def put(out, name, data, docs):
    out.mkdir(parents=True, exist_ok=True); p = out / f"{name}.png"; v = 1
    while docs and p.exists(): v += 1; p = out / f"{name}_v{v}.png"
    p.write_bytes(data); print(p, len(data), flush=True)


def draw(dest):
    _FW, m1, d = data(); mt = np.asarray(m1.t, "datetime64[ns]"); got = pick(write=False); R = pickle.loads(CACHE.read_bytes())
    B = rd("step_dw7_main.csv.gz").set_index("id")
    out = ROOT / "docs/research/v7_scenes/step_gb2" if dest == "docs" else Path(dest)
    for key, name in (((OK, NG), "K36_maru_batsu"), ((NG, OK), "K36_batsu_maru")):
        scenes = [scene(d, i, R[i], B.loc[i]) for i in got[key]]
        head = f"K36  2度以上止まった水平の帯を力強く抜け、反対側から支えているか。替わり方 {key[0]} → {key[1]}。実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。"
        put(out, name, sheet(scenes, head, lambda ax, S, whole=False: panel(d, mt, m1, ax, S, whole), words), dest == "docs")


def raw_m1():
    F = []
    for p in sorted((ROOT / "data/ohlc/fxcm_m1").glob("USDJPY_m1_202[1234]*.csv.gz")):
        x = pd.read_csv(p, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); F.append(x[x.t < "2024-02-01"])
    return pd.concat(F).drop_duplicates("t").sort_values("t").reset_index(drop=True)


def raw_bar(q, mt, start, end):
    i, j = np.searchsorted(mt, np.datetime64(start, "ns"), "left"), np.searchsorted(mt, np.datetime64(end, "ns"), "left"); z = q.iloc[i:j]
    return None if not len(z) else (float(z.BidOpen.iloc[0]), float(z.BidHigh.max()), float(z.BidLow.min()), float(z.BidClose.iloc[-1]), j - i)


def check():
    """表と生の1分足から別に計算して照らす。足の区切りは読み込み部品の終わりの時刻だけ使う。"""
    _FW, _m, d = data(); q = raw_m1(); mt = np.asarray(q.t, "datetime64[ns]"); R = pickle.loads(CACHE.read_bytes()); got = pick(write=False)
    X = rd("step_gb2_cols.csv.gz").set_index("id"); B = rd("step_dw7_main.csv.gz").set_index("id"); bad = []
    def bar(tf, t):
        e = np.asarray(d.end[tf], "datetime64[ns]"); j = int(np.searchsorted(e, np.datetime64(t, "ns"), "left"))
        length = np.timedelta64({"M5": 5, "H1": 60, "H4": 240}[tf], "m")
        return raw_bar(q, mt, e[j] - length, e[j])
    for (old, new), ids in got.items():
        for i in ids:
            up = new == OK; M = R[i]["new" if up else "old"]; T = np.datetime64(B.at[i, "入る時刻_utc"][:16], "ns"); sg = 1 if B.at[i, "向き"] == "買い" else -1
            E = float(B.at[i, "入る値段"]); lo, hi = M["lo"], M["hi"]
            if up:
                if (f"{lo:.3f}", f"{hi:.3f}") != (X.at[i, "K36_帯の下端"], X.at[i, "K36_帯の上端"]): bad.append((i, "帯の端が表と違う"))
            j = np.searchsorted(mt, T, "left"); last = float(q.BidClose.iloc[j - 1])
            for t in M["stops"] + [M["brk"], M["kr"]]:
                if np.datetime64(t, "ns") > T: bad.append((i, "入る時刻より後", t))
            tips = []
            for t in M["stops"]:
                _o, h, l, _c, _n = bar("H1", t); tip = h if sg > 0 else l; tips.append(round(tip, 3))
                if not (h >= lo - .03 - 1e-6 and l <= hi + .03 + 1e-6): bad.append((i, "止まった足が帯に触れていない", t, h, l))
            # 抜けた足の終値が帯の先の外(5分足か1時間足)
            out = []
            for tf in ("M5", "H1"):
                e = np.asarray(d.end[tf], "datetime64[ns]"); k = int(np.searchsorted(e, np.datetime64(M["brk"], "ns"), "left"))
                if e[k] != np.datetime64(M["brk"], "ns"): continue
                b = bar(tf, M["brk"]); out.append((tf, round(100 * sg * (b[3] - (hi if sg > 0 else lo)), 1), round(100 * sg * (b[3] - b[0]), 1)))
            if not any(x[1] > 0 for x in out): bad.append((i, "抜けた足の終値が帯の外でない", out))
            k = bar("H1", M["kr"]); wick = k[2] if sg > 0 else k[1]
            edge = max(lo - E, E - hi, 0.0)
            A1 = atr1(d, T)
            print(i, f"{old}→{new}", "帯", f"{lo:.3f}", f"{hi:.3f}", "入る", E, "直前の1分足の終値", last, "端まで", round(100 * edge, 1), "pips", "H1の幅", round(100 * A1, 1),
                  "止まった足の先", tips, "抜けの終値−帯の端pips/足の体", out, "支えの足 安値高値", k[2], k[1], "終値", k[3], "帯まで", round(100 * sg * (wick - (hi if sg > 0 else lo)), 1), flush=True)
    # 作りかけの足
    for (old, new), ids in got.items():
        for i in ids:
            S = scene(d, i, R[i], B.loc[i]); T = S["T"]; tf = S["tf"]; e = np.asarray(d.end[tf], "datetime64[ns]"); n = d.n_at(tf, T)
            p = raw_bar(q, mt, e[n - 1], T); a = raw_bar(q, mt, e[n - 1] - np.timedelta64(1 if tf == "H1" else 4, "h"), e[n - 1])
            arr = [float(d.arr[tf][k][n - 1]) for k in range(4)]
            if a and max(abs(x - y) for x, y in zip(a[:4], arr)) > 2e-3: bad.append((i, "閉じた最後の足が1分足と違う", a[:4], arr))
            print(i, "最後の閉じた足", str(e[n - 1])[:16], "作りかけ", None if p is None else p[:4])
    print("違い", len(bad), bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "calc": calc()
    elif a[0] == "draw": draw(a[1])
    elif a[0] == "check": check()
