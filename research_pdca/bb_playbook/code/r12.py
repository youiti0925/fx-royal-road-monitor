"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 12 回(PLAN_R12.md)。A=環境の線引きを目と照らす絵 24 枚(env)。B=戦術②の順番を 60 分足の細かさで見る。
2022-09-01〜2023-02-28。勝ち負け・入った後の値動きは計算も表示もしない。
  python -B r12.py env | places | cut 開始 終了 | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r11                                                                   # noqa: E402
from r11 import (TABLES, HERE, NOTE, JST, PIP, START, END, STOP_BUF, H, M5, load, bars, indicators, gap_starts, write, np, pd,
                 picture_gate, r7, r9, yn, prepare, weeks, med)              # noqa: E402

ENV_OUT = r11.OUT / "r12_env"


def env():
    """60 分足を ±2σ の 2 本の線の動き(大きい方)÷今の幅の順に並べ、等間隔に 24 本。番号は混ぜる。対応表は画面に出さない。"""
    import draw as D
    plt, Image = D.plt, D.Image
    h = bars(load(), H)
    y = indicators(h)
    idx = np.flatnonzero((h.t >= START) & (h.t < END) & np.isfinite(y["sd"]))
    rng = {i: r7.squeeze(y, i) for i in idx}
    width = np.array([max(rng[i][1]["u2"], rng[i][1]["l2"]) for i in idx])
    ranked = idx[np.argsort(width, kind="stable")]
    n = len(ranked)
    picked = [int(ranked[int(n / 48 + q * n / 24)]) for q in range(24)]
    number = np.random.RandomState(12).permutation(24)                       # 番号 → 並び順とは無関係
    ENV_OUT.mkdir(parents=True, exist_ok=True)
    key = []
    for q, num in enumerate(number):
        i, name = picked[q], f"E{num + 1:02d}"
        sq, r = rng[i]
        key.append(dict(picture=name, h1_bar_utc=h.t.iat[i], h1_bar_jst=h.t.iat[i] + JST,
                        band2_move_over_width=max(r["u2"], r["l2"]), band3_move_over_width=max(r["u3"], r["l3"]), centre_move_over_width=r["sma"],
                        slope21=y["slope"][i], move5=r9.h1_move(y, i)[0], width_vs_5ago=y["sd"][i] / y["sd"][i - 5],
                        B45_squeeze=yn(sq), B05_expansion="上" if y["exp_up"][i] else "下" if y["exp_down"][i] else "無し"))
        a = i - 59
        fig = plt.figure(figsize=(14, 8), dpi=100)
        ax = fig.add_axes([.07, .1, .9, .82])
        x = np.arange(60)
        D.bands(ax, x, y, a, i + 1)
        D.candles(ax, x, *(h[c].values[a:i + 1] for c in "ohlc"), "#1a9850", "#d73027")
        ticks = [0, 12, 24, 36, 48, 59]
        ax.set_xticks(ticks, [f"{h.t.iat[a + t] + JST:%m/%d\n%H:%M}" for t in ticks], fontsize=11)
        ax.set_xlim(-1, 61)
        fig.text(.07, .965, f"{name}  ドル円 60分足 60本(日本時間)。実線=±2σ 点線=±3σ 桃=中心線", fontsize=14, va="center")
        fig.text(.07, .935, NOTE, fontsize=11, color="#8b0000", va="center")
        path = ENV_OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        Image.open(path).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)
    write(pd.DataFrame(key).sort_values("picture"), "r12_env_key.csv")
    print("60分足", n, "本から 24 本。絵の最大", max(p.stat().st_size for p in ENV_OUT.glob("E*.png")), "バイト")


def detect(hour, lo, l2, sd, trig, ho, hl, hc, hm, hsd, trend, first=60, touch_limit=42):
    """買いの向きの値。①②は閉じた 60 分足、③と合図は 5 分足。hour=その 5 分足がある 60 分足の番号。
    60 分足 i の中では、その足が閉じる前の状態で 5 分足を見てから、足が閉じた所で ①② を進める。"""
    out, st = [], None
    starts = np.searchsorted(hour, np.arange(len(hl) + 1))

    def close(i, status, k=-1):
        nonlocal st
        out.append(dict(st, k=k, end_h=i, status=status))
        st = None

    for i in range(first, len(hl)):
        if st and st["stage"] == "bounced":
            for m in range(starts[i], starts[i + 1]):
                late = st["touch_i"] < 0 and i - st["dip_h"] > touch_limit     # ①→③ の上限(第 13 回は 20 本)
                if i - st["dip_h"] > 42 or late or lo[m] <= st["dip"]:       # 期限切れ・①の安値割れは足が閉じた所で決める
                    break
                if st["touch_i"] < 0:
                    if lo[m] <= l2[m] + 0.2 * sd[m]:                         # ③の始まり(作りかけの足の今見える -2σ)
                        st.update(touch_i=m, low=lo[m], low_i=m)
                elif lo[m] < st["low"]:                                      # ③の間の最安値(損切りはこの下)
                    st.update(low=lo[m], low_i=m)
                if trig[m] and st["touch_i"] >= 0 and m > st["low_i"]:
                    close(i, "合図", m)
                    break
        near3 = hl[i] <= hm[i] - 3 * hsd[i] + 0.2 * hsd[i]
        if st and (i - st["dip_h"] > 42 or (st["touch_i"] < 0 and i - st["dip_h"] > touch_limit)):
            close(i, "期限切れ")
        if st and hl[i] <= st["dip"]:
            if near3 or st["stage"] == "dip":
                st.update(stage="dip", dip=hl[i], dip_h=i, bounce_h=-1, low=np.inf, low_i=-1, touch_i=-1)
            else:
                close(i, "急落の安値を割った")
        elif st is None:
            if near3 and trend[i - 1]:
                st = dict(stage="dip", first_h=i, dip=hl[i], dip_h=i, bounce_h=-1, low=np.inf, low_i=-1, touch_i=-1)
        elif st["stage"] == "dip" and hc[i] > ho[i] and hc[i] > hm[i] - 2 * hsd[i]:
            st.update(stage="bounced", bounce_h=i)
    if st:
        close(len(hl) - 1, "期間の終わり")
    return out


def places(prep, trends=None, touch_limit=42):
    b, h, x, y, j, jc, v, sq = prep
    rows, n = [], len(b)
    for sg, side in ((1, "buy"), (-1, "sell")):
        lo = b.l.values if sg > 0 else -b.h.values
        e, m = sg * x["ema"], sg * x["sma"]
        blue = sg * x["ha_c"] > sg * x["ha_o"]
        flip = np.r_[False, blue[1:] & ~blue[:-1]]
        cross = np.r_[False, (e[1:] > m[1:]) & (e[:-1] <= m[:-1])]
        hl = h.l.values if sg > 0 else -h.h.values
        trend = y["exp_up" if sg > 0 else "exp_down"] if trends is None else trends[sg]
        found = detect(j + 1, lo, sg * v["sma"] - 2 * v["sd"], v["sd"], flip | cross, sg * h.o.values, hl, sg * h.c.values,
                       sg * y["sma"], y["sd"], trend, touch_limit=touch_limit)
        for p in found:
            if h.t.iat[p["first_h"]] + H < START:
                continue
            k = p["k"]
            q = int(jc[k]) if k >= 0 else p["end_h"]
            move, direction = r9.h1_move(y, q)
            a1 = yn(direction != ("down" if sg > 0 else "up"))
            a2 = yn(not y["exp_down" if sg > 0 else "exp_up"][q])
            here = ((b.c.iat[k] if k >= 0 else h.c.iat[q]) - y["sma"][q]) / y["sd"][q]
            row = dict(tactic="T2", side=side, status=p["status"], start_utc=h.t.iat[p["first_h"]], start_jst=h.t.iat[p["first_h"]] + JST,
                       dip_h1_utc=h.t.iat[p["dip_h"]], bounce_h1_utc=h.t.iat[p["bounce_h"]] if p["bounce_h"] >= 0 else pd.NaT,
                       end_h1_utc=h.t.iat[p["end_h"]], signal_utc=b.t.iat[k] if k >= 0 else pd.NaT, signal_jst=b.t.iat[k] + JST if k >= 0 else pd.NaT,
                       h1_env="squeeze" if sq[q] else "up" if y["exp_up"][q] else "down" if y["exp_down"][q] else "neither",
                       h1_move5=move, h1_dir=direction, here_sigma=here, c1=a1, c2=a2, c3="分からない", c4="×", enter="×",
                       dip_h=p["dip_h"], bounce_h=p["bounce_h"], end_h=p["end_h"], touch_i=p["touch_i"], low_i=p["low_i"], k=k,
                       dip_price=sg * p["dip"], reached3=yn(p["touch_i"] >= 0))
            if k >= 0 and k + 1 < n:
                entry = b.ao.iat[k + 1] if sg > 0 else b.o.iat[k + 1]
                spread = b.ao.iat[k + 1] - b.o.iat[k + 1]
                buf = STOP_BUF * 4 * x["sd"][k] + spread
                swing = sg * p["low"]
                stop = swing - sg * buf
                centre, far = v["sma"][k], v["u2" if sg > 0 else "l2"][k]
                risk = sg * (entry - stop) / PIP
                d1, d2 = sg * (centre - entry) / PIP, sg * (far - entry) / PIP
                r1, r2 = (d1 / risk, d2 / risk) if risk > 0 else (np.nan, np.nan)
                a3 = yn(r1 >= 2 - 1e-9 or r2 >= 2 - 1e-9)
                row.update(c3=a3, c4="○", enter=yn(a1 == a2 == a3 == "○"), entry_utc=b.t.iat[k + 1], entry=entry, stop=stop, swing=swing,
                           target_centre=centre, target_far=far, stop_pips=risk, centre_pips=d1, far_pips=d2, rr_centre=r1, rr_far=r2,
                           spread_pips=spread / PIP, stop_pips_dip_low=sg * (entry - (row["dip_price"] - sg * buf)) / PIP,
                           trigger="both" if flip[k] and cross[k] else "heikin_flip" if flip[k] else "ema_cross")
            rows.append(row)
    t = pd.DataFrame(rows).sort_values(["start_utc", "side"]).reset_index(drop=True)
    t.insert(0, "id", [f"H2-{i:04d}" for i in range(len(t))])
    return t


def with_r11(t, b):
    """同じ場面が第 11 回の探し方(5 分足の細かさ)でも出たか:同じ側の第 11 回の場所が、①の 60 分足の始めから終わりまでに重なる。"""
    old = pd.read_csv(TABLES / "r11_places.csv", comment="#", parse_dates=["start_utc", "signal_utc"])
    old = old[old.tactic == "T2"]
    old_end = old.signal_utc.fillna(pd.Series(b.t.values[old.end_i], index=old.index))
    ids, sig, same = [], [], []
    for r in t.itertuples():
        end = r.signal_utc if pd.notna(r.signal_utc) else r.end_h1_utc + H
        z = old[(old.side == r.side) & (old.start_utc <= end) & (old_end >= r.start_utc)]
        ids.append(" ".join(z.id))
        sig.append(yn((z.c4 == "○").any()))
        same.append(yn(pd.notna(r.signal_utc) and (z.signal_utc == r.signal_utc).any()))
    return t.assign(r11_ids=ids, r11_signal_overlap=sig, r11_same_signal=same)


def make_places():
    m1 = load()
    prep = prepare(m1)
    b = prep[0]
    t = with_r11(places(prep), b)
    gaps = gap_starts(m1)
    t["after_gap"] = ["" if pd.isna(e) else yn(np.any((gaps <= np.datetime64(e)) & (np.datetime64(e) - gaps < np.timedelta64(60, "m")))) for e in t.entry_utc]
    write(t, "r12_places.csv")
    nw = weeks(m1)
    s, e = t[t.c4 == "○"], t[t.enter == "○"]
    cols = ["stop_pips", "centre_pips", "far_pips", "rr_centre", "rr_far"]
    print("週", nw, "場所", len(t), t.side.value_counts().to_dict(), t.status.value_counts().to_dict())
    print("②まで", int((t.bounce_h >= 0).sum()), "③まで", int((t.reached3 == "○").sum()), "合図", len(s), "○", {f"c{i}": int((s[f"c{i}"] == "○").sum()) for i in (1, 2, 3, 4)},
          "4つ", len(e), e.side.value_counts().to_dict(), "週あたり", round(len(t) / nw, 2), round(len(s) / nw, 2), round(len(e) / nw, 2))
    for name, z in (("合図", s), ("入る", e)):
        if len(z):
            print(name, "中央値", med(z, cols), "スプレッド÷損切り", round(float((z.spread_pips / z.stop_pips).median()), 3),
                  "損切りを急落の安値にした幅", round(float(z.stop_pips_dip_low.median()), 1),
                  "その時2倍○", int(((z.far_pips / z.stop_pips_dip_low >= 2) | (z.centre_pips / z.stop_pips_dip_low >= 2)).sum()),
                  "損切り≤0", int((z.stop_pips <= 0).sum()), "窓の後", int((z.after_gap == "○").sum()))
    print("合図:①→②の本数", float((s.bounce_h - s.dip_h).median()), "②→合図の足の時間", float(np.median(prep[4][s.k.astype(int)] + 1 - s.bounce_h)),
          "①→合図", float(np.median(prep[4][s.k.astype(int)] + 1 - s.dip_h)))
    print("第11回と重なる: 場所", int((t.r11_ids != "").sum()), "合図同士が重なる", int(((t.c4 == "○") & (t.r11_signal_overlap == "○")).sum()),
          "同じ合図の足", int((t.r11_same_signal == "○").sum()))
    print(t[t.c4 == "○"][["signal_jst", "side", "c1", "c2", "c3", "enter", "stop_pips", "centre_pips", "far_pips", "r11_same_signal"]].round(1).to_string(index=False))


def read():
    return pd.read_csv(TABLES / "r12_places.csv", comment="#", parse_dates=["start_utc", "signal_utc", "signal_jst", "entry_utc"])


def cut(lo, hi):
    """合図の足が閉じた所(+入る足の最初の 1 分)で後を全部切って作り直し、その合図の答えと値段が同じか。"""
    ref = read()
    pick = ref[ref.c4 == "○"].sort_values("signal_utc")
    m1 = load()
    mt = m1.t.values
    keys = ["side", "start_utc", "h1_env", "h1_move5", "here_sigma", "c1", "c2", "c3", "c4", "enter", "entry", "stop",
            "target_centre", "target_far", "stop_pips", "rr_centre", "rr_far", "dip_price"]
    bad, done = [], 0
    for o in pick.iloc[lo:hi].itertuples():
        i1 = int(np.searchsorted(mt, np.datetime64(o.entry_utc + M5)))
        part = m1.iloc[:i1]
        part = part.drop(part.index[part.t >= o.entry_utc][1:]).reset_index(drop=True)
        new = places(prepare(part))
        got = new[(new.side == o.side) & (new.signal_utc == o.signal_utc)]
        done += 1
        if len(got) != 1:
            bad.append((o.id, "合図の数", len(got)))
            continue
        g = got.iloc[0]
        diff = [c for c in keys if not (g[c] == getattr(o, c) if isinstance(g[c], (str, pd.Timestamp)) else abs(g[c] - getattr(o, c)) < 1e-4)]
        if diff:
            bad.append((o.id, diff))
    print("後を切った点検", lo, "〜", lo + done, "/", len(pick), "違う", len(bad), bad[:8])


def picks(t):
    """4 つそろった回(6 回まで等間隔)と、残りを合図まで出た回から時刻順の等間隔で合わせて 6 枚。"""
    def even(z, n):
        return z.iloc[[int(len(z) / n / 2 + i * len(z) / n) for i in range(n)]] if len(z) > n else z
    s = t[t.c4 == "○"].sort_values(["signal_utc", "side"])
    got = even(s[s.enter == "○"], 6)
    if len(got) < 6:
        got = pd.concat([got, even(s[s.enter != "○"], 6 - len(got))])
    got = got.sort_values(["signal_utc", "side"])
    return got.assign(picture=[f"R12_{i + 1:03d}" for i in range(len(got))], start_i=got.touch_i)


def draw():
    prep = prepare(load())
    b, h = prep[0], prep[1]
    todo = picks(read())
    for c in ("touch_i", "low_i", "start_i", "k"):
        todo[c] = todo[c].astype(int)

    def marks(it):
        buy = it.side == "buy"
        ext5, ext1 = (b.l.values, h.l.values) if buy else (b.h.values, h.h.values)
        far = "-" if buy else "+"
        return [(int(it.dip_h), ext1[int(it.dip_h)], f"① {far}3σ付近(急{'落' if buy else '騰'})"), (int(it.bounce_h), h.c.values[int(it.bounce_h)], "② 反発(終値)"),
                (int(prep[4][int(it.low_i)]) + 1, ext5[int(it.low_i)], f"③ もう一度{far}2σ")]

    r11.draw(todo, prep, marks)


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    {"env": env, "places": make_places, "cut": cut, "draw": draw}[mode](*map(int, args))
