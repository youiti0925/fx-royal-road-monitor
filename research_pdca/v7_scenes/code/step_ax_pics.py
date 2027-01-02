"""実験。観測専用 / READY通知不可 / 売買未使用。手順AX(D23の続き): まだ開いていない20場面に、利確の線の案 t_near を描くだけ。利確の決まりは変えない。勝ち負けは数えない。
t_near(AI の仮。手順AWの12枚を見た後に作った案)= 「まだ越えられていない1時間足の山谷(t_h1_alive)」と「1円のキリ番」のうち、今の値段の先にある近い方。今の値段・山谷の決め方は手順AV のまま。
場面: 直す前のプログラムが見つけた131回(stops_131.csv)の 2022-09-01〜2023-02-28 から、手順AWのB001〜B012・手順AVの6場面の時刻の前後24時間(ちょうどを含む)を除き、id順の中から RandomState(2301) で20回(足りなければ取れた数)。
縦の幅(AI の仮): 日足以外はローソク足の幅。線がその外へ足の幅の3割までなら広げて入れ、もっと外なら端に字で書く。pips は入る値段から。倍率=利確pips÷損切りpips。
python -B step_ax_pics.py DIR C001 ...  |  python -B step_ax_pics.py DIR list   (表は毎回全部を書き直す)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate                                          # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AW = _load("v7stepaxw", HERE / "code/step_aw_pics.py")
AV, T_, G, np, pd, TAB, plt, JST, jst, PANELS = AW.AV, AW.T_, AW.G, AW.np, AW.pd, AW.TAB, AW.plt, AW.JST, AW.jst, AW.PANELS
OUT = ROOT / "docs/research/v7_scenes/step_ax"
DAY = np.timedelta64(24, "h")


def scenes():
    X = G.read_tab(ROOT / "research_pdca/v7_stops/tables/stops_131.csv")
    X = X[(X.T_utc >= AW.FROM) & (X.T_utc < AW.TO)].sort_values("id").reset_index(drop=True)
    R = pd.concat([G.read_tab(TAB / f"step_av_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    K = G.read_tab(TAB / "step_ar_key.csv")
    ex = [np.datetime64(t, "ns") for t in X[X.id.isin(AW.IDS)].T_utc]
    for i in (1, 10, 58, 74, 80, 97):
        k = K.iloc[i - 1]; q = R[(R.id == k.id) & (R.src == k.source)]; assert len(q) == 1
        ex.append(np.datetime64(q.time_utc.iat[0], "ns"))
    assert len(ex) == 18
    ok = [all(abs(np.datetime64(t, "ns") - e) > DAY for e in ex) for t in X.T_utc]
    pool = X[ok].reset_index(drop=True)
    pick = np.random.RandomState(2301).choice(len(pool), min(20, len(pool)), replace=False)
    S = pool.iloc[pick].sort_values(["T_utc", "id"]).reset_index(drop=True)
    for k in ("entry", "stop", "tp1"): S[k] = S[k].astype(float)
    S["name"] = [f"C{i + 1:03d}" for i in range(len(S))]
    return S, len(X), len(pool)


def row_of(d, q):
    T = np.datetime64(q.T_utc, "ns"); sg = 1 if q.side == "買い" else -1
    new = T_.cols(d, T, sg); assert new == T_.cols(T_.cut(d, T), T, sg)
    now = T_.now_price(d, T)
    yen = float(np.floor(now + T_.EPS) + 1 if sg > 0 else np.ceil(now - T_.EPS) - 1)
    al = new["t_h1_alive_px"]
    near, src = (al, "1時間足の山谷") if al != "" and sg * al <= sg * yen else (yen, "1円のキリ番")
    pips = lambda px: "" if px == "" else round(100 * sg * (px - q.entry), 1)
    _, risk, g0, r0 = picture_gate.check(sg, q.entry, q.stop, q.tp1); _, _, g1, r1 = picture_gate.check(sg, q.entry, q.stop, near)
    R = dict(name=q["name"], id=q.id, time_utc=str(T)[:19].replace("T", " "), time_jst=str(T + JST)[:16].replace("T", " "), side=q.side, entry=q.entry, stop=q.stop, stop_pips=risk,
             tp_now_px=q.tp1, tp_now_name=q.tp1_name, tp_now_pips=g0, tp_now_rr=round(r0, 2), t_near_px=near, t_near_src=src, t_near_pips=g1, t_near_rr=round(r1, 2),
             t_h1_alive_px=al, t_h1_alive_pips=pips(al), yen_px=yen, yen_pips=pips(yen), t_h4_px=new["t_h4_px"], t_h4_pips=pips(new["t_h4_px"]),
             t_d1_px=new["t_d1_px"], t_d1_pips=pips(new["t_d1_px"]), K57_tp_now=q.K57)
    return T, sg, now, new, R


def draw(d, folder, q):
    from PIL import Image
    T, sg, now, new, R = row_of(d, q)
    piv = dict(t_h4=T_.candidate(d, T, sg, "t_h4"), t_near=T_.candidate(d, T, sg, "t_h1_alive") if R["t_near_src"] == "1時間足の山谷" else None)
    L = [("今の利確", q.tp1, R["tp_now_pips"], "#e00000", "-", 1.4, .30), ("t_near", R["t_near_px"], R["t_near_pips"], "#1546d0", "-", 3.4, .16)]
    if R["t_h4_px"] != "": L.append(("t_h4", R["t_h4_px"], R["t_h4_pips"], "#a000c0", "-.", 1.8, .02))
    fig = plt.figure(figsize=(20, 27)); H = .19
    for row, (tf, count, ja) in enumerate(PANELS):
        a_ = fig.add_axes([.045, .730 - row * .208, .93, H])
        if tf == "D":
            nD = d.n_at("D", T); o, h, l, c = (v[:nD] for v in d.arr["D"]); e = d.end["D"][:nD]
        else:
            o, h, l, c, e = G.bars(d, tf, T)
        n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
        lo, hi = min(float(l[a:n].min()), now, q.entry), max(float(h[a:n].max()), now, q.entry); span = hi - lo
        reach = [v[1] for v in L if tf == "D" or lo - .3 * span <= v[1] <= hi + .3 * span]
        y0, y1 = min([lo] + reach), max([hi] + reach); pad = .08 * (y1 - y0); a_.set_ylim(y0 - pad, y1 + pad); a_.set_xlim(-2, w * 1.16)
        out_n = {True: 0, False: 0}
        for nm, px, pips, col, ls, lw, xpos in L:
            text = f"{nm} {pips}pips" + (f"({R['t_near_src']})" if nm == "t_near" else "")
            if not (y0 - pad <= px <= y1 + pad):                                   # 枠の外
                up = px > y1; k = out_n[up]; out_n[up] += 1
                a_.text(.02 + .25 * k, .97 if up else .03, f"{'↑' if up else '↓'} {text}", transform=a_.transAxes, color=col, fontsize=14, va="top" if up else "bottom", zorder=13, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec=col, lw=1.2))
                continue
            a_.axhline(px, color=col, ls=ls, lw=lw, zorder=6 if nm == "今の利確" else 4)
            if nm == "今の利確":
                a_.text(w * 1.01, px, text, color=col, fontsize=13, va="bottom" if px > q.entry else "top", zorder=13, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec=col, lw=1.2))
            else:
                a_.text(w * xpos, px, text, color=col, fontsize=13, va="bottom", zorder=12, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            x = piv.get(nm)
            if x:
                t = d.end[x["tf"]][x["q"]]; t0 = d.end[x["tf"]][x["q"] - 1]
                j = [i for i in range(a, n) if e[i] == t] if tf == x["tf"] else ([i for i in range(a, n) if t0 < e[i] <= t] if e[a] <= t0 else [])
                if j:
                    i = max(j, key=lambda i: h[i]) if sg > 0 else min(j, key=lambda i: l[i])
                    a_.plot(i - a, px, marker="v" if sg > 0 else "^", ms=14, mfc="none", mec=col, mew=2, ls="none", zorder=12)
        a_.axhline(q.entry, color="black", lw=1.0, zorder=6)
        a_.text(w * 1.01, q.entry, f"{picture_gate.entry_label(sg, q.entry, q.stop, R['t_near_px']).split('(')[0]} {q.entry:.3f}", color="black", fontsize=12, va="top" if q.tp1 > q.entry else "bottom", zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.8))
        a_.plot(n - 1 - a, now, "o", ms=7, color="black", zorder=10)
        step = max(1, w // 8); a_.set_xticks(range(0, w, step))
        a_.set_xticklabels([str(e[a + i] + JST)[:10] if tf == "D" else jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{ja}足 {w}本(日本時間)", loc="left", fontsize=13)
    head = picture_gate.headline(sg, q.entry, q.stop, R["t_near_px"])
    fig.text(.02, .988, f"今の利確 {R['tp_now_rr']:.1f}倍 / t_near {R['t_near_rr']:.1f}倍(損切り {R['stop_pips']}pips に対して)", fontsize=20, color="black")
    fig.text(.02, .974, f"t_near で見ると: {head}", fontsize=16, color="#d00000" if head.startswith("見送り") else "black")
    fig.text(.02, .961, f"{R['name']}({q.id})  手順AX  {q.side}  {R['time_jst']}(日本時間)  直す前のプログラムが見つけた場面。案の記録だけ(利確の決まりは変えていない)。倍率が合格でも「入ってよい」ではない", fontsize=14, color="#b00")
    up = "高値" if sg > 0 else "安値"
    rows = [("#e00000", f"今の利確 {q.tp1:.3f}  {R['tp_now_pips']}pips(表の名前={q.tp1_name})"),
            ("#1546d0", f"t_near {R['t_near_px']:.3f}  {R['t_near_pips']}pips = {R['t_near_src']}。比べた2つ: t_h1_alive " + ("候補なし" if R["t_h1_alive_px"] == "" else f"{R['t_h1_alive_px']:.3f}({R['t_h1_alive_pips']}pips)") + f" / 1円のキリ番 {R['yen_px']:.3f}({R['yen_pips']}pips)"),
            ("#a000c0", "t_h4(4時間足・まだ越えられていない): " + ("候補なし" if R["t_h4_px"] == "" else f"{R['t_h4_px']:.3f}  {R['t_h4_pips']}pips")),
            ("#b05800", "t_d1(日足・まだ越えられていない。線は描かない): " + ("候補なし" if R["t_d1_px"] == "" else f"{R['t_d1_px']:.3f}  {R['t_d1_pips']}pips")),
            ("black", f"黒の線=入る値段、●=今の値段、△▽=線を作った{up}の足。pips は入る値段から。")]
    for k, (col, tx) in enumerate(rows): fig.text(.02, .078 - k * .014, tx, fontsize=14, color=col)
    p = OUT / f"{R['name']}.png"; fig.savefig(folder / f"{R['name']}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{R['name']}_t.png").convert("RGB").quantize(96).save(p, optimize=True)
    print(R["name"], q.id, R["time_jst"], q.side, "今", R["tp_now_rr"], "near", R["t_near_rr"], R["t_near_src"], R["t_near_pips"], "h4", R["t_h4_pips"], p.stat().st_size)


if __name__ == "__main__":
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    S, n_all, n_pool = scenes(); d = T_.load()
    rows = [row_of(d, q)[4] for _, q in S.iterrows()]
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順AX: 利確の線の案 t_near(AI の仮)の記録。直す前のプログラムが見つけた場面。期間内 {n_all} 回→除いた後 {n_pool} 回→抜いた {len(S)} 回。勝ち負けは計算していない。pips は入る値段から。\n"
    (TAB / "step_ax_candidates.csv").write_text(head + pd.DataFrame(rows).to_csv(index=False))
    print("期間内", n_all, "除いた後", n_pool, "抜いた", len(S))
    for _, q in S.iterrows():
        if q["name"] in sys.argv[2:]: draw(d, folder, q)
