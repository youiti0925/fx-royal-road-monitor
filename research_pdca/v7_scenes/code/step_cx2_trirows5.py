"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。三角の確かめ後 89 行 -> tables/step_cx2_trirows5.csv.gz(trirows4 は書き換えない)。
K40(主): 反転の足の決め方(I.rev_candle か入る向きの色のはらみ足)・帯・15分足は線の行の step_bs_k40.one と同じ。見る範囲だけ=今の抜けの始まり(外へ出た足)より後〜入る時刻。
抜けた足(外へ出た足・0.3ATRに届いた足)と確かめた足は数えない。K41 は線の行と同じ(K40○ならその足の名前、ほかは今の5分足)。
K40_s2(比べる列): 反転の足を step_cz_k24t.one の印の足にした答え。K59=まだ。逆向きの足=step_ck_facts と同じ決まり。
python -B code/step_cx2_trirows5.py build / cut i n(絵は step_cx3_k40pics.py)"""
import gzip
import importlib.util
import io
import re
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


R3 = _load("tr5r3", "step_cx2_trirows3.py"); rd, np, pd, K, D, K24 = R3.rd, R3.np, R3.pd, R3.K, R3.D, R3.K24
BK = _load("tr5bk", "step_bs_k40.py")
OK, NG, UNK, DK, NA = "○", "×", "まだ", "分からない", "対象外"
OUTTAB = TAB / "step_cx2_trirows5.csv.gz"
COLS = ("K40", "K40_why", "K40_bar_t", "K40_bar_tf", "K40_bar_name", "K40_zone", "K40_zone_lo", "K40_zone_hi", "K40_bars_n", "K41", "K41_name", "K41_colour",
        "K40_s2", "K40_s2_why", "K40_s2_bar_t", "K40_s2_bar_name", "K40_s2_zone", "K40_s2_sign_n", "逆向きの足", "逆向きの足_why")


def zones(C, x):
    """step_bs_k40.one の Z と同じ。"""
    d = C.d; read = BK.read; T = np.datetime64(x["入る時刻_utc"][:16], "ns"); sg = 1 if x["向き"] == "買い" else -1
    w = read.wave_big(d, "H4", T)
    Z = [(w["band_lo_px"], w["band_hi_px"], "4時間足の戻りの帯")] if w["ok"] and w["dir"] == sg else []
    Z += [(float(v["px"]) - read.Z, float(v["px"]) + read.Z, "4時間足の線") for v in BK.h4_px(d, T)]
    Z += [(float(p) - read.Z, float(p) + read.Z, "日足の山谷") for p in read.upper_swings(d, T, "H4")[0]]
    return [(float(lo), float(hi), n) for lo, hi, n in Z]


def pick_zone(hits, t, sg):
    """step_bs_k40.one の cols と同じ選び方: 一番新しい足、帯は足の入る向きと逆の端に一番近い物。hits = [(閉じた時刻, 足の名前, candle, 帯)]"""
    last = max(h[0] for h in hits); tip = lambda k: k["l"] if sg > 0 else k["h"]
    return min((h for h in hits if h[0] == last), key=lambda h: (abs(tip(h[2]) - (h[3][0] + h[3][1]) / 2), h[3][2]))


def main_k40(C, x, dec_t, brk, Z):
    """-> (○/×/分からない, 当たった足 or None, 数えた足 [(閉じた時刻, 足の名前, candle)])"""
    d = C.d; I = BK.I; sg = 1 if x["向き"] == "買い" else -1; T = np.datetime64(x["入る時刻_utc"][:16], "ns"); b = C.J.b5
    X = dict(d=d, sg=sg); n5 = d.n_at("M5", T); n15 = d.n_at("M15", T); e5 = d.end["M5"]
    ix = lambda t: int(np.searchsorted(e5, np.datetime64(t, "ns"), "left"))
    o_ = ix(b["end"][brk]); dec = ix(dec_t); conf = {dec + 1} if dec + 1 < n5 else set()
    skip = {o_, dec} | conf
    a = int(np.searchsorted(d.end["M15"], e5[o_], "left"))
    got = [(5, "5分足", k) for k in (I._m5(X, o_ + 1, n5) if o_ + 1 < n5 else [])] + [(15, "15分足", k) for k in (I._m15(X, a, n15) if a < n15 else [])]
    bars = sorted([(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, sk in I._flag(X, got, skip) if not sk], key=lambda q: (q[0], q[1]))
    bars = [(end, tfj, k) for end, _m, tfj, k in bars]
    if not bars: return R3.UNK, None, bars                       # 戻って反転する足がまだ出ていない(K24 の「まだ」と同じ)
    if not Z: return DK, None, bars
    hits = [(end, tfj, k, z) for end, tfj, k in bars if I.rev_candle(k, sg) or ("はらみ足" in k["names"] and k["colour"] == sg)
            for z in Z if k["l"] <= z[1] + BK.EPS and k["h"] >= z[0] - BK.EPS]
    return (OK, pick_zone(hits, None, sg), bars) if hits else (NG, None, bars)


def answer(C, x, old_k41, old_name, dec_t):
    r = C.k24(x); b = C.J.b5; sg, brk, n = r["sg"], r["brk"], r["n"]; Z = zones(C, x); eps = BK.EPS
    stamp = lambda j: str(b["end"][j])[:16]
    o = dict(K40_bar_t="", K40_bar_tf="", K40_bar_name="", K40_zone="", K40_zone_lo="", K40_zone_hi="", K41=old_k41, K41_name=old_name, K41_colour="")
    ans, hit, bars = main_k40(C, x, dec_t, brk, Z); n5m = sum(t == "5分足" for _e, t, _k in bars); n15m = len(bars) - n5m
    head = f"外へ出た足より後で数える足(抜けた足・確かめた足を除く) 5分足 {n5m} 本・15分足 {n15m} 本、上の足の帯 {len(Z)} 本。"
    o.update(K40=ans, K40_bars_n=str(len(bars)))
    if ans == R3.UNK:
        o["K40_why"] = head + "抜けた足と確かめた足しか無い。戻って反転する足はまだ出ていない → まだ"
    elif ans == DK:
        o["K40_why"] = head + "上の足の帯が 1 本も無い → 分からない"
    elif ans == OK:
        end, tfj, k, z = hit; name = "・".join(k["names"]) or "入る向きの片側のひげ"
        o.update(K40_why=head + f"{str(end)[:16]}(UTC) の{tfj}({name})が「{z[2]}」{z[0]:.3f}〜{z[1]:.3f} に重なる → ○", K40_bar_t=str(end)[:16], K40_bar_tf=tfj, K40_bar_name=name, K40_zone=z[2],
                 K40_zone_lo=f"{z[0]:.3f}", K40_zone_hi=f"{z[1]:.3f}", K41=OK, K41_name=name, K41_colour="入る向き" if k["colour"] == sg else "逆の色" if k["colour"] == -sg else "同値")
    else:
        touch = any(k["l"] <= z[1] + eps and k["h"] >= z[0] - eps for _e, _t, k in bars for z in Z)
        o["K40_why"] = head + ("帯に重なる足はあるが反転の足でない" if touch else "帯に重なる足が無い") + " → ×"
    # ---- K40_s2: K24 の印の足 ----
    signs = {}
    for j, k in r["_signs"]:
        signs.setdefault(j, []).append(K24.KIND[k])
    hits = [(b["end"][j], "5分足", dict(l=b["l"][j], h=b["h"][j], j=j), z) for j in signs for z in Z if b["l"][j] <= z[1] + eps and b["h"][j] >= z[0] - eps]
    nb = n - brk - 1
    o.update(K40_s2_bar_t="", K40_s2_bar_name="", K40_s2_zone="", K40_s2_sign_n=str(len(signs)))
    head = f"反転の足 = K24 の印の足 {len(signs)} 本(外へ出た足より後の 5 分足 {nb} 本から)。"
    if nb == 0 or not Z:
        o.update(K40_s2=DK, K40_s2_why=head + "足か帯が無い → 分からない")
    elif hits:
        _e, _t, k, z = pick_zone(hits, None, sg)
        o.update(K40_s2=OK, K40_s2_why=head + f"{stamp(k['j'])}(UTC) が「{z[2]}」に重なる → ○", K40_s2_bar_t=stamp(k["j"]), K40_s2_bar_name="・".join(signs[k["j"]]), K40_s2_zone=f"{z[2]} {z[0]:.3f}〜{z[1]:.3f}")
    else:
        why = ("印の足が上の足の帯に重ならない" if signs else "線の帯に戻っていない(K24 まだ)" if r["_start"] is None else "線の帯に戻ったが印の足が無い(K24 ×)")
        o.update(K40_s2=NG, K40_s2_why=head + why + " → ×")
    opp = []
    for j in range(brk + 1, n):                                     # checks.against_candle と同じ: 逆の色で実体 ATR1倍以上、か、逆向きのひげが実体より長い
        c = C.J.candle(j)
        if c["colour"] != sg and c["colour"] != 0 and c["body"] >= 1.0 - 1e-9: opp.append((j, "逆向きの大きい足"))
        elif (c["uw"] if sg > 0 else c["lw"]) > c["body"]: opp.append((j, "逆向きの長いひげ"))
    o["逆向きの足"] = "有" if opp else "無し"
    o["逆向きの足_why"] = f"外へ出た足より後の 5 分足 {nb} 本のうち {len(opp)} 本" + (f"(最初 {stamp(opp[0][0])} {opp[0][1]}、大きい足 {sum(w == '逆向きの大きい足' for _j, w in opp)} 本)" if opp else "")
    return o, r, Z, signs


def decisions():
    """0.3ATR に届いた足(状態を決めた足)の終わり。trirows2 の K28_why から。"""
    return {x.id: re.search(r"状態を決めた足\(0\.3ATRに届いた足\)(\d{4}-\d\d-\d\dT\d\d:\d\d)", x.K28_why)[1] for x in rd("step_cx2_trirows2.csv.gz").itertuples()}


def build():
    X = rd("step_cx2_trirows4.csv.gz"); C = R3.Ctx()
    old_name = pickle.loads((Path("/tmp/claude-0/s/297670254253/scratchpad/trirows/s5_cf.pkl")).read_bytes())
    rows = []; dec = decisions()
    for x in X.to_dict("records"):
        o, *_ = answer(C, x, x["K41"], old_name[x["元のid"]]["K41_name"], dec[x["id"]])
        x["K40_old"], x["K41_old"] = x["K40"], x["K41"]
        x.update(o); x["K59"] = UNK; x["K43_returned"] = x["K43"]
        rows.append(x)
    R = pd.DataFrame(rows); assert len(R) == 89 and not R[list(COLS[:1]) + ["K41", "K59", "逆向きの足"]].eq("").any().any()
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。三角の確かめ後 89 行(BQ はこの表を使う)。作り方 code/step_cx2_trirows5.py。勝ち負けは計算していない。"
            "K40・K41 は線の行と同じ決まりで見る範囲だけ外へ出た足より後。K40_s2 は K24 の印の足で見た比べる列。前の値は K40_old・K41_old。K47〜K50 と held_main は古い。\n")
    OUTTAB.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    main = R[R.数える組 == "主"]
    for k in ("K40", "K40_s2", "K41", "逆向きの足", "K59"):
        print(k, R[k].value_counts().to_dict(), "主", main[k].value_counts().to_dict())
    for col, why in (("K40", "K40_why"), ("K40_s2", "K40_s2_why")):
        y = R[(R.K24 == OK) & (R[col] != OK)]
        print("K24○ で", col, "が○でない", len(y), y[why].str.split("。").str[1].value_counts().to_dict())
    print(pd.crosstab(R.K40, R.K40_s2))


def cut(i, n):
    X = rd("step_cx2_trirows5.csv.gz"); C = R3.Ctx(); bad = []
    Y = X.iloc[np.sort(np.random.RandomState(515).choice(len(X), 30, replace=False))]
    dec = decisions(); names = pickle.loads(Path("/tmp/claude-0/s/297670254253/scratchpad/trirows/s5_cf.pkl").read_bytes())
    for x in Y.to_dict("records")[int(i)::int(n)]:
        o = answer(C.cut(x["入る時刻_utc"][:16]), x, x["K41_old"], names[x["元のid"]]["K41_name"], dec[x["id"]])[0]
        d = [k for k in COLS if str(o[k]) != x[k]]
        if d: bad.append((x["id"], d))
        print(x["id"], d, flush=True)
    print("済 違い", len(bad), bad)


if __name__ == "__main__":
    dict(build=build, cut=cut)[sys.argv[1]](*sys.argv[2:])
