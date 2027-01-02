"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN 3回目: 三角397の抜けを「この三角の線」で答える列。元の表と共有コードは変えない。勝ち負けは計算しない。止める条件にしない。
python -B step_bn3_own.py part i n / merge n / cut i n"""
import gzip
import importlib.util
import pickle
import sys
import time
from types import SimpleNamespace
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


S = _load("v7bn3s", HERE / "code/step_bn_items2.py")
np, pd, read, I, A, N1, BD, TAB = S.np, S.pd, S.read, S.I, S.A, S.N1, S.BD, S.TAB
at = read.v6h.at
OK, NG, WAIT = S.OK, S.NG, S.WAIT
WORK = S.WORK
BARS = 210          # 飛び越えた山谷を数える窓(read の首の型と同じ本数。AIの仮定)
WAITMAX = 48        # 抜けの確かめを待つ5分足の本数(step_bl の BACK_BARS と同じ)
_LAST = []
_row = BD.row


def _cap(*a):
    o = _row(*a); _LAST.append(o); return o


BD.row = _cap


def load():
    rd = lambda p: pd.read_csv(TAB / p, comment="#", dtype=str, keep_default_na=False).set_index("id")
    return rd("step_bn_items2.csv.gz"), rd("step_bn_items.csv.gz")


def skipped(d, T, sg, tf, E, tp):
    """入る値段と t10 の間の、確定した山と谷(直近 BARS 本)。alive = その後の終値で一度も先へ出られていない物。"""
    n = d.n_at(tf, T); _, h, l, c = d.arr[tf]; all_, alive = [], []
    for up, x in ((True, h), (False, l)):
        for q in I.confirmed(d, tf, up, n):
            if q < n - BARS: continue
            px = float(x[q])
            if sg * (px - E) > 5e-4 and sg * (tp - px) > 5e-4:
                all_.append(px)
                if not (sg * (c[q + 1:n] - px) > .01).any(): alive.append(px)
    near = lambda L: "" if not L else round(100 * min(sg * (p - E) for p in L), 1)
    return len(all_), near(all_), len(alive), near(alive)


def k28_scan(d, m1, g, sg, ytf, T):
    """T から WAITMAX 本の5分足まで、この三角の線の K28 を毎足読み直す。-> 列"""
    end = d.end["M5"]; i0 = d.n_at("M5", T) - 1; first = None
    for k in range(WAITMAX + 1):
        if i0 + k >= len(end): break
        Tk = end[i0 + k]; e = N1.line_entry(d, Tk, g, sg)[0]
        a = I.k28(dict(R=dict(T=str(Tk)[:19]), d=d, tf=ytf, sg=sg, given=(e, "型の線"), flat=None))[0]
        if first is None: first = (a, e.get("brk_no"))
        if a == OK:
            ln = g["U"] if sg > 0 else g["Dn"]; line = float(at(ln, d.n_at(ytf, read.prev5(d, i0 + k))))
            close = float(d.arr["M5"][3][i0 + k]); j = int(np.searchsorted(m1.t.values.astype("datetime64[ns]"), Tk, "left"))
            nx = None if j >= len(m1) else float((m1.AskOpen if sg > 0 else m1.BidOpen).iat[j])
            kind = "抜けた時点で○" if k == 0 else "後で同じ抜けが○" if e.get("brk_no") == first[1] else "一度内側に戻った後の抜けで○"
            return dict(K28_at_T=first[0], k28_kind=kind, k28_t=str(Tk)[:16], k28_wait_m5bars=k, k28_close=round(close, 3), k28_line=round(line, 3), k28_close_from_line_pips=round(100 * sg * (close - line), 1),
                        k28_next_open="" if nx is None else round(nx, 3), k28_next_open_from_line_pips="" if nx is None else round(100 * sg * (nx - line), 1))
    return dict(K28_at_T=first[0], k28_kind=f"5分足{WAITMAX}本の中に○なし", k28_t="", k28_wait_m5bars="", k28_close="", k28_line="", k28_close_from_line_pips="", k28_next_open="", k28_next_open_from_line_pips="")


def one(d, m1, y, g, now, base, confirm=True, entry=True):
    tid = y["id"]; Tm = np.datetime64(y["c_break_t"], "ns"); sg = 1 if y["c_side"] == "上" else -1; ytf = y["tf"]
    o = dict(id=tid, time_utc=y["c_break_t"], side=now["side"], line_tf=ytf)
    if entry:
        e = N1.line_entry(d, Tm, g, sg)[0]; S.LINES[tid] = e; N1.LINES[tid] = e
        # (1) K25
        i = d.n_at(ytf, Tm) - 1; c = float(d.arr[ytf][3][i]); up, dn = float(at(g["U"], i)), float(at(g["Dn"], i))
        outside = c > up or c < dn; dist = sg * (c - (up if sg > 0 else dn)); a5 = float(d.X["atr"]["M5"][d.n_at("M5", Tm) - 1])
        o.update(K25_own=OK if outside else NG, K25_own_close=round(c, 3), K25_own_upper=round(up, 3), K25_own_lower=round(dn, 3), K25_own_pips=round(100 * dist, 1), K25_own_atr5=round(dist / a5, 2),
                 K25_own_crossed="交わった後" if up <= dn else "交わる前", K25_items=now["K25"])
        o["K25_read_pattern"] = base["K25_why"] if now["K25"] != OK else ""
        # (2) K33 この三角の線の状態(入る時刻までの足)
        st = I.scene_line(dict(R=dict(T=str(Tm)[:19]), d=d, tf=ytf, sg=sg, given=(e, "型の線")))[0]
        state = st["state"]; nxt = bool(st["brk_t"]) and np.datetime64(st["brk_t"], "ns") < Tm
        o.update(own_line_state=state, own_first_outside_m5=st["brk_t"], K33_own_broke=OK if outside else NG, K33_own_next_closed=OK if nxt else WAIT,
                 K33_own_held=OK if state in I.CLEAR else WAIT if not nxt or state == "次の足待ち" else NG, K33_neck=now["K33"])
        o["K33_own"] = OK if OK in (o["K33_own_broke"], o["K33_neck"]) else o["K33_neck"]
        # (3) K36
        o["K36_own"] = OK if state == "戻って返した" else NG if state == "抜け失敗" else WAIT
        o["K36_own_touched"] = st.get("touch_t", "")
        # K29・K30: B を K33_own にして数え直す
        _LAST.clear(); gr = S.grounds(d, SimpleNamespace(id=tid, time_utc=y["c_break_t"], side=now["side"]), sg, base["tf"], base); row = _LAST[-1]
        assert str(gr["K30_n"]) == now["K30_n"], (tid, gr["K30_n"], now["K30_n"])          # 元の B では2回目の表と同じ
        who = set(row["who_h4_h1"]) - {"B"}
        near = 100 * abs(BD.now_px(d, Tm) - float(at(g["U"] if sg > 0 else g["Dn"], i))) <= BD.atr(d, "H1", Tm) + 1e-6
        if o["K33_own"] == OK and near: who.add("B")
        o.update(K29_items=now["K29"], K30_items=now["K30"], K29_own=OK if len(who) == 3 else NG, K30_own=OK if len(who) >= 2 else NG, K30_own_n=len(who), K30_own_who="".join(sorted(who)))
        # (4) 飛び越えた山谷
        E = float(now["entry_px"]); tp = float(now["target_t10"]) if now["target_t10"] else None
        o.update(entry_px=E, target_t10="" if tp is None else tp, t10_pips="" if tp is None else round(100 * sg * (tp - E), 1))
        for tf, k in (("M5", "m5"), ("M15", "m15")):
            q = ("", "", "", "") if tp is None else skipped(d, Tm, sg, tf, E, tp)
            o.update({f"t10_skipped_{k}": q[0], f"t10_skipped_{k}_near_pips": q[1], f"t10_skipped_{k}_alive": q[2], f"t10_skipped_{k}_alive_near_pips": q[3]})
    if confirm: o.update(k28_scan(d, m1, g, sg, ytf, Tm))
    return o


def run(d, m1, ids):
    R = N1.tri_rows(); order = N1.tris(d); now, base = load(); out = []
    for i in ids:
        y = R.iloc[i].to_dict(); out.append(one(d, m1, y, order[int(y["id"][2:]) - 1][1], now.loc[y["id"]].to_dict(), base.loc[y["id"]].to_dict()))
    return out


HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BN 3回目: この三角の線で答える列(止める条件ではない)。k28_ の列は入る時刻より後の足を使う(抜けを確かめてから入る形の時刻と値段だけ)。決め方 ../notes/step_bn.md\n"


def merge(n):
    rows = [o for i in range(n) for o in pickle.loads((WORK / f"own_{i}_{n}.pkl").read_bytes())]
    X = pd.DataFrame(rows).sort_values("id").reset_index(drop=True).fillna(""); assert len(X) == len(N1.tri_rows()) and X.id.is_unique
    now, _ = load(); assert (X.K28_at_T.values == now.loc[X.id].K28.values).all(), "抜けた時点の K28 が2回目の表と違う"
    (TAB / "step_bn3_own.csv.gz").write_bytes(gzip.compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))
    cols = ["K25_items", "K25_own", "K25_own_crossed", "K33_own_broke", "K33_own_next_closed", "K33_own_held", "K33_neck", "K33_own", "K36_own", "own_line_state", "K29_items", "K29_own", "K30_items", "K30_own",
            "K30_own_who", "K28_at_T", "k28_kind"]
    C = [dict(col=c, value=v, rows=int(k)) for c in cols for v, k in X[c].value_counts().items()]
    for c in ("t10_skipped_m5", "t10_skipped_m15", "t10_skipped_m5_alive", "t10_skipped_m15_alive"):
        v = pd.to_numeric(X[c], errors="coerce")
        C += [dict(col=c, value=lab, rows=int(m.sum())) for lab, m in (("0", v == 0), ("1以上", v > 0), ("利確なし", v.isna()))] + [dict(col=c, value="中央値", rows=float(v.median()))]
    C = pd.DataFrame(C); C.to_csv(TAB / "step_bn3_own_counts.csv", index=False); print(C.to_string(index=False))
    for c in ("K25_own_pips", "K25_own_atr5", "k28_wait_m5bars", "k28_close_from_line_pips", "k28_next_open_from_line_pips"):
        v = pd.to_numeric(X[c], errors="coerce").dropna(); print(c, len(v), v.quantile([0, .5, .9, 1]).round(2).tolist())


def cut(i, n):
    """後の1分足を消して作り直し。入る時刻の列は抜けた足の後を、k28 の列は確かめた時刻(無ければ48本目)の後を消す。"""
    m1, c, d = A.load(); R = N1.tri_rows(); order = N1.tris(d); now, base = load()
    Y = pd.read_csv(TAB / "step_bn3_own.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); bad = []; done = 0
    for idx in [int((j + .5) * len(R) / 30) for j in range(30)][i::n]:
        y = R.iloc[idx].to_dict(); tid = y["id"]; T = np.datetime64(y["c_break_t"], "ns"); want = Y.loc[tid]; g = order[int(tid[2:]) - 1][1]; got = {}
        stop2 = pd.Timestamp(want.k28_t) if want.k28_t else pd.Timestamp(d.end["M5"][d.n_at("M5", T) - 1 + WAITMAX])
        for last, kw in ((pd.Timestamp(T), dict(confirm=False)), (stop2, dict(entry=False))):
            m2 = m1[m1.t < last].reset_index(drop=True); c2 = read.v5.C(m2, last); d2 = read.prep(c2)
            got.update(one(d2, m2, y, g, now.loc[tid].to_dict(), base.loc[tid].to_dict(), **kw))
        # 確かめた時刻の次の1分足の始値は、その時刻より後の足なので比べない
        diff = [(k, want[k], str(v)) for k, v in got.items() if k != "id" and not k.startswith("k28_next_open") and str(v) != want[k]]
        done += 1
        if diff: bad.append((tid, diff[:6]))
    print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "merge": merge(int(sys.argv[2]))
    elif mode == "cut": cut(int(sys.argv[2]), int(sys.argv[3]))
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); start = time.time(); ids = range(len(N1.tri_rows()))[i::n]
        if len(sys.argv) > 4: ids = ids[:int(sys.argv[4])]
        m1, c, d = A.load(); out = run(d, m1, ids); (WORK / f"own_{i}_{n}.pkl").write_bytes(pickle.dumps(out)); print(len(out), f"{time.time() - start:.0f}秒")
