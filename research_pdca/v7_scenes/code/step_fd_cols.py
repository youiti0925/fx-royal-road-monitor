"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。手順FD: 作り直しで写されなかった決まりを戻した列(前の表は変えない)。
K24_main(線 e2): step_cz_k24t の K24_sign2 に (a) 戻りは抜けを確かめた足(_dec)より後の足だけ (b) 帯の外(入る側)で終値が付いた後に届いた時だけ戻り、を足す。無ければ まだ。
  反転の足の種類と「入る直前の戻り(続いているひとかたまり)だけを見る」は同じ。c は全部まだのまま、c_cf は trirows5 の答えを写す。
K41_main: K40 が○ → その足 / ほかで K24_main が○ → その反転の足 / どちらも無い → 今の5分足。入る向きと逆の名前は数えない。
k28_*: 抜けた足(外へ出た足)と、状態を決めた足(0.3ATR)の終値が線から何pips・5分足ATR何本分か。○×は変えない。
python -B code/step_fd_cols.py build 秒(K24・途中を保存) / assemble(K40 を読んで K41 を付ける)"""
import gzip
import importlib.util
import inspect
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = TAB / "step_fd_cols.csv.gz"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fd")
K40_TABLE, K40_COL = "step_fg_k40.csv.gz", "K40_side"          # K40 を読む所(表が作り直されたら assemble をやり直すだけ)
JT = {"5分足": "M5", "15分足": "M15"}


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T = _load("fd_k24t", "step_cz_k24t.py"); S, K, np, pd, KIND = T.S, T.K, T.np, T.pd, T.KIND
OK, NG, WAIT = K.OK, K.NG, "まだ"
eps = 1e-9


def rd(f):
    p = Path(f)
    return pd.read_csv(p if p.is_absolute() else TAB / f, comment="#", dtype=str, keep_default_na=False)


def fix_with_dec():
    """step_cz_k24.patched(True, True) と同じ差し替え + 返した足が無い行でも _dec と状態を返す。"""
    src = inspect.getsource(K.one)
    a, b, c = "0.25 * atr(end[j]) + EPS", "w = 0.25 * (atr(T) if band is None else float(B[band][\"w\"][V.n_at(B[band], T) - 1])); out", "    if back is None: return out\n"
    assert a in src and b in src and c in src
    src = src.replace(a, "max(0.25 * atr(end[j]), 0.01) + EPS").replace(b, "w = max(0.25 * atr(T), 0.01); out")
    src = src.replace(c, "    out.update(_brk=st['brk'], _dec=st['dec'], _st=st['state'])\n" + c)
    ns = dict(K.__dict__); exec(src, ns); return ns["one"]


def judge_new():
    J = S.Judge(); J.fix = fix_with_dec(); return J


def signs_from(J, sg, line, w, start, n, tset):
    """step_cz_k24t.one の印の足と同じ式。"""
    b = J.b5; c, op, h, l = b["c"], b["o"], b["h"], b["l"]; near = l if sg > 0 else h; out = []
    for j in range(start, n):
        body = abs(c[j] - op[j]); lo = min(op[j], c[j]) - l[j]; up = h[j] - max(op[j], c[j]); wick, other = (lo, up) if sg > 0 else (up, lo)
        if sg * (near[j] - line(j)) <= w + eps and sg * (c[j] - line(j)) > w + eps and wick > eps and wick >= 0.5 * body - eps: out.append((j, "a"))
        if j in tset and wick > body + eps and wick > other + eps: out.append((j, "p"))
        k = J.candle(j)
        if k["engulf"] == sg: out.append((j, "b"))
        if k["colour"] == sg and k["body"] >= 2 - eps: out.append((j, "c"))
    return out


def last_run(q):
    if not q: return None
    start = q[-1]
    for j in reversed(q[:-1]):
        if j != start - 1: break
        start = j
    return start


def k24(J, i, T_s, prev, after=0):
    """線の行。prev = step_cz_k24t の行(同じ式を再現できるかも見る)。"""
    r = T.one(J, i, T_s); o = r["_o"]; f = o["_o"]; b = J.b5; sg = 1 if J.R[i]["ev"]["side"] == "買い" else -1
    brk, n, w, line = o["_brk"], o["_n"], o["_w"], o["_line"]; c, h, l, end = b["c"], b["h"], b["l"], b["end"]
    assert r["K24_sign2"] == prev["K24_sign2"], (i, r["K24_sign2"], prev["K24_sign2"])
    dec = f["_dec"] + after; stamp = lambda j: str(end[j])[:16]
    touch = [j for j in range(brk + 1, n) if l[j] <= line(j) + w + eps and h[j] >= line(j) - w - eps]
    left = next((j for j in range(brk, n) if sg * (c[j] - line(j)) > w + eps), None)
    q = [] if left is None else [j for j in touch if j > dec and j > left]
    start = last_run(q); signs = [] if start is None else signs_from(J, sg, line, w, start, n, set(q))
    ans = WAIT if start is None else OK if signs else NG
    old_t = prev["sign2_t"]; new_t = stamp(signs[0][0]) if signs else ""
    if ans == WAIT:
        why = ("帯の外(入る側)で終値が付いていない" if left is None else "抜けを確かめた足より後に帯へ届いた足が無い" if not any(j > dec for j in touch) else "帯の外で終値が付いた後の戻りが無い")
    elif ans == prev["K24_sign2"] and new_t == old_t: why = "変わらない"
    elif ans == OK: why = "確かめた足までの足を戻りに数えないので、反転の足が後の足になった" if prev["K24_sign2"] == OK else "戻りの始まりが後ろになった"
    else: why = "確かめた足より後の戻りに反転の足が無い" if prev["K24_sign2"] != ans else "変わらない"
    far = ""
    if left is not None:
        z = n if start is None else start
        far = max((float(sg * (c[j] - line(j))) for j in range(left, z)), default=float(sg * (c[left] - line(left))))
    atr = float(J.B["M5"]["w"][(n if start is None else start) - 1])
    cross = ""
    if signs:
        j = signs[0][0]; op = b["o"]; body = abs(c[j] - op[j]); cross = OK if any(k == "p" for q_, k in signs if q_ == j) and min(min(op[j], c[j]) - l[j], h[j] - max(op[j], c[j])) > body + eps else NG
    names = "・".join(KIND[k] for q_, k in signs if q_ == signs[0][0]) if signs else ""
    jt = lambda j: str(end[j] + np.timedelta64(9, "h"))[5:16].replace("T", " ")
    px = float(line(start if start is not None else min(dec, n - 1)))
    reason = f"線 {px:.3f} を {jt(brk)} に抜けて {jt(min(dec, n - 1))} に確かめた(日本時間)。"
    if ans == WAIT:
        reason += {"帯の外(入る側)で終値が付いていない": "帯の外(入る側)で終値が一度も付いていない(離れていない)",
                   "抜けを確かめた足より後に帯へ届いた足が無い": f"{100 * far:.1f} pips 離れたが、確かめた後に帯(±{100 * w:.1f} pips)へ戻った足が無い",
                   "帯の外で終値が付いた後の戻りが無い": f"{100 * far:.1f} pips 離れたが、離れた後に帯へ戻った足が無い"}[why] + " → まだ"
    else:
        reason += f"{100 * far:.1f} pips 離れ、{jt(start)} から戻り、" + (f"{jt(signs[0][0])} の{names}で返した → ○" if ans == OK else "入る時刻まで反転の足(ひげの返し・ピンバー・包み足・大きい足)が無い → ×")
    return dict(K24_理由=reason, K24_main=ans, K24_bar_t=new_t, K24_bar_name="・".join(KIND[k] for q_, k in signs if q_ == signs[0][0]) if signs else "", K24_start_t="" if start is None else stamp(start),
                K24_away_pips="" if far == "" else f"{100 * far:.1f}", K24_away_atr="" if far == "" else f"{far / atr:.2f}", K24_change=why, K24_cross=cross, K24_prev=prev["K24_sign2"],
                K24_bar_t_prev=old_t, K24_dec_t=stamp(dec), K24_break_state=f["_st"])


def long_wick_ok(bar, name):
    """「長い上ヒゲ・下ヒゲ」は ひげ > 実体。0.1pips に丸めた整数で比べる(同じ長さは誤差で○にしない)。"""
    if bar is None or name not in ("長い上ヒゲ", "長い下ヒゲ"): return True
    o, h, l, c = bar; wick = h - max(o, c) if name == "長い上ヒゲ" else min(o, c) - l
    return round(wick * 1000) > round(abs(c - o) * 1000)


def k41(sg, side_map, k40, k40_t, k40_name, k40_bar, k24_ans, k24_t, k24_name, now, round_wick=True):
    """now = () -> (時刻, 名前の一覧, (o,h,l,c))"""
    if k40 == OK: src, t, names, bar = "K40の足", k40_t, re.split("[/・]", k40_name), k40_bar
    elif k24_ans == OK: src, t, names, bar = "K24の足", k24_t, re.split("[/・]", k24_name), None
    else:
        t, names, bar = now(); src = "今の足"
    names = [x for x in names if x and (not round_wick or long_wick_ok(bar, x))]
    keep = [x for x in names if side_map.get(x, sg if x == "入る向きの片側のひげ" else 0) != -sg]
    return dict(K41_main=OK if keep else NG, K41_source=src, K41_bar_t=t, K41_name="/".join(keep), K41_dropped="/".join(x for x in names if x not in keep))


class Bars:
    """K41: 数えた足が、資料の型(ピンバー/包み足/はらみ足/大陽線/片側のヒゲが実体より明確に長い)を入る向きで満たすか。長さは 0.1pips の整数で比べ、同じは×。"""
    def __init__(self, d):
        self.d, self.cache = d, {}

    def tf(self, tf):
        if tf not in self.cache:
            d = self.d; o, h, l, c = d.arr[tf]; df = pd.DataFrame(dict(o=o, h=h, l=l, c=c, t=d.end[tf])); self.cache[tf] = (df, S.CD.atr(df))
        return self.cache[tf]

    def shapes(self, tf, j, sg):
        df, atr = self.tf(tf); k = S.CD.candle(df, j, atr); o, h, l, c = (float(df[q].iat[j]) for q in "ohlc")
        wick, other = (min(o, c) - l, h - max(o, c)) if sg > 0 else (h - max(o, c), min(o, c) - l)
        W, B, O = (round(v * 1000) for v in (wick, abs(c - o), other)); side = "下" if sg > 0 else "上"; out = []
        if W > B and W > O: out.append(f"{side}ヒゲピンバー")
        elif W > B: out.append(f"長い{side}ヒゲ")
        if k["engulf"] == sg: out.append("陽の包み足" if sg > 0 else "陰の包み足")
        if "はらみ足" in k["names"] and k["colour"] == sg: out.append("はらみ足")
        big = "大陽線" if sg > 0 else "大陰線"
        if big in k["names"]: out.append(big)
        return out, f"{W / B:.2f}" if B else "実体0"

    def k41(self, sg, T_s, k40, t40, tf40, k24, start):
        end = self.d.end; at = lambda tf, t: int(np.searchsorted(end[tf], np.datetime64(t, "ns"), "left"))
        n = int(np.searchsorted(end["M5"], np.datetime64(T_s, "ns"), "right"))
        if k40 == OK: src, tf, js = "K40の足", JT[tf40], [at(JT[tf40], t40)]
        elif k24 == OK: src, tf, js = "K24の戻りの足", "M5", list(range(at("M5", start), n))
        else: src, tf, js = "今の足", "M5", [n - 1]
        got = [(j, *self.shapes(tf, j, sg)) for j in js]; hit = [g for g in got if g[1]]
        last = hit[-1] if hit else None
        return dict(K41_main=OK if hit else NG, K41_source=src, K41_bar_t=str(end[tf][last[0]])[:16] if last else "", K41_name="/".join(last[1]) if last else "",
                    K41_本数=len(hit), K41_見た本数=len(js), K41_ひげ対実体=last[2] if last else got[-1][2])


class Env:
    def __init__(self):
        self.M = rd("step_dw6_main.csv.gz"); assert len(self.M) == 2892
        self.items = rd("step_ck_items.csv.gz").set_index("id")
        self.tri5 = rd("step_cx2_trirows5.csv.gz").set_index("id")
        self.prev24 = rd("step_cz_k24t.csv.gz").set_index("id")
        D = _load("fd_db", "step_db_tri.py"); self.m1, _c, self.d = D.A.load(); assert str(self.m1.t.max()) < "2024-02-01"
        self.I = _load("fd_items", "../../v7_items/code/items.py")

    def ohlc(self, d, tf, T_s):
        j = int(np.searchsorted(d.end[tf], np.datetime64(T_s, "ns"), "left")); assert d.end[tf][j] == np.datetime64(T_s, "ns"), (tf, T_s)
        return tuple(float(d.arr[tf][q][j]) for q in range(4))

    def now(self, T_s, sg, d=None):
        d = d or self.d; x = dict(d=d, sg=sg, tf="M5", R=dict(T=T_s + ":00")); k = self.I._last5(x)
        t = str(d.end["M5"][d.n_at("M5", np.datetime64(T_s, "ns")) - 1])[:16]
        return t, k["names"], self.ohlc(d, "M5", t)

    def prev41(self, i, shape):
        if shape == "c_cf": return self.tri5.at[i, "K41"], self.tri5.at[i, "K41_name"]
        if i in self.items.index: return self.items.at[i, "K41"], self.items.at[i, "K41_name"]
        return "", ""

    def row(self, J, x):
        """K24 と K28 の部分(重い方)。"""
        i, shape, T_s = x["id"], x["形"], x["入る時刻_utc"][:16]
        if shape == "e2":
            o = k24(J, i, T_s, self.prev24.loc[i]); o["sg"] = 1 if J.R[i]["ev"]["side"] == "買い" else -1
        else:
            prev = self.tri5.at[i, "K24"] if shape == "c_cf" else self.items.at[i, "K24"]
            why_ = self.tri5.at[i, "K24_why"] if shape == "c_cf" else "三角の今の形は抜けた足で入るので、抜けを確かめた後の戻りがまだ無い → まだ"
            o = dict(K24_理由=why_, K24_main=prev, K24_bar_t="", K24_bar_name="", K24_start_t="", K24_away_pips="", K24_away_atr="", K24_cross="", K24_prev=prev, K24_bar_t_prev="", K24_dec_t="", K24_break_state="",
                     K24_change="前の答えを写す(確かめた後の三角は抜けた足から見る決まり)" if shape == "c_cf" else "変わらない(三角の今の形は全部まだ)", sg=1 if x["向き"] == "買い" else -1)
            if shape == "c_cf" and prev == OK:
                if not hasattr(self, "C"): self.C = _load("fd_tr3", "step_cx2_trirows3.py").Ctx()
                q = self.C.k24(dict(self.tri5.loc[i].to_dict(), id=i)); s_ = q["_signs"]; assert q["K24_sign2"] == OK and s_, (i, q["K24_sign2"])
                o.update(K24_start_t=str(self.C.J.b5["end"][q["_start"]])[:16], K24_bar_t=str(self.C.J.b5["end"][s_[0][0]])[:16], K24_bar_name="・".join(KIND[k] for j, k in s_ if j == s_[0][0]))
        return dict(id=i, **o)


K28_OUT = r"外へ出た足(\d{4}-\d\d-\d\dT\d\d:\d\d)"
K28_DEC = r"(?:届いた足\)|線の外の最後の足)(\d{4}-\d\d-\d\dT\d\d:\d\d)の抜け幅(-?[\d.]+)pips=5分ATRの(-?[\d.]+)倍"


class K28:
    """抜けた足(外へ出た足)と状態を決めた足の、終値が線から出た幅。線と時刻は今の K28 の理由の文と同じ物。"""
    def __init__(self, E, J):
        self.E, self.J = E, J
        R = rd("step_ck_reasons.csv.gz"); R = R[R["item"] == "K28"].drop_duplicates("id"); self.line_why = dict(zip(R.id, R.numbers))
        self.c_why = rd("step_bn_items2.csv.gz").set_index("id").K28_why.to_dict(); self.cf_why = rd("step_cx2_trirows2.csv.gz").set_index("id").K28_why.to_dict()
        self.Dt = _load("fd_dbt", "step_db_tri.py"); self.tri = rd("step_bl_tri.csv.gz").set_index("id", drop=False)

    def one(self, i, shape, T_s, sg):
        J = self.J; b = J.b5; atr = J.B["M5"]["w"]; ix = lambda t: int(np.searchsorted(b["end"], np.datetime64(t, "ns"), "left"))
        why = (self.line_why.get(i, "") if shape == "e2" else self.c_why[i] if shape == "c" else self.cf_why[i])
        m, q = re.search(K28_OUT, why), re.search(K28_DEC, why)
        if shape == "e2":
            ln = J.line(J.R[i]["ev"]); at = lambda j: float(ln(j))
            if m: out = ix(m[1]); src = "理由の文の時刻"
            else: out = J.one(i, T_s)["_brk"]; src = "理由の文が無い行。抜けの足は線を読み直した"
        else:
            D = self.Dt; y = self.tri.loc[i.replace("_cf", "")]; d = self.E.d; L = D.line(d, y, "upper" if sg > 0 else "lower")
            jd = lambda j: int(np.searchsorted(d.end["M5"], b["end"][j], "left"))      # J の足の番号 → d の足の番号(時刻で合わせる)
            at = lambda j: float(D.at(L, d.n_at(y.tf, D.CY.read.prev5(d, jd(j)))))
            out = ix(m[1]); src = "理由の文の時刻"
        gap = lambda j: sg * (b["c"][j] - at(j))
        o = dict(k28_out_t=str(b["end"][out])[:16], k28_gap_pips=f"{100 * gap(out):.1f}", k28_gap_atr=f"{gap(out) / atr[out]:.2f}", k28_dec_t="", k28_dec_gap_pips="", k28_dec_gap_atr="", k28_src=src, k28_check="")
        if q:
            j = ix(q[1]); o.update(k28_dec_t=q[1], k28_dec_gap_pips=q[2], k28_dec_gap_atr=q[3])
            o["k28_check"] = OK if abs(100 * gap(j) - float(q[2])) <= .15 else NG          # 線の値が理由の文と同じ物か
        return o


def build(budget="100"):
    WORK.mkdir(parents=True, exist_ok=True); p = WORK / "build.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    E = Env(); J = judge_new(); side = rd("step_cx2_trirows5.csv.gz").set_index("id")["向き"].to_dict()
    side.update(rd("step_dw5_main.csv.gz").set_index("id")["向き"].to_dict()); t0 = time.time(); last = t0
    for x in E.M.to_dict("records"):
        if x["id"] in done: continue
        done[x["id"]] = E.row(J, dict(x, 向き=side.get(x["id"], "")))
        if time.time() - last > 20: p.write_bytes(pickle.dumps(done)); last = time.time(); print("できた", len(done), flush=True)
        if time.time() - t0 > float(budget): break
    p.write_bytes(pickle.dumps(done)); print("できた", len(done), "/", len(E.M), f"{time.time() - t0:.0f}秒")


def assemble():
    """K40 を読んで K41 を付け、表を書く(軽い。K40 の表が変わったらこれだけやり直す)。"""
    done = pickle.loads((WORK / "build.pkl").read_bytes()); E = Env(); G = rd(K40_TABLE).set_index("id"); rows = []; J = judge_new(); bars = Bars(E.d); gap = K28(E, J)
    for x in E.M.to_dict("records"):
        i, shape, T_s = x["id"], x["形"], x["入る時刻_utc"][:16]; o = dict(done[i]); sg = o.pop("sg"); g = G.loc[i]; assert g["入る時刻_utc"] == T_s, i
        k40 = g[K40_COL]; t40, n40, bar40 = "", "", None
        if k40 == OK: t40, n40 = g["足の時刻"], g["足の種類"]; bar40 = E.ohlc(E.d, JT[g["足の分足"]], t40)
        all_ok = k41(sg, E.I.NAME_SIDE, k40, t40, n40, bar40, o["K24_main"], o["K24_bar_t"], o["K24_bar_name"], lambda: E.now(T_s, sg))["K41_main"]
        o.update(bars.k41(sg, T_s, k40, t40, g["足の分足"], o["K24_main"], o["K24_start_t"])); o["K41_全部○の版"] = all_ok; o["K41_K40"] = k40
        o["K41_prev"], o["K41_name_prev"] = E.prev41(i, shape)
        o.update(gap.one(i, shape, T_s, sg))
        if shape == "e2":
            full = k24(J, i, T_s, E.prev24.loc[i]); assert (full["K24_main"], full["K24_bar_t"]) == (o["K24_main"], o["K24_bar_t"]), i
            o["K24_理由"] = full["K24_理由"]
        else:
            o["K24_理由"] = E.tri5.at[i, "K24_why"] if shape == "c_cf" else "三角の今の形は抜けた足で入るので、抜けを確かめた後の戻りがまだ無い → まだ"
        if shape == "e2":                          # 比べる列: 確かめた足 = 0.3ATR に届いた足の次の足(FIX 77・v7_items confirm_bar の数え方)
            v = k24(J, i, T_s, E.prev24.loc[i], after=1); o["K24_main_kc"], o["K24_bar_t_kc"] = v["K24_main"], v["K24_bar_t"]
        else: o["K24_main_kc"], o["K24_bar_t_kc"] = o["K24_main"], o["K24_bar_t"]
        rows.append(o)
    X = pd.DataFrame(rows); assert len(X) == 2892
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算していない。K24_main・K41_main(K40 は {K40_TABLE} の {K40_COL})。作り方 code/step_fd_cols.py\n"
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("K28 文との違い", X[X.k28_check == NG].id.tolist()[:10], int((X.k28_check == NG).sum()), "抜けた足が0.3ATR未満", int((X.k28_gap_atr.astype(float) < .3).sum()))
    print(X.K24_main.value_counts().to_dict(), X.K41_main.value_counts().to_dict(), X.K41_source.value_counts().to_dict())
    d = X[X.K41_main != X["K41_全部○の版"]]; print("全部○の版から変わる", len(d), d.groupby(["K41_全部○の版", "K41_main", "K41_source"]).size().to_dict())
    for i in ("R2571", "X3274", "X6362"):
        y = X.set_index("id").loc[i]; print(i, y["K41_全部○の版"], "→", y.K41_main, y.K41_source, y.K41_name, y.K41_ひげ対実体)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
