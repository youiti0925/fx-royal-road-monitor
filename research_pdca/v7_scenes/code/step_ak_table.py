"""実験。観測専用 / READY通知不可 / 売買未使用。手順AK(D50の続き): step_aj の表に波の形と戻りの列を足すだけ。止める条件は足さない。勝ち負けは数えない。
python -B step_ak_table.py"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepakg", HERE / "code/step_ag_table.py")
S, read, np, pd, END, CACHE, TAB = G.S, G.read, G.np, G.pd, G.END, G.CACHE, G.TAB
NEW = ("k31_wave_clean k31_wave_over_pips k31_wave_max_px k31_wave_max_t k31_wave_min_px k31_wave_min_t k31_wave_bars4h k31_wave_minutes "
       "k31_retr_max_pct k31_over786 k31_over100 k31_now_pct k31_dist_pips k31_dist_over_h4atr k31_dist_over_leg k31_touch_bars15 k31_turned").split()
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AK: 手順AJ の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。K31・K29 の答えは変えていない。勝ち負けは計算していない)。波が無い行は空。\n"
        "# wave_clean/over/max/min=始点の時刻から終点の時刻までの5分足(両端を含む。5分足が無い昔の分は4時間足)の高値・安値。bars4h=その間(始点の足の後から終点の足まで)の5分足の本数÷48(休みの時間は入らない)。minutes=時刻の差(休みも入る)。\n"
        "# retr_max_pct=K31 の文の数字(整数)。over786/over100=終点の後の5分足のひげまでで計算した値が 78.6%/100% 以上。now_pct=今の終値の戻り。touch_bars15=終点の後で最後に帯に触れた15分足が何本前か(作りかけも数える。0=今)。\n"
        "# turned=帯に触れた後で今の終値が帯の外の波の向き側なら○、帯の中なら空、触れていない・反対側は×。\n")


DIFF = []


def extra(d, r, why):
    out = {k: "" for k in NEW}
    if r.k31_leg_from_t == "": return out
    T = np.datetime64(r.time_utc, "ns"); n5 = d.n_at("M5", T); _o5, h5, l5, c5 = (v[:n5] for v in d.arr["M5"]); e5 = d.end["M5"][:n5]
    t0, t1 = np.datetime64(r.k31_leg_from_t, "ns"), np.datetime64(r.k31_leg_to_t, "ns"); p0, p1 = float(r.k31_leg_from_px), float(r.k31_leg_to_px)
    st = 1 if p1 > p0 else -1; size = st * (p1 - p0)
    n4 = d.n_at("H4", T); old = np.flatnonzero(d.end["H4"][:n4] <= e5[0])   # 5分足が無い昔の分は4時間足(波を読む側と同じ扱い)
    E = np.concatenate([d.end["H4"][:n4][old], e5]); H = np.concatenate([d.arr["H4"][1][:n4][old], h5]); Lw = np.concatenate([d.arr["H4"][2][:n4][old], l5])
    Cl = np.concatenate([d.arr["H4"][3][:n4][old], c5]); w = np.concatenate([np.ones(len(old)), np.full(n5, 1 / 48)])    # w=4時間足の何本分か
    i = int(np.searchsorted(E, t0, "left")); j = int(np.searchsorted(E, t1, "right")); assert i < j and E[i] - t0 < np.timedelta64(3, "D"), (r.id, t0, t1, E[i])
    hi, lo = i + int(np.argmax(H[i:j])), i + int(np.argmin(Lw[i:j])); top, bot = float(H[hi]), float(Lw[lo]); bars = float(w[i + 1:j].sum())
    over = max(0.0, top - max(p0, p1), min(p0, p1) - bot) * 100
    after = (Lw if st > 0 else H)[j:]; pb = float(Cl[j - 1])
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    depth = st * (p1 - pb) / size; now = float(c5[n5 - 1]); shown = int(G.WAVE.search(why.split(" / 参考")[0])[7])
    if abs(100 * depth - shown) > 1.0:                                     # 終点が5分足より前の波だけ起きる(items.py 518行が先の足を読む)
        assert t1 < e5[0], (r.id, depth, shown); DIFF.append((r.id, str(t1)[:16], round(100 * depth), shown))
    dist = float(r.k31_dist); blo, bhi = float(r.k31_lo), float(r.k31_hi)
    _o, h, l, c, e = G.bars(d, "M15", T); k = np.flatnonzero((l <= bhi + 1e-9) & (h >= blo - 1e-9) & (e > t1))
    touched = len(k) > 0; inside = blo - 1e-9 <= now <= bhi + 1e-9
    turned = "" if inside else G.yn(touched and (now > bhi if st > 0 else now < blo))
    out.update(k31_wave_clean=G.yn(over <= 1e-7), k31_wave_over_pips=f"{over:.1f}", k31_wave_max_px=f"{top:.3f}", k31_wave_max_t=str(E[hi])[:16], k31_wave_min_px=f"{bot:.3f}", k31_wave_min_t=str(E[lo])[:16],
               k31_wave_bars4h=f"{bars:.2f}", k31_wave_minutes=str(int((t1 - t0) / np.timedelta64(1, "m"))), k31_retr_max_pct=str(shown),
               k31_over786=G.yn(depth >= .786 - 1e-9), k31_over100=G.yn(depth >= 1 - 1e-9), k31_now_pct=f"{100 * st * (p1 - now) / size:.1f}", k31_dist_pips=f"{dist:.1f}",
               k31_dist_over_h4atr=f"{dist / float(r.k31_h4_atr_pips):.2f}", k31_dist_over_leg=f"{dist / (100 * size):.3f}",
               k31_touch_bars15=str(len(c) - 1 - int(k[-1])) if touched else "", k31_turned=turned)
    return out


if __name__ == "__main__":
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    counts = []
    for name, label in (("halfyear", "半年分"), ("2y_extra", "追加2年分"), ("131", "131回(直す前のプログラムが見つけた場面)")):
        A = G.read_tab(TAB / ("step_aj_131.csv" if name == "131" else f"step_aj_{name}.csv.gz")); assert A.time_utc.max() < END
        W = G.source(name).set_index("id")
        R = pd.concat([A, pd.DataFrame([extra(d, r, W.loc[r.id].K31_why) for r in A.itertuples()], columns=NEW)], axis=1)
        assert R[A.columns].equals(A) and len(R) == len(A)
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
        if name == "131": (TAB / "step_ak_131.csv").write_text(text)
        else: (TAB / f"step_ak_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        print(label, "戻り%が題の数字と1超ちがう行", len(DIFF), "例(id, 終点, 過去の足だけの値, 題の値)", DIFF[:3]); DIFF.clear()
        Q = R[R.K31 == "○"]; b = Q.k31_wave_bars4h.astype(float); key = ["k31_leg_from_t", "k31_leg_to_t"]
        waves = lambda x: len(x.drop_duplicates(key))
        for item, x in (("K31○", Q), ("wave_clean○", Q[Q.k31_wave_clean == "○"]), ("wave_clean×", Q[Q.k31_wave_clean == "×"]), ("bars4h 1未満", Q[b < 1]),
                        ("bars4h 1以上3未満", Q[(b >= 1) & (b < 3)]), ("bars4h 3以上", Q[b >= 3]), ("over786○", Q[Q.k31_over786 == "○"]), ("over100○", Q[Q.k31_over100 == "○"])):
            counts.append(dict(source=label, item=item, rows=len(x), waves=waves(x)))
    C = pd.DataFrame(counts); C.to_csv(TAB / "step_ak_counts.csv", index=False); print(C.to_string(index=False))
