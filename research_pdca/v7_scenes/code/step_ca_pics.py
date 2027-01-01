"""実験。観測専用 / READY通知不可 / 売買未使用。手順CA の絵6枚(遅れの原因3・C の後に伸びた1・三角の両側2)。5分足と1分足。入る時刻より後は描かない
(三角の両側は、後の方の入る時刻まで)。損切り・利確は描かない。FINAL32 の最後の20の番号は使わない。
python3 -B step_ca_pics.py 1 2 ..(描く番号)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parents[1]
def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
P = _load("v7capw", HERE / "code/step_bw_pics.py"); CA = _load("v7cabuild", HERE / "code/step_ca_build.py")
np, pd, NS, MIN, K, read = CA.np, CA.pd, CA.NS, CA.MIN, CA.K, CA.read
m1, m5, panel, F = P.m1, P.m5, P.panel, P.F
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ca"
GOLD, BLACK, GREY, RED, BLUE, PURPLE = P.GOLD, P.BLACK, P.GREY, P.RED, P.BLUE, (122, 60, 160)
_ln = next(v for v in (HERE / "FINAL32.md").read_text().split("\n") if v.startswith("- 最後の 20"))
KEEP = set(re.findall(r"[RX]\d{4}|BL\d{4}", _ln))
jst = lambda t: str(pd.Timestamp(t) + pd.Timedelta(hours=9))[5:16]
e5 = m5["e"]
at5 = lambda t: int(np.searchsorted(e5, NS(t), "left"))
at1 = lambda t: int(np.searchsorted(m1["s"], NS(t), "left"))


def save(no, heads, p5, p1):
    im = Image.new("RGB", (1200, 820), (255, 255, 255)); g = ImageDraw.Draw(im)
    for k, t in enumerate(heads): g.text((8, 4 + 21 * k), t, font=F[17] if k == 0 else F[14], fill=BLACK)
    panel(g, m5, box=(4, 92, 1196, 520), **p5)
    if p1: panel(g, m1, box=(4, 526, 1196, 816), **p1)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CA_{no}.png"; im.quantize(64, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
    assert p.stat().st_size <= 300_000; print(p.name, p.stat().st_size)


def main(nos):
    R = CA.rd(CA.TABLE.name); assert len(KEEP) == 20
    R = R[~R.id.isin(KEEP)]; rs = np.random.RandomState(20270105)
    I = CA.inputs(); d = CA.A.load()[2]; rows = {x.id: (x, r) for x, r in K.all_rows()}
    late = R.late_bars.astype(int); short = (late >= 2) & (late <= 12)
    picks = [rs.choice(R[short & R.late_cause.str.startswith("B")].id), rs.choice(R[(late >= 1) & (late <= 12) & R.late_cause.str.startswith("A")].id),
             rs.choice(R[short & R.late_cause.str.startswith("D 三角の元の決まり: 足の途中")].id),
             rs.choice(R[(R.ext_mark == "○") & (pd.to_numeric(R.ext_after_c_unit, errors="coerce") > 1.5) & (R.bk4_start_ng == "×")].id)]
    bl = I["bl"]; tp = []
    for name, g in R[R.tri_pair != ""].groupby("tri_pair"):
        g = g.sort_values("brk")
        two = g.drop_duplicates("向き")
        if len(two) == 2:
            a, b = two.sort_values("brk").id
            span = (NS(R.set_index("id").brk[b]) - NS(bl.loc[a].found_t)) / MIN / 5
            if 5 < span <= 300: tp.append((name, a, b))
    picks += [tp[k] for k in rs.choice(len(tp), 2, replace=False)]
    R = R.set_index("id", drop=False)
    de = d.end["M5"]
    di = lambda f: (lambda j: f(int(np.searchsorted(de, e5[j], "left"))))      # 絵の足の番号 -> 計算の足の番号
    for no in nos:
        z = picks[no - 1]
        if no <= 4:
            i = z; q = R.loc[i]; sg = 1 if q["向き"] == "買い" else -1; T = NS(q["入る時刻_utc"]); tri = q["形"] == "三角"
            n5 = int(np.searchsorted(e5, T, "right")); n1 = at1(T)
            if tri:
                y = bl.loc[i]; tf = y.tf; end = d.end[tf]; tag = "upper" if sg > 0 else "lower"
                ia, ib = (int(np.searchsorted(end, NS(y[f"{tag}_{k}_t"]), "left")) for k in "ab"); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib, (pb - pa) / (ib - ia))
                line = lambda j, ln=ln, tf=tf: float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, j))))
                name = f"三角の{'上' if sg > 0 else '下'}の線({tf})"
            else:
                x, r = rows[i]; _k, line, _s = K.row_line(d, NS(x.time_utc), r, sg); name = r.name
            line = di(line)
        if no <= 3:
            ic, ib, kn = at5(q.cross_t), at5(q.brk), at5(q.line_known_t)
            mk = [(ic, float(m5["h" if sg > 0 else "l"][ic]), "線の先の最初", BLUE, sg > 0), (ib, float(m5["l"][ic:ib + 1].min() if sg > 0 else m5["h"][ic:ib + 1].max()), "表の抜け(brk)", RED, sg < 0)]
            lines = [(GOLD, line)]
            if q.late_cause.startswith("B"):
                L = line(ib); lines.append((GREY, L + sg * read.Z))
            a = max(0, min(ic, kn if ib - kn < 60 else ic) - 14); i0 = at1(e5[max(ic - 3, 0)])
            if ic <= kn: mk.append((kn, float(line(kn)), "線が分かった足", PURPLE, sg < 0))
            why = {"B": "灰色の線 = 線から3pips。元の決まりは、終値がここより先に出た足を抜けにする。brk_fix は表の時刻のまま",
                   "A": "山谷が確定するまで線が引けない。遅いのが正しい。brk_fix は表の時刻のまま",
                   "D": "三角の元の決まりは、その三角の時間足(15分足)の終値で数える。5分足が先に出ても抜けにしない"}[q.late_cause[0]]
            heads = [f"CA {no}  {i}  {q['向き']}  {name}  遅れ {q.late_bars}本", f"原因: {q.late_cause}", why]
            save(no, heads, dict(i0=a, i1=n5, title="5分足(日本時間。入る時刻まで)", marks=mk, lines=lines),
                 dict(i0=max(i0, n1 - 240), i1=n1, title="1分足", marks=[], lines=[(GOLD, float(line(ib)))]))
        elif no == 4:
            k5 = I["k5"].loc[i]; ic_, eD = at5(k5.C_t), at5(k5.D_t); far = m5["h"] if sg > 0 else m5["l"]
            seg = far[ic_ + 1:eD + 1] * sg; j = ic_ + 1 + int(np.argmax(seg))
            mk = [(at5(k5[f"{k}_t"]), float(k5[f"{k}_px"]), k, BLACK if k == "D" else BLUE, ((k == "B") == (sg > 0)) and k != "D") for k in "ABCD"] + [(j, float(far[j]), "C の後に B より先(一番先)", RED, sg > 0)]
            heads = [f"CA 4  {i}  {q['向き']}  {name}", f"C の後に B より先へ {q.ext_after_c_unit} 本分({q.ext_after_c_pips}pips)。4点は場面の時刻まで", "B は C の足より前までの一番遠い所なので、この伸びは B に入らない"]
            save(4, heads, dict(i0=max(0, at5(k5.A_t) - 8), i1=n5, title="5分足(日本時間。入る時刻まで)", marks=mk, lines=[(GOLD, line)]),
                 dict(i0=max(at1(k5.B_t) - 20, n1 - 240), i1=n1, title="1分足", marks=[], lines=[(GOLD, float(line(eD)))]))
        else:
            name, a_, b_ = z; lines = []; mk = []; lo5 = 10 ** 9
            T = NS(R.loc[b_]["入る時刻_utc"]); n5 = int(np.searchsorted(e5, T, "right")); seen = set(); heads = []
            for i, col, word in ((a_, BLUE, "先の抜け"), (b_, RED, "後の抜け")):
                y = bl.loc[i]; q = R.loc[i]; sg = 1 if q["向き"] == "買い" else -1; tf = y.tf; end = d.end[tf]
                for tag in ("upper", "lower"):
                    ia, ib = (int(np.searchsorted(end, NS(y[f"{tag}_{k}_t"]), "left")) for k in "ab"); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib, (pb - pa) / (ib - ia))
                    key = (tf, y[f"{tag}_a_t"], y[f"{tag}_b_t"])
                    if key not in seen: seen.add(key); lines.append((col, di(lambda j, ln=ln, tf=tf: float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, j)))))))
                    lo5 = min(lo5, int(np.searchsorted(e5, end[ia], "left")))
                j = at5(q.brk); mk.append((j, float(m5["c"][j]), f"{word} {i} {q['向き']}", col, sg > 0))
                heads.append(f"{word}: {i} {q['向き']} {jst(q.brk)} 見つけた {jst(y.found_t)}  {'青' if col == BLUE else '赤'}の線(2本が同じ線は青だけ)")
            a = max(lo5 - 5, at5(R.loc[a_].brk) - 120)
            save(no, [f"CA {no}  {name}  三角の両側({bl.loc[a_].tf})。片方の線が同じで、抜けた側が反対の2行(別の行として残っている)"] + heads,
                 dict(i0=a, i1=n5, title="5分足(日本時間。後の方の入る時刻まで)", marks=mk, lines=lines), None)
    print(picks)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
