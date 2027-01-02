"""実験。観測専用 / READY通知不可 / 売買未使用。手順WK1(決め 69):ひげで数える足は、ひげ ≧ その足の分足の値幅 A × 0.5 の時だけ数える
(A は K40 と同じ。0.0001 円の整数の足で比べる)。当てる所:K24 の「帯の外で閉じたひげの足」とピンバー、K41 のピンバーと長いひげ、
逆向きの足の長いひげ。包み足・はらみ足・大きい足・K40 は変えない。前の答えは _下限なし に残す。K42_戻りの後 は比べる列。
戻りは step_fr7_cols と同じ(表と合わなければ止まる)。勝ち負けは読まない。入る時刻より後の足は使わない。
python3 -B step_wk1.py part 秒 / table / counts / blind"""
import gzip, hashlib, importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/wk1"); W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F7 = L("wk_f7", "step_fr7_cols.py"); F = F7.F
I = L("wk_items", "../../v7_items/code/items.py")
np, pd, rd, ns = F.np, F.pd, F.rd, F.ns
OK, NG, WAIT, EPS = F.OK, F.NG, F.WAIT, F.EPS
TAB = H / "tables/step_wk1_cols.csv.gz"
FLOOR = 0.5
px = lambda v: int(round(float(v) * 10000))


def wick(o, h, l, c, side):
    """side > 0 は下ひげ、side < 0 は上ひげ。0.0001 円の整数。"""
    return min(px(o), px(c)) - px(l) if side > 0 else px(h) - max(px(o), px(c))


def enough(w, A, floor):
    return w >= floor * float(A) * 10000 - 1e-6


def env():
    E = F7.env()
    if "X7" not in E:
        E["X7"] = rd("step_fr7_cols.csv.gz").set_index("id"); E["fc2"] = rd("step_fc2_cols.csv.gz").set_index("id"); E["src"] = F7.k40(F7.GB)
        E["V"] = E["C"]["d"]
        class B2(E["FD"].Bars):
            floor = FLOOR

            def shapes(self, tf, j, sg):
                out, ratio = super().shapes(tf, j, sg)
                df, atr = self.tf(tf); o, h, l, c = (float(df[q].iat[j]) for q in "ohlc"); A = float(atr[j]); w = wick(o, h, l, c, sg)
                low = [x for x in out if "ヒゲ" in x]
                if low:
                    self.seen.append((tf, j, w, w / (A * 10000)))
                    if not enough(w, A, self.floor): out = [x for x in out if "ヒゲ" not in x]
                return out, ratio
        b = B2(E["C"]["d"]); b.seen = []; E["bars"] = b
    return E


def k24(E, p, floor):
    """step_fr6_cols.k24 と同じ。ひげの足("a")とピンバー("p")だけ、下限を足す。"""
    J, FD = E["J"], E["FD"]; b = J.b5; c = b["c"]; sg, line, w, n = p["sg"], p["line"], p["w"], p["n"]
    head = f"線 {line(p['brk']):.3f} を {F.jt(E, p['brk'])} に抜け始め、" + (f"{F.jt(E, p['dec'])} の足で確かめた(日本時間)。" if p["ok"] else "まだ確かめの足(0.3 本分外で閉じて次の足がさらに外)が無い(日本時間)。")
    o_, h_, l_, c_ = (b[k] for k in "ohlc")
    if not p["runs"]:
        a = F.k24(E, p)
        if p["ok"] and p["left"] is None: a["K24_理由"] = a["K24_理由"].split("(日本時間)。")[0] + "(日本時間)。" + F7.NOLEFT + " → まだ"
        return a, []
    s = p["runs"][-1][0]; signs = FD.signs_from(J, sg, line, w, s, n, set(p["q"]))
    near = l_ if sg > 0 else h_
    har = [(j, "h") for j in range(s, n) if sg * (near[j] - line(j)) <= w + EPS and sg * (c_[j] - line(j)) > w + EPS and J.candle(j)["inside"] and J.candle(j)["colour"] == sg]
    signs = sorted(signs + har, key=lambda x: x[0]); kind = {**FD.KIND, "h": "はらみ足"}
    size = lambda j: wick(o_[j], h_[j], l_[j], c_[j], sg)
    dropped = []
    if floor:
        dropped = [(j, k, size(j), size(j) / (float(J.atr[j]) * 10000)) for j, k in signs if k in "ap" and not enough(size(j), J.atr[j], floor)]
        gone = {(j, k) for j, k, _w, _r in dropped}; signs = [x for x in signs if x not in gone]
    names = "・".join(kind[k] for j, k in signs if j == signs[0][0]) if signs else ""
    why = head + f"{F.jt(E, s)} から帯(±{100 * w:.1f} pips)へ戻り、" + (f"{F.jt(E, signs[0][0])} の{names}で返した → ○" if signs else "入る時刻まで反転の足が無い → ×")
    if not signs and dropped:
        why += f"(ひげの足はあるが、ひげが普段の値幅の {floor} 本分に足りないので数えない。一番長いもの {max(d[3] for d in dropped):.2f} 本分)"
    cross = ""
    if signs:
        j = signs[0][0]; body = abs(c_[j] - o_[j]); cross = OK if any(k == "p" for q_, k in signs if q_ == j) and min(min(o_[j], c_[j]) - l_[j], h_[j] - max(o_[j], c_[j])) > body + EPS else NG
    har_only = OK if signs and all(k == "h" for _j, k in signs) else NG
    return dict(K24_cross=cross, K24=OK if signs else NG, K24_理由=why, K24_足=names, K24_時刻=F.stamp(E, signs[0][0]) if signs else "", _start=F.stamp(E, s), **{"K24_はらみ足だけで○": har_only}), dropped


def against(E, T, sg, floor):
    """step_fc2.against と同じ。長いひげの方にだけ下限を足す。-> (有/無し, 理由, ひげの本数分, ひげ pips)"""
    d = E["V"]; k = I._last5(dict(R=dict(T=str(T)[:19]), d=d, sg=sg)); w = k["uw"] if sg > 0 else k["lw"]
    j = d.n_at("M5", np.datetime64(T[:16], "ns")) - 1; o, h, l, c = (d.arr["M5"][q][j] for q in range(4))
    iw = wick(o, h, l, c, -sg); A = k["atr_pips"] / 100; r = iw / (A * 10000); t = str(d.end["M5"][j])[:16]
    head = f"入る直前の 5 分足 {t}(UTC):"
    if k["colour"] not in (sg, 0) and float(f"{k['body']:.2f}") >= 1.0: return "有", head + f"入る向きと逆の大きい足(実体 {k['body']:.2f} 本分)", r, iw / 100
    if w > k["body"] + F_EPS6:
        if not floor or enough(iw, A, floor): return "有", head + f"逆向きのひげ {iw / 100:.1f} pips({r:.2f} 本分)が実体より長い", r, iw / 100
        return "無し", head + f"逆向きのひげは実体より長いが {iw / 100:.1f} pips({r:.2f} 本分)で、{floor} 本分に足りない", r, iw / 100
    return "無し", head + "逆の大きい足でも、実体より長い逆向きのひげでもない", r, iw / 100


F_EPS6 = 1e-6


def after_return(E, p, o_start):
    if not o_start: return WAIT
    d = E["V"]; s = int(np.searchsorted(d.end["M5"], ns(o_start))); n = d.n_at("M5", p["T"]); assert str(d.end["M5"][s])[:16] == o_start and s < n
    ks = I._m5(dict(d=d), s, n)
    return OK if any(I.CANDLE.confirm(k, p["sg"]) for k in ks) else NG


def one(E, i, floor=FLOOR, check=True):
    p = F7.core(E, i); x7 = E["X7"].loc[i]; T = x7["入る時刻_utc"]; sg = p["sg"]
    st = F.stamp(E, p["runs"][-1][0]) if p["runs"] else ""
    if check:
        got = dict(戻りの始まり=st, 戻りの終わり=F.stamp(E, p["runs"][-1][1]) if p["runs"] else "", 帯の幅_pips=f"{100 * p['w']:.1f}", 確かめた足=F.stamp(E, p["dec"]) if p["ok"] else "",
                   離れた足=F.stamp(E, p["left"]) if p["left"] is not None else "")
        assert all(x7[k] == v for k, v in got.items()), (i, got)
    o = dict(id=i, 形=x7["形"], 組=x7["組"], 向き=x7["向き"], 入る時刻_utc=T)
    a, drop = k24(E, p, floor)
    o.update({c: a.get(c, "") for c in F7.K24C}); o["K24_ひげで落とした足"] = ";".join(f"{F.stamp(E, j)} {w / 100:.1f}pips {r:.2f}" for j, k, w, r in drop)
    o["_k24_r"] = max((d[3] for d in drop), default=None)
    E["bars"].floor = floor; E["bars"].seen = []
    o.update(F7.k41_cols(E, E["src"], i, dict(向き=x7["向き"], 入る時刻_utc=T, K24=o["K24"], 戻りの始まり=st)))
    o["_k41_r"] = max((z[3] for z in E["bars"].seen), default=None)
    o["逆向きの足"], o["逆向きの足_理由"], o["_ag_r"], o["_ag_pips"] = against(E, T, sg, floor)
    o["K42_戻りの後"] = after_return(E, p, st)
    return o


OLD = (("K24", "K24_下限なし"), ("K41", "K41_下限なし"), ("逆向きの足", "逆向きの足_下限なし"))


def part(sec):
    E = env(); p = W / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in E["X7"].index:
        if i in done: continue
        if time.time() - T0 > float(sec): break
        a = one(E, i); b = one(E, i, 0)                  # 下限 0 で作り直すと前の表と同じ事を確かめる
        x = E["X7"].loc[i]
        for c in ("K24", "K24_足", "K24_時刻", "K41", "K41_足の時刻", "K41_name"): assert b[c] == x[c], (i, c, b[c], x[c])
        assert b["逆向きの足"] == E["fc2"].at[i, "逆向きの足_line"], (i, "逆向き", b["逆向きの足"])
        E["bars"].floor = FLOOR      # 前の K41 が見ていた足(K24 の答えは前のまま)に下限だけをかけた答え。○ なら、× になったのは見る足が替わったため
        a["_k41_oldsrc"] = F7.k41_cols(E, E["src"], i, dict(x, 向き=x["向き"], 入る時刻_utc=x["入る時刻_utc"]))["K41"]; a["_k41_r"] = b["_k41_r"]
        a["K24_下限なし"], a["K41_下限なし"], a["逆向きの足_下限なし"] = x["K24"], x["K41"], E["fc2"].at[i, "逆向きの足_line"]
        done[i] = a
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(E["X7"]))


def table():
    done = pickle.loads((W / "part.pkl").read_bytes()); E = env(); assert len(done) == len(E["X7"]) == 2892
    cols = ["id", "形", "組", "向き", "入る時刻_utc", "K24", "K24_理由", "K24_足", "K24_時刻", "K24_cross", "K24_はらみ足だけで○", "K24_ひげで落とした足", "K41", "K41_理由", "K41_name", "K41_足の時刻",
            "逆向きの足", "逆向きの足_理由", "K24_下限なし", "K41_下限なし", "逆向きの足_下限なし", "K42_戻りの後"]
    X = pd.DataFrame([done[i] for i in E["X7"].index])[cols].fillna("")
    X["K24_前"], X["K41_前"], X["逆向きの足_新"] = X["K24_下限なし"], X["K41_下限なし"], X["逆向きの足"]      # つなぎ(step_ck_join3)が読む名前。中身は同じ
    head = ("# 実験・観測専用。勝ち負けは読んでいない。手順WK1(決め 69):ひげで数える足は、ひげ ≧ その足の分足の値幅 × 0.5 の時だけ(0.5 は AI の仮定)。"
            f"_下限なし = 直す前(K24・K41 は step_fr7_cols、逆向きの足は step_fc2_cols の 逆向きの足_line)。戻りは step_fr7_cols、K40 は {F7.GB}。K42_戻りの後 は比べる列(○× に使わない)。\n")
    TAB.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0)); print(len(X), "行"); counts()


def counts():
    X = rd(TAB.name); done = pickle.loads((W / "part.pkl").read_bytes())
    band = lambda r: "?" if r is None else "<0.25" if r < 0.25 else "0.25-0.4" if r < 0.4 else "0.4-0.5" if r < 0.5 else ">=0.5"
    for it, old in OLD:
        for name, q in (("全部", X), ("主", X[X.組 == "主"])):
            ch = q[q[it] != q[old]]
            print(it, name, len(q), "行 替わる", len(ch), pd.Series([f"{a}→{b}" for a, b in zip(ch[old], ch[it])], dtype=str).value_counts().to_dict(), "まだ", int((q[it] == WAIT).sum()), "新", q[it].value_counts().to_dict())
            gone = ch[ch[old].isin([OK, "有"])]
            key = {"K24": "_k24_r", "K41": "_k41_r", "逆向きの足": "_ag_r"}[it]
            print("   外れた行のひげ(一番長いもの)", pd.Series([band(done[i][key]) for i in gone.id], dtype=str).value_counts().to_dict())
    for name, q in (("全部", X), ("主", X[X.組 == "主"])):
        g = q[(q.K41 != q.K41_下限なし) & (q.K41 == NG)]
        print("K41 ○→×", name, len(g), "| 前に見ていた足に下限をかけると×(ひげの下限そのもの)", sum(done[i]["_k41_oldsrc"] == NG for i in g.id), "| そこには数える足が残るが、K24 が×になって見る足が直前の 1 本に替わったため", sum(done[i]["_k41_oldsrc"] == OK for i in g.id))
    q = X[X.組 == "主"]
    for name, z in (("全部", X), ("主", q)):
        print("K42_戻りの後", name, z.K42_戻りの後.value_counts().to_dict())
    print("K41 だけ替わる(K24 は同じ)", int(((X.K41 != X.K41_下限なし) & (X.K24 == X.K24_下限なし)).sum()), "K24_時刻が替わって○のまま", int(((X.K24 == OK) & (X.K24_下限なし == OK) & X.id.map({i: bool(v["K24_ひげで落とした足"]) for i, v in done.items()})).sum()))


def blind():
    """40 行(主の線 30・確かめる三角 10、id の sha256 順): 入る時刻より後の足をでたらめに替えて作り直す。1 時間前から替えた時に変わる行も数える。"""
    E = env(); X = rd(TAB.name).set_index("id"); J = E["J"]; d = E["C"]["d"]
    order = sorted(X.index[X.組 != "比べる"], key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    rows = [i for i in order if X.at[i, "形"] == "e2" and X.at[i, "組"] == "主"][:30] + [i for i in order if X.at[i, "形"] == "c_cf"][:10]
    for t in ("M5", "M15"): E["bars"].tf(t)

    def poison(T):
        undo = []; tot = 0

        def bad(a, e):
            n = min(len(a), len(e)); m = np.flatnonzero(np.asarray(e)[:n] > T); v = np.array(a, copy=True); v[m] = 500.0 + np.arange(len(m)) % 7; return v, len(m)
        for tf in list(d.arr):
            q = d.arr[tf]; e = d.end[tf]; new = [bad(a, e) for a in q]; tot += sum(n for _, n in new)
            d.arr[tf] = type(q)(v for v, _ in new) if isinstance(q, (tuple, list)) else np.array([v for v, _ in new]); undo.append((d.arr, tf, q))
        for B in {id(x): x for x in [J.b5, *J.B.values()]}.values():
            for c in "ohlc": undo.append((B, c, B[c])); B[c], n = bad(B[c], B["end"]); tot += n
        for t in ("M5", "M15"):
            df = E["bars"].tf(t)[0]
            for c in "ohlc": undo.append((df, c, df[c].values.copy())); v, n = bad(df[c].values, d.end[t]); df[c] = v; tot += n
        return undo, tot
    keys = ("K24", "K24_時刻", "K41", "K41_足の時刻", "K41_name", "逆向きの足", "K42_戻りの後")

    def run(back):
        bad_, hit, changed = [], 0, 0
        for i in rows:
            undo, tot = poison(ns(X.at[i, "入る時刻_utc"]) - np.timedelta64(back, "m")); changed += tot > 0
            try: got = one(E, i, check=False); df_ = [(i, k, X.at[i, k], got[k]) for k in keys if X.at[i, k] != got[k]]
            except Exception as ex: df_ = [(i, type(ex).__name__)]
            finally:
                for box, k, v in reversed(undo): box[k] = v
            bad_ += df_; hit += bool(df_)
        return bad_, hit, changed
    bad_, _, changed = run(0); _, hit, _ = run(60)
    print("後の足を替えた行", changed, "/", len(rows), "違い", len(bad_), bad_[:6], "| 1 時間前から替えると変わる行", hit)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
