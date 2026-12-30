"""実験。観測専用 / READY通知不可 / 売買未使用。
数える前に見る 48 枚(入る所だけ。右端 = 判断の足)。出方は一切呼ばない。  python -B look.py
選び方(固定):終値の形で overlaps_prev=× を時刻順に並べ、S01-S12 と X01-X12 の 24 件を除き、N 件おき(N//2 番目から 48 件)。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw import OUT, draw, sheet, pick                        # noqa: E402
from signals import TABLES, load, indicators, write, pd, np    # noqa: E402


def signals():
    s = pd.read_csv(TABLES / "signals.csv", comment="#")
    s["news_types"] = s.news_types.fillna("")
    return s


def pool(s):
    return s[(s.break_by == "close") & (s.overlaps_prev == "×")].reset_index(drop=True)


def pick_x(s):
    """S01-S12 と重ならないように、N 件おき(N//4 番目から)。"""
    used = {r.id for r in pick(s)}
    p = pool(s)
    step = len(p) // 12
    out = []
    for j in range(12):
        i = step // 4 + j * step
        while p.id.iat[i] in used:
            i += 1
        out.append(p.iloc[i])
    return out


def main():
    s = signals()
    used = {r.id for r in pick(s)} | {r.id for r in pick_x(s)}
    p = pool(s)
    p = p[~p.id.isin(used)].reset_index(drop=True)
    step = len(p) // 48
    chosen = [p.iloc[step // 2 + j * step] for j in range(48)]
    d = load()
    x = indicators(d)
    index = pd.Series(np.arange(len(d)), index=d.t)
    names = []
    for n, r in enumerate(chosen, 1):
        name = f"L{n:02d}"
        assert draw(d, x, r, int(index[pd.Timestamp(r.trigger_utc)]), name), name
        names.append(name)
    for j in range(8):
        sheet(names[j * 6:j * 6 + 6], f"contact_l_{j + 1:02d}")
    t = pd.DataFrame([dict(picture=n, id=r.id, side=r.side, trigger_utc=r.trigger_utc, trigger_jst=r.trigger_jst,
                           N=step, pool=len(p)) for n, r in zip(names, chosen)])
    write(t, "look_set.csv")
    print("N =", step, "pool =", len(p), "drawn =", len(t), "overlap with S/X =", len(used & set(t.id)), "used =", len(used))


if __name__ == "__main__":
    main()
