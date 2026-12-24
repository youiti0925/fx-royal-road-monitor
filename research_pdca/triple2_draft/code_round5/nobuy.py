"""大きい波の買いが0になる原因を数える(場面の数と波の形だけ。勝ち負け・利確や損切りに届いたかは見ない)。

使い方: python nobuy.py funnel | waves | mirror | fixes
"""
import inspect
import json
import sys
import textwrap
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "triple2/code"))
sys.dont_write_bytecode = True
import find_scenes as fs                                   # noqa: E402
from common import Params, mirror, push_states, dow_states  # noqa: E402
from rules_off import AI_OFF, SOFT                          # noqa: E402

OUT = HERE.parent / "round5"
YEARS = ("2022", "2023", "2024", "2025")
SIDES = (("long", "up", "買い"), ("short", "down", "売り"))


def params(**over):
    P = Params()
    assert P.end <= "2025-07-01" and P.start >= "2022-01-01"
    for k, v in {**AI_OFF, **over}.items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    return P


# ---- Walker.run をそのまま使い、判断の足の手前に記録の1行だけ足す
def traced_run():
    src = textwrap.dedent(inspect.getsource(fs.Walker.run))
    mark = "        # ---- 判断の足\n"
    assert src.count(mark) == 1
    src = src.replace(mark, "        self.trace.append((t, gate, wave, fib_at, start_from, len(pending), len(broken),\n"
                            "                           [p['pts'][-1] for p in broken if p['brk'] == t]))\n" + mark)
    ns = dict(fs.__dict__)
    exec(src, ns)
    return ns["run"]


RUN = traced_run()


def runs(mask):
    return int((mask & ~np.r_[False, mask[:-1]]).sum())


def funnel_one(job):
    band, lo, hi = job
    P = params()
    P.fib_lo, P.fib_hi = lo, hi
    bars, states, ix = fs.prepare(P)
    df, _ = fs.find(P, bars, states, ix)
    n = len(bars["M5"])
    year = pd.DatetimeIndex(ix["T"]).year.values
    h4s = states["H4"][0]
    jh4, jd = ix["H4"], ix["D"]
    period = np.r_[0, np.cumsum(h4s[1:] != h4s[:-1])]
    out = []
    for S in [fs.Side(bars, s, P, states) for s in (1, -1)]:
        for stream in ("big", "small"):
            W = fs.Walker(S, ix, __import__("collections").Counter(), [], stream)
            W.trace = []
            RUN(W)
            valid = (jh4 >= 0) & (jd >= 0) & np.isfinite(S.M5_atr)
            flag = {k: np.zeros(n, bool) for k in ("open", "wave", "fib", "inband", "srch", "pat", "brk")}
            events = {"all": set(), "fib": set()}
            c = S.M5_c
            for t, gate, wave, fib_at, start_from, np_, nb_, new in W.trace:
                if gate is None:
                    flag["open"][t] = True
                    if wave:
                        flag["wave"][t] = True
                        flag["fib"][t] = fib_at is not None
                        flag["inband"][t] = wave["l618"] <= c[t] <= wave["l50"]
                        flag["srch"][t] = start_from is not None
                        flag["pat"][t] = np_ + nb_ > 0
                        flag["brk"][t] = nb_ > 0
                        events["all"].update(new)
                        if fib_at is not None:
                            events["fib"].update(new)
            direction = valid & (S.state["H4"][np.maximum(jh4, 0)] == "up")
            d = df[(df.stream == stream) & (df.side == S.side)]
            for chain, key in (("帯まで下げた(戻した)を必須", "fib"), ("今のコードの道(帯か転換の線)", "srch")):
                m = [("0 5分足の全部", valid), ("1 4時間足がその向き", direction), ("2 日足が逆でない", flag["open"])]
                m.append(("3 大きい波がある(78.6%を越えていない)", m[-1][1] & flag["wave"]))
                m.append((f"4 {'帯に届いた後' if key == 'fib' else '帯か転換の線に届いた後'}", m[-1][1] & flag[key]))
                if key == "fib":
                    out_extra = m[-1][1] & flag["inband"]
                    m2 = [("(参考)今の終値が帯の中", out_extra)]
                else:
                    m2 = []
                m.append(("5 型を追っている", m[-1][1] & flag["pat"]))
                m.append(("6 ネックを抜けた型がある", m[-1][1] & flag["brk"]))
                rows = d if key == "srch" else d[d.reason_fib]
                seq = [(name, mask, None) for name, mask in m + m2]
                x = rows
                for name, cond in (("7 入るか決める足", lambda x: x.decision_i >= 0),
                                   ("8 根拠が2つ以上", lambda x: x.reason_count >= 2),
                                   ("9 確認の足が大きい(戻りはそのまま)", lambda x: ~x.skip.str.contains("確認足")),
                                   ("10 急な値動きの後でない", lambda x: ~x.crisis),
                                   ("11 158円より上の買いでない", lambda x: ~x.intervention),
                                   ("12 上の足の壁が近くない", lambda x: ~x.wall),
                                   ("13 利確が損切り幅の2倍以上 = 入る", lambda x: x.enter)):
                    x = x[cond(x)]
                    mask = np.zeros(n, bool)
                    mask[x.decision_i.values.astype(int)] = True
                    seq.append((name, mask, len(x)))
                for name, mask, nrows in seq:
                    r = dict(band=band, stream=stream, side=S.side, chain=chain, step=name,
                             m5_bars=int(mask.sum()) if nrows is None else int(nrows),
                             episodes=runs(mask), h4_periods=len(np.unique(period[jh4[mask]])),
                             **{f"bars_{y}": int((mask & (year == int(y))).sum()) for y in YEARS})
                    if name.startswith("6"):
                        r["neck_breaks"] = len(events["all" if key == "srch" else "fib"])
                    out.append(r)
            if band == "50-61.8" and stream == "big":
                gapa = d.neck_gap_pips
                nk = S.sign * d.neck_at_break
                l50, l618 = S.sign * d.fib_50, S.sign * d.fib_618
                print(S.side, "decisions", len(d), "fib arrived", int(d.reason_fib.sum()),
                      "neck in band", int((d.reason_fib & (gapa == 0)).sum()),
                      "neck shallower than band", int((d.reason_fib & (nk > l50)).sum()),
                      "neck deeper than band", int((d.reason_fib & (nk < l618)).sum()),
                      "flip line arrived", int(d.flip_arrived.sum()), "combos", d.combo.value_counts().to_dict(),
                      "retrace_pct median", float(d.retrace_pct.median()),
                      "intervention", int(d.intervention.sum()))
    return out


def funnel():
    with Pool(3) as p:
        res = p.map(funnel_one, [("50-61.8", .5, .618), ("38.2-61.8", .382, .618), ("どの深さでも", 0.0, .786)])
    t = pd.DataFrame([r for x in res for r in x])
    t["neck_breaks"] = t["neck_breaks"].astype("Int64")
    # 点検で足した: 渡したファイルと同じ日本語の見出しで書く(前は手で直してあり、走らせ直すと見出しが変わった)
    ja = t.replace({"band": {"50-61.8": "50〜61.8%(今)", "38.2-61.8": "38.2〜61.8%"},
                    "stream": {"big": "大きい波", "small": "小さい波"}, "side": {"long": "買い", "short": "売り"}})
    ja = ja.rename(columns=dict(band="帯", stream="波", side="売買", chain="数え方", step="段(上の段を通った物だけ)",
                                m5_bars="5分足の本数(7段目から下は判断の件数)", episodes="ひと続きの回数",
                                h4_periods="4時間足の向きの区間の数", bars_2022="本数2022", bars_2023="本数2023",
                                bars_2024="本数2024", bars_2025="本数2025前半", neck_breaks="ネックを抜けた型の数"))
    ja.to_csv(OUT / "nobuy_funnel.csv", index=False, encoding="utf-8-sig")
    x = t[(t.stream == "big")]
    for (b, ch), g in x.groupby(["band", "chain"], sort=False):
        print("==", b, ch)
        print(g.pivot_table(index="step", columns="side", values=["m5_bars", "episodes", "h4_periods", "neck_breaks"],
                            sort=False, aggfunc="first").to_string())


# ---- 波の形(4時間足だけ)。深さは「端の後の一番深い所」。売買の線は使わない
def waves():
    P = params()
    bars, states, ix = fs.prepare(P)
    H = bars["H4"]
    st, snaps, ext, _ = push_states(H, P.k_h4)
    starts = np.r_[0, np.nonzero(st[1:] != st[:-1])[0] + 1, len(st)]
    for side, dr, ja in SIDES:
        d = H if side == "long" else mirror(H)
        h, l, c = d.h.values, d.l.values, d.c.values
        kind = "L" if side == "long" else "H"
        rows, per = [], []
        for a0, b0 in zip(starts[:-1], starts[1:]):
            if st[a0] != dr:
                continue
            recs = []
            for j in range(a0, b0):
                e = int(ext[j])
                a = max(0, e - P.lookback + 1)
                i0 = a + int(np.argmin(l[a:e + 1]))
                rng = h[e] - l[i0]
                if rng <= 0:
                    continue
                low = l[e + 1:j + 1].min() if j > e else h[e]
                lowc = c[e + 1:j + 1].min() if j > e else h[e]
                p = next((x[1] for x in reversed(snaps[j]) if x[0] == kind and x[1] < e), None)
                push = np.nan if p is None else (h[e] - l[p]) / rng
                recs.append(dict(j=j, depth=(h[e] - low) / rng, cdepth=(h[e] - lowc) / rng, push=push,
                                 size=rng, age=e - i0, edge=(i0 - a) <= 5, i0=i0))
            if not recs:
                continue
            r = pd.DataFrame(recs)
            rows.append(r)
            # この向きが始まる前の、反対向きの一番端(この流れ自体の出発点)
            turn = int(ext[a0 - 1]) if a0 > 0 and st[a0 - 1] not in (dr, "unknown") else None
            # 向きが変わった足(次の区間の最初の足)での深さ
            flipd = np.nan
            if b0 < len(st):
                e = int(ext[b0 - 1])
                i0 = int(r.i0.iloc[-1])
                flipd = (h[e] - c[b0]) / (h[e] - l[i0])
            per.append(dict(start=str(H.t.iloc[a0])[:10], bars=b0 - a0, max_depth=r.depth.max(), max_cdepth=r.cdepth.max(),
                            push_at_end=r.push.iloc[-1], flip_close_depth=flipd,
                            older=None if turn is None else bool(r.i0.iloc[-1] < turn)))
        r, q = pd.concat(rows), pd.DataFrame(per)
        print(f"== {ja}: 4時間足でその向きの区間 {len(q)} 個、4時間足 {len(r)} 本")
        for x in (.382, .5, .618):
            print(f" 向きが続く間に {x:.1%} まで戻った区間(ヒゲ) {int((q.max_depth >= x).sum())} / 終値 {int((q.max_cdepth >= x).sum())}"
                  f"; 本数 {int((r.depth >= x).sum())}"
                  f"; 押し安値(戻り高値)が {x:.1%} より浅い所にある本数 {int((r.push < x).sum())}/{int(r.push.notna().sum())}")
        print(" 区間ごとの一番深い戻り(中央)", round(q.max_depth.median(), 3), " 押し安値の深さ(本数の中央)", round(r.push.median(), 3),
              " 向きが変わった足の終値の深さ(中央)", round(q.flip_close_depth.median(), 3),
              " 変わった時に50%より浅い", int((q.flip_close_depth < .5).sum()), "/", int(q.flip_close_depth.notna().sum()))
        print(" 波の大きさ円(中央)", round(r["size"].median(), 2), " 始点から端まで4時間足本数(中央)", int(r.age.median()),
              " 始点が250本の端5本以内の本数", int(r.edge.sum()),
              " 始点がこの向きの出発点より古い区間", int((q.older == True).sum()), "/", int(q.older.notna().sum()))


def count(df):
    out = {}
    for s in ("big", "small"):
        for side, _, ja in SIDES:
            e = df[(df.stream == s) & (df.side == side) & df.enter]
            y = e.decision_close_utc.str[:4]
            out[f"{s}_{side}"] = [len(e)] + [int((y == k).sum()) for k in YEARS]
    return out


def mirrored_dow():
    """さかさの値段用の dow_states。1本の足が山でも谷でもある時の処理順(山が先)も、さかさに合わせて入れ替える。"""
    import common
    src = inspect.getsource(common.dow_states)
    a = "            if hi[j]:\n                changed |= push_pivot(seq, \"H\", j, h[j])\n"
    b = "            if lo[j]:\n                changed |= push_pivot(seq, \"L\", j, l[j])\n"
    assert a + b in src
    ns = dict(common.__dict__)
    exec(src.replace(a + b, b + a), ns)
    return ns["dow_states"]


def mirrored_check(same_order=False):
    """値段を全部さかさにして走らせる。コードに売り買いの偏りがなければ、さかさの買い = 元の売り。"""
    P = params(interv_block=False)
    bars, states, ix = fs.prepare(P)
    a, _ = fs.find(P, bars, states, ix)
    mb = {k: mirror(v) for k, v in bars.items()}
    import common
    orig = common.dow_states
    if same_order:
        common.dow_states = mirrored_dow()
    ms = {tf: common.dow_states(mb[tf], P.k_htf) for tf in ("H1", "D", "W")}
    st, snaps, ext, sub = push_states(mb["H4"], P.k_h4)
    common.dow_states = orig
    ms["H4"] = (st, snaps)
    mix = fs.build_index(mb)
    mix["ext"], mix["sub"] = ext, sub
    b, _ = fs.find(P, mb, ms, mix)
    print("== 処理順もさかさに合わせる" if same_order else "== そのまま")
    other = {"long": "short", "short": "long"}
    for label, col in (("判断の足", None), ("入る場面", "enter")):
        x = a if col is None else a[a.enter]
        y = b if col is None else b[b.enter]
        ka = set(zip(x.stream, x.side, x.decision_i, x.entry_kind, x.reason_count))
        kb = set(zip(y.stream, y.side.map(other), y.decision_i, y.entry_kind, y.reason_count))
        print(label, "元", len(ka), "さかさ", len(kb), "違い", len(ka ^ kb))


# ---- 直し方の候補ごとの数
def ix_flip_start(bars, states, ix):
    """大きい波の始点 = 今の向きが始まった所(直前の反対向きの一番端)。"""
    st, ext = states["H4"][0], ix["ext"]
    start, cur = np.full(len(st), -1), -1
    for j in range(1, len(st)):
        if st[j] != st[j - 1]:
            cur = ext[j - 1] if st[j - 1] != "unknown" else -1
        start[j] = cur
    return {**ix, "sub": start}


def daily_direction(P, bars, states, ix):
    """向きを日足で決める(4時間足と同じ押し安値の決まりを日足に当てる)。端はその向きが始まってからの4時間足の一番端。"""
    D, H = bars["D"], bars["H4"]
    dst, dsn = push_states(D, P.k_htf)[:2]
    jd = np.searchsorted(D.end.values, H.end.values, side="right") - 1
    st = np.where(jd >= 0, dst[np.maximum(jd, 0)], "unknown")
    h, l = H.h.values, H.l.values
    ext, last, e = np.full(len(H), -1), 0, -1
    for j in range(len(H)):
        if st[j] == "unknown":
            continue
        up = st[j] == "up"
        if j == 0 or st[j] != st[j - 1]:
            o = last + int(np.argmin(l[last:j + 1]) if up else np.argmax(h[last:j + 1]))
            e = o + int(np.argmax(h[o:j + 1]) if up else np.argmin(l[o:j + 1]))
            last = e
        elif (up and h[j] > h[e]) or (not up and l[j] < l[e]):
            e = last = j
        ext[j] = e
    snaps4 = states["H4"][1]
    return {**states, "H4": (st, snaps4), "D": (dst, dsn)}, {**ix, "ext": ext}


FIXES = [
    # 名前, 出どころ, 切り替え, 作り替え, 数える波
    ("今(AIが足した決まりを外した形)", "-", {}, None),
    ("帯を38.2〜61.8%にする", "資料(38.2%は1/3の量で買う話。所有者は未回答)", {"fib_lo": .382}, None),
    ("帯をなくす(どの深さの下げでもよい)", "AIの案", {"fib_lo": 0.0, "fib_hi": .786}, None),
    ("重なりは帯の外10pipsまで", "所有者「帯の少し外でもよい」(幅10はAI)", {"gap_pips": 10.0}, None),
    ("資料が望ましい・理想と書く3つを必須にしない", "資料の言葉の読み方(必須にしたのはAI)", SOFT, None),
    ("38.2%まで+3つを必須にしない", "資料(読み方はAI)", {"fib_lo": .382, **SOFT}, None),
    ("波の始点を、今の4時間足の向きが始まった安値(高値)にする", "AIの案(所有者の「流れの始点」の別の読み)", {}, "start"),
    ("同上+帯38.2〜61.8%", "AIの案+資料", {"fib_lo": .382}, "start"),
    ("向きを日足で決め、4時間足の下げを押し目と見る", "AIの案(M166の決め方を日足に移す)", {}, "daily"),
    ("同上+帯38.2〜61.8%", "AIの案+資料", {"fib_lo": .382}, "daily"),
    ("大きい波の始点を探す本数を120本にする", "AIの数字(250本もAI)", {"lookback": 120}, None),
    ("大きい波の始点を探す本数を500本にする", "AIの数字(250本もAI)", {"lookback": 500}, None),
    ("参考: 158円より上の買い禁止を外す(直しではない)", "資料の決まりを外す", {"interv_block": False}, None),
]


def fix_one(i):
    name, src, over, kind = FIXES[i]
    P = params(**over)
    bars, states, ix = fs.prepare(P)
    if kind == "daily":
        states, ix = daily_direction(P, bars, states, ix)
    if kind == "start":
        df, _ = fs.find(P, bars, states, ix_flip_start(bars, states, ix), streams=("small",))
        df["stream"] = "big"
    else:
        df, _ = fs.find(P, bars, states, ix)
    c = count(df)
    if kind == "start":
        c = {k: v for k, v in c.items() if k.startswith("big")}
    return dict(name=name, source=src, counts=c)


def fixes():
    with Pool(4) as p:
        res = p.map(fix_one, range(len(FIXES)), chunksize=1)
    (OUT / "nobuy_fixes.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in res:
        print(r["name"], json.dumps(r["counts"]))


if __name__ == "__main__":
    {"funnel": funnel, "waves": waves, "mirror": lambda: (mirrored_check(), mirrored_check(True)), "fixes": fixes}[sys.argv[1]]()
