"""実験・観測専用 / READY通知不可 / 売買未使用。手順GB2 の K40 で ○× が替わった主の行を、人の目で確かめる絵にする。勝ち負けは読まない。
部品(場面の選び方・足・札)は step_gb2_pics_K09.py。前の根拠の線・帯と反転の足は step_gb2.out() の「前」と同じ作り方(足の列は step_gb2 bars の控え)。
python -B step_gb2_pics_K40.py 下書きのフォルダ   /   python -B step_gb2_pics_K40.py docs  (docs に置く。上書きしない)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate  # noqa: E402,F401  損切り・利確の見出しの決まり(2 倍に足りない場面は「見送り」)
_sp = importlib.util.spec_from_file_location("gb2p_k09", HERE / "code/step_gb2_pics_K09.py"); P = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(P)
B, RD, PG, np, rd, plt = P.B, P.RD, P.PG, P.np, P.rd, P.plt
jst, jsty, pips, TFJ = P.jst, P.jsty, P.pips, P.TFJ
TFK = {"5分足": "M5", "15分足": "M15"}


class Env:
    def __init__(self):
        self.Z = P.Data(); self.d = self.Z.d
        self.FG = B._load("gb2p_fg", "step_fg_k40.py")
        self.bars = B.load_pkl("bars.pkl")[1]; assert len(self.bars) == 2892
        self.D = rd("step_gb_dep.csv.gz").set_index("id")
        self.main = {r["id"]: r for r in B.main_rows()}

    def old_rule(self, S):
        """前の決まりで数えていた (足, 帯) の組。step_gb2.out() の ev[0] と同じ。"""
        d, T, sg = self.d, S["T"], S["sg"]; close = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
        b4o = B.band(d, "H4", T, sg, S["E"]); w, _t = B.wave_of(d, "H4", T)
        b4 = [(b4o["lo"], b4o["hi"], B.B4, None)] if b4o["lo"] is not None and B.BD.I.void_at(dict(d=d, R=dict(T=str(T)[:19])), w, "H4") is None else []
        lines = [(float(v["px"]) - B.Z_, float(v["px"]) + B.Z_, B.L4, float(v["px"])) for v in self.FG.K40.h4_px(d, T)]
        daily = [(round(float(v), 3) - B.Z_, round(float(v), 3) + B.Z_, "日足の山谷", round(float(v), 3)) for v in B.read.upper_swings(d, T, "H4")[0]]
        zones = b4 + lines + daily; edge = lambda z: z[3] if z[3] is not None else z[0] if sg > 0 else z[1]
        hits = []
        for e, tf, k in self.bars[S["id"]]["old"]:
            if not B.is_rev_(k, sg, self.FG.I): continue
            cl = self.d.arr[TFK[tf]][3][int(np.searchsorted(self.d.end[TFK[tf]], e, "left"))]
            for z in zones:
                if k["l"] <= z[1] + B.EPS and k["h"] >= z[0] - B.EPS and sg * (close - edge(z)) >= -B.EPS and sg * (float(cl) - edge(z)) >= -B.EPS:
                    hits.append((np.datetime64(e, "ns"), tf, k, z))
        return hits, zones

    def scene(self, row):
        S = self.Z.scene(row["id"]); S["r"] = row; T, sg, d = S["T"], S["sg"], self.d
        S["up"] = row["K40_新"] == "○"; S["start"] = np.datetime64(row["K40_戻りの始まり"][:16], "ns") if row["K40_戻りの始まり"] else None
        assert S["start"] is not None and S["start"] <= T
        hits, zones = self.old_rule(S)
        old_ans = "○" if hits else "×"; assert old_ans == row["K40_前"], ("前の答えが作り直せない", S["id"], old_ans)
        S["hits"] = hits
        if S["up"]:
            S["foot_t"] = np.datetime64(row["K40_足の時刻"], "ns"); S["foot_tf"] = row["K40_足の分足"]; S["kind"] = row["K40_足の種類"]; S["name"] = row["K40_帯の名前"]
            S["lo"], S["hi"] = float(row["K40_帯_下"]), float(row["K40_帯_上"])
            m = [(k, tf) for e, tf, k in self.bars[S["id"]]["pull"] if np.datetime64(e, "ns") == S["foot_t"] and tf == S["foot_tf"]]
            assert len(m) == 1 and B.is_rev36(m[0][0], sg) and S["foot_t"] >= S["start"]
            S["k"] = m[0][0]; assert S["k"]["l"] <= S["hi"] + B.EPS and S["k"]["h"] >= S["lo"] - B.EPS
        else:
            rec = self.D.at[S["id"], "K40_side2_足の時刻"]; t0 = np.datetime64(rec, "ns")
            cand = [h for h in hits if h[0] == t0]; assert cand, ("前の足の時刻が作り直せない", S["id"], rec)
            name = self.D.at[S["id"], "K40_side2_帯の名前"]; lo = float(self.D.at[S["id"], "K40_side2_帯_下"])
            cand = [h for h in cand if h[3][2] == name and abs(h[3][0] - lo) < 6e-4]; assert cand
            e, tf, k, z = cand[0]; S["foot_t"], S["foot_tf"], S["k"], S["zone"] = e, tf, k, z
            S["kind"] = "・".join(k["names"]) or "片側のひげ"; S["lo"], S["hi"], S["name"] = z[0], z[1], z[2]
            # 前に数えた (足, 帯) の全部に、外れた理由を付ける
            why = {}
            for e, tf, k, z in hits:
                r = []
                if z[3] is not None:
                    utf = "H4" if z[2] == B.L4 else "D"; piv = P.pivots_of(self.Z, T, utf, z[3]); assert piv, ("線の山谷が無い", S["id"], z)
                    if all(q[2] is not None for q in piv): r.append("line")
                else:
                    raise AssertionError(("戻りの帯の行はこの絵で扱っていない", S["id"], z))
                if e < S["start"]: r.append("early")
                if not B.is_rev36(k, sg): r.append("type")
                assert r, ("外れた理由が無い", S["id"], jst(e), z)
                why[(e, tf, z[3], z[2])] = r
            S["why"] = why
        return S


def main_chart(E_, ax, S):
    Z, T, E, sg = E_.Z, S["T"], S["E"], S["sg"]; tf = TFK[S["foot_tf"]]; mins = 5 if tf == "M5" else 15
    first = min([S["start"], S["foot_t"]] + [h[0] for h in S["hits"] if not S["up"]])
    back = int((Z.d.n_at(tf, T) - np.searchsorted(Z.end[tf], first, "left"))) + 1
    count = max(60, back + 30)
    o, h, l, c, e, part, a = Z.bars(tf, T, count); N = len(c)
    s = int(np.searchsorted(e, S["start"], "left")); ax.axvspan(s - .5, N - .5, color="#ffe082", alpha=.35, lw=0)
    candles = P.candles; candles(ax, o, h, l, c, part)
    lo, hi = S["lo"], S["hi"]
    zs = [(lo, hi, S["name"])]
    if not S["up"]:
        for _e, _tf, _k, z in S["hits"]:
            if (z[0], z[1], z[2]) not in zs: zs.append((z[0], z[1], z[2]))
    vals = [float(l.min()), float(h.max()), E] + [v for z in zs for v in z[:2]]
    if S["up"] and hi - lo > 2 * (float(h.max()) - float(l.min())):        # 幅の広い帯は足の近くだけ
        vals = [float(l.min()), float(h.max()), E]
    y0, y1 = min(vals), max(vals); pad = .07 * (y1 - y0); ax.set_xlim(-1, N + 1.5); ax.set_ylim(y0 - pad, y1 + 3 * pad)
    ax.axhline(E, color="black", lw=.9, ls="--")
    labels = [(E, f"{PG.entry_label(sg, E, S['stop'], S['tp'])} {E:.3f}", "black")]
    for z0, z1, nm in zs:
        col = "#6a1b9a" if S["up"] else "#6d4c41"
        ax.axhspan(z0, z1, color=col, alpha=.18, lw=0)
        yl, yh = ax.get_ylim()
        for v in (z0, z1):
            if yl < v < yh: ax.axhline(v, color=col, lw=.8, ls="-" if S["up"] else (0, (6, 2)))
        if S["up"]:
            note = "\n(この絵は全部帯の中)" if z0 <= yl and z1 >= yh else ""
            labels.append(((max(z0, yl) + min(z1, yh)) / 2, f"根拠の帯\n{z0:.3f}〜{z1:.3f}{note}", col))
        else:
            labels.append(((z0 + z1) / 2, f"前の根拠の帯\n{nm.replace('山谷', '線')} {(z0 + z1) / 2:.3f}\n±3pips", "#5d4037"))
    ft = int(np.searchsorted(e, S["foot_t"], "left")); assert e[ft] == S["foot_t"]
    k = S["k"]; tip = k["l"] if sg > 0 else k["h"]
    assert abs(tip - (l if sg > 0 else h)[ft]) < 2e-3, ("足の値が合わない", S["id"], tip, (l if sg > 0 else h)[ft])
    col = "#2e7d32" if S["up"] else "#b71c1c"
    ax.plot([ft], [(k["l"] + k["h"]) / 2], "o", ms=19, mfc="none", mec=col, mew=2.0, zorder=7)
    x = min(max(ft / (N + 2.5), .22), .78)
    ax.annotate(("反転の足: " if S["up"] else "前に数えた反転の足: ") + f"{S['kind']}\n{jst(S['foot_t'])} に閉じた{S['foot_tf']}", (ft, k["h"]), (x, .975), textcoords="axes fraction",
                ha="center", va="top", fontsize=7.8, color=col, bbox=dict(fc="white", ec=col, lw=.6, pad=1.8), arrowprops=dict(arrowstyle="-", color=col, lw=.7, shrinkB=10), zorder=8)
    others = 0
    if not S["up"]:
        for ee, tff, kk, _z in S["hits"]:
            if tff != S["foot_tf"] or ee == S["foot_t"]: continue
            p = int(np.searchsorted(e, ee, "left")); ax.plot([p], [(kk["l"] + kk["h"]) / 2], "o", ms=13, mfc="none", mec="#b71c1c", mew=.9, ls="none", zorder=6); others += 1
    P.xticks(ax, e, max(1, N // 5)); P.side_labels(ax, labels)
    ax.set_title(f"{S['foot_tf']}  黄色=戻りの始まり({jst(S['start'])})から入るまで  " + ("丸=反転の足" if S["up"] else "大きい丸=前に数えた足" + ("  小さい丸=ほかに数えた足" if others else ""))
                 + ("  薄い足=作りかけ" if part else ""), fontsize=8.3, loc="left")


def role4(E_, ax, S):
    """4時間足の役割が変わった帯。"""
    Z, T, E, sg = E_.Z, S["T"], S["E"], S["sg"]; r = S["r"]; lo, hi = S["lo"], S["hi"]
    assert abs(float(r["K36_帯の下端"]) - B.Z_ - lo) < 6e-4 and abs(float(r["K36_帯の上端"]) + B.Z_ - hi) < 6e-4 and r["K36_帯の足"] == "H4"      # 根拠の帯は役割の帯の上下に 3pips
    brk = np.datetime64(r["K36_抜けた時刻"], "ns")
    n = Z.d.n_at("H4", T); count = max(120, n - int(np.searchsorted(Z.end["H4"], brk, "left")) + 20)
    o, h, l, c, e, part, a = Z.bars("H4", T, count); N = len(c); P.candles(ax, o, h, l, c, part)
    vals = [float(l.min()), float(h.max()), lo, hi]; y0, y1 = min(vals), max(vals); pad = .05 * (y1 - y0); ax.set_xlim(-1, N + 1.5); ax.set_ylim(y0 - pad, y1 + pad)
    ax.axhspan(lo, hi, color="#6a1b9a", alpha=.18, lw=0)
    for v in (lo, hi): ax.axhline(v, color="#6a1b9a", lw=.8)
    p = int(np.searchsorted(e, brk, "left")); ax.axvline(p, color="#2eac3a", lw=1.1, ls=":")
    t = [np.datetime64(x.replace(" ", "T"), "ns") for x in re.findall(r"\d{4}-\d\d-\d\d \d\d:\d\d", r["K36_理由"])]
    for tt in t[1:-2]:
        if tt < e[0]: continue
        j = int(np.searchsorted(e, tt, "left")); ax.plot([j], [min(max(h[j] if sg > 0 else l[j], lo), hi)], "o", ms=8, mfc="none", mec="black", mew=1.2, zorder=6)
    P.xticks(ax, e, max(1, N // 3)); P.side_labels(ax, [(E, f"入る\n{E:.3f}", "black"), ((lo + hi) / 2, f"帯\n{lo:.3f}〜\n{hi:.3f}", "#6a1b9a")]); ax.axhline(E, color="black", lw=.8, ls="--")
    ax.set_title(f"4時間足 {N}本  丸=止まった所(絵の中の分) 緑点線=抜けた時", fontsize=8.5, loc="left")
    return t


def line_chart(E_, ax, S):
    """×の行: 前の帯の元の線と、終値で越えた足。"""
    Z, T, E, sg = E_.Z, S["T"], S["E"], S["sg"]; z = S["zone"]; tf = "H4" if z[2] == B.L4 else "D"; v = z[3]
    q, s, k, _px = max(P.pivots_of(Z, T, tf, v)); assert k is not None
    n = Z.d.n_at(tf, T); count = max(60, n - q + 12)
    o, h, l, c, e, part, a = Z.bars(tf, T, count); N = len(c); P.candles(ax, o, h, l, c, part)
    vals = [float(l.min()), float(h.max()), v, E]; y0, y1 = min(vals), max(vals); pad = .06 * (y1 - y0); ax.set_xlim(-1, N + 1.5); ax.set_ylim(y0 - pad, y1 + 2.5 * pad)
    ax.axhline(v, color="#6d4c41", lw=1.4, ls=(0, (6, 2))); ax.axhline(E, color="black", lw=.8, ls="--")
    ax.plot([q - a], [v], "o", ms=9, mfc="none", mec="black", mew=1.3, zorder=6)
    ck = float(Z.d.arr[tf][3][k]); ax.plot([k - a], [ck], "x", ms=11, color="#b71c1c", mew=2.4, zorder=7)
    ax.annotate(f"終値で越えた\n{jst(Z.d.end[tf][k])}", (k - a, ck), (min(max((k - a) / (N + 2.5), .2), .8), .975), textcoords="axes fraction", ha="center", va="top", fontsize=7.2, color="#b71c1c",
                bbox=dict(fc="white", ec="#b71c1c", lw=.5, pad=1.2), arrowprops=dict(arrowstyle="-", color="#b71c1c", lw=.6), zorder=8)
    P.xticks(ax, e, max(1, N // 3), tf == "D"); P.side_labels(ax, [(E, f"入る\n{E:.3f}", "black"), (v, f"前の線\n{v:.3f}", "#5d4037")])
    ax.set_title(f"{TFJ[tf]} {N}本  丸=線の元の山谷 赤×=越えた足", fontsize=8.5, loc="left")


def text_of(E_, S, t4):
    d, T, E, sg = E_.d, S["T"], S["E"], S["sg"]; r = S["r"]; body = [(f"答え {r['K40_前']} → {r['K40_新']}", 15, "#b71c1c")]
    lo, hi = S["lo"], S["hi"]
    if S["up"]:
        g = max(lo - E, E - hi, 0.0); k = S["k"]; JT = TFK[S["foot_tf"]]; cl = float(d.arr[JT][3][int(np.searchsorted(d.end[JT], S["foot_t"], "left"))])
        body.append((f"反転の足: {S['kind']}({S['foot_tf']}、{jst(S['foot_t'])} に閉じた)。高値 {k['h']:.3f}・安値 {k['l']:.3f}・終値 {cl:.3f}。", 9, "black"))
        nm = S["name"]
        body.append((f"根拠の帯: {nm} {lo:.3f}〜{hi:.3f}(幅 {pips(hi - lo)}{'' if nm == '日足の役割が変わった帯' else '。上下の 3pips を含む'})。" + ("入る値段は帯の中。" if g == 0 else f"入る値段から帯の端まで {pips(g)}。"), 9, "black"))
        if nm == "日足の役割が変わった帯":
            R = S["role"]; yd = lambda j: jsty(d.end["D"][j])[:10]; was, now = ("抵抗", "支え") if sg > 0 else ("支え", "抵抗")
            body.append((f"帯の歴史(日足が閉じた朝、日本時間)\n・{was}として止まった {len(R['stops'])}回: " + "、".join(yd(j) for j in R["stops"]) + f"\n・抜けた日足: {yd(R['brk'])}\n・反対から{now}になった日足: {yd(R['ret'])}", 8.5, "#263238"))
        else:
            was, now = ("抵抗", "支え") if sg > 0 else ("支え", "抵抗")
            body.append((f"帯の歴史(日本時間)\n・{was}として止まった {len(t4) - 3}回: " + "、".join(jsty(x) for x in t4[1:-2]) + f"\n・抜けた: {jsty(t4[-2])}\n・反対側から{now}になった1時間足: {jsty(t4[-1])}", 8.5, "#263238"))
        body.append(("前は、この帯を根拠に入れていなかった。前に見ていた線と帯(4時間足の直近の山谷・日足の山谷・戻りの帯)では、数える反転の足が無かった。新は、この帯に触れた反転の足があるので ○。", 9, "#4a148c"))
    else:
        z = S["zone"]; tf = "H4" if z[2] == B.L4 else "D"; v = z[3]; q, s, k, _px = max(P.pivots_of(E_.Z, T, tf, v))
        body.append((f"前に数えた足: {S['kind']}({S['foot_tf']}、{jst(S['foot_t'])} に閉じた)。根拠は {TFJ[tf]}の線 {v:.3f} の前後 3pips。", 9, "black"))
        cd = float(d.arr[tf][3][k])
        body.append((f"外れた理由\n・この線は{TFJ[tf]}の{'山' if s > 0 else '谷'}({jsty(d.end[tf][q])} に閉じた足)\n・{jsty(d.end[tf][k])} に閉じた{TFJ[tf]}が、終値 {cd:.3f} で線の{'上' if s > 0 else '下'}へ {pips(s * (cd - v))} 出た\n・一度でも終値で越えた線は、新は根拠にしない", 8.5, "#263238"))
        if "type" in S["why"][(S["foot_t"], S["foot_tf"], v, z[2])]:
            body.append(("・足の形も、新の反転の足の一覧に入らない(大きいだけの足は数えない)", 8.5, "#263238"))
        main = (S["foot_t"], S["foot_tf"], v, z[2]); rest = {k_: w for k_, w in S["why"].items() if k_ != main}
        if rest:
            n_line = sum("line" in w for w in rest.values()); n_early = sum("early" in w and "line" not in w for w in rest.values()); n_type = sum("type" in w and "line" not in w and "early" not in w for w in rest.values())
            lines = []
            for px, nm in sorted({(k_[2], k_[3]) for k_ in rest}):
                u = "H4" if nm == B.L4 else "D"; piv = P.pivots_of(E_.Z, T, u, px)
                lines.append(f"{TFJ[u]}の線 {px:.3f}" + (f"({jsty(d.end[u][max(piv)[2]])} に閉じた{TFJ[u]}の終値で越えた)" if all(q_[2] is not None for q_ in piv) else "(生きている)"))
            body.append((f"前の決まりで数えた当たり方は、ほかにも {len(rest)}つ。根拠の線: " + "、".join(lines) + "。外れた訳: " + "、".join(x for x, n in ((f"線が終値で越えられた {n_line}つ", n_line), (f"戻りの始まりより前の足 {n_early}つ", n_early), (f"数えない形の足 {n_type}つ", n_type)) if n) + "。", 8.5, "#263238"))
        body.append(("残っている根拠の線・帯に触れた反転の足は、戻りの中に無いので ×。", 9, "#4a148c"))
    return body


def main(dest):
    got, log = P.pick("K40")
    log.to_csv(P.TAB / "step_gb2_pic_scenes_K40.csv", index=False)
    E_ = Env(); d = E_.d
    for way, name in (("○→×", "K40_maru_batsu"), ("×→○", "K40_batsu_maru")):
        scenes = [E_.scene(r) for r in got[way]]
        def row(S, a1, a2):
            main_chart(E_, a1, S); t4 = None
            if S["up"] and S["name"] == "日足の役割が変わった帯":
                R = [x for x in RD.roles(d, S["T"], S["sg"]) if abs(x["lo"] - S["lo"]) < 6e-4 and abs(x["hi"] - S["hi"]) < 6e-4]; assert len(R) == 1; S["role"] = R[0]
                S2 = dict(S, tf="D", items=[dict(kind=S["name"], tf="D", lo=S["lo"], hi=S["hi"], role=R[0])]); P.draw_main(E_.Z, a2, S2)
                a2.set_title(a2.get_title(loc="left").split("  ")[0] + "  丸=止まった 緑=抜けた ひし形=止め直した", fontsize=8.3, loc="left")
            elif S["up"]:
                assert S["name"] == "役割が変わった4時間足の線", S["name"]; t4 = role4(E_, a2, S)
            else: line_chart(E_, a2, S)
            print(S["id"], way, jsty(S["T"]), "E", S["E"], S["foot_tf"], jst(S["foot_t"]), S["kind"], S["name"], round(S["lo"], 3), round(S["hi"], 3), "start", jst(S["start"]),
                  {(jst(k[0]), k[1], k[2], k[3]): v for k, v in S.get("why", {}).items()}, flush=True)
            return text_of(E_, S, t4)
        head = f"K40  戻りの中で、根拠の帯に触れた反転の足が出たか。替わり方 {way.replace('→', ' → ')}。実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。時刻は日本時間。"
        P.put(dest, name, P.figure(scenes, head, row, unit=4.5))


if __name__ == "__main__":
    main(sys.argv[1])
