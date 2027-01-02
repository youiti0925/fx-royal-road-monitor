"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 38 の 38B の材料: 主の場面を、入った後 5 分足が閉じるたびに 1 行。
その時刻までに閉じた足だけから作る。出た後の行は作らない(土台 step_ix_base の 走らせる が、持っている間だけ呼ぶ)。勝ち負け・合計は出さない。
数字と定義は全部 AI の仮。値は「入る向きが上」。W = 入る値段から損切りまでの幅。
 足の形(帯・山谷・実体)は主と同じ Bid の 5 分足。今の値段・一番の得と損は出る側(買い Bid・売り Ask)の閉じた 1 分足。
 pl 今の損益/W。best・worst 入ってからの一番の得・損/W。since_high 入った後の 5 分足が新しい高値(最初の基準は入る値段)を付けてからの本数。
 push 確定した山(左 2 本より高い・右 2 本以上)の高値 − その前の山(無ければ入った足)からの安値、/W。push_chg = push − 1 つ前の push。無い時は 0 で、*_none = 1。
 dip_dist (今 − 直近の確定した 5 分足の谷(右 2 本が閉じた・同じ値も谷))/W。to_tp (利確 − 今)/W。to_stop (今 − 損切り)/W。
 against 入った後の一番新しい逆向きの実体 ÷(それ + 入る向きの一番新しい実体)。どちらも無ければ 0.5。
 band_pos (終値 − 20 本の平均)/(2σ)。band_width 4σ/W(σ は 20 本、ddof=0)。
python3 -B step_jb_states.py run    -> tables/step_jb_states.csv.gz
確かめは check_step_jb.py。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; FOLDER = CODE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, CODE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


B = _load("jb_base", "step_ix_base.py")
PIP = .01
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
FEATS = ("pl", "best", "worst", "since_high", "push", "push_chg", "push_none", "chg_none", "dip_dist", "dip_none",
         "to_tp", "to_stop", "against", "band_pos", "band_width")


def load_df():
    got = []
    for y in (2022, 2023, 2024):
        for c in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", chunksize=100000):
            c["t"] = pd.to_datetime(c.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
            got.append(c[c.t < END])                       # 2024-02-01 以後はすぐ捨てる
    return pd.concat(got).drop_duplicates("t").sort_values("t").reset_index(drop=True)


def _mid(o, h, l, c):
    v = np.full(len(c), np.nan)
    if len(c) >= 20: v[19:] = np.lib.stride_tricks.sliding_window_view(c, 20).mean(axis=1)
    return v


def _sd(o, h, l, c):
    v = np.full(len(c), np.nan)
    if len(c) >= 20: v[19:] = np.lib.stride_tricks.sliding_window_view(c, 20).std(axis=1)
    return v


def band(v):
    return v.列("jb_mid", _mid), v.列("jb_sd", _sd)


def swing(v, s):
    """直近の確定した 5 分足の谷(売りは山)の番号。右の 2 本が閉じた物。同じ値も谷。"""
    x = v.l if s > 0 else -v.h
    for p in range(v.n - 3, 1, -1):
        if x[p] <= x[p - 2:p + 3].min(): return p
    return None


def 状態(c):
    """5 分足が閉じた時に 1 回ずつ順に呼ぶ(c.状態 に続きを持つ)。-> dict(FEATS)。"""
    s, E = c.s, c.入る値段; W = abs(E - c.場面.損切り); v = c.足(5); i = v.n - 1
    st = c.状態.get("jb")
    if st is None:
        i0 = int(np.searchsorted(v.t, c.入る時刻, "right"))            # 入った時刻を含む 5 分足
        st = c.状態["jb"] = dict(i0=i0, top=s * E, since=0, push=None, prev=None, last=i0, inb=None, agb=None)
    up = v.h if s > 0 else -v.l; low = v.l if s > 0 else -v.h
    if up[i] > st["top"] + 1e-9: st["top"], st["since"] = float(up[i]), 0
    else: st["since"] += 1
    body = s * (v.c[i] - v.o[i])
    if body > 1e-9: st["inb"] = float(body)
    elif body < -1e-9: st["agb"] = float(-body)
    k = i - 2
    if k >= st["i0"] and k >= 2 and up[k] > up[k - 2:k].max() and up[k] >= up[k + 1:k + 3].max():
        st["prev"], st["push"] = st["push"], float(up[k] - low[st["last"]:k + 1].min()); st["last"] = k
    now = c.今の値段(); mid, sd = band(v); p = swing(v, s)
    a, b = st["agb"], st["inb"]
    return dict(pl=s * (now - E) / W, best=s * (c.端() - E) / W, worst=s * (c.逆端() - E) / W, since_high=st["since"],
                push=0.0 if st["push"] is None else st["push"] / W,
                push_chg=0.0 if st["prev"] is None else (st["push"] - st["prev"]) / W,
                push_none=int(st["push"] is None), chg_none=int(st["prev"] is None),
                dip_dist=0.0 if p is None else (s * now - low[p]) / W, dip_none=int(p is None),
                to_tp=s * (c.場面.利確 - now) / W, to_stop=s * (now - c.場面.損切り) / W,
                against=0.5 if a is None and b is None else (a or 0.0) / ((a or 0.0) + (b or 0.0)),
                band_pos=0.0 if not np.isfinite(sd[i]) or sd[i] < 1e-9 else s * (v.c[i] - mid[i]) / (2 * sd[i]),
                band_width=0.0 if not np.isfinite(sd[i]) else 4 * sd[i] / W)


def 行(足, sc):
    rows = []

    def f(c): rows.append(dict(id=sc.id, time_utc=str(np.datetime64(c.今, "m")).replace("T", " "), **状態(c)))
    B.走らせる(足, sc, B.形(判断={5: f}))                   # 結果は捨てる(表に入れない)
    return rows


def 表(足, scenes):
    rows = []
    for sc in scenes: rows += 行(足, sc)
    return pd.DataFrame(rows, columns=["id", "time_utc", *FEATS])


def run():
    足 = B.足(load_df()); S = B.主の場面()
    assert len(S) == 1693, len(S)
    X = 表(足, S)
    X.to_csv(TAB / "step_jb_states.csv.gz", index=False, float_format="%.6g", compression=dict(method="gzip", mtime=0))
    print("場面", X.id.nunique(), "/", len(S), "行", len(X), "→ tables/step_jb_states.csv.gz")


if __name__ == "__main__":
    {"run": run}[sys.argv[1]]()
