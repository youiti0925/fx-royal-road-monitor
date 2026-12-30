"""実験。観測専用 / READY通知不可 / 売買未使用。
3組目: 損切り・利確・壁・指標の時刻(K03 K10 K53 K54 K56 K57)と D14・D17・D18 の列。どれも入るのを止めない。
入った後の値動き・勝ち負けは読まない。入る値段・損切り・利確は breaks_fixed.csv の e1(すぐ入る形)のまま動かさない。下の案は横の列だけ。
線・型・山谷は v7_reading/code/read.py の読み、場面の線は v7_items/code/items.py の scene_line。決まりは ../SPEC.md、仮定は ../assumptions.csv。
python -B stops.py run DIR [秒]  /  report DIR  /  pics DIR [--out unseen1] B001 ...  /  d27 DIR --out d27 B003 ..."""
import hashlib
import re
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


I = _load("v7items", HERE.parent / "v7_items/code/items.py")
gate = _load("picture_gate", ROOT / "scripts/picture_gate.py")
read, np, pd, v6h = I.read, I.np, I.pd, I.v6h
OK, NG, UNK = I.OK, I.NG, I.UNK
ANS = I.ANS
ITEMS = "K03 K10 K53 K54 K56 K57".split()
NAME = dict(K03="前後60分に強い指標がない", K10="先の壁まで 場面の足ATRの3倍より遠い", K53="根拠が崩れる形の外に損切り",
            K54="損切りがATR倍数や固定幅だけでない", K56="利確÷損切りが2以上", K57="利確が支え・抵抗か値幅の先")
PTF = I.PTF
TFJ = I.TFJ
PIP = .01
PAD = .005                                                    # 今の損切りの式の 0.5pip(v6k.BAR_PAD)
LINE_ATR = .5                                                 # CORE K53: 斜めの線は ATR×0.5 以上外
WALL_ATR = 3.0                                                # CORE K10
NEAR_ATR = .1                                                 # SPEC K57: 4時間足ATRの0.1倍以内で合う
LOOK = dict(D=800, H4=600)                                    # まだ越えられていない山谷を探す本数(AI の仮定)
EPS = 1e-9
_EVENTS = []
EVENT_CSV = HERE.parent / "funda_data/data/k02_k03_events.csv"
EVENT_JA = dict(FOMC="FOMC", BOJ="日銀", ECB="ECB", BOE="英中銀", CPI="米CPI", NFP="米雇用統計", PCE="米PCE", GDP_advance="米GDP(速報値)",
                GDP_second="米GDP(改定値)", GDP_third="米GDP(確定値)", GDP_initial="米GDP(当初値)", GDP_updated="米GDP(更新値)",
                RETAIL="米小売", JP_CPI="日本の全国CPI", TOKYO_CPI="東京CPI", JP_GDP_1st="日本GDP(1次)", JP_GDP_2nd="日本GDP(2次)", TANKAN="日銀短観")


def events():
    """予定の時刻だけ(実際の値は読まない)。group: named_in_K02 = 資料 K02 が名前で挙げる種類(答えに使う)、other = 記録だけ、
    ism = 前の表にだけある ISM(記録だけ)。"""
    if not _EVENTS:
        e = pd.read_csv(EVENT_CSV, usecols=["event_utc", "type", "group"])
        e = pd.DataFrame(dict(utc=pd.to_datetime(e.event_utc), type=[EVENT_JA.get(t, t) for t in e.type], group=e.group))
        old = read.v5.items.load_events(); old = old[old.type.str.startswith("ISM")]
        old = pd.DataFrame(dict(utc=old.utc, type=old.type, group="ism"))
        _EVENTS.append(pd.concat([e, old]).sort_values(["utc", "type"], kind="stable").reset_index(drop=True))
    return _EVENTS[0]


def scenes():
    B = pd.read_csv(HERE.parent / "v6_three_ways/tables/breaks_fixed.csv", comment="#")
    return [dict(id=r.id, T=r.break_time_utc, tf=PTF[r["size"]], sg=int(r.sg), size=r["size"], E=float(r.e1_entry), S=float(r.e1_stop), TP=float(r.e1_tp1),
                 tp_name=str(r.e1_tp1_name), spread=float(r.e1_spread_pips), rr_table=float(r.e1_rr), v6_line=float(r.e1_line), line_nth=int(r.line_nth))
            for _, r in B.iterrows() if pd.isna(r.e1_why)]


# ---------------- 読みと足から値を集める ----------------
def now64(x):
    return np.datetime64(x["R"]["T"], "ns")


def atr(x, tf):
    d = x["d"]; i = d.n_at(tf, now64(x)) - 1 - d.off.get(tf, 0)
    return float(d.X["atr"][tf][i])


def dw_swings(d, T):
    """日足・週足の山谷(read.walls と同じ拾い方)。-> [dict(px, name, tf, q=足の番号, side=+1山/-1谷)]"""
    got = []
    for tf, name, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); a = max(0, n - last); o, h, l, c = (v[a:n] for v in d.arr[tf])
        got += [dict(px=float(p), name=name, tf=tf, q=a + i, side=1 if float(p) == float(h[i]) else -1)
                for p, i in read.upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k)]
    return got


def dw_levels(d, T):
    """K10 の壁の一覧。-> [(値段, 名前)]"""
    return [(m["px"], m["name"]) for m in dw_swings(d, T)]


def dw_lines(d, T):
    """同じ日足・週足の山谷を K57 の線の形にする。山の後で終値が上へ(谷は下へ)出ていれば名前に「(一度越えられた)」。"""
    out = []
    for m in dw_swings(d, T):
        b = broken(d, m["tf"], T, m["q"], m["px"], m["side"])
        out.append(dict(px=m["px"], name=m["name"] + ("(一度越えられた)" if b else ""), broken=b, crossed=b, unconf=False,
                        tf=m["tf"], t=str(d.end[m["tf"]][m["q"]])[:16], side=m["side"]))
    return out


def broken(d, tf, T, q, px, sg):
    """山(sg=+1)/谷(sg=-1)の後で、終値が1pipより先へ出たか。閉じた tf の足と、その後の5分足で見る。"""
    n = d.n_at(tf, T); c = d.arr[tf][3]
    a = d.n_at("M5", d.end[tf][n - 1]); b = d.n_at("M5", T)
    later = np.concatenate([c[q + 1:n], d.arr["M5"][3][a:b]])
    return bool((sg * (later - px) > read.TOUCH + EPS).any())


def forming_extreme(d, tf, T, sg):
    """最後に閉じた tf の足より後で、T までに閉じた5分足の一番高い所(sg=-1 は一番安い所)。無ければ None。"""
    n = d.n_at(tf, T); a = d.n_at("M5", d.end[tf][n - 1]); b = d.n_at("M5", T)
    if b <= a: return None
    return float(d.arr["M5"][1][a:b].max() if sg > 0 else d.arr["M5"][2][a:b].min())


def unconfirmed(d, tf, T, sg):
    """右が WING 本そろっていない山(sg=+1)/谷。右に閉じた足が1本以上、左 WING 本より外、後に閉じた全部の足の中で一番外のまま。-> [足の番号]"""
    n = d.n_at(tf, T); k = read.WING[tf]; v = sg * d.arr[tf][1 if sg > 0 else 2][:n]
    e = forming_extreme(d, tf, T, sg)
    return [q for q in range(max(k, n - k), n - 1)
            if v[q] > v[q - k:q].max() and v[q] >= v[q + 1:n].max() and (e is None or v[q] >= sg * e)]


def pivot_lines(d, T, sg, with_unconfirmed=True):
    """入る向きの反対側になる日足・4時間足の山谷(買いは山、売りは谷)。-> [dict(px, name, broken, unconf, tf, t)]"""
    out = []
    for tf in ("D", "H4"):
        n = d.n_at(tf, T); arr = d.arr[tf][1 if sg > 0 else 2]
        sure = [(q, False) for q in sorted(read.pivots(d, tf)[0 if sg > 0 else 1]) if n - LOOK[tf] <= q and q + read.WING[tf] <= n - 1]
        soft = [(q, True) for q in unconfirmed(d, tf, T, sg)] if with_unconfirmed else []
        for q, un in sure + soft:
            px = float(arr[q])
            out.append(dict(px=px, name=f"{TFJ[tf]}足の{'山' if sg > 0 else '谷'}({str(d.end[tf][q])[:10]}){'(未確定)' if un else ''}",
                            broken=broken(d, tf, T, q, px, sg), unconf=un, tf=tf, t=str(d.end[tf][q])[:16]))
    return out


def measured_moves(x):
    """型の値幅の先(抜けた所から型の高さ分)。-> ([dict(px, name, base, height)], 出せない理由のリスト)"""
    d, R, tf, sg = x["d"], x["R"], x["tf"], x["sg"]; out, why = [], []
    q = R["pattern"][tf]; name = q["name"]
    if name in ("なし", read.NO_NAME): why.append("斜めの線の型に名前が無い")
    elif "フラッグ" in name: why.append(f"{name}の値幅の取り方が資料に無い")
    else:
        e = next((y for y in R["slant"][tf][I.side_of(sg)] if y["pat"]), None)
        if e is None or not e["brk_t"] or e["state"] in ("抜けていない", "抜け失敗"): why.append(f"{name}の入る向きの線が抜けていない")
        else:
            left = max(q["U"][0], q["Dn"][0]); height = float(v6h.at(q["U"], left) - v6h.at(q["Dn"], left))
            k = d.n_at(tf, np.datetime64(e["brk_t"], "ns") - np.timedelta64(5, "m"))
            base = float(v6h.at(e["ln"], k))
            if height > 0: out.append(dict(px=base + sg * height, name=f"{name}の値幅の先", base=base, height=height))
            else: why.append(f"{name}の左端で上の線が下の線より下")
    nk = R["neck"][tf]["bottoms" if sg > 0 else "tops"]
    if nk["name"] != "なし" and nk.get("kind") == "成立" and not nk.get("broke"):
        a = int(np.searchsorted(d.end[tf], np.datetime64(nk["a_t"], "ns"))); b = int(np.searchsorted(d.end[tf], np.datetime64(nk["b_t"], "ns")))
        head = float(d.arr[tf][2][a:b + 1].min() if sg > 0 else d.arr[tf][1][a:b + 1].max())
        height = sg * (nk["neck_px"] - head)
        if height > 0: out.append(dict(px=nk["neck_px"] + sg * height, name=f"{nk['name']}の値幅の先", base=nk["neck_px"], height=height))
    else: why.append("入る向きの首の型は成立していない")
    a4 = atr(x, "H4")
    for m in out: m["height_atr_h4"] = m["height"] / a4
    return out, why


def height_text(m):
    return f"高さ{100 * m['height']:.1f}pips=4時間足ATRの{m['height_atr_h4']:.1f}倍"


def stop_shapes(x):
    """損切りが頼れる形の候補。-> [dict(key, name, px, ...)]。無い物は入れず、理由を別に返す。"""
    d, R, tf, sg, E = x["d"], x["R"], x["tf"], x["sg"], x["E"]; out, why = [], []
    q = R["pull_low" if sg > 0 else "rally_high"]; nm = "直近の押し安値" if sg > 0 else "直近の戻り高値"
    if q["found"]: out.append(dict(key="pull", name=nm + ("(終値で割れ済み)" if q["broken"] else ""), px=float(q["px"]), t=q["t"]))
    else: why.append(f"{nm}が5分足で見つからない")
    nk = R["neck"][tf]["bottoms" if sg > 0 else "tops"]; hs = "逆三尊" if sg > 0 else "三尊"
    if nk["name"] == hs: out.append(dict(key="shoulder", name=f"{hs}の右肩", px=float(nk["b_px"]), t=nk["b_t"]))
    else: why.append(f"{hs}は無い")
    e, _ = I.scene_line(x)
    if e is None: why.append("場面の線が無い")
    elif not e["brk_t"] or e["state"] in ("抜けていない", "抜け失敗"): why.append("場面の線は抜けていないので、損切りの根拠にしない")
    else:
        v = float(v6h.at(e["ln"], d.n_at(tf, now64(x))))
        if sg * (E - v) > 0: out.append(dict(key="line", name="場面の線", px=v, ln=e["ln"]))
        else: why.append(f"場面の線の今の値 {v:.3f} は入る値段より先にある")
    reach = atr(x, "H4")                                                 # 遠い線は根拠にしない(v7_items の K22 と同じ「近い」)
    pool = [y for y in R.get("levels_raw", R["levels"]) if 0 < sg * (E - y["px"]) <= reach + EPS
            and (y["role"] == sg or (y["f1_upper"] and y["f2_touch3"] and y["f3_round"] and y["f4_breaks_lt3"]))]
    if pool:
        y = min(pool, key=lambda y: (sg * (E - y["px"]), y["tf"], y["bar_t"]))
        out.append(dict(key="level", name="役割が変わった水平の線" if y["role"] == sg else "4条件の水平の線", px=float(y["px"])))
    else: why.append("後ろ側の4時間足ATR以内に、4条件の水平の線も役割が変わった線も無い")
    return out, why


# ---------------- 6項目 ----------------
def outside(x, p):
    """損切りが形の値段 p より何pips外か(負なら手前=外でない)。"""
    return 100 * x["sg"] * (p - x["S"])


def span(m):
    return f"{m:.0f}分" if m < 120 else f"{m / 60:.0f}時間" if m < 2880 else f"{m / 1440:.0f}日"


def say(name, g):
    """g = 発表の時刻 − 場面の時刻(分)。正なら発表は後。"""
    return f"{name} 同じ時刻" if abs(g) < .5 else f"{name} {span(abs(g))}{'後' if g > 0 else '前'}"


def near_events(x):
    """-> (覆っているか, 名前のある指標(group, 分の差つき), 60分以内の 答えに使う / other / ism の文)。覆う期間は K02 の表(ism を除く)。"""
    ev = x["events"]; T = pd.Timestamp(x["R"]["T"]); base = ev[ev.group != "ism"]; lo, hi = base.utc.min(), base.utc.max()
    ok = lo <= T - pd.Timedelta("60min") and T + pd.Timedelta("60min") <= hi
    gap = (ev.utc - T).dt.total_seconds() / 60
    hit = {g: [say(t, m) for t, m, q in zip(ev.type, gap, ev.group) if q == g and abs(m) <= 60] for g in ("named_in_K02", "other", "ism")}
    named = ev.group == "named_in_K02"
    return ok, (ev.type[named], gap[named], lo, hi), hit


def k03(x):
    ok, (types, gap, lo, hi), hit = near_events(x)
    if not ok:
        return UNK, f"指標の表は{str(lo)[:10]}〜{str(hi)[:10]}だけ。この時刻は覆っていない"
    note = "".join(f"。記録だけ(答えに使わない): {'、'.join(hit[g])}" for g in ("other", "ism") if hit[g])
    if hit["named_in_K02"]: return NG, "60分以内に " + "、".join(hit["named_in_K02"]) + note
    near = []
    for mask, pick in (((gap <= 0), "idxmax"), ((gap > 0), "idxmin")):
        if mask.any():
            i = getattr(gap[mask], pick)(); near.append(say(types[i], gap[i]))
    return OK, (f"60分以内に無い。一番近い物: {'、'.join(near)}(答えに使うのは資料K02が名前で挙げる指標: "
                "FOMC・日銀・ECB・英中銀・米CPI・米PCE・米雇用統計・米GDP)" + note)


def k10(x):
    sg, E = x["sg"], x["E"]
    pool = [(sg * (p - E), p, nm) for p, nm in x["dw"] if sg * (p - E) > 0]
    yen = float(np.floor(E + 1e-9) + 1 if sg > 0 else np.ceil(E - 1e-9) - 1)
    pool.append((sg * (yen - E), yen, "1円のキリ番"))
    dist, p, nm = min(pool, key=lambda q: (q[0], q[2]))
    a4, a = atr(x, "H4"), atr(x, x["tf"]); r = dist / a
    h4 = NG if dist / a4 <= WALL_ATR + EPS else OK
    x["wall"] = dict(px=p, name=nm, pips=100 * dist, h4=dist / a4, tf=r, h4_answer=h4)
    return (NG if r <= WALL_ATR + EPS else OK), (f"先の一番近い物は{nm} {p:.3f}で{100 * dist:.1f}pips。{TFJ[x['tf']]}足ATR({100 * a:.1f}pips)の{r:.2f}倍(基準3倍)。"
                                                 f"参考: 4時間足ATR({100 * a4:.1f}pips)なら{dist / a4:.2f}倍={h4}")


def k53(x):
    shapes, why = x["shapes"], x["shape_why"]
    if not shapes: return UNK, "損切りが頼れる形が1つも取れない: " + "、".join(why)
    A = atr(x, x["tf"]); parts = []; outs = []; line = None
    for s in shapes:
        o = outside(x, s["px"]); parts.append(f"{s['name']}{s['px']:.3f}: {'外へ' if o > 0 else '手前'}{abs(o):.1f}pips={abs(o) / (100 * A):.2f}ATR")
        if o > EPS: outs.append(s["name"])
        if s["key"] == "line": line = o / (100 * A)
    txt = f"損切り{x['S']:.3f}。" + " / ".join(parts) + f"(ATRは{TFJ[x['tf']]}足{100 * A:.1f}pips)"
    if line is not None and line < LINE_ATR - EPS:
        return NG, txt + f"。場面の線からの外が{line:.2f}ATRで、資料の0.5ATRに足りない(D27)"
    if not outs: return NG, txt + "。どの形の外でもない"
    return OK, txt + f"。外にある形: {'、'.join(outs)}" + ("" if line is not None else "。斜めの線の0.5ATRは当てる線が無い")


def stop_at_shape(x):
    """抜けた足の高値・安値が、名前の付いた形の値段と同じか(1pip以内)。-> 名前(無ければ "無し")"""
    same = [s["name"] for s in x["shapes"] if abs(s["px"] - x["src"]) <= read.TOUCH + EPS]
    return "、".join(same) or "無し"


def k54(x):
    """CORE K54: ATR の倍数や固定の幅だけの損切りでないこと。今の損切り = 足の安値(高値) ∓ (スプレッド+0.5pip) が数字で合えば○。"""
    src, sg = x["src"], x["sg"]; word = "安値" if sg > 0 else "高値"; sign = "−" if sg > 0 else "+"
    made = src - sg * (x["spread"] * PIP + PAD)
    ok = abs(made - x["S"]) <= .0015 + EPS                       # 表の値は0.001円・0.1pip丸め
    txt = (f"抜けた5分足の{word}{src:.3f}{sign}(スプレッド{x['spread']:.1f}pips+0.5pip)={made:.3f} と 表の損切り{x['S']:.3f} が"
           f"{'合う。足の値段から決まっていて、ATRの倍数や固定の幅だけではない' if ok else '合わない。何で決まった値か分からない'}"
           f"(three.py の entry 関数)。名前の付いた形の値段か: {stop_at_shape(x)}")
    return (OK if ok else NG), txt


def k56(x):
    ok, risk, gain, rr = gate.check(x["sg"], x["E"], x["S"], x["TP"])
    return (OK if ok else NG), f"損切り{risk}pips・利確{gain}pips = {rr:.2f}倍(基準2.0)"


def supports(x, pivots):
    """支え・抵抗: 越えられていない日足・4時間足の山谷と、K10 と同じ日足・週足の山谷(越えられた物も印を付けて)と、
    1円のキリ番(利確の近くと、入る値段の先の一番近い物)。山谷どうしは 1pip 以内なら 1本(越えられていない方を残す)。"""
    sg, E = x["sg"], x["E"]
    out = [dict(p) for p in pivots if not p["broken"]]
    for m in sorted(x.get("dwl", []), key=lambda m: m["crossed"]):
        if all(abs(m["px"] - q["px"]) > read.TOUCH + EPS for q in out): out.append(dict(m))
    yen = float(np.floor(E + 1e-9) + 1 if sg > 0 else np.ceil(E - 1e-9) - 1)
    for y in sorted({yen, float(round(x["TP"]))}): out.append(dict(px=y, name="1円のキリ番"))
    return out


def nearest(x, lines):
    ahead = [m for m in lines if x["sg"] * (m["px"] - x["E"]) > 0]
    return min(ahead, key=lambda m: (x["sg"] * (m["px"] - x["E"]), m["name"])) if ahead else None


def k57(x):
    """利確が線(支え・抵抗か値幅の先)の0.1ATR以内で、しかも入る値段より線の方に近い時だけ○(同じ距離は×)。"""
    sg, TP = x["sg"], x["TP"]; tol = NEAR_ATR * atr(x, "H4"); to_entry = round(100 * sg * (TP - x["E"]), 1)
    name = x.get("tp_show"); head = f"利確{TP:.3f}({name + '。' if name else ''}表の名前={x['tp_name']})。入る値段から{to_entry:.1f}pips。"; good, far = [], []
    for word, lines in (("支え・抵抗", x["sr"]), ("型の値幅の先", x["moves"])):
        hit = sorted((m for m in lines if abs(m["px"] - TP) <= tol + EPS), key=lambda m: abs(m["px"] - TP))
        if not hit: continue
        gap = round(100 * abs(hit[0]["px"] - TP), 1)
        (good if gap < to_entry else far).append(f"{word}の{hit[0]['name']} {hit[0]['px']:.3f}(利確まで{gap:.1f}pips)")
    if good: return OK, head + "合う物: " + " / ".join(good) + f"。幅{100 * tol:.1f}pips以内で、入る値段より線の方に近い"
    if far: return NG, head + "線は近くにあるが、利確は線より入る値段の方に近いか同じ: " + " / ".join(far)
    old = [p for p in x["pivots"] if p["broken"] and abs(p["px"] - TP) <= tol + EPS]
    tail = ""
    for word, lines in (("支え・抵抗", x["sr"]), ("型の値幅の先", x["moves"])):
        m = nearest(x, lines)
        if m: tail += f"。一番近い{word}は{m['name']} {m['px']:.3f}(利確まで{100 * abs(m['px'] - TP):.1f}pips)"
    return NG, head + ("越えられた線(" + old[0]["name"] + ")と重なる" if old else f"支え・抵抗にも値幅の先にも{100 * tol:.1f}pips以内で合わない") + tail


def wick_since(x, e):
    """ひげが線に届いた(1pip以内か越えた)最後の足から何本か。今の足(抜けた5分足を含む場面の足)は除く。無ければ None。"""
    d, tf, sg = x["d"], x["tf"], x["sg"]; T = now64(x)
    n = d.n_at(tf, T); cur = d.n_at(tf, T - np.timedelta64(5, "m"))
    far = d.arr[tf][1 if sg > 0 else 2]; a = int(e["ln"][0]); j = np.arange(a, cur)
    hit = j[sg * (far[a:cur] - v6h.at(e["ln"], j)) >= -PIP - EPS]
    return int(n - 1 - hit[-1]) if len(hit) else None


FUNCS = dict(K03=k03, K10=k10, K53=k53, K54=k54, K56=k56, K57=k57)


# ---------------- 1場面 ----------------
def tp_show(x):
    """表の名前が「型の一番高い(低い)所」なのに、読みでは場面の足に型が無い時の呼び方。値は変えない。他は None。
    表の名前は v6m.pattern_end(前のプログラムの 2本の線の端と触れた点の一番外)で付く。"""
    if not x["tp_name"].startswith("型の一番") or "型なし" not in x["R"]["pattern"][x["tf"]]["name"]: return None
    d, tf, sg = x["d"], x["tf"], x["sg"]; e, _ = I.scene_line(x); word = ("高い", "山") if sg > 0 else ("低い", "谷")
    if e is not None and abs(float(d.arr[tf][1 if sg > 0 else 2][int(e["ln"][0])]) - x["TP"]) <= read.TOUCH + EPS:
        return f"場面の線の始まりの{word[1]}"
    return f"前のプログラムの2本の線で一番{word[0]}所"


def context(d, R, s, ev):
    x = dict(s, d=d, R=R, events=ev)
    T = np.datetime64(R["T"], "ns"); n5 = d.n_at("M5", T)
    x["src"] = float(d.arr["M5"][2 if s["sg"] > 0 else 1][n5 - 1])
    x["dw"] = dw_levels(d, T)
    x["shapes"], x["shape_why"] = stop_shapes(x)
    x["pivots"] = pivot_lines(d, T, s["sg"])
    x["moves"], x["move_why"] = measured_moves(x)
    x["dwl"] = dw_lines(d, T)
    x["sr"] = supports(x, x["pivots"])
    x["tp_show"] = tp_show(x)
    return x


def columns(x):
    """数の列(D14・D17・D18 と、使わない案)。"""
    d, tf, sg, E, S, TP = x["d"], x["tf"], x["sg"], x["E"], x["S"], x["TP"]; o = {}
    A = atr(x, tf); o["atr_tf_pips"] = round(100 * A, 2); o["atr_h4_pips"] = round(100 * atr(x, "H4"), 2); o["atr_m5_pips"] = round(100 * atr(x, "M5"), 2)
    risk = 100 * sg * (E - S); o["stop_pips"] = round(risk, 1); o["tp_pips"] = round(100 * sg * (TP - E), 1); o["rr"] = round(sg * (TP - E) / (sg * (E - S)), 2)
    w = x.get("wall", {}); o.update(wall_px=round(w["px"], 3), wall_name=w["name"], wall_pips=round(w["pips"], 1), wall_atr_h4=round(w["h4"], 2), wall_atr_tf=round(w["tf"], 2))
    shp = {s["key"]: s for s in x["shapes"]}
    for k in ("pull", "shoulder", "line", "level"):
        s = shp.get(k)
        o[f"{k}_px"] = None if s is None else round(s["px"], 3)
        o[f"{k}_outside_pips"] = None if s is None else round(outside(x, s["px"]), 1)
        o[f"{k}_outside_atr"] = None if s is None else round(outside(x, s["px"]) / (100 * A), 2)
    ln, pl = shp.get("line"), shp.get("pull")
    o["line_short"] = None if ln is None else int(outside(x, ln["px"]) < 100 * LINE_ATR * A - 1e-6)
    o["line_short_m5atr"] = None if ln is None else int(outside(x, ln["px"]) < 100 * LINE_ATR * atr(x, "M5") - 1e-6)
    o["alt_line_stop_pips"] = None if ln is None else round(100 * (sg * (E - ln["px"]) + LINE_ATR * A), 1)
    o["alt_pull_stop_pips"] = round(100 * sg * (E - pl["px"]) + x["spread"] + 100 * PAD, 1) if pl is not None and sg * (E - pl["px"]) > 0 else None
    for key, lines in (("sr", x["sr"]), ("move", x["moves"])):
        m = nearest(x, lines)
        o[f"alt_{key}_px"] = None if m is None else round(m["px"], 3); o[f"alt_{key}_name"] = None if m is None else m["name"]
        o[f"alt_{key}_pips"] = None if m is None else round(100 * sg * (m["px"] - E), 1)
        o[f"alt_{key}_rr"] = None if m is None else round(sg * (m["px"] - E) / (sg * (E - S)), 2)
        if key == "move": o["alt_move_height_atr_h4"] = None if m is None else round(m["height_atr_h4"], 2)
    # 未確定の山谷を入れない場合との違い
    hard = pivot_lines(d, np.datetime64(x["R"]["T"], "ns"), sg, False)
    y = dict(x, pivots=hard, sr=supports(x, hard)); a, b = nearest(x, x["sr"]), nearest(y, y["sr"])
    o["unconf_nearest_changed"] = int((a is None) != (b is None) or (a is not None and abs(a["px"] - b["px"]) > 1e-9))
    o["K57_confirmed_only"] = k57(y)[0]
    own = dict(x, sr=[m for m in x["sr"] if not m.get("crossed")])          # ○ の理由が一度越えられた線だけなら 1
    o["K57_by_crossed_line"] = int(k57(x)[0] == OK and k57(own)[0] != OK)
    o["K10_h4atr"] = w["h4_answer"]; o["stop_is_shape_price"] = stop_at_shape(x)
    o["moves"] = " / ".join(f"{m['name']} {m['px']:.3f}({height_text(m)})" for m in x["moves"]); o["moves_why"] = "、".join(x["move_why"])
    ok, _, hit = near_events(x)
    o["K03_other_60m"], o["K03_ism_60m"] = ("、".join(hit[g]) or "無し" if ok else UNK for g in ("other", "ism"))
    e, _ = I.scene_line(x)
    o.update(d14_brk_pips=None, d14_brk_atr=None, d17_brk_no=None, d17_min_since_prev=None, d18_bars_since_swing=None, d18_bars_since_wick=None)
    if e is not None:
        o["d18_bars_since_swing"] = e["since"]; o["d18_bars_since_wick"] = wick_since(x, e)
        if e["brk_t"] and e["state"] != "抜けていない":
            t = np.datetime64(e["brk_t"], "ns"); i = int(np.searchsorted(d.end["M5"], t))
            v = float(v6h.at(e["ln"], d.n_at(tf, t - np.timedelta64(5, "m"))))
            w = sg * (float(d.arr["M5"][3][i]) - v)
            o.update(d14_brk_pips=round(100 * w, 1), d14_brk_atr=round(w / A, 2), d17_brk_no=e["brk_no"])
            if e["brk_no"] > 1:
                born = int(e["ln"][2]) + read.WING[tf] + 1
                prev = read.state_of(d, t - np.timedelta64(5, "m"), tf, e["ln"], sg, born)
                if prev["brk_t"]: o["d17_min_since_prev"] = int((t - np.datetime64(prev["brk_t"], "ns")) / np.timedelta64(1, "m"))
    # 場面の線があれば値は必ず出す。根拠にしない・越えていない時は理由を書く(空のままにしない)
    o["line_why"], o["d14_why"] = "", ""
    if e is None:
        o["line_why"] = o["d14_why"] = "場面の線が無い"
    else:
        broke = e["brk_t"] and e["state"] != "抜けていない"
        if o["line_px"] is None: o["line_px"] = round(float(v6h.at(e["ln"], d.n_at(tf, now64(x)))), 3)
        if ln is None:
            o["line_why"] = "根拠にしない: " + ("今の値が入る値段より先にある" if broke and e["state"] != "抜け失敗" else
                                              "抜けに失敗して内側へ戻った" if broke else "読みでは終値で抜けていない")
        if not broke:
            t = now64(x); i = d.n_at("M5", t) - 1; cl = float(d.arr["M5"][3][i])
            v = float(v6h.at(e["ln"], d.n_at(tf, t - np.timedelta64(5, "m"))))
            o["d14_why"] = (f"越えた幅(D14)と何回目(D17)は無い: 抜けた5分足の終値{cl:.3f}は、その足の線の値{v:.3f}を越えていない({100 * sg * (cl - v):+.1f}pips)。"
                            f"前のプログラムの線の値は{x['v6_line']:.3f}")
    o["line_is_pattern"] = None if e is None else int(e["pat"])
    o["v6_line_px"] = x["v6_line"]
    o["read_line_brk_t"] = "" if e is None else e["brk_t"]
    return o


def answer(d, R, s, ev):
    x = context(d, R, s, ev)
    return x, {k: FUNCS[k](x) for k in ITEMS}


def row(s, x, A):
    o = dict(id=s["id"], T_utc=s["T"], side="買い" if s["sg"] > 0 else "売り", tf=s["tf"], entry=s["E"], stop=s["S"], tp1=s["TP"], tp1_name=s["tp_name"])
    for k in ITEMS: o[k], o[f"{k}_why"] = A[k]
    o.update(columns(x))
    return o


def stamp():
    return hashlib.sha256(b"".join(Path(p).read_bytes() for p in (__file__, read.__file__, I.__file__, EVENT_CSV))).hexdigest()


def run(folder, budget):
    p = Path(folder) / "stops.pkl"; S = pickle.loads(p.read_bytes()) if p.exists() else {}
    if S.get("_stamp") != stamp(): S = dict(_stamp=stamp())
    start = time.time(); m1, c = I.test_read.load(folder); d = read.prep(c); todo = scenes()
    for s in todo:
        if s["id"] in S: continue
        if time.time() - start > budget: break
        x, A = answer(d, read.read(c, s["T"]), s, events()); S[s["id"]] = row(s, x, A)
    p.write_bytes(pickle.dumps(S)); print(len(S) - 1, "/", len(todo), flush=True)


def report(folder):
    S = pickle.loads((Path(folder) / "stops.pkl").read_bytes()); todo = scenes()
    if S.get("_stamp") != stamp() or len(S) - 1 != len(todo): raise SystemExit("控えが今のコードの物でないか、途中。先に run")
    T = pd.DataFrame([S[s["id"]] for s in todo])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。試運転(直す前のプログラムの場面)。勝ち負けは計算していない。\n"
    (HERE / "tables").mkdir(exist_ok=True)
    out = []
    for k in ITEMS:
        n = {a: int((T[k] == a).sum()) for a in ANS}
        out.append(dict(item=k, name=NAME[k], **n, total=len(T), one_answer_only=f"印: {T[f'{k}_why'].nunique()}通りの数字を1回ずつ確かめて全部同じ答え" if max(n.values()) == len(T) else ""))
    for name, data in (("stops_131.csv", T), ("summary.csv", pd.DataFrame(out))):
        (HERE / "tables" / name).write_text(head + data.to_csv(index=False), encoding="utf-8")
    low = d27_table(T)
    (HERE / "tables" / "d27.csv").write_text(head + "# 場面の線から損切りまでが 場面の足ATR×0.5 に足りない回。損切りは変えていない。\n" + low.to_csv(index=False), encoding="utf-8")
    print("d27", len(low), "資料どおりだと2倍に届く", int((low.rr_doc >= 2 - 1e-9).sum()), "今は届く", int((low.rr_now >= 2 - 1e-9).sum()), "最初の2回", list(low.id[:2]))
    print(pd.DataFrame(out).to_string(index=False))
    print("K10 4時間ATRの答え", T.K10_h4atr.value_counts().to_dict(), "形の値段と同じ損切り", int((T.stop_is_shape_price != "無し").sum()))
    for key in ("sr", "move"):
        h = T[T[f"alt_{key}_pips"].notna()]
        print(key, "ある", len(h), "まん中pips", h[f"alt_{key}_pips"].median(), "2倍に届く", int((h[f"alt_{key}_rr"] >= 2).sum()), "届かない", int((h[f"alt_{key}_rr"] < 2).sum()))
    print("未確定で一番近い支え・抵抗が変わる", int(T.unconf_nearest_changed.sum()), "K57の答えが変わる", int((T.K57 != T.K57_confirmed_only).sum()))
    L = T[T.line_short.notna()]
    print("場面の線を根拠にできる", len(L), "足りない(場面の足ATR)", int(L.line_short.sum()), "足りない(5分ATR)", int(L.line_short_m5atr.sum()))
    for key in ("alt_line_stop_pips", "alt_pull_stop_pips"):
        h = T[T[key].notna()]; diff = h[key] - h.stop_pips
        print(key, len(h), "今のまん中", h.stop_pips.median(), "案のまん中", h[key].median(), "差のまん中", round(float(diff.median()), 1),
              "広がる", int((diff > .05).sum()), "狭まる", int((diff < -.05).sum()), "同じ", int((diff.abs() <= .05).sum()))
    h = L[L.line_short == 1]
    if len(h): print("足りない回だけ: 今のまん中", h.stop_pips.median(), "線の案のまん中", h.alt_line_stop_pips.median())
    print("K57×", int((T.K57 == NG).sum()), "今の利確まん中", T.tp_pips.median(), "今2倍以上", int((T.rr >= 2 - 1e-9).sum()))


def d27_table(T):
    """D27: 場面の線からの外が 0.5ATR(場面の足)に足りない回。資料どおり=線の値から外へ 0.5ATR(スプレッドは足さない)。番号順。"""
    out = []
    for _, r in T[T.line_short == 1].sort_values("id").iterrows():
        sg = 1 if r.side == "買い" else -1; need = LINE_ATR * r.atr_tf_pips
        doc = r.line_px - sg * need * PIP; risk = 100 * sg * (r.entry - doc)
        out.append(dict(id=r.id, side=r.side, tf=r.tf, entry=r.entry, line_px=r.line_px, stop_now=r["stop"], stop_doc=round(doc, 3),
                        outside_now_pips=r.line_outside_pips, need_pips=round(need, 1), short_pips=round(need - r.line_outside_pips, 1),
                        width_now_pips=r.stop_pips, width_doc_pips=round(risk, 1), tp_pips=r.tp_pips, rr_now=r.rr, rr_doc=round(r.tp_pips / risk, 2),
                        short_m5atr=int(r.line_short_m5atr)))
    return pd.DataFrame(out)


def d27_picture(c, s, out_dir):
    """所有者に見せる1枚: 線1本と、今の損切り・資料どおりの損切り。専門用語を使わない。"""
    P = _load("v7pics", HERE.parent / "v7_reading/code/pics.py"); plt = P.plt
    from PIL import Image
    d = read.prep(c); R = read.read(c, s["T"]); x, _ = answer(d, R, s, events()); col = columns(x)
    r = d27_table(pd.DataFrame([row(s, x, {k: FUNCS[k](x) for k in ITEMS})]))
    if not len(r): raise SystemExit(f"{s['id']} は足りない回ではない")
    r = r.iloc[0]
    tf, sg, E, S_, TP = s["tf"], s["sg"], s["E"], s["S"], s["TP"]; T = np.datetime64(R["T"], "ns"); n = d.n_at(tf, T)
    e, _ = I.scene_line(x); ln = e["ln"]
    fig = plt.figure(figsize=(22, 13)); fig.canvas.draw()
    fig.text(.01, .965, f"{s['id']}  損切りをどこに置くか  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間) {'買い' if sg > 0 else '売り'}の場面。試運転。入る場面とは限らない", fontsize=19)
    fig.text(.01, .94, "実験。観測専用 / READY通知不可 / 売買未使用", fontsize=13)
    for y, word, stop in ((.905, "今の損切りだと", S_), (.872, "資料のとおりに置くと", float(r.stop_doc))):
        h = gate.headline(sg, E, stop, TP)
        fig.text(.01, y, f"{word}: {h}", fontsize=21, color=P.RED if h.startswith("見送り") else P.GRN, fontweight="bold")
    fig.text(.01, .84, f"資料の決まり: 損切りは斜めの線の外へ「{P.TFJ[tf]}ふだん1本の値幅の半分」({r.need_pips:.1f}pips)以上はなす。今の損切りは線から{r.outside_now_pips:.1f}pipsで、{r.short_pips:.1f}pips足りない。", fontsize=18)
    p = P.Panel(fig, [.05, .06, .93, .745], d, tf, T, max(min(n - 45, int(ln[0]) - 3), n - 130))
    a5, b5 = d.n_at("M5", d.end[tf][n - 1]), d.n_at("M5", T)
    if b5 > a5:
        o5, h5, l5, c5 = d.arr["M5"]; fo, fh, fl, fc = float(o5[a5]), float(h5[a5:b5].max()), float(l5[a5:b5].min()), float(c5[b5 - 1])
        color = P.dr.GRN if fc >= fo else P.dr.RED; j = n - p.a
        p.ax.vlines(j, fl, fh, colors=color, lw=.8, alpha=.35); p.ax.vlines(j, min(fo, fc), max(fo, fc) + 1e-4, colors=color, lw=max(1.2, 520 / max(n - p.a, 1)), alpha=.35)
        p.lo, p.hi = min(p.lo, fl), max(p.hi, fh)
    width = p.n - p.a; values = [E, S_, float(r.stop_doc)]
    lo, hi = min([p.lo] + values), max([p.hi] + values); pad = .04 * (hi - lo)
    far = TP < lo - .5 * (hi - lo) or TP > hi + .5 * (hi - lo)               # 利確が遠い時は枠の外と書く
    if not far: lo, hi = min(lo, TP), max(hi, TP)
    p.ax.set_ylim(lo - pad, hi + pad); p.ax.set_xlim(-2, width * 1.55)
    xs = np.arange(max(int(ln[0]), p.a), p.n + 1); p.ax.plot(xs - p.a, v6h.at(ln, xs), color=P.PUR, lw=2.8)
    p.ax.plot(width, E, "<", ms=13, color="black")
    items = [(E, f"{gate.entry_label(sg, E, S_, TP)} {E:.3f}", "black", "-"),
             (float(r.line_px), f"引いた斜めの線(今の値 {r.line_px:.3f})", P.PUR, None),
             (S_, f"今の損切り {S_:.3f}({r.width_now_pips:.1f}pips)", P.RED, "-"),
             (float(r.stop_doc), f"資料のとおりの損切り {r.stop_doc:.3f}({r.width_doc_pips:.1f}pips)", P.BLUE, "--")]
    if not far: items.append((TP, f"利確 {TP:.3f}({r.tp_pips:.1f}pips)", P.GRN, "-"))
    else: p.ax.text(width + 4, hi if sg > 0 else lo, f"利確 {TP:.3f}({r.tp_pips:.1f}pips)は枠の{'上' if sg > 0 else '下'}", fontsize=15, color=P.GRN, va="center")
    items.sort(key=lambda q: q[0]); gap = (hi - lo) * .045; ys = []
    for q in items: ys.append(max(q[0], ys[-1] + gap) if ys else q[0])
    shift = sum(q[0] - y for q, y in zip(items, ys)) / len(ys)
    for (px, text, color, ls), y in zip(items, ys):
        if ls: p.ax.plot([width - 10, width + 3], [px, px], color=color, ls=ls, lw=3)
        p.ax.annotate(text, xy=(width + 3, px), xytext=(width * 1.12, y + shift), fontsize=16, color=color, va="center",
                      arrowprops=dict(arrowstyle="-", color=color, lw=1, shrinkA=0, shrinkB=0, relpos=(0, .5)))
    out_dir.mkdir(parents=True, exist_ok=True); out = out_dir / f"D27_{s['id']}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    P.dr.fixed(Image.open(out).convert("RGB"), out, 300_000)
    print(s["id"], out.stat().st_size, flush=True)


# ---------------- 絵 ----------------
def picture(c, s, out_dir):
    P = _load("v7pics", HERE.parent / "v7_reading/code/pics.py"); plt = P.plt
    from PIL import Image
    d = read.prep(c); R = read.read(c, s["T"]); x, A = answer(d, R, s, events()); col = columns(x)
    tf, sg, E, S_, TP = s["tf"], s["sg"], s["E"], s["S"], s["TP"]; T = np.datetime64(R["T"], "ns"); n = d.n_at(tf, T)
    e, kind = I.scene_line(x); shapes = {q["key"]: q for q in x["shapes"]}
    need = [n - 90] + ([int(e["ln"][0]) - 4] if e is not None else [])
    for q in shapes.values():
        if q.get("t"): need.append(int(np.searchsorted(d.end[tf], np.datetime64(q["t"], "ns"))) - 4)
    fig = plt.figure(figsize=(26, 16)); fig.canvas.draw()
    fig.text(.008, .972, f"{s['id']}  損切り・利確・壁・指標  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)時点。試運転。入る場面とは限らない    "
             "実験。観測専用 / READY通知不可 / 売買未使用", fontsize=20)
    head = gate.headline(sg, E, S_, TP)
    fig.text(.008, .943, head, fontsize=22, color=P.RED if head.startswith("見送り") else P.GRN, fontweight="bold")
    p = P.Panel(fig, [.03, .055, .615, .85], d, tf, T, max(min(need), n - 260))
    P.swings(p, T)
    a5, b5 = d.n_at("M5", d.end[tf][n - 1]), d.n_at("M5", T)                 # まだ閉じていない場面の足(T までの5分足から)
    if b5 > a5:
        o5, h5, l5, c5 = d.arr["M5"]
        fo, fh, fl, fc = float(o5[a5]), float(h5[a5:b5].max()), float(l5[a5:b5].min()), float(c5[b5 - 1])
        color = P.dr.GRN if fc >= fo else P.dr.RED; j = n - p.a
        p.ax.vlines(j, fl, fh, colors=color, lw=.8, alpha=.35)
        p.ax.vlines(j, min(fo, fc), max(fo, fc) + 1e-4, colors=color, lw=max(1.2, 520 / max(n - p.a, 1)), alpha=.35)
        p.lo, p.hi = min(p.lo, fl), max(p.hi, fh)
    # 支え・抵抗、型の値幅の先、壁
    major, move = nearest(x, x["sr"]), nearest(x, x["moves"])
    short = lambda name: re.sub(r"\(\d{4}-", "(", name)                  # 絵の中だけ年を省く
    wall = x["wall"]
    want = [E, S_, TP] + [q["px"] for q in shapes.values()] + [m["px"] for m in (major, move) if m] + [wall["px"]]
    span = p.hi - p.lo                                                   # 足の幅の1.2倍より遠い値は枠の外と書く
    inside = [v for v in want if p.lo - .7 * span <= v <= p.hi + .7 * span]
    pad = .05 * (max(inside + [p.hi]) - min(inside + [p.lo]))
    p.lo, p.hi = min([p.lo] + [v - pad for v in inside]), max([p.hi] + [v + pad for v in inside]); p.ax.set_ylim(p.lo, p.hi)
    width = p.n - p.a; p.ax.set_xlim(-2, width * 1.75)
    outs = []
    items = []                                                           # (値段, 名前, 色, 線の形, 太さ, 始まり)
    stop_pips = col["stop_pips"]
    items.append((E, f"{gate.entry_label(sg, E, S_, TP)} {E:.3f}", "black", "-", 2.0, width - 8))
    items.append((S_, f"損切り {S_:.3f}({stop_pips}pips)", P.RED, "-", 2.6, width - 8))
    items.append((TP, f"利確 {TP:.3f}({col['tp_pips']}pips・{x['tp_show'] or s['tp_name']})", P.GRN, "-", 2.6, width - 8))
    for k, color in (("pull", P.BRN), ("shoulder", "#ad1457"), ("level", P.ORG)):
        q = shapes.get(k)
        if q:
            o = outside(x, q["px"])
            x0 = max(p.x(q["t"]), 0) if q.get("t") else 0
            items.append((q["px"], f"{q['name']} {q['px']:.3f}(損切りは{'外へ' if o > 0 else '手前'}{abs(o):.1f}pips)", color, "--", 1.6, x0))
    for m, word, color, ls in ((major, "一番近い支え・抵抗", P.BLUE, "-."), (wall, "先の壁K10", "#616161", ":")):
        if m: items.append((m["px"], f"{word}: {short(m['name'])} {m['px']:.3f}({100 * sg * (m['px'] - E):.1f}pips先)", color, ls, 2.0, 0))
    for mv in x["moves"]:
        items.append((mv["px"], f"{mv['name']} {mv['px']:.3f}({height_text(mv)})", "#00695c", ":", 1.8, width - 30))
    if major and major.get("t") and p.lo <= major["px"] <= p.hi:          # 支え・抵抗の元の山谷(大きい足の中で一番外の場面の足)に印
        i = int(np.searchsorted(d.end[major["tf"]], np.datetime64(major["t"], "ns")))
        lo_, hi_ = (int(np.searchsorted(d.end[tf], d.end[major["tf"]][k], "right")) for k in (i - 1, i))
        side = major.get("side", sg)                                     # 日足・週足の線は元が山か谷かで印の足を選ぶ
        if hi_ > lo_:
            j = lo_ + int(np.argmax(side * d.arr[tf][1 if side > 0 else 2][lo_:hi_])) - p.a
            if 0 <= j <= width: p.ax.plot(j, major["px"], "s", ms=11, mfc="none", mec=P.BLUE, mew=2.2)
    shown = []
    for px, text, color, ls, lw, x0 in items:
        if not (p.lo <= px <= p.hi): outs.append((px, text, color)); continue
        p.ax.plot([x0, width + 2], [px, px], color=color, ls=ls, lw=lw); shown.append((px, text, color))
    if e is not None:
        ln = e["ln"]; xs = np.arange(max(int(ln[0]), p.a), p.n + 1)
        p.ax.plot(xs - p.a, v6h.at(ln, xs), color=P.PUR, lw=2.6)
        q = shapes.get("line")
        if q:
            o = outside(x, q["px"])
            shown.append((q["px"], f"場面の線 今{q['px']:.3f}(損切りは{'外へ' if o > 0 else '手前'}{abs(o):.1f}pips)", P.PUR))
        else:
            v = float(v6h.at(ln, n))
            if p.lo <= v <= p.hi: shown.append((v, f"場面の線 今{v:.3f}(損切りの根拠にしない)", P.PUR))
    for q in shapes.values():                                            # 形の足に印
        if q.get("t"):
            j = p.x(q["t"])
            if 0 <= j <= width: p.ax.plot(j, q["px"], "D", ms=10, mfc="none", mec="black", mew=2)
    p.ax.plot(width, E, "<", ms=12, color="black")
    # 名前は右の余白に、値段の順で重ならないようにずらして書く
    fs = 13; gap = (p.hi - p.lo) * .027
    shown.sort(key=lambda q: q[0]); ys = []
    for px, _, _ in shown: ys.append(max(px, ys[-1] + gap) if ys else max(px, p.lo + gap / 2))
    over = ys[-1] - (p.hi - gap / 2) if ys else 0
    if over > 0:
        ys[-1] -= over
        for i in range(len(ys) - 2, -1, -1): ys[i] = min(ys[i], ys[i + 1] - gap)
    for (px, text, color), y in zip(shown, ys):
        p.ax.annotate(text, (width + 2, px), xytext=(width + 7, y), textcoords="data", fontsize=fs, color=color, va="center", ha="left",
                      arrowprops=dict(arrowstyle="-", lw=1.0, color=color, shrinkA=0, shrinkB=0, relpos=(0, .5)))
    lows = [q for q in outs if q[0] < p.lo]; highs = [q for q in outs if q[0] > p.hi]
    for i, (px, text, color) in enumerate(sorted(highs, key=lambda q: -q[0])):
        p.ax.text(0, p.hi - gap * (i + .8), "↑枠の外(上): " + text, color=color, fontsize=fs, va="center")
    for i, (px, text, color) in enumerate(sorted(lows, key=lambda q: q[0])):
        p.ax.text(0, p.lo + gap * (i + .8), "↓枠の外(下): " + text, color=color, fontsize=fs, va="center")
    note = "  ※場面の線は型の線ではない" if e is not None and not e["pat"] else ""
    p.ax.set_title(note.strip() + ("\n" if note else "") + f"{P.TFJ[tf]}(場面の足)  入る向き={'買い' if sg > 0 else '売り'}  型={R['pattern'][tf]['name']}  時刻は日本時間。薄い足=まだ閉じていない足。入った後の足は描かない", fontsize=16, loc="left")
    # 右の文
    r = fig.canvas.get_renderer(); y = [.915]; limit = fig.bbox.x1 - 8

    def line(s_, color="#212121", size=13, step=.0180):
        t = fig.text(.66, y[0], s_, color=color, fontsize=size); cut = len(s_)
        while cut > 1 and t.get_window_extent(r).x1 > limit: cut -= 1; t.set_text(s_[:cut])
        if cut < len(s_):
            k = max(s_.rfind("。", 0, cut) + 1, s_.rfind(" / ", 0, cut), s_.rfind("(", 0, cut))
            if k > cut * .6: cut = k
            while cut > 1 and s_[cut - 1] in "0123456789." and s_[cut] in "0123456789.": cut -= 1   # 数字の途中で折らない
            t.set_text(s_[:cut].rstrip()); y[0] -= step
            line("   " + s_[cut:].lstrip(), color, size, step); return
        y[0] -= step

    COL = {OK: "#1b8a5a", NG: "#c62828"}
    for k in ITEMS:
        a, why = A[k]
        line(f"{k} {NAME[k]} : {a}", COL.get(a, "#e65100"), 16, .0205)
        for part in why.replace(" / ", "\n").split("\n"): line("   " + part)
        y[0] -= .006
    f = lambda v, u="": "無し" if v is None else f"{v}{u}"
    line("数だけの列(止めない)", "black", 15, .0205)
    line(f"   D14 線を越えた幅: {f(col['d14_brk_pips'], 'pips')} = {f(col['d14_brk_atr'], 'ATR')}")
    line(f"   D17 同じ線の {f(col['d17_brk_no'], '回目')}の抜け。前の抜けから {f(col['d17_min_since_prev'], '分')}")
    line(f"   D18 線の山谷(跳ね返された所)の最後から {f(col['d18_bars_since_swing'], '本')}({TFJ[tf]}足)")
    line(f"       ひげが線に届いた最後(今の足を除く。1pip以内か越えた)から {f(col['d18_bars_since_wick'], '本')}")
    line("案(使わない。今の値段は動かしていない)", "black", 15, .0205)
    line(f"   場面の線の外0.5ATRなら損切り幅 {f(col['alt_line_stop_pips'], 'pips')}(今 {stop_pips}pips)")
    line(f"   押し安値・戻り高値の外なら {f(col['alt_pull_stop_pips'], 'pips')}(外へはスプレッド+0.5pip)")
    line(f"   利確を一番近い支え・抵抗にすると {f(col['alt_sr_pips'], 'pips')} = {f(col['alt_sr_rr'], '倍')}(今の損切りで)")
    line(f"   利確を型の値幅の先にすると {f(col['alt_move_pips'], 'pips')} = {f(col['alt_move_rr'], '倍')}。型の高さは4時間足ATRの{col['alt_move_height_atr_h4']}倍" if col["alt_move_pips"] is not None
         else f"   型の値幅の先: {'先に無い' if col['moves'] else '出せない: ' + col['moves_why']}")
    out_dir.mkdir(parents=True, exist_ok=True); out = out_dir / f"S_{s['id']}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    P.dr.fixed(Image.open(out).convert("RGB"), out, 300_000)
    print(s["id"], out.stat().st_size, "文の下端", round(y[0], 3), flush=True)


if __name__ == "__main__":
    cmd, folder = sys.argv[1], sys.argv[2]
    if cmd == "run": run(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 40.0)
    elif cmd == "report": report(folder)
    else:
        m1, c = I.test_read.load(folder); S = {s["id"]: s for s in scenes()}
        ids = sys.argv[3:]; out = ROOT / "docs/research/v7_stops"
        if ids[:1] == ["--out"]: out, ids = out / ids[1], ids[2:]
        for bid in ids: d27_picture(c, S[bid], out) if cmd == "d27" else picture(c, S[bid], out)
