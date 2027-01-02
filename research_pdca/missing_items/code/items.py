"""実験・点検用。資料の必須項目のうち item_check で「計算していない / 判断できない」だった物。観測専用 / READY通知不可 / 売買未使用。

どの関数も「判断の時刻 T までに閉じた足」と 向き sg (+1 買い / -1 売り) と 入力 を受け取り、
dict(value="yes"/"no"/"unknown", q=何を聞いた答えか, n={裏の数字}) を返す。勝ち負けは計算しない。

X = {"M5","M15","H1","H4","D": DataFrame(t=足の始まりJST, end=足の終わりUTC, o,h,l,c)}。必ず cut(X, T) を通す。
向き・ダウ・線・帯・損切り・利確は、この作業の担当外なので、すべて呼ぶ側の入力。
数字で [AI仮定 Ann] と書いた物は資料に無い決め方。一覧は ../README.md と ASSUME。
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
H_ = pd.Timedelta
NEVER_AFTER = pd.Timestamp("2024-02-02")           # 開発期間の外の行は読み込んでも捨てる

# ---------------- AI の仮定 (資料に無い数字・決め方) ----------------
ASSUME = [
    ("A01", "K01 ファンダの判定は金利差(米10年−日10年)の20営業日の変化だけ", "米2年金利 / 直近FOMCの上げ下げ / S&P500 / 全部の多数決"),
    ("A02", "K01 リスクオンの目安に S&P500 の20日変化を表示だけする(判定に使わない)", "VIX(データなし)"),
    ("A03", "K02/K03 高インパクト = FOMC・日銀・ECB・英中銀・米CPI・雇用統計・ISM(PMI)。小売は参考", "ECB/英中銀を外す / 小売を入れる"),
    ("A04", "K03 日銀の時刻は「会合が終わった時刻」を発表時刻の代わりにする", "日銀の日は終日禁止"),
    ("A05", "K09 帯に届いた = 戻りの先が帯の中(上下に上位足ATR×0.25の余白)", "帯を一度でも通れば可 / 余白なし"),
    ("A06", "K20 持ち主の規則の触れた判定は ATR×0.25、触れは4本以上あける、窓は呼ぶ側の期間", "ATR×0.1 / 窓を変える"),
    ("A07", "K25 収束 = 上の線の傾き < 下の線の傾き で、幅が狭くなっている", "片方が水平だけ可 / ウェッジを除く"),
    ("A08", "K27 ビルドアップ = 抜ける前の12本で、後半の安値が前半より高く(売りは高値が低く)、値幅が広がらず、線まで ATR×1 以内で12本全部が線から ATR×3 以内(3は絵を見た後に足した)", "24本 / 山谷の切り上げで見る / 3の条件なし"),
    ("A09", "K27 損切りが溜まる = 線の ±ATR×0.5 以内に確定した山(売りは谷)がある(注文は見えないので推定)", "節目(キリ番)も数える"),
    ("A10", "K28 次足の方向継続 = 次の足の終値が、抜けた足の終値より先", "次の足が同じ色 / 次の足も線の外"),
    ("A11", "K28 抜けは直近48本の中の一番新しいものを見る。48本より前に抜けて今も線の先なら不明", "24本 / 96本"),
    ("A12", "K43 ネックに戻った = 線まで ATR×0.25 以内", "線に触れた時だけ"),
    ("A13", "K43 戻りの深さ = 抜けた後の高値(売りは安値)から戻りの先まで ÷ ATR", "ネックを割り込んだ量 / ネックまでの残り"),
    ("A14", "K40/K42 見る足は判断の時刻の直前に閉じた5分足と15分足の1本ずつ", "直近3本 / 5分足だけ"),
    ("A15", "K40 反転の足 = K42の確認足 か 向きのピンバー か 向きの包み足(はらみ足は迷いなので入れない)", "確認足だけ"),
    ("A16", "K41 ピンバー = ヒゲが実体の2倍以上・反対のヒゲの2倍以上・そのヒゲがATR×0.5以上(倍率は持ち主の答え待ち)", "1.5倍 / 3倍"),
    ("A17", "K41 上ヒゲ/下ヒゲ = ヒゲが実体より長く ATR×0.5以上", "長さの下限なし"),
    ("A18", "K41 包み足 = 色が逆で、実体が前の実体を全部包み、実体がATR×0.5以上", "小さい足も数える / 前の足のヒゲ先まで包む"),
    ("A19", "K41 はらみ足 = 高値も安値も前の足の実体の中", "今の実体だけが中"),
    ("A20", "K41/K42 ATR はその足を含む14本(指数平均)", "1本前までのATR"),
    ("A21", "K42 逆の長いヒゲ = 逆側のヒゲが実体より長い", "実体の半分より長い"),
    ("A22", "K45 相場の状態: ボリンジャー幅が直近120本の下から20%=スクイーズ。次に SMA20と75が10本前より同じ向き＋20が75のその側=トレンド。次に48本の進み具合(値の差÷動いた合計)0.20以下=レンジ。ほかは不明(平均線の並びは絵を見た後に足した)", "ダウの向きで決める / 持ち主が決める"),
    ("A23", "K45 SMA20と75、RSI14、MACD 12-26-9、ボリンジャー20本2σ、バンドウォーク=直近5本中3本が±1σの外", "EMA / SMA200"),
    ("A24", "K45 トレンド中の読み: 平均線(終値がSMA20の側で、SMA20の傾きも同じ)と MACD(ゼロ線・クロス・ヒストグラム変化の2つ以上)の両方がそろえば賛成/反対、割れたら不明", "どちらか片方で可"),
    ("A25", "K45 レンジの読み: RSI 70以上は売りに賛成・30以下は買いに賛成、間は MACD のクロスで読む", "RSIだけ"),
    ("A26", "K47 根拠が無い時は「反対」でなく「不明」(型なし・帯なし・確認足なし)", "無い=反対"),
    ("A27", "K47 リスク位置 = 進む先の壁が ATR×3(呼ぶ側の足)以内なら反対、それ以外は賛成", "利確÷損切り2以上で賛成 / 介入帯も入れる"),
    ("A28", "K48 割れている = 反対が1つでもある(不明は数えない)", "不明も割れに数える / 反対2つから"),
    ("A29", "K49 平均線の軸 = 終値がSMA20の側で、SMA20の傾きも同じ(グランビル③の代わり)", "グランビル8法則をそのまま(定義が資料に数字で無い)"),
    ("A30", "K50 Q1「明確」= ダウが上か下(不明・レンジは×)。Q3「一致」= 上位足と下位足のダウが同じ", "上位足がレンジなら下位足だけで可(C2/C3 未決)"),
    ("A31", "見本の入力: 抜けを見る線=戻りの先より前の最後の確定した山(売りは谷、左右2本ずつ)。収束を見る2本=直近2つの山と2つの谷(左右5本ずつ)を結ぶ", "持ち主が線を指定"),
    ("A32", "K43 抜けた後、終値が線の内側へ ATR×0.3 以上戻ったら「だまし」で戻り(第2波)にしない", "何本以内に戻ったら、と区切る / ヒゲで判定"),
]


def R(value, q, **n):
    return dict(value=value, q=q, n=n)


def yn(b):
    return "yes" if b else "no"


def cut(X, T):
    return {k: v[v.end <= T].reset_index(drop=True) for k, v in X.items()}


def atr(x):
    pc = x.c.shift().fillna(x.c)
    return (np.maximum(x.h, pc) - np.minimum(x.l, pc)).ewm(alpha=1 / 14, adjust=False).mean().values


def swings(x, k=5):
    """確定した山と谷(左右 k 本)。-> (山の番号, 谷の番号)。最後の k 本は確定しないので入らない。"""
    h, l = x.h.values, x.l.values
    T = [j for j in range(k, len(x) - k) if h[j] > h[j-k:j].max() and h[j] >= h[j+1:j+k+1].max()]
    L = [j for j in range(k, len(x) - k) if l[j] < l[j-k:j].min() and l[j] <= l[j+1:j+k+1].min()]
    return T, L


def line_at(line, j):
    """line = 値段(水平) か (j1, p1, j2, p2)。"""
    if np.isscalar(line):
        return float(line)
    j1, p1, j2, p2 = line
    return p1 + (p2 - p1) * (j - j1) / (j2 - j1)


# ======================= ファンダ・指標 =======================
def load_events():
    """予定は前もって公表されている物。実際の値は読まない。-> DataFrame(utc, type, note)"""
    a = pd.read_csv(ROOT / "research_pdca/events/events.csv", dtype=str)
    a = a[a.ts_utc.notna() & (a.unscheduled == "0")]
    a = pd.DataFrame(dict(utc=pd.to_datetime(a.ts_utc), type=a.type))
    b = pd.read_csv(ROOT / "research_pdca/missing_items/data/release_times.csv", dtype=str, usecols=["date", "ny_time", "kind"])
    b = b[b.kind.isin(["ISMm", "ISMs", "retail"])].drop_duplicates(["date", "kind"])
    t = pd.to_datetime(b.date + " " + b.ny_time).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    b = pd.DataFrame(dict(utc=t, type=b.kind.map({"ISMm": "ISM製造業", "ISMs": "ISMサービス", "retail": "米小売"})))
    e = pd.concat([a, b]).sort_values("utc")
    e = e[(e.utc < NEVER_AFTER) & (e.utc >= "2022-01-01")].reset_index(drop=True)
    e["type"] = e.type.replace({"BOJ": "日銀", "BOE": "英中銀", "CPI": "米CPI", "NFP": "米雇用統計"})
    e["high"] = e.type != "米小売"                                                           # [A03]
    return e


def load_macro():
    r = ROOT / "research_pdca/rates_direction/data"

    def f(p, n):
        d = pd.read_csv(p, parse_dates=["observation_date"]).dropna().set_index("observation_date")[n].astype(float)
        return d[d.index < NEVER_AFTER]
    fomc = pd.read_csv(ROOT / "research_pdca/missing_items/data/release_times.csv", dtype=str)
    fomc = fomc[fomc.kind == "FOMC"]
    ft = pd.to_datetime(fomc.date + " " + fomc.ny_time).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    # 時刻は events.csv(公式の日付)を使う。news_surprise の表は 2022-11 の FOMC が 1 日早い。
    off = load_events(); off = off[off.type == "FOMC"].utc
    ft = pd.Series([min(off, key=lambda u: abs(u - t)) if (abs(off - t) <= pd.Timedelta("2d")).any() else t + pd.Timedelta("2d") for t in ft])
    return dict(us10=f(r / "DGS10.csv", "DGS10"), us2=f(r / "DGS2.csv", "DGS2"), jp10=f(r / "IRLTLT01JPM156N.csv", "IRLTLT01JPM156N"),
                spx=f(ROOT / "research_pdca/yucheru_claims/data/SP500.csv", "SP500"),
                fomc=pd.DataFrame(dict(utc=ft.values, rate=fomc.actual.astype(float).values)))


def k01(T, sg, macro):
    q = "ファンダの大きな向き(金利)は売買の向きに味方か"
    ny = (T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + H_("7h")).normalize()
    u, u2, s = (macro[k][macro[k].index < ny] for k in ("us10", "us2", "spx"))
    jp = macro["jp10"]
    j = jp[jp.index <= (ny.to_period("M") - 1).to_timestamp()]
    n = dict(中銀_日銀="データなし", 要人発言="データなし", 通貨の強さ="データなし(この作業はドル円だけ)", DXY="データなし", VIX="データなし")
    f = macro["fomc"][macro["fomc"].utc <= T]
    if len(f) >= 2:
        d = f.rate.iat[-1] - f.rate.iat[-2]
        n.update(米中銀_直近FOMC=f"{'利上げ' if d > 0 else '利下げ' if d < 0 else '据え置き'} {f.rate.iat[-1]:.2f}%", FOMC日=str(f.utc.iat[-1])[:10])
    else:
        n["米中銀_直近FOMC"] = "データなし"
    if len(u2) > 21:
        n.update(米2年=round(float(u2.iat[-1]), 2), 米2年20日変化=round(float(u2.iat[-1] - u2.iat[-21]), 2))
    if len(s) > 21:
        n["SP500の20日変化%"] = round(float(s.iat[-1] / s.iat[-21] - 1) * 100, 1)          # [A02]
    if len(u) <= 21 or not len(j):
        return R("unknown", q, **n)
    j20 = jp[jp.index <= (u.index[-21].to_period("M") - 1).to_timestamp()]
    gap = float(u.iat[-1] - j.iat[-1])
    ch = round(gap - float(u.iat[-21] - j20.iat[-1]), 6)
    n.update(金利差=round(gap, 2), 金利差20日変化=round(ch, 2))
    return R("unknown" if ch == 0 else yn(sg * ch > 0), q, **n)                              # [A01]


def k02(T, events):
    q = "危険イベントの予定表は、もれなくそろっているか"
    cov = {t: f"{str(g.utc.min())[:10]}〜{str(g.utc.max())[:10]} {len(g)}件" for t, g in events.groupby("type")}
    near = events[(events.utc >= T - H_("24h")) & (events.utc <= T + H_("24h"))]
    return R("no", q, 種類ごとの範囲=cov, 無い物="PCE・GDP・要人発言・日本の経済指標",
             前後24時間=[f"{t} {d.strftime('%m/%d %H:%M')}UTC" for t, d in zip(near.type, near.utc)])


def k03(T, events, width="60min"):
    q = "高インパクト指標が前後60分以内にあるか(あれば入らない)"
    h = events[events.high]
    w = h[(h.utc >= T - H_(width)) & (h.utc <= T + H_(width))]
    gaps = ((h.utc - T).dt.total_seconds() / 60).values
    before, after = gaps[(gaps <= 0) & (gaps >= -1440)], gaps[(gaps > 0) & (gaps <= 1440)]      # 24時間の中だけ
    n = dict(幅分=60, 窓の中=list(w.type), 直前の発表は何分前=int(-before.max()) if len(before) else None,
             次の発表は何分後=int(after.min()) if len(after) else None,
             注意="表に無い種類(PCE・GDP・要人発言・日本の指標)があるので「ない」とは言えない")
    return R("yes" if len(w) else "unknown", q, **n)


def k05(X, T, sg):
    q = "円を売る向き(買い)は禁止か"
    price = float(cut(X, T)["M5"].c.iat[-1])
    n = dict(値段=round(price, 3), 介入警戒帯="158〜162円", 帯までpips=round(100 * (158 - price), 1), 要人発言="データなし")
    if sg < 0:
        return R("no", q, **n, 理由="売り(円を買う側)は禁止の対象でない")
    if price >= 158:
        return R("yes", q, **n, 理由="介入警戒帯の中")
    return R("unknown", q, **n, 理由="帯の外。ただし要人発言が無いので禁止でないとは言えない")


# ======================= ローソク足 =======================
def candle(x, i, a):
    """1本の型。-> dict(body, up, uw, lw (ATR倍), colour, names, pin(+1/-1/0), engulf(+1/-1/0), inside, ...)"""
    o, h, l, c = (float(x[k].iat[i]) for k in "ohlc")
    po, ph, pl, pc = (float(x[k].iat[i - 1]) for k in "ohlc")
    A = float(a[i])
    body, uw, lw, rng = abs(c - o), h - max(o, c), min(o, c) - l, h - l
    col = 1 if c > o else -1 if c < o else 0
    names, pin, eng = [], 0, 0
    big = rng >= .5 * A - 1e-9
    if big and lw >= .5 * A - 1e-9 and lw >= 2 * body - 1e-9 and lw >= 2 * uw:
        pin = 1; names.append("下ヒゲピンバー")                                                 # [A16]
    elif big and uw >= .5 * A - 1e-9 and uw >= 2 * body - 1e-9 and uw >= 2 * lw:
        pin = -1; names.append("上ヒゲピンバー")
    if col and (pc - po) * col < 0 and max(o, c) >= max(po, pc) - 1e-9 and min(o, c) <= min(po, pc) + 1e-9 and body > abs(pc - po) and body >= .5 * A - 1e-9:
        eng = col; names.append("陽の包み足" if col > 0 else "陰の包み足")                       # [A18]
    inside = h <= max(po, pc) + 1e-9 and l >= min(po, pc) - 1e-9                              # [A19]
    if inside:
        names.append("はらみ足")
    if body >= 2 * A:
        names.append("大陽線" if col > 0 else "大陰線")                                        # 資料: ATR×2以上
    elif body >= A:
        names.append("陽の確認サイズ" if col > 0 else "陰の確認サイズ")                          # 資料: ATR×1.0以上
    if not pin and uw > body and uw >= .5 * A:
        names.append("長い上ヒゲ")                                                             # [A17]
    if not pin and lw > body and lw >= .5 * A:
        names.append("長い下ヒゲ")
    return dict(i=i, time=x.t.iat[i], names=names, pin=pin, engulf=eng, inside=inside, colour=col,
                body=body / A, uw=uw / A, lw=lw / A, atr_pips=100 * A, h=h, l=l,
                engulf_range=bool(eng and max(o, c) >= ph - 1e-9 and min(o, c) <= pl + 1e-9))


def confirm(k, sg):
    """K42: 向きの色で実体 ATR×1.0 以上、逆の長いヒゲなし [A21]"""
    against = k["uw"] if sg > 0 else k["lw"]
    return k["colour"] == sg and k["body"] >= 1.0 - 1e-9 and not against > k["body"]


def reversal_candle(k, sg):
    return confirm(k, sg) or k["pin"] == sg or k["engulf"] == sg                              # [A15]


def last_candles(X, T):
    X = cut(X, T)
    return {tf: candle(X[tf], len(X[tf]) - 1, atr(X[tf])) for tf in ("M5", "M15")}           # [A14]


def _kn(k):
    return dict(足=str(k["time"])[5:16], 型=k["names"] or ["名前なし"], 実体ATR=round(k["body"], 2), 上ヒゲATR=round(k["uw"], 2),
                下ヒゲATR=round(k["lw"], 2), ATRpips=round(k["atr_pips"], 1))


def k41(X, T):
    q = "直前の5分足・15分足に、名前の付く型があるか"
    K = last_candles(X, T)
    return R(yn(any(k["names"] for k in K.values())), q, **{tf: _kn(k) for tf, k in K.items()},
             ピンバーの倍率="2倍(AIの仮定・持ち主未決)")


def k42(X, T, sg):
    q = "向きの確認足(実体ATR×1.0以上、逆の長いヒゲなし)が出たか"
    K = last_candles(X, T)
    return R(yn(any(confirm(k, sg) for k in K.values())), q,
             **{tf: dict(_kn(k), 確認足=confirm(k, sg), 色が向き=k["colour"] == sg, パワームーブ=bool(k["colour"] == sg and k["body"] >= 2)) for tf, k in K.items()})


def k40(X, T, sg, zones):
    q = "上位足の根拠の帯の中で、下位足の反転の足が出たか"
    K = last_candles(X, T)
    hits = []
    for tf, k in K.items():
        if not reversal_candle(k, sg):
            continue
        for z in zones:
            if k["l"] <= z["hi"] and k["h"] >= z["lo"]:
                hits.append(f"{tf} {str(k['time'])[11:16]} {'/'.join(k['names'])} ({z['name']}の中)")
    n = dict(反転の足={tf: bool(reversal_candle(k, sg)) for tf, k in K.items()},
             帯との距離pips={f"{tf}→{z['name']}": round(100 * max(z["lo"] - k["h"], k["l"] - z["hi"], 0), 1) for tf, k in K.items() for z in zones},
             当たり=hits, 帯の数=len(zones))
    if not zones:
        return R("unknown", q, **n)
    return R(yn(hits), q, **n)


# ======================= 帯・線 =======================
def k09(sg, zones, extreme, atr_htf):
    q = "上位足の押し目の帯・支え/抵抗まで届いた場面か"
    tol = .25 * atr_htf                                                                      # [A05]
    reached = [z["name"] for z in zones if z["lo"] - tol <= extreme <= z["hi"] + tol]
    dist = {z["name"]: round(100 * max(z["lo"] - extreme, extreme - z["hi"], 0), 1) for z in zones}
    n = dict(戻りの先=round(extreme, 3), 届いた帯=reached, 帯の外へpips=dist, 余白pips=round(100 * tol, 1))
    if not zones:
        return R("unknown", q, **n)
    return R(yn(reached), q, **n)


def owner_lines(w, sg, A):
    """持ち主の規則だけ: 期間の一番安い(高い)点から / 両端が20本以上 / 両端を除き2回以上触れる。[A06]"""
    low = (w.l if sg > 0 else -w.h).values
    if len(w) < 21:
        return []
    s0 = int(np.argmin(low)); out = []
    for e in range(s0 + 20, len(w)):
        sl = (low[e] - low[s0]) / (e - s0)
        if sl <= 0:
            continue
        ln = low[s0] + sl * (np.arange(len(w)) - s0); tc = []
        for i in range(s0 + 3, e - 2):
            if abs(low[i] - ln[i]) <= .25 * A and (not tc or i - tc[-1] >= 4):
                tc.append(i)
        if len(tc) >= 2:
            out.append(dict(s0=s0, e=e, sl=sl, touches=tc))
    return out


def k20(owner, final):
    """owner = owner_lines() の結果、final = 追加条件も掛けた線(None か dict(e, n_lines))。"""
    q = "足した条件は、持ち主の規則の線を消していないか"
    best = max(owner, key=lambda c: (c["sl"], c["e"])) if owner else None                     # K18: 一番急
    n = dict(持ち主の規則だけの本数=len(owner), 追加条件の後の本数=final["n_lines"] if final else 0,
             持ち主の規則で選ぶ線の終点=best["e"] if best else None, 今の線の終点=final["e"] if final else None)
    n["消えた本数"] = n["持ち主の規則だけの本数"] - n["追加条件の後の本数"]
    if not owner and not final:
        return R("yes", q, **n, 理由="持ち主の規則でも線がない")
    same = bool(best and final and best["e"] == final["e"])
    return R(yn(same), q, **n, 理由="選ぶ線が同じ" if same else "線が無くなった" if not final else "選ぶ線が変わった")


def swing_pair(x):
    """見本の入力 [A31]: 直近2つの確定した山と谷を結んだ2本。-> (upper, lower) か (None, None)"""
    T, L = swings(x)
    if len(T) < 2 or len(L) < 2:
        return None, None
    return (T[-2], float(x.h.iat[T[-2]]), T[-1], float(x.h.iat[T[-1]])), (L[-2], float(x.l.iat[L[-2]]), L[-1], float(x.l.iat[L[-1]]))


def k25(x, upper, lower):
    q = "狭まる形(収束)の中にいるか(中なら入らない)"
    if upper is None or lower is None:
        return R("unknown", q, 理由="線が2本ない")
    j = len(x) - 1; a = atr(x)
    j0 = max(upper[0], lower[0])
    w0, w1 = line_at(upper, j0) - line_at(lower, j0), line_at(upper, j) - line_at(lower, j)
    su, sl_ = (upper[3] - upper[1]) / (upper[2] - upper[0]), (lower[3] - lower[1]) / (lower[2] - lower[0])
    conv = bool(su < sl_ and 0 < w1 < w0)                                                     # [A07]
    start = max(upper[2], lower[2]) + 1
    broke = [i for i in range(start, j + 1) if x.c.iat[i] - line_at(upper, i) >= .3 * a[i] or line_at(lower, i) - x.c.iat[i] >= .3 * a[i]]
    price = float(x.c.iat[j])
    inside = bool(line_at(lower, j) <= price <= line_at(upper, j))
    n = dict(収束している=conv, 上の線の今=round(line_at(upper, j), 3), 下の線の今=round(line_at(lower, j), 3), 値段=round(price, 3),
             幅pips_始め=round(100 * w0, 1), 幅pips_今=round(100 * w1, 1), 線の中=inside, どちらか抜けた=bool(broke))
    return R(yn(conv and inside and not broke), q, **n)


# ======================= 抜け・戻り =======================
def find_break(x, sg, line, look=48):
    """実体の終値が線の先へ ATR×0.3 以上 [資料]。直近 look 本の一番新しい抜け。-> 番号 or None"""
    a = atr(x); j = len(x) - 1
    far = lambda i: sg * (x.c.iat[i] - line_at(line, i))
    first = j - look if np.isscalar(line) else max(j - look, line[2] + 1)
    for i in range(j, max(first, 1) - 1, -1):                                                 # [A11]
        if far(i) >= .3 * a[i] and far(i - 1) < .3 * a[i - 1]:
            return i
    return None


def broke_long_ago(x, sg, line, b):
    """直近48本に抜けた足が無いのに、今の終値はもう線の先 ATR×0.3 以上 = もっと前に抜けていた(今の抜けとして読めない)。"""
    return b is None and sg * (x.c.iat[-1] - line_at(line, len(x) - 1)) >= .3 * atr(x)[-1]


def k28(x, sg, line):
    q = "線を実体で ATR×0.3 以上抜け、次の足も同じ向きに進んだか"
    if line is None:
        return R("unknown", q, 理由="線がない")
    a = atr(x); j = len(x) - 1; b = find_break(x, sg, line)
    n = dict(線の今=round(line_at(line, j), 3), 今の終値=round(float(x.c.iat[j]), 3), 今の終値の先ATR=round(float(sg * (x.c.iat[j] - line_at(line, j)) / a[j]), 2))
    if broke_long_ago(x, sg, line, b):
        return R("unknown", q, **n, 抜けた足="48本より前")
    if b is None:
        return R("no", q, **n, 抜けた足="なし")
    n.update(抜けた足=str(x.t.iat[b])[5:16], 抜けた番号=b, 抜け幅ATR=round(float(sg * (x.c.iat[b] - line_at(line, b)) / a[b]), 2),
             今は線の内側へ戻った=bool(sg * (x.c.iat[j] - line_at(line, j)) < 0))
    if b == j:
        return R("unknown", q, **n, 次の足="まだ閉じていない")
    cont = bool(sg * (x.c.iat[b + 1] - x.c.iat[b]) > 0)                                        # [A10]
    n.update(次の足が先へ=cont, 次の足の終値=round(float(x.c.iat[b + 1]), 3),
             別の決め方_次の足も線の外なら=bool(sg * (x.c.iat[b + 1] - line_at(line, b + 1)) > 0))
    return R(yn(cont), q, **n)


def k27(x, sg, line, htf_dir):
    q = "抜けの3つの印(ためこみ・上位足と同じ向き・先に損切り)がそろっているか"
    if line is None:
        return R("unknown", q, 理由="線がない")
    a = atr(x); b = find_break(x, sg, line); ref = b if b is not None else len(x)
    if broke_long_ago(x, sg, line, b):
        return R("unknown", q, 理由="線は48本より前に抜けていた", 抜けた後か=True)
    if ref < 13:
        return R("unknown", q, 理由="足が足りない")
    w = x.iloc[ref - 12:ref]; f, s = w.iloc[:6], w.iloc[6:]; A = float(a[ref - 1])
    rising = bool(s.l.min() > f.l.min()) if sg > 0 else bool(s.h.max() < f.h.max())
    squeeze = bool(s.h.max() - s.l.min() <= f.h.max() - f.l.min() + 1e-9)
    lv = line_at(line, ref - 1)
    gap = float((lv - w.h.max()) / A) if sg > 0 else float((w.l.min() - lv) / A)
    far_side = float((lv - w.l.min()) / A) if sg > 0 else float((w.h.max() - lv) / A)
    near = bool(gap <= 1.0 and far_side <= 3.0)                    # 12本まるごと線の近く(急落・急騰のV字は数えない)
    one = rising and squeeze and near                                                         # [A08]
    two = None if not htf_dir else htf_dir == sg
    T_, L_ = swings(x.iloc[:ref].reset_index(drop=True))
    idx = [i for i in (T_ if sg > 0 else L_) if i >= ref - 100]
    px = (x.h if sg > 0 else x.l)
    stops = [round(float(px.iat[i]), 3) for i in idx if abs(px.iat[i] - lv) <= .5 * A]
    three = bool(stops)                                                                       # [A09]
    n = dict(抜けた後か=b is not None, 切り上げ下げ=rising, 値幅が広がらない=squeeze, 線から一番離れたATR=round(far_side, 1), 線までATR=round(max(gap, 0), 2), 印1_ためこみ=one,
             印2_上位足と同じ=two, 印3_先に損切り_推定=three, 線の近くの山谷=stops[:4], 前12本の始め番号=ref - 12)
    if not one or two is False or not three:
        return R("no", q, **n)
    return R("unknown" if two is None else "yes", q, **n)


def k43(x, sg, line):
    q = "抜けた後、ネックまで戻って反発したか(深さATR×0.3〜1.0、1〜2回)"
    if line is None:
        return R("unknown", q, 理由="線がない", entry_strategy="なし")
    a = atr(x); j = len(x) - 1; b = find_break(x, sg, line)
    if broke_long_ago(x, sg, line, b):
        return R("unknown", q, entry_strategy="なし(抜けは48本より前)")
    if b is None:
        return R("no", q, entry_strategy="なし(まだ抜けていない)")
    if b == j:
        return R("unknown", q, entry_strategy="なし(抜けが未確定)", 理由="抜けた足の次がまだ")
    if not sg * (x.c.iat[b + 1] - x.c.iat[b]) > 0:                                             # K28 の「抜けた」でない
        return R("no", q, entry_strategy="なし(抜けが確定していない)", 抜けた番号=b)
    back = [i for i in range(b + 1, j + 1) if sg * (x.c.iat[i] - line_at(line, i)) <= -.3 * a[i]]
    if back:                                                                                   # [A32]
        return R("no", q, entry_strategy="なし(だまし: 線の内側へ戻った)", 抜けた番号=b, 戻ってしまった番号=back[0])
    A = float(a[b]); hi, lo = (x.h, x.l) if sg > 0 else (x.l, x.h)
    touch = [i for i in range(b + 1, j + 1) if sg * (lo.iat[i] - line_at(line, i)) <= .25 * A]   # [A12]
    n = dict(抜けた番号=b, 戻り回数=0, ATRpips=round(100 * A, 1))
    if not touch:
        rest = min(sg * (lo.iat[i] - line_at(line, i)) for i in range(b + 1, j + 1))
        return R("no", q, **n, entry_strategy="breakout", ネックまで残りATR=round(float(rest / A), 2))
    groups = 1 + sum(1 for p, c in zip(touch, touch[1:]) if c - p > 1)
    first = touch[0]
    seg = hi.iloc[b:first + 1].values
    pk = b + int(np.argmax(sg * seg)); peak = float(hi.iat[pk])
    after = lo.iloc[max(first, pk):j + 1].values
    bottom = float(after[int(np.argmin(sg * after))])
    bot_i = max(first, pk) + int(np.argmin(sg * after))
    depth = sg * (peak - bottom) / A                                                           # [A13]
    beyond = max(0.0, -min(sg * (lo.iat[i] - line_at(line, i)) for i in touch) / A)
    bounced = any(sg * (x.c.iat[i] - x.o.iat[i]) > 0 and sg * (x.c.iat[i] - line_at(line, i)) > 0 for i in range(touch[-1], j + 1))
    ok = bool(bounced and .3 <= depth <= 1.0 and groups <= 2)
    n.update(戻り回数=groups, 触れた番号=touch[:6], 抜けた後の先端=round(peak, 3), 戻りの先=round(bottom, 3), 戻りの先の番号=bot_i,
             深さATR=round(float(depth), 2), ネックを割り込んだATR=round(float(beyond), 2), 反発した=bool(bounced))
    return R(yn(ok), q, **n, entry_strategy="retest" if bounced else "戻り中(まだ反発なし)")


# ======================= インジケーター =======================
def indicators(x):  # K46
    c = x.c
    s20, s75 = c.rolling(20).mean(), c.rolling(75).mean()
    sd = c.rolling(20).std(ddof=0)
    mac = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean(); sig = mac.ewm(span=9, adjust=False).mean()
    d = c.diff()
    rsi = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean())
    return dict(s20=s20, s75=s75, up=s20 + 2 * sd, dn=s20 - 2 * sd, up1=s20 + sd, dn1=s20 - sd, width=4 * sd / s20,
                mac=mac, sig=sig, his=mac - sig, rsi=rsi)                                      # [A23]


def market_state(x):  # K46
    """[A22] -> dict(state = トレンド/レンジ/スクイーズ/不明, ...)"""
    if len(x) < 140:
        return dict(state="不明", 理由="足が足りない")
    I = indicators(x); w = I["width"].iloc[-120:]
    pct = float((w < w.iat[-1]).mean()) * 100
    c = x.c.iloc[-49:].values
    eff = float(abs(c[-1] - c[0]) / max(np.abs(np.diff(c)).sum(), 1e-9))
    I_ = indicators(x); s20, s75 = I_["s20"], I_["s75"]
    d20, d75 = s20.iat[-1] - s20.iat[-11], s75.iat[-1] - s75.iat[-11]
    order = 1 if d20 > 0 and d75 > 0 and s20.iat[-1] > s75.iat[-1] else -1 if d20 < 0 and d75 < 0 and s20.iat[-1] < s75.iat[-1] else 0
    st = "スクイーズ" if pct <= 20 else "トレンド" if order else "レンジ" if eff <= .20 else "不明"
    return dict(state=st, 幅の順位=round(pct), 進み具合=round(eff, 2), 平均線の並び={1: "上向きにそろう", -1: "下向きにそろう", 0: "そろわない"}[order])


def ma_side(x, sg):
    """[A29] 終値が SMA20 の側 かつ SMA20 の傾きも同じ"""
    I = indicators(x); s, c = I["s20"], x.c
    if len(x) < 25:
        return None
    return bool(sg * (c.iat[-1] - s.iat[-1]) > 0 and sg * (s.iat[-1] - s.iat[-4]) > 0)


def macd_votes(I, sg):
    mac, sig, his = I["mac"], I["sig"], I["his"]
    return dict(ゼロ線の側=bool(sg * mac.iat[-1] > 0), クロスの側=bool(sg * (mac.iat[-1] - sig.iat[-1]) > 0),
                ヒストグラム変化=bool(sg * (his.iat[-1] - his.iat[-2]) > 0))


def k45(x, sg, state=None):
    """指標を相場の状態に合わせて読む。state を入力できる(なければ market_state [A22])。"""
    q = "相場の状態に合わせて読むと、指標は向きに味方か"
    I = indicators(x); ms = market_state(x); st = state or ms["state"]
    r = float(I["rsi"].iat[-1]); m = macd_votes(I, sg)
    last5 = x.c.iloc[-5:].values
    walk_up = int((last5 > I["up1"].iloc[-5:].values).sum()) >= 3
    walk_dn = int((last5 < I["dn1"].iloc[-5:].values).sum()) >= 3
    w = I["width"]
    bb = "スクイーズ" if st == "スクイーズ" else "上へバンドウォーク" if walk_up else "下へバンドウォーク" if walk_dn else \
        "エクスパンション" if w.iat[-1] > w.iat[-6] else "収縮中(歩いていない)"
    n = dict(状態=st, **{k: v for k, v in ms.items() if k != "state"}, RSI=round(r, 1), MACD=round(float(I["mac"].iat[-1]), 3),
             シグナル=round(float(I["sig"].iat[-1]), 3), ヒスト=round(float(I["his"].iat[-1]), 3), MACDの3点=m,
             ボリンジャー=bb, 平均線が向き=ma_side(x, sg))
    osc = None
    if st == "トレンド":                                                                       # [A24]
        ms_ = sum(m.values()) >= 2; ma = ma_side(x, sg)
        v = "yes" if ma and ms_ else "no" if (not ma) and not ms_ else "unknown"
        if ma and (walk_dn if sg > 0 else walk_up):
            v = "unknown"
        osc = ms_
        n["読み方"] = "平均線(順張り)+MACD+バンドウォーク。RSIの逆張りは使わない"
    elif st == "レンジ":                                                                       # [A25]
        if r >= 70 or r <= 30:
            osc = (r <= 30) == (sg > 0)
            n["読み方"] = "RSI 70/30 の逆張り"
        else:
            osc = m["クロスの側"]
            n["読み方"] = "RSIは中間なので MACD のクロス。平均線の順張りは使わない"
        v = yn(osc)
    else:
        v = "unknown"
        n["読み方"] = "スクイーズは待つ(向きを当てない)" if st == "スクイーズ" else "状態が決められないので読まない"
    n["オシレーターの軸"] = osc
    return R(v, q, **n)


# ======================= まとめ・チェック表 =======================
AGREE, DIS, UNK = "○", "×", "？"


def mark(b):
    return UNK if b is None else AGREE if b else DIS


def k47(sg, htf_dir, dow_dir, zones_reached, pattern, cand, ind, funda, risk):
    """8項目。htf_dir/dow_dir = +1/-1/0、zones_reached = k09 の value、pattern = +1(向きの型)/-1(逆の型)/0、
    cand = 'agree'/'against'/'none'、ind = k45、funda = k01、risk = dict(value, 数字)。"""
    q = "8項目を賛成/反対/不明で全部記録したか"
    d = lambda v: UNK if not v else mark(v == sg)
    v = {"yes": AGREE, "no": DIS, "unknown": UNK}
    items = {
        "上位足の向き": (d(htf_dir), "入力の上位足の向き"),
        "ダウ構造": (d(dow_dir), "入力のダウの向き"),
        "サポート/レジスタンス": (AGREE if zones_reached == "yes" else UNK, "帯に届いた" if zones_reached == "yes" else "届いた帯なし"),   # [A26]
        "チャートの型": (mark(None if not pattern else pattern > 0), ("向きに味方の型あり" if pattern > 0 else "逆の型あり") if pattern else "型は見つからず"),
        "ローソク足の反応": ({"agree": AGREE, "against": DIS, "none": UNK}[cand], {"agree": "向きの反転の足", "against": "逆の確認足", "none": "確認の足なし"}[cand]),
        "インジケーター": (v[ind["value"]], f"状態={ind['n']['状態']}"),
        "ファンダメンタルズ": (v[funda["value"]], f"金利差の20日変化 {funda['n'].get('金利差20日変化', 'なし')}"),
        "リスク位置": (v[risk["value"]], risk["note"]),                                       # [A27]
    }
    c = [m for m, _ in items.values()]
    return R("yes", q, 項目=items, 賛成=c.count(AGREE), 反対=c.count(DIS), 不明=c.count(UNK))


def k48(r47):
    q = "サインが割れていて、見送り(HOLD)か"
    n = r47["n"]
    return R(yn(n["反対"] > 0), q, 賛成=n["賛成"], 反対=n["反対"], 不明=n["不明"],
             反対の項目=[k for k, (m, _) in n["項目"].items() if m == DIS])                    # [A28]


def band49(c):
    return "見送り" if c <= 2 else "採用候補" if c <= 4 else "本命"


def k49(sg, dow_dir, zones_reached, ma, osc, pa):
    """5軸。ma/osc/pa = True/False/None。"""
    q = "5軸の根拠はいくつか(2以下見送り / 3〜4候補 / 5本命)"
    axes = {"ダウ理論": mark(None if not dow_dir else dow_dir == sg), "ライン分析": AGREE if zones_reached == "yes" else UNK,
            "移動平均線": mark(ma), "オシレーター": mark(osc), "プライスアクション": mark(pa)}
    lo = sum(m == AGREE for m in axes.values()); hi = lo + sum(m == UNK for m in axes.values())
    cat = band49(lo) if band49(lo) == band49(hi) else "決まらない(不明しだい)"
    return R("unknown" if "決まらない" in cat else yn(lo >= 3), q, 軸=axes, 数=lo, 不明を足すと=hi, 区分=cat)


def k50(sg, dow_dir, zones_reached, htf_dir, ltf_dir, ma, bb, flip, cand, stop, structure):
    q = "6つの質問がすべて○か(4番は記録だけ)"
    pa = bool(flip) or cand
    walk = {"上へバンドウォーク": 1, "下へバンドウォーク": -1}.get(bb, 0)
    qs = {
        "1 ダウのトレンドは明確か": mark(bool(dow_dir)),                                       # [A30]
        "2 反発を裏付ける線が引けるか": AGREE if zones_reached == "yes" else UNK,
        "3 上位足と下位足の向きが一致": mark(None if not htf_dir or not ltf_dir else htf_dir == ltf_dir == sg),
        "4 平均線/ボリンジャーが順張り支持(記録のみ)": mark(None if ma is None or bb == "スクイーズ" else bool(ma and walk != -sg)),
        "5 レジサポ転換・ピンバー等が出たか": mark(pa),
        "6 根拠が崩れる損切り点があるか": mark(None if stop is None else structure is not None and sg * (structure - stop) >= -1e-9),
    }
    block = [m for k, m in qs.items() if not k.startswith("4")]
    v = "no" if DIS in block else "unknown" if UNK in block else "yes"
    return R(v, q, 質問=qs, 判定={"yes": "全部○", "no": "待ち(×あり)", "unknown": "？が残る"}[v])


def k44(r47, dow_dir, zones_reached, sg, ma, osc, pa):
    q = "指標だけが理由になっていないか"
    items = r47["n"]["項目"]
    other = [k for k, (m, _) in items.items() if k != "インジケーター" and m == AGREE]
    with_ = k49(sg, dow_dir, zones_reached, ma, osc, pa)["n"]["数"]
    without = k49(sg, dow_dir, zones_reached, None, None, pa)["n"]["数"]
    flips = band49(with_) != band49(without)
    return R(yn(bool(other) and not flips), q, 指標以外の賛成=other, 五軸の数_指標あり=with_, 五軸の数_指標なし=without,
             指標で区分が変わる=flips, 向きは指標で決めていない=True)


def k52(sg, decide_time, entry, stop, target, entry_time):
    """判断の時刻に記録を作る。後で変えない。"""
    q = "損切りと利確は、入る前に決めて記録したか"
    rec = dict(記録時刻=str(decide_time), 入る時刻=str(entry_time), 入る値段=entry, 損切り=stop, 利確=target)
    ok = stop is not None and target is not None and decide_time <= entry_time and sg * (entry - stop) > 0 and sg * (target - entry) > 0
    return R(yn(ok), q, **rec, 足りない物=[k for k, v in (("損切り", stop), ("利確", target)) if v is None])


def k54(sg, stop, structure, atr_):
    q = "損切りは、値動きの形の値段が基準か(ATRや固定幅だけでないか)"
    if stop is None:
        return R("unknown", q, 理由="損切りがない")
    if structure is None:
        return R("no", q, 理由="基準の値段がない")
    beyond = sg * (structure - stop)
    return R(yn(beyond >= -1e-9), q, 損切り=round(stop, 3), 基準の値段=round(structure, 3), 基準の先pips=round(100 * beyond, 1),
             基準の先ATR=round(float(beyond / atr_), 2))


SETUPS = [  # K38: 持ち主が挙げた形と、今ここまでで認識できる物
    ("ダブルトップ / ボトム", "認識する(前のコード)", "research_pdca/scenes_v2/code/broad.py doubles()"),
    ("三尊 / 逆三尊", "未作成", "別の作業(m5_v2)の担当"),
    ("上昇 / 下降フラッグ", "未作成", "別の作業(m5_v2)の担当"),
    ("アセンディング三角", "未作成", "収束の検査 items.k25 は形の名前を付けない"),
    ("ディセンディング三角", "未作成", "同上"),
    ("シンメトリカル三角", "未作成", "同上"),
    ("ウェッジ", "未作成", "同上"),
    ("ネックライン抜け", "線を入力すれば認識", "items.k28"),
    ("抜けた後の戻り", "線を入力すれば認識", "items.k43"),
    ("第2波エントリー", "戻り+反発として認識", "items.k43 (entry_strategy)"),
]


def k38(found):
    """found = この場面で見つかった形の名前の list (呼ぶ側の入力)。"""
    q = "この場面で、資料の形が見つかったか"
    built = sum(not s.startswith("未作成") for _, s, _ in SETUPS)
    return R("yes" if found else "unknown", q, 見つかった形=found, 認識できる種類=f"{built}/{len(SETUPS)}",
             注意="未作成の形があるので「形はない」とは言えない")


REVIEW = ["勝った時に何がそろっていたか", "負けた時に何が欠けていたか", "入ってはいけなかった条件", "損切り位置が悪かったか",
          "入る位置が悪かったか", "上位足に逆らったか", "ファンダに逆らったか", "線や根拠が無かったか"]


def k59(scene, r47=None):
    """振り返り表の1行。入る前に分かる欄だけ埋める。結果の欄は空(この作業では結果を出さない)。"""
    q = "1回ごとの振り返り表ができているか"
    row = dict(scene=scene, 入る前の賛成="/".join(k for k, (m, _) in r47["n"]["項目"].items() if m == AGREE) if r47 else "",
               入る前の反対="/".join(k for k, (m, _) in r47["n"]["項目"].items() if m == DIS) if r47 else "", **{k: "" for k in REVIEW})
    return R("unknown", q, 行=row, 理由="結果を見ないので、勝ち負けの欄は空")
