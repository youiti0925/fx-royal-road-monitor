"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 79 回(PREREG_r79_confirm.md):r21→r22→r30→r31→r33→r35→r53→r59→r61→r68→r73(T=30)→r74_state の
今のプログラムを、読む期間と書き先だけ差し替えて動かす。合計・勝率は出さない。元のファイルは書き換えない。
  python -B r79_build.py <check|new> <A|B|C|D|save>
  new    : 2024-02-01〜2026-12-18(本番)
  check  : 2022-02-11〜2024-01-31 を 1 分足から作り直し(fxcm_m1_old は開かないので日足の助走は 2022-01-01 から)
  save   : new の表に gap の列を付けて tables/r79_*.csv に書く
期間のほかに差し替えた所(どれも決まりの数字ではない):
  1. 回数の点検の行 assert len(...) == 290 / 99 / 152 を消す。  2. r21 の fxcm_m1_old の読み込みを空の表にする(それに合わせ、最初の日足を捨てない)。
  3. r30 の入力 r22_check_by_designer.csv は r22_stops の同じ列から作る(元の点検役は伏せた絵の答えが要る)。
  4. r68 の第 67 回との突き合わせは空の表にする。  5. r73 は T=30 だけ。"""
import contextlib
import sys
import time
import types
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

REAL = CODE.parent / "tables"
DATA = CODE.parents[2] / "data" / "ohlc" / "fxcm_m1"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/r79w")
MODE, STAGE = sys.argv[1], sys.argv[2]
sys.argv = sys.argv[:1]                                     # 元のプログラムの main に引数を渡さない
assert MODE in ("new", "check")
START, END = ((pd.Timestamp("2024-02-01"), pd.Timestamp("2026-12-19")) if MODE == "new"
              else (pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")))
TMP = WORK / MODE
TMP.mkdir(parents=True, exist_ok=True)
KEYS = ["row", "N", "attempt", "side", "entry_utc"]
# データの穴(穴の前の最後の足, 穴の後の最初の足)。年末は 2025-12-25 と 2026-01-01 の前後
HOLES = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in (
    ("2024-08-23 20:59", "2024-09-01 21:33"), ("2024-12-13 21:58", "2025-01-12 22:36"),
    ("2025-06-20 20:58", "2025-06-27 18:09"), ("2025-07-11 20:58", "2025-07-27 21:03"),
    ("2025-12-24 19:01", "2025-12-26 06:31"), ("2025-12-31 19:02", "2026-01-02 06:31"),
    ("2026-05-01 20:58", "2026-08-09 21:03"))]


def raw():
    """2022 年から END より前の 1 分足。END 以降の行は読んだ直後に捨てる。"""
    cache = WORK / f"m1_{END:%Y%m%d}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    parts = []
    for y in range(2022, (END - pd.Timedelta(minutes=1)).year + 1):
        x = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz")
        x["DateTime"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(x[x.DateTime < END])
    m = pd.concat(parts).sort_values("DateTime").reset_index(drop=True)
    assert not m.DateTime.duplicated().any()
    m["t"] = m.DateTime
    m.to_pickle(cache)
    return m


def patched(name, *pairs):
    """今のプログラムを、指定の行だけ差し替えて読み込む(1 か所ずつだけ当たることを確かめる)。"""
    path = CODE / f"{name}.py"
    src = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert src.count(old) == 1, (name, old)
        src = src.replace(old, new)
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    exec(compile(src, str(path), "exec"), mod.__dict__)
    return mod


def quiet(fn):
    """元のプログラムの画面の出力(出口の内訳など)は見ないで捨てる記録に回す。"""
    with open(TMP / "stage_stdout.log", "a", encoding="utf-8") as fh, contextlib.redirect_stdout(fh):
        fn()


def log(s):
    with open(WORK / "progress.log", "a", encoding="utf-8") as fh:
        fh.write(f"{MODE} {s}\n")
    print(s)


def stage_a():
    import signals
    import r18_follow2y as r18
    signals.TABLES = TMP
    r18.LONG_START, r18.LONG_END = START, END
    r18.read_long = lambda: (lambda m: m[(m.t >= r18.LONG_WARM) & (m.t < END)].drop(columns="DateTime")
                             .rename(columns=r18.COLS).reset_index(drop=True))(raw())
    old_read = ('    old = pd.read_csv(DATA.parent / "fxcm_m1_old" / "USDJPY_m1_2021.csv.gz")\n'
                '    old["t"] = pd.to_datetime(old.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")\n'
                '    old = old[old.t >= OLD_FROM].sort_values("t").rename(columns=r18.COLS)\n')
    # 古い年が無いので「最初の日は半端だから捨てる」もしない(捨てると最初の日の 60 分足に日足が無くて止まる)
    r21 = patched("r21_follow_daily", (old_read, "    old = m1.iloc[0:0]\n"),
                  ("d = group(f, day_key(f.t)).iloc[1:].reset_index(drop=True)",
                   "d = group(f, day_key(f.t)).reset_index(drop=True)"))
    import r22_stops as r22
    quiet(r21.table)
    r22.TABLES = TMP
    quiet(r22.table)
    s = pd.read_csv(TMP / "r22_stops.csv", comment="#")
    s[["row", "side", "entry_utc", "entry", "target_b", "s4", "pips_s4"]].to_csv(TMP / "r22_check_by_designer.csv",
                                                                               index=False)
    log(f"A: r21 rows {len(pd.read_csv(TMP / 'r21_entries.csv', comment='#'))}, r22 rows {len(s)}")


def stage_b():
    m = raw()
    r30 = patched("r30_fills", ('    assert len(e) == 290 and e.row.is_unique and set(e.side) == {"buy", "sell"}\n',
                                "    assert e.row.is_unique\n"))
    r30.TABLES, r30.CUT = TMP, END
    r30.load_m1 = lambda: m.drop(columns="t")
    quiet(r30.main)
    r31 = patched("r31_reentry", ('    assert len(e) == 290 and e.row.is_unique and set(e.side) == {"buy", "sell"}\n',
                                  "    assert e.row.is_unique\n"))
    quiet(r31.main)
    r33 = patched("r33_late", ('    assert len(e) == 290 and e.row.is_unique and set(e.side) == {"buy", "sell"}\n',
                               "    assert e.row.is_unique\n"))
    quiet(r33.main)
    import r35_late as r35
    quiet(r35.main)
    r53 = patched("r53_stops", ("    assert len(s) == 99, len(s)\n", ""),
                  ('"data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"', '"NOT_USED"'))
    r53.TAB, r53.CUT = TMP, END
    r53.load = lambda: m.drop(columns="DateTime").copy()
    quiet(r53.main)
    r59 = patched("r59_entries", ("    assert len(s) == 99, len(s)\n", ""))
    r59.TAB = TMP
    quiet(r59.main)
    import r61_path as r61
    r61.TAB = TMP
    quiet(r61.main)
    log(f"B: r53 rows {len(pd.read_csv(TMP / 'r53_stops.csv', comment='#'))}, r61 lines "
        f"{len(pd.read_csv(TMP / 'r61_path.csv', comment='#'))}")


def context():
    import r53_stops as r53
    r53.CUT = END
    r53.load = lambda: raw().drop(columns="DateTime").copy()
    import r67_protect as r67
    r67.load = r53.load
    return r67


def stage_c():
    context()
    import r68_all as r68
    r68.TAB = TMP
    pd.DataFrame(columns=["row", "N", "attempt", "sma_out_utc", "sma_out_price"]).to_csv(TMP / "r67_protect.csv",
                                                                                      index=False)
    quiet(r68.main)
    log(f"C: r68 rows {len(pd.read_csv(TMP / 'r68_all.csv', comment='#'))}")


def stage_d():
    r67 = context()
    r73 = patched("r73_reentry", ("    assert len(d) == 152 and d.signal_utc.notna().all()\n",
                                  "    assert d.signal_utc.notna().all()\n"),
                  ('    assert c.T[-1] < np.datetime64("2024-02-01")\n', ""))
    r73.TAB, r73.TS, r73.LOG = TMP, (30,), TMP / "r73.log"
    quiet(r73.main)
    import r74_state as r74
    c = r67.Ctx()
    h4 = {}
    for sg in (1, -1):                                        # r74_state.main と同じ 3 行
        f = c.px[sg].resample("4h").agg(dict(o="first", h="max", l="min", c="last")).dropna()
        f["sma"] = f.c.rolling(20).mean()
        h4[sg] = f
    d = pd.read_csv(TMP / "r68_all.csv", comment="#", usecols=r74.K.USE + ["out_utc", "out_price", "reason"])
    d["t"] = pd.to_datetime(d.entry_utc)
    out = pd.DataFrame([r74.one(c, h4, q) for q in d.itertuples(index=False)])
    with open(TMP / "r74_state.csv", "w", encoding="utf-8") as fh:
        fh.write(r74.NOTE)
        out.to_csv(fh, index=False)
    log(f"D: r73 legs {len(pd.read_csv(TMP / 'r73_reentry.csv', comment='#'))}, state rows {len(out)}")


def gap(a, b):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    return "○" if any(a < hb and b >= hb or a <= ha and b > ha for ha, hb in HOLES) else ""


def notes(path):
    return "".join(x for x in open(path, encoding="utf-8") if x.startswith("#"))


def save():
    assert MODE == "new"
    head = ("# r79 (PREREG_r79_confirm.md): same code as the original, USDJPY 2024-02-01..2026-12-18 only. experiment only / "
            "not traded / AI-assumed.\n")
    s = pd.read_csv(TMP / "r53_stops.csv", comment="#")
    sig = s[["row", "N", "signal_utc"]]
    a = pd.read_csv(TMP / "r68_all.csv", comment="#").merge(sig, on=["row", "N"], how="left", validate="many_to_one")
    assert a.entry_utc.min() >= "2024-02-01"
    a["gap"] = [gap(q.signal_utc, q.out_utc) for q in a.itertuples()]
    g = pd.read_csv(TMP / "r73_reentry.csv", comment="#").merge(sig, on=["row", "N"], how="left",
                                                               validate="many_to_one")
    g["gap"] = [gap(q.signal_utc, q.leg_out_utc) for q in g.itertuples()]
    g["gap_scene"] = g.groupby(KEYS).gap.transform("max")
    st = pd.read_csv(TMP / "r74_state.csv", comment="#").merge(a[KEYS + ["signal_utc", "gap"]], on=KEYS,
                                                              validate="one_to_one")
    for name, frame, src, extra in (
            ("r79_all", a, "r68_all", "# added: signal_utc (r53), gap = ○ if [signal_utc, out_utc] spans a data hole.\n"),
            ("r79_reentry", g, "r73_reentry", "# added: signal_utc; gap = ○ if [signal_utc, this leg's leg_out_utc] spans "
             "a data hole (waiting time included); gap_scene = ○ if any leg of the entry has gap.\n"),
            ("r79_state", st, "r74_state", "# added: signal_utc, gap (as r79_all). stop_pips and hour_utc are columns here.\n"),
            ("r79_stops", s, "r53_stops", "")):
        with open(REAL / f"{name}.csv", "x" if not (REAL / f"{name}.csv").exists() else "w", encoding="utf-8") as fh:
            fh.write(head + notes(TMP / f"{src}.csv") + extra + "# holes: " + "; ".join(f"{x}..{y}" for x, y in HOLES) + "\n")
            frame.to_csv(fh, index=False)
    year = lambda f, col: f[col].astype(str).str[:4].value_counts().sort_index().to_dict()
    log(f"save: scenes(entries) {len(a)} {year(a, 'entry_utc')}, scenes by row,N {a.groupby(['row', 'N']).ngroups}; "
        f"legs {len(g)} {year(g, 'leg_entry_utc')}")
    log(f"legs by leg no {g.leg.value_counts().sort_index().to_dict()}; re-entry rr_ok {g[g.leg > 1].rr_ok.value_counts().to_dict()}")
    log(f"gap: entries {int((a.gap == '○').sum())}, legs {int((g.gap == '○').sum())}, entries with any gap leg "
        f"{g[g.gap == '○'].groupby(KEYS).ngroups}")


t0 = time.time()
{"A": stage_a, "B": stage_b, "C": stage_c, "D": stage_d, "save": save}[STAGE]()
log(f"{STAGE} {time.time() - t0:.1f}s")
