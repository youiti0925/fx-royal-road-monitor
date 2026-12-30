"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 8 回(PLAN_R8.md の順番 1〜3)。2022-09-01〜2023-02-28(第 7 回と同じ 190 回。2 年には広げない)。勝ち負け・入った後の値動きは計算も表示もしない。
直しは 4 つだけ(B46〜B48)。第 7 回の答え(B45)は列 *_b45 に残す。
  python -B r8.py items | cut 開始 終了 | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7                                                                    # noqa: E402
from signals import TABLES, HERE, load, context, attach, gap_starts, write, np, pd   # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "bb_playbook_r8"
FOUR = ("P14", "P04", "P17", "P13")
FIXED = ("P02", "P04", "P09", "P10", "P18")
yn = r7.yn


def p02_range(x, k):
    """直近 21 本の中心線の(最大-最小)÷今のバンド幅が 0.1 以下か(B40 の数字)。"""
    w = x["sma"][k - 20:k + 1]
    return bool((w.max() - w.min()) / (4 * x["sd"][k]) <= 0.1)


def p09(b, x, sg, d):
    """-> (○か, B45 の答え, 直前の足の幅÷拡散の足の幅, どれか 1 本より縮んでいないか)"""
    c, m, sd = sg * b.c.values, sg * x["sma"], x["sd"]
    trend = x["exp_up"] if sg > 0 else x["exp_down"]
    last = int(np.flatnonzero(c[:d] > m[:d])[-1])                            # 直前の足:①より前(B46)
    good = [j for j in range(d - 21, last + 1) if trend[j] and c[j] - m[j] >= sd[j]]
    if not good:
        return False, False, np.nan, False
    ratio = sd[last] / sd[good[-1]]
    return bool(ratio >= 1), True, float(ratio), bool(sd[last] >= min(sd[j] for j in good))


def p10(b, x, sg, d):
    """-> (○か, ①までの 5 本以内の最大の動き(動き始めの足の σ), ①の終値だけで見た時の ○)"""
    c, sd = sg * b.c.values, x["sd"]
    lo = b.l.values if sg > 0 else -b.h.values
    m = sg * x["sma"]
    near = any(lo[i] <= m[i] - 2.8 * sd[i] for i in range(d - 42, d + 1))
    move = max((c[i] - c[j]) / sd[i] for i in range(d - 5, d) for j in range(i + 1, d + 1))
    at_dip = max((c[i] - c[d]) / sd[i] for i in range(d - 5, d))
    return bool(near and move >= 2), float(move), bool(near and at_dip >= 2)


def items(s, b, x):
    t = r7.items(s, b, x)                                                    # B45 の答え
    for p in FIXED:
        t[f"{p}_b45"] = t[p]
    extra = []
    for i, r in enumerate(s.itertuples()):
        k, sg, t1 = int(r.k), 1 if r.side == "buy" else -1, r.tactic == "T1"
        opp = x["exp_down"][k] if sg > 0 else x["exp_up"][k]
        q = dict(p09_width_ratio=np.nan, p09_any="", p10_move_sigma=np.nan, p10_at_dip="")
        if t1:
            t.at[i, "P02"] = yn(p02_range(x, k))
        else:
            ok9, _, q["p09_width_ratio"], any9 = p09(b, x, sg, int(r.dip_i))
            ok10, q["p10_move_sigma"], dip10 = p10(b, x, sg, int(r.dip_i))
            t.at[i, "P09"], t.at[i, "P10"] = yn(ok9), yn(ok10)
            t.at[i, "P04"] = yn(ok9 and not opp)
            q.update(p09_any=yn(any9 and not opp), p10_at_dip=yn(dip10))
        t.at[i, "P18"] = yn(all(t.at[i, p] == "○" for p in FOUR))
        reg = x["regime"][k]                                                 # B44 の P04(1 回目の第 7 回)
        same = "up" if sg > 0 else "down"
        old = reg == "squeeze" if t1 else (not opp and reg == same)
        q["enter_b44"] = yn(old and all(t.at[i, p] == "○" for p in ("P14", "P17", "P13")))
        extra.append(q)
    t = pd.concat([t, pd.DataFrame(extra, index=t.index)], axis=1)
    t["enter"], t["enter_b45"] = t.P18, t.P18_b45
    return t


def gap_kind(m1_t, entry):
    i = int(np.searchsorted(m1_t, np.datetime64(entry), side="right")) - 1
    lo = max(0, i - 70)
    seg = m1_t[lo:i + 1]
    j = np.flatnonzero(np.diff(seg) >= np.timedelta64(60, "m"))
    if not len(j):
        return ""
    a, z = pd.Timestamp(seg[j[-1]]), pd.Timestamp(seg[j[-1] + 1])
    if z - a >= pd.Timedelta(hours=1) and pd.Timestamp(entry) - z < pd.Timedelta(minutes=60):
        if (a.month == 12 and a.day >= 22) or (a.month == 1 and a.day <= 3):
            return "年末年始の後"
        return "週明けの窓の後" if a.dayofweek >= 4 else "その他の空きの後"
    return ""


def make_items():
    s, m1 = r7.base(), load()
    b, _, x, _, _ = context(m1, "M5H1")
    t = items(s, b, x)
    mt = m1.t.values
    t["gap_kind"] = [gap_kind(mt, e) for e in s.entry_utc]
    t["after_gap"] = s.after_gap
    t["entry"], t["stop"], t["target_2sigma"], t["entry_utc"] = s.entry, s.stop, s.target_2sigma, s.entry_utc
    write(t, "items_r8.csv")
    z = t[t.enter == "○"]
    print("合図", len(t), t.groupby("tactic").size().to_dict(), "空きの後", t.gap_kind[t.gap_kind != ""].value_counts().to_dict())
    print("入る", len(z), z.groupby(["tactic", "side"]).size().to_dict(), "B45 なら", int((t.enter_b45 == "○").sum()), "B44 なら", int((t.enter_b44 == "○").sum()))
    print("月ごと", z.signal_utc.dt.strftime("%y-%m").value_counts().sort_index().to_dict())
    print("入る回の印", z.gap_kind[z.gap_kind != ""].value_counts().to_dict(), "発表±60分", int(s.set_index("id").loc[z.id].release_60m.eq("○").sum()))
    alt_any = t.P14.eq("○") & t.P17.eq("○") & t.P13.eq("○") & np.where(t.tactic == "T1", t.P04.eq("○"), t.p09_any.eq("○"))
    print("P09 を「どれか 1 本より」にすると入る", int(alt_any.sum()))
    print("P10 ○", int((t.P10 == "○").sum()), "①の終値だけで見ると", int((t.p10_at_dip == "○").sum()))
    old = pd.read_csv(TABLES / "items_r7.csv", comment="#")
    assert (old.id == t.id).all()
    print("第 7 回から答えが変わった数", {p: int((old[p] != t[p]).sum()) for p in r7.P if (old[p] != t[p]).any()},
          "残した列が第 7 回と違う", sum(int((t[f"{p}_b45"] != old[p]).sum()) for p in FIXED))
    print({p: t[p].value_counts().to_dict() for p in FIXED})


def read_tables():
    t = pd.read_csv(TABLES / "items_r8.csv", comment="#", parse_dates=["signal_utc", "signal_jst", "entry_utc"])
    return r7.base(), t


def cut(lo, hi):
    """合図の足が閉じた所(+入る足の最初の 1 分の始値)でデータを切って作り直し、答えと値段が同じか。"""
    s, ref = read_tables()
    m1 = load()
    gaps, mt = gap_starts(m1), m1.t.values
    keys = r7.P + [f"{p}_b45" for p in FIXED] + ["enter", "enter_b45", "enter_b44", "p09_width_ratio", "p10_move_sigma", "centre_range", "stop_pips", "rr_2sigma"]
    bad, done = [], 0
    for r, o in zip(s.iloc[lo:hi].itertuples(), ref.iloc[lo:hi].itertuples()):
        i0 = int(np.searchsorted(mt, np.datetime64(r.signal_utc - pd.Timedelta(days=15))))
        i1 = int(np.searchsorted(mt, np.datetime64(r.entry_utc + pd.Timedelta(minutes=5))))
        part = m1.iloc[i0:i1]
        part = part.drop(part.index[part.t >= r.entry_utc][1:]).reset_index(drop=True)
        b, _, x, _, rows = context(part, "M5H1")
        got = [g for g in rows if g["signal_utc"] == r.signal_utc and g["tactic"] == r.tactic and g["side"] == r.side]
        done += 1
        if not got:
            bad.append((r.id, "合図が出ない"))
            continue
        a = attach(b, got, gaps[gaps <= np.datetime64(r.entry_utc)], "M5H1")
        a["id"] = r.id
        new = items(a, b, x).iloc[0]
        diff = [c for c in keys if not (new[c] == getattr(o, c) if isinstance(new[c], str) else
                                        (pd.isna(new[c]) and pd.isna(getattr(o, c))) or abs(new[c] - getattr(o, c)) < 1e-4)]
        if gap_kind(part.t.values, r.entry_utc) != (o.gap_kind if isinstance(o.gap_kind, str) else ""):
            diff.append("gap_kind")
        if diff:
            bad.append((r.id, diff))
    print("後を切った点検", lo, "〜", lo + done, "/", len(s), "違う", len(bad), bad[:8])


def entries():
    s, t = read_tables()
    z = t[t.enter == "○"].sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)
    return s, z.assign(picture=[f"R8_{i + 1:03d}" for i in range(len(z))])


def top(it):
    names = (("P14", "① 60分足が逆でない"), ("P04", "② バンドの形が入り方と合う"), ("P17", "③ 利確が損切りの2倍以上"), ("P13", "④ 足の色が変わった"))
    return [("4つの確認", it["enter"])] + [(f"{n}  {it[p]}", it[p]) for p, n in names]


def extra_fn(p, it, old):
    if p == "P02" and it["tactic"] == "T1":
        return f" 中心線の動き{it['centre_range']:.2f}"
    if p == "P04":
        return ""
    if it["tactic"] == "T2" and p == "P09":
        return f"{old} 直前の幅{it['p09_width_ratio']:.2f}倍"
    if it["tactic"] == "T2" and p == "P10":
        return f" 5本以内に{it['p10_move_sigma']:.1f}σ"
    return old


def draw():
    s, z = entries()
    m1 = load()
    ctx = context(m1, "M5H1")
    r7.draw_all(z, s, ctx, OUT, top, extra_fn)


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    {"items": make_items, "cut": cut, "draw": draw}[mode](*map(int, args))
