"""実験。観測専用 / 売買未使用。IDEA_SPEC の BS(S1〜S9 損切り)と BE(E1〜E8 入り方・R1・R2 入り直し)。土台 = step_ix_base.py。直し 1 の 9・12・13・14・15、直し 2 の 22・23、直し 3 の 30 の版。
python3 -B step_ix_bsbe_parts.py build     E の損切りと利確の部品(主の道具)を 2022〜2024 のファイルだけから作り直す
python3 -B step_ix_bsbe.py test            作り物の足だけ(手の例・先の足/逆向きの間違いが落ちる・royal の sim と同じ)
python3 -B step_ix_bsbe.py part 秒         本物の場面(主 1,693 + e2 が来なかった場面)。時間が来たら止まる。済むまで繰り返す。勝ち負けは計算しない
python3 -B step_ix_bsbe.py merge           -> tables/step_ix_bsbe.csv.gz(主の S・E)と step_ix_bsbe_all.csv.gz(全部の場面の E)
python3 -B step_ix_bsbe.py mirror 秒 / mirror parts 秒 / cut 秒 / hand 秒   鏡の試し・後の足を消す・生の足から手で(step_ix_bsbe_check.py)
確かめの中身は step_ix_bsbe_test.py と step_ix_bsbe_check.py、絵は step_ix_bsbe_pics.py。
本物の足では 走らせる を呼ばない。R1・R2 の起きた回は主の結果を使うので本物では動かさない。
E1・E2・E4(直し 3 の 30): E3・E8 と同じ分け方。主の列は e0 より後に閉じた合図。E1 = 5 分足の閉じた時刻が e0 より後、E2 = e0 より後の分で新しく山を越えた(前の分は越えていない。AI の仮)。
 E4 = e0 の分の始値がもう注文の値段以上なら主の列は「対象外(もう越えている)」、_e0 で e0 の始値。e0 の分の途中で届いた分は主の列(時刻は e0 の分、値段は注文の値段)。
E3・E8(直し 2 の 22): 主の列は、場面が分かった時(e0)より後に閉じた 1 分足の最初の合図。合図 = 抜けた・戻った「その時」で、E3 は前の分が線の上でなく今の分が上(AI の仮)、E8 は外に出て中へ閉じた組。
 e0 より前に合図が出ていて e0 で入る形は、中身が e0 なので _e0 の列(判定しない。追記 29)。
R1(直し 2 の 23): 損切りは主の決まり s6、利確が損切りの 2 倍に足りなければ見送り。今までの形は R1_前。
買いで書いた説明。売りは上下が逆。値段の決まりで資料・指示に無い所は「AI の仮」。

S: 関数は dict(状態=使う/対象外/分からない/置けない, 損切り=値段) を返す。利確は主のまま。
E: 関数は「入る所」だけを返す dict(状態=入る/入らない/対象外/分からない, t, 値段, 途中)。損切りと利確は後で、その形で入る時までの足で主と同じ決まりで付ける(直し 1 の 14)。
 前も=False: 場面が分かる時(e0)より前の合図は、分かった時の始値で入る(主の e2 と同じ)。前も=True: 合図の所で入る(場面になると後で分かる = 後知り。横に置くだけ)。
 触れた 5 分足の中では入らない(その足が閉じた後)。「線に触れる」= 線から 5 分足 ATR の 0.25 倍以内(0.1 倍は _01)。
 文に無い取り消し(主の損切りに先に触れた・線の向こうで閉じた)は止めずに印の列(印_損切り値に先・印_線の向こうで閉じた)。
"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent; FOLDER = HERE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ix3/bsbe_e0")
OUT = TAB / "step_ix_bsbe.csv.gz"
OUT_ALL = TAB / "step_ix_bsbe_all.csv.gz"


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("ix_base_bsbe", "step_ix_base.py")
L = _load("ix_l_bsbe", "step_ix_l.py")          # 足の作り方(build_bars)と線の材料(materials)を読むだけ
sys.path.insert(0, str(ROOT / "scripts")); import picture_gate  # noqa: E402

PIP, EPS = .01, 1e-6
MIN = np.timedelta64(1, "m"); M5 = np.timedelta64(5, "m")
NS = lambda s: np.datetime64(s, "ns")
END = pd.Timestamp("2024-02-01")
MUT = None                                      # 確かめ用: "先" = わざと先の足を見る / "逆" = 向きを逆に


# ================= 値段の入れ物 =================
class 値段:
    def __init__(self, df):
        """df = 列 t(1分の始まり UTC)と Bid/Ask の Open High Low Close。"""
        self.t = df.t.values.astype("datetime64[ns]"); self.n = len(self.t)
        for k, s, f in (("bo", "Bid", "Open"), ("bh", "Bid", "High"), ("bl", "Bid", "Low"), ("bc", "Bid", "Close"),
                        ("ao", "Ask", "Open"), ("ah", "Ask", "High"), ("al", "Ask", "Low"), ("ac", "Ask", "Close")):
            setattr(self, k, df[s + f].values.astype(float))
        self.B = L.build_bars(pd.DataFrame(dict(t=self.t, o=self.bo, h=self.bh, l=self.bl, c=self.bc)))
        self.gaps = np.flatnonzero(np.diff(self.t) > B.HOLE) + 1
        self.day = L.day_key(pd.DatetimeIndex(self.t)).values
        m5 = self.B["M5"]; self.e5 = m5["end"]; self._v = {}

    def k(self, when):
        """when 以後の最初の 1 分の番号。"""
        return int(np.searchsorted(self.t, NS(when), "left"))

    def j5(self, k):
        """1 分 k が入っている 5 分足の番号。"""
        return int(np.searchsorted(self.e5, self.t[k] + MIN, "left"))

    def nclosed(self, tf, when):
        n = int(np.searchsorted(self.B[tf]["end"], NS(when), "right"))
        return min(n + 1, len(self.B[tf]["end"])) if MUT == "先" else n

    def holed(self, a, z):
        """a〜z がデータの穴にかかるか。"""
        a, z = NS(a), NS(z)
        if a >= NS("2021-01-01"): return B.穴にかかる(a, z)                          # 本物: 直し 1 の 1(穴は 2023-07 の 1 つ。休みは穴にしない)
        return any(self.t[g - 1] < z and self.t[g] > a for g in self.gaps)          # 作り物: 60 時間より長い切れ目

    def view(self, sg):
        """向きをそろえた (順の端, 逆の端, 終値)。"""
        if sg not in self._v:
            self._v[sg] = (self.bh, self.bl, self.bc) if sg > 0 else (-self.bl, -self.bh, -self.bc)
        return self._v[sg]


def sg_(q):
    return -q["s"] if MUT == "逆" else q["s"]


def S結果(sg, q, px):
    if px is None: return dict(状態="分からない", 損切り=None)
    px = round(float(px), 3)
    if not sg * (q["E"] - px) > EPS: return dict(状態="置けない", 損切り=px)
    return dict(状態="使う", 損切り=px)


def S無し(x="対象外"):
    return dict(状態=x, 損切り=None)


def _先の端(P, q, sg):
    """わざと間違えた作り: 入った後の一番逆の値段の外に損切りを置く。"""
    k = P.k(q["T"]); hi, lo, _ = P.view(sg)
    return sg * (float(lo[k:k + 600].min()) - PIP) if k < P.n else None


def _表の損切り(P, q, sg, px):
    return S結果(sg, q, _先の端(P, q, sg) if MUT == "先" else px)


# ================= S(損切り) =================
def S1(P, q):
    """4 時間足の戻りの帯(step_gb5_cols の K31 の波)がある場面: 78.6% の線の外 1 pip。"""
    sg = sg_(q)
    if q.get("波0") is None: return S無し()
    a, z = q["波0"], q["波1"]
    if not sg * (z - a) > EPS: return S無し("分からない")
    return _表の損切り(P, q, sg, z - .786 * (z - a) - sg * PIP)


def S2(P, q):
    """主の損切りと「入る時の線から 場面の足の ATR×0.5 外」の遠い方。"""
    sg = sg_(q)
    if q.get("線値") is None: return S無し("分からない")
    n = P.nclosed(q["stf"], q["T"])
    if n < 1: return S無し("分からない")
    x = q["線値"] - sg * .5 * float(P.B[q["stf"]]["atr"][n - 1])
    return S結果(sg, q, sg * min(sg * q["stop"], sg * x))


def S3(P, q, 頭=False):
    """首の線の場面: 型の後ろの山(買いは谷)の外 1 pip。三尊は右肩(scene_lines の b_px)。頭=True は一番外の山(頭)。"""
    sg = sg_(q)
    if q["kind"] != "首": return S無し()
    p = q.get("頭px") if 頭 else q.get("b_px")
    if p is None: return S無し("分からない")
    return _表の損切り(P, q, sg, p - sg * PIP)


def S4(P, q):
    """e2 が待った 1 分足の底(step_bj_e2 の e2_bottom_px)の外 1 pip。"""
    sg = sg_(q)
    if q.get("底") is None: return S無し()
    return _表の損切り(P, q, sg, q["底"] - sg * PIP)


def S5(q, 分=1, 倍=2.0):
    """主の損切りの値段を 分 足の終値が越えたら次の始値で降りる。保険に損切り幅の 倍 の所は触れたら切る。R の 1 は主の幅。-> 形"""
    s = sg_(q)

    def start(c):
        w = abs(c.入る値段 - c.損切り); c.幅 = w; c.状態["線"] = c.損切り
        c.損切りを(c.入る値段 - s * 倍 * w)

    def f(c):
        px = c.今の値段()
        if MUT == "先": px = float((c.B.p["BidClose" if s > 0 else "AskClose"])[min(c.k, c.B.n - 1)])
        if s * (px - c.状態["線"]) < -EPS: c.降りる(理由="終値")
    return B.形(始め=start, 判断={分: f})


def 前の2日(P, T):
    """T の取引の日より前の、データのある 2 日 -> (1分の番号の始め, 終わり) か None(穴)。"""
    d = L.day_key(pd.DatetimeIndex([pd.Timestamp(NS(T))])).values[0]
    z = int(np.searchsorted(P.day, d, "right" if MUT == "先" else "left"))
    a = z
    for _ in range(2):
        if a == 0: return None
        a = int(np.searchsorted(P.day, P.day[a - 1], "left"))
    if P.holed(P.t[a], T): return None
    return a, z


def S6(P, q):
    """直前 2 営業日(22:00 UTC 区切り)と、今の営業日の入る時までの安値(売りは高値、Bid)の外 1 pip。"""
    sg = sg_(q); r = 前の2日(P, q["T"])
    if r is None: return S無し("分からない")
    hi, lo, _ = P.view(sg); z = P.k(q["T"])                                        # 入る分より前の足まで
    if MUT == "先": z = min(z + 600, P.n)
    return S結果(sg, q, sg * (float(lo[r[0]:z].min()) - PIP))


def S7(P, q):
    """入る時より前の主の場面だけの、損切り幅のまん中(q['固定幅'] 円。30 場面に足りない間は None = 作れない)。"""
    sg = sg_(q)
    if q.get("固定幅") is None: return S無し("分からない")
    return _表の損切り(P, q, sg, q["E"] - sg * q["固定幅"])


def S8(P, q):
    """L11 が有の場面: 近い物(節目)のうち一番外の値段の 2 pips 外。"""
    sg = sg_(q)
    if q.get("L11") != "有": return S無し("分からない" if q.get("L11") == "分からない" else "対象外")    # L11 は直し 1 の 6 で 有・無
    far = min(q["節目"], key=lambda v: sg * v)
    return _表の損切り(P, q, sg, far - sg * 2 * PIP)


def 横ばい(P, q):
    """L6 と同じ数え方: 抜け始めの 5 分足の前に閉じた場面の足で、終値の幅が ATR×2 に収まる連続の本数。-> (本数, 始めの番号, 終わりの番号)"""
    b = P.B[q["stf"]]; n = P.nclosed(q["stf"], q["T"] if MUT == "先" else NS(q["brk"]) - M5)
    if n < 1: return None
    wid = 2 * float(b["atr"][n - 1]); cl = b["c"]; mx = mn = cl[n - 1]; cnt = 0
    for j in range(n - 1, -1, -1):
        mx, mn = max(mx, cl[j]), min(mn, cl[j])
        if mx - mn > wid + 1e-9: break
        cnt += 1
    return cnt, n - cnt, n


def S9(P, q):
    """抜ける前の横ばいが 5 本以上: 横ばいの安値(売りは高値)の外 1 pip。"""
    sg = sg_(q); r = 横ばい(P, q)
    if r is None: return S無し("分からない")
    cnt, a, z = r
    b = P.B[q["stf"]]
    if P.holed(b["end"][max(a - 1, 0)], q["T"]): return S無し("分からない")
    if cnt < 5: return S無し()
    return S結果(sg, q, float(b["l"][a:z].min()) - PIP if sg > 0 else float(b["h"][a:z].max()) + PIP)


def 損切り形(px):
    """S の形: 入る時に損切りを px にするだけ(R の 1 は新しい幅)。"""
    return B.形(始め=lambda c: c.損切りを(px))


S_FORMS = dict(S1=S1, S2=S2, S3=S3, S4=S4, S6=S6, S7=S7, S8=S8, S9=S9)


def 固定幅_前まで(T, 一覧):
    """一覧 = [(入る時刻, 損切り幅)]。T より前の場面だけのまん中。30 に足りなければ None。"""
    v = [w for t, w in 一覧 if (t <= T if MUT == "先" else t < T)]
    return None if len(v) < 30 else round(float(np.median(v)), 3)


# ================= E(入り方) =================
def E結果(状態, t=None, 値段=None, 途中=False):
    return dict(状態=状態, t=t, 値段=值(値段), 途中=途中)


def 值(x):
    return None if x is None else round(float(x), 3)


def 切れた(P, q, sg, a, k):
    """印だけに使う(入るのは止めない): 1 分 a から k の前までに、場面の時の損切りの値段(q['印の損切り'])に触れたか。"""
    st = q.get("印の損切り", q.get("stop"))
    if st is None or k <= a: return None
    return bool((P.bl[a:k] <= st + EPS).any()) if sg > 0 else bool((P.ah[a:k] >= st - EPS).any())


def 印(P, q, t):
    """入る時刻 t までの印。-> (損切りの値段に先に触れた, 線の向こうで 5 分足が閉じた) の ○ / 空。"""
    x = 触れ(P, q)
    if x is None: return "", ""
    sg = sg_(q); jt, a = x; k = P.k(t); hit = 切れた(P, q, sg, a, k)
    m = P.B["M5"]; z = int(np.searchsorted(P.e5, NS(t), "right"))
    closed = any(sg * (m["c"][j] - q["線"](P, j)) < -1e-9 for j in range(jt + 1, z))
    return "○" if hit else "", "○" if closed else ""


def 成行(P, q, sg, k, a):
    """1 分 k の始値で入る。a = 穴を見始める 1 分。"""
    if MUT == "先": k = max(k - 1, 0)
    if k >= P.n: return E結果("入らない")
    if P.holed(P.t[a], P.t[k]): return E結果("分からない")
    return E結果("入る", P.t[k], float(P.ao[k] if sg > 0 else P.bo[k]))


def 触れ後(P, q):
    """触れた 5 分足が閉じた後の最初の 1 分。"""
    return P.k(NS(q["触"]))


def 合図で入る(P, q, sg, k_sig, a, 前も):
    """合図の後の最初の 1 分 k_sig。触れた 5 分足の中では入らない。前も=False は場面が分かる時(e0)より前なら e0 の始値。"""
    k = max(k_sig, 触れ後(P, q)) if 前も else max(k_sig, P.k(q["e0"]))
    return 成行(P, q, sg, k, a)


def 触れ(P, q):
    """-> (触れた 5 分足の番号 jt, その足の始まりの 1 分の番号) か None。"""
    if not q.get("触"): return None
    jt = int(np.searchsorted(P.e5, NS(q["触"]), "left"))
    return jt, P.k(P.e5[jt] - M5)


def E1(P, q, 前も=False, e0版=False):
    """線に触れた足から 48 本まで: 入る向きの実体が 5 分足 ATR 以上の足が閉じた次の始値。
    主の列は閉じた時刻が e0 より後の足(直し 3 の 30)。e0版 = e0 かそれより前に閉じた足があれば e0 の始値(無ければ対象外)。"""
    sg = sg_(q); x = 触れ(P, q)
    if x is None: return E結果("対象外")
    jt, a = x; m = P.B["M5"]
    for j in range(jt, min(jt + 48, len(P.e5))):
        if sg * (m["c"][j] - m["o"][j]) >= m["atr"][j] - 1e-9:
            先の合図 = P.e5[j] <= NS(q["e0"])
            if e0版: return 合図で入る(P, q, sg, P.k(P.e5[j]), a, False) if 先の合図 else E結果("対象外")
            if 前も or not 先の合図: return 合図で入る(P, q, sg, P.k(P.e5[j]), a, 前も)
    if e0版: return E結果("対象外")
    if P.holed(P.t[a], P.e5[min(jt + 47, len(P.e5) - 1)]): return E結果("分からない")
    return E結果("入らない")


def 山越え(P, sg, start, end):
    """主の e2 と同じ形(底 → 山 → 底より高い押し → 山を終値で越える)を 1 分 start から探す。
    -> 1 分ごとに (k, 越えたか, 今の山の番号か None, 今の底の番号)。k の足が閉じた時点の物。"""
    hi, lo, cl = P.view(sg); b = None; peaks = []; pair = None
    ph = lambda p: hi[p] > hi[p - 1] and hi[p] > hi[p - 2] and hi[p] >= hi[p + 1] and hi[p] >= hi[p + 2]
    pl = lambda p: lo[p] < lo[p - 1] and lo[p] < lo[p - 2] and lo[p] <= lo[p + 1] and lo[p] <= lo[p + 2]
    for k in range(start, min(end, P.n)):
        if b is None or lo[k] < lo[b] - 1e-9: b, peaks, pair = k, [], None
        p = k - 2
        if p > b and p >= 2:
            if ph(p): peaks.append(p)
            if pl(p) and lo[p] > lo[b] + 1e-9:
                for h in reversed(peaks):
                    if h < p and cl[h + 1:p + 1].max() <= hi[h] + 1e-9:
                        if pair is None or h >= pair[0]: pair = (h, p)
                        break
        yield k, bool(pair and cl[k] > hi[pair[0]] + 1e-9), None if pair is None else pair[0], b


def 戻された(P, q, sg, k, after):
    """1 分 k が閉じた時に 5 分足が閉じ、その終値が線の向こうへ戻っているか(after より後の足だけ)。"""
    t = P.t[k] + MIN; j = int(np.searchsorted(P.e5, t, "left"))
    if not (j < len(P.e5) and P.e5[j] == t and t > after): return False
    return sg * (P.B["M5"]["c"][j] - q["線"](P, j)) < -1e-9


def 触れた1分(P, q, sg, k, 幅=.25):
    j = P.j5(k); _, lo, _ = P.view(sg)
    atr = float(P.B["M5"]["atr"][max(j - 1, 0)])
    return lo[k] <= sg * q["線"](P, j) + 幅 * atr + 1e-9           # 「線に触れる」= 0.25×ATR(直し 1 の 15)


def E2(P, q, 前も=False, 幅=.25, e0版=False):
    """線に触れて 0.5×ATR(5分足)以上離れ、もう一度触れて、そこから主の e2 と同じ山越え。触れた足から 48 本まで。
    線の向こうで閉じても止めない(印の列)。底を割ったら山は作り直し(e2 の形そのもの)。
    主の列は e0 より後の分で新しく越えた所(直し 3 の 30)。e0版 = e0 より前に形がそろっていれば e0 の始値(e0 の分の足は見ない)。無ければ対象外。"""
    sg = sg_(q); x = 触れ(P, q)
    if x is None: return E結果("対象外")
    jt, a = x; m = P.B["M5"]; hi, _, _ = P.view(sg)
    away = sg * q["線"](P, jt) + .5 * float(m["atr"][jt])
    end = P.k(P.e5[min(jt + 47, len(P.e5) - 1)])
    left = second = None
    for k in range(a, min(end, P.n)):
        if left is None:
            if k >= P.k(P.e5[jt]) and hi[k] >= away - 1e-9: left = k
        elif k > left and 触れた1分(P, q, sg, k, 幅): second = k; break
    if second is None:
        if e0版: return E結果("対象外")
        return E結果("分からない" if P.holed(P.t[a], P.t[min(end, P.n - 1)]) else "入らない")
    k0 = P.k(q["e0"]); done = False; bot = None; 前の分 = False
    for k, ok, _h, b in 山越え(P, sg, second, end):
        if e0版 and k >= k0: break                                        # e0 の分の足で底が変わっても、e0 の始値で決める時には分からない
        if bot is None or b != bot: bot, done = b, False                  # 底を割ったら、前にそろった形は消える
        if 前も:
            if ok: return 成行(P, q, sg, max(k + 1, 触れ後(P, q)), a)
            continue
        if k >= k0:
            if ok and not 前の分: return 成行(P, q, sg, k + 1, a)
        elif ok: done = True
        前の分 = ok
    if e0版: return 成行(P, q, sg, k0, a) if done else E結果("対象外")
    return E結果("分からない" if P.holed(P.t[a], P.t[min(end, P.n - 1)]) else "入らない")


def E3(P, q, 前も=False, 幅=.25, e0版=False):
    """抜けて一番進んだ所から線に触れる所までの 1 分足の山 2 点の下がる線(一番急でない物)を、1 分足の終値が抜けた次の始値。
    山は、抜ける足より前に右の 2 本が閉じた物だけ。一番進んだ所は触れた足の終わりまでから選び、入るのはその後。"""
    sg = sg_(q); x = 触れ(P, q)
    if x is None: return E結果("対象外")
    if not q.get("brk"): return E結果("分からない")
    jt, a = x; hi, lo, cl = P.view(sg)
    k0 = P.k(NS(q["brk"]) - M5); z = P.k(P.e5[jt])
    if k0 >= z: return E結果("分からない")
    p = k0 + int(z - k0 - 1 - np.argmax(hi[k0:z][::-1]))
    t1 = next((k for k in range(p + 1, z) if 触れた1分(P, q, sg, k, 幅)), z - 1)
    end = P.k(P.e5[min(jt + 47, len(P.e5) - 1)])
    piv = [i for i in range(max(p, 2), min(t1 + 1, P.n - 2)) if hi[i] > hi[i - 1] and hi[i] > hi[i - 2] and hi[i] >= hi[i + 1] and hi[i] >= hi[i + 2]]
    any_line = False; 上 = False; ke = P.k(q["e0"])
    pv = np.array(piv, int); ph = np.asarray(hi[pv], float); used = 0; best = None          # best = (傾き, 始めの山の番号)。山が増えた分だけ足す(長い場面で遅くならないように)
    for k in range(t1, min(end, P.n)):
        while used < len(pv) and pv[used] + 2 < k:
            j, hj = pv[used], ph[used]; m_ = hj < ph[:used] - 1e-9
            if m_.any():
                i_ = pv[:used][m_]; sl_ = np.round((hj - ph[:used][m_]) / (j - i_), 9)      # 同じ傾きは小数の誤差で入れ替わらないように丸める(鏡の試し)
                top = float(sl_.max()); c = (top, int(i_[sl_ == top].max()))
                if best is None or c > best: best = c
            used += 1
        if best is None: continue
        any_line = True; sl, i = best
        前の分, 上 = 上, bool(cl[k] > hi[i] + sl * (k - i) + 1e-9)
        if e0版:
            if k >= ke: break                                              # e0 より前に合図は無かった
            if 上: return 合図で入る(P, q, sg, k + 1, a, False)
        elif 前も:
            if 上: return 合図で入る(P, q, sg, k + 1, a, True)
        elif k >= ke and 上 and not 前の分:
            return 合図で入る(P, q, sg, k + 1, a, False)
    if e0版: return E結果("対象外")
    if P.holed(P.t[a], P.t[min(end, P.n - 1)]): return E結果("分からない")
    return E結果("入らない" if any_line else "対象外")


def E4(P, q, 前も=False, e0版=False):
    """e2 の形の今の山の値段 +0.1 pip に逆指値(買いは Ask が届いた分)。山はその分の前の足までで分かる物(後で入れ替わる前の山にも置く)。
    置くのは e0 から(前も=True は山が分かった所から)。e0+30 分まで。e0 より後に、置いた注文の形の底を割ったら取り消し(主の e2 と同じ)。線の向こうで閉じても止めない(印)。
    直し 3 の 30: e0 の分の始値がもう注文の値段以上なら、主の列は「対象外(もう越えている)」、e0版 はその始値で入る(そうでなければ e0版は対象外)。"""
    sg = sg_(q); x = 触れ(P, q)
    if x is None: return E結果("対象外")
    _jt, a = x; ke = P.k(q["e0"])
    if ke >= P.n and not 前も: return E結果("対象外" if e0版 else "入らない")
    start = min(a, ke); limit = (P.t[ke] if ke < P.n else NS(q["e0"])) + np.timedelta64(30, "m")        # 前も=True は e0 の前で入るので、足が e0 まで無くても探す
    hi, lo, _ = P.view(sg)
    山, bot = None, None
    gen = 山越え(P, sg, start, P.n)
    for k in range(start, P.n):
        if P.t[k] + MIN > limit: break
        _k, _ok, h2, b2 = next(gen)
        now = h2 if MUT == "先" else 山                                    # k の足より前に分かっている山
        if now is not None and (前も or k >= ke) and (前も is False or k >= 触れ後(P, q)):
            level = sg * float(hi[now]) + sg * .001
            o, h = (P.ao[k], P.ah[k]) if sg > 0 else (P.bo[k], P.bl[k])
            if not 前も and k == ke and sg * (o - level) >= -EPS:             # e0 の時にもう越えている
                if P.holed(P.t[start], P.t[k]): return E結果("分からない")
                return E結果("入る", P.t[k], o) if e0版 else E結果("対象外(もう越えている)")
            if e0版: break
            if sg * (h - level) >= -EPS:
                if P.holed(P.t[start], P.t[k]): return E結果("分からない")
                mid = sg * (o - level) < -EPS; return E結果("入る", P.t[k], level if mid else o, bool(mid))
        if e0版 and k >= ke: break
        if k >= ke and 山 is not None and lo[k] < lo[bot] - 1e-9: return E結果("入らない")        # 置いた注文は、その形の底を割ったら取り消し
        山, bot = h2, b2
    if e0版: return E結果("対象外")
    if P.holed(P.t[start], limit): return E結果("分からない")
    return E結果("入らない")


def E5(P, q):
    """主の入る時刻の後、越えた山の値段に指値(買いは Ask が下りて来た分)。60 分まで。e2 が来た主の場面だけ。"""
    sg = sg_(q)
    if q.get("山") is None: return E結果("入らない" if q.get("主") is False else "対象外")
    level = q["山"]; k0 = P.k(q["T"])
    if MUT == "先": k0 = max(k0 - 5, 0)
    limit = NS(q["T"]) + np.timedelta64(60, "m")
    for k in range(k0, P.n):
        if P.t[k] >= limit: break
        o, l = (P.ao[k], P.al[k]) if sg > 0 else (P.bo[k], P.bh[k])
        if sg * (l - level) <= EPS:
            if P.holed(q["T"], P.t[k]): return E結果("分からない")
            mid = sg * (o - level) > EPS; return E結果("入る", P.t[k], level if mid else o, bool(mid))
    if P.holed(q["T"], limit): return E結果("分からない")
    return E結果("入らない")


def E6(P, q):
    """e0 と e2(主)を半分ずつ。-> e0 の半分(e2 の半分は主があれば主のまま)。R は 0.5×e0 の R + 0.5×主の R(AI の仮)。"""
    sg = sg_(q)
    if q.get("e0px") is None: return E結果("対象外")
    t, px = NS(q["e0"]), q["e0px"]
    if MUT == "先":
        k = max(P.k(t) - 1, 0); t, px = P.t[k], float(P.ao[k] if sg > 0 else P.bo[k])
    return E結果("入る", t, px)


def E7(P, q):
    """主の入る時の売り買いの差がふだんの 3 倍を超えたら、3 倍以下に戻った最初の分で入る(30 分まで)。"""
    sg = sg_(q)
    if q.get("主") is False: return E結果("入らない")                   # 主が入らない場面は、この形も入らない
    u = q.get("ふだん差")
    if u is None: return E結果("分からない")
    lim = 3 * max(u, .1)                                   # ふだんの差 0.0 の時は 0.1 pip とする(AI の仮)
    k0 = P.k(q["T"]); sp = lambda k: round(100 * float(P.ao[k] - P.bo[k]), 1)
    if k0 >= P.n: return E結果("入らない")
    if MUT == "先": k0 = max(k0 - 1, 0)
    if sp(k0) <= lim + 1e-9:
        if MUT: return 成行(P, q, sg, P.k(q["T"]), P.k(q["T"]))
        return E結果("入る", NS(q["T"]), q["E"])
    for k in range(k0 + 1, P.n):
        if P.t[k] > NS(q["T"]) + np.timedelta64(30, "m"): break
        if sp(k) <= lim + 1e-9: return 成行(P, q, sg, k, k0)
    if P.holed(q["T"], NS(q["T"]) + np.timedelta64(30, "m")): return E結果("分からない")
    return E結果("入らない")


def E8(P, q, 前も=False, e0版=False):
    """線に触れた後、1 分足の終値が 20 本 −1σ(売りは +1σ)の外に出て、入る向きの足で中へ閉じた次の始値。触れた足から 48 本まで。"""
    sg = sg_(q); x = 触れ(P, q)
    if x is None: return E結果("対象外")
    jt, a = x; end = P.k(P.e5[min(jt + 47, len(P.e5) - 1)])
    lo_i = max(a - 20, 0); c = pd.Series(sg * P.bc[lo_i:min(end, P.n)])
    band = (c.rolling(20).mean() - c.rolling(20).std(ddof=0)).values; c = c.values; out = False; ke = P.k(q["e0"])
    for k in range(a, min(end, P.n)):
        if e0版 and k >= ke: break
        i = k - lo_i
        if not np.isfinite(band[i]): continue
        if c[i] < band[i] - 1e-9: out = True
        elif out and c[i] > band[i] + 1e-9 and sg * (P.bc[k] - P.bo[k]) > 1e-9:
            if not (前も or e0版 or k >= ke): out = False; continue              # e0 より前の合図は e0版の物。次の組を待つ
            return 合図で入る(P, q, sg, k + 1, a, 前も)
    if e0版: return E結果("対象外")
    if P.holed(P.t[a], P.t[min(end, P.n - 1)]): return E結果("分からない")
    return E結果("入らない")


E_FORMS = dict(E1=E1, E2=E2, E3=E3, E4=E4, E5=E5, E6=E6, E7=E7, E8=E8)
E_ALT = dict(E1=True, E2=True, E3=True, E4=True, E8=True)          # _別 で使う 前も=True(e0 より前の合図で入る = 後知り)
E_01 = ("E2", "E3")                                                # 触れる幅 0.1×ATR の版(_01)
E_前に入る = ("E1", "E2", "E3", "E4", "E6", "E8")                  # 主より前に入る回がある形
E_E0 = ("E1", "E2", "E3", "E4", "E8")                                # e0 かそれより前の合図で e0 に入る形(_e0。判定しない)


def E全部(P, q):
    """-> {名前: 入る所}。三角の主の場面は、主より前に入る形を対象外にする(三角は確かめの後に場面になる。来なかった三角の場面の表が無い)。"""
    out = {}
    for name, f in E_FORMS.items():
        if q.get("三角") and name in E_前に入る:
            out[name] = E結果("対象外")
            if name in E_ALT: out[name + "_別"] = E結果("対象外")
            if name in E_01: out[name + "_01"] = E結果("対象外")
            if name in E_E0: out[name + "_e0"] = E結果("対象外")
            continue
        out[name] = f(P, q)
        if name in E_ALT: out[name + "_別"] = f(P, q, 前も=True)
        if name in E_01: out[name + "_01"] = f(P, q, 幅=.1)
        if name in E_E0: out[name + "_e0"] = f(P, q, e0版=True)
    return out


def e2型(P, q, sg, start, kc, 限り分=30):
    """主の e2 の決まり(step_bj_e2.e2_find): 1 分 start から形を探し、kc(分かった時)から 限り分 だけ待つ。底を割る・5 分足が線の向こうで閉じたら取り消し。
    -> 入る 1 分の番号か None。"""
    limit = P.t[kc] + np.timedelta64(限り分, "m"); _, lo, _ = P.view(sg); done = False; bot = None
    for k, ok, _h, b in 山越え(P, sg, start, P.n):
        wait = k >= kc; close_t = P.t[k] + MIN
        if not wait and b != bot: done = False
        if k == kc and done: return kc
        if wait and close_t > limit: return None
        if wait and bot is not None and lo[k] < lo[bot] - 1e-9: return None
        bot = b
        if wait and 戻された(P, q, sg, k, P.t[kc]): return None
        if ok:
            if wait: return k + 1
            done = True
    return None


def e2主(P, q):
    """確かめ用: 主の e2 の決まりそのまま -> 入る 1 分の番号か None(step_bj_e2.e2_find と同じ)。"""
    sg = q["s"]; x = 触れ(P, q)
    k0 = P.k(q["e0"]); start = k0 if x is None else min(x[1], k0)          # 触れの足が空の行は、主も e0 の分から
    limit = P.t[k0] + np.timedelta64(30, "m")
    hi, lo, cl = P.view(sg); done = False; bot = None
    for k, ok, _h, b in 山越え(P, sg, start, P.n):
        wait = k >= k0; close_t = P.t[k] + MIN
        if not wait and b != bot: done = False
        if k == k0 and done: return k0
        if wait and close_t > limit: return None
        if wait and bot is not None and lo[k] < lo[bot] - 1e-9: return None
        bot = b
        if wait and 戻された(P, q, sg, k, NS(q["e0"])): return None
        if ok:
            if wait: return k + 1
            done = True
    return None


# ================= R(入り直し) =================
def R1_前(P, q, r):
    """直し 2 の前の形。主が損切りになった後、値段がいったん線の正しい側(触れる幅の外)へ丸ごと戻ってから線に触れ、主の e2 と同じ形が出たら 1 回だけ入る。
    取り消しは e2 と同じ(触れた 5 分足が閉じた時から 30 分・底を割る・5 分足が線の向こうで閉じる)。r = 主の走らせた結果(作り物だけ)。
    損切り = 入る時の一番新しい 5 分足の押し安値(戻り高値)の 1 pip 外(AI の仮)。利確は主。戻り・触れは切られてから 5 分足 48 本まで。"""
    sg = sg_(q)
    if r is None or not r["終わった"] or r["理由"] != "損切り": return E結果("対象外") | dict(損切り=None)
    no = lambda st="入らない": E結果(st) | dict(損切り=None)
    x = P.k(r["出た時刻"]); jx = P.j5(x); end = P.k(P.e5[min(jx + 48, len(P.e5) - 1)])
    back = next((k for k in range(x + 1, min(end, P.n)) if not 触れた1分(P, q, sg, k) and P.view(sg)[1][k] - sg * q["線"](P, P.j5(k)) > 0), None)
    if back is None: return no("分からない" if P.holed(P.t[x], P.t[min(end, P.n - 1)]) else "入らない")
    first = next((k for k in range(back + 1, min(end, P.n)) if 触れた1分(P, q, sg, k)), None)
    if first is None: return no("分からない" if P.holed(P.t[x], P.t[min(end, P.n - 1)]) else "入らない")
    jf = P.j5(first); start = P.k(P.e5[jf] - M5); kc = P.k(P.e5[jf])
    ke = None if kc >= P.n else e2型(P, q, sg, start, kc)
    if ke is None or ke >= P.n: return no("分からない" if P.holed(P.t[x], P.t[min(kc + 30, P.n - 1)]) else "入らない")
    if MUT == "先": ke -= 1
    if P.holed(P.t[x], P.t[ke]): return no("分からない")
    px = float(P.ao[ke] if sg > 0 else P.bo[ke]); m = P.B["M5"]; n = P.nclosed("M5", P.t[ke])
    v = m["l"] if sg > 0 else -m["h"]
    pv = next((p for p in range(n - 3, max(n - 3000, 1), -1) if v[p] < v[p - 1] and v[p] < v[p - 2] and v[p] <= v[p + 1] and v[p] <= v[p + 2]), None)
    st = None if pv is None else round(sg * float(v[pv]) - sg * PIP, 3)
    if st is None or not sg * (px - st) > EPS or not sg * (q["tp"] - px) > EPS:
        return E結果("置けない", P.t[ke], px) | dict(損切り=st)
    return E結果("入る", P.t[ke], px) | dict(損切り=st)


def 主の損切り(P, q, T):
    """主の損切りの決まり(s6r。step_ba3_table.swing_stop と step_ei.repair と同じ)を、値段 P の足で出す。-> 値段 か None。
    T までに右の 2 本が閉じた 5 分足の押し安値(売りは戻り高値。同じ値も山谷)のうち、線の損切り側の一番新しい物。その足の始まりから T までの 1 分足がもう越えていたら越えた先の端。その 1 pip 外。"""
    sg = sg_(q); m = P.B["M5"]; n = P.nclosed("M5", T); v = m["l"] if sg > 0 else -m["h"]
    for p in range(n - 3, 1, -1):
        if v[p] <= v[p - 2:p + 3].min() and sg * q["線"](P, p) - v[p] > EPS:
            x = P.bl if sg > 0 else -P.bh                                   # 売りも Bid の高値(主と同じ)
            y = x[P.k(P.e5[p] - M5):P.k(T)]
            return round(sg * (min(float(v[p]), float(y.min())) - PIP), 3)
    return None


def R1(P, q, r):
    """R1_前 と同じ所で入る。損切りは主の決まり(主の損切り。入る時まで)、利確は主。利確が損切りの 2 倍に足りなければ見送り(直し 2 の 23)。"""
    o = R1_前(P, q, r)
    if o["t"] is None: return o
    sg = sg_(q); px = o["値段"]; st = 主の損切り(P, q, o["t"])
    o = o | dict(損切り=st)
    if st is None or not sg * (px - st) > EPS or not sg * (q["tp"] - px) > EPS: return o | dict(状態="置けない")
    return o | dict(状態="入る" if picture_gate.check(sg, px, st, q["tp"])[0] else "見送り(2倍に足りない)")


def R2値(q):
    """反対向きの値段(入る時に決まる)。-> (向き, 入る値段, 損切り, 利確)"""
    sg = sg_(q); w = abs(q["E"] - q["stop"]); e = q["stop"]
    return -sg, round(e, 3), round(e + sg * w, 3), round(e - sg * 2 * w, 3)


def R2(P, q, r):
    """主が損切りになったら、出た値段で反対向きに、同じ損切り幅・2 倍の利確で 1 回。-> 場面 か None。"""
    if r is None or not r["終わった"] or r["理由"] != "損切り": return None
    sg = sg_(q); w = abs(q["E"] - q["stop"]); last = r["部分"][-1]; e = last["値段"]; t = last["時刻"]
    if MUT == "先": t = P.t[max(P.k(t) - 1, 0)]
    mid = abs(e - q["stop"]) < 1e-9
    return B.場面(-sg, t, e, round(e + sg * w, 3), round(e - sg * 2 * w, 3), 途中入り=mid)


def 切る(df, T):
    """T の 1 分足は始値だけ残し、後は消す。"""
    d = df[df.t <= pd.Timestamp(T)].copy()
    if len(d) and d.t.iat[-1] == pd.Timestamp(T):
        for s in ("Bid", "Ask"):
            for f in ("High", "Low", "Close"): d.iloc[-1, d.columns.get_loc(s + f)] = d[s + "Open"].iat[-1]
    return d


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.modules["ix_bsbe_main"] = sys.modules[__name__]
    if mode == "test": _load("ix_bsbe_test", "step_ix_bsbe_test.py").test()
    elif mode in ("part", "merge", "redo_s"):
        R = _load("ix_bsbe_real", "step_ix_bsbe_real.py")
        if mode == "part": R.part(float(sys.argv[2]))
        elif mode == "redo_s": R.redo_s()
        else: R.merge()
    elif mode in ("mirror", "cut", "hand"): C = _load("ix_bsbe_check", "step_ix_bsbe_check.py"); C.run(mode, sys.argv[2:])
    else: print(__doc__)
