"""実験。観測専用 / READY通知不可 / 売買未使用。手順CT: まとめた表の45項目の短い理由を全部の行で作る。○×は変えない。勝ち負けは計算しない。
python -B step_ct_reasons.py -> tables/step_ct_reasons.csv.gz(id,item,answer,reason)と、確かめの数(画面と tables/step_ct_reasons_check.csv)。
step_cm_scene.py は材料の関数 sources() だけ使う(絵の理由の欄はまだ BM3 の文。reasons() にはつないでいない)。手順CX3 の絵は reasons() を使える。BM3 の notes() を元に、足りない所だけここで書く。"""
import functools
import gzip
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("ctpics", "step_bm3_pics.py")
MG = _load("ctmg", "step_cm_merge.py")
pd, ITEMS = MG.pd, MG.ITEMS
P.table = functools.lru_cache(maxsize=None)(P.table)          # 元の表は1回だけ読む


class Full(str):
    """notes() が理由の文を途中で切る([:n])のを止める。"""
    def __getitem__(self, k):
        return self if isinstance(k, slice) and k.start is None else str.__getitem__(self, k)


@functools.lru_cache(maxsize=None)
def context():
    M = MG.rd("step_cm_trades.csv.gz").set_index("id")
    base = MG.rd(MG.pick("数える表")).set_index("id")
    cl = {f: MG.rd(MG.pick(f)).set_index("id") for f in ("CL_線", "CL_三角")}
    return M, base, cl, MG.MAT.load_tri()


def sources(i):
    """絵と理由の材料(1つの辞書)。元の表の列に、BM の直しの列と、まとめた表の答えを重ねる。"""
    M, base, CL, X = context()
    row = dict(M.loc[i].to_dict(), id=i); tri = row["形"] == "c"
    if not tri:
        v = P.sources(i, None); v["brk_event"] = P.rows_of(i, ["step_bn_events.csv.gz"])["brk_t"]
    else:
        v = P.rows_of(i, ["step_bn_items.csv.gz", "step_bn_items2.csv.gz"]); x = X[i]
        v.update({k: str(q) for k, q in x.items() if k not in ("facts", "run1")})
        v.update(P.rows_of(i, ["step_bm2_items_tri.csv.gz", "step_bl_tri.csv.gz", "step_bm3_items_tri.csv.gz"]))
        t = P.table("step_bl_tri.csv.gz"); v.update({"tri_" + k: q for k, q in t[t.id == i].iloc[0].to_dict().items()}); v["_facts"] = x["facts"]
    cl = CL["CL_三角" if tri else "CL_線"]
    v.update({k: q for k, q in cl.loc[i].to_dict().items() if q != "" and not k.startswith("time")})
    v.update({k: q for k, q in row.items() if k.startswith("K") or k == "pattern_name"})
    e = dict(row, id=i, side=row["向き"])
    changed = {k: base.at[i, k] for k in ITEMS if base.at[i, k] != row[k]}
    return row, v, e, changed, tri


def reasons(i):
    row, v, e, changed, tri = sources(i)
    w = {k: Full(x) if k.endswith(("_why", "_text")) and isinstance(x, str) else x for k, x in v.items()}
    q = P.notes(w, tri, e)
    fix(q, row, v, e, tri)
    for k, was in changed.items(): q[k] = f"[まとめで {was}→{row[k]}] " + q.get(k, "")
    for k in ITEMS: q[k] = str(q.get(k, "")).replace("【照らし中CC】", "").replace("【照らし中BV】", "")
    return row, v, e, q


def fix(q, row, v, e, tri):
    """理由の文の足りない所(全部の行に同じ決まり)。答えは変えない。"""
    g = lambda k, d="": v.get(k) or d
    sg = 1 if e["side"] == "買い" else -1
    E, stop, tp = (float(e[k]) for k in ("入る値段", "損切り", "利確"))
    # 指標・発言(元の表の理由の列)
    q["K02"] = "指標・発言の時刻に重ならないかを見た。" + g("K02_2y_why", g("K02_why", "予定表と時刻の分かる発言の記録で、重なる物は無い"))
    q["K05"] = "口先介入の言葉・介入帯を見た。" + g("K05_2y_why", g("K05_why", "当たる言葉は無い"))
    # K07 と K13(決め方が違う)
    a, b = flows(v), words(v)
    opp = [n for n, x, y in zip(TFJ, a, b) if (x, y) in (("上", "下げ"), ("下", "上げ"))]
    tail = f" K07とK13で向きが逆の足: {'・'.join(opp)}" if opp else ""
    q["K07"] = (q.get("K07") or "4つの足の流れ: " + " ".join(f"{n}{x}" for n, x in zip(TFJ, a))) + "。決め方=終値が前の山を上に抜けたら上。押し安値を終値で割ると下(下はその逆。一度も抜けていなければ様子見)。" + tail
    q["K13"] += "。決め方=確定した直近の山2つと谷2つが両方切り上げ=上げ、両方切り下げ=下げ、他=レンジ。K07の「流れ」とは別の物。" + tail
    # K38(三角など線の型は、首の型の欄が無い)
    if g("both_up_n") and (tri or g("K38_name", "-").split("(")[0] not in P.BU.NECK):
        q["K38"] = f"型の名前={g('K38_name', g('pattern_name', 'なし'))}。2本の線がそろった後の点 上{g('both_up_n')}・下{g('both_dn_n')}(各2以上で形がはっきり。名前が三角・ウェッジ・旗の時だけ○)。前の名前={g('K38_name_prev', 'なし')}"
    # K17(線の行で ○ でない時の文は items45 の別の決まりの物)
    if not tri and g("K17_text") and row["K17"] in ("○", "×"): q["K17"] = g("K17_text")
    # K24 と K40(どちらも「反転の足」だが別の物)
    q["K24"] = k24_text(row, v, tri)
    zone = "上の足の帯(4時間の戻りの帯・4時間の線±3pips・日足の山谷±3pips)に重なる、入る向きの反転の足を見た(K24の線の帯とは別)。"
    if g("K40_candle_t"):
        q["K40"] = zone + f"有: {g('K40_candle_tf')} {jst(v['K40_candle_t'])} {g('K40_candle_name', '入る向きの片側のひげ')} 帯={g('K40_zone_kind')} {g('K40_zone_lo')}〜{g('K40_zone_hi')}"
    else:
        q["K40"] = zone + ("無い" if row["K40"] == "×" else f"帯が決められない等({row['K40']})")
    # K36(答えは役割の帯の決まり=手順BD。items45 の文は別の決まりの物なので使わない)
    alt = f"。別の読み 場面の線だけ={g('K36_bz', 'なし')} 離れた物も○={g('K36_flip_only', 'なし')}"
    if not tri:
        band = f"役割が変わった帯({g('C_tf')}足) {g('C_lo')}〜{g('C_hi')} 抜けた足 {jst(v['C_brk_t']) if g('C_brk_t') else '-'}、今の値段{g('now')}から{g('C_pips')}pips" if g("C_lo") else "役割が変わった帯の候補が無い"
        q["K36"] = f"入る向きの役割が変わった線を見た(答え {row['K36']})。{band}" + alt
    else:
        q["K36"] = (g("K36_why") or "入る向きの役割が変わった線を見た") + alt
    # 損切り・利確(行の値段で書く)
    risk, gain = 100 * sg * (E - stop), 100 * sg * (tp - E)
    src = g("c_t10_src") if tri else (e.get("t10_src") or g("t10_src"))
    if tri and g("c_t10_px") and abs(float(v["c_t10_px"]) - tp) > 1e-6: src = ""
    swing = g("K54_swing_px", g("s6_swing_px"))
    side = "下" if sg > 0 else "上"
    q["K52"] = f"入る前に損切り {stop:.3f} と利確 {tp:.3f} の値段が両方決まっている"
    q["K53"] = (f"損切り {stop:.3f} は使った山谷 {swing} の{side if swing and sg * (float(swing) - stop) > 0 else '内'}側。" if swing else "使った山谷の値段が無い。") + (
        f"印:直近の{'安値' if sg > 0 else '高値'}より内側={g('stop_inside_recent', '-')}({g('stop_recent_ext', '-')})")
    if not tri and g("rep_type") == "2": q["K53"] = f"二つの山・底: 直近の5分足の山谷 {g('s6_swing_px')} の外かを見た。" + q["K53"]
    q["K54"] = f"固定の幅でなく、使った山谷 {swing or '(値段なし)'} の外に置いた(損切り {stop:.3f})"
    ratio = gain / risk if risk > 0 else 0
    want = "○" if risk > 0 and ratio >= 2 - 1e-9 else "×"
    q["K56"] = f"損切り {risk:.1f}pips・利確 {gain:.1f}pips = {ratio:.2f}倍(2倍以上で○)。スプレッド込みの印={g('K56_spread', '主の行でない')}" + (
        "" if want == row["K56"] else "。※この答えは場面の時刻の値段で付けた物(入る値段とは違う)")
    q["K57"] = f"利確 {tp:.3f} は目に見える目標: {src}" if src else f"利確 {tp:.3f} の根拠の記録なし"
    # K47〜K50(中の答えを並べる)
    C = MG.TB.C
    q["K47"] = " ".join(f"{k}{g('K47_' + k, '-')}" for k in C.EIGHT)
    q["K48"] = "×の項目: " + ("、".join(k for k in C.EIGHT if v.get("K47_" + k) == "×") or "なし") + " / 分からない: " + ("、".join(k for k in C.EIGHT if v.get("K47_" + k) == "分からない") or "なし")
    q["K49"] = " ".join(f"{k}{g('K49_' + k, '-')}" for k in C.AXES) + "(○3つ以上で○)" + (f" / 比べる列 別の線もある={v['K49_line2']}" if g("K49_line2") else "")
    q["K50"] = " ".join(f"問{k[0]}{g('K50_' + k, '-')}" for k in C.QS) + "(問4以外が全部○で○)"


TFJ = ("週", "日", "4時間", "1時間")


def flows(v):
    got = [v.get(f"k08_{k}_flow", "") for k in ("w", "d", "h4", "h1")]
    m = re.search(r"週(\S+) 日(\S+) 4時間(\S+) 1時間(\S+)", v.get("K07_why", ""))
    return list(m.groups()) if m else got


def words(v):
    return [v.get(f"k13_{k}", "") for k in ("w", "d", "h4", "h1")]


def jst(t):
    return (pd.Timestamp(t[:16]) + pd.Timedelta("9h")).strftime("%m-%d %H:%M") if t else "-"


@functools.lru_cache(maxsize=None)
def k24_table():
    return MG.rd(MG.pick("CC_K24")).set_index("id")


def k24_text(row, v, tri):
    head = "抜けた線の帯に戻り、線の側にひげ(実体の半分以上)を残して帯の外で終えた足を見た(K40の上の足の帯とは別)。"
    t = k24_table(); i = row["id"]
    if tri or i not in t.index or "touch_t" not in t.columns:
        return head + (v.get("K24_why") or "記録なし")
    r = t.loc[i]
    if not r.touch_t: return head + f"抜け {jst(r.brk_t)} の後、帯に戻った足が無い"
    got = f"有: {jst(r.first_t)}" + (f"〜{jst(r.last_t)}" if r.last_t != r.first_t else "") if r.first_t else "無い"
    return head + f"抜け {jst(r.brk_t)}→帯(±{r.band_pips}pips、{r.band_tf}足)に戻った {jst(r.touch_t)}→返した {jst(r.back_t)} の間の5分足に、{got}(日本時間)"


EMPTY = re.compile(r"^$|記録なし|値段なし|値段が無い|=\s*$|=-(?![0-9])|None|\bnan\b|帯\s*〜|^\S{0,3}$")


def one(i):
    row, v, e, q = reasons(i)
    return i, row, v, q, (flows(v), words(v))


def main():
    import multiprocessing as mp
    import time
    t0 = time.time(); M = context()[0]; rows, bad, pairs = [], {}, []
    with mp.get_context("fork").Pool(3) as pool: got = pool.map(one, list(M.index), chunksize=50)
    for i, row, v, q, pair in got:
        for k in ITEMS:
            rows.append((i, k, row[k], q[k]))
            body = re.sub(r"^\[まとめで [^\]]*\] ", "", q[k])
            if row[k] == "○" and EMPTY.search(body): bad.setdefault(k, []).append((i, row["形"], body[:80]))
        pairs.append(pair)
    X = pd.DataFrame(rows, columns=["id", "item", "answer", "reason"])
    head = "# 実験。観測専用 / 売買未使用。手順CT。45項目の短い理由(○×は step_cm_trades のまま)。作り方 ../code/step_ct_reasons.py\n"
    (TAB / "step_ct_reasons.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    C = [dict(check="○なのに根拠が空・記録なし", item=k, n=len(bad.get(k, [])), detail=str(bad.get(k, [])[:3])) for k in ITEMS]
    for j, n in enumerate(TFJ):
        s = pd.Series([f"K07 {a[j]} / K13 {b[j]}" for a, b in pairs]).value_counts().to_dict()
        opp = s.get("K07 上 / K13 下げ", 0) + s.get("K07 下 / K13 上げ", 0)
        C.append(dict(check="K07とK13の向きが逆の行", item=n, n=opp, detail=str(s)))
    pd.DataFrame(C).to_csv(TAB / "step_ct_reasons_check.csv", index=False)
    print("行", len(M), "○なのに根拠なし", {k: len(x) for k, x in bad.items()})
    for c in C[len(ITEMS):]: print(c["item"], c["n"], c["detail"])
    for k, x in bad.items(): print(k, x[:3])
    print(f"{time.time() - t0:.0f}秒")


if __name__ == "__main__":
    main()
