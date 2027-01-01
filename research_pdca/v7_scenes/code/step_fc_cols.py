"""実験。観測専用 / READY通知不可 / 売買未使用。手順FC: K48 の逆向きの足・K50 の問4・K49 の記録・K20 を K28 の決まりで見た列。
土台 step_dw6_main の全部の行。入る時刻までに閉じた足だけ。勝ち負けは読まない。主の答えは変えない。
python -B step_fc_cols.py [秒]   (終わるまで繰り返す) -> tables/step_fc_cols.csv.gz"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fc")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


Q = _load("fcdq2", HERE / "code/step_dq2_k20.py"); CK = _load("fcchk", HERE.parent / "v7_checks/code/checks.py")
np, pd, rd, I, read, OK, NG = Q.np, Q.pd, Q.rd, Q.I, Q.read, Q.OK, Q.NG
UNK, MI = "分からない", CK.M
S = lambda t: str(t)[:16]


class Lines(Q.C):
    """step_dq2_k20.C を土台(dw6)の全部の行で使う。d を渡すと、後の足を消した試しにも使える。"""
    def __init__(self, d=None):
        self.d = d if d is not None else Q.Q.F_.load(Q.Q3.CACHE)
        self.J = Q.Light(self.d); self.b = self.J.b5
        self.bi = rd("step_bi_table.csv.gz").set_index("id"); self.bn = rd("step_bn_items.csv.gz").set_index("id"); self.tri = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
        self.tc = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); self.main = rd("step_dw6_main.csv.gz").set_index("id", drop=False)

    def scene(self, i):
        if i.endswith("_cf"):
            b = i[:-3]; return self.tri.at[b, "tf"], self.main.loc[i].向き == "買い", np.datetime64(self.tc.at[b, "届いた足_終わり"], "ns")
        return super().scene(i)


def broke_k28(d, b5, tf, a, val, sign, Te):
    """K28 の決まりで、線の 1 つ目の端の後、入る時刻までに「もう抜けた」ことがあるか。-> 確かめた5分足の時刻 か ''。val(m)=本数 m の時の線の値段(向きを掛けた値)。"""
    n5 = d.n_at("M5", Te); z0 = d.n_at("M5", d.end[tf][a]); c = d.arr["M5"][3]; a5 = d.X["atr"]["M5"]
    for i in range(z0, n5 - 1):
        dist = sign * c[i] - val(d.n_at(tf, read.prev5(d, i)))
        if dist > 0 and dist >= read.BREAK_ATR * a5[i] - read.EPS and sign * (c[i + 1] - c[i]) > read.EPS: return S(d.end["M5"][i + 1])
    return ""


def k20(X, i):
    q, mm = X.cands(i)
    if not q: return dict(K20_再現="対象外", K20_k28="対象外", K20_k28_理由="引ける線が無い")
    d, tf, sign, y, Te = X.d, mm["tf"], mm["sign"], mm["y"], mm["Te"]
    old = Q.pick(q, "tf", ("ア", "イ", "両方")) or Q.pick(q, "tf", ("端の後だけ浅い",))
    got, gone, kept = [], [], []
    for z in q:
        if not z["near"]: continue
        a, b = z["a"], z["b"]; val = lambda m, a=a, s=z["slope"]: y[a] + s * (m - a)
        t = broke_k28(d, X.b, tf, a, val, sign, Te)
        # why は dq2 と同じ作り(深さで生き死にを決める所だけ K28 に替える)
        kk = np.arange(a, b + 1); after = np.arange(b + 1, mm["n"]); yc = mm["yc"]
        spacing = z["touches"] < 2; cross = bool(((yc[kk] - val(kk)) > .001).any())
        aft = bool(((yc[after] - val(after)) > .001).any() or sign * float(X.b["c"][X.J.b5["end"].searchsorted(Te, "right") - 1]) - val(mm["n"]) > .001)
        why = "" if t else "両方" if spacing and cross else "イ" if spacing else "ア" if cross else "端の後" if aft else ""
        name = f"{z['a_t']}→{z['b_t']}"
        if why: got.append((z["dist_atr"], name, why, z["line_now"]))
    new = NG if got else OK
    got.sort()
    oldnames = []
    for z in old:
        a = z["a"]; t = broke_k28(d, X.b, tf, a, lambda m, a=a, s=z["slope"]: y[a] + s * (m - a), sign, Te)
        if t: oldnames.append(f"{z['a_t']}→{z['b_t']} は {t} に抜けている")
    text = f"{tf} の線。まだ抜けていない(K28)そばの線 {len(got)} 本" + (f"(一番近い {got[0][1]} 値段 {got[0][3]:.3f} 理由{got[0][2]})" if got else "") + \
        (f"。今の主の線 {len(old)} 本のうち K28 で抜け済み {len(oldnames)} 本({oldnames[0]})" if oldnames else f"。今の主の線 {len(old)} 本")
    return dict(K20_再現=NG if old else OK, K20_k28=new, K20_k28_理由=text, K20_線=got[0][1] if got else "")


def k48(d, i, T, sg, stf):
    why = I.k42(dict(R=dict(T=S(T)), d=d, tf=stf, sg=sg))[1]; a = CK.against_candle(why)
    return dict(逆向きの足_line="有" if a else "無し", 逆向きの足_line_理由=(a + "。" if a else "") + why)


def q4(d, T, sg, stf):
    x = CK.bars(d, stf, np.datetime64(T, "ns")); I_ = MI.indicators(x); ma = MI.ma_side(x, sg); bb = MI.k45(x, sg)["n"]["ボリンジャー"]
    c, s, sd = float(x.c.iat[-1]), float(I_["s20"].iat[-1]), float(I_["up1"].iat[-1] - I_["s20"].iat[-1])
    walk = {"上へバンドウォーク": 1, "下へバンドウォーク": -1}.get(bb, 0)
    ans = UNK if ma is None or bb == "スクイーズ" else OK if ma and walk != -sg else NG
    side = "上" if c > s else "下" if c < s else "同じ"; slope = s - float(I_["s20"].iat[-4])
    return dict(問4_前=OK, 問4=ans, 問4_理由=f"{stf}足: 終値 {c:.3f} は SMA20 {s:.3f} の{side}、傾き(3本前から){100 * slope:+.1f}pips、BB={bb}。" +
                ("スクイーズは待つ" if bb == "スクイーズ" else ""), 問4_SMA側=side, 問4_SMA傾きpips=round(100 * slope, 1),
                問4_BB位置σ=round((c - s) / sd, 2) if sd > 0 else "", 問4_BB幅pips=round(400 * sd, 1), 問4_BB=bb)


def ma_record(d, T, sg, tf):
    n = d.n_at(tf, np.datetime64(T, "ns")); o, h, l, c = d.arr[tf]; s = pd.Series(c[max(0, n - 60):n]).rolling(20).mean().values[-6:]
    o6, h6, l6, c6 = (v[n - 6:n] for v in (o, h, l, c)); atr = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
    touch = [k for k in range(6) if l6[k] <= s[k] <= h6[k]]
    left = bool(touch) and sg * (c6[-1] - s[-1]) > 0 and any(sg * (c6[k] - s[k]) > 0 and sg * (c6[k] - o6[k]) > 0 for k in range(touch[0], 6))
    return round(sg * (c6[-1] - s[-1]) / atr, 2), OK if left else NG


def diverge(d, T, sg, tf):
    n = d.n_at(tf, np.datetime64(T, "ns")); H, L = read.pivots(d, tf); o, h, l, c = d.arr[tf]; px = l if sg > 0 else h; w = read.WING[tf]
    P = []
    for j in sorted(L if sg > 0 else H):
        if j + w > n - 1: break
        if P and j - P[-1] <= w and px[j] == px[P[-1]]: P[-1] = j
        else: P.append(j)
    x = CK.bars(d, tf, np.datetime64(T, "ns")); base = n - len(x)
    if len(P) < 2 or P[-2] < base: return dict(ダイバ_RSI=UNK, ダイバ_MACD=UNK, ダイバ_警戒=UNK, ダイバ_理由="確定した山谷が2つ無い")
    a, b = P[-2], P[-1]; J = MI.indicators(x); r, m = J["rsi"].values, J["mac"].values
    new = (-sg) * (px[b] - px[a]) > 1e-9                                       # 売り: 山が高くなった / 買い: 谷が安くなった
    nr = bool(new and not (-sg) * (r[b - base] - r[a - base]) > 0); nm = bool(new and not (-sg) * (m[b - base] - m[a - base]) > 0)
    kind = "谷" if sg > 0 else "山"
    return dict(ダイバ_RSI=OK if nr else NG, ダイバ_MACD=OK if nm else NG, ダイバ_警戒=OK if nr or nm else NG,
                ダイバ_理由=f"{tf}足の確定した{kind} {S(d.end[tf][a])} {px[a]:.3f} → {S(d.end[tf][b])} {px[b]:.3f}({'値段は更新' if new else '値段は更新していない'})。RSI14 {r[a - base]:.1f}→{r[b - base]:.1f}、MACD {m[a - base]:+.3f}→{m[b - base]:+.3f}",
                ダイバ_t1=S(d.end[tf][a]), ダイバ_t2=S(d.end[tf][b]))


def context():
    tf = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    tf.update(rd("step_cx2_tri_confirmed.csv.gz").set_index("id").tf.to_dict()); tf.update(rd("step_bm3_items_tri.csv.gz").set_index("id").tf.to_dict())      # step_ck_facts と同じ重ね順
    facts = rd("step_ck_facts.csv.gz").set_index("id"); t5 = rd("step_cx2_trirows5.csv.gz").set_index("id")
    now = {}
    for f in ("step_dq2_k20.csv.gz", "step_ck_k20_dropped.csv", "step_dq2_k20_tri.csv.gz"):
        X = rd(f)
        for r in X.to_dict("records"):
            if f.endswith("dropped.csv") or r["id"] not in now: now[r["id"]] = r["K20_need"]
    return tf, facts, t5, now


def row(X, i, tf, facts, t5, now, light_only=False):
    d = X.d; x = X.main.loc[i]; T = np.datetime64(x.入る時刻_utc[:16], "ns"); sg = 1 if x.向き == "買い" else -1
    stf = tf[i[:-3] if i.endswith("_cf") else i]
    r = dict(id=i, 形=x.形, 向き=x.向き, 組_合わせ=x.組_合わせ, 入る時刻_utc=x.入る時刻_utc, 場面の足=stf)
    r["逆向きの足_前"] = t5.at[i, "逆向きの足"] if i in t5.index else facts.at[i, "逆向きの足"] if i in facts.index else "無し(行が無かった)"
    r.update(k48(d, i, T, sg, stf)); r.update(q4(d, T, sg, stf))
    for nm, t in (("5分", "M5"), ("場面足", stf)):
        r[f"SMA20まで_{nm}_ATR"], r[f"SMA20に触れて離れた_{nm}"] = ma_record(d, T, sg, t)
    r.update(diverge(d, T, sg, stf))
    r["K20_今"] = now.get(i, "")
    try: r.update(k20(X, i))
    except (KeyError, AssertionError) as e: r.update(K20_再現=UNK, K20_k28=UNK, K20_k28_理由=f"線を作れない({type(e).__name__}: {e})"[:160])
    return r


def main(sec):
    t0 = time.time(); p = WORK / "cols.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    X = Lines(); ctx = context()
    for i in X.main.id:
        if i in done: continue
        if time.time() - t0 > sec: break
        done[i] = row(X, i, *ctx)
        if len(done) % 10 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(X.main))
    if len(done) < len(X.main): return
    T = pd.DataFrame([done[i] for i in X.main.id]).fillna("")
    (TAB / "step_fc_cols.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順FC。主の答えは変えない比べ・記録の列。作り方 code/step_fc_cols.py。勝ち負けは読まない。\n" + T.to_csv(index=False)).encode(), mtime=0))


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 40)
