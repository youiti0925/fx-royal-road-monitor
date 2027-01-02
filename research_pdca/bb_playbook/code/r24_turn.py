"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮の決め方。所有者の資料にない)。
第 24 回:入る時だけを変える(「合図ですぐ入らず、切り替わったのを確かめてから」)。勝ち負け・入った後の値は計算しない。
  日足の流れ=閉じた日足だけの r21 の版(env_closed)が買いなら up、売りなら down。r21 の今の値を足した版(with_trend)は ○× の列だけ。
  以下は買い。60 分足はビッド、mid=21 本平均(終値)。
  1. 流れがある時、終値が mid より下で押しの始まり。次の始まりは、終値が mid 以上の足が一度出てから。
  2. PL=始まりから今までの一番安い安値(安値を更新したら HL はやり直し)。
  3. HL=PL より後で、前 2 本と後 2 本より安値が低く PL より高い足(後 2 本が閉じて確定)。PL の後で最初に確定した物。
  4. SH=PL の足と HL の足の間(両端の足は含めない)の一番高い高値。HL 確定の後(確定した足を含む)、終値が SH より上の最初の足で、その終値(アスク)で入る。
  5. 押しの終わり=入った時 / 流れが消えた時 / 始まりの足から 120 本を超えた時。1 回の押しで 1 回だけ。
  売りは逆向き。形(PL,HL,SH,引き金)はビッドの足で見て、損切りの値段だけアスクの高値(t1=HL の足、t2=始まりから入る足までの最高値)。入る値はビッドの終値。
  損切り t1=HL の 2 pips 外 / t2=PL の 2 pips 外 / t3=r22 の s4(閉じた日足 2 本+今の日足の端の 2 pips 外)。
  利確 a/b/c は r21 と同じ。outside_d_2s / h4_ma21_same / week_ma20_same / with_trend は記録だけ。above_h1mid も記録だけ。止める条件にしない。
  early_break=HL の後、確定より前の足の終値がもう SH を超えていた(○)。
  python -B r24_turn.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r21_follow_daily as r21                                              # noqa: E402
from signals import TABLES, JST, PIP, write, np, pd                        # noqa: E402

r17, r18, picture_gate, yn = r21.r17, r21.r18, r21.picture_gate, r21.yn
H, D1, BUF = r21.H, r21.D1, r21.BUF
MAXBARS = 120


def scan(sg, c, mid, hi, lo, flow):
    """(始まり, PL, HL, SH の足, 入る足) を順に返す。sg=-1 は値を符号反転して同じ決まり。"""
    cc, mm = sg * c, sg * mid
    low, high = (lo, hi) if sg > 0 else (-hi, -lo)
    armed, start = True, None
    for k in range(21, len(c)):
        if start is not None and (not flow[k] or k - start + 1 > MAXBARS):
            start = None
        if start is None:
            if cc[k] >= mm[k]:
                armed = True
                continue
            if not (armed and flow[k]):
                continue
            armed, start, pl, hl = False, k, k, None
        if low[k] < low[pl]:
            pl, hl = k, None
        h = k - 2
        if hl is None and h > pl and low[h] > low[pl] and low[h] < min(low[h - 2], low[h - 1], low[h + 1], low[h + 2]):
            hl = h
            sh = pl + 1 + int(np.argmax(high[pl + 1:hl]))
        if hl is not None and cc[k] > high[sh]:
            yield start, pl, hl, sh, k
            start = None


def table():
    p = r21.prepare()
    b, ask, x, d, y, j, jc, v = (p[n] for n in ("b", "ask", "x", "d", "y", "j", "jc", "v"))
    assert p["m1"].t.max() < pd.Timestamp("2024-02-01")
    ah = ask.ah.values
    day_ah = pd.Series(ah).groupby(r21.day_key(b.t).values).max()
    ends4 = (p["four"].t + r21.H4).values
    endsw = (p["week"].t + 4 * D1 + 22 * H).values
    rows = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        want = "up" if sg > 0 else "down"
        flow = p["env_closed"] == want
        bid_edge = b.l.values if sg > 0 else b.h.values                        # 形を見る値(チャートのビッド)
        bid_peak = b.h.values if sg > 0 else b.l.values
        for start, pl, hl, sh, k in scan(sg, b.c.values, x["sma"], b.h.values, b.l.values, flow):
            done = b.t.iat[k] + H
            if done < r18.LONG_START or done >= r18.LONG_END:
                continue
            jj = int(j[k])
            entry = ask.ac.iat[k] if sg > 0 else b.c.iat[k]
            part = np.flatnonzero(j[max(0, k - 30):k + 1] == jj) + max(0, k - 30)
            if sg > 0:
                edges = (b.l.values[hl], b.l.values[pl],
                         min(d.l.values[jj - 1:jj + 1].min(), b.l.values[part].min()))
                recent = max(d.h.values[jj - 22:jj + 1].max(), b.h.values[part].max())
                u2, u3 = v["u2"][k], v["u3"][k]
            else:
                edges = (ah[hl], ah[start:k + 1].max(),
                         max(day_ah.loc[list(d.t.values[jj - 1:jj + 1])].values.max(), ah[part].max()))
                recent = min(d.l.values[jj - 22:jj + 1].min(), b.l.values[part].min())
                u2, u3 = v["l2"][k], v["l3"][k]
            rec = dict(side=side, signal_utc=b.t.iat[k], signal_jst=b.t.iat[k] + JST, entry_utc=done, entry_jst=done + JST, entry=entry)
            for name, i, val in (("start", start, b.c.values[start]), ("PL", pl, bid_edge[pl]), ("HL", hl, bid_edge[hl]), ("SH", sh, bid_peak[sh])):
                rec.update({name: val, f"{name}_utc": b.t.iat[i], f"{name}_jst": b.t.iat[i] + JST})
            rec.update(bars_pl_to_entry=k - pl, entry_above_pl_pips=round(sg * (entry - bid_edge[pl]) / PIP, 1),
                       above_h1mid=yn(sg * (b.c.iat[k] - x["sma"][k]) > 0),
                       early_break=yn(any(sg * (b.c.values[i] - bid_peak[sh]) > 0 for i in range(hl + 1, k))))
            targets = dict(a=u2, b=recent, c=u3)
            for t, val in targets.items():
                rec[f"target_{t}"] = val
                rec[f"pips_{t}"] = round(sg * (val - entry) / PIP, 1)
            for n, edge in zip(("t1", "t2", "t3"), edges):
                stop = round(float(edge) - sg * BUF, 6)
                rec[n] = stop
                rec[f"pips_{n}"] = round(sg * (entry - stop) / PIP, 1)
                assert rec[f"pips_{n}"] > 0, (n, b.t.iat[k])
                for t, val in targets.items():
                    ok, _, _, rr = picture_gate.check(sg, entry, stop, val)
                    rec.update({f"rr_{t}_{n}": rr, f"ok2x_{t}_{n}": yn(ok)})
            h4, wk = r21.slope(p["four"], ends4, 21, done), r21.slope(p["week"], endsw, 20, done)
            rec.update(env_closed=p["env_closed"][k], env_r14=p["env"][k], with_trend=yn(p["env"][k] == want),
                       outside_d_2s=yn(sg * (entry - u2) > 0), h4_ma21_same="?" if h4 == 0 else yn(h4 == sg),
                       week_ma20_same="?" if wk == 0 else yn(wk == sg), k=k, start_i=start, pl_i=pl, hl_i=hl, sh_i=sh)
            rows.append(rec)
    out = pd.DataFrame(rows).sort_values(["signal_utc", "side"]).reset_index(drop=True)
    out.insert(0, "row", np.arange(1, len(out) + 1))
    TABLES.mkdir(parents=True, exist_ok=True)
    with open(TABLES / "r24_entries.csv", "w", encoding="utf-8") as f:
        for line in __doc__.splitlines():
            f.write(f"# {line.strip()}\n")
        out.to_csv(f, index=False, float_format="%.6f")

    print("回数", len(out), out.side.value_counts().to_dict(), out.entry_utc.dt.year.value_counts().sort_index().to_dict())
    for n in ("t1", "t2", "t3"):
        print(n, "真ん中", round(float(out[f"pips_{n}"].median()), 1), "範囲", out[f"pips_{n}"].min(), out[f"pips_{n}"].max(),
              "2倍以上 a b c", [int((out[f"ok2x_{t}_{n}"] == "○").sum()) for t in "abc"])
    print("利確が後ろ a b c", [int((out[f"pips_{t}"] <= 0).sum()) for t in "abc"], "SH=PL の足", int((out.sh_i == out.pl_i).sum()),
          "SH=HL の足", int((out.sh_i == out.hl_i).sum()), "early_break", int((out.early_break == "○").sum()))
    print("mid より上", int((out.above_h1mid == "○").sum()), "with_trend", int((out.with_trend == "○").sum()),
          "PL→入る 本数 真ん中", float(out.bars_pl_to_entry.median()))


if __name__ == "__main__":
    table()
