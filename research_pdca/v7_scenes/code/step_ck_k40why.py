"""実験。観測専用 / 売買未使用。手順CK: K40 の理由(当たった帯の名前と値段・反転の足の種類と時刻。× はどちらが足りないか)。勝ち負けは読まない。
今の答えを作った step_bs_k40.one と同じ帯・同じ足(比べる三角は step_bm2_inputs と同じく三角の線を渡す)。答えが今と違う行は理由を空にして数える。
python -B step_ck_k40why.py   「残り 0」まで繰り返すと tables/step_ck_k40_why.csv.gz。"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
t0 = time.time()
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ck_k40why.pkl")
LIMIT = 600


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


def parts(KB, d, r):
    """step_bs_k40.one の帯と足をそのまま作る -> (帯, 足, 反転の足か, 当たり)"""
    np, read, I, M, F, BI, EPS = KB.np, KB.read, KB.I, KB.M, KB.F, KB.BI, KB.EPS
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
    g = F.context.targets[r["src"]][(r["time_utc"], r["side"])]; rep = M.ranked(d, T, g, sg, M.RANK)[0]
    e, word, line_tf = M.row_line(d, T, rep, sg)
    R = dict(T=str(T)[:19], wave=dict(H4=read.wave_big(d, "H4", T)), levels_raw=KB.h4_px(d, T))
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    w = R["wave"]["H4"]
    Z = [(w["band_lo_px"], w["band_hi_px"], "4時間足の戻りの帯")] if w["ok"] and w["dir"] == sg else []
    Z += [(float(v["px"]) - read.Z, float(v["px"]) + read.Z, "4時間足の線") for v in R["levels_raw"] if v["tf"] == "H4"]
    Z += [(float(p) - read.Z, float(p) + read.Z, "日足の山谷") for p in read.upper_swings(d, T, "H4")[0]]
    bars = sorted([(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, skip in I._k40_bars(xl) if not skip], key=lambda q: (q[0], q[1]))
    rev = lambda k: bool(I.rev_candle(k, sg) or "はらみ足" in k["names"] and k["colour"] == sg)
    touch = lambda k: [z for z in Z if k["l"] <= z[1] + EPS and k["h"] >= z[0] - EPS]
    return sg, Z, bars, rev, touch


def text(KB, d, r):
    sg, Z, bars, rev, touch = parts(KB, d, r)
    H_ = [(end, tfj, k, z) for end, _m, tfj, k in bars if rev(k) for z in touch(k)]
    ans = "分からない" if not Z else "○" if H_ else "×"
    span = f"{str(bars[0][0])[:16]}〜{str(bars[-1][0])[:16]}" if bars else "なし"
    zname = "・".join(f"{n}{sum(z[2] == n for z in Z)}本" for n in dict.fromkeys(z[2] for z in Z)) or "帯なし"
    name = lambda k: "・".join(k["names"]) or "入る向きの片側のひげ"
    if H_:
        tip = lambda k: k["l"] if sg > 0 else k["h"]; last = max(h[0] for h in H_)
        end, tfj, k, z = min((h for h in H_ if h[0] == last), key=lambda h: (abs(tip(h[2]) - (h[3][0] + h[3][1]) / 2), h[3][2]))
        return ans, f"帯に重なる反転の足がある: {tfj} {str(end)[:16]} {name(k)} / 帯={z[2]} {z[0]:.3f}〜{z[1]:.3f}", dict(t=str(end)[:16])
    nr = [(e, tfj, k) for e, _m, tfj, k in bars if rev(k)]; nt = [(e, tfj, k, touch(k)) for e, _m, tfj, k in bars if touch(k)]
    head = f"見た足 {len(bars)} 本({span})、上の足の帯は {zname}。"
    if not Z: why = "上の足の帯が作れない"
    else:
        a = f"反転の足 {len(nr)} 本" + (f"(最後 {nr[-1][1]} {str(nr[-1][0])[:16]} {name(nr[-1][2])})" if nr else "")
        b = f"帯に届いた足 {len(nt)} 本" + (f"(最後 {nt[-1][1]} {str(nt[-1][0])[:16]} {nt[-1][3][0][2]} {nt[-1][3][0][0]:.3f}〜{nt[-1][3][0][1]:.3f})" if nt else "")
        lack = "足を 1 本も見ていない" if not bars else "足りないのは反転の足と帯の両方" if not nr and not nt else "足りないのは反転の足" if not nr else "足りないのは帯に届くこと" if not nt else "両方あるが同じ足でない"
        why = f"{a}、{b}。{lack}"
    return ans, head + why, {}


def main():
    KB = _load("ck40_kb", "step_bs_k40.py"); pd, np, F = KB.pd, KB.np, KB.F
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    M_ = rd("step_dw6_main.csv.gz"); done = pickle.loads(WORK.read_bytes()) if WORK.exists() else {}
    e2 = [i for i in M_.id[M_["形"] == "e2"] if i not in done]; cs = [i for i in M_.id[M_["形"] == "c"] if i not in done]
    now_t = dict(zip(M_.id, M_["入る時刻_utc"].str[:16]))
    if e2:
        d = F.load(KB.BI.CACHE); rows = {r["id"]: r for r in KB.rows_in()}
        for n, i in enumerate(e2):
            if time.time() - t0 > LIMIT: break
            r = rows[i]; T_s = now_t[i]; assert T_s < "2024-02-01"
            if T_s != r["time_utc"][:16]:      # 今の K40 は入る時刻で作ってある(step_ck_build の keyed と同じく、場面の線の一覧に入る時刻の鍵を足す)
                tg = F.context.targets[r["src"]]; tg[(T_s, r["side"])] = tg[(r["time_utc"], r["side"])]; r = dict(r, time_utc=T_s)
            done[i] = text(KB, d, r)[:2]
            if n % 100 == 0: WORK.write_bytes(pickle.dumps(done))
    elif cs:                                                   # 三角は step_bm2_inputs.tri_part と同じ渡し方
        T2 = _load("ck40_n2", "step_bn_items2.py"); N1 = T2.N1
        m1, c, d = N1.A.load(); R = N1.tri_rows(); order = N1.tris(d); LINES = {}
        orig = KB.M.row_line
        KB.M.row_line = lambda d_, T_, r, sg: (LINES[r.line_id], "型の線", r.tf) if getattr(r, "line_id", None) in LINES else orig(d_, T_, r, sg)
        fm = KB.M
        for idx in range(len(R)):
            y = R.iloc[idx].to_dict(); tid = y["id"]
            if tid not in cs: continue
            if time.time() - t0 > LIMIT: break
            t = y["c_break_t"]; assert t < "2024-02-01"; Tm = np.datetime64(t, "ns"); side = "買い" if y["c_side"] == "上" else "売り"; sg = 1 if side == "買い" else -1
            g = order[int(tid[2:]) - 1][1]; e, _N = N1.line_entry(d, Tm, g, sg); LINES[tid] = e
            rep = next(pd.DataFrame([dict(time_utc=t, side=side, line_id=tid, type="1", tf=y["tf"], line_px=float(y["c_line_px"]))]).itertuples(index=False))
            KB.F = SimpleNamespace(context=SimpleNamespace(targets=dict(tri={(t, side): None})))
            KB.M = SimpleNamespace(ranked=lambda *a_, **k_: [rep], row_line=fm.row_line, CLS=fm.CLS, RANK=fm.RANK)
            done[tid] = text(KB, d, dict(id=tid, src="tri", time_utc=t, side=side))[:2]
            KB.M = fm
    WORK.write_bytes(pickle.dumps(done))
    left = [i for i in M_.id[M_["形"] != "c_cf"] if i not in done]
    print("残り", len(left), left[:3], f"{time.time() - t0:.0f}秒", flush=True)
    if left: return
    now = rd("step_ck_items.csv.gz").set_index("id").K40
    out = [dict(id=i, K40=a, 理由=w if now.get(i, a) == a else "") for i, (a, w) in done.items()]
    head = "# 実験。観測専用 / 売買未使用。手順CK。K40 の理由。作り方 code/step_ck_k40why.py。勝ち負けは無い。\n"
    (TAB / "step_ck_k40_why.csv.gz").write_bytes(gzip.compress((head + pd.DataFrame(out).to_csv(index=False)).encode(), mtime=0))
    bad = [i for i, (a, _w) in done.items() if now.get(i, a) != a]
    print("書いた", len(out), "今の K40 と違う", len(bad), bad[:10])


if __name__ == "__main__":
    main()
