"""実験。観測専用 / READY通知不可 / 売買未使用。
deep60 の絵(入る所だけ。右端 = 判断の足)。出方は一切呼ばない。  python -B look_d.py 始め 終わり(絵の番号)
絞り(A28):pull_depth > 0.50 かつ bars_since_extreme > 22。
選び方(固定):終値の形でそろう合図から、overlaps_prev=○・A23 の見送り・今まで描いた S/X/L(look48)/N(n60)を除き、
時刻順に N 件おき(N//2 番目から 60 件)。n60 と同じ除き方。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image                                           # noqa: E402
from draw import OUT, draw, sheet, pick                         # noqa: E402
from look import signals, pick_x                                # noqa: E402
from look_n import strip                                        # noqa: E402
from conditions import Context                                  # noqa: E402
from signals import TABLES, load, indicators, write, pd, np     # noqa: E402

JST = pd.Timedelta(hours=9)


def read(name):
    return pd.read_csv(TABLES / name, comment="#")


def small(path):
    """色を減らして小さくする(1枚 300KB 以下)。一覧の絵は幅 1600・16 色。"""
    im = Image.open(path).convert("RGB")
    sheet_ = path.name.startswith("contact")
    if sheet_:
        im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    for colors in ((16, 8) if sheet_ else (128, 64, 32)):
        im.convert("P", palette=Image.ADAPTIVE, colors=colors, dither=Image.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            return
    raise AssertionError(f"{path.name} が 300KB を超える")


def select():
    s = signals()
    extra = read("signals_3.csv")[["id", "pull_depth", "bars_since_extreme"]]
    s = s.merge(extra, on="id", validate="1:1")
    close = s[s.break_by == "close"]
    deep = close[(close.pull_depth > .50) & (close.bars_since_extreme > 22)]
    used = {r.id for r in pick(s)} | {r.id for r in pick_x(s)} | set(read("look_set.csv").id) | set(read("look_set_n.csv").id)
    entry = deep[(deep.overlaps_prev == "×") & (deep.target1_pips > 1e-6)]
    p = entry[~entry.id.isin(used)].reset_index(drop=True)
    step = len(p) // 60
    chosen = [p.iloc[step // 2 + j * step] for j in range(60)]
    return close, deep, entry, used, p, step, chosen


def frequency(d, close, deep, entry):
    jst = d.t[d.t >= pd.Timestamp("2022-09-01")] + JST
    h = jst.dt.hour
    bars = dict(all=len(jst), tokyo=int(((h >= 9) & (h < 17)).sum()), london=int(((h >= 16) | (h < 1)).sum()),
                ny=int(((h >= 21) | (h < 6)).sum()))
    bars["時間外"] = int(((h >= 6) & (h < 9)).sum())
    rows = []
    for name, s in (("全部の合図(close)", close), ("そろう合図", deep), ("そろう合図のうち 10本以内でない・A23でない", entry)):
        groups = [("all", "all", s, "all"), ("side", "buy", s[s.side == "buy"], "all"), ("side", "sell", s[s.side == "sell"], "all")]
        groups += [("session", k, s[s[k]], k) for k in ("tokyo", "london", "ny")]
        groups += [("session", "時間外", s[s.session == "時間外"], "時間外")]
        for gt, g, sub, key in groups:
            rows.append(dict(set=name, group_type=gt, group=g, signals=len(sub), market_bars=bars[key],
                             per_day_1440bars=len(sub) / bars[key] * 1440, per_4h=len(sub) / bars[key] * 240))
    return pd.DataFrame(rows)


def main(first, last):
    close, deep, entry, used, p, step, chosen = select()
    d = load()
    x = indicators(d)
    ctx = Context(d)
    index = pd.Series(np.arange(len(d)), index=d.t)
    freq = frequency(d, close, deep, entry)
    write(freq, "deep_frequency.csv")
    table = []
    for n, r in enumerate(chosen, 1):
        name = f"D{n:02d}"
        k = int(index[pd.Timestamp(r.trigger_utc)])
        v = ctx.columns(k, r.side, r.stop_pips, r.u2, r.l2, r.spread_pips)
        assert v["pull_depth"] > .50 and v["bars_since_extreme"] > 22, name
        table.append(dict(picture=name, id=r.id, side=r.side, trigger_utc=r.trigger_utc, trigger_jst=r.trigger_jst,
                          **v, N=step, offset=step // 2, pool=len(p)))
        if not first <= n <= last:
            continue
        sg = 1 if r.side == "buy" else -1
        hi, lo = (d.h.values, d.l.values) if sg > 0 else (d.l.values, d.h.values)
        iH = k - v["bars_since_extreme"]
        iL0 = iH - 60 + int(np.argmin(sg * lo[iH - 60:iH]))
        iP = iH + 1 + int(np.argmin(sg * lo[iH + 1:k + 1]))
        marks = [(iH, hi[iH], "H", sg > 0), (iL0, lo[iL0], "L0", sg < 0), (iP, lo[iP], "押しの先" if sg > 0 else "戻りの先", sg < 0)]
        assert draw(d, x, r, k, name, marks=marks), name
        top = Image.open(OUT / f"{name}.png").convert("RGB")
        bottom = strip(ctx, k, r, v, "記録の列(上の 2 つ pull_depth・bars が絞り A28)")
        im = Image.new("RGB", (1920, top.height + bottom.height), "white")
        im.paste(top, (0, 0))
        im.paste(bottom, (0, top.height))
        im.save(OUT / f"{name}.png")
        small(OUT / f"{name}.png")
    write(pd.DataFrame(table), "look_set_d.csv")
    for j in range(10):
        names = [f"D{i:02d}" for i in range(j * 6 + 1, j * 6 + 7)]
        if first <= j * 6 + 6 and j * 6 + 6 <= last:
            sheet(names, f"contact_d_{j + 1:02d}", h=round(900 * (1080 + 520) / 1920))
            small(OUT / f"contact_d_{j + 1:02d}.png")
    print("close", len(close), "deep", len(deep), "deep entry", len(entry), "pool", len(p), "N", step, "used", len(used))
    print(freq.round(2).to_string(index=False))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
