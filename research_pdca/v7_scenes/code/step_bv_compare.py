"""実験。観測専用 / READY通知不可 / 売買未使用。手順BV(3): 別の目の答え(step_bv_check)と今の表を照らし、違いを分ける。
先に今の表の「書いてある決まり」を作り直し、作り直しが今の答えと合う行だけを ウ(決まりの選び方の違い)にする。合わない行は 未確認。勝ち負けは計算しない。
python -B step_bv_compare.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bvc", HERE / "code/step_bv_check.py")
V = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(V)
np, pd, TAB, OK, NG, mk, rd = V.np, V.pd, V.TAB, V.OK, V.NG, V.mk, V.read_csv
PAIR = ("halfyear", "2y_extra")


def wilder(b):
    pc = np.r_[np.nan, b["c"][:-1]]
    t = np.fmax(b["h"] - b["l"], np.fmax(abs(b["h"] - pc), abs(b["l"] - pc)))
    return pd.Series(t).ewm(alpha=1 / 14, adjust=False).mean().values


def both(name, cols):
    return pd.concat([rd(TAB / name.format(p), usecols=["id"] + cols) for p in PAIR]).set_index("id")


def main():
    B = V.all_bars(V.minutes()); b5 = B["M5"]; W = {tf: wilder(B[tf]) for tf in B}; S = V.scene_inputs()
    mine = rd(TAB / "step_bv_rows.csv.gz").set_index("id"); mm = rd(TAB / "step_bv_main.csv.gz").set_index("id")
    cur = rd(TAB / "step_bm2_items.csv.gz", usecols=["id", "K24", "K28", "K43", "K53", "K54"]).set_index("id")
    tri = rd(TAB / "step_bm2_items_tri.csv.gz", usecols=["id", "K53", "K54"]).set_index("id")
    bb = rd(TAB / "step_bb_royal_rows.csv.gz", usecols=["id", "K24", "brk_t", "confirm_t", "touch_t", "back_t"]).set_index("id")
    b3 = both("step_ba3_{}.csv.gz", ["s6_px", "s6_ok"])
    out = []; info = {}

    def add(i, item, table, now, my, cls, why):
        out.append(dict(id=i, item=item, table=table, current=now, mine=my, cls=cls, why=why))
    for r in S:
        i = r["id"]; T = np.datetime64(r["time"], "ns"); sg = r["sg"]; ln = V.line_of(B, r); b = ln.b; y = bb.loc[i]; m = mine.loc[i]; c = cur.loc[i]
        ix = lambda t: int(np.searchsorted(b5["end"], np.datetime64(t, "ns"), "left"))
        lv = lambda j: float(ln.at(int(np.searchsorted(b["end"], b5["end"][j], "left"))))
        brk, conf, touch, back = (ix(y[k]) for k in ("brk_t", "confirm_t", "touch_t", "back_t")); n5 = V.n_at(b5, T)
        # ---- K24: 今の列(戻りの後、帯に届き終値が外、線の側のひげが実体の0.5倍以上)を作り直す ----
        w = 0.25 * W[r["tf"]][V.n_at(b, T) - 1]; left = tch = None
        for j in range(brk, n5):
            if left is None:
                if sg * (b5["c"][j] - lv(j)) > w + 1e-9: left = j
            elif j > conf and sg * (b5["l" if sg > 0 else "h"][j] - lv(j)) <= w + 1e-9: tch = j; break
        hit = False
        for j in ([] if tch is None else range(tch, back + 1)):
            o, h, l, cl = (float(b5[k][j]) for k in "ohlc"); wick = (min(o, cl) - l) if sg > 0 else (h - max(o, cl))
            if sg * ((l if sg > 0 else h) - lv(j)) <= w + 1e-9 and sg * (cl - lv(j)) > w + 1e-9 and wick > 1e-9 and wick >= 0.5 * abs(cl - o) - 1e-9: hit = True
        again = "まだ" if tch is None else mk(hit)
        if c.K24 != m.K24_bv:
            ok = again == c.K24
            add(i, "K24", "bm2(今の列)", c.K24, m.K24_bv, "ウ" if ok else "未確認", "戻りの後のひげの形 と 直近12本の反転の足。帯の足と範囲の数字が資料に無い" if ok else f"今の決まりを作り直すと {again} で今の答えと合わない")
        # ---- K24: royal の列 ----
        if y.K24 != m.K24_bv:
            names = []
            if y.K24 == NG:
                for tfk, b_ in (("5分", b5), ("15分", B["M15"])):
                    js = range(touch, back + 1) if tfk == "5分" else range(V.n_at(b_, b5["end"][touch] - np.timedelta64(1, "ns")), V.n_at(b_, T))
                    for j in js:
                        if b_["end"][j] in (b5["end"][brk], b5["end"][conf]): continue
                        got = V.reversal(b_, j, sg)
                        if got: names.append(got)
                if not names: cls, why = "ウ", "戻った足より後に反転の足が無い(私は戻りの前の足も数える。範囲は資料に無い)"
                elif all(n == "はらみ足" for n in names): cls, why = "ウ", "範囲内の反転の足がはらみ足だけ(手順6の一覧にはあるが royal は数えない。K24 の文に名前は無い)"
                else: cls, why = "未確認", "範囲内に私の決まりの反転の足がある。royal の足の決まり(大きさの数字)は作り直していない"
            else: cls, why = "未確認", f"royal の決まりは全部は作り直していない(royal {y.K24} / 私 {m.K24_bv})"
            add(i, "K24", "royal", y.K24, m.K24_bv, cls, why)
        # ---- K28 ----
        if r["type"] != "5":
            k = conf
            a = W["M5"]; d = lambda j: sg * (b5["c"][j] - lv(j))
            again = mk(any(d(j) >= 0.3 * a[j] - 1e-9 for j in range(max(k - 300, 0), k)) and sg * (b5["c"][k] - b5["c"][k - 1]) > 1e-9 and d(k) > 0 and not any(d(j) <= -0.3 * a[j] for j in range(k + 1, n5)))
        else: again = ""
        if c.K28 != m.K28_bv:
            ok = again == c.K28
            add(i, "K28", "royal=bm2", c.K28, m.K28_bv, "ウ" if ok else "未確認", "抜けを見る足と ATR が違う(今=5分足と 5分の Wilder ATR、私=線の足と単純 ATR)" if ok else "行の線の種類が場面の表と合わない(私の線の引き当てか、表の種類か、分けられない)")
        # ---- K43 ----
        again = mk(touch > conf and sg * b5["c"][back] > sg * b5["h" if sg > 0 else "l"][back - 1] + 1e-9)
        if c.K43 != m.K43_bv:
            n_ = m.k43_returns; dp = m.k43_depth_atr
            part = []
            if r["type"] != "5":
                if n_ in ("", "0"): part.append("戻り0回(私の帯・線の足の抜けでは戻りが無い)")
                elif int(float(n_)) > 2: part.append("戻り3回以上")
                if dp and not 0.3 <= float(dp) <= 1.0: part.append("深さが0.3〜1.0の外")
                if m.k43_bounce == NG: part.append("反発の足なし")
                if not part: part.append("線の足では抜けが確かでない")
            ok = again == c.K43 and r["type"] != "5"
            add(i, "K43", "royal=bm2", c.K43, m.K43_bv, "ウ" if ok else "未確認", "・".join(part) + "。今の答えは深さ・回数を入れない(資料は「理想」、CORE は数字を条件の形で書く)" if ok else "線の種類が合わない")
        # ---- K53・K54(行の s6) ----
        if b3.loc[i].s6_ok == "置ける":
            v = float(b3.loc[i].s6_px); line = float(ln.at(V.now_i(b, T))); a5 = W["M5"][n5 - 1]
            if r["type"] == "1": q = sg * (line - v) >= 0.5 * a5 - 6e-4
            elif r["type"] in ("4", "5"): q = sg * (line - v) > 1e-6
            else: q = sg * (float(r["b_px"]) - v) > 1e-6
            info[i] = mk(q)
    # ---- 主の行の K53・K54 ----
    for i, m in mm.iterrows():
        c = tri.loc[i] if i in tri.index else cur.loc[i]
        if c.K53 != m.K53_bv:
            if i in tri.index: add(i, "K53", "bm2 三角", c.K53, m.K53_bv, "未確認", "三角の式は作り直していない")
            elif info.get(i) != c.K53: add(i, "K53", "bm2", c.K53, m.K53_bv, "未確認", "今の式を作り直すと合わない(境目の丸め・ATR の可能性)")
            elif "二つの" in m.kind: add(i, "K53", "bm2", c.K53, m.K53_bv, "ウ", "二つの山・底: 今は2つ目の山(底)の外を求める。私は直近の押し(戻り)の外。資料の一覧に二つの山・底は無い")
            else: add(i, "K53", "bm2", c.K53, m.K53_bv, "ウ", "斜めの線: 今は行の時刻の線と5分ATR、私は入る時刻の線と線の足のATR。どちらも資料に無い")
        if c.K54 != m.K54_bv: add(i, "K54", "bm2", c.K54, m.K54_bv, "ウ", "山谷の定義で同じ値を認めるか(認めると一致)。資料に定義が無い")
    D = pd.DataFrame(out)
    # ---- (ア) 私の K24: 抜けた足・確かめた足そのもの(を含む15分足)を反転の足に数えた。その足を除くと反転の足が無い行 ----
    byid = {r["id"]: r for r in S}; cache = {}

    def own_left(i):
        if i not in cache:
            r = byid[i]; T = np.datetime64(r["time"], "ns"); sg = r["sg"]; ln = V.line_of(B, r); m = mine.loc[i]; found = False
            if m.k24_reach_t:
                first = np.datetime64(m.k24_reach_t.replace(" ", "T"), "ns")
                for tfk in ("M5", "M15"):
                    b_ = B[tfk]
                    a = int(np.searchsorted(b_["end"], first if tfk == "M5" else first - np.timedelta64(1, "ns"), "left" if tfk == "M5" else "right"))
                    for j in range(a, V.n_at(b_, T)):
                        span = np.timedelta64(5 if tfk == "M5" else 15, "m")
                        itself = any(b_["end"][j] - span < np.datetime64(bb.loc[i][k], "ns") <= b_["end"][j] for k in ("brk_t", "confirm_t"))      # 抜けた足・確かめた足そのもの(を含む15分足)
                        if V.reversal(b_, j, sg) and not itself: found = True
            cache[i] = found
        return cache[i]
    wrong = (D["item"] == "K24") & (D.mine == OK)
    wrong &= pd.Series([bool(w) and not own_left(i) for i, w in zip(D.id, wrong)], index=D.index)
    D.loc[wrong, "cls"] = "ア"; D.loc[wrong, "why"] = "私の読み違い: 反転の足に、抜けた足・確かめの足そのものを数えた(除くと反転の足が無い)"
    fixed = [i for i in mine.index if mine.loc[i].K24_bv == OK and not own_left(i)]
    V.save("step_bv_k24_fix.csv.gz", pd.DataFrame(dict(id=mine.index, K24_bv_fix=[NG if i in set(fixed) else mine.loc[i].K24_bv for i in mine.index])))
    print("私の K24 ○→× に直す行", len(fixed))
    V.save("step_bv_diff.csv.gz", D)
    g = D.groupby(["item", "table", "current", "mine", "cls"]).size().reset_index(name="rows"); g.to_csv(TAB / "step_bv_counts.csv", index=False)
    print(g.to_string(index=False)); print(D.groupby(["item", "table", "cls"]).size())
    print(D[D.item == "K24"].groupby(["table", "cls", "why"]).size().to_string())


if __name__ == "__main__":
    main()
