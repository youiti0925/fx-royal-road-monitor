"""AI の仮定を1つずつ変えて数える(ほかは基準)。資料の決まりと所有者の言葉(K56 2倍、K28、K08、K34、K36、指標の時刻、kd=5、損切り0.5)は変えない。
scan.py の中に直接書いてある数は、scan.py を読み込んで文字を入れ替えた別物で数える(ファイルは書き換えない)。
使い方: python sens.py run 秒 担当番号 担当の数   (何度も呼ぶ。出来た分は飛ばす) / python sens.py table"""
import sys
import time
import types

from base import *

SRC = (HERE.parent / "deck_wave/code/scan.py").read_text(encoding="utf-8")
SHAPE, LINE, ALL = ("reversal", "cont"), ("line_htf",), METHODS
# (名前, 見出し, 今の値, {変える値: 指定}, 数える方法)。指定 = dict(P の値) か list[(元の字, 新しい字)]
V = []
def num(key, label, now, values, m):
    V.append((key, label, now, {v: {key: v} for v in values}, m))
def src(key, label, now, values, m):
    V.append((key, label, now, values, m))

num("neckmax", "首は型の中で一番高い(1=求める)", 1, [0], SHAPE[:1])
src("necktol", "首より先に行くのを許す幅 ATR倍(今は0)", 0, {v: [("L.h[A + 1:t].max() > level", f"L.h[A + 1:t].max() > level + {v} * L.a[t]"),
                                         ("L.h[Hd:t].max() > L.h[N2]", f"L.h[Hd:t].max() > L.h[N2] + {v} * L.a[t]")] for v in (0.3, 1.0, 2.0)}, SHAPE[:1])
src("neckR", "首より先を見る範囲(今は抜けの足の前まで→右の底まで)", "抜けの前まで", {"右の底まで": [("L.h[A + 1:t].max() > level", "L.h[A + 1:R + 1].max() > level"),
                                              ("L.h[Hd:t].max() > L.h[N2]", "L.h[Hd:R + 1].max() > L.h[N2]")]}, SHAPE[:1])
num("head", "逆三尊の頭が両肩より低い幅 ATR倍", 0.5, [0.0, 0.25, 1.0], SHAPE[:1])
num("headmin", "頭は2つの首の間で一番安い(1=求める)", 1, [0], SHAPE[:1])
num("leftlow", "左の底は首までで一番安い(1=求める)", 1, [0], SHAPE[:1])
num("kp", "型の山谷の左右の本数", 3, [2, 4, 5], SHAPE)
num("rpiv", "右の底の確定に使う本数(0=求めない)", 2, [0, 3, 5], SHAPE[:1])
num("gap", "左の底が押しの始まりから上の足何本後か", 1, [0, 3], SHAPE[:1])
num("ext", "抜けを待つ長さ(型の幅の何倍)", 1.0, [0.5, 2.0, 4.0], SHAPE)
num("first", "首の最初の抜けだけ(1=求める)", 1, [0], SHAPE)
num("heads", "頭の候補の谷の数", 6, [3, 12], SHAPE[:1])
src("search10", "右肩・左肩を探す範囲(個)", 10, {v: [("[-10:]", f"[-{v}:]"), ("[::-1][:10]", f"[::-1][:{v}]")] for v in (5, 20, 40)}, SHAPE[:1])
num("atlow", "型に押しの一番安い所を含む(1=求める)", 0, [1], SHAPE[:1])
num("rwait", "戻りを待つ長さ(型の幅の何倍)", 1.0, [0.5, 2.0, 4.0], SHAPE)
num("away", "戻りの前に首から離れる幅 ATR倍", 0.3, [0.0, 0.15, 0.6], SHAPE)
num("touch", "首・線に戻ったとみなす幅 ATR倍", 0.3, [0.0, 0.6, 1.0], ALL)
num("buf_atr", "損切りの幅の ATR(ltf=入る足)", "ltf", ["htf"], ALL)
num("prior_k", "旗の前の動きの大きさ(型の高さの何倍)", 1.0, [0.0, 2.0], ("cont",))
src("flagtol", "旗・三角の平らとみなす幅 ATR倍", 0.5, {v: [('tol = p["tol"] * L.a[t]', f"tol = {v} * L.a[t]")] for v in (0.3, 0.75, 1.0)}, ("cont",))
src("flagratio", "旗の2本の線の幅の比", "0.7-1.3", {f"{a}-{b}": [("0.7 <= w1 / w0 <= 1.3", f"{a} <= w1 / w0 <= {b}")] for a, b in ((0.85, 1.15), (0.5, 1.5), (0.3, 2.0))}, ("cont",))
num("lk", "線の山の左右の本数", 5, [2, 3, 7], LINE)
num("ltol", "線で同じ高さとみなす幅 ATR倍", 0.5, [0.25, 1.0], LINE)
num("look", "線の山を探す本数", 100, [50, 250], LINE)
num("depart", "戻る前に線から離れる幅 ATR倍", 1.0, [0.25, 0.5, 2.0], LINE)
num("back", "線を終わりにする割れ ATR倍", 0.3, [0.0, 1.0], LINE)
num("wait", "抜けてから待つ上の足の本数", 48, [12, 96], LINE)
num("bounce", "線に触れてから反発の足まで(本)", 3, [1, 6], LINE)
src("touchno", "線への戻りを何回目まで入るか", 2, {v: [("touch_no <= 2", f"touch_no <= {v}")] for v in (1, 3, 9)}, LINE)
num("lboth", "線の触れた回数に谷も数える(1=数える)", 0, [1], LINE)
PIN = 'if dn >= 2 * body and up <= body:'
src("pin", "ピンバーの下ひげ(実体の何倍)", 2, {v: ("PIN", PIN.replace("2 * body", f"{v} * body")) for v in (1.5, 3)}, LINE)
src("fallbars", "急な値動きを見る本数(入る足-上の足)", "4-6", {f"{a}-{b}": ("FALL", a, b) for a, b in ((1, 3), (8, 12), (16, 6))}, ALL)


def jobs():
    for key, label, now, values, m in V:
        for v, spec in values.items():
            for lad in LADDERS:
                yield f"{key}={v}", spec, m, lad


def variant(spec):
    """(scan の部品, P の指定, 戻す関数)。"""
    old = (F.candle, F.FALL_BARS, F.FALL_HBARS)
    def undo():
        F.candle, F.FALL_BARS, F.FALL_HBARS = old
    if isinstance(spec, dict):
        return S, spec, undo
    if isinstance(spec, list):
        text = SRC
        for a, b in spec:
            assert a in text, a
            text = text.replace(a, b)
        m = types.ModuleType("scan_variant")
        m.__file__ = S.__file__
        exec(compile(text, "scan_variant", "exec"), m.__dict__)
        return m, {}, undo
    if spec[0] == "PIN":
        text = (HERE.parent / "deck_wave/code/filters.py").read_text(encoding="utf-8")
        assert PIN in text
        m = types.ModuleType("filters_variant")
        m.__file__ = F.__file__
        exec(compile(text.replace(PIN, spec[1]), "filters_variant", "exec"), m.__dict__)
        F.candle = m.candle
    else:
        F.FALL_BARS, F.FALL_HBARS = spec[1], spec[2]
    return S, {}, undo


def run(budget, me, n):
    start, mk = time.time(), None
    left = 0
    for i, (name, spec, m, lad) in enumerate(jobs()):
        path = CACHE / f"v_{lad[0]}_{name}.pkl"
        if i % n != me or path.exists():
            continue
        if time.time() - start > budget:
            left += 1
            continue
        mk = mk or market()
        mod, p, undo = variant(spec)
        try:
            mod.find(mk, *lad, p, m).to_pickle(path)
        finally:
            undo()
    print("left", left)


def table():
    days = market().span()[0]
    base = [pd.read_pickle(CACHE / f"{l[0]}_base.pkl") for l in LADDERS]
    rows = []

    def count(label, key, now, value, frames, **sw):
        for mname, ms in (("反転+線(点検した数)", NOFLAG), ("反転+線+旗", FLAG)):
            for lname, fr in (("1h>5m", frames[:1]), ("15m>5m", frames[1:]), ("2組を合わせて", frames)):
                d = total(fr, ms, **sw)
                rows.append(dict(key=key, assumption=label, now=now, value=value, ladder=lname, methods=mname, entries=len(d),
                                 opportunities=T.opps(d), entries_per_day=round(len(d) / days, 3),
                                 opp_per_day=round(T.opps(d) / days, 3), owner_goal=GOAL))

    count("基準", "base", "", "", base)
    for key, label, now, values, m in V:
        for v in values:
            frames = []
            for b, lad in zip(base, LADDERS):
                d = pd.read_pickle(CACHE / f"v_{lad[0]}_{key}={v}.pkl")
                keep = b[~b.method.map(lambda x: ("cont" if x == "cont_pull" else x) in m)]
                frames.append(pd.concat([keep, d], ignore_index=True))
            count(label, key, now, v, frames)
    # 数ではない読み(印の切り替え)
    count("押しが終わった後(高値を超えた後)の入りを外す", "pull", "外す", "外さない", base, pull=False)
    count("利益2倍を測る利確の場所(近い主要な線は所有者 M162 Q7)", "target", "押しの始まり", "近い主要な線", base, rr="rr_near")
    count("急な値動きを見る足", "fall_entry_only", "入る足と上の足", "入る足だけ", base, fall="fall_entry_only")
    d = pd.DataFrame(rows)
    d.to_csv(HERE / "tables/sensitivity.csv", index=False, encoding="utf-8-sig")
    x = d[(d.ladder == "2組を合わせて") & (d.methods == "反転+線(点検した数)")]
    y = d[(d.ladder == "2組を合わせて") & (d.methods == "反転+線+旗")]
    out = x[["key", "value", "entries", "opportunities", "entries_per_day", "opp_per_day"]].copy()
    out["flag_opp_day"] = y.opp_per_day.values
    print(out.to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table()
    else:
        run(float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
