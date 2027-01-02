"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX3: 担当の項目(K29 K30 K40 K41 K44 K45 K47〜K50 K52〜K54 K56 K57)の○×を目で確かめる絵。
1枚=1場面。左=入る時刻までの足と根拠の印、右=項目ごとの ○×・測った数・決まり。勝ち負け・後の足は出さない。最後の20は使わない。
読む表は tables/step_cm_trades.csv.gz(中の数える表は step_cm_merge.py の SPEC で差し替わる)。
python -B step_cx3_pics.py pick            くじで場面を選ぶ -> tables/step_cx3_pick.csv, step_cx3_cover.csv
python -B step_cx3_pics.py draw [id ...]   描く(id が無ければ選んだ全部)"""
import functools
import importlib.util
import re
import sys
import unicodedata
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cx3"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


RS = _load("cx3rs", HERE / "code/step_ct_reasons.py")
MI = _load("cx3mi", HERE.parent / "missing_items/code/items.py")
P, MG = RS.P, RS.MG
picture_gate, plt, np, pd, read = P.picture_gate, P.plt, P.np, P.pd, P.read
ITEMS = "K29 K30 K40 K41 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57".split()
SEED, NEED = 20270117, 3
OK, NG = "○", "×"
RULE = dict(
    K29="A=戻りの帯(50〜61.8%)が今の値段から1時間足ATR1本以内、B=首(はっきりした形)か型の線、C=役割が変わった帯が近い。3つそろえば○",
    K30="根拠の軸(型・役割の帯)と「戻り50%に届いた」の数が2個以上で○",
    K40="上の足の帯(4時間の戻りの帯・4時間の線・日足の山谷)に重なる、入る向きの反転の足があれば○",
    K41="確認の足に名前(ピン・包み・大陽線など)が付けば○",
    K44="指標の関数を止めて探し直しても、同じ線・同じ足で出れば○(指標だけで入っていない)",
    K45="相場の状態で読み方を変える。トレンド=平均線(順張り)とMACD3点中2点以上が味方で○。レンジはRSI・バンド。スクイーズは「まだ」",
    K47="8項目を全部埋めて記録すれば○(合否ではない)",
    K48="8項目に×が1つも無く、まだ見られない項目も無ければ○",
    K49="ダウ・線・平均線・オシレーター・値動きの5軸で○が3つ以上なら○",
    K50="問1・2・3・5・6 が全部○なら○(問4は記録だけ)",
    K52="入る前に損切りと利確の値段が両方決まっていれば○",
    K53="根拠が崩れる所より外か。線の型で物差しが違う(左の「数」に書く)",
    K54="固定の幅でなく、山谷の外に置いていれば○",
    K56="利確の幅が損切りの幅の2倍以上で○",
    K57="利確が目に見える目標(山谷・キリ番・上の足の線)なら○")


def table():
    return MG.rd("step_cm_trades.csv.gz")


def pick():
    M = table(); ban = last20()
    C = M[(M["数える組"] == "主") & ~M.id.isin(ban)]
    C = C.iloc[np.random.RandomState(SEED).permutation(len(C))].reset_index(drop=True)
    need = {(k, a): min(NEED, int((C[k] == a).sum())) for k in ITEMS for a in (OK, NG)}
    have = {key: 0 for key in need}; got = []; n = {(k, a): int((C[k] == a).sum()) for k in ITEMS for a in (OK, NG)}
    A = [{(k, r[k]) for k in ITEMS if r[k] in (OK, NG)} for r in C[ITEMS].to_dict("records")]
    while True:
        gain = [0 if j in got else sum((1 + 20 / n[x]) for x in s if need[x] > have[x]) for j, s in enumerate(A)]      # 少ない答えを先に取る
        j = int(np.argmax(gain))
        if not gain[j]: break
        got.append(j)
        for x in A[j]: have[x] += 1
    for j in list(got[::-1]):      # 外しても足りる場面は外して、枚数を最小に寄せる(くじの順の貪欲。厳密な最小の証明ではない)
        if all(have[x] - 1 >= need[x] for x in A[j]):
            got.remove(j)
            for x in A[j]: have[x] -= 1
    pd.DataFrame(dict(no=range(1, len(got) + 1), id=C.id.values[got], 形=C["形"].values[got])).to_csv(TAB / "step_cx3_pick.csv", index=False)
    S = [dict(item=k, main_ok=int((M[M.数える組 == "主"][k] == OK).sum()), main_ng=int((M[M.数える組 == "主"][k] == NG).sum()), pic_ok=have[(k, OK)], pic_ng=have[(k, NG)],
              note="片方の答えしか無い" if not (need[(k, OK)] and need[(k, NG)]) else "3つに足りない" if have[(k, OK)] < NEED or have[(k, NG)] < NEED else "") for k in ITEMS]
    pd.DataFrame(S).to_csv(TAB / "step_cx3_cover.csv", index=False)
    print(pd.DataFrame(S).to_string(index=False)); print("場面", len(got), list(C.id.values[got]))


def last20():
    line = next(s for s in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if s.startswith("- 最後の 20"))
    out = set(re.findall(r"\b(?:BL\d{4}|[RX]\d{4})\b", line)); assert len(out) == 20
    return out


@functools.lru_cache(maxsize=None)
def setup():
    (MG.SCR / "be").mkdir(parents=True, exist_ok=True)
    m1, c = P.S.load(MG.SCR / "be"); d = read.prep(c); P.B.fast_dtw(str(MG.SCR / "be"))
    cat = lambda *f: pd.concat([MG.rd(x) for x in f]).set_index("id")
    ref = dict(bz=MG.rd("step_bz_check.csv.gz").set_index("id"), k29=MG.rd("step_bm3_k29.csv.gz").set_index("id"),
               ba=cat("step_ba_2y_extra.csv.gz", "step_ba_halfyear.csv.gz"), it=cat("items45_2y_extra.csv.gz", "items45_halfyear.csv.gz"))
    return m1, d, ref


def wrap(s, width):
    """全角を2、半角を1と数えて折る(右端で切れないように)。"""
    out, line, w = [], "", 0
    for ch in s:
        n = 2 if unicodedata.east_asian_width(ch) in "WFA" else 1
        if w + n > width: out.append(line); line, w = "", 0
        line += ch; w += n
    return out + [line]


@functools.lru_cache(maxsize=None)
def whys():
    """線の行の K47〜K50 の理由を、今の表の答えから作り直して取る(前の表の文は答えと合わないことがある)。答えが表と違えば止まる。"""
    M = table(); R = M.set_index("id", drop=False); ids = list(R.id[R["形"] != "c"])
    W = MG.recompute_all(R, ids, None)
    cols = [c for c in W.columns if c.startswith(("K47_", "K49_", "K50_")) and not c.endswith(("_why", "_lo", "_hi", "_reason")) and c in R.columns and not c.startswith("K47_リスク")]
    bad = {c: int((W.loc[ids, c].astype(str) != R.loc[ids, c]).sum()) for c in cols}
    assert len(cols) >= 19 and not any(bad.values()), {c: n for c, n in bad.items() if n}
    return W


def ma_text(d, v, sg):
    """K45(トレンド)と K49 の平均線: 終値が SMA20 の入る側、かつ SMA20 が3本前より入る向き(items.ma_side)。場面の時刻・場面の足。"""
    tf = v.get("tf"); x = P.B.C.bars(d, tf, np.datetime64(v["time_utc"], "ns")); I = MI.indicators(x); a = I["s20"]
    c, s1, s4, s11 = float(x.c.iat[-1]), float(a.iat[-1]), float(a.iat[-4]), float(a.iat[-11])
    return (f"{P.TFN[tf]}: 終値 {c:.3f} は SMA20 {s1:.3f} の{'上' if c > s1 else '下'}。傾き=3本前 {s4:.3f} → 今 {s1:.3f}({100 * (s1 - s4):+.1f}pips)。"
            f"参考 10本前との差 {100 * (s1 - s11):+.1f}pips。決まり: 終値が入る側 かつ 3本前との差が入る向き(0より大きければ向きあり)。K45 がこれを使うのは状態=トレンドの時だけ")


def k30_text(i, v, ref):
    z = ref["it"].at[i, "K30_why"]; get = lambda k: re.search(rf"根拠{k}=([^\s。)]+)", z)[1]
    return (f"戻り(50%到達)={v.get('k31C_reach50_fix') or '-'}(戻り{v.get('k31C_depth_fix') or '-'}) / 型(首か型の抜け)={get('B')} / 役割が変わった線={get('C')}"
            f" → {v.get('k30C_n') or '-'}個(水平の線はこの数に入らない)")


def k29_text(i, ref):
    z = ref["bz"].loc[i]; n, an, cn = int(z.K29_now_n), int(z.K29_now_Anear), int(z.K29_now_Cnear); a = z.K29_A_near or NG
    ok = a == OK and n - an - cn == 1 and cn == 1; why = ref["k29"].at[i, "why"]
    return (f"戻り(A 帯が近い)={a} 帯{z.K29_A_lo or '無し'}〜{z.K29_A_hi} / 型(B 首か型の線)={OK if n - an - cn == 1 else NG} / 役割(C 帯が近い)={OK if cn else NG}"
            + (f" / 注: {why}" if ok and "首が" in why else ""))


def k53_text(row, ref, i):
    """表の K53 と同じ式(step_cv_build.k53_rule / rep_type 2 は使った山谷)。"""
    z = ref["ba"].loc[i]; sg = 1 if row["向き"] == "買い" else -1; st = float(row["損切り"]); ln = float(z.line_now); need = .5 * float(z.atr_m5_pips)
    out = 100 * sg * (ln - st); where = "下" if sg > 0 else "上"
    if z.rep_type == "1": return f"物差し=線。損切り {st} は線 {ln:.3f} の{where}へ {out:.1f}pips。必要 {need:.1f}pips(5分足ATRの半分)以上"
    if z.rep_type == "4": return f"物差し=線。損切り {st} は線 {ln:.3f} の{where}へ {out:.1f}pips。0より大きければ○"
    px = float(row["K54_swing_px"]) if z.rep_type == "2" else float(z.k53_right_px)
    name = "使った5分足の山谷" if z.rep_type == "2" else "型の右の山谷"
    return f"物差し={name} {px:.3f}。損切り {st} はその{where}へ {100 * sg * (px - st):.1f}pips。0より大きければ○"


def jst(t, row):
    for k in t:      # 表の時刻はUTC。絵は日本時間にそろえる。K53の表が来る前の書き置きは今の答えに直す
        x = str(t[k]).replace("K53の表がまだ来ていない", f"K53の答え={row['K53']}")
        t[k] = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?", lambda m: str(np.datetime64(m[0], "m") + P.JST)[5:].replace("T", " "), x)
    return t


def texts(i, row, v, e, q, ref, d, sg):
    """項目 -> 測った数(元の表の値)。"""
    g = lambda k, d="-": v.get(k) or d
    CKR = MG.ck_reasons()
    if CKR:      # 入る時刻の数が出ていれば、文は全部そこから。場面の時刻の文は混ぜない
        t = {}
        for k in ITEMS:
            a, n = CKR.get((i, k), ("", ""))
            t[k] = n or "CK の表に数が無い"
            if a != row[k]: t[k] += f" (注: この数は CK の答え {a or '無し'} の時の物。表の答えは {row[k]})"
        return jst(t, row)
    t = {}
    t["K29"] = k29_text(i, ref) if i in ref["bz"].index else g("K29_why", "三角の行: 元の表に内訳の文が無い")
    t["K30"] = k30_text(i, v, ref) if i in ref["it"].index else q["K30"]
    t["K40"] = re.sub(r"^.*?を見た(K24の線の帯とは別)。", "", q["K40"])
    t["K41"] = q["K41"]
    t["K44"] = g("K44_why", q["K44"])
    t["K45"] = g("K45_why", q["K45"]) + f" / MACD3点 ゼロの側{g('k45_macd_zero')} 交差{g('k45_macd_cross')} 棒{g('k45_macd_hist')}"
    C = MG.TB.C
    t["K47"] = q["K47"]
    t["K48"] = q["K48"]
    W = whys(); w = W.loc[i] if i in W.index else None
    why = lambda c: (w[c + "_why"] if w is not None and c + "_why" in W.columns else v.get(c + "_why")) or "-"
    ma = ma_text(d, v, sg) if i in ref["it"].index else "三角の行: 元の表に内訳が無い"
    line = f"線は{row['K49_線']}: {why('K49_線')}"
    t["K45"] += " / 平均線 " + ma
    t["K49"] = line + " || " + " ".join(f"{k}{row['K49_' + k]}({why('K49_' + k)})" for k in C.AXES if k not in ("線", "平均線")) + f" 平均線{row['K49_平均線']}({ma})"
    t["K50"] = " ".join(f"問{k[0]}{row['K50_' + k]}({why('K50_' + k)})" for k in C.QS)
    for k in ("K52", "K53", "K54", "K56", "K57"): t[k] = q[k]
    if i in ref["ba"].index and row["損切り"]: t["K53"] = k53_text(row, ref, i)
    return jst(t, row)


def outside(fig, axs):
    """足の上の字(線の名前・端の注)を枠の右の外へ、値段の順で重ならないように移す。"""
    from matplotlib.text import Annotation
    for ax in axs:
        lo, hi = ax.get_ylim(); inv = ax.transAxes.inverted(); L = []
        for t in list(ax.texts):
            if isinstance(t, Annotation) or t.get_text() in ("抜け", "行の時刻"): continue
            y = inv.transform(t.get_transform().transform(t.get_position()))[1]
            L.append((min(max(y, 0), 1), wrap(t.get_text(), 34), t.get_color())); t.remove()
        L.sort(key=lambda z: -z[0]); h = .036; pos = []; top = 1.0
        for y, lines, col in L:
            y1 = min(y + h * len(lines) / 2, top); pos.append(y1); top = y1 - h * len(lines) - .006
        low = 0.0
        for n in range(len(L) - 1, -1, -1):
            pos[n] = max(pos[n], low + h * len(L[n][1])); low = pos[n] + .006
        for (y, lines, col), y1 in zip(L, pos):
            ax.plot([1.0, 1.015], [y, y1 - h / 2], color=col, lw=.6, transform=ax.transAxes, clip_on=False)
            ax.text(1.018, y1, "\n".join(lines), transform=ax.transAxes, va="top", ha="left", fontsize=8, color=col, linespacing=1.1, clip_on=False)


def draw(i):
    m1, d, ref = setup()
    row, v, e, q = RS.reasons(i)
    got = {}; close, shrink = plt.close, P.shrink
    plt.close, P.shrink = (lambda fig: got.update(fig=fig)), (lambda path: None)
    tmp = MG.SCR / "cm" / "cx3_tmp.png"; tmp.parent.mkdir(parents=True, exist_ok=True)
    try: P.chart_picture(i, v, e, d, m1, tmp)
    finally: plt.close, P.shrink = close, shrink
    fig = got["fig"]; ax = dict(zip(("D", "H4", "H1", "M15", "M5", "M1"), fig.axes[:6]))
    T = np.datetime64(e["入る時刻_utc"], "ns"); Tr = np.datetime64(v["time_utc"], "ns"); sg = 1 if e["side"] == "買い" else -1
    num = lambda k: float(v[k]) if v.get(k) not in (None, "", "-") else None
    for k in ("D", "M1"): ax[k].set_visible(False)
    for k, box in (("H4", [.028, .690, .196, .245]), ("H1", [.345, .690, .196, .245]), ("M15", [.028, .385, .196, .245]), ("M5", [.345, .385, .196, .245])):
        ax[k].set_position(box)
    # 根拠の印を足す
    lo, hi = num("C_lo"), num("C_hi")
    if lo is not None and hi is not None:
        for k in ("H4", "H1", "M15"):
            y0, y1 = ax[k].get_ylim()
            if lo < y1 and hi > y0:
                ax[k].axhspan(lo, max(hi, lo + (y1 - y0) * .004), color="#ab47bc", alpha=.13); ax[k].set_ylim(y0, y1)
                P.label(ax[k], 1, max(lo, y0), f"桃色=役割が変わった帯 {lo:.2f}〜{hi:.2f}(K29のC)", "#6a1b9a", 8.5)
    for px, color, name in ((num("B_lo"), "#ef6c00", "型の首(K29のB)"), (num("K54_swing_px") or num("s6_swing_px"), "#795548", "使った山谷(K53・K54)"), (num("stop_recent_ext"), "#9e9e9e", "直近の端(K53の印)")):
        if px is not None:
            for k in ("M15", "M5"): P.hline(ax[k], px, color, name, ":", 1.4, 0)
    if "今の5分足" in q["K41"]:      # K41 が見た足 = 入る前に閉じた最後の5分足
        m5 = ax["M5"]; xx = max(b_.get_x() + b_.get_width() / 2 for b_ in m5.patches if abs(b_.get_width() - .65) < 1e-6)
        bar = P.B.C.bars(d, "M5", T).iloc[-1]
        y0, y1 = m5.get_ylim(); m5.set_ylim(y0 - .14 * (y1 - y0), y1)      # 字を置く空きを下に作る(足に重ねない)
        m5.annotate("K41が見た足", (xx, float(bar.l)), xytext=(.60, .025), textcoords="axes fraction", fontsize=9, color="#000", arrowprops=dict(arrowstyle="->", lw=.8, alpha=.6))
    # 指標の段(K45)。場面の足
    tf = v.get("tf") if v.get("tf") in ("M5", "M15", "H1") else "M15"
    bars = P.B.C.bars(d, tf, T); I = MI.indicators(bars); n = 110
    c, mac, sig, his, s20, s75 = (np.asarray(x, float)[-n:] for x in (bars.c, I["mac"], I["sig"], I["his"], I["s20"], I["s75"]))
    x = np.arange(len(c))
    a = fig.add_axes([.028, .215, .58, .125]); a.plot(x, c, color="#000", lw=1, label="終値"); a.plot(x, s20, color="#e65100", lw=1, label="SMA20"); a.plot(x, s75, color="#1565c0", lw=1, label="SMA75")
    a.plot(x, np.asarray(I["up"], float)[-n:], color="#999", lw=.6); a.plot(x, np.asarray(I["dn"], float)[-n:], color="#999", lw=.6, label="BB±2σ")
    a.set_title(f"指標の段(K45・K49・K50の問4): {P.TFN[tf]}。右端=入る前に閉じた足。RSI={float(I['rsi'].iloc[-1]):.1f}", fontsize=12, loc="left"); a.legend(fontsize=9, loc="upper left", ncol=4)
    b = fig.add_axes([.028, .055, .58, .125]); b.bar(x, his, color=np.where(his >= 0, "#c0392b", "#1a5fb4"), width=.7); b.plot(x, mac, color="#000", lw=1, label="MACD"); b.plot(x, sig, color="#e65100", lw=1, label="シグナル")
    b.axhline(0, color="#777", lw=.8); b.legend(fontsize=9, loc="upper left", ncol=2)
    for z in (a, b): z.tick_params(labelsize=9); z.set_xlim(-1, len(x) + 3)
    outside(fig, [ax[k] for k in ("H4", "H1", "M15", "M5")])
    for k in ("H4", "H1", "M15", "M5"):
        tk = ax[k].get_xticklabels()
        for lab in tk: lab.set_fontsize(8)
        ax[k].set_xticks(ax[k].get_xticks()[::2])
    # 右の文
    t = texts(i, row, v, e, q, ref, d, sg); y = .945
    for k in ITEMS:
        ans = row[k]; color = {OK: "#006400", NG: "#b00000"}.get(ans, "#444")
        fig.text(.628, y, f"{k} {ans}", fontsize=13, va="top", color=color, fontweight="bold")
        body = wrap("数: " + str(t[k]), 96); rule = wrap("決まり: " + RULE[k], 106)
        fig.text(.668, y, "\n".join(body), fontsize=10.5, va="top", linespacing=1.15)
        y -= .0134 * len(body)
        fig.text(.668, y, "\n".join(rule), fontsize=9.5, va="top", color="#555", linespacing=1.15)
        y -= .0125 * len(rule) + .0045
    head = picture_gate.headline(sg, *(float(e[k]) for k in ("入る値段", "損切り", "利確")))
    base = MG.pick("数える表"); when = "入る時刻(手順CK)" if MG.ck_reasons() else "場面の時刻"
    fig.set_size_inches(23, 15)
    fig.suptitle(f"CX3 {i} {str(np.datetime64(T, 'm') + P.JST).replace('T', ' ')}(日本時間)に {e['side']}で入る形  {head}\n実験・観測専用・入ってよいではない。入る前に閉じた足だけ。数える表={base}。測った数は{when}の表の値。", fontsize=14)
    OUT.mkdir(parents=True, exist_ok=True); path = OUT / f"CX3_{i}.png"
    fig.savefig(path, dpi=75); close(fig); P.shrink(path)
    while path.stat().st_size > 300_000:
        from PIL import Image
        im = Image.open(path).convert("RGB"); im.resize((int(im.width * .92), int(im.height * .92)), Image.LANCZOS).save(path); P.shrink(path)
    print(i, path, path.stat().st_size // 1024, "KB", flush=True)
    return y


if __name__ == "__main__":
    if sys.argv[1] == "pick": pick()
    else:
        ids = sys.argv[2:] or list(pd.read_csv(TAB / "step_cx3_pick.csv").id)
        assert not set(ids) & last20()
        for i in ids:
            y = draw(i)
            if y < 0: print("右の文が下にはみ出した", i, y)
