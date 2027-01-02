"""実験。観測専用 / READY通知不可 / 売買未使用。
4組目: K01・K09・K44・K45・K47・K48・K49・K50(と D04・D25 の K44 分)。どれも記録だけで入るのを止めない。勝ち負けは計算しない。
決まりは ../SPEC.md、資料に無い決め方は ../assumptions.csv。
python -B checks.py cut DIR B001 ...  後の足を捨てても読みが同じか
python -B checks.py tables DIR [秒] 表だけ作る(絵は描かない)
python -B checks.py final DIR B021 ...  docs/research/v7_checks/final20/ に絵を描く
python -B checks.py pics DIR B001 ...  表を作った後に絵だけ描く
python -B checks.py all DIR [秒]   同じ命令を「完了」が出るまで繰り返す(読み→表→6枚の絵)。表だけ作り直す時も同じ。
流れ・線・波は v7_reading/code/read.py の読みだけ。ほかの項目の答えは v7_items・v7_stops の表を id で読む(数え直さない)。"""
import hashlib
import importlib.util
import inspect
import os
import pickle
import re
import sys
import time
import types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
P = HERE.parent
CODE = Path(os.environ.get("V7_CODE_ROOT", P)).resolve()        # read.py・v7_items を別の写し(コミット済みの物)から読む時の場所
sys.path.insert(0, str(CODE / "v7_reading" / "code"))
import read                                                  # noqa: E402
import test_read                                             # noqa: E402
from read import np, pd                                      # noqa: E402

M = read.v5.items                                            # missing_items の items.py(k45・平均線・MACD・RSI)
_sp = importlib.util.spec_from_file_location("v7items_readonly", CODE / "v7_items/code/items.py")   # 場面の線はこの scene_line そのもの(読むだけ)
I = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(I)
v6h = read.v6h
OK, NG, WAIT, UNK, NA = "○", "×", "まだ", "分からない", "対象外"
ANS = (OK, NG, WAIT, UNK, NA)
NOMAT, PENDING, NEITHER = "材料が無い", "まだ決まらない", "どちらでもない"
REASONS = (NOMAT, PENDING, NEITHER)
EPS = 1e-9
CODE_NOTE = os.environ.get("V7_CODE_NOTE", "")
TOL_ATR = .25                                                # K09: 届いたと見る幅(4時間足ATRの倍)。AIの仮定
ARROW = {1: "上", -1: "下", 0: "様子見"}
SHAPE = {1: "上", -1: "下", 0: "レンジ"}


def shape_name(shape, words, t):
    """形の言葉。words は読みの言葉(v7_items の shape_word)。終値で越えられた形はレンジと呼ばず「崩れた(…)」(D37)。"""
    return (words or {}).get(t) or SHAPE[shape[t]]


def is_broken(words, t):
    return (words or {}).get(t, "").startswith("崩れた")
TFJ = dict(H4="4時間足", D="日足", M15="15分足", M5="5分足")
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")
AXES = ("ダウ", "線", "平均線", "オシレーター", "値動き")
QS = ("1 ダウの流れは明確", "2 反発を支える線がある", "3 上の足と下の足が一致", "4 平均線/BBが順張り(記録だけ)", "5 転換・反転の足が出た", "6 明確な損切りの点がある")
NOT_COLLECTED = "VIX・リスクの向きの専用の値・財務官の発言・地区連銀総裁と日銀審議委員の発言"


def A(ans, why, reason=""):
    """1つの答え。分からない には必ず理由の種類を付ける。"""
    assert ans in ANS and (ans != UNK or reason in REASONS), (ans, why, reason)
    return dict(a=ans, why=why, reason=reason if ans == UNK else "")


def side_word(sg, v):
    return "どちらでもない" if v == 0 else "味方" if v == sg else "逆"


# ================ K01 日ごとの値(その時刻までに分かっていた物だけ) ================
def load_daily():
    r, f = P / "rates_direction/data", P / "funda_data/data"

    def fred(p, col):
        d = pd.read_csv(p, parse_dates=["observation_date"])
        d[col] = pd.to_numeric(d[col], errors="coerce")
        return d.dropna().set_index("observation_date")[col]
    jp = pd.read_csv(HERE / "data/jgb10y_mof.csv", comment="#", parse_dates=["date"]).set_index("date")["jp10y"]
    fed, boj = (pd.read_csv(f / n, parse_dates=["datetime_utc"]) for n in ("fed_stance.csv", "boj_stance.csv"))
    cur = pd.read_csv(f / "currency_strength_daily.csv", parse_dates=["date", "usable_from"])
    return dict(us10=fred(r / "DGS10.csv", "DGS10"), jp10=jp,
                spx=fred(P / "yucheru_claims/data/SP500.csv", "SP500"), fed=fed, boj=boj, cur=cur)


def ny_date(T):
    return T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None).normalize()


def jp_known(jp, day):
    """日本の10年は財務省の日ごとの値。day より前の日の値だけ使う(当日の値はその日の夕方に出る)。-> (値, その日)"""
    s = jp[jp.index < day]
    return (float(s.iat[-1]), s.index[-1]) if len(s) else (None, None)


def k01(T, sg, D):  # K01
    """-> (まとめの答え, 4つの部分, K47のファンダ用の答え)"""
    day = ny_date(T); parts = {}
    # 金利: 米10年−日10年の20営業日の変化(missing_items A01)。日ごとの値は NY の前の日まで
    u = D["us10"][D["us10"].index < day]
    rate_dir = None
    if len(u) > 20 and jp_known(D["jp10"], day)[0] is not None and jp_known(D["jp10"], u.index[-21] + pd.Timedelta("1D"))[0] is not None:
        j1, m1 = jp_known(D["jp10"], day); j0, _ = jp_known(D["jp10"], u.index[-21] + pd.Timedelta("1D"))   # 20日前は、米国債と同じ日まで
        ch = round((float(u.iat[-1]) - j1) - (float(u.iat[-21]) - j0), 6); rate_dir = int(np.sign(ch))
        parts["金利"] = (rate_dir, f"米10年{u.iat[-1]:.2f}%({u.index[-1]:%m/%d})−日10年{j1:.3f}%({m1:%m/%d}、財務省の日ごと)、金利差の20日変化{ch:+.2f}")
    else:
        parts["金利"] = (None, "集めていない(米10年か日10年の値が足りない)")
    # 中央銀行の姿勢: その時刻より前の最新の決定
    fed, boj = (D[k][D[k].datetime_utc < T].sort_values("datetime_utc") for k in ("fed", "boj"))
    if len(fed) and len(boj):
        f, b = fed.iloc[-1], boj.iloc[-1]
        fd = int(np.sign(f.change_bp)); bd = -1 if b.label == "tightening_step" else 1 if b.label == "easing_kept" else 0
        v = int(np.sign(fd + bd))                                        # 米の利上げ=円安、日銀の引き締め=円高(AIの仮定)
        parts["中銀の姿勢"] = (v, f"FRB {f.datetime_utc:%m/%d} {f.label} {int(f.change_bp):+d}bp / 日銀 {b.datetime_utc:%m/%d} {b.label}")
    else:
        parts["中銀の姿勢"] = (None, "集めていない(その時刻より前の決定が無い)")
    # 通貨の強さ: usable_from が場面の日以前の行だけ。直近20日の USD−JPY の合計
    c = D["cur"][D["cur"].usable_from <= T.normalize()].sort_values("date")
    if len(c) >= 20:
        w = c.iloc[-20:]; diff = float(w.strength_USD.sum() - w.strength_JPY.sum()); last = w.iloc[-1]
        total_ = w[[k for k in w.columns if k.startswith("strength_")]].sum().round(6)       # 順位も同じ20日の合計で付ける
        rank = lambda cur: int((total_ > total_[f"strength_{cur}"]).sum()) + 1
        parts["通貨の強さ"] = (int(np.sign(round(diff, 6))), f"20日の USD−JPY の強さ{diff:+.1f}({last.date:%m/%d}まで。20日の合計の順位 USD{rank('USD')}位 JPY{rank('JPY')}位/{len(total_)})")
    else:
        parts["通貨の強さ"] = (None, "集めていない(使える日が20日に足りない)")
    # リスクの向き: S&P500 の20日変化を目安にする(missing_items A02)
    s = D["spx"][D["spx"].index < day]
    if len(s) > 20:
        ch = float(s.iat[-1] / s.iat[-21] - 1) * 100; v = int(np.sign(round(ch, 6)))
        parts["リスクの向き"] = (v, f"目安 S&P500の20日{ch:+.1f}%({s.index[-1]:%m/%d}まで)={'リスクオン' if v > 0 else 'リスクオフ' if v < 0 else '中立'}(上げ=円安と見る)")
    else:
        parts["リスクの向き"] = (None, "集めていない")
    lines = [f"{k}: {t}" + ("" if v is None else f" → 入る向きに{side_word(sg, v)}") for k, (v, t) in parts.items()]
    got = sum(v is not None for v, _ in parts.values())
    why = " / ".join(lines) + f"。集めていない: {NOT_COLLECTED}"
    total = A(OK, why) if got == 4 else A(NG, why) if got == 0 else A(UNK, why, NOMAT)
    if rate_dir is None:
        funda = A(UNK, parts["金利"][1], NOMAT)
    elif rate_dir == 0:
        funda = A(UNK, "金利差の20日変化が0", NEITHER)
    else:
        funda = A(OK if rate_dir == sg else NG, f"金利差の20日変化は{'円安' if rate_dir > 0 else '円高'}向き=入る向きに{side_word(sg, rate_dir)}(K47はこの金利だけで見る)")
    return total, parts, funda


# ================ K09 上の足が帯か線に届いたか ================
def nearest_line(sg, extreme, close, tol, lines):
    """lines=[(値段, 名前)]。-> (持っている届いた線, 抜けた届いた線, 一番近い線) それぞれ (距離pips, 値段, 名前) か None。"""
    all_ = sorted((round(100 * abs(extreme - p), 1), p, n) for p, n in lines)
    hit = [q for q in all_ if q[0] <= 100 * tol + EPS]
    hold = [q for q in hit if sg * (close - q[1]) >= -EPS]
    broke = [q for q in hit if sg * (close - q[1]) < -EPS]
    return (hold or [None])[0], (broke or [None])[0], (all_ or [None])[0]


def zone_miss(why):
    """K31 が×の時の理由を K31 の文から読む。参考(1時間足)より前の部分だけを見る(参考の「失効」を取り違えない)。"""
    main = (why or "").split(" / 参考")[0]
    m = re.search(r"→ 失効\(終値で(\d+)%まで戻した\)", main)
    dead = f"失効(終値で{m.group(1)}%まで戻した。戻りの帯は無い)" if m else ""
    if "逆: " in main: return "向きが逆(帯を作った波が入る向きと逆)" + (f"。しかも{dead}" if dead else "。届いたかは数えていない")
    if dead: return dead
    if "→ 帯に届いていない" in main: return "帯に届いていない(波の向きは合っている)"
    return f"×。K31の文: {main[:70]}" if main else "×(K31の文が無いので、理由が分からない)"


def daily_zone(d, R, tf, sg):
    """日足の波の戻りの帯。届いた/届いていない/向き/失効の決め方は v7_items の K31 と同じ関数(数え直さない)。"""
    x = dict(R=R, d=d, tf=tf, sg=sg); w = R["wave"]["D"]; void = I.void_at(x, w, "D")
    ans, why = I._wave_answer(w, sg, I.wave_text(w, sg, "日足"), "", void)
    return dict(ans=ans, why=why, void=None if void is None else float(void), wave=w)


def h4_void(d, R, tf, sg):
    v = I.void_at(dict(R=R, d=d, tf=tf, sg=sg), R["wave"]["H4"], "H4")
    return None if v is None else float(v)


def daily_say(z):
    if z is None: return "まだ見ていない"
    if z["ans"] == OK: return "届いた。" + z["why"].split(" → ")[0]
    if z["ans"] == NG: return zone_miss(z["why"]) + "。" + z["why"].split(" → ")[0].replace("逆: ", "")
    return "波が読めない(日足の流れが様子見、または波の形にならない)"


def k09(sg, extreme, close, atr_h4, h4_lines, d_lines, zone, zone_name, zone_why="", daily=None, broken=False):
    """zone = v7_items の K31 の答え(○/×/分からない)。表がまだ無ければ None。extreme=戻りの先(5分足の押し安値・戻り高値)。"""
    day_note = f"日足の戻りの帯: {daily_say(daily)}"
    day_ok = daily is not None and daily["ans"] == OK
    day_open = daily is not None and daily["ans"] == UNK
    base = "戻りの先" + ("(割れた後の一番深い所)" if broken else "") + "=" + ("無し" if extreme is None else f"{extreme:.3f}")
    ztxt = {None: f"{zone_name}: まだ来ていない", OK: f"{zone_name}: 届いた", NG: f"{zone_name}: {zone_miss(zone_why)}"}.get(zone, f"{zone_name}: {zone}") + f"。{day_note}"
    if extreme is None:
        got = ([zone_name] if zone == OK else []) + (["日足の戻りの帯"] if day_ok else [])
        return (A(OK, ztxt) if got else A(UNK, f"{base}(5分足で押し安値・戻り高値が見つからない) / {ztxt}", NOMAT)), got
    tol = TOL_ATR * atr_h4; reached, notes = [], []
    if zone == OK: reached.append(zone_name)
    if day_ok: reached.append("日足の戻りの帯")
    for tfj, lines in (("4時間足の線", h4_lines), ("日足の線", d_lines)):
        hold, broke, near = nearest_line(sg, extreme, close, tol, [(p, tfj) for p in lines])
        if hold: reached.append(f"{tfj} {hold[1]:.3f}(戻りの先から{hold[0]}pips)")
        elif broke: notes.append(f"{tfj} {broke[1]:.3f}は届いたが終値で抜けた")
        else: notes.append(f"{tfj}は届いていない(一番近い{near[1]:.3f}まで{near[0]}pips)" if near else f"{tfj}は無い")
    txt = f"{base} 幅±{100 * tol:.0f}pips。{ztxt} / 届いた物: {'、'.join(reached) or '無し'}" + (f" / {'、'.join(notes)}" if notes else "")
    if reached: return A(OK, txt), reached
    if zone is None: return A(UNK, txt, NOMAT), reached
    if day_open: return A(UNK, txt, PENDING), reached
    return A(NG, txt), reached


# ================ K45 指標を相場の状態に合わせて読む ================
def bars(d, tf, T, keep=1000):
    """T までに閉じた足だけ。"""
    n = d.n_at(tf, T); a = max(0, n - keep); o, h, l, c = d.arr[tf]
    return pd.DataFrame(dict(o=o[a:n], h=h[a:n], l=l[a:n], c=c[a:n]))


def judge45(state, how, osc):
    """読み方が状態に合っているか。× = 一律に読んだ(レンジでないのにRSI逆張り、スクイーズで向きを当てた)。"""
    if state == "不明": return UNK
    if "RSI 70/30" in how and state != "レンジ": return NG
    if state == "スクイーズ" and osc is not None: return NG
    return OK


def k45(x, sg):
    r = M.k45(x, sg); n = r["n"]; st = n["状態"]
    if st == "不明" and len(x) < 140:
        return A(UNK, f"状態が決まらない: 足が{len(x)}本(140本要る)", NOMAT), dict(value="unknown", n=n)
    nums = f"RSI{n['RSI']} MACD{n['MACD']:+.3f}/シグナル{n['シグナル']:+.3f}/ヒスト{n['ヒスト']:+.3f} BB={n['ボリンジャー']}"
    if st == "不明":
        lack = f"幅の順位{n['幅の順位']}%(20%以下でスクイーズ)、平均線の並び={n['平均線の並び']}(そろえばトレンド)、進み具合{n['進み具合']}(0.20以下でレンジ)"
        return A(UNK, f"状態が決まらない: {lack}。{nums}", PENDING), r
    a = judge45(st, n["読み方"], n["オシレーターの軸"])
    verdict = {"yes": "味方", "no": "逆", "unknown": "決まらない"}[r["value"]]
    return A(a, f"状態={st} 読み方={n['読み方']} → 指標は{verdict}。{nums}"), r


def indicator_item(st_ans, r, sg):
    """K47 の指標。"""
    n = r["n"]; st = n["状態"]
    if st == "不明": return A(UNK, "相場の状態が決まらない", st_ans["reason"])
    if r["value"] == "yes": return A(OK, f"{st}の読みで味方")
    if r["value"] == "no": return A(NG, f"{st}の読みで逆")
    if st == "スクイーズ": return A(UNK, "スクイーズは待つ", PENDING)
    return A(UNK, f"{st}: 平均線とMACDが割れた", NEITHER)


# ================ K47 8項目 ================
def item_upper(sg, k08, views):
    """views=(日足の流れ, 4時間の流れ)。"""
    d, h = views; txt = f"日足{ARROW[d]}・4時間{ARROW[h]}"
    if k08 is None: return A(UNK, f"K08の表がまだ来ていない({txt})", NOMAT)
    if k08 == NG: return A(NG, f"K08=×(上の足に逆らう)。{txt}")
    if k08 != OK: return A(UNK, f"K08={k08}。{txt}", NOMAT)
    if sg in (d, h): return A(OK, f"K08=○で、同じ向きの足がある。{txt}")
    return A(UNK, f"逆ではないが同じ向きでもない。{txt}", NEITHER)


def item_dow(sg, shape, tf, word=""):
    if shape == sg: return A(OK, f"{TFJ[tf]}の形が{SHAPE[shape]}(山2つ・谷2つ)")
    if shape == -sg: return A(NG, f"{TFJ[tf]}の形が{SHAPE[shape]}(入る向きと逆)")
    if word.startswith("崩れた"): return A(UNK, f"{TFJ[tf]}の形は{word}", NEITHER)
    return A(UNK, f"{TFJ[tf]}の形はレンジ(山と谷がそろわない)", NEITHER)


def item_sr(k09_reached, k09_why, k36):
    """支え・抵抗: K09 の届いた線か、K36 の役割が変わった線。届いて終値で抜けていれば×。"""
    got = [s for s in k09_reached if "線" in s] + (["役割が変わった線(K36=○)"] if k36 == OK else [])
    if got: return A(OK, "、".join(got))
    if "届いたが終値で抜けた" in k09_why: return A(NG, "上の足の線に届いたが終値で抜けた(K09の文)")
    if "戻りの先=無し" in k09_why: return A(UNK, "戻りの先が無いので線に届いたか見られない", NOMAT)
    if k36 is None: return A(UNK, "上の足の線には届いていないが、K36の表がまだ来ていない", NOMAT)
    return A(UNK, "どの支え・抵抗にも届いていない", NEITHER)


def line_axis(sr, k17, k17_why):
    """K49 の線・K50 の問2: 水平の線(支え・抵抗の項目)か、場面の斜めの線の点検(K17)が○なら○。"""
    flat, slant = f"水平の線={sr['a']}", f"斜めの線(K17)={k17 or 'まだ来ていない'}"
    if OK in (sr["a"], k17):
        by = "水平の線と斜めの線の両方" if sr["a"] == k17 == OK else "水平の線" if sr["a"] == OK else "斜めの線"
        return A(OK, f"{by}で○({flat}、{slant})" + (f"。{k17_why}" if k17 == OK else ""))
    if k17 is None: return A(UNK, f"{flat}、K17の表がまだ来ていない", NOMAT)
    return A(sr["a"], f"{flat}、{slant}。水平: {sr['why']}", sr["reason"])


def item_pattern(k33, k33_why, pb):
    """k33=首の型の答え、pb=型の抜け(M162)の答え、k33_why=v7_items の文。"""
    if k33 is None: return A(UNK, "K33の表がまだ来ていない", NOMAT)
    good = OK in (k33, pb); against = "逆の型" in k33_why or "抜け失敗" in k33_why
    t = f"首の型(K33)={k33}、型の抜け(M162)={pb}"
    if good and against: return A(UNK, t + "。味方の型と逆の型の両方がある", NEITHER)
    if good: return A(OK, t)
    if against: return A(NG, t + "。逆の型か抜けの失敗がある")
    if WAIT in (k33, pb): return A(UNK, t + "。抜けを待っている", PENDING)
    if UNK in (k33, pb): return A(UNK, t, NOMAT)
    return A(UNK, t + "。型が無い", NEITHER)


def against_candle(k42_why):
    """K42 の文から: 逆向きの確認足(実体ATR1倍以上)か、実体より長い逆向きのひげ。"""
    m = re.search(r"実体([\d.]+)ATR\([^)]*入る向きでない\)", k42_why)
    if m and float(m.group(1)) >= 1.0 - EPS: return "逆向きの大きい足"
    return "逆向きの長いひげ" if "(実体より長い)" in k42_why else ""


def item_candle(k40, k42, k42_why):
    if k40 is None or k42 is None: return A(UNK, "K40・K42の表がまだ来ていない", NOMAT)
    t = f"K40(帯の中の反転の足)={k40}、K42(確認足)={k42}"
    bad = against_candle(k42_why); good = OK in (k40, k42)
    if good and bad: return A(UNK, f"{t}。{bad}もある", NEITHER)
    if good: return A(OK, t)
    if bad: return A(NG, f"{t}。{bad}")
    return A(UNK, t + "。入る向きの足も逆の足も出ていない", NEITHER)


def item_from_table(v, why, name):
    """v7_stops の答え。"""
    if v is None: return A(UNK, f"{name}の表がまだ来ていない", NOMAT)
    if v in (OK, NG): return A(v, f"{name}={v}: {why}")
    return A(UNK, f"{name}={v}: {why}", PENDING if v == WAIT else NOMAT)


# ================ K48 K49 K50 K44 ================
def k47(items):
    bad = [k for k in EIGHT if k not in items or (items[k]["a"] == UNK and items[k]["reason"] not in REASONS)]
    n = {a: sum(v["a"] == a for v in items.values()) for a in (OK, NG, UNK)}
    if bad: return A(NG, f"記録が無いか理由の無い項目: {'、'.join(bad)}")
    return A(OK, f"8項目とも記録: ○{n[OK]} ×{n[NG]} 分からない{n[UNK]}")


def k48(items):
    """○=割れていない、×=割れている。止めない。"""
    bad = [k for k, v in items.items() if v["a"] == NG]
    if bad: return A(NG, f"割れている(×が{len(bad)}個: {'、'.join(bad)})")
    open_ = [(k, v["reason"]) for k, v in items.items() if v["a"] == UNK and v["reason"] != NEITHER]
    if open_:
        r = NOMAT if any(x == NOMAT for _, x in open_) else PENDING
        return A(UNK, f"×は0だが、まだ見られない項目がある: {'、'.join(k for k, _ in open_)}", r)
    return A(OK, "割れていない(×が0)")


def band(n):
    return "見送り(0〜2)" if n <= 2 else "候補(3〜4)" if n <= 4 else "本命(5)"


def count(axes):
    """-> (少ない場合, 多い場合)。多い場合に足すのは、材料が無い・まだ決まらない の軸だけ。"""
    lo = sum(v["a"] == OK for v in axes)
    return lo, lo + sum(v["a"] == UNK and v["reason"] != NEITHER for v in axes)


def k49(axes):
    lo, hi = count(list(axes.values()))
    txt = " ".join(f"{k}{v['a']}" for k, v in axes.items())
    txt += f"。○は{lo}" + (f"〜{hi}" if hi != lo else "") + f"個={band(lo)}" + (f"〜{band(hi)}" if band(hi) != band(lo) else "")
    if lo >= 3: return A(OK, txt), lo, hi
    if hi <= 2: return A(NG, txt), lo, hi
    r = NOMAT if any(v["reason"] == NOMAT for v in axes.values()) else PENDING
    return A(UNK, txt, r), lo, hi


def k44_change(axes):
    """指標の2軸(平均線・オシレーター)を外すと区分が変わるか。"""
    with_ = {band(n) for n in count(list(axes.values()))}
    without = {band(n) for n in count([v for k, v in axes.items() if k not in ("平均線", "オシレーター")])}
    if len(with_) == 1 and len(without) == 1: return "変わらない" if with_ == without else "変わる"
    return "決まらない"


def q_line(sr, k43, k43_why):
    """K50 の問2「反発を裏付ける線」: 水平の線が○か、斜めの線を抜けて戻って反発(K43=○)。抜けただけでは○にしない。"""
    t = f"水平の線={sr['a']}、抜けて戻って反発(K43)={k43 or 'まだ来ていない'}"
    if OK in (sr["a"], k43): return A(OK, t + ("。水平の線で○" if sr["a"] == OK else "。斜めの線を抜けて戻って反発した"))
    if k43 is None or sr["reason"] == NOMAT: return A(UNK, t, NOMAT)
    if k43 == WAIT: return A(WAIT, t + "。抜けた後の反発がまだ" + (f"({k43_why})" if k43_why else ""))
    return A(NG, t + "。反発を裏付ける線が無い")


def against_feet(sg, view, shape, tf, up, k15, words=None):
    """問3が×の時の文: どの足が入る向きと逆か(上の足は K08 と同じ見方。日足が様子見かレンジなら4時間足だけ)。"""
    out = []
    if up == NG:
        for t in ("D", "H4"):
            why = [f"{n}が{ARROW[v] if n == '流れ' else SHAPE[v]}" for n, v in (("流れ", view[t]), ("形", shape[t])) if v == -sg]
            if why: out.append(f"{TFJ[t]}が逆({'・'.join(why)})")
        if not out: out.append("上の足(4時間足・日足)が逆(K08=×)")
        elif (view["D"] == 0 or shape["D"] == 0) and view["H4"] != 0: out.append(("日足の流れが様子見" if view["D"] == 0 else "日足の形は崩れた" if is_broken(words, "D") else "日足の形はレンジ") + "なので、K08は4時間足で決めている")
    if k15 == NG:
        word = "様子見(同じ向きでない)" if view[tf] == 0 else f"逆(流れ{ARROW[view[tf]]})" if view[tf] == -sg else "同じ向きでない(K15=×)"
        out.append(f"入る足の{TFJ[tf]}が{word}")
    return "、".join(out)


def questions(sg, items, line, shape_tf, k15, ma, bb, k36, k53, k53_why, tf=None, words=None):
    q = {}
    q[QS[0]] = A(OK if shape_tf else NG, f"場面の足の形={(words or {}).get(tf) or SHAPE[shape_tf]}")
    q[QS[1]] = line
    up = items["上の足の向き"]; t = f"上の足の向き={up['a']}、K15(入る足の流れ)={k15 or 'まだ来ていない'}"
    if NG in (up["a"], k15): q[QS[2]] = A(NG, t)
    elif up["a"] == OK and k15 == OK: q[QS[2]] = A(OK, t)
    elif k15 is None or up["reason"] == NOMAT: q[QS[2]] = A(UNK, t, NOMAT)
    else: q[QS[2]] = A(UNK, t + ("。上の足がレンジか崩れた時の扱いは所有者未決" if is_broken(words, "D") or is_broken(words, "H4") else "。上の足がレンジの時の扱いは所有者未決"), PENDING)
    walk = {"上へバンドウォーク": 1, "下へバンドウォーク": -1}.get(bb, 0)
    if ma is None: q[QS[3]] = A(UNK, "足が足りない", NOMAT)
    elif bb == "スクイーズ": q[QS[3]] = A(UNK, "スクイーズは待つ", PENDING)
    else: q[QS[3]] = A(OK if ma and walk != -sg else NG, f"終値と平均線の向きが{'入る向き' if ma else '入る向きでない'}、BB={bb}")
    c = items["ローソク足"]
    t5 = f"K36(役割が変わった線)={k36 or 'まだ来ていない'}、ローソク足={c['a']}"
    if OK in (k36, c["a"]): q[QS[4]] = A(OK, t5)
    elif k36 is None or c["reason"] == NOMAT: q[QS[4]] = A(UNK, t5, NOMAT)
    else: q[QS[4]] = A(NG, t5)
    q[QS[5]] = item_from_table(k53, k53_why, "K53")
    return q


def k50(q):
    block = [v for k, v in q.items() if not k.startswith("4")]
    bad = [k[0] for k, v in q.items() if not k.startswith("4") and v["a"] == NG]
    txt = " ".join(f"{k[0]}{v['a']}" for k, v in q.items())
    wait = [k[0] for k, v in q.items() if not k.startswith("4") and v["a"] == WAIT]
    if bad: return A(NG, f"{txt}。×がある(問{'・'.join(bad)})=待つ" + (f"。まだの問も{'・'.join(wait)}" if wait else ""))
    if wait: return A(WAIT, f"{txt}。×は無いが、まだの問がある(問{'・'.join(wait)})=待つ")
    un = [v for v in block if v["a"] == UNK]
    if un: return A(UNK, f"{txt}。×は無いが分からない問がある", NOMAT if any(v["reason"] == NOMAT for v in un) else PENDING)
    return A(OK, f"{txt}。4番以外は全部○")


# ================ K44 の作り方の決まり(131の時刻と向きが作られる道に指標が無いか) ================
INDICATOR = re.compile(r"\brsi\b|\bmacd\b|\bsma\d*\b|\bema\d*\b|bollinger|\.rolling\([^()]*\)\.(mean|std)\(|\.ewm\(span|indicators\(|market_state\(|\bk45\(", re.I)


def real_path(f):
    """写し(CODE)や近道(リンク)の下のファイルは、元の場所の名前に直す。"""
    r = os.path.realpath(f)
    return str(P) + r[len(str(CODE)):] if CODE != P and r.startswith(str(CODE) + os.sep) else r


def reach(roots, root_dir):
    """roots の関数から名前でたどれる、root_dir の下の関数と class のメソッドを全部(多めに拾う)。"""
    index = {}
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if not f or not real_path(f).startswith(str(root_dir)): continue
        for n, o in list(vars(m).items()):
            if inspect.isfunction(o) and real_path(o.__code__.co_filename).startswith(str(root_dir)): index.setdefault(n, []).append(o)
            elif inspect.isclass(o) and o.__module__ == m.__name__:
                for k, v in vars(o).items():
                    if inspect.isfunction(v): index.setdefault(k, []).append(v)

    def names(code):
        s = set(code.co_names) | set(code.co_freevars)
        for k in code.co_consts:
            if isinstance(k, types.CodeType): s |= names(k)
        return s
    seen, todo = {}, list(roots)
    while todo:
        f = todo.pop(); key = (f.__code__.co_filename, f.__code__.co_firstlineno, f.__name__)
        if key in seen: continue
        seen[key] = f
        for n in names(f.__code__): todo += index.get(n, [])
    return [seen[k] for k in sorted(seen)]


def indicator_hits(funcs):
    out = []
    for f in funcs:
        src, start = inspect.getsourcelines(f)
        out += [(f.__code__.co_filename, start + i, f.__name__, s.strip()) for i, s in enumerate(src) if INDICATOR.search(s)]
    return out


def find_line(path, text):
    for i, s in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if text in s: return i
    return 0


def k44_rule():
    """131の時刻と向き: three.py calc → v6i.breaks(見つける)+ v6o.confirm・follow(同じ線の数え直しを止める)。"""
    repo = P.parent
    sys.path.insert(0, str(P / "v6_three_ways" / "code"))
    import three, v6o                                        # noqa: E401
    funcs = reach([three.v6i.breaks, v6o.confirm, v6o.follow], repo)
    hits = indicator_hits(funcs)
    rel = lambda p: str(Path(real_path(p)).relative_to(repo))
    rows = []

    def row(what, path, text, note):
        n = find_line(path, text); rows.append(dict(what=what, file=rel(path), line=n, code=text if n else "(見つからない)", note=note))
    T3, VI, VH, VO = (P / "v6_three_ways/code/three.py", P / "v6/code/v6i.py", P / "v6/code/v6h.py", P / "v6/code/v6o.py")
    row("時刻を見つける", T3, "for x in v6i.breaks(c,", "131の場面はこの呼び出しから")
    row("時刻と向きを表に書く", T3, "break_time_utc=str(pd.Timestamp(E5[k0]))", "時刻=抜けた5分足の閉じ")
    row("向き", VI, "for sg, ln in ((1, det[\"U\"]), (-1, det[\"D\"])):", "上の線を抜けたら買い、下の線なら売り")
    row("抜けの判定", VI, "if sg * (cl[k] - L) > 0 and sg * (cl[k - 1] - L) <= 0:", "終値と線だけ")
    row("型の線", VH, "def pattern_at(c, tf, n, alive=True):", "線は山谷から")
    row("山谷", VH, "m = s.rolling(5, center=True).max().values", "直近5本の最大=山の検出。指標ではない")
    row("数え直しの止め", T3, "if x[\"k\"] <= S[\"busy\"].get(key, -1): continue", "同じ線の走りの間は数えない")
    row("ATRを使う所", VO, "if d >= ATR_X * c.d.a[i] - 1e-9:", "ATR は値幅の物差し。RSI・MACD・平均線・BBではない(AIの仮定)")
    row("指標を読む所(時刻・向きの後)", T3, "g = None if y[\"j\"] is None else v6i.judge(c, y)", "答えの列 ans_* だけに使う。時刻・向き・数え直しには戻らない")
    for f, n, name, s in hits:
        rows.append(dict(what="指標が道の中にある", file=rel(f), line=n, code=s, note=name))
    missing = [r for r in rows if not r["line"]]
    used = [dict(what="道の関数", file=rel(f.__code__.co_filename), line=f.__code__.co_firstlineno, code=f.__name__, note="名前でたどれた関数") for f in funcs]
    if missing: ans = A(UNK, "書いた行がコードに見つからない(コードが変わった。道を読み直す)", NOMAT)
    elif hits: ans = A(NG, f"時刻・向きの道に指標の行が{len(hits)}行ある")
    else: ans = A(OK, f"時刻・向きの道の関数{len(funcs)}個に RSI・MACD・SMA/EMA・ボリンジャーの行は0")
    return ans, rows + used


# ================ 読みと表を1回分まとめる ================
def base_point(d, T, sg, q):
    """K09 の戻りの先。q=読みの押し安値(sg=+1)・戻り高値(-1)。-> (値, その足の時刻, 割れ "yes"/"no", 元の値)。
    T までに終値で割れている時は、その点の足から T までに閉じた5分足の一番深い値(買いは安値、売りは高値)。"""
    if not q["found"]: return None, None, "no", None
    if not q["broken"]: return q["px"], q["t"], "no", q["px"]
    n = d.n_at("M5", T); end = d.end["M5"]
    j = int(np.searchsorted(end[:n], np.datetime64(q["t"], "ns"), "left"))
    px = d.arr["M5"][2 if sg > 0 else 1][j:n]
    k = j + int(np.argmin(px) if sg > 0 else np.argmax(px))
    return float(d.arr["M5"][2 if sg > 0 else 1][k]), str(end[k])[:16], "yes", q["px"]


def a_wave(d, R, tf, sg):
    """v7_items の A の波(4時間足の最後の一区切り)。絵に帯を描くためだけ。"""
    w = I.wave_a(dict(R=R, d=d, tf=tf, sg=sg))
    if w["dir"] == 0 or not w["ok"]: return None
    return dict(lo=float(w["band_lo_px"]), hi=float(w["band_hi_px"]))


def a_note(row, band):
    """K09 の A と B が違う時に絵へ足す A の理由(違わなければ None)。"""
    if row["K09"] == row["K09_A"]: return None
    why = row["K09_A_why"]
    zone = why.split("pips。", 1)[-1].split("。日足の戻りの帯")[0]
    got = why.split("届いた物: ", 1)[1].split(" / ")[0] if "届いた物: " in why else "無し"
    b = "A の帯は描けない(波が読めない)" if band is None else f"A の帯 {band['lo']:.3f}〜{band['hi']:.3f}(水色)"
    return f"A={row['K09_A']} の理由: {b}。{zone}。A の届いた物: {got}"


def facts(d, T, sg, tf, daily):
    """T までに分かる物だけ。d=read.prep(c)。-> dict(pickle できる)"""
    t64 = np.datetime64(T, "ns"); R = read.read_data(d, t64)
    q = R["pull_low" if sg > 0 else "rally_high"]
    n4 = d.n_at("H4", t64); atr4 = float(d.X["atr"]["H4"][n4 - 1 - d.off.get("H4", 0)])
    px, pt, broke, orig = base_point(d, t64, sg, q)
    x = bars(d, tf, t64)
    H, L = read.pivots(d, tf); nb = d.n_at(tf, t64)
    piv = tuple(sum(q + read.WING[tf] <= nb - 1 for q in P_) for P_ in (H, L))                 # ダウの形に使える確定した山と谷の数
    return dict(h4_void=h4_void(d, R, tf, sg), line=line_of(d, R, t64, tf, sg), dwave=daily_zone(d, R, tf, sg), piv=piv, T=str(T), sg=sg, tf=tf, close=R["close_px"], extreme=px, extreme_t=pt, base_broken=broke, extreme_orig=orig, extreme_orig_t=q.get("t"), a_wave=a_wave(d, R, tf, sg), atr4=atr4,
                h4_lines=sorted({round(float(v["px"]), 3) for v in R["levels_raw"] if v["tf"] == "H4"}),
                d_lines=sorted({round(float(v), 3) for v in read.upper_swings(d, t64, "H4")[0]}),
                view=R["view"], shape=R["shape"], shape_word={t: I.shape_word(R, t) for t in ("D", "H4", tf)}, wave=R["wave"]["H4"], k01=k01(pd.Timestamp(T), sg, daily),
                k45=k45(x, sg), ma=M.ma_side(x, sg))


def line_of(d, R, t64, tf, sg):
    """v7_items の scene_line が返す線(足の番号と値段)。今の値は v7_stops と同じ v6h.at(線, 今の足の番号)。"""
    e, kind = I.scene_line(dict(R=R, d=d, tf=tf, sg=sg))
    if e is None: return None
    n = d.n_at(tf, t64)
    return dict(kind=kind, ln=[int(e["ln"][0]), float(e["ln"][1]), int(e["ln"][2]), float(e["ln"][3])], n=int(n), now=float(v6h.at(e["ln"], n)),
                state=e["state"], a_t=e["a_t"], b_t=e["b_t"])


def assemble(f, other):
    """f=facts、other=ほかの表のこの id の列(無い物はキーが無い)。-> 平らな1行"""
    sg, tf, g = f["sg"], f["tf"], other.get
    total01, parts, funda = f["k01"]
    zone_a = g("K31_A")
    a09, reached = k09(sg, f["extreme"], f["close"], f["atr4"], f["h4_lines"], f["d_lines"], g("K31"), "戻りの帯B(K31)", g("K31_why", ""), f.get("dwave"), f.get("base_broken") == "yes")
    a09a, _ = k09(sg, f["extreme"], f["close"], f["atr4"], f["h4_lines"], f["d_lines"], zone_a, "戻りの帯A(K31_A)", g("K31_A_why", ""), f.get("dwave"), f.get("base_broken") == "yes")
    a45, r45 = f["k45"]
    items = {
        "上の足の向き": item_upper(sg, g("K08"), (f["view"]["D"], f["view"]["H4"])),
        "ダウの形": item_dow(sg, f["shape"][tf], tf, shape_name(f["shape"], f.get("shape_word"), tf)),
        "支え・抵抗": item_sr(reached, a09["why"], g("K36")),
        "型": item_pattern(g("K33"), g("K33_why", ""), g("pattern_break")),
        "ローソク足": item_candle(g("K40"), g("K42"), g("K42_why", "")),
        "指標": indicator_item(a45, r45, sg),
        "ファンダ": funda,
        "損切りの位置": item_from_table(g("K53"), g("K53_why", ""), "K53"),
    }
    if items["上の足の向き"]["a"] == NG:                       # どの足の流れか形が逆かを文に出す(答えは変えない)
        items["上の足の向き"]["why"] = against_feet(sg, f["view"], f["shape"], tf, NG, None, f.get("shape_word")) + "。" + items["上の足の向き"]["why"]
    osc = r45["n"].get("オシレーターの軸")
    yn = lambda v, why, miss: A(UNK, miss, miss_reason) if v is None else A(OK if v else NG, why)
    st = r45["n"]["状態"]
    miss_reason = NOMAT if a45["reason"] == NOMAT else PENDING if st in ("不明", "スクイーズ") else NEITHER
    axes = {"ダウ": items["ダウの形"], "線": line_axis(items["支え・抵抗"], g("K17"), g("K17_why", "")),
            "平均線": A(UNK, "足が足りない", NOMAT) if f["ma"] is None else A(OK if f["ma"] else NG, "終値がSMA20の側で傾きも同じか"),
            "オシレーター": yn(osc, "K45の読み", "相場の状態からは読めない"), "値動き": items["ローソク足"]}
    q = questions(sg, items, q_line(items["支え・抵抗"], g("K43"), g("K43_why", "")), f["shape"][tf], g("K15"), f["ma"], r45["n"].get("ボリンジャー"), g("K36"), g("K53"), g("K53_why", ""), tf, f.get("shape_word"))
    if q[QS[2]]["a"] == NG: q[QS[2]]["why"] = against_feet(sg, f["view"], f["shape"], tf, items["上の足の向き"]["a"], g("K15"), f.get("shape_word")) + "。" + q[QS[2]]["why"]
    a49, lo, hi = k49(axes)
    top = dict(K01=total01, K09=a09, K45=a45, K47=k47(items), K48=k48(items), K49=a49, K50=k50(q))
    o = {}
    for k, v in top.items(): o.update({k: v["a"], f"{k}_reason": v["reason"], f"{k}_why": v["why"]})
    ln = f.get("line")
    o.update({"line_now": None if ln is None else round(ln["now"], 3), "line_a_t": "" if ln is None else ln["a_t"], "line_b_t": "" if ln is None else ln["b_t"]})
    dz = f.get("dwave")
    o.update({"day_zone": "" if dz is None else dz["ans"], "day_void": "" if dz is None or dz["void"] is None else round(dz["void"], 3)})
    o.update({"K09_base_broken": f.get("base_broken", "no"), "K09_base_px": "" if f["extreme"] is None else round(f["extreme"], 3), "K09_A": a09a["a"], "K09_A_reason": a09a["reason"], "K09_A_why": a09a["why"], "K44_axis_change": k44_change(axes),
              "K01_funda8": funda["a"], "K48_against": sum(v["a"] == NG for v in items.values()), "K49_lo": lo, "K49_hi": hi})
    o.update({f"K01_{k}": "集めていない" if v is None else side_word(sg, v) for k, (v, _) in parts.items()})
    for pre, group in (("K47", items), ("K49", axes), ("K50", q)):
        for k, v in group.items(): o.update({f"{pre}_{k}": v["a"], f"{pre}_{k}_reason": v["reason"], f"{pre}_{k}_why": v["why"]})
    return o


def no_reason(T):
    """D04: 理由の無い「分からない」の数。"""
    n = 0
    for c in T.columns:
        if c.endswith("_reason") or c.endswith("_why") or f"{c}_reason" not in T.columns: continue
        n += int(((T[c] == UNK) & ~T[f"{c}_reason"].isin(REASONS)).sum())
    return n


# ================ D04: K47〜K50 の「分からない」を1回ずつ、何が無いのかまで ================
D04_COLS = ["K45", "K47", "K48", "K49", "K50"] + [f"K47_{k}" for k in EIGHT] + [f"K49_{k}" for k in AXES] + [f"K50_{k}" for k in QS]
NODATA = "無し(データはある)"


def d04_one(col, o, f, other):
    """-> (無い物, 無い理由)。o=1回分の表の行、f=facts、other=ほかの表の列。"""
    name = col.split("_", 1)[-1]; why = o[f"{col}_why"]; g = other.get
    if col in ("K47", "K48", "K49", "K50"):                                   # まとめ: 元の項目の名前を出す
        group = {"K47": "K47", "K48": "K47", "K49": "K49", "K50": "K50"}[col]
        names = EIGHT if group == "K47" else AXES if group == "K49" else QS
        under = [n for n in names if o[f"{group}_{n}"] == UNK and o[f"{group}_{n}_reason"] != NEITHER and not n.startswith("4")]
        return "下の項目の答え: " + "、".join(under), "まとめ。それぞれの行に理由"
    if name in ("ダウの形", "ダウ"):
        h, l = f["piv"]
        if h < 2 or l < 2: return f"{TFJ[f['tf']]}の確定した山2つ・谷2つ", f"今ある確定した山{h}・谷{l}"
        if is_broken(f.get("shape_word"), f["tf"]): return NODATA, f"{TFJ[f['tf']]}の形は{f['shape_word'][f['tf']]}"
        return NODATA, f"{TFJ[f['tf']]}の山と谷はそろっているが同じ向きでない(レンジ)"
    if name in ("支え・抵抗", "線"):
        n4, nd = len(f["h4_lines"]), len(f["d_lines"])
        if not n4 + nd: return "4時間足と日足の水平の線", "読みに線が1本も無い"
        return NODATA, f"4時間足の線{n4}本・日足の線{nd}本はあるが、戻りの先から幅の中に無い。K36={g('K36')}" + (f"、斜めの線K17={g('K17')}" if name == "線" else "")
    if name == "型":
        t = f"首の型(K33)={g('K33')}、型の抜け={g('pattern_break')}"
        if o[f"{col}_reason"] == PENDING: return "首の線の抜け(まだ起きていない)", t
        return NODATA, why
    if name in ("ローソク足", "値動き"):
        t = f"K40={g('K40')} K42={g('K42')}"
        if o[f"{col}_reason"] == NOMAT: return "K40・K42の答え", t
        return NODATA, f"{t}。{why}"
    a45, r45 = f["k45"]; st = r45["n"]["状態"]
    if o.get(f"{col}_reason") == NOMAT: return "指標を読むのに要る足(140本)", a45["why"]
    if st == "スクイーズ" or (name.startswith("4") and r45["n"].get("ボリンジャー") == "スクイーズ"):
        return "スクイーズの抜けの向き(まだ起きていない)", "相場の状態=スクイーズ(待つ)"
    if st == "不明": return NODATA, "相場の状態がスクイーズ・トレンド・レンジのどれにも当てはまらない(分け方の数字はAIの仮定): " + a45["why"]
    return NODATA, f"{st}: {why}"


def d04_rows(rows, facts_, others):
    out = []
    for o in rows:
        for col in D04_COLS:
            if o[col] == UNK:
                what, reason = d04_one(col, o, facts_[o["id"]], others.get(o["id"], {}))
                out.append({"番号": o["id"], "項目": col, "理由の種類": o[f"{col}_reason"], "無い物": what, "無い理由": reason})
    return out


# ================ 表を読む(読むだけ) ================
SOURCES = {"v7_items/tables/items_131.csv": ("K08", "K15", "K17", "K17_why"),
           "v7_items/tables/items2_131.csv": ("K31", "K31_why", "K31_A", "K31_A_why", "wave_void_B", "wave_void_A", "wave_void_D", "K43", "K43_why", "K33", "K33_why", "pattern_break", "K36", "K40", "K42", "K42_why"),
           "v7_stops/tables/stops_131.csv": ("K53", "K53_why"),
           "v7_guard/tables/d05_d06_131.csv": ("k05",)}
FILES = ("v7_reading/code/read.py", "v7_items/code/items.py", "rates_direction/data/DGS10.csv", "v7_checks/data/jgb10y_mof.csv", "yucheru_claims/data/SP500.csv",
         "funda_data/data/fed_stance.csv", "funda_data/data/boj_stance.csv", "funda_data/data/currency_strength_daily.csv",
         "v6_three_ways/tables/breaks.csv")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "無し(まだ来ていない)"


def load_others():
    """-> ({id: {列: 値}}, [summary に書く行])。1回読んだ中身の sha256 を書く(途中で表が変わっても混ざらない)。"""
    out, note = {}, []
    for rel, cols in SOURCES.items():
        p = P / rel
        if not p.exists(): note.append(f"{rel}: 無し(まだ来ていない)"); continue
        raw = p.read_bytes(); skip = 1 if raw.startswith(b"#") else 0
        import io
        T = pd.read_csv(io.BytesIO(raw), skiprows=skip, keep_default_na=False)
        have = [c for c in cols if c in T.columns]
        note.append(f"{rel}: sha256={hashlib.sha256(raw).hexdigest()} 行{len(T)}" + (f" 無い列={','.join(c for c in cols if c not in have)}" if len(have) < len(cols) else ""))
        for r in T.to_dict("records"):
            out.setdefault(r["id"], {}).update({c: r[c] for c in have})
    return out, note + [f"{rel}: sha256={sha(src(rel))}" + (f"(写し {CODE_NOTE})" if "/code/" in rel and CODE != P else "") for rel in FILES]


def scenes():
    B = pd.read_csv(P / "v6_three_ways/tables/breaks.csv", comment="#")
    return [dict(id=r.id, T=r.break_time_utc, tf=dict(BIG="M15", SMALL="M5")[r["size"]], sg=int(r.sg)) for _, r in B.iterrows()]


def stamp():
    """読みの控えの印。読み・日ごとのデータ・控えを作る関数のどれかが変わったら作り直す。"""
    code = "".join(inspect.getsource(f) for f in (load_daily, ny_date, jp_known, k01, bars, judge45, k45, facts, line_of, daily_zone, h4_void, base_point, a_wave, I.wave_a, I.scene_line, I.side_of))
    return hashlib.sha256((code + "".join(sha(src(rel)) for rel in FILES)).encode()).hexdigest()


def src(rel):
    """使うファイルの場所。コードは CODE、ほかは P。"""
    return (CODE if "/code/" in rel else P) / rel


HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。試運転の131の時刻(直す前のプログラムが見つけた場面)。勝ち負けは計算していない。割合を成績や結論に使わない。\n"
BASE = ["id", "time_utc", "tf", "side"]
TOP = ["K01", "K09", "K09_A", "K45", "K47", "K48", "K49", "K50"]


def one_kind_reason(k, T):
    w = T[f"{k}_why"]
    if k == "K01": return "4つとも、どの時刻にも値がある。VIXなどは集めていないと文に書いた。リスクの向きはS&P500の目安"
    if k == "K47": return "8項目を必ず記録し、分からないには理由を付ける作りなので○になる(記録の項目)"
    if k == "K50":
        x = {q[0]: int((T[f"K50_{q}"] == NG).sum()) for q in QS}
        return f"6問のどれかが×。問ごとの×の数(131中) " + " ".join(f"問{a}={b}" for a, b in x.items())
    return f"例: {w.iat[0][:80]}"


def write_tables(rows):
    others, note = rows[1], rows[2]
    out = [dict(id=s["id"], time_utc=s["T"], tf=s["tf"], side="買い" if s["sg"] > 0 else "売り", **assemble(rows[0][s["id"]], others.get(s["id"], {}))) for s in scenes()]
    T = pd.DataFrame(out)
    (HERE / "tables").mkdir(exist_ok=True)
    first = BASE + TOP + ["K44_axis_change"]
    T = T[first + [c for c in T.columns if c not in first]]
    (HERE / "tables/checks_131.csv").write_text(HEAD + T.to_csv(index=False), encoding="utf-8")
    D4 = pd.DataFrame(d04_rows(out, rows[0], others), columns=["番号", "項目", "理由の種類", "無い物", "無い理由"])
    (HERE / "tables/d04.csv").write_text(HEAD + D4.to_csv(index=False), encoding="utf-8")
    cols = TOP + [f"K47_{k}" for k in EIGHT] + [f"K49_{k}" for k in AXES] + [f"K50_{k}" for k in QS]
    S, U = [], []
    for k in cols:
        n = {a: int((T[k] == a).sum()) for a in ANS}
        kind = "1種類だけ" if max(n.values()) == len(T) else ""
        S.append(dict(item=k, **n, one_kind=kind, note=one_kind_reason(k, T) if kind else ""))
        for r in REASONS:
            m = int(((T[k] == UNK) & (T[f"{k}_reason"] == r)).sum())
            if m: U.append(dict(item=k, reason=r, count=m))
    for v, m in T.K44_axis_change.value_counts().items(): S.append(dict(item="K44_axis_change", note=f"{v}={m}"))
    a44, rule = k44_rule()
    S.append(dict(item="K44(作り方の決まり)", note=f"{a44['a']} {a44['why']}"))
    for k in ("K01_金利", "K01_中銀の姿勢", "K01_通貨の強さ", "K01_リスクの向き"):
        S.append(dict(item=k, note="集めていない=" + str(int((T[k] == "集めていない").sum())) + f"/{len(T)}"))
    S.append(dict(item="D04 理由の無い分からない", note=str(no_reason(T))))
    head = HEAD + "".join(f"# 使った物 {x}\n" for x in note)
    (HERE / "tables/summary.csv").write_text(head + pd.DataFrame(S).to_csv(index=False, float_format="%.0f"), encoding="utf-8")
    (HERE / "tables/unknown_reasons.csv").write_text(HEAD + pd.DataFrame(U).to_csv(index=False), encoding="utf-8")
    (HERE / "tables/k44_rule.csv").write_text(HEAD + f"# 答え: {a44['a']} {a44['why']}\n" + pd.DataFrame(rule).to_csv(index=False), encoding="utf-8")
    print(pd.DataFrame(S[:len(cols)]).drop(columns="note").to_string(index=False))
    print("K44", a44["a"], a44["why"], T.K44_axis_change.value_counts().to_dict())
    print("理由の無い分からない", no_reason(T))
    print("d04", len(D4), "材料が無い物", int((D4["理由の種類"] == NOMAT).sum()), D4["無い物"].map(lambda s: s if not s.startswith("下の") else "まとめ").value_counts().to_dict())
    print("\n".join(note[:4]))
    return T


def truncated(d, T):
    """T より後の足を全部捨てた読み用データ。"""
    t64 = np.datetime64(T, "ns"); n = {tf: d.n_at(tf, t64) for tf in d.arr}
    arr = {tf: tuple(a[:n[tf]] for a in d.arr[tf]) for tf in d.arr}; end = {tf: d.end[tf][:n[tf]] for tf in d.end}
    atr = {tf: d.X["atr"][tf][:n[tf] - d.off.get(tf, 0)] for tf in d.X["atr"]}
    out = read.D(arr, end, atr); out.off = d.off
    return out


def run_cut(folder, ids):
    """本物のデータで、後の足を捨てても読みの控え(facts)が同じか。"""
    m1, c = test_read.load(folder); daily = load_daily(); d = read.prep(c)
    S = {s["id"]: s for s in scenes()}; bad = []
    for i in ids:
        s = S[i]
        a, b = (facts(x, s["T"], s["sg"], s["tf"], daily) for x in (d, truncated(d, s["T"])))
        diff = [k for k in a if repr(a[k]) != repr(b[k])]
        print(i, "同じ" if not diff else f"違う: {diff}", flush=True); bad += diff
    print("後の足を捨てて違った数", len(bad))


def run_pics(folder, ids):
    """all で表を作った後に、指定の番号の絵を描く。"""
    folder = Path(folder); S = pickle.loads((folder / "facts.pkl").read_bytes())
    assert S.get("_stamp") == stamp(), "読みが古い。先に all"
    m1, c = test_read.load(folder); others, _ = load_others()
    T = pd.read_csv(HERE / "tables/checks_131.csv", comment="#", keep_default_na=False)
    import checks_pics
    checks_pics.six(c, S, others, T, ids)


def run_final(folder, ids):
    """最後の20の絵(final20/)。表は書き直さない。読みの控えが古ければ、指定の番号だけ今のコードで読み直し、前の控えと比べる。"""
    folder = Path(folder); S = pickle.loads((folder / "facts.pkl").read_bytes())
    m1, c = test_read.load(folder); others, _ = load_others()
    T = pd.read_csv(HERE / "tables/checks_131.csv", comment="#", keep_default_na=False)
    if S.get("_stamp") != stamp():
        daily = load_daily(); W = {s["id"]: s for s in scenes()}; F = {}
        for i in ids: F[i] = facts(read.prep(c), W[i]["T"], W[i]["sg"], W[i]["tf"], daily)
        print("読み直して前の控えと違う番号", [i for i in ids if repr(F[i]) != repr(S[i])])
        S = F
    import checks_pics
    checks_pics.OUT = checks_pics.OUT / os.environ.get("V7_PIC_DIR", "final20")
    checks_pics.six(c, S, others, T, ids)


def run_all(folder, budget=40.0, pictures=True):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    mark = folder / "read.sha"                              # 読みが変わったら c.pkl も作り直す
    if not mark.exists() or mark.read_text() != sha(Path(read.__file__)):
        (folder / "c.pkl").unlink(missing_ok=True); mark.write_text(sha(Path(read.__file__)))
    store = folder / "facts.pkl"
    S = pickle.loads(store.read_bytes()) if store.exists() else {}
    if S.get("_stamp") != stamp(): S = {"_stamp": stamp()}
    m1, c = test_read.load(folder); daily = load_daily(); start = time.time()
    todo = [s for s in scenes() if s["id"] not in S]
    for s in todo:
        S[s["id"]] = facts(read.prep(c), s["T"], s["sg"], s["tf"], daily)
        if time.time() - start > budget: break
    store.write_bytes(pickle.dumps(S))
    done = len(S) - 1
    print("読み", done, "/", len(scenes()), flush=True)
    if done < len(scenes()) or todo and time.time() - start > 10:
        print("続き: 同じ命令をもう一度"); return
    others, note = load_others()
    T = write_tables((S, others, note))
    if pictures:
        import checks_pics
        checks_pics.six(c, S, others, T)
    print("完了")


if __name__ == "__main__":
    if sys.argv[1] == "all": run_all(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 40.0)
    elif sys.argv[1] == "tables": run_all(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 40.0, pictures=False)
    elif sys.argv[1] == "cut": run_cut(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "pics": run_pics(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "final": run_final(sys.argv[2], sys.argv[3:])
    else: raise SystemExit(__doc__)
